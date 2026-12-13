import os
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from modelo.conexion.operaciones_bd import (
    buscar_usuario_por_nickname,
    consultar_productos,
    agregar_producto,
    modificar_producto as bd_modificar_producto,
    eliminar_producto as bd_eliminar_producto,
)

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "clave-secreta-patinzky-cambiar")


def requiere_sesion(vista):
    @wraps(vista)
    def decorada(*args, **kwargs):
        if "usuario" not in session:
            return redirect(url_for("login"))
        return vista(*args, **kwargs)
    return decorada


def _procesar_creacion_producto():
    datos = {
        "clave": (request.form.get("clave") or "").strip(),
        "descripcion": (request.form.get("descripcion") or "").strip(),
        "unidad": (request.form.get("unidad") or "").strip(),
        "precio": (request.form.get("precio") or "").strip(),
        "existencia": (request.form.get("existencia") or "").strip(),
    }
    errores = {}

    if not datos["clave"]:
        errores["clave"] = "La clave del producto es obligatoria."
    elif len(datos["clave"]) > 6:
        errores["clave"] = "La clave no puede exceder los 6 caracteres."

    if not datos["descripcion"]:
        errores["descripcion"] = "La descripción del producto es obligatoria."
    elif len(datos["descripcion"]) > 80:
        errores["descripcion"] = "La descripción no puede exceder los 80 caracteres."

    if not datos["unidad"]:
        errores["unidad"] = "La unidad es obligatoria."
    elif len(datos["unidad"]) > 10:
        errores["unidad"] = "La unidad no puede exceder los 10 caracteres."

    precio_val = 0.0
    if datos["precio"] == "":
        errores["precio"] = "El precio es obligatorio."
    else:
        try:
            precio_val = float(datos["precio"])
            if precio_val < 0:
                errores["precio"] = "El precio no puede ser negativo."
            elif precio_val > 99999999.99:
                errores["precio"] = "El precio excede el límite permitido."
        except ValueError:
            errores["precio"] = "Ingresa un precio numérico válido."

    existencia_val = 0
    if datos["existencia"] == "":
        errores["existencia"] = "La existencia es obligatoria."
    else:
        try:
            existencia_val = int(datos["existencia"])
            if existencia_val < 0:
                errores["existencia"] = "La existencia no puede ser negativa."
        except ValueError:
            errores["existencia"] = "La existencia debe ser un número entero válido."

    if errores:
        return render_template(
            "crea_producto.html",
            errores=errores,
            datos=datos,
        )

    exito, error_bd = agregar_producto(
        clave=datos["clave"],
        descripcion=datos["descripcion"],
        unidad=datos["unidad"],
        precio=precio_val,
        existencia=existencia_val,
    )

    if not exito:
        return render_template(
            "crea_producto.html",
            error_general=error_bd or "No se pudo guardar el producto en la base de datos.",
            datos=datos,
        )

    return render_template(
        "crea_producto.html",
        mensaje_exito=f"Producto '{datos['clave']}' registrado correctamente en el inventario.",
        datos={},
    )


def _procesar_modificacion_producto():
    productos, error_lista = consultar_productos()

    datos = {
        "clave": (request.form.get("clave") or "").strip(),
        "descripcion": (request.form.get("descripcion") or "").strip(),
        "unidad": (request.form.get("unidad") or "").strip(),
        "precio": (request.form.get("precio") or "").strip(),
        "existencia": (request.form.get("existencia") or "").strip(),
    }
    errores = {}

    if not datos["clave"]:
        errores["clave"] = "La clave del producto es obligatoria para modificar."
    elif len(datos["clave"]) > 6:
        errores["clave"] = "La clave no puede exceder los 6 caracteres."

    if not datos["descripcion"]:
        errores["descripcion"] = "La descripción del producto es obligatoria."
    elif len(datos["descripcion"]) > 80:
        errores["descripcion"] = "La descripción no puede exceder los 80 caracteres."

    if not datos["unidad"]:
        errores["unidad"] = "La unidad es obligatoria."
    elif len(datos["unidad"]) > 10:
        errores["unidad"] = "La unidad no puede exceder los 10 caracteres."

    precio_val = None
    if datos["precio"] == "":
        errores["precio"] = "El precio es obligatorio."
    else:
        try:
            precio_val = float(datos["precio"])
            if precio_val < 0:
                errores["precio"] = "El precio no puede ser negativo."
            elif precio_val > 99999999.99:
                errores["precio"] = "El precio excede el límite permitido."
        except ValueError:
            errores["precio"] = "Ingresa un precio numérico válido."

    existencia_val = None
    if datos["existencia"] == "":
        errores["existencia"] = "La existencia es obligatoria."
    else:
        try:
            existencia_val = int(datos["existencia"])
            if existencia_val < 0:
                errores["existencia"] = "La existencia no puede ser negativa."
        except ValueError:
            errores["existencia"] = "La existencia debe ser un número entero válido."

    if errores:
        return render_template(
            "modificar_producto.html",
            producto=datos,
            productos=productos,
            clave_buscada=datos["clave"],
            errores=errores,
            error_general=error_lista,
        )

    exito, error_bd = bd_modificar_producto(
        clave=datos["clave"],
        descripcion=datos["descripcion"],
        unidad=datos["unidad"],
        precio=precio_val,
        existencia=existencia_val,
    )

    if not exito:
        return render_template(
            "modificar_producto.html",
            producto=datos,
            productos=productos,
            clave_buscada=datos["clave"],
            errores={},
            error_general=error_bd or "No se pudo modificar el producto en la base de datos.",
        )

    productos_actualizados, _ = consultar_productos()
    return render_template(
        "modificar_producto.html",
        producto={},
        productos=productos_actualizados,
        clave_buscada="",
        errores={},
        mensaje_exito=f"Producto '{datos['clave']}' actualizado correctamente en el inventario.",
    )


