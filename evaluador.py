import hashlib
import json
import openpyxl
from openpyxl.worksheet.formula import ArrayFormula
from pydantic import BaseModel, Field
from google import genai
types = genai.types
from dotenv import load_dotenv

load_dotenv()

client = genai.Client()
MODELO_IA = "gemini-3.5-flash-lite"


class CriterioEvaluado(BaseModel):
    hoja: str = Field(description="Hoja evaluada: 'Continua', 'Discreta' o 'General'")
    tipo: str = Field(default="tabla", description="'tabla' para criterios de la tabla y sus procedimientos, 'grafica' para el polígono de frecuencias")
    criterio: str = Field(description="Nombre del criterio de la rúbrica")
    puntaje_obtenido: float = Field(description="Puntos asignados")
    puntaje_maximo: float = Field(description="Puntos máximos del criterio")
    observacion: str = Field(description="Detalle técnico de aciertos o errores con celdas específicas")


class ResultadoExamenExcel(BaseModel):
    nota_total: float = Field(description="Suma total obtenida (0.0 a 5.0)")
    nota_maxima: float = Field(default=5.0, description="Nota máxima del examen (5.0)")
    nota_hoja_continua: float = Field(description="Puntaje obtenido en la hoja Continua (máximo 2.5)")
    nota_hoja_discreta: float = Field(description="Puntaje obtenido en la hoja Discreta (máximo 2.5)")
    desglose_rubrica: list[CriterioEvaluado]
    retroalimentacion_general: str = Field(description="Retroalimentación pedagógica clara para los aprendices")


import re
import unicodedata

HOJAS_EXAMEN = ("Continua", "Discreta")
PUNTOS_TABLA_HOJA = 1.5    # 3.0 en total por la tabla y sus procedimientos
PUNTOS_GRAFICA_HOJA = 1.0  # 2.0 en total por el polígono de frecuencias
TIPOS_POLIGONO = {"LineChart", "LineChart3D", "ScatterChart"}


def _normalizar(texto: str) -> str:
    t = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode().upper()
    return re.sub(r"[^A-Z0-9%]", "", t)


def detectar_estructura_tabla(celdas: list[dict]) -> dict:
    """Busca los componentes mínimos de una tabla de frecuencias para datos agrupados en intervalos."""
    etiquetas = {_normalizar(c["contenido"]) for c in celdas if not c["es_formula"]}
    formulas = " ".join(c["contenido"].upper() for c in celdas if c["es_formula"])

    def hay(*patrones):
        return any(re.fullmatch(p, e) for e in etiquetas for p in patrones)

    lim_inf = hay(r"LIMINF.*", r"LIMITEINF.*", r"LI", r"LINF", r"LIMITEINFERIOR.*")
    lim_sup = hay(r"LIMSUP.*", r"LIMITESUP.*", r"LS", r"LSUP", r"LIMITESUPERIOR.*")
    intervalos = hay(r"INTERVALO.*", r"CLASE.*", r"CLASES")
    marca = hay(r"XI", r"MARCA.*", r"MARCADECLASE.*", r"PUNTOMEDIO.*")
    fi = hay(r"FI", r"FRECUENCIAABSOLUTA.*", r"FRECABS.*") or "FRECUENCIA(" in formulas or "FREQUENCY(" in formulas
    relativas = hay(r"NI", r"NI%", r"HI", r"HI%", r"FRECUENCIARELATIVA.*", r"FR.*")
    acumuladas = hay(r"FI.*BAJA.*", r"FI.*ALTA.*", r"NI.*BAJA.*", r"NI.*ALTA.*", r"FA", r"F", r"ACUMULAD.*", r"FIACUM.*")

    componentes = {
        "limites_de_clase": (lim_inf and lim_sup) or intervalos,
        "marca_de_clase_xi": marca,
        "frecuencia_absoluta_fi": fi,
        "frecuencias_relativas": relativas,
        "frecuencias_acumuladas": acumuladas,
    }
    componentes["estructura_valida"] = componentes["limites_de_clase"] and componentes["frecuencia_absoluta_fi"]
    nombres = {
        "limites_de_clase": "límites de clase (Lim inf / Lim sup)",
        "marca_de_clase_xi": "marca de clase (Xi)",
        "frecuencia_absoluta_fi": "frecuencia absoluta (fi)",
        "frecuencias_relativas": "frecuencias relativas (ni, ni%)",
        "frecuencias_acumuladas": "frecuencias acumuladas",
    }
    componentes["faltantes"] = [v for k, v in nombres.items() if not componentes[k]]
    return componentes


