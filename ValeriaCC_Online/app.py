from datetime import date
from io import BytesIO
import pandas as pd
import streamlit as st
from modelo import (
    CategoriaComponente,
    Componente,
    Cliente,
    DetalleVenta,
    Venta,
    Envio,
)
from servicios import (
    conectar_supabase,
    seleccion_de_la_lista,
    GestorComponentes,
    GestorVentas,
)

st.set_page_config(
    page_title="ValeriaCC_Online - Tienda de Piezas de PC",
    page_icon="🖥️",
    layout="wide",
)

DEFAULT_URL = "https://ymlxrzhwmdhfejskwkqi.supabase.co"
DEFAULT_KEY = "sb_publishable_yk66FWIGe5arU6wz6Tl1xQ_2QEY4BUS"

secret_url = ""
secret_key = ""
try:
    if "supabase" in st.secrets:
        secret_url = st.secrets["supabase"].get("url", "")
        secret_key = st.secrets["supabase"].get("key", "")
    else:
        secret_url = st.secrets.get("SUPABASE_URL", "")
        secret_key = st.secrets.get("SUPABASE_KEY", "")
except Exception:
    pass

url_final = (secret_url or DEFAULT_URL).strip()
key_final = (secret_key or DEFAULT_KEY).strip()

if not url_final or not key_final:
    st.title("🖥️ ValeriaCC_Online - Venta de Piezas de Computadora")
    st.error("No se encontraron credenciales de configuración.")
    st.stop()

if (
    "supabase_url" not in st.session_state
    or st.session_state.supabase_url != url_final
    or st.session_state.supabase_key != key_final
):
    try:
        supabase = conectar_supabase(url_final, key_final)
        gestor_comp = GestorComponentes(supabase=supabase)
        gestor_ventas = GestorVentas(gestor_comp, supabase=supabase)
        gestor_comp.cargar_datos_iniciales()
        gestor_ventas.cargar_datos_iniciales()
    except Exception as e:
        st.error(f"Error al conectar con la base de datos: {e}")
        st.stop()

    st.session_state.supabase_url = url_final
    st.session_state.supabase_key = key_final
    st.session_state.gestor_comp = gestor_comp
    st.session_state.gestor_ventas = gestor_ventas
    st.session_state.carrito_pc = []
    st.session_state.contador_ventas = len(gestor_ventas.ventas) + 1

gestor_comp = st.session_state.gestor_comp
gestor_ventas = st.session_state.gestor_ventas


def generar_excel_bytes(sheets_dict: dict) -> bytes:
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        for nombre_hoja, df in sheets_dict.items():
            hoja_limpia = str(nombre_hoja)[:31]
            if df is None or df.empty:
                pd.DataFrame({"Mensaje": ["Sin datos disponibles"]}).to_excel(
                    writer, sheet_name=hoja_limpia, index=False
                )
            else:
                df.to_excel(writer, sheet_name=hoja_limpia, index=False)
    output.seek(0)
    return output.getvalue()


st.sidebar.title("🖥️ ValeriaCC_Online")
opcion = st.sidebar.radio(
    "Menú Principal",
    [
        "🖥️ Componentes y Categorías",
        "👥 Clientes",
        "🛵 Repartidor",
        "🛒 Realizar Compra (Carrito)",
        "🧾 Consultar Pedido y Comprobante",
        "❌ Cancelar Envío / Pedido",
        "📊 Reportes y Excel",
    ],
)

