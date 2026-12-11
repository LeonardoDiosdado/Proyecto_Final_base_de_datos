from psycopg import Error as PsycopgError
from modelo.conexion.conexionbd import ConexionBD


class OperacionesBD:
    """Centraliza las operaciones hacia PostgreSQL para usuarios y productos."""

    def __init__(self, conexion_bd: ConexionBD | None = None):
        self.conexion_bd = conexion_bd or ConexionBD()

    def _extraer_mensaje_error(self, exc: Exception) -> str:
        diag = getattr(exc, "diag", None)
        if diag and getattr(diag, "message_primary", None):
            return diag.message_primary
        return str(exc)

    def _normalizar_precio_money(self, valor_precio) -> float:
        """Convierte valores tipo money (ej. '$1,250.00'), float, Decimal o int a float."""
        if valor_precio is None:
            return 0.0
        if isinstance(valor_precio, (int, float)):
            return float(valor_precio)
        texto = str(valor_precio).strip()
        limpio = "".join(ch for ch in texto if ch.isdigit() or ch in ".-")
        if "," in texto and "." not in texto:
            limpio = texto.replace(".", "").replace(",", ".")
            limpio = "".join(ch for ch in limpio if ch.isdigit() or ch in ".-")
        try:
            return float(limpio) if limpio else 0.0
        except ValueError:
            return 0.0

    # ==========================================
    # 1. ENTRADA DE USUARIOS (IMPLEMENTADO)
    # ==========================================
    def buscar_usuario_por_nickname(self, nickname: str) -> tuple[dict | None, str | None]:
        """
        Ejecuta mantenimiento.fn_buscar_usuario(%s) en PostgreSQL.
        Retorna: (usuario_dict_o_none, error_o_none)
        """
        nickname_limpio = (nickname or "").strip()
        if not nickname_limpio:
            return None, "Debes proporcionar un nickname válido."

        try:
            with self.conexion_bd as bd:
                conn = bd.obtener_conexion()
                with conn.cursor() as cur:
                    cur.execute(
                        "SELECT nickname, nombre FROM mantenimiento.fn_buscar_usuario(%s)",
                        (nickname_limpio,),
                    )
                    fila = cur.fetchone()
                    return fila, None
        except PsycopgError as e:
            return None, self._extraer_mensaje_error(e)
        except Exception as e:
            return None, f"Error de conexión con la base de datos: {e}"

    # ==========================================
    # 2. PRODUCTOS
    # ==========================================
    def consultar_productos(self, clave: str | None = None) -> tuple[list[dict], str | None]:
        """
        Ejecuta "Inventarios".fn_consultar_productos(%s) en PostgreSQL.
        Si clave es None o vacía, consulta todos los productos; si se indica, filtra por clave.
        Retorna: (lista_de_productos, error_o_none)
        """
        clave_limpia = (clave or "").strip()
        parametro_clave = clave_limpia if clave_limpia else None

        try:
            with self.conexion_bd as bd:
                conn = bd.obtener_conexion()
                with conn.cursor() as cur:
                    cur.execute(
                        "SELECT clave, descripcion, unidad, precio, existencia "
                        'FROM "Inventarios".fn_consultar_productos(%s)',
                        (parametro_clave,),
                    )
                    filas = cur.fetchall()

            productos = []
            for fila in filas:
                productos.append({
                    "clave": (fila["clave"] or "").strip(),
                    "descripcion": fila["descripcion"],
                    "unidad": (fila["unidad"] or "").strip(),
                    "precio": self._normalizar_precio_money(fila["precio"]),
                    "precio_raw": fila["precio"],
                    "existencia": int(fila["existencia"]) if fila["existencia"] is not None else 0,
                })

            return productos, None
        except PsycopgError as e:
            return [], self._extraer_mensaje_error(e)
        except Exception as e:
            return [], f"Error al consultar productos en la base de datos: {e}"

    def buscar_producto(self, clave: str | None = None) -> tuple[list[dict], str | None]:
        """Consulta uno o todos los productos usando fn_consultar_productos."""
        return self.consultar_productos(clave=clave)

    def agregar_producto(self, *args, **kwargs):
        raise NotImplementedError("El registro de productos aún no está implementado.")

    def modificar_producto(self, *args, **kwargs):
        raise NotImplementedError("La modificación de productos aún no está implementada.")

    def eliminar_producto(self, *args, **kwargs):
        raise NotImplementedError("La eliminación de productos aún no está implementada.")


# Funciones directas opcionales
_operaciones_default = OperacionesBD()


def buscar_usuario_por_nickname(nickname: str) -> tuple[dict | None, str | None]:
    return _operaciones_default.buscar_usuario_por_nickname(nickname)


def consultar_productos(clave: str | None = None) -> tuple[list[dict], str | None]:
    return _operaciones_default.consultar_productos(clave=clave)