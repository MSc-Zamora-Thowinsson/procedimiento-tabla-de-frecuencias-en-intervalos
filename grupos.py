import io
import random
import sqlite3
import time
import zipfile
from datetime import datetime
import pandas as pd

DB_PATH = "examen_estadistica.db"
_DB_INICIALIZADA = False
_CACHE_ESTADO = {"ts": 0.0, "data": None}

# Registro oficial de aprendices por ficha: (Tipo_Doc, Numero_Doc)
REGISTRO_APRENDICES = {
    "DPM 8": {
        "ALEX DAVID SULBARAN PARRA": ("TI", "1143119925"),
        "ALMARI GUADALUPE CHIRINO SÁNCHEZ": ("PPT", "1245839"),
        "DARIANA LUCIA CONRADO GUTIERREZ": ("TI", "1146534724"),
        "DEINER JOSE CABARCAS MANOTAS": ("TI", "1042258665"),
        "DELIMAR MUÑOZ SILVA": ("TI", "1044637391"),
        "EDUARDO CERVANTES ARRIETA": ("CC", "1043672942"),
        "EILEEN SOFIA BUENO TOVAR": ("CC", "1043670875"),
        "JOHAN JESUS DE LA HOZ SIERRA": ("TI", "1048212088"),
        "JUAN CAMILO SILVA RODRIGUEZ": ("TI", "1043447645"),
        "JUAN SEBASTIAN ESCOBAR MEDRANO": ("TI", "1023165201"),
        "JUANA VALENTINA PRIMO SÁNCHEZ": ("TI", "1043145050"),
        "KLEIVER MANUEL VERGARA BARRIOS": ("PPT", "6880799"),
        "LUIS FERNANDO MONTES CONRADO": ("CC", "1041694262"),
        "MARCELA PATRICIA PUA HERNANDEZ": ("TI", "1047226660"),
        "MARIA JOSE RODRIGUEZ REINA": ("TI", "1048284486"),
        "NATALIA GONZALEZ PRASCA": ("TI", "1043450151"),
        "NERGELYS VANESSA PADILLA DICK": ("TI", "1043681831"),
        "SAID MANUEL VIZCAINO DE LA ROSA": ("TI", "1048072488"),
        "SAMUEL ELIAS ESCOBAR GAMARRA": ("TI", "1047045634"),
        "SHARLOT DAYANA YEPES ARAUJO": ("TI", "1044218760"),
        "SHELIANY SOFIA CALIZ MORELO": ("TI", "1045690967"),
        "SOFIA VERGARA HAMBURGER": ("TI", "1042855994"),
        "VALENTINA ZUÑIGA MENDOZA": ("TI", "1143123412"),
        "YANIRES DAYANA CAMPO PEREZ": ("TI", "1194964245"),
        "YEFERSON ENRIQUE CASTILLO GRUESO": ("TI", "1151473909"),
        "YULITHZA PAOLA ORTIZ SANTODOMINGO": ("TI", "1047045932"),
    },
    "DPM 9": {
        "ANA GABRIELA MARRIAGA PEDROZO": ("TI", "1048073607"),
        "ANAYELIS GARCIA MORALES": ("TI", "1044633359"),
        "ANGELA PAOLA GALVIS BARRIOS NUEVOS": ("TI", "1042259085"),
        "ARIADNA DEL CARMEN TERÁN VILLAREAL": ("TI", "1043154619"),
        "BETHSI LILIANA HERNANDEZ GOMEZ": ("TI", "1047046853"),
        "BRANNIA MICHEL FERRER MONTERO": ("TI", "1043146984"),
        "BRIANYS ANDREA FABREGAS CASTRO": ("TI", "1043152092"),
        "CAMILA ANDREA DE LA OSSA MARQUEZ": ("TI", "1194964062"),
        "DANIELA ALEXANDRA HERNANDEZ AHUMADA": ("TI", "1130271156"),
        "DANIELA CAROLINA SALAZAR GOMEZ": ("TI", "1043449250"),
        "ESTEBAN CAMILO ACOSTA CORONELL": ("TI", "1048284954"),
        "ISACC DAVID REYES ROMERO": ("TI", "1048282108"),
        "JOHAN SEBASTIAN MIRANDA HERRERA": ("TI", "1042855979"),
        "KAREN DAYANA GIRALDO RODRIGUEZ": ("TI", "1143125559"),
        "KATHERINE ESCOBAR LIÑAN": ("TI", "1043449729"),
        "LUISA ADRIANA BRIASCO BARRIOS": ("CC", "1151474074"),
        "MANUEL DAVID CAMPO SOLANO": ("CC", "1143117367"),
        "MARIA JOSE RODRIGUEZ BATISTA": ("TI", "1130271157"),
        "RONALD ANDRES HOYOS OROZCO": ("TI", "1044636242"),
        "SHARITH CAROLINA CAÑIZARES RADA": ("CC", "1044613355"),
        "SHENERY MICHELL ARTETA SANTIAGO": ("TI", "1042257987"),
        "TALIANA NICOLL CASTRO MARMOL": ("TI", "1043451828"),
        "VALERIE MARIN CASTRO": ("TI", "1043148878"),
        "YERLI PATRICIA TOVAR MUÑOZ": ("TI", "1044631534"),
        "YOHANDRY DE JESUS RUZ SANDOVAL": ("CC", "1043449703"),
        "YOLAINE SOFIA CASTRO PEREZ": ("TI", "1043679030"),
        "YURANIS VANESSA GUTIERREZ HOYOS": ("TI", "1048404503"),
        "YURDANIS ANDREA CARMONA MARTINEZ": ("TI", "1127583258"),
    },
    "DPM 10": {
        "ALIRIO OTTONIEL RODRIGUEZ SEVILLA": ("TI", "1042462967"),
        "ALISON VANESSA MARIÑO DÍAZ": ("CC", "1080571259"),
        "ALVARO JOSE CABRERA GRANADOS": ("CC", "1045230828"),
        "ASAEL JOSE GONZALEZ ZURITA": ("TI", "1043150442"),
        "AURA TATIANA YIMIS ROMERO": ("CC", "1042854773"),
        "CAROLAY JOHANNA DE LA HOZ RODRIGUEZ": ("CC", "1048273628"),
        "CRISTIAN ANDRES PEREZ CABEZA": ("TI", "1048281346"),
        "CRISTIAN CAMILO MARQUEZ ARIZA": ("TI", "1043447565"),
        "DANNA LUZ MOLINARES FILOTT": ("CC", "1043450501"),
        "EDGAR ENRIQUE ESCOBAR TAPIA": ("CC", "1044628452"),
        "EMMANUEL LOPEZ VALENCIA": ("TI", "1031941638"),
        "HAROLD DANIEL SILVERA PACHECO": ("TI", "1130270814"),
        "LEXIMAR SIRIANNYS PIRONA BLANCO": ("PPT", "6014426"),
        "LISNEYS MARIA NORIEGA CUETO": ("TI", "1158463049"),
        "MARÍA CAMILA MONTENEGRO BLANCO": ("TI", "1139429179"),
        "MARIA CAROLINA RUIZ PEREZ": ("TI", "1048283931"),
        "MARÍA FERNANDA SANDOVAL MANOTAS": ("TI", "1130270473"),
        "MARÍA VALENTINA DÍAZ GUERRERO": ("TI", "1043450528"),
        "MARIANA MISHELL AMOR DONADO": ("TI", "1048282464"),
        "NEIDER ISMAEL HURTADO PEREZ": ("TI", "1043678960"),
        "SANDY MICHELL PERALTA BERMEJO": ("CC", "1044625945"),
        "SOFIA ISABEL VARGAS DE LA CRUZ": ("CC", "1139427083"),
        "VALENTINA NICOLL OSORIO DE LA HOZ": ("TI", "1043145395"),
        "YURLEIS PAOLA BARRIOS GUZMAN": ("TI", "1047046453"),
    },
}