def auditar_archivo_excel(archivo_excel) -> dict:
    """
    Inspecciona el libro .xlsx completo:
    - Hojas presentes ('Continua' y 'Discreta')
    - Presencia de fórmulas =RAND() / =ALEATORIO() y =RANDBETWEEN() / =ALEATORIO.ENTRE()
    - Fórmulas de parámetros (COUNT, MAX, MIN, Rango, Sturges, Amplitud continua vs discreta)
    - Fórmulas matriciales =FREQUENCY() / =FRECUENCIA() y columnas de frecuencias
    - Gráficos incrustados en cada hoja (ws._charts)
    - Metadatos y huella digital de los datos para detección de copias
    """
    wb_f = openpyxl.load_workbook(archivo_excel, data_only=False)
    wb_v = openpyxl.load_workbook(archivo_excel, data_only=True)

    errores_excel = {"#REF!", "#DIV/0!", "#VALUE!", "#VALOR!", "#NAME?", "#NOMBRE?", "#N/A", "#NUM!"}
    muestra_valores_hash = []

    auditoria = {
        "hojas_encontradas": wb_f.sheetnames,
        "metadatos": {
            "creador": str(wb_f.properties.creator),
            "ultimo_editor": str(wb_f.properties.lastModifiedBy),
            "fecha_creacion": str(wb_f.properties.created),
        },
        "detalle_hojas": {},
    }

    for nombre_hoja in wb_f.sheetnames:
        sf = wb_f[nombre_hoja]
        sv = wb_v[nombre_hoja]

        conteo_rand = 0
        conteo_randbetween = 0
        muestra_datos_numericos = []
        celdas_tabla_y_parametros = []
        errores_detectados = []

        for r in range(1, sf.max_row + 1):
            for c in range(1, sf.max_column + 1):
                val_f = sf.cell(r, c).value
                val_v = sv.cell(r, c).value
                coord = sf.cell(r, c).coordinate

                if val_f is None and val_v is None:
                    continue

                # Extraer texto real si es ArrayFormula (como =FREQUENCY)
                if isinstance(val_f, ArrayFormula):
                    texto_f = val_f.text
                    es_formula = True
                else:
                    texto_f = str(val_f)
                    es_formula = texto_f.startswith("=")

                texto_v = str(val_v) if val_v is not None else ""
                upper_f = texto_f.upper()

                if any(err in texto_v.upper() for err in errores_excel):
                    errores_detectados.append(f"{coord}: {texto_v}")

                # Detectar fórmulas generadoras de bases de datos aleatorias
                if "RANDBETWEEN" in upper_f or "ALEATORIO.ENTRE" in upper_f:
                    conteo_randbetween += 1
                    if len(muestra_datos_numericos) < 15:
                        muestra_datos_numericos.append(val_v)
                elif "RAND(" in upper_f or "ALEATORIO(" in upper_f:
                    conteo_rand += 1
                    if len(muestra_datos_numericos) < 15:
                        muestra_datos_numericos.append(val_v)
                elif not es_formula and isinstance(val_f, (int, float)) and c <= 15:
                    # Datos numéricos de la matriz base (si pegaron valores tras usar aleatorio)
                    if len(muestra_datos_numericos) < 20:
                        muestra_datos_numericos.append(val_f)
                    if len(muestra_valores_hash) < 40:
                        muestra_valores_hash.append(str(val_f))
                else:
                    # Guardar etiquetas, parámetros y fórmulas de la tabla de frecuencias
                    celdas_tabla_y_parametros.append({
                        "celda": coord,
                        "es_formula": es_formula,
                        "contenido": texto_f,
                        "valor": texto_v,
                    })

        # Auditar gráficos obligatorios incrustados en la hoja
        graficos_info = []
        for idx, ch in enumerate(sf._charts):
            series_refs = []
            for s in ch.series:
                ref_val = s.val.numRef.f if (s.val and s.val.numRef) else "sin_valores"
                ref_cat = s.cat.numRef.f if (s.cat and s.cat.numRef) else "sin_categorias"
                series_refs.append({"valores": ref_val, "categorias": ref_cat})
            graficos_info.append({
                "numero": idx + 1,
                "tipo": type(ch).__name__,
                "series": series_refs,
            })

        estructura = detectar_estructura_tabla(celdas_tabla_y_parametros)
        auditoria["detalle_hojas"][nombre_hoja] = {
            "estructura_tabla_intervalos": estructura,
            "tiene_poligono_frecuencias": any(g["tipo"] in TIPOS_POLIGONO for g in graficos_info),
            "resumen_base_datos": {
                "formulas_ALEATORIO_RAND_detectadas": conteo_rand,
                "formulas_ALEATORIO_ENTRE_RANDBETWEEN_detectadas": conteo_randbetween,
                "muestra_valores_base": muestra_datos_numericos[:12],
            },
            "graficos_incrustados": {
                "cantidad_graficos": len(graficos_info),
                "detalle": graficos_info,
            },
            "errores_celda": errores_detectados,
            "estructura_parametros_y_tabla": celdas_tabla_y_parametros,
        }

    # Gráficos movidos a una hoja de gráfico independiente: se asignan a la hoja de donde toman los datos
    for cs in getattr(wb_f, "chartsheets", []):
        for ch in cs._charts:
            refs = [s.val.numRef.f for s in ch.series if s.val and s.val.numRef]
            for nombre_hoja, det in auditoria["detalle_hojas"].items():
                if any(nombre_hoja.upper() in r.upper() for r in refs):
                    det["graficos_incrustados"]["cantidad_graficos"] += 1
                    det["graficos_incrustados"]["detalle"].append({"numero": "hoja de gráfico", "tipo": type(ch).__name__, "series": refs})
                    if type(ch).__name__ in TIPOS_POLIGONO:
                        det["tiene_poligono_frecuencias"] = True

    huella = hashlib.sha256("|".join(muestra_valores_hash).encode()).hexdigest() if muestra_valores_hash else ""
    auditoria["huella_datos"] = huella
    return auditoria


