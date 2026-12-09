import io
import random
import sqlite3
import zipfile
from datetime import datetime
import pandas as pd

DB_PATH = "examen_estadistica.db"

GRUPOS = {
    "DPM 8": [
        "ALEX DAVID SULBARAN PARRA",
        "ALMARI GUADALUPE CHIRINO SÁNCHEZ",
        "DARIANA LUCÍA CONRADO GUTIÉRREZ",
        "DEINER JOSE CABARCAS MANOTAS",
        "DELIMAR MUÑOZ SILVA",
        "EDUARDO CERVANTES ARRIETA",
        "EILEEN SOFIA BUENO TOVAR",
        "JOHAN JESUS DE LA HOZ SIERRA",
        "JUAN CAMILO SILVA RODRIGUEZ",
        "JUAN SEBASTIAN ESCOBAR MEDRANO",
        "JUANA VALENTINA PRIMO SÁNCHEZ",
        "KLEIVER MANUEL VERGARA BARRIOS",
        "LUIS FERNANDO MONTES CONRADO",
        "MARCELA PATRICIA PUA HERNANDEZ",
        "MARÍA JOSÉ RODRÍGUEZ REINA",
        "NATALIA GONZALEZ PRASCA",
        "NERGELYS VANESSA PADILLA DICK",
        "SAID MANUEL VIZCAINO DE LA ROSA",
        "SAMUEL ELIAS ESCOBAR GAMARRA",
        "SHARLOT DAYANA YEPES ARAUJO",
        "SHELIANY SOFIA CALIZ MORELO",
        "SOFÍA VERGARA HAMBURGER",
        "VALENTINA ZUÑIGA MENDOZA",
        "YANIRES DAYANA CAMPO PÉREZ",
        "YEFERSON ENRIQUE CASTILLO GRUESO",
        "YULITHZA PAOLA ORTIZ SANTODOMINGO",
    ],
    "DPM 9": [
        "ANA GABRIELA MARRIAGA PEDROZO",
        "ANAYELIS GARCIA MORALES",
        "ANGELA PAOLA GALVIS BARRIOS NUEVOS",
        "ARIADNA DEL CARMEN TERÁN VILLAREAL",
        "BETHSI LILIANA HERNANDEZ GOMEZ",
        "BRANNIA MICHEL FERRER MONTERO",
        "BRIANYS ANDREA FABREGAS CASTRO",
        "CAMILA ANDREA DE LA OSSA MARQUEZ",
        "DANIELA ALEXANDRA HERNANDEZ AHUMADA",
        "DANIELA CAROLINA SALAZAR GOMEZ",
        "ESTEBAN CAMILO ACOSTA CORONELL",
        "ISACC DAVID REYES ROMERO",
        "JOHAN SEBASTIAN MIRANDA HERRERA",
        "KAREN DAYANA GIRALDO RODRIGUEZ",
        "KATHERINE ESCOBAR LIÑAN",
        "LUISA ADRIANA BRIASCO BARRIOS",
        "MANUEL DAVID CAMPO SOLANO",
        "MARÍA JOSÉ RODRÍGUEZ BATISTA",
        "RONALD ANDRES HOYOS OROZCO",
        "SHARITH CAROLINA CAÑIZARES RADA",
        "SHENERY MICHELL ARTETA SANTIAGO",
        "TALIANA NICOLL CASTRO MARMOL",
        "VALERIE MARIN CASTRO",
        "YERLI PATRICIA TOVAR MUÑOZ",
        "YOHANDRY DE JESUS RUZ SANDOVAL",
        "YOLAINE SOFIA CASTRO PEREZ",
        "YURANIS VANESSA GUTIERREZ HOYOS",
        "YURDANIS ANDREA CARMONA MARTINEZ",
    ],
    "DPM 10": [
        "ALIRIO OTTONIEL RODRIGUEZ SEVILLA",
        "ALISON VANESSA MARIÑO DÍAZ",
        "ALVARO JOSE CABRERA GRANADOS",
        "ASAEL JOSE GONZALEZ ZURITA",
        "AURA TATIANA YIMIS ROMERO",
        "CAROLAY JOHANNA DE LA HOZ RODRIGUEZ",
        "CRISTIAN ANDRÉS PÉREZ CABEZA",
        "CRISTIAN CAMILO MARQUEZ ARIZA",
        "DANNA LUZ MOLINARES FILOTT",
        "EDGAR ENRIQUE ESCOBAR TAPIA",
        "EMMANUEL LOPEZ VALENCIA",
        "HAROLD DANIEL SILVERA PACHECO",
        "LEXIMAR SIRIANNYS PIRONA BLANCO",
        "LISNEYS MARÍA NORIEGA CUETO",
        "MARÍA CAMILA MONTENEGRO BLANCO",
        "MARÍA CAROLINA RUIZ PÉREZ",
        "MARÍA FERNANDA SANDOVAL MANOTAS",
        "MARÍA VALENTINA DÍAZ GUERRERO",
        "MARIANA MISHELL AMOR DONADO",
        "NEIDER ISMAEL HURTADO PÉREZ",
        "SANDY MICHELL PERALTA BERMEJO",
        "SOFIA ISABEL VARGAS DE LA CRUZ",
        "VALENTINA NICOLL OSORIO DE LA HOZ",
        "YURLEIS PAOLA BARRIOS GUZMAN",
    ],
}


