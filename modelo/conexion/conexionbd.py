import os
from pathlib import Path
from dotenv import load_dotenv
import psycopg
from psycopg import OperationalError
from psycopg.rows import dict_row


class ConexionBD:
    def __init__(self, ruta_env: str | Path | None = None):
        self.conexion = None
        self.ultimo_error = None
        self.ruta_env = Path(ruta_env) if ruta_env else None

    def _localizar_env(self) -> Path | None:
        """Busca el archivo .env en rutas probables del proyecto si no se pasa una explícita."""
        if self.ruta_env and self.ruta_env.exists():
            return self.ruta_env

        archivo_actual = Path(__file__).resolve()
        candidatos = [
            Path.cwd() / ".env",
            archivo_actual.parent / ".env",
        ]
        # Agrega carpetas padre hasta un máximo de 4 niveles sin lanzar IndexError
        for padre in archivo_actual.parents[:4]:
            candidatos.append(padre / ".env")

        for ruta in candidatos:
            if ruta.is_file():
                return ruta
        return None

    def conectar(self) -> bool:
        self.ultimo_error = None
        try:
            env_encontrado = self._localizar_env()
            if env_encontrado:
                load_dotenv(env_encontrado, override=True)
            else:
                load_dotenv(override=True)

            host = os.environ["DB_HOST"].strip()
            port = os.environ.get("DB_PORT", "5432").strip()
            dbname = os.environ["DB_NAME"].strip()
            user = os.environ["DB_USER"].strip()
            password = os.environ["DB_PASSWORD"].strip()

            self.conexion = psycopg.connect(
                host=host,
                port=int(port),
                dbname=dbname,
                user=user,
                password=password,
                connect_timeout=3,
                row_factory=dict_row,
            )
            return True

        except KeyError as e:
            self.ultimo_error = f"Falta la variable de entorno {e} en el archivo .env."
            return False
        except ValueError:
            self.ultimo_error = "El puerto DB_PORT en .env no es un número válido."
            return False
        except OperationalError as e:
            self.ultimo_error = f"No se pudo conectar o autenticar en PostgreSQL: {e}"
            return False
        except Exception as e:
            self.ultimo_error = f"Error inesperado al conectar: {e}"
            return False

    def commit(self):
        if self.conexion:
            self.conexion.commit()

    def rollback(self):
        if self.conexion:
            self.conexion.rollback()

    def desconectar(self):
        if self.conexion:
            try:
                self.conexion.close()
            finally:
                self.conexion = None

    def obtener_conexion(self):
        return self.conexion

    def obtener_ultimo_error(self) -> str:
        return self.ultimo_error or "Error desconocido al conectar a la base de datos."

    def __enter__(self):
        if not self.conectar():
            raise OperationalError(self.obtener_ultimo_error())
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.conexion:
            try:
                if exc_type is not None:
                    self.conexion.rollback()
                else:
                    self.conexion.commit()
            finally:
                self.desconectar()
        return False