def _render_vista_eliminar(
    clave_buscada: str = "",
    error_clave: str | None = None,
    error_general: str | None = None,
    mensaje_exito: str | None = None,
):
    producto_encontrado = None
    if clave_buscada and not error_clave and not mensaje_exito:
        encontrados, error_consulta = consultar_productos(clave_buscada)
        if error_consulta:
            error_general = error_consulta
        elif encontrados:
            producto_encontrado = encontrados[0]

    return render_template(
        "eliminar_producto.html",
        clave_buscada=clave_buscada,
        error_clave=error_clave,
        error_general=error_general,
        mensaje_exito=mensaje_exito,
        producto=producto_encontrado,
    )


def _procesar_eliminacion_producto():
    clave = (request.form.get("clave") or "").strip()
    if not clave:
        return _render_vista_eliminar(
            clave_buscada="",
            error_clave="Debes ingresar o seleccionar la clave del producto a eliminar.",
        )
    if len(clave) > 6:
        return _render_vista_eliminar(
            clave_buscada=clave,
            error_clave="La clave no puede exceder los 6 caracteres.",
        )

    exito, error_bd = bd_eliminar_producto(clave)
    if not exito:
        return _render_vista_eliminar(
            clave_buscada=clave,
            error_general=error_bd or "No se pudo eliminar el producto en la base de datos.",
        )

    return _render_vista_eliminar(
        clave_buscada="",
        mensaje_exito=f"Producto con clave '{clave}' eliminado permanentemente del inventario.",
    )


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


@app.route("/crea_producto", methods=["GET", "POST"])
@requiere_sesion
def crea_producto():
    if request.method == "POST":
        return _procesar_creacion_producto()
    return render_template("crea_producto.html", datos={}, errores={})


@app.route("/productos/crear", methods=["POST"])
@requiere_sesion
def crear_producto_post():
    return _procesar_creacion_producto()


@app.route("/modificar_producto", methods=["GET", "POST"])
@requiere_sesion
def modificar_producto():
    if request.method == "POST":
        return _procesar_modificacion_producto()

    clave_buscada = (request.args.get("clave") or "").strip()
    productos, error_bd = consultar_productos()
    producto_seleccionado = {}
    error_general = error_bd

    if clave_buscada:
        encontrados, error_busqueda = consultar_productos(clave_buscada)
        if error_busqueda:
            error_general = error_busqueda
        elif encontrados:
            producto_seleccionado = encontrados[0]
        else:
            error_general = f"No se encontró ningún producto con la clave '{clave_buscada}'."

    return render_template(
        "modificar_producto.html",
        producto=producto_seleccionado,
        productos=productos,
        clave_buscada=clave_buscada,
        errores={},
        error_general=error_general,
    )


@app.route("/productos/modificar", methods=["GET", "POST"])
@requiere_sesion
def procesar_modificacion_producto_ruta():
    if request.method == "POST":
        return _procesar_modificacion_producto()
    clave_buscada = (request.args.get("clave") or "").strip()
    return redirect(
        url_for("modificar_producto", clave=clave_buscada)
        if clave_buscada
        else url_for("modificar_producto")
    )


@app.route("/eliminar_producto", methods=["GET", "POST"])
@requiere_sesion
def eliminar_producto():
    if request.method == "POST":
        return _procesar_eliminacion_producto()

    clave_buscada = (request.args.get("clave") or "").strip()
    error_clave = None
    if request.args and not clave_buscada:
        error_clave = "Debes ingresar la clave del producto para buscarlo."
    elif len(clave_buscada) > 6:
        error_clave = "La clave no puede exceder los 6 caracteres."

    return _render_vista_eliminar(
        clave_buscada=clave_buscada,
        error_clave=error_clave,
    )


@app.route("/productos/eliminar", methods=["GET", "POST"])
@requiere_sesion
def procesar_eliminacion_producto_ruta():
    if request.method == "POST":
        return _procesar_eliminacion_producto()
    clave_buscada = (request.args.get("clave") or "").strip()
    return redirect(
        url_for("eliminar_producto", clave=clave_buscada)
        if clave_buscada
        else url_for("eliminar_producto")
    )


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


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(debug=True, port=5050, host="0.0.0.0")