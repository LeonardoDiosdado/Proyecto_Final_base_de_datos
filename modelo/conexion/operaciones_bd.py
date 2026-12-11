from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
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
        if isinstance(valor_precio, (int, float, Decimal)):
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

    def agregar_producto(
        self,
        clave: str,
        descripcion: str,
        unidad: str,
        precio: float | int | str | Decimal = 0,
        existencia: int | str = 0,
    ) -> tuple[bool, str | None]:
        """
        Ejecuta el procedimiento almacenado "Inventarios".sp_insertar_producto en PostgreSQL.
        Retorna: (exito_bool, mensaje_error_o_none)
        """
        clave_limpia = (clave or "").strip()
        descripcion_limpia = (descripcion or "").strip()
        unidad_limpia = (unidad or "").strip()

        if not clave_limpia:
            return False, "La clave del producto es obligatoria."
        if len(clave_limpia) > 6:
            return False, "La clave no puede exceder los 6 caracteres."
        if not descripcion_limpia:
            return False, "La descripción del producto no puede estar vacía."
        if len(descripcion_limpia) > 80:
            return False, "La descripción no puede exceder los 80 caracteres."
        if not unidad_limpia:
            return False, "La unidad es obligatoria."
        if len(unidad_limpia) > 10:
            return False, "La unidad no puede exceder los 10 caracteres."

        try:
            precio_base = self._normalizar_precio_money(precio)
            precio_decimal = Decimal(str(precio_base)).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            if precio_decimal < Decimal("0.00"):
                return False, "El precio no puede ser negativo."
        except (InvalidOperation, ValueError, TypeError):
            return False, "El precio ingresado no es válido."

        try:
            existencia_num = int(existencia)
            if existencia_num < 0:
                return False, "La existencia no puede ser negativa."
        except (ValueError, TypeError):
            return False, "La existencia debe ser un número entero válido."

        try:
            with self.conexion_bd as bd:
                conn = bd.obtener_conexion()
                with conn.cursor() as cur:
                    cur.execute(
                        'CALL "Inventarios".sp_insertar_producto(%s, %s, %s, (%s::numeric)::money, %s)',
                        (
                            clave_limpia,
                            descripcion_limpia,
                            unidad_limpia,
                            precio_decimal,
                            existencia_num,
                        ),
                    )
                conn.commit()
            return True, None
        except PsycopgError as e:
            return False, self._extraer_mensaje_error(e)
        except Exception as e:
            return False, f"Error al registrar el producto en la base de datos: {e}"

    def modificar_producto(
        self,
        clave: str,
        descripcion: str | None = None,
        unidad: str | None = None,
        precio: float | int | str | Decimal | None = None,
        existencia: int | str | None = None,
    ) -> tuple[bool, str | None]:
        """
        Ejecuta el procedimiento almacenado "Inventarios".sp_modificar_producto en PostgreSQL.
        Retorna: (exito_bool, mensaje_error_o_none)
        """
        clave_limpia = (clave or "").strip()
        if not clave_limpia:
            return False, "La clave del producto es obligatoria para modificar."
        if len(clave_limpia) > 6:
            return False, "La clave no puede exceder los 6 caracteres."

        desc_param = None
        if descripcion is not None:
            desc_limpia = descripcion.strip()
            if not desc_limpia:
                return False, "La descripción del producto no puede quedar vacía."
            if len(desc_limpia) > 80:
                return False, "La descripción no puede exceder los 80 caracteres."
            desc_param = desc_limpia

        unidad_param = None
        if unidad is not None:
            unidad_limpia = unidad.strip()
            if not unidad_limpia:
                return False, "La unidad no puede quedar vacía."
            if len(unidad_limpia) > 10:
                return False, "La unidad no puede exceder los 10 caracteres."
            unidad_param = unidad_limpia

        precio_param = None
        if precio is not None and str(precio).strip() != "":
            try:
                precio_base = self._normalizar_precio_money(precio)
                precio_decimal = Decimal(str(precio_base)).quantize(
                    Decimal("0.01"), rounding=ROUND_HALF_UP
                )
                if precio_decimal < Decimal("0.00"):
                    return False, "El precio no puede ser negativo."
                precio_param = precio_decimal
            except (InvalidOperation, ValueError, TypeError):
                return False, "El precio ingresado no es válido."

        existencia_param = None
        if existencia is not None and str(existencia).strip() != "":
            try:
                existencia_num = int(existencia)
                if existencia_num < 0:
                    return False, "La existencia no puede ser negativa."
                existencia_param = existencia_num
            except (ValueError, TypeError):
                return False, "La existencia debe ser un número entero válido."

        try:
            existentes, error_consulta = self.consultar_productos(clave_limpia)
            if error_consulta:
                return False, error_consulta
            if not existentes:
                return False, f"No se encontró ningún producto con la clave '{clave_limpia}'."

            with self.conexion_bd as bd:
                conn = bd.obtener_conexion()
                with conn.cursor() as cur:
                    cur.execute(
                        'CALL "Inventarios".sp_modificar_producto('
                        "%s, %s, %s, CASE WHEN %s IS NULL THEN NULL ELSE (%s::numeric)::money END, %s"
                        ")",
                        (
                            clave_limpia,
                            desc_param,
                            unidad_param,
                            precio_param,
                            precio_param,
                            existencia_param,
                        ),
                    )
                conn.commit()
            return True, None
        except PsycopgError as e:
            return False, self._extraer_mensaje_error(e)
        except Exception as e:
            return False, f"Error al modificar el producto en la base de datos: {e}"

    def eliminar_producto(self, clave: str) -> tuple[bool, str | None]:
        """
        Ejecuta el procedimiento almacenado "Inventarios".sp_eliminar_producto(%s) en PostgreSQL.
        Retorna: (exito_bool, mensaje_error_o_none)
        """
        clave_limpia = (clave or "").strip()
        if not clave_limpia:
            return False, "Debes proporcionar la clave del producto a eliminar."
        if len(clave_limpia) > 6:
            return False, "La clave no puede exceder los 6 caracteres."

        try:
            existentes, error_consulta = self.consultar_productos(clave_limpia)
            if error_consulta:
                return False, error_consulta
            if not existentes:
                return False, f"No se encontró ningún producto con la clave '{clave_limpia}'."

            with self.conexion_bd as bd:
                conn = bd.obtener_conexion()
                with conn.cursor() as cur:
                    cur.execute(
                        'CALL "Inventarios".sp_eliminar_producto(%s)',
                        (clave_limpia,),
                    )
                conn.commit()
            return True, None
        except PsycopgError as e:
            return False, self._extraer_mensaje_error(e)
        except Exception as e:
            return False, f"Error al eliminar el producto en la base de datos: {e}"


