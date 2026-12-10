from supabase import create_client, Client
from modelo import (
    CategoriaComponente,
    Componente,
    Cliente,
    Repartidor,
    DetalleVenta,
    Venta,
    Envio,
)


def conectar_supabase(supabase_url: str, supabase_key: str) -> Client:
    return create_client(supabase_url.strip(), supabase_key.strip())


def seleccion_de_la_lista(lista_items, indice):
    if not lista_items or indice < 0 or indice >= len(lista_items):
        return None
    return lista_items[indice]


class GestorComponentes:
    def __init__(self, supabase: Client = None):
        self.supabase = supabase
        self.categorias = []
        self.componentes = []

    def cargar_datos_iniciales(self):
        if not self.supabase:
            return

        res_cat = self.supabase.table("Categoría_Componente").select("*").execute().data or []
        self.categorias = [
            CategoriaComponente(
                row.get("id_categoria", ""),
                row.get("nombre_categoria", ""),
                row.get("descripcion", "") or "",
            )
            for row in res_cat
        ]

        res_comp = self.supabase.table("Componente").select("*").execute().data or []
        self.componentes = [
            Componente(
                row.get("Id_componente", ""),
                row.get("id_categoria", ""),
                row.get("nombre_componente", ""),
                row.get("marca_componente", ""),
                row.get("modelo_componente", ""),
                row.get("especificación", ""),
                row.get("precio", 0.0),
                row.get("estado", "Nuevo"),
                row.get("stock", 0),
                row.get("garantia", "12 meses"),
            )
            for row in res_comp
        ]

    def agregar_categoria(self, categoria: CategoriaComponente):
        self.categorias.append(categoria)
        if self.supabase:
            return (
                self.supabase.table("Categoría_Componente")
                .insert(categoria.to_dict())
                .execute()
                .data
            )
        return None

    def agregar_componente(self, componente: Componente):
        self.componentes.append(componente)
        if self.supabase:
            return self.supabase.table("Componente").insert(componente.to_dict()).execute().data
        return None

    def aumentar_stock_componente(self, componente: Componente, cantidad_extra: int):
        cantidad_extra = int(cantidad_extra)
        if cantidad_extra <= 0:
            return False
        componente.aumentar_stock(cantidad_extra)
        self.actualizar_stock_en_bd(componente)
        return True

    def editar_componente(
        self,
        componente: Componente,
        nuevo_nombre,
        nueva_marca,
        nuevo_modelo,
        nueva_especificacion,
        nuevo_precio,
        nuevo_estado,
        nuevo_stock,
        nueva_garantia,
    ):
        componente.nombre_componente = str(nuevo_nombre).strip()
        componente.marca_componente = str(nueva_marca).strip()
        componente.modelo_componente = str(nuevo_modelo).strip()
        componente.especificacion = str(nueva_especificacion).strip()
        componente.precio = round(float(nuevo_precio), 2)
        componente.estado = str(nuevo_estado).strip()
        componente.stock = int(nuevo_stock)
        componente.garantia = str(nueva_garantia).strip()
        if self.supabase:
            return (
                self.supabase.table("Componente")
                .update(
                    {
                        "nombre_componente": componente.nombre_componente,
                        "marca_componente": componente.marca_componente,
                        "modelo_componente": componente.modelo_componente,
                        "especificación": componente.especificacion,
                        "precio": componente.precio,
                        "estado": componente.estado,
                        "stock": componente.stock,
                        "garantia": componente.garantia,
                    }
                )
                .eq("Id_componente", componente.id_componente)
                .execute()
                .data
            )
        return None

    def actualizar_stock_en_bd(self, componente: Componente):
        if not self.supabase:
            return None
        return (
            self.supabase.table("Componente")
            .update({"stock": int(componente.stock)})
            .eq("Id_componente", componente.id_componente)
            .execute()
            .data
        )


