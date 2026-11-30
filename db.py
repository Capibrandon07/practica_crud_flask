import mysql.connector

ErrorBD = mysql.connector.Error
ErrorIntegridad = mysql.connector.IntegrityError

CONFIG = {
    "host": "127.0.0.1",
    "port": 3306,
    "user": "root",
    "password": "",
    "database": "academico",
}

def conectar():
    return mysql.connector.connect(**CONFIG)


def ejecutar(sql, parametros=(), uno=False, todos=False):
    conexion = conectar()
    cursor = None
    try:
        cursor = conexion.cursor(dictionary=True)
        cursor.execute(sql, parametros)
        if uno:
            resultado = cursor.fetchone()
        elif todos:
            resultado = cursor.fetchall()
        else:
            resultado = cursor.rowcount
        conexion.commit()
        return resultado
    except Exception:
        conexion.rollback()
        raise
    finally:
        if cursor is not None:
            cursor.close()
        conexion.close()


def obtener_carreras():
    return ejecutar(
        """SELECT c.id, c.nombre, c.descripcion, COUNT(e.id) AS total
           FROM carreras c
           LEFT JOIN estudiantes e ON e.carrera_id = c.id
           GROUP BY c.id, c.nombre, c.descripcion
           ORDER BY c.nombre""",
        todos=True,
    )


def obtener_carrera(id):
    return ejecutar(
        "SELECT id, nombre, descripcion FROM carreras WHERE id = %s",
        (id,), uno=True,
    )


def existe_nombre_carrera(nombre, excluir_id=0):
    fila = ejecutar(
        "SELECT id FROM carreras WHERE nombre = %s AND id <> %s",
        (nombre, excluir_id), uno=True,
    )
    return fila is not None


def insertar_carrera(nombre, descripcion):
    ejecutar(
        "INSERT INTO carreras (nombre, descripcion) VALUES (%s, %s)",
        (nombre, descripcion),
    )


def actualizar_carrera(id, nombre, descripcion):
    ejecutar(
        "UPDATE carreras SET nombre = %s, descripcion = %s WHERE id = %s",
        (nombre, descripcion, id),
    )


def borrar_carrera(id):
    ejecutar("DELETE FROM carreras WHERE id = %s", (id,))


def contar_estudiantes_de_carrera(carrera_id):
    fila = ejecutar(
        "SELECT COUNT(*) AS total FROM estudiantes WHERE carrera_id = %s",
        (carrera_id,), uno=True,
    )
    return fila["total"]


def obtener_estudiantes_de_carrera(carrera_id):
    return ejecutar(
        """SELECT id, nombre, apellido, correo FROM estudiantes
           WHERE carrera_id = %s ORDER BY apellido, nombre""",
        (carrera_id,), todos=True,
    )


def _filtros(busqueda, carrera_id):
    condiciones = []
    parametros = []
    if busqueda:
        texto = (busqueda.replace("\\", "\\\\")
                 .replace("%", "\\%").replace("_", "\\_"))
        patron = f"%{texto}%"
        condiciones.append("(e.apellido LIKE %s OR e.correo LIKE %s)")
        parametros += [patron, patron]
    if carrera_id:
        condiciones.append("e.carrera_id = %s")
        parametros.append(carrera_id)
    where = " WHERE " + " AND ".join(condiciones) if condiciones else ""
    return where, parametros


def contar_estudiantes(busqueda="", carrera_id=None):
    where, parametros = _filtros(busqueda, carrera_id)
    fila = ejecutar(
        "SELECT COUNT(*) AS total FROM estudiantes e" + where,
        tuple(parametros), uno=True,
    )
    return fila["total"]


def obtener_estudiantes(busqueda="", carrera_id=None, limite=5, desplazamiento=0):
    where, parametros = _filtros(busqueda, carrera_id)
    sql = ("""SELECT e.id, e.nombre, e.apellido, e.correo, e.carrera_id,
                     c.nombre AS carrera
              FROM estudiantes e
              INNER JOIN carreras c ON c.id = e.carrera_id"""
           + where
           + " ORDER BY e.apellido, e.nombre, e.id LIMIT %s OFFSET %s")
    return ejecutar(sql, tuple(parametros + [limite, desplazamiento]), todos=True)


def obtener_estudiante(id):
    return ejecutar(
        """SELECT id, nombre, apellido, correo, carrera_id
           FROM estudiantes WHERE id = %s""",
        (id,), uno=True,
    )


def existe_correo(correo, excluir_id=0):
    fila = ejecutar(
        "SELECT id FROM estudiantes WHERE correo = %s AND id <> %s",
        (correo, excluir_id), uno=True,
    )
    return fila is not None


def insertar_estudiante(nombre, apellido, correo, carrera_id):
    ejecutar(
        """INSERT INTO estudiantes (nombre, apellido, correo, carrera_id)
           VALUES (%s, %s, %s, %s)""",
        (nombre, apellido, correo, carrera_id),
    )


def actualizar_estudiante(id, nombre, apellido, correo, carrera_id):
    ejecutar(
        """UPDATE estudiantes
           SET nombre = %s, apellido = %s, correo = %s, carrera_id = %s
           WHERE id = %s""",
        (nombre, apellido, correo, carrera_id, id),
    )


def borrar_estudiante(id):
    ejecutar("DELETE FROM estudiantes WHERE id = %s", (id,))