def evaluar_examen_estadistica(archivo_excel) -> tuple[ResultadoExamenExcel, dict]:
    auditoria = auditar_archivo_excel(archivo_excel)
    auditoria_json = json.dumps(auditoria, ensure_ascii=False, indent=2)

    prompt = f"""
    Eres un instructor experto en Estadística Aplicada evaluando un examen práctico en Excel sobre
    Tablas de Distribución de Frecuencias para Datos Agrupados.

    REQUISITOS OBLIGATORIOS DEL EXAMEN (Escala de 0.0 a 5.0 puntos):
    El libro de Excel debe contener DOS hojas: 'Continua' (2.5 puntos) y 'Discreta' (2.5 puntos).
    En cada hoja: la TABLA y sus procedimientos valen 1.5 (3.0 en total) y el POLÍGONO DE FRECUENCIAS vale 1.0 (2.0 en total).

    REGLA DE ENTRADA: si en la auditoría 'estructura_tabla_intervalos.estructura_valida' es false en una hoja,
    esa hoja NO se califica (0 puntos en todos sus criterios) y debes explicar qué le falta para ser una tabla
    de distribución de frecuencias para datos agrupados en intervalos.

    RÚBRICA POR HOJA — TABLA Y PROCEDIMIENTOS (tipo='tabla', 1.5 pts por hoja). Revisa que estén TODOS los procedimientos:
    1. Base de datos aleatoria (0.2): 'Continua' con =ALEATORIO() (=RAND()) y decimales; 'Discreta' con =ALEATORIO.ENTRE() (=RANDBETWEEN) y enteros.
    2. Parámetros (0.4): n (=CONTAR), Máximo, Mínimo, Rango (=Max-Min), número de intervalos por Sturges (=1+3.322*LOG10(n))
       y Amplitud (=Rango/Intervalos). En 'Continua' la amplitud es continua (decimal); en 'Discreta' es entera (redondeada).
    3. Intervalos y marca de clase (0.3): Lim inf inicia en el mínimo, Lim sup = Lim inf + Amplitud, intervalos encadenados con fórmulas, Xi = promedio de los límites.
    4. Frecuencia absoluta (0.2): fi con =FRECUENCIA / =FREQUENCY (o =CONTAR.SI.CONJUNTO) y suma de fi igual a n.
    5. Relativas y acumuladas (0.4): ni, ni% y acumuladas (Fi Baja, Fi Alta, Ni Baja, Ni Alta, Ni% Baja, Ni% Alta) con fórmulas, sin valores digitados y sin errores de Excel.

    RÚBRICA POR HOJA — GRÁFICA (tipo='grafica', 1.0 pt por hoja):
    6. Polígono de frecuencias para datos agrupados (1.0): gráfico de LÍNEAS (LineChart o ScatterChart con líneas) que use las
       marcas de clase Xi en el eje horizontal y fi (o ni%) en el eje vertical. Un histograma o gráfico de barras NO es polígono: 0.0.
       Si 'tiene_poligono_frecuencias' es false, asigna 0.0. Descuenta si las series no apuntan a las columnas Xi y fi de la tabla.

    Devuelve un criterio por cada numeral y por cada hoja (12 criterios), con 'hoja', 'tipo', puntajes y observación técnica citando celdas.
    En la retroalimentación general explica con claridad por qué se obtuvo la nota.

    AUDITORÍA INTERNA DEL ARCHIVO ENTREGADO (JSON):
    {auditoria_json}

    Evalúa con rigor técnico y justicia, citando las hojas y celdas específicas en tus observaciones.
    """

    respuesta = client.models.generate_content(
        model=MODELO_IA,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=ResultadoExamenExcel,
            temperature=0.0,
        ),
    )

    resultado = ResultadoExamenExcel.model_validate_json(respuesta.text)
    return aplicar_reglas_de_calificacion(resultado, auditoria), auditoria