GRUPOS = {grupo: list(aprendices.keys()) for grupo, aprendices in REGISTRO_APRENDICES.items()}


def _conectar():
    """Abre conexión SQLite segura para múltiples usuarios concurrentes."""
    conn = sqlite3.connect(DB_PATH, timeout=30.0)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA busy_timeout=30000;")
    return conn


def inicializar_db():
    global _DB_INICIALIZADA
    if _DB_INICIALIZADA:
        return

    conn = _conectar()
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
    cur.execute("""
        CREATE TABLE IF NOT EXISTS control_examen (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            activo INTEGER NOT NULL DEFAULT 0,
            fin_timestamp REAL NOT NULL DEFAULT 0,
            pin_aula TEXT NOT NULL DEFAULT 'SENA'
        )
    """)
    cur.execute(
        "INSERT OR IGNORE INTO control_examen (id, activo, fin_timestamp, pin_aula) VALUES (1, 0, 0, 'SENA')"
    )
    cur.execute("""
        CREATE TABLE IF NOT EXISTS documentos_actualizados (
            grupo TEXT NOT NULL,
            aprendiz TEXT NOT NULL,
            tipo_doc TEXT NOT NULL,
            numero_doc TEXT NOT NULL,
            fecha_actualizacion TEXT NOT NULL,
            PRIMARY KEY (grupo, aprendiz)
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS excusas_medicas (
            grupo TEXT NOT NULL,
            aprendiz TEXT NOT NULL,
            autorizado INTEGER NOT NULL DEFAULT 1,
            observacion TEXT,
            fecha_autorizacion TEXT NOT NULL,
            PRIMARY KEY (grupo, aprendiz)
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS ausentes_examen (
            grupo TEXT NOT NULL,
            aprendiz TEXT NOT NULL,
            fecha_registro TEXT NOT NULL,
            PRIMARY KEY (grupo, aprendiz)
        )
    """)

    cur.execute("PRAGMA table_info(entregas)")
    columnas = {fila[1] for fila in cur.fetchall()}
    if "nombre_archivo" not in columnas:
        cur.execute("ALTER TABLE entregas ADD COLUMN nombre_archivo TEXT")
    if "archivo_blob" not in columnas:
        cur.execute("ALTER TABLE entregas ADD COLUMN archivo_blob BLOB")

    conn.commit()
    conn.close()
    _DB_INICIALIZADA = True


