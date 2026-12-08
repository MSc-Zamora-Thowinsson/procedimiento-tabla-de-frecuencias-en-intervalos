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

        auditoria["detalle_hojas"][nombre_hoja] = {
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

    RÚBRICA DETALLADA PARA CADA HOJA (2.5 puntos por hoja = 5.0 puntos total):
    1. Base de datos aleatoria (0.4 pts por hoja):
       - En 'Continua': base generada con =ALEATORIO() (=RAND()) o valores continuos decimales entre 0 y 1 derivados de ella.
       - En 'Discreta': base generada con =ALEATORIO.ENTRE(min, max) (=RANDBETWEEN) o valores enteros discretos derivados de ella.
       - Penaliza si usaron enteros en 'Continua' o decimales en 'Discreta', o si no hay base de datos.
    2. Cálculo de parámetros y regla de Amplitud (0.6 pts por hoja):
       - Total de datos (=CONTAR / =COUNT), Dato Máximo (=MAX), Dato Mínimo (=MIN), Rango (=Max - Min),
         Intervalos por Regla de Sturges (=1+3.322*LOG10(N)) y Amplitud (=Rango/Intervalos).
       - REGLA METODOLÓGICA CRÍTICA: En la hoja 'Continua', la amplitud usada para construir los intervalos DEBE ser continua (decimal sin redondear a entero). En la hoja 'Discreta', la amplitud DEBE ser discreta (entero redondeado). Penaliza si no respetan esta diferencia.
    3. Construcción dinámica de la Tabla de Frecuencias (1.0 pts por hoja):
       - Límites encadenados con fórmulas (Lim inf inicia en Min, Lim sup = Lim inf + Amplitud, siguiente Lim inf = Lim sup anterior).
       - Marca de clase Xi (=PROMEDIO / =AVERAGE de límites).
       - Frecuencia absoluta fi calculada dinámicamente (ej. =FRECUENCIA / =FREQUENCY) y suma igual al total de datos.
       - Frecuencias relativas (ni, ni%) y acumuladas ascendentes y descendentes (Fi Baja, Fi Alta, Ni Baja, Ni Alta, Ni% Baja, Ni% Alta) con fórmulas dinámicas y sin valores escritos a mano.
       - Cero errores de Excel (#VALOR!, #REF!, #NOMBRE?, #DIV/0!).
    4. Gráfica Estadística Obligatoria (0.5 pts por hoja):
       - En la auditoría, 'cantidad_graficos' DEBE ser >= 1 en la hoja 'Continua' y >= 1 en la hoja 'Discreta' (Histograma o Polígono de frecuencias vinculado a fi y Xi).
       - Si 'cantidad_graficos' es 0 en una hoja, asigna 0.0 puntos en este criterio para esa hoja.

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
    return resultado, auditoria