def inicializar_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS parejas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            grupo TEXT NOT NULL,
            aprendiz_1 TEXT NOT NULL,
            aprendiz_2 TEXT,
            modalidad TEXT NOT NULL
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS entregas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fecha_hora TEXT NOT NULL,
            grupo TEXT NOT NULL,
            aprendiz_1 TEXT NOT NULL,
            aprendiz_2 TEXT,
            modalidad TEXT NOT NULL,
            nota_final REAL NOT NULL,
            nota_maxima REAL NOT NULL,
            nota_continua REAL NOT NULL,
            nota_discreta REAL NOT NULL,
            retroalimentacion TEXT,
            autor_excel TEXT,
            editor_excel TEXT,
            fecha_creacion_excel TEXT,
            huella_datos TEXT,
            nombre_archivo TEXT,
            archivo_blob BLOB
        )
    """)
    # Migración segura si la tabla entregas ya existía sin las columnas de archivo
    cur.execute("PRAGMA table_info(entregas)")
    columnas = {fila[1] for fila in cur.fetchall()}
    if "nombre_archivo" not in columnas:
        cur.execute("ALTER TABLE entregas ADD COLUMN nombre_archivo TEXT")
    if "archivo_blob" not in columnas:
        cur.execute("ALTER TABLE entregas ADD COLUMN archivo_blob BLOB")

    conn.commit()
    conn.close()

def generar_parejas_grupo(
    grupo: str,
    ausentes: list[str] | None = None,
    forzar_nuevo: bool = False,
    semilla: int = 20261,
):
    """
    Genera las parejas de un grupo usando una semilla determinista.
    Garantiza que todos los aprendices vean exactamente la misma pareja asignada,
    incluso si el servidor se reinicia.
    """
    inicializar_db()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) FROM parejas WHERE grupo = ?", (grupo,))
    existe = cur.fetchone()[0] > 0

    if existe and not forzar_nuevo:
        conn.close()
        return

    cur.execute("DELETE FROM parejas WHERE grupo = ?", (grupo,))

    ausentes_set = set(ausentes or [])
    disponibles = sorted([a for a in GRUPOS[grupo] if a not in ausentes_set])

    # Generador aleatorio con semilla fija por grupo: siempre da el mismo resultado
    rng = random.Random(f"{grupo}-{semilla}")
    rng.shuffle(disponibles)

    for i in range(0, len(disponibles), 2):
        a1 = disponibles[i]
        if i + 1 < len(disponibles):
            a2 = disponibles[i + 1]
            cur.execute(
                "INSERT INTO parejas (grupo, aprendiz_1, aprendiz_2, modalidad) VALUES (?, ?, ?, ?)",
                (grupo, a1, a2, "PAREJA"),
            )
        else:
            cur.execute(
                "INSERT INTO parejas (grupo, aprendiz_1, aprendiz_2, modalidad) VALUES (?, ?, ?, ?)",
                (grupo, a1, None, "INDIVIDUAL"),
            )

    conn.commit()
    conn.close()


def asegurar_todas_las_parejas():
    for grupo in GRUPOS:
        generar_parejas_grupo(grupo, forzar_nuevo=False)


def obtener_asignacion_aprendiz(grupo: str, aprendiz: str) -> dict:
    asegurar_todas_las_parejas()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT aprendiz_1, aprendiz_2, modalidad
        FROM parejas
        WHERE grupo = ? AND (aprendiz_1 = ? OR aprendiz_2 = ?)
        """,
        (grupo, aprendiz, aprendiz),
    )
    fila = cur.fetchone()
    conn.close()

    if not fila:
        return {"aprendiz_1": aprendiz, "aprendiz_2": None, "modalidad": "INDIVIDUAL"}

    a1, a2, mod = fila
    if mod == "INDIVIDUAL" or not a2:
        return {"aprendiz_1": a1, "aprendiz_2": None, "modalidad": "INDIVIDUAL"}

    companero = a2 if a1 == aprendiz else a1
    return {"aprendiz_1": aprendiz, "aprendiz_2": companero, "modalidad": "PAREJA"}


def obtener_tabla_parejas(grupo: str) -> pd.DataFrame:
    asegurar_todas_las_parejas()
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query(
        "SELECT id AS '#', grupo AS Grupo, aprendiz_1 AS 'Aprendiz 1', "
        "COALESCE(aprendiz_2, '— (Trabajo Individual)') AS 'Aprendiz 2', modalidad AS Modalidad "
        "FROM parejas WHERE grupo = ?",
        conn,
        params=(grupo,),
    )
    conn.close()
    return df