# Funciones directas opcionales
_operaciones_default = OperacionesBD()


def buscar_usuario_por_nickname(nickname: str) -> tuple[dict | None, str | None]:
    return _operaciones_default.buscar_usuario_por_nickname(nickname)


def consultar_productos(clave: str | None = None) -> tuple[list[dict], str | None]:
    return _operaciones_default.consultar_productos(clave=clave)


def agregar_producto(
    clave: str,
    descripcion: str,
    unidad: str,
    precio: float | int | str | Decimal = 0,
    existencia: int | str = 0,
) -> tuple[bool, str | None]:
    return _operaciones_default.agregar_producto(
        clave=clave,
        descripcion=descripcion,
        unidad=unidad,
        precio=precio,
        existencia=existencia,
    )


def modificar_producto(
    clave: str,
    descripcion: str | None = None,
    unidad: str | None = None,
    precio: float | int | str | Decimal | None = None,
    existencia: int | str | None = None,
) -> tuple[bool, str | None]:
    return _operaciones_default.modificar_producto(
        clave=clave,
        descripcion=descripcion,
        unidad=unidad,
        precio=precio,
        existencia=existencia,
    )


def eliminar_producto(clave: str) -> tuple[bool, str | None]:
    return _operaciones_default.eliminar_producto(clave=clave)