class GestorVentas:
    def __init__(self, gestor_comp: GestorComponentes, supabase: Client = None):
        self.gestor_comp = gestor_comp
        self.supabase = supabase
        self.clientes = []
        self.repartidores = []
        self.ventas = []
        self.cont_det = 1
        self.columna_clave_repartidor = "contrasena"

    def _detectar_columna_clave(self, filas_repartidor):
        if filas_repartidor and isinstance(filas_repartidor[0], dict):
            if "contraseña" in filas_repartidor[0]:
                self.columna_clave_repartidor = "contraseña"
            elif "contrasena" in filas_repartidor[0]:
                self.columna_clave_repartidor = "contrasena"

    def cargar_datos_iniciales(self):
        if not self.supabase:
            return

        res_cli = self.supabase.table("Cliente").select("*").execute().data or []
        self.clientes = [
            Cliente(
                row.get("dni_cliente", ""),
                row.get("nombre_cliente", ""),
                row.get("ubicacion", ""),
                row.get("direccion_cliente", ""),
                row.get("telefono", ""),
            )
            for row in res_cli
        ]

        self.repartidores = []
        res_rep = self.supabase.table("Repartidor").select("*").execute().data or []
        self._detectar_columna_clave(res_rep)
        for rrow in res_rep:
            nombre_r = str(rrow.get("nombre_repartidor", "")).strip()
            clave_r = str(rrow.get("contraseña") or rrow.get("contrasena") or "").strip()
            if nombre_r and not any(r.nombre_repartidor == nombre_r for r in self.repartidores):
                self.repartidores.append(Repartidor(nombre_r, clave_r))

        res_env_all = self.supabase.table("Envió").select("*").execute().data or []
        envio_por_venta = {}
        for erow in res_env_all:
            n_ven = str(erow.get("n_venta", "")).strip()
            envio_por_venta[n_ven] = erow
            rep = str(erow.get("nombre_repartidor") or "").strip()
            if rep and not any(r.nombre_repartidor == rep for r in self.repartidores):
                self.repartidores.append(Repartidor(rep, ""))

        res_det_all = self.supabase.table("Detalle_Venta").select("*").execute().data or []
        detalles_por_venta = {}
        for det_row in res_det_all:
            n_ven = str(det_row.get("n_venta", "")).strip()
            detalles_por_venta.setdefault(n_ven, []).append(det_row)
            id_det = int(det_row.get("id_detalle_venta") or 0)
            if id_det >= self.cont_det:
                self.cont_det = id_det + 1

        self.ventas = []
        res_ven = self.supabase.table("Venta").select("*").execute().data or []
        for row in res_ven:
            n_ven = str(row.get("n_venta", "")).strip()
            dni_row = str(row.get("dni_cliente", "")).strip()
            cli = next(
                (c for c in self.clientes if c.dni_cliente == dni_row),
                Cliente(dni_row, "Cliente Registrado", "", "", ""),
            )
            env_obj = None
            estado_v = str(row.get("estado_venta", "En camino")).strip()
            if n_ven in envio_por_venta:
                erow = envio_por_venta[n_ven]
                estado_e = str(erow.get("estado_envio") or "").strip()
                if not estado_e:
                    if estado_v == "Entregado":
                        estado_e = "entregado"
                    elif estado_v == "Cancelado":
                        estado_e = "cancelado"
                    else:
                        estado_e = "en camino"
                env_obj = Envio(
                    erow.get("codigo_seguimiento", ""),
                    n_ven,
                    erow.get("nombre_repartidor", ""),
                    erow.get("costo_envio", 0.0),
                    erow.get("direccion_destino", ""),
                    estado_e,
                )

            ven = Venta(
                n_ven,
                dni_row,
                row.get("fecha_venta", ""),
                cli,
                env_obj,
                estado_venta=estado_v,
            )
            ven.monto_total = float(row.get("monto_total") or 0.0)

            for det_row in detalles_por_venta.get(n_ven, []):
                id_comp = str(det_row.get("Id_componente", "")).strip()
                cant_val = int(det_row.get("cantidad") or 1)
                sub_val = float(det_row.get("subtotal") or 0.0)
                comp = next(
                    (c for c in self.gestor_comp.componentes if c.id_componente == id_comp),
                    Componente(
                        id_comp,
                        "",
                        id_comp,
                        "",
                        "",
                        "",
                        sub_val / max(cant_val, 1),
                        "Nuevo",
                        0,
                        "",
                    ),
                )
                det_obj = DetalleVenta(
                    det_row.get("id_detalle_venta", self.cont_det),
                    n_ven,
                    id_comp,
                    comp,
                    cant_val,
                )
                ven.agregar_detalle(det_obj)

            self.ventas.append(ven)

    def registrar_cliente(self, cliente: Cliente):
        self.clientes.append(cliente)
        if self.supabase:
            return self.supabase.table("Cliente").insert(cliente.to_dict()).execute().data
        return None

    def editar_ubicacion_cliente(self, cliente: Cliente, nueva_ubicacion: str, nueva_direccion: str = None):
        cliente.ubicacion = str(nueva_ubicacion).strip()
        if nueva_direccion is not None and str(nueva_direccion).strip():
            cliente.direccion_cliente = str(nueva_direccion).strip()
        if self.supabase:
            return (
                self.supabase.table("Cliente")
                .update(
                    {
                        "ubicacion": cliente.ubicacion,
                        "direccion_cliente": cliente.direccion_cliente,
                    }
                )
                .eq("dni_cliente", cliente.dni_cliente)
                .execute()
                .data
            )
        return None

    def registrar_repartidor(self, nombre_repartidor: str, contrasena: str):
        nombre_limpio = str(nombre_repartidor).strip()
        clave_limpia = str(contrasena).strip()
        if not nombre_limpio or not clave_limpia:
            return None
        if any(r.nombre_repartidor == nombre_limpio for r in self.repartidores):
            return False
        rep_obj = Repartidor(nombre_limpio, clave_limpia)
        self.repartidores.append(rep_obj)
        if self.supabase:
            try:
                self.supabase.table("Repartidor").insert(
                    rep_obj.to_dict(self.columna_clave_repartidor)
                ).execute()
            except Exception:
                alterna = "contraseña" if self.columna_clave_repartidor == "contrasena" else "contrasena"
                self.supabase.table("Repartidor").insert(rep_obj.to_dict(alterna)).execute()
                self.columna_clave_repartidor = alterna
        return rep_obj

    def autenticar_repartidor(self, contrasena: str):
        clave = str(contrasena).strip()
        if not clave:
            return None
        return next((r for r in self.repartidores if r.contrasena == clave), None)

    def pedidos_por_repartidor(self, nombre_repartidor: str):
        nombre = str(nombre_repartidor).strip()
        return [
            v
            for v in self.ventas
            if v.envio and str(v.envio.nombre_repartidor).strip() == nombre
        ]

    def marcar_pedido_entregado(self, n_venta: str):
        ven = next((v for v in self.ventas if v.n_venta == str(n_venta).strip()), None)
        if not ven or ven.estado_venta == "Cancelado":
            return False
        ven.estado_venta = "Entregado"
        if ven.envio:
            ven.envio.actualizar_estado_envio("entregado")
        self.actualizar_estado_en_bd(ven)
        return True

    def guardar_venta_en_supabase(self, ven: Venta, env_obj: Envio):
        if not self.supabase:
            return
        self.supabase.table("Venta").insert(ven.to_dict()).execute()
        for det in ven.lista_detalles:
            self.supabase.table("Detalle_Venta").insert(det.to_dict()).execute()
            self.gestor_comp.actualizar_stock_en_bd(det.componente)
        if env_obj:
            self.supabase.table("Envió").insert(env_obj.to_dict()).execute()

    def actualizar_estado_en_bd(self, ven: Venta):
        if not self.supabase:
            return
        self.supabase.table("Venta").update({"estado_venta": ven.estado_venta}).eq(
            "n_venta", ven.n_venta
        ).execute()
        if ven.envio:
            self.supabase.table("Envió").update(
                {"estado_envio": ven.envio.estado_envio}
            ).eq("n_venta", ven.n_venta).execute()

    def cancelar_envio_y_pedido(self, n_venta: str):
        ven = next((v for v in self.ventas if v.n_venta == str(n_venta).strip()), None)
        if not ven or ven.estado_venta == "Cancelado":
            return False
        for det in ven.lista_detalles:
            det.componente.reponer_stock(det.cantidad)
            self.gestor_comp.actualizar_stock_en_bd(det.componente)
        ven.cancelar_venta()
        if ven.envio:
            ven.envio.actualizar_estado_envio("cancelado")
        self.actualizar_estado_en_bd(ven)
        return True