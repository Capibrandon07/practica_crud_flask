import math
import re

from flask import Flask, abort, flash, redirect, render_template, request, url_for

import db

app = Flask(__name__)
app.secret_key = "clave-solo-para-la-practica"

PATRON_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
POR_PAGINA = 5


def validar_carrera(datos, id=0):
    errores = []
    if not datos["nombre"]:
        errores.append("El nombre es obligatorio.")
    elif len(datos["nombre"]) > 100:
        errores.append("El nombre no puede superar los 100 caracteres.")
    elif db.existe_nombre_carrera(datos["nombre"], id):
        errores.append("Ya existe una carrera con ese nombre.")
    if len(datos["descripcion"]) > 255:
        errores.append("La descripción no puede superar los 255 caracteres.")
    return errores

def validar_estudiante(datos, id=0):
    errores = []
    for campo, maximo in (("nombre", 80), ("apellido", 80)):
        if not datos[campo]:
            errores.append(f"El {campo} es obligatorio.")
        elif len(datos[campo]) > maximo:
            errores.append(f"El {campo} no puede superar los {maximo} caracteres.")
    correo = datos["correo"]
    if not correo:
        errores.append("El correo es obligatorio.")
    elif len(correo) > 120:
        errores.append("El correo no puede superar los 120 caracteres.")
    elif not PATRON_CORREO.match(correo):
        errores.append("El correo no tiene un formato válido.")
    elif db.existe_correo(correo, id):
        errores.append("Ya existe un estudiante con ese correo.")
    carrera_id = datos["carrera_id"]
    if not carrera_id:
        errores.append("Debe elegir una carrera.")
    elif not carrera_id.isdecimal() or not db.obtener_carrera(int(carrera_id)):
        errores.append("La carrera elegida no existe.")
    return errores

def leer_formulario(*campos):
    return {campo: request.form.get(campo, "").strip() for campo in campos}

def mostrar_errores(errores):
    for error in errores:
        flash(error, "danger")


@app.route("/")
def inicio():
    return redirect(url_for("listar_carreras"))

@app.route("/carreras")
def listar_carreras():
    return render_template("carreras/lista.html", carreras=db.obtener_carreras())

@app.route("/carreras/<int:id>")
def detalle_carrera(id):
    carrera = db.obtener_carrera(id)
    if not carrera:
        abort(404)
    return render_template("carreras/detalle.html", carrera=carrera, estudiantes=db.obtener_estudiantes_de_carrera(id))


@app.route("/carreras/nueva", methods=["GET", "POST"])
def crear_carrera():
    datos = {"nombre": "", "descripcion": ""}
    if request.method == "POST":
        datos = leer_formulario("nombre", "descripcion")
        errores = validar_carrera(datos)
        if not errores:
            try:
                db.insertar_carrera(datos["nombre"], datos["descripcion"])
                flash("Carrera creada correctamente.", "success")
                return redirect(url_for("listar_carreras"))
            except db.ErrorBD:
                errores = ["No se pudo guardar la carrera."]
        mostrar_errores(errores)
    return render_template("carreras/form.html", carrera=datos, titulo="Nueva carrera")


@app.route("/carreras/<int:id>/editar", methods=["GET", "POST"])
def editar_carrera(id):
    carrera = db.obtener_carrera(id)
    if not carrera:
        abort(404)
    if request.method == "POST":
        carrera = leer_formulario("nombre", "descripcion")
        errores = validar_carrera(carrera, id)
        if not errores:
            try:
                db.actualizar_carrera(id, carrera["nombre"], carrera["descripcion"])
                flash("Carrera actualizada correctamente.", "success")
                return redirect(url_for("listar_carreras"))
            except db.ErrorBD:
                errores = ["No se pudo actualizar la carrera."]
        mostrar_errores(errores)
    return render_template("carreras/form.html", carrera=carrera, titulo="Editar carrera")