def ya_entrego(grupo: str, aprendiz: str) -> bool:
    inicializar_db()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT COUNT(*) FROM entregas
        WHERE grupo = ? AND (aprendiz_1 = ? OR aprendiz_2 = ?)
        """,
        (grupo, aprendiz, aprendiz),
    )
    count = cur.fetchone()[0]
    conn.close()
    return count > 0


def guardar_entrega(registro: dict) -> list[str]:
    """Guarda la entrega junto con el archivo .xlsx y devuelve alertas anti-plagio."""
    inicializar_db()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    alertas = []
    huella = registro.get("huella_datos", "")
    if huella:
        cur.execute(
            "SELECT grupo, aprendiz_1, aprendiz_2 FROM entregas WHERE huella_datos = ?",
            (huella,),
        )
        duplicados = cur.fetchall()
        if duplicados:
            nombres = ", ".join(
                f"{d[1]}" + (f" y {d[2]}" if d[2] else "") + f" ({d[0]})"
                for d in duplicados
            )
            alertas.append(
                f"⚠️ Alerta de similitud: los datos aleatorios coinciden exactamente con la entrega previa de: {nombres}."
            )

    cur.execute(
        """
        INSERT INTO entregas (
            fecha_hora, grupo, aprendiz_1, aprendiz_2, modalidad,
            nota_final, nota_maxima, nota_continua, nota_discreta,
            retroalimentacion, autor_excel, editor_excel,
            fecha_creacion_excel, huella_datos, nombre_archivo, archivo_blob
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            registro["grupo"],
            registro["aprendiz_1"],
            registro.get("aprendiz_2"),
            registro["modalidad"],
            registro["nota_final"],
            registro["nota_maxima"],
            registro["nota_continua"],
            registro["nota_discreta"],
            registro.get("retroalimentacion", ""),
            registro.get("autor_excel", ""),
            registro.get("editor_excel", ""),
            registro.get("fecha_creacion_excel", ""),
            huella,
            registro.get("nombre_archivo", "entrega.xlsx"),
            registro.get("archivo_blob"),
        ),
    )
    conn.commit()
    conn.close()
    return alertas


def obtener_todas_las_entregas() -> pd.DataFrame:
    """Devuelve el consolidado de notas sin incluir los bytes binarios del Excel."""
    inicializar_db()
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query(
        """
        SELECT id, fecha_hora, grupo, aprendiz_1, aprendiz_2, modalidad,
               nota_final, nota_maxima, nota_continua, nota_discreta,
               retroalimentacion, autor_excel, editor_excel,
               fecha_creacion_excel, huella_datos, nombre_archivo
        FROM entregas
        ORDER BY id DESC
        """,
        conn,
    )
    conn.close()
    return df


def generar_zip_entregas(grupos_filtrados: list[str] | None = None) -> tuple[bytes, int]:
    """Empaqueta en un .zip todos los archivos .xlsx entregados, organizados por carpeta de grupo."""
    inicializar_db()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    if grupos_filtrados:
        marcadores = ",".join("?" for _ in grupos_filtrados)
        cur.execute(
            f"""
            SELECT id, grupo, aprendiz_1, aprendiz_2, nota_final, archivo_blob
            FROM entregas
            WHERE archivo_blob IS NOT NULL AND grupo IN ({marcadores})
            ORDER BY grupo, aprendiz_1
            """,
            grupos_filtrados,
        )
    else:
        cur.execute(
            """
            SELECT id, grupo, aprendiz_1, aprendiz_2, nota_final, archivo_blob
            FROM entregas
            WHERE archivo_blob IS NOT NULL
            ORDER BY grupo, aprendiz_1
            """
        )

    filas = cur.fetchall()
    conn.close()

    buffer_zip = io.BytesIO()
    with zipfile.ZipFile(buffer_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        for entrega_id, grupo, a1, a2, nota, blob in filas:
            if not blob:
                continue
            equipo = f"{a1}_y_{a2}" if a2 else f"{a1}_INDIVIDUAL"
            equipo_limpio = "".join(c if c.isalnum() or c in (" ", "_", "-") else "_" for c in equipo).strip()
            nombre_en_zip = f"{grupo}/{entrega_id:02d}_{equipo_limpio}_Nota_{nota:.2f}.xlsx"
            zf.writestr(nombre_en_zip, blob)

    return buffer_zip.getvalue(), len(filas)

def eliminar_entrega(entrega_id: int):
    """Elimina una entrega específica por su ID para permitir que el aprendiz vuelva a subir el archivo."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("DELETE FROM entregas WHERE id = ?", (entrega_id,))
    conn.commit()
    conn.close()
