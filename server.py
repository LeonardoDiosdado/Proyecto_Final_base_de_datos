from flask import Flask, render_template, request, redirect
app=Flask(__name__)

@app.route('/')
def index():
    return render_template('index.html') 

@app.route('/ver_productos')
def ver_productos():
    return render_template('ver_productos.html')

@app.route('/crea_producto')
def crea_producto():
    return render_template('crea_producto.html')


@app.route('/modificar_producto')
def modificar_producto():
    return render_template('modificar_producto.html')

@app.route('/eliminar_producto')
def eliminar_producto():
    return render_template('eliminar_producto.html')

@app.route('/login')
def login():
    return render_template('login.html')

if __name__ == '__main__':
    app.run(debug=True, port=5050, host='0.0.0.0')