@app.route("/carreras/<int:id>/eliminar", methods=["POST"])
def eliminar_carrera(id):
    if not db.obtener_carrera(id):
        abort(404)
    advertencia = "No se puede eliminar la carrera porque tiene estudiantes."
    if db.contar_estudiantes_de_carrera(id) > 0:
        flash(advertencia, "warning")
    else:
        try:
            db.borrar_carrera(id)
            flash("Carrera eliminada correctamente.", "success")
        except db.ErrorIntegridad:
            flash(advertencia, "warning")
        except db.ErrorBD:
            flash("No se pudo eliminar la carrera.", "danger")
    return redirect(url_for("listar_carreras"))


@app.route("/estudiantes")
def listar_estudiantes():
    busqueda = request.args.get("q", "").strip()
    carrera_id = request.args.get("carrera", type=int)
    pagina = request.args.get("pagina", 1, type=int)

    total = db.contar_estudiantes(busqueda, carrera_id)
    total_paginas = max(1, math.ceil(total / POR_PAGINA))
    pagina = min(max(pagina, 1), total_paginas)
    estudiantes = db.obtener_estudiantes(
        busqueda, carrera_id, POR_PAGINA, (pagina - 1) * POR_PAGINA)

    return render_template("estudiantes/lista.html", estudiantes=estudiantes, carreras=db.obtener_carreras(), busqueda=busqueda, carrera_id=carrera_id, pagina=pagina, total_paginas=total_paginas, total=total)


def formulario_estudiante(datos, titulo):
    return render_template("estudiantes/form.html", estudiante=datos, carreras=db.obtener_carreras(), titulo=titulo)


@app.route("/estudiantes/nuevo", methods=["GET", "POST"])
def crear_estudiante():
    datos = {"nombre": "", "apellido": "", "correo": "", "carrera_id": ""}
    if request.method == "POST":
        datos = leer_formulario("nombre", "apellido", "correo", "carrera_id")
        errores = validar_estudiante(datos)
        if not errores:
            try:
                db.insertar_estudiante(datos["nombre"], datos["apellido"], datos["correo"], int(datos["carrera_id"]))
                flash("Estudiante creado correctamente.", "success")
                return redirect(url_for("listar_estudiantes"))
            except db.ErrorBD:
                errores = ["No se pudo guardar el estudiante."]
        mostrar_errores(errores)
    return formulario_estudiante(datos, "Nuevo estudiante")

@app.route("/estudiantes/<int:id>/editar", methods=["GET", "POST"])
def editar_estudiante(id):
    estudiante = db.obtener_estudiante(id)
    if not estudiante:
        abort(404)
    if request.method == "POST":
        estudiante = leer_formulario("nombre", "apellido", "correo", "carrera_id")
        errores = validar_estudiante(estudiante, id)
        if not errores:
            try:
                db.actualizar_estudiante(
                    id, estudiante["nombre"], estudiante["apellido"],
                    estudiante["correo"], int(estudiante["carrera_id"]))
                flash("Estudiante actualizado correctamente.", "success")
                return redirect(url_for("listar_estudiantes"))
            except db.ErrorBD:
                errores = ["No se pudo actualizar el estudiante."]
        mostrar_errores(errores)
    return formulario_estudiante(estudiante, "Editar estudiante")

@app.route("/estudiantes/<int:id>/eliminar", methods=["POST"])
def eliminar_estudiante(id):
    if not db.obtener_estudiante(id):
        abort(404)
    try:
        db.borrar_estudiante(id)
        flash("Estudiante eliminado correctamente.", "success")
    except db.ErrorBD:
        flash("No se pudo eliminar el estudiante.", "danger")
    return redirect(url_for("listar_estudiantes"))

@app.errorhandler(404)
def pagina_no_encontrada(error):
    return render_template("404.html"), 404


if __name__ == "__main__":
    app.run(debug=True)