if opcion == "🖥️ Componentes y Categorías":
    st.header("🖥️ Gestión de Categorías, Componentes y Stock")
    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "📋 Catálogo",
            "🗂️ Categoría",
            "➕ Nuevo Componente",
            "📈 Aumentar / Editar Stock",
        ]
    )

    with tab1:
        if gestor_comp.componentes:
            st.dataframe(
                [c.to_dict() for c in gestor_comp.componentes],
                use_container_width=True,
            )
        else:
            st.info("Aún no hay componentes registrados.")

    with tab2:
        with st.form("form_categoria_pc", clear_on_submit=True):
            st.subheader("Registrar Categoría de Componente")
            id_cat = st.text_input("ID Categoría (Ej. CAT-GPU)")
            nom_cat = st.text_input("Nombre de Categoría")
            desc_cat = st.text_input("Descripción")
            if st.form_submit_button("Guardar Categoría") and id_cat.strip() and nom_cat.strip():
                gestor_comp.agregar_categoria(
                    CategoriaComponente(id_cat.strip(), nom_cat.strip(), desc_cat.strip())
                )
                st.success("Categoría guardada correctamente.")
                st.rerun()

        if gestor_comp.categorias:
            st.subheader("Categorías Registradas")
            st.dataframe(
                [cat.to_dict() for cat in gestor_comp.categorias],
                use_container_width=True,
            )

    with tab3:
        if not gestor_comp.categorias:
            st.warning("Registra primero al menos una categoría de componente.")
        else:
            with st.form("form_nuevo_componente", clear_on_submit=True):
                idx_cat = st.selectbox(
                    "Categoría",
                    range(len(gestor_comp.categorias)),
                    format_func=lambda i: f"{gestor_comp.categorias[i].id_categoria} - {gestor_comp.categorias[i].nombre_categoria}",
                )
                id_comp = st.text_input("ID Componente (Ej. COMP-GPU-09)")
                nom_comp = st.text_input("Nombre del Componente")
                marca_comp = st.text_input("Marca")
                modelo_comp = st.text_input("Modelo")
                esp_comp = st.text_input("Especificación técnica")
                pre_comp = st.number_input("Precio S/", min_value=0.01, step=1.00, value=100.00)
                est_comp = st.selectbox("Estado", ["Nuevo", "Reacondicionado", "Open Box"])
                stk_comp = st.number_input("Stock Inicial", min_value=0, step=1, value=5)
                gar_comp = st.text_input("Garantía", value="12 meses")
                if (
                    st.form_submit_button("Guardar Componente")
                    and id_comp.strip()
                    and nom_comp.strip()
                ):
                    cat_sel = seleccion_de_la_lista(gestor_comp.categorias, idx_cat)
                    comp_nuevo = Componente(
                        id_comp.strip(),
                        cat_sel.id_categoria,
                        nom_comp.strip(),
                        marca_comp.strip(),
                        modelo_comp.strip(),
                        esp_comp.strip(),
                        pre_comp,
                        est_comp,
                        int(stk_comp),
                        gar_comp.strip(),
                    )
                    gestor_comp.agregar_componente(comp_nuevo)
                    st.success("Componente agregado al catálogo y stock.")
                    st.rerun()

    with tab4:
        if not gestor_comp.componentes:
            st.info("No hay componentes disponibles para actualizar.")
        else:
            idx_ed = st.selectbox(
                "Seleccione componente",
                range(len(gestor_comp.componentes)),
                format_func=lambda i: f"[{gestor_comp.componentes[i].id_componente}] {gestor_comp.componentes[i].nombre_componente} (Stock actual: {gestor_comp.componentes[i].stock})",
            )
            comp_ed = seleccion_de_la_lista(gestor_comp.componentes, idx_ed)

            st.subheader("Aumentar Stock Rápido")
            with st.form("form_aumentar_stock_rapido"):
                cant_sumar = st.number_input(
                    "Cantidad a agregar al stock actual", min_value=1, step=1, value=1
                )
                if st.form_submit_button("Aumentar Stock"):
                    gestor_comp.aumentar_stock_componente(comp_ed, int(cant_sumar))
                    st.success(
                        f"Stock actualizado. Nuevo stock de {comp_ed.nombre_componente}: {comp_ed.stock}"
                    )
                    st.rerun()

            st.divider()
            st.subheader("Editar Datos Completos del Componente")
            with st.form("form_editar_componente"):
                n_nom = st.text_input("Nombre del Componente", value=comp_ed.nombre_componente)
                n_mar = st.text_input("Marca", value=comp_ed.marca_componente)
                n_mod = st.text_input("Modelo", value=comp_ed.modelo_componente)
                n_esp = st.text_input("Especificación", value=comp_ed.especificacion)
                n_pre = st.number_input(
                    "Precio S/", min_value=0.01, step=1.00, value=float(comp_ed.precio)
                )
                opciones_est = ["Nuevo", "Reacondicionado", "Open Box"]
                idx_est = opciones_est.index(comp_ed.estado) if comp_ed.estado in opciones_est else 0
                n_est = st.selectbox("Estado", opciones_est, index=idx_est)
                n_stk = st.number_input("Stock Total", min_value=0, step=1, value=int(comp_ed.stock))
                n_gar = st.text_input("Garantía", value=comp_ed.garantia)
                if st.form_submit_button("Guardar Cambios del Componente"):
                    gestor_comp.editar_componente(
                        comp_ed,
                        n_nom,
                        n_mar,
                        n_mod,
                        n_esp,
                        n_pre,
                        n_est,
                        int(n_stk),
                        n_gar,
                    )
                    st.success("Componente actualizado correctamente.")
                    st.rerun()

