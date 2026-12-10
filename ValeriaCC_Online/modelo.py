class CategoriaComponente:
    def __init__(self, id_categoria, nombre_categoria, descripcion=""):
        self.id_categoria = str(id_categoria).strip()
        self.nombre_categoria = str(nombre_categoria).strip()
        self.descripcion = str(descripcion).strip()

    def to_dict(self):
        return {
            "id_categoria": self.id_categoria,
            "nombre_categoria": self.nombre_categoria,
            "descripcion": self.descripcion,
        }


class Componente:
    def __init__(
        self,
        id_componente,
        id_categoria,
        nombre_componente,
        marca_componente,
        modelo_componente,
        especificacion,
        precio,
        estado="Nuevo",
        stock=0,
        garantia="12 meses",
    ):
        self.id_componente = str(id_componente).strip()
        self.id_categoria = str(id_categoria).strip()
        self.nombre_componente = str(nombre_componente).strip()
        self.marca_componente = str(marca_componente).strip()
        self.modelo_componente = str(modelo_componente).strip()
        self.especificacion = str(especificacion).strip()
        self.precio = float(precio)
        self.estado = str(estado).strip()
        self.stock = int(stock)
        self.garantia = str(garantia).strip()

    def to_dict(self):
        return {
            "Id_componente": self.id_componente,
            "id_categoria": self.id_categoria,
            "nombre_componente": self.nombre_componente,
            "marca_componente": self.marca_componente,
            "modelo_componente": self.modelo_componente,
            "especificación": self.especificacion,
            "precio": round(float(self.precio), 2),
            "estado": self.estado,
            "stock": int(self.stock),
            "garantia": self.garantia,
        }

    def aumentar_stock(self, cantidad_extra):
        cantidad_extra = int(cantidad_extra)
        if cantidad_extra > 0:
            self.stock += cantidad_extra
            return True
        return False

    def descontar_stock(self, cantidad_vendida):
        cantidad_vendida = int(cantidad_vendida)
        if 0 < cantidad_vendida <= self.stock:
            self.stock -= cantidad_vendida
            return True
        return False

    def reponer_stock(self, cantidad_devuelta):
        cantidad_devuelta = int(cantidad_devuelta)
        if cantidad_devuelta > 0:
            self.stock += cantidad_devuelta


class Cliente:
    def __init__(self, dni_cliente, nombre_cliente, ubicacion, direccion_cliente, telefono):
        self.dni_cliente = str(dni_cliente).strip()
        self.nombre_cliente = str(nombre_cliente).strip()
        self.ubicacion = str(ubicacion).strip()
        self.direccion_cliente = str(direccion_cliente).strip()
        self.telefono = str(telefono).strip()

    def to_dict(self):
        return {
            "dni_cliente": self.dni_cliente,
            "nombre_cliente": self.nombre_cliente,
            "ubicacion": self.ubicacion,
            "direccion_cliente": self.direccion_cliente,
            "telefono": self.telefono,
        }


class Repartidor:
    def __init__(self, nombre_repartidor, contrasena):
        self.nombre_repartidor = str(nombre_repartidor).strip()
        self.contrasena = str(contrasena).strip()

    def to_dict(self, columna_clave="contrasena"):
        return {
            "nombre_repartidor": self.nombre_repartidor,
            columna_clave: self.contrasena,
        }

    def to_visible_dict(self):
        return {
            "Repartidor": self.nombre_repartidor,
            "Contraseña": self.contrasena,
        }


class DetalleVenta:
    def __init__(self, id_detalle_venta, n_venta, id_componente, componente, cantidad):
        self.id_detalle_venta = int(id_detalle_venta)
        self.n_venta = str(n_venta).strip()
        self.id_componente = str(id_componente).strip()
        self.componente = componente
        self.cantidad = int(cantidad)
        self.subtotal = round(float(self.componente.precio) * self.cantidad, 2)

    def to_dict(self):
        return {
            "id_detalle_venta": int(self.id_detalle_venta),
            "n_venta": self.n_venta,
            "Id_componente": self.id_componente,
            "cantidad": int(self.cantidad),
            "subtotal": round(float(self.subtotal), 2),
        }


class Envio:
    def __init__(
        self,
        codigo_seguimiento,
        n_venta,
        nombre_repartidor,
        costo_envio,
        direccion_destino,
        estado_envio="recibido",
    ):
        self.codigo_seguimiento = str(codigo_seguimiento).strip()
        self.n_venta = str(n_venta).strip()
        self.nombre_repartidor = str(nombre_repartidor).strip()
        self.costo_envio = float(costo_envio)
        self.direccion_destino = str(direccion_destino).strip()
        self.estado_envio = str(estado_envio).strip()

    def to_dict(self):
        return {
            "codigo_seguimiento": self.codigo_seguimiento,
            "n_venta": self.n_venta,
            "nombre_repartidor": self.nombre_repartidor,
            "costo_envio": round(float(self.costo_envio), 2),
            "direccion_destino": self.direccion_destino,
            "estado_envio": self.estado_envio,
        }

    def actualizar_estado_envio(self, nuevo_estado):
        self.estado_envio = str(nuevo_estado).strip()


class Venta:
    def __init__(self, n_venta, dni_cliente, fecha_venta, cliente, envio, estado_venta="En camino"):
        self.n_venta = str(n_venta).strip()
        self.dni_cliente = str(dni_cliente).strip()
        self.fecha_venta = str(fecha_venta).strip()
        self.cliente = cliente
        self.envio = envio
        self.lista_detalles = []
        self.subtotal_componentes = 0.0
        self.monto_total = 0.0
        self.estado_venta = str(estado_venta).strip()

    def agregar_detalle(self, detalle):
        self.lista_detalles.append(detalle)
        self.subtotal_componentes = round(
            sum(float(item.subtotal) for item in self.lista_detalles), 2
        )

    def calcular_total(self):
        self.subtotal_componentes = round(
            sum(float(item.subtotal) for item in self.lista_detalles), 2
        )
        costo_env = float(self.envio.costo_envio) if self.envio else 0.0
        self.monto_total = round(self.subtotal_componentes + costo_env, 2)

    def cancelar_venta(self):
        self.estado_venta = "Cancelado"

    def to_dict(self):
        return {
            "n_venta": self.n_venta,
            "dni_cliente": self.dni_cliente,
            "fecha_venta": self.fecha_venta,
            "monto_total": round(float(self.monto_total), 2),
            "estado_venta": self.estado_venta,
        }