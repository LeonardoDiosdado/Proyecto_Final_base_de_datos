import os
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from modelo.conexion.operaciones_bd import buscar_usuario_por_nickname, consultar_productos

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "clave-secreta-patinzky-cambiar")


def requiere_sesion(vista):
    @wraps(vista)
    def decorada(*args, **kwargs):
        if "usuario" not in session:
            return redirect(url_for("login"))
        return vista(*args, **kwargs)
    return decorada


@app.route("/")
@requiere_sesion
def index():
    return render_template("index.html")


@app.route("/ver_productos")
@requiere_sesion
def ver_productos():
    clave_buscada = (request.args.get("clave") or request.args.get("q") or "").strip()
    productos, error_bd = consultar_productos(clave_buscada if clave_buscada else None)

    return render_template(
        "ver_productos.html",
        productos=productos,
        clave_buscada=clave_buscada,
        error_bd=error_bd,
    )


@app.route("/api/productos")
@requiere_sesion
def api_productos():
    clave_buscada = (request.args.get("clave") or "").strip()
    productos, error_bd = consultar_productos(clave_buscada if clave_buscada else None)

    if error_bd:
        return jsonify({"ok": False, "error": error_bd, "productos": []}), 500

    return jsonify({"ok": True, "productos": productos})


@app.route("/crea_producto")
@requiere_sesion
def crea_producto():
    return render_template("crea_producto.html")


@app.route("/modificar_producto")
@requiere_sesion
def modificar_producto():
    return render_template("modificar_producto.html")


@app.route("/eliminar_producto")
@requiere_sesion
def eliminar_producto():
    return render_template("eliminar_producto.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        usuario_ingresado = request.form.get("usuario", "").strip()
        contrasena = request.form.get("contrasena", "")

        errores = {}
        if not usuario_ingresado:
            errores["usuario"] = "Debes ingresar tu nombre de usuario."
        if not contrasena:
            errores["contrasena"] = "Debes ingresar tu contraseña."

        if errores:
            return render_template(
                "login.html",
                errores=errores,
                usuario_ingresado=usuario_ingresado,
            )

        usuario_bd, error_bd = buscar_usuario_por_nickname(usuario_ingresado)

        if error_bd:
            return render_template(
                "login.html",
                error_login=error_bd,
                usuario_ingresado=usuario_ingresado,
            )

        if not usuario_bd:
            return render_template(
                "login.html",
                error_login="El nombre de usuario o la contraseña son incorrectos.",
                usuario_ingresado=usuario_ingresado,
            )

        session["usuario"] = usuario_bd["nickname"]
        session["nombre_usuario"] = usuario_bd["nombre"]
        return redirect(url_for("index"))

    return render_template("login.html")


if __name__ == "__main__":
    app.run(debug=True, port=5050, host="0.0.0.0")