elif opcion == "👥 Clientes":
    st.header("👥 Clientes")
    with st.form("form_nuevo_cliente_pc", clear_on_submit=True):
        st.subheader("Nuevo Cliente")
        dni = st.text_input("DNI")
        nom = st.text_input("Nombre Completo")
        ubi = st.text_input(
            "Ubicación (Enlace de Google Maps)",
            placeholder="https://www.google.com/maps/search/?api=1&query=...",
        )
        dir_c = st.text_input("Dirección de Entrega")
        tel = st.text_input("Teléfono")
        if st.form_submit_button("Guardar Cliente") and dni.strip() and nom.strip():
            gestor_ventas.registrar_cliente(
                Cliente(dni.strip(), nom.strip(), ubi.strip(), dir_c.strip(), tel.strip())
            )
            st.success("Cliente registrado correctamente.")
            st.rerun()

    if gestor_ventas.clientes:
        st.divider()
        st.subheader("Editar Ubicación (Google Maps) de Cliente")
        idx_cli_e = st.selectbox(
            "Seleccione cliente",
            range(len(gestor_ventas.clientes)),
            format_func=lambda i: f"{gestor_ventas.clientes[i].nombre_cliente} ({gestor_ventas.clientes[i].dni_cliente})",
        )
        cli_e = seleccion_de_la_lista(gestor_ventas.clientes, idx_cli_e)
        with st.form("form_editar_ubi_pc"):
            n_ubi = st.text_input("Enlace de Google Maps", value=cli_e.ubicacion)
            n_dir = st.text_input("Dirección de Entrega", value=cli_e.direccion_cliente)
            if st.form_submit_button("Actualizar Ubicación"):
                gestor_ventas.editar_ubicacion_cliente(cli_e, n_ubi.strip(), n_dir.strip())
                st.success("Ubicación actualizada.")
                st.rerun()

    st.divider()
    st.subheader("Clientes Registrados")
    st.dataframe(
        [c.to_dict() for c in gestor_ventas.clientes],
        use_container_width=True,
    )