def aplicar_reglas_de_calificacion(resultado: ResultadoExamenExcel, auditoria: dict) -> ResultadoExamenExcel:
    """Reglas fijas que la IA no puede saltarse: estructura obligatoria, topes por criterio y polígono."""
    desglose_final = [c for c in resultado.desglose_rubrica if c.hoja not in HOJAS_EXAMEN]
    notas = {}
    observaciones = []

    for hoja in HOJAS_EXAMEN:
        det = auditoria["detalle_hojas"].get(hoja)
        criterios = [c for c in resultado.desglose_rubrica if c.hoja == hoja]

        if det is None:
            notas[hoja] = 0.0
            desglose_final.append(CriterioEvaluado(
                hoja=hoja, tipo="tabla", criterio="Hoja obligatoria", puntaje_obtenido=0.0,
                puntaje_maximo=PUNTOS_TABLA_HOJA + PUNTOS_GRAFICA_HOJA,
                observacion=f"No se encontró la hoja '{hoja}'. Hojas recibidas: {', '.join(auditoria['hojas_encontradas'])}.",
            ))
            observaciones.append(f"La hoja '{hoja}' no existe en el archivo, por eso vale 0.0.")
            continue

        estructura = det["estructura_tabla_intervalos"]
        if not estructura["estructura_valida"]:
            notas[hoja] = 0.0
            faltan = ", ".join(estructura["faltantes"])
            desglose_final.append(CriterioEvaluado(
                hoja=hoja, tipo="tabla", criterio="Estructura de tabla de frecuencias en intervalos", puntaje_obtenido=0.0,
                puntaje_maximo=PUNTOS_TABLA_HOJA + PUNTOS_GRAFICA_HOJA,
                observacion=(
                    "No se califica: la hoja no tiene la estructura de una tabla de distribución de frecuencias "
                    f"para datos agrupados en intervalos. Falta: {faltan}."
                ),
            ))
            observaciones.append(
                f"Hoja '{hoja}' no calificada (0.0): no presenta una tabla de frecuencias en intervalos (falta: {faltan})."
            )
            continue

        tabla = [c for c in criterios if c.tipo != "grafica"]
        grafica = [c for c in criterios if c.tipo == "grafica"]
        for c in criterios:
            c.puntaje_obtenido = max(0.0, min(c.puntaje_obtenido, c.puntaje_maximo))

        pts_tabla = min(PUNTOS_TABLA_HOJA, sum(c.puntaje_obtenido for c in tabla))
        if det["tiene_poligono_frecuencias"]:
            pts_grafica = min(PUNTOS_GRAFICA_HOJA, sum(c.puntaje_obtenido for c in grafica))
        else:
            pts_grafica = 0.0
            tipos = [g["tipo"] for g in det["graficos_incrustados"]["detalle"]]
            motivo = (
                f"Se encontró {', '.join(tipos)}, que no es un polígono de frecuencias."
                if tipos else "No se encontró ninguna gráfica en la hoja."
            )
            grafica = [CriterioEvaluado(
                hoja=hoja, tipo="grafica", criterio="Polígono de frecuencias para datos agrupados",
                puntaje_obtenido=0.0, puntaje_maximo=PUNTOS_GRAFICA_HOJA,
                observacion=f"{motivo} Se descuenta {PUNTOS_GRAFICA_HOJA:.1f} punto(s) en esta hoja.",
            )]
            observaciones.append(f"Hoja '{hoja}': sin polígono de frecuencias, se descuenta {PUNTOS_GRAFICA_HOJA:.1f}.")

        desglose_final.extend(tabla + grafica)
        notas[hoja] = round(pts_tabla + pts_grafica, 2)

    resultado.desglose_rubrica = desglose_final
    resultado.nota_hoja_continua = notas["Continua"]
    resultado.nota_hoja_discreta = notas["Discreta"]
    resultado.nota_total = round(notas["Continua"] + notas["Discreta"], 2)
    resultado.nota_maxima = 5.0
    if observaciones:
        resultado.retroalimentacion_general = (
            "Ajustes de la rúbrica: " + " ".join(observaciones) + "\n\n" + resultado.retroalimentacion_general
        )
    return resultado
