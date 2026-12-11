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
    # 2. PRODUCTOS (RESERVADOS PARA DESPUÉS)
    # ==========================================
    def buscar_producto(self, *args, **kwargs):
        raise NotImplementedError("La búsqueda de productos aún no está implementada.")

    def agregar_producto(self, *args, **kwargs):
        raise NotImplementedError("El registro de productos aún no está implementado.")

    def modificar_producto(self, *args, **kwargs):
        raise NotImplementedError("La modificación de productos aún no está implementada.")

    def eliminar_producto(self, *args, **kwargs):
        raise NotImplementedError("La eliminación de productos aún no está implementada.")


# Función directa opcional por si prefieres importarla suelta
_operaciones_default = OperacionesBD()


def buscar_usuario_por_nickname(nickname: str) -> tuple[dict | None, str | None]:
    return _operaciones_default.buscar_usuario_por_nickname(nickname)