elif opcion == "🛵 Repartidor":
    st.header("🛵 Repartidor")

    with st.form("form_nuevo_repartidor_pc", clear_on_submit=True):
        st.subheader("Nuevo Repartidor")
        rep_nom = st.text_input("Nombre del Repartidor")
        rep_clave = st.text_input("Contraseña del Repartidor")
        if st.form_submit_button("Registrar Repartidor"):
            if not rep_nom.strip() or not rep_clave.strip():
                st.warning("Ingresa el nombre y la contraseña del repartidor.")
            else:
                res = gestor_ventas.registrar_repartidor(rep_nom.strip(), rep_clave.strip())
                if res is False:
                    st.error("Ya existe un repartidor registrado con ese nombre.")
                else:
                    st.success("Repartidor registrado correctamente.")
                    st.rerun()

    st.subheader("Repartidores Registrados")
    if gestor_ventas.repartidores:
        st.dataframe(
            [r.to_visible_dict() for r in gestor_ventas.repartidores],
            use_container_width=True,
        )
    else:
        st.info("Aún no hay repartidores registrados.")

    st.divider()
    st.subheader("Pedidos Asignados al Repartidor (Marcar como Entregado)")
    clave_rep = st.text_input(
        "Ingrese la contraseña del repartidor para ver sus pedidos a cargo",
        key="clave_repartidor_entrega_pc",
    )

    if clave_rep.strip():
        rep_val = gestor_ventas.autenticar_repartidor(clave_rep.strip())
        if not rep_val:
            st.error("Contraseña incorrecta.")
        else:
            st.success(f"Repartidor: **{rep_val.nombre_repartidor}**")
            pedidos_asig = gestor_ventas.pedidos_por_repartidor(rep_val.nombre_repartidor)
            if not pedidos_asig:
                st.info("Este repartidor no tiene pedidos asignados.")
            else:
                for v in pedidos_asig:
                    estado_v = v.estado_venta
                    estado_e = v.envio.estado_envio if v.envio else ""
                    ya_entregado = estado_v == "Entregado" or estado_e == "entregado"
                    cancelado = estado_v == "Cancelado" or estado_e == "cancelado"

                    with st.container(border=True):
                        c1, c2, c3 = st.columns([3, 2, 2])
                        with c1:
                            st.write(f"**N° Pedido:** {v.n_venta} | **Estado Pedido:** `{estado_v}`")
                            st.write(
                                f"**Cliente:** {v.cliente.nombre_cliente if v.cliente else v.dni_cliente} | **Tel:** {v.cliente.telefono if v.cliente else ''}"
                            )
                            st.write(
                                f"**Dirección:** {v.envio.direccion_destino if v.envio else (v.cliente.direccion_cliente if v.cliente else '')}"
                            )
                            link_maps = v.cliente.ubicacion if v.cliente and v.cliente.ubicacion else ""
                            if link_maps:
                                st.markdown(f"**Google Maps:** [Abrir ubicación]({link_maps})")
                        with c2:
                            st.write(f"**Seguimiento:** {v.envio.codigo_seguimiento if v.envio else '-'}")
                            st.write(f"**Estado Envío:** `{estado_e}`")
                            st.write(f"**Monto Total:** S/ {v.monto_total:.2f}")
                        with c3:
                            if cancelado:
                                st.warning("Pedido / Envío cancelado")
                            elif ya_entregado:
                                st.success("Entregado")
                            else:
                                chk = st.checkbox(
                                    "Marcar como entregado",
                                    value=False,
                                    key=f"chk_entregado_{v.n_venta}",
                                )
                                if chk:
                                    if gestor_ventas.marcar_pedido_entregado(v.n_venta):
                                        st.success(f"Pedido {v.n_venta} marcado como Entregado.")
                                        st.rerun()

