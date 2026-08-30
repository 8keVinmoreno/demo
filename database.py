import sqlite3
import pandas as pd


# ==================================================
# CONFIGURACIÓN
# ==================================================

RUTA_DB = "demo_inventario.db"


# ==================================================
# CONEXIÓN
# ==================================================


def conectar():
    return sqlite3.connect(RUTA_DB)


# ==================================================
# CREAR BASE DE DATOS
# ==================================================


def crear_base_datos():

    conexion = conectar()
    cursor = conexion.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS inventario (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            material TEXT,
            texto_breve_material TEXT,
            parte_numero TEXT,
            ubic_wm TEXT,
            lote TEXT,
            fe_caduc_fe_prefer_cons TEXT,
            stock_disponible INTEGER,
            unidad_medida_base TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS conteos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            material TEXT,
            lote TEXT,
            texto_breve_material TEXT,
            parte_numero TEXT,
            ubic_wm TEXT,
            fe_caduc_fe_prefer_cons TEXT,
            stock_disponible INTEGER,
            conteo_fisico INTEGER,
            diferencia INTEGER,
            observacion TEXT
        )
    """)

    conexion.commit()
    conexion.close()


# ==================================================
# GUARDAR INVENTARIO
# ==================================================


def guardar_inventario(inventario):

    conexion = conectar()
    cursor = conexion.cursor()

    # Solo reemplazamos el inventario.
    # Los conteos NO se borran.

    cursor.execute("DELETE FROM inventario")

    for _, fila in inventario.iterrows():
        unidad_medida = fila.get("Unidad medida base", "")

        if pd.isna(unidad_medida):
            unidad_medida = ""

        cursor.execute(
            """
            INSERT INTO inventario (
                material,
                texto_breve_material,
                parte_numero,
                ubic_wm,
                lote,
                fe_caduc_fe_prefer_cons,
                stock_disponible,
                unidad_medida_base
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
            (
                str(fila["Material"]),
                str(fila["Texto breve de material"]),
                str(fila["Parte Número"]),
                str(fila["Ubic WM"]),
                str(fila["Lote"]),
                str(fila["FeCaduc/FePreferCons"]),
                int(fila["stock Disponible"]),
                str(unidad_medida),
            ),
        )

    conexion.commit()
    conexion.close()


# ==================================================
# OBTENER INVENTARIO
# ==================================================


def obtener_inventario():

    conexion = conectar()

    inventario = pd.read_sql_query(
        """
        SELECT
            material,
            texto_breve_material,
            parte_numero,
            ubic_wm,
            lote,
            fe_caduc_fe_prefer_cons,
            stock_disponible,
            unidad_medida_base
        FROM inventario
        ORDER BY id
        """,
        conexion,
    )

    conexion.close()

    if inventario.empty:
        return None

    inventario = inventario.rename(
        columns={
            "material": "Material",
            "texto_breve_material": "Texto breve de material",
            "parte_numero": "Parte Número",
            "ubic_wm": "Ubic WM",
            "lote": "Lote",
            "fe_caduc_fe_prefer_cons": "FeCaduc/FePreferCons",
            "stock_disponible": "stock Disponible",
            "unidad_medida_base": "Unidad medida base",
        }
    )

    return inventario


# ==================================================
# LIMPIAR INVENTARIO
# ==================================================


def limpiar_inventario():

    conexion = conectar()

    conexion.execute("DELETE FROM inventario")

    conexion.commit()
    conexion.close()


# ==================================================
# GUARDAR CONTEO
# ==================================================


def guardar_conteo(
    material,
    lote,
    texto_breve_material,
    parte_numero,
    ubic_wm,
    fe_caduc_fe_prefer_cons,
    stock_disponible,
    conteo_fisico,
    observacion="",
):

    conexion = conectar()
    cursor = conexion.cursor()

    diferencia = int(conteo_fisico) - int(stock_disponible)

    # Buscar si ya existe
    cursor.execute(
        """
        SELECT id
        FROM conteos
        WHERE material = ?
        AND lote = ?
        AND ubic_wm = ?
    """,
        (
            str(material),
            str(lote),
            str(ubic_wm),
        ),
    )

    registro = cursor.fetchone()

    if registro:
        cursor.execute(
            """
            UPDATE conteos
            SET
                texto_breve_material = ?,
                parte_numero = ?,
                fe_caduc_fe_prefer_cons = ?,
                stock_disponible = ?,
                conteo_fisico = ?,
                diferencia = ?,
                observacion = ?
            WHERE id = ?
        """,
            (
                str(texto_breve_material),
                str(parte_numero),
                str(fe_caduc_fe_prefer_cons),
                int(stock_disponible),
                int(conteo_fisico),
                diferencia,
                str(observacion),
                registro[0],
            ),
        )

    else:
        cursor.execute(
            """
            INSERT INTO conteos (
                material,
                lote,
                texto_breve_material,
                parte_numero,
                ubic_wm,
                fe_caduc_fe_prefer_cons,
                stock_disponible,
                conteo_fisico,
                diferencia,
                observacion
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
            (
                str(material),
                str(lote),
                str(texto_breve_material),
                str(parte_numero),
                str(ubic_wm),
                str(fe_caduc_fe_prefer_cons),
                int(stock_disponible),
                int(conteo_fisico),
                diferencia,
                str(observacion),
            ),
        )

    conexion.commit()
    conexion.close()


# ==================================================
# OBTENER TODOS LOS CONTEOS
# ==================================================


def obtener_todos_los_conteos():

    conexion = conectar()

    cursor = conexion.cursor()

    cursor.execute("""
        SELECT
            material,
            lote,
            texto_breve_material,
            parte_numero,
            ubic_wm,
            fe_caduc_fe_prefer_cons,
            stock_disponible,
            conteo_fisico,
            diferencia,
            observacion
        FROM conteos
        ORDER BY id
    """)

    datos = cursor.fetchall()

    conexion.close()

    return datos


# ==================================================
# VERIFICAR SI UNA LÍNEA YA FUE CONTADA
# ==================================================


def linea_ya_contada(
    material,
    lote,
    ubic_wm,
):

    conexion = conectar()

    cursor = conexion.cursor()

    cursor.execute(
        """
        SELECT
            conteo_fisico,
            diferencia,
            observacion
        FROM conteos
        WHERE material = ?
        AND lote = ?
        AND ubic_wm = ?
    """,
        (
            str(material),
            str(lote),
            str(ubic_wm),
        ),
    )

    datos = cursor.fetchone()

    conexion.close()

    if not datos:
        return None

    return datos


# ==================================================
# VER CONTEOS
# ==================================================


def ver_conteos():

    return obtener_todos_los_conteos()


# ==================================================
# BORRAR TODOS LOS CONTEOS
# ==================================================


def limpiar_conteos():

    conexion = conectar()

    conexion.execute("DELETE FROM conteos")

    conexion.commit()
    conexion.close()