# --- GESTIÓN DE DOCUMENTOS (TI -> CC) ---
def obtener_documento_vigente(grupo: str, aprendiz: str) -> tuple[str, str]:
    inicializar_db()
    conn = _conectar()
    cur = conn.cursor()
    cur.execute(
        "SELECT tipo_doc, numero_doc FROM documentos_actualizados WHERE grupo = ? AND aprendiz = ?",
        (grupo, aprendiz),
    )
    fila = cur.fetchone()
    conn.close()
    if fila:
        return fila[0], fila[1]
    return REGISTRO_APRENDICES.get(grupo, {}).get(aprendiz, ("TI", ""))


def actualizar_documento_aprendiz(grupo: str, aprendiz: str, nuevo_numero: str, nuevo_tipo: str = "CC"):
    inicializar_db()
    numero_limpio = str(nuevo_numero).strip().replace(".", "").replace(" ", "")
    conn = _conectar()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO documentos_actualizados (grupo, aprendiz, tipo_doc, numero_doc, fecha_actualizacion)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(grupo, aprendiz) DO UPDATE SET
            tipo_doc = excluded.tipo_doc,
            numero_doc = excluded.numero_doc,
            fecha_actualizacion = excluded.fecha_actualizacion
        """,
        (grupo, aprendiz, nuevo_tipo, numero_limpio, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
    )
    conn.commit()
    conn.close()


def validar_credenciales_aprendiz(
    grupo: str, aprendiz: str, tipo_ingresado: str, documento_ingresado: str
) -> bool:
    tipo_vigente, doc_vigente = obtener_documento_vigente(grupo, aprendiz)
    tipo_user = str(tipo_ingresado).strip().upper()
    doc_user = str(documento_ingresado).strip().replace(".", "").replace(" ", "")
    return bool(doc_vigente) and tipo_vigente == tipo_user and doc_vigente == doc_user


# --- GESTIÓN DE BLOQUEO POR INASISTENCIA ---
def esta_ausente(grupo: str, aprendiz: str) -> bool:
    inicializar_db()
    conn = _conectar()
    cur = conn.cursor()
    cur.execute(
        "SELECT COUNT(*) FROM ausentes_examen WHERE grupo = ? AND aprendiz = ?",
        (grupo, aprendiz),
    )
    bloqueado = cur.fetchone()[0] > 0
    conn.close()
    return bloqueado


def obtener_ausentes_grupo(grupo: str) -> list[str]:
    inicializar_db()
    conn = _conectar()
    cur = conn.cursor()
    cur.execute("SELECT aprendiz FROM ausentes_examen WHERE grupo = ? ORDER BY aprendiz", (grupo,))
    lista = [fila[0] for fila in cur.fetchall()]
    conn.close()
    return lista


# --- GESTIÓN DE EXCUSAS MÉDICAS (HABILITACIÓN INDIVIDUAL SIN RE-SORTEO) ---
def autorizar_excusa_medica(grupo: str, aprendiz: str, autorizado: bool, observacion: str = ""):
    inicializar_db()
    conn = _conectar()
    cur = conn.cursor()
    if autorizado:
        cur.execute(
            """
            INSERT INTO excusas_medicas (grupo, aprendiz, autorizado, observacion, fecha_autorizacion)
            VALUES (?, ?, 1, ?, ?)
            ON CONFLICT(grupo, aprendiz) DO UPDATE SET
                autorizado = 1,
                observacion = excluded.observacion,
                fecha_autorizacion = excluded.fecha_autorizacion
            """,
            (grupo, aprendiz, observacion.strip(), datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        )
        cur.execute(
            "DELETE FROM ausentes_examen WHERE grupo = ? AND aprendiz = ?",
            (grupo, aprendiz),
        )
    else:
        cur.execute(
            "DELETE FROM excusas_medicas WHERE grupo = ? AND aprendiz = ?",
            (grupo, aprendiz),
        )
    conn.commit()
    conn.close()


def tiene_excusa_autorizada(grupo: str, aprendiz: str) -> bool:
    inicializar_db()
    conn = _conectar()
    cur = conn.cursor()
    cur.execute(
        "SELECT autorizado FROM excusas_medicas WHERE grupo = ? AND aprendiz = ?",
        (grupo, aprendiz),
    )
    fila = cur.fetchone()
    conn.close()
    return bool(fila and fila[0] == 1)


def obtener_excusas_autorizadas() -> pd.DataFrame:
    inicializar_db()
    conn = _conectar()
    df = pd.read_sql_query(
        """
        SELECT grupo AS Grupo, aprendiz AS Aprendiz,
               COALESCE(NULLIF(observacion, ''), 'Incapacidad médica verificada') AS Observación,
               fecha_autorizacion AS 'Fecha Autorización'
        FROM excusas_medicas
        WHERE autorizado = 1
        ORDER BY fecha_autorizacion DESC
        """,
        conn,
    )
    conn.close()
    return df


# --- GESTIÓN DE PAREJAS ---
def generar_parejas_grupo(
    grupo: str,
    ausentes: list[str] | None = None,
    forzar_nuevo: bool = False,
    semilla: int = 20261,
):
    inicializar_db()
    conn = _conectar()
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) FROM parejas WHERE grupo = ?", (grupo,))
    if cur.fetchone()[0] > 0 and not forzar_nuevo:
        conn.close()
        return

    cur.execute("DELETE FROM parejas WHERE grupo = ?", (grupo,))
    if forzar_nuevo:
        cur.execute("DELETE FROM ausentes_examen WHERE grupo = ?", (grupo,))
        for ausente in (ausentes or []):
            cur.execute(
                "INSERT INTO ausentes_examen (grupo, aprendiz, fecha_registro) VALUES (?, ?, ?)",
                (grupo, ausente, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
            )

    ausentes_set = set(ausentes or [])
    disponibles = [a for a in GRUPOS[grupo] if a not in ausentes_set]

    rng = random.Random(f"{grupo}-{semilla}")
    rng.shuffle(disponibles)

    for i in range(0, len(disponibles) - 1, 2):
        cur.execute(
            "INSERT INTO parejas (grupo, aprendiz_1, aprendiz_2, modalidad) VALUES (?, ?, ?, ?)",
            (grupo, disponibles[i], disponibles[i + 1], "PAREJA"),
        )

    if len(disponibles) % 2 == 1:
        cur.execute(
            "INSERT INTO parejas (grupo, aprendiz_1, aprendiz_2, modalidad) VALUES (?, ?, ?, ?)",
            (grupo, disponibles[-1], None, "INDIVIDUAL"),
        )

    conn.commit()
    conn.close()


def _quitar_de_parejas(cur, grupo: str, aprendices: set[str]):
    """Saca a los aprendices indicados de sus equipos actuales.
    Si su compañero queda solo, pasa a trabajo INDIVIDUAL. El resto de parejas no se toca."""
    cur.execute("SELECT id, aprendiz_1, aprendiz_2 FROM parejas WHERE grupo = ?", (grupo,))
    for pid, a1, a2 in cur.fetchall():
        miembros = [m for m in (a1, a2) if m]
        if not any(m in aprendices for m in miembros):
            continue
        restantes = [m for m in miembros if m not in aprendices]
        if restantes:
            cur.execute(
                "UPDATE parejas SET aprendiz_1 = ?, aprendiz_2 = NULL, modalidad = 'INDIVIDUAL' WHERE id = ?",
                (restantes[0], pid),
            )
        else:
            cur.execute("DELETE FROM parejas WHERE id = ?", (pid,))


def asignar_pareja_manual(grupo: str, aprendiz_1: str, aprendiz_2: str | None = None):
    """Forma manualmente una pareja (o deja a un aprendiz individual) sin desarmar las demás."""
    inicializar_db()
    conn = _conectar()
    try:
        cur = conn.cursor()
        afectados = {aprendiz_1} | ({aprendiz_2} if aprendiz_2 else set())
        _quitar_de_parejas(cur, grupo, afectados)
        cur.execute(
            "INSERT INTO parejas (grupo, aprendiz_1, aprendiz_2, modalidad) VALUES (?, ?, ?, ?)",
            (grupo, aprendiz_1, aprendiz_2, "PAREJA" if aprendiz_2 else "INDIVIDUAL"),
        )
        conn.commit()
    finally:
        conn.close()


def guardar_ausentes_sin_resorteo(grupo: str, ausentes: list[str]):
    """Registra ausentes y solo los retira de sus equipos; las demás parejas se conservan.
    Los aprendices que dejan de estar ausentes quedan como individuales (se pueden emparejar a mano)."""
    inicializar_db()
    conn = _conectar()
    try:
        cur = conn.cursor()
        cur.execute("SELECT aprendiz FROM ausentes_examen WHERE grupo = ?", (grupo,))
        antes = {f[0] for f in cur.fetchall()}
        ahora = set(ausentes or [])
        cur.execute("DELETE FROM ausentes_examen WHERE grupo = ?", (grupo,))
        for a in ahora:
            cur.execute(
                "INSERT INTO ausentes_examen (grupo, aprendiz, fecha_registro) VALUES (?, ?, ?)",
                (grupo, a, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
            )
        _quitar_de_parejas(cur, grupo, ahora)
        # Quien ya no está ausente y no tiene equipo vuelve como individual
        cur.execute("SELECT aprendiz_1, aprendiz_2 FROM parejas WHERE grupo = ?", (grupo,))
        con_equipo = {m for fila in cur.fetchall() for m in fila if m}
        for a in sorted(antes - ahora):
            if a not in con_equipo:
                cur.execute(
                    "INSERT INTO parejas (grupo, aprendiz_1, aprendiz_2, modalidad) VALUES (?, ?, NULL, 'INDIVIDUAL')",
                    (grupo, a),
                )
        conn.commit()
    finally:
        conn.close()


def asegurar_todas_las_parejas():
    for grupo in GRUPOS:
        generar_parejas_grupo(grupo, forzar_nuevo=False)


def obtener_asignacion_aprendiz(grupo: str, aprendiz: str) -> dict:
    inicializar_db()
    conn = _conectar()
    cur = conn.cursor()
    cur.execute(
        "SELECT aprendiz_1, aprendiz_2, modalidad FROM parejas WHERE grupo = ? AND (aprendiz_1 = ? OR aprendiz_2 = ?)",
        (grupo, aprendiz, aprendiz),
    )
    fila = cur.fetchone()
    conn.close()

    if not fila:
        return {"aprendiz_1": aprendiz, "aprendiz_2": None, "modalidad": "INDIVIDUAL"}

    a1, a2, mod = fila
    if mod == "PAREJA":
        companero = a2 if a1 == aprendiz else a1
        return {"aprendiz_1": aprendiz, "aprendiz_2": companero, "modalidad": "PAREJA"}
    return {"aprendiz_1": aprendiz, "aprendiz_2": None, "modalidad": "INDIVIDUAL"}


def obtener_tabla_parejas(grupo: str) -> pd.DataFrame:
    inicializar_db()
    conn = _conectar()
    df = pd.read_sql_query(
        "SELECT id AS Equipo, grupo AS Grupo, aprendiz_1 AS 'Integrante 1', "
        "COALESCE(aprendiz_2, '--- (Individual) ---') AS 'Integrante 2', modalidad AS Modalidad "
        "FROM parejas WHERE grupo = ?",
        conn,
        params=(grupo,),
    )
    conn.close()
    return df


# --- CONTROL DE TEMPORIZADOR Y PIN DE AULA ---
def configurar_temporizador(minutos: int, pin_aula: str):
    inicializar_db()
    fin_ts = time.time() + (minutos * 60)
    pin_limpio = pin_aula.strip().upper()
    conn = _conectar()
    cur = conn.cursor()
    cur.execute(
        "UPDATE control_examen SET activo = 1, fin_timestamp = ?, pin_aula = ? WHERE id = 1",
        (fin_ts, pin_limpio),
    )
    conn.commit()
    conn.close()
    _CACHE_ESTADO["ts"] = time.time()
    _CACHE_ESTADO["data"] = (1, fin_ts, pin_limpio)


def detener_temporizador():
    inicializar_db()
    conn = _conectar()
    cur = conn.cursor()
    cur.execute("UPDATE control_examen SET activo = 0, fin_timestamp = 0 WHERE id = 1")
    conn.commit()
    conn.close()
    _CACHE_ESTADO["ts"] = time.time()
    _CACHE_ESTADO["data"] = (0, 0.0, "SENA")


def ajustar_tiempo_examen(minutos: int) -> float:
    """Suma (o resta, si es negativo) minutos al examen en curso sin reiniciarlo.
    Si el tiempo ya se había agotado, el ajuste se cuenta desde este momento. Devuelve el nuevo fin."""
    inicializar_db()
    conn = _conectar()
    try:
        cur = conn.cursor()
        cur.execute("SELECT activo, fin_timestamp, pin_aula FROM control_examen WHERE id = 1")
        activo, fin_ts, pin = cur.fetchone()
        ahora = time.time()
        base = max(fin_ts, ahora) if minutos > 0 else fin_ts
        nuevo_fin = max(ahora, base + minutos * 60)
        cur.execute(
            "UPDATE control_examen SET activo = 1, fin_timestamp = ? WHERE id = 1",
            (nuevo_fin,),
        )
        conn.commit()
    finally:
        conn.close()
    _CACHE_ESTADO["ts"] = time.time()
    _CACHE_ESTADO["data"] = (1, nuevo_fin, pin)
    return nuevo_fin


def obtener_consolidado_por_aprendiz(grupos_filtrados: list[str] | None = None, examen_abierto: bool = False) -> pd.DataFrame:
    """Una fila por aprendiz con su nota definitiva:
    - Entregó (solo o en pareja): nota de la entrega.
    - Estuvo presente y no entregó: 0.0 (o 'En curso' mientras el examen siga abierto).
    - Habilitado por el instructor para otra fecha: pendiente, sin cero.
    - Ausente sin habilitación: se reporta como ausente."""
    inicializar_db()
    conn = _conectar()
    try:
        entregas = pd.read_sql_query(
            "SELECT id, fecha_hora, grupo, aprendiz_1, aprendiz_2, nota_final FROM entregas", conn
        )
        aus = pd.read_sql_query("SELECT grupo, aprendiz FROM ausentes_examen", conn)
        exc = pd.read_sql_query("SELECT grupo, aprendiz FROM excusas_medicas WHERE autorizado = 1", conn)
    finally:
        conn.close()

    nota_de = {}
    for _, e in entregas.iterrows():
        for a in (e["aprendiz_1"], e["aprendiz_2"]):
            if a:
                nota_de[(e["grupo"], a)] = (e["nota_final"], int(e["id"]), e["fecha_hora"])
    ausentes = set(zip(aus["grupo"], aus["aprendiz"]))
    habilitados = set(zip(exc["grupo"], exc["aprendiz"]))

    filas = []
    for grupo in (grupos_filtrados or list(GRUPOS.keys())):
        for aprendiz in sorted(GRUPOS[grupo]):
            clave = (grupo, aprendiz)
            if clave in nota_de:
                nota, eid, fecha = nota_de[clave]
                estado, detalle = "Entregó", f"Entrega #{eid} ({fecha})"
            elif clave in habilitados:
                nota, estado, detalle = None, "Habilitado otra fecha", "Pendiente de presentar"
            elif clave in ausentes:
                nota, estado, detalle = None, "Ausente", "No presentó (inasistencia)"
            elif examen_abierto:
                nota, estado, detalle = None, "En curso", "Aún no entrega"
            else:
                nota, estado, detalle = 0.0, "Presente sin entrega", "Asistió y no entregó: nota 0.0"
            filas.append({"Grupo": grupo, "Aprendiz": aprendiz, "Estado": estado, "Nota": nota, "Detalle": detalle})
    return pd.DataFrame(filas)


def obtener_estado_examen() -> dict:
    inicializar_db()
    ahora = time.time()
    if _CACHE_ESTADO["data"] is None or (ahora - _CACHE_ESTADO["ts"]) >= 2.0:
        conn = _conectar()
        cur = conn.cursor()
        cur.execute("SELECT activo, fin_timestamp, pin_aula FROM control_examen WHERE id = 1")
        fila = cur.fetchone()
        conn.close()
        _CACHE_ESTADO["data"] = fila if fila else (0, 0.0, "SENA")
        _CACHE_ESTADO["ts"] = ahora

    activo, fin_ts, pin_aula = _CACHE_ESTADO["data"]
    segundos_restantes = max(0, int(fin_ts - ahora)) if activo else 0
    abierto = bool(activo) and segundos_restantes > 0
    return {
        "abierto": abierto,
        "segundos_restantes": segundos_restantes,
        "pin_aula": pin_aula,
    }


# --- GESTIÓN DE ENTREGAS, BLOQUEO Y ZIP ---
def ya_entrego(grupo: str, aprendiz: str) -> bool:
    inicializar_db()
    conn = _conectar()
    cur = conn.cursor()
    cur.execute(
        "SELECT COUNT(*) FROM entregas WHERE grupo = ? AND (aprendiz_1 = ? OR aprendiz_2 = ?)",
        (grupo, aprendiz, aprendiz),
    )
    existe = cur.fetchone()[0] > 0
    conn.close()
    return existe


def obtener_entrega_aprendiz(grupo: str, aprendiz: str) -> dict | None:
    inicializar_db()
    conn = _conectar()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id, fecha_hora, aprendiz_1, aprendiz_2, modalidad,
               nota_final, nota_maxima, nota_continua, nota_discreta, retroalimentacion
        FROM entregas
        WHERE grupo = ? AND (aprendiz_1 = ? OR aprendiz_2 = ?)
        ORDER BY id DESC LIMIT 1
        """,
        (grupo, aprendiz, aprendiz),
    )
    fila = cur.fetchone()
    conn.close()
    if not fila:
        return None
    return {
        "id": fila[0],
        "fecha_hora": fila[1],
        "aprendiz_1": fila[2],
        "aprendiz_2": fila[3],
        "modalidad": fila[4],
        "nota_final": fila[5],
        "nota_maxima": fila[6],
        "nota_continua": fila[7],
        "nota_discreta": fila[8],
        "retroalimentacion": fila[9],
    }


def guardar_entrega(registro: dict) -> list[str]:
    inicializar_db()
    conn = _conectar()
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
    inicializar_db()
    conn = _conectar()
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


def eliminar_entrega(entrega_id: int):
    inicializar_db()
    conn = _conectar()
    cur = conn.cursor()
    cur.execute("DELETE FROM entregas WHERE id = ?", (entrega_id,))
    conn.commit()
    conn.close()


def generar_zip_entregas(grupos_filtrados: list[str] | None = None) -> tuple[bytes, int]:
    inicializar_db()
    conn = _conectar()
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