elif opcion == "🛒 Realizar Compra (Carrito)":
    st.header("🛒 Realizar Compra y Carrito de Componentes")
    if not gestor_ventas.clientes or not gestor_ventas.repartidores or not gestor_comp.componentes:
        st.warning(
            "Se necesita al menos 1 cliente, 1 repartidor y 1 componente registrado."
        )
    else:
        c1, c2, c3 = st.columns(3)
        with c1:
            idx_c = st.selectbox(
                "Cliente",
                range(len(gestor_ventas.clientes)),
                format_func=lambda i: f"{gestor_ventas.clientes[i].nombre_cliente} ({gestor_ventas.clientes[i].dni_cliente})",
            )
        with c2:
            idx_r = st.selectbox(
                "Repartidor Asignado",
                range(len(gestor_ventas.repartidores)),
                format_func=lambda i: gestor_ventas.repartidores[i].nombre_repartidor,
            )
        with c3:
            costo_env = st.number_input("Costo de Envío S/", min_value=0.0, step=1.0, value=12.0)

        cli_sel = seleccion_de_la_lista(gestor_ventas.clientes, idx_c)
        rep_sel = seleccion_de_la_lista(gestor_ventas.repartidores, idx_r)

        st.subheader("Agregar Componente al Carrito")
        m1, m2, m3 = st.columns([3, 1, 1])
        with m1:
            idx_comp = st.selectbox(
                "Componente",
                range(len(gestor_comp.componentes)),
                format_func=lambda i: f"[{gestor_comp.componentes[i].id_componente}] {gestor_comp.componentes[i].nombre_componente} - S/{gestor_comp.componentes[i].precio:.2f} (Stock: {gestor_comp.componentes[i].stock})",
            )
        comp_sel = seleccion_de_la_lista(gestor_comp.componentes, idx_comp)
        with m2:
            cant_sel = st.number_input(
                "Cantidad", min_value=1, max_value=max(comp_sel.stock, 1), step=1
            )
        with m3:
            st.write("")
            st.write("")
            if st.button("Agregar al carrito") and comp_sel.stock >= cant_sel:
                st.session_state.carrito_pc.append(
                    {
                        "comp": comp_sel,
                        "cant": int(cant_sel),
                        "subtotal": round(float(comp_sel.precio) * int(cant_sel), 2),
                    }
                )
                st.rerun()

        if st.session_state.carrito_pc:
            st.subheader("Carrito Actual")
            st.dataframe(
                [
                    {
                        "ID Componente": item["comp"].id_componente,
                        "Componente": item["comp"].nombre_componente,
                        "Cantidad": item["cant"],
                        "Subtotal S/": item["subtotal"],
                    }
                    for item in st.session_state.carrito_pc
                ],
                use_container_width=True,
            )

            if st.button("Confirmar Compra y Enviar", type="primary"):
                n_ven = f"PED-{date.today().year}-{st.session_state.contador_ventas:03d}"
                cod_seg = f"ENV-{st.session_state.contador_ventas:04d}"
                dir_dest = cli_sel.direccion_cliente or cli_sel.ubicacion
                env_obj = Envio(
                    codigo_seguimiento=cod_seg,
                    n_venta=n_ven,
                    nombre_repartidor=rep_sel.nombre_repartidor,
                    costo_envio=float(costo_env),
                    direccion_destino=dir_dest,
                    estado_envio="en camino",
                )
                ven_obj = Venta(
                    n_venta=n_ven,
                    dni_cliente=cli_sel.dni_cliente,
                    fecha_venta=str(date.today()),
                    cliente=cli_sel,
                    envio=env_obj,
                    estado_venta="En camino",
                )

                for item in st.session_state.carrito_pc:
                    item["comp"].descontar_stock(item["cant"])
                    det = DetalleVenta(
                        id_detalle_venta=gestor_ventas.cont_det,
                        n_venta=n_ven,
                        id_componente=item["comp"].id_componente,
                        componente=item["comp"],
                        cantidad=item["cant"],
                    )
                    gestor_ventas.cont_det += 1
                    ven_obj.agregar_detalle(det)

                ven_obj.calcular_total()
                gestor_ventas.guardar_venta_en_supabase(ven_obj, env_obj)
                gestor_ventas.ventas.append(ven_obj)
                st.session_state.carrito_pc = []
                st.session_state.contador_ventas += 1

                st.success(
                    f"Compra registrada con N° de Pedido **{ven_obj.n_venta}** por **S/ {ven_obj.monto_total:.2f}** | Estado: **En camino**"
                )

elif opcion == "🧾 Consultar Pedido y Comprobante":
    st.header("🧾 Consultar Estado de Pedido y Comprobante")
    num_ped = st.text_input("Ingrese el Número de Pedido (Ej. PED-2026-001)")
    if num_ped.strip():
        ven_hallada = next(
            (v for v in gestor_ventas.ventas if v.n_venta.lower() == num_ped.strip().lower()),
            None,
        )
        if not ven_hallada:
            st.warning("No se encontró ningún pedido con ese número.")
        else:
            st.subheader(f"Pedido {ven_hallada.n_venta}")
            col_i1, col_i2 = st.columns(2)
            with col_i1:
                st.write(f"**Estado del Pedido:** `{ven_hallada.estado_venta}`")
                st.write(f"**Fecha:** {ven_hallada.fecha_venta}")
                st.write(
                    f"**Cliente:** {ven_hallada.cliente.nombre_cliente} (DNI: {ven_hallada.dni_cliente})"
                )
                st.write(f"**Teléfono:** {ven_hallada.cliente.telefono}")
            with col_i2:
                if ven_hallada.envio:
                    st.write(f"**Estado del Envío:** `{ven_hallada.envio.estado_envio}`")
                    st.write(f"**Repartidor:** {ven_hallada.envio.nombre_repartidor}")
                    st.write(f"**Código de Seguimiento:** {ven_hallada.envio.codigo_seguimiento}")
                    st.write(f"**Dirección Destino:** {ven_hallada.envio.direccion_destino}")
                if ven_hallada.cliente and ven_hallada.cliente.ubicacion:
                    st.markdown(f"**Google Maps:** [Ver ubicación]({ven_hallada.cliente.ubicacion})")

            st.dataframe(
                [
                    {
                        "ID Detalle": d.id_detalle_venta,
                        "ID Componente": d.id_componente,
                        "Componente": d.componente.nombre_componente,
                        "Cantidad": d.cantidad,
                        "Subtotal S/": d.subtotal,
                    }
                    for d in ven_hallada.lista_detalles
                ],
                use_container_width=True,
            )
            st.metric("Monto Total (S/)", f"S/ {ven_hallada.monto_total:.2f}")

elif opcion == "❌ Cancelar Envío / Pedido":
    st.header("❌ Cancelar Envío y Pedido")
    num_cancel = st.text_input("Ingrese el Número de Pedido a cancelar")
    if st.button("Cancelar Envío y Pedido") and num_cancel.strip():
        if gestor_ventas.cancelar_envio_y_pedido(num_cancel.strip()):
            st.success("Envío y pedido cancelados; stock repuesto correctamente.")
        else:
            st.error("No se pudo cancelar (verifica el número de pedido o si ya está cancelado).")

elif opcion == "📊 Reportes y Excel":
    st.header("📊 Reportes, Rendimientos y Exportación a Excel — ValeriaCC_Online")

    pedidos_rows = [
        {
            "n_venta": v.n_venta,
            "dni_cliente": v.dni_cliente,
            "cliente": v.cliente.nombre_cliente if v.cliente else v.dni_cliente,
            "fecha_venta": str(v.fecha_venta),
            "estado_venta": v.estado_venta,
            "estado_envio": v.envio.estado_envio if v.envio else "",
            "codigo_seguimiento": v.envio.codigo_seguimiento if v.envio else "",
            "repartidor": v.envio.nombre_repartidor if v.envio else "Sin asignar",
            "costo_envio": float(v.envio.costo_envio) if v.envio else 0.0,
            "monto_total": float(v.monto_total),
        }
        for v in gestor_ventas.ventas
    ]

    detalles_rows = []
    for v in gestor_ventas.ventas:
        for d in v.lista_detalles:
            detalles_rows.append(
                {
                    "id_detalle_venta": d.id_detalle_venta,
                    "n_venta": d.n_venta,
                    "estado_venta": v.estado_venta,
                    "Id_componente": d.id_componente,
                    "nombre_componente": d.componente.nombre_componente if d.componente else d.id_componente,
                    "cantidad": int(d.cantidad),
                    "subtotal": float(d.subtotal),
                }
            )

    comp_rows = [c.to_dict() for c in gestor_comp.componentes]

    df_pedidos = pd.DataFrame(pedidos_rows)
    df_detalles = pd.DataFrame(detalles_rows)
    df_comp = pd.DataFrame(comp_rows)

    if df_pedidos.empty:
        st.info("Aún no hay pedidos registrados para generar reportes de ventas y rendimientos.")
    else:
        st.subheader("🔎 Filtros")
        f1, f2, f3 = st.columns(3)
        estados_disp = sorted(df_pedidos["estado_venta"].dropna().unique().tolist())
        reps_disp = sorted(df_pedidos["repartidor"].dropna().unique().tolist())

        with f1:
            estado_sel = st.multiselect("Estado del Pedido", estados_disp, default=estados_disp)
        with f2:
            rep_sel = st.multiselect("Repartidor", reps_disp, default=reps_disp)
        with f3:
            umbral_stock = st.slider("Alerta de Stock Crítico (menor a)", 1, 30, 5)

        df_ped_filt = df_pedidos[
            df_pedidos["estado_venta"].isin(estado_sel) & df_pedidos["repartidor"].isin(rep_sel)
        ].copy()
        df_ped_act = df_ped_filt[df_ped_filt["estado_venta"] != "Cancelado"].copy()

        total_ventas = round(float(df_ped_act["monto_total"].sum()), 2) if not df_ped_act.empty else 0.0
        total_pedidos = int(len(df_ped_act))
        ticket_prom = round(total_ventas / total_pedidos, 2) if total_pedidos > 0 else 0.0
        total_envios = round(float(df_ped_act["costo_envio"].sum()), 2) if not df_ped_act.empty else 0.0

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Ingresos Totales (S/)", f"S/ {total_ventas:.2f}")
        k2.metric("Pedidos Activos", total_pedidos)
        k3.metric("Ticket Promedio (S/)", f"S/ {ticket_prom:.2f}")
        k4.metric("Total Costo Envíos (S/)", f"S/ {total_envios:.2f}")

        st.divider()
        st.subheader("🛵 Rendimiento por Repartidor")
        if not df_ped_act.empty:
            rend_rep = (
                df_ped_act.groupby("repartidor", as_index=False)
                .agg(
                    Pedidos_Asignados=("n_venta", "count"),
                    Pedidos_Entregados=("estado_venta", lambda s: int((s == "Entregado").sum())),
                    Total_Generado_S=("monto_total", "sum"),
                    Promedio_Pedido_S=("monto_total", "mean"),
                )
                .sort_values("Total_Generado_S", ascending=False)
            )
            rend_rep["Total_Generado_S"] = rend_rep["Total_Generado_S"].round(2)
            rend_rep["Promedio_Pedido_S"] = rend_rep["Promedio_Pedido_S"].round(2)

            c_tbl, c_grp = st.columns([1.4, 1])
            with c_tbl:
                st.dataframe(rend_rep, use_container_width=True)
            with c_grp:
                st.bar_chart(rend_rep.set_index("repartidor")["Total_Generado_S"])
        else:
            rend_rep = pd.DataFrame()
            st.info("No hay pedidos activos con los filtros seleccionados.")

        st.divider()
        st.subheader("📈 Rendimiento por Componente")
        if not df_detalles.empty and not df_ped_act.empty:
            validos = set(df_ped_act["n_venta"].tolist())
            df_det_act = df_detalles[df_detalles["n_venta"].isin(validos)]
            rend_comp = (
                df_det_act.groupby(["Id_componente", "nombre_componente"], as_index=False)
                .agg(
                    Unidades_Vendidas=("cantidad", "sum"),
                    Total_Generado_S=("subtotal", "sum"),
                )
                .sort_values("Unidades_Vendidas", ascending=False)
            )
            rend_comp["Total_Generado_S"] = rend_comp["Total_Generado_S"].round(2)
            st.dataframe(rend_comp, use_container_width=True)
        else:
            rend_comp = pd.DataFrame()

        st.divider()
        st.subheader("⚠️ Stock Crítico")
        if not df_comp.empty:
            df_crit = df_comp[df_comp["stock"] < umbral_stock]
            if not df_crit.empty:
                st.warning(f"Componentes con stock menor a {umbral_stock} unidades:")
                st.dataframe(
                    df_crit[["Id_componente", "nombre_componente", "stock", "precio"]],
                    use_container_width=True,
                )
            else:
                st.success("No hay componentes por debajo del umbral de stock crítico.")

        st.divider()
        st.subheader("📥 Descargar Reportes en Excel (.xlsx)")
        d1, d2 = st.columns(2)

        with d1:
            excel_pedidos = generar_excel_bytes(
                {
                    "Pedidos": df_ped_filt,
                    "Detalle_Ventas": df_detalles,
                }
            )
            st.download_button(
                label="⬇️ Descargar Excel de Pedidos (.xlsx)",
                data=excel_pedidos,
                file_name="ValeriaCC_Online_Pedidos.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )

        with d2:
            excel_rendimientos = generar_excel_bytes(
                {
                    "Rendimiento_Repartidores": rend_rep,
                    "Rendimiento_Componentes": rend_comp,
                    "Inventario_Componentes": df_comp,
                }
            )
            st.download_button(
                label="⬇️ Descargar Excel de Rendimientos (.xlsx)",
                data=excel_rendimientos,
                file_name="ValeriaCC_Online_Rendimientos.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )