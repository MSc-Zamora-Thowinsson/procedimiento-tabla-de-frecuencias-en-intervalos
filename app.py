import base64
import io
import os
import random
import pandas as pd
import streamlit as st
from grupos import (
    GRUPOS,
    asegurar_todas_las_parejas,
    generar_parejas_grupo,
    obtener_asignacion_aprendiz,
    obtener_tabla_parejas,
    ya_entrego,
    guardar_entrega,
    obtener_todas_las_entregas,
    eliminar_entrega,
    generar_zip_entregas,
    validar_credenciales_aprendiz,
    obtener_documento_vigente,
    actualizar_documento_aprendiz,
    obtener_entrega_aprendiz,
    configurar_temporizador,
    detener_temporizador,
    obtener_estado_examen,
    autorizar_excusa_medica,
    tiene_excusa_autorizada,
    obtener_excusas_autorizadas,
    esta_ausente,
    obtener_ausentes_grupo,
    asignar_pareja_manual,
    guardar_ausentes_sin_resorteo,
    ajustar_tiempo_examen,
    obtener_consolidado_por_aprendiz,
)
from evaluador import evaluar_examen_estadistica

# --- LOGOSÍMBOLO VERDE OFICIAL SENA (#39A900) EXTRAÍDO DEL MANUAL 2024 ---
LOGO_SENA_B64 = (
    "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"
)


def obtener_logo_sena():
    """Decodifica el logosímbolo verde oficial del SENA (#39A900) y lo guarda localmente si no existe."""
    logo_bytes = base64.b64decode(LOGO_SENA_B64)
    if not os.path.exists("logo_sena.png"):
        with open("logo_sena.png", "wb") as f:
            f.write(logo_bytes)
    return logo_bytes


logo_bytes = obtener_logo_sena()

st.set_page_config(
    page_title="SENA | Tablas de Distribución de Frecuencias para Datos Agrupados en Intervalos",
    page_icon=io.BytesIO(logo_bytes),
    layout="wide",
)

# Contraseña del docente para administrar el examen
CLAVE_DOCENTE = "SENA2026"

asegurar_todas_las_parejas()

# --- ESTILOS INSTITUCIONALES SENA (MANUAL DE IDENTIDAD CORPORATIVA 2024) ---
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Work+Sans:wght@400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Work Sans', sans-serif !important;
        color: #00304D;
    }

    .stApp {
        background-color: #FFFFFF;
    }

    .sena-header {
        display: flex;
        align-items: center;
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-top: 5px solid #39A900;
        border-radius: 10px;
        padding: 18px 26px;
        margin-bottom: 22px;
        box-shadow: 0 2px 8px rgba(0, 48, 77, 0.05);
    }
    .sena-logo-box {
        display: flex;
        align-items: center;
        padding-right: 22px;
    }
    .sena-logo-box img {
        height: 76px;
        width: auto;
    }
    .sena-divider {
        width: 2px;
        height: 68px;
        background-color: #39A900;
        margin-right: 22px;
        border-radius: 2px;
    }
    .sena-title-block h1 {
        font-family: 'Work Sans', sans-serif !important;
        font-size: 1.55rem !important;
        font-weight: 700 !important;
        color: #00304D !important;
        margin: 0 0 4px 0 !important;
        padding: 0 !important;
        line-height: 1.2 !important;
    }
    .sena-title-block p {
        font-size: 0.95rem !important;
        font-weight: 500 !important;
        color: #007832 !important;
        margin: 0 !important;
    }
    .sena-badge {
        display: inline-block;
        background-color: #F6F6F6;
        color: #39A900;
        font-weight: 600;
        font-size: 0.78rem;
        padding: 3px 10px;
        border-radius: 999px;
        border: 1px solid #39A900;
        margin-top: 6px;
    }

    h2, h3 {
        color: #00304D !important;
        font-weight: 700 !important;
    }

    .stButton > button[kind="primary"],
    .stDownloadButton > button {
        background-color: #39A900 !important;
        color: #FFFFFF !important;
        border: none !important;
        font-weight: 600 !important;
        border-radius: 8px !important;
        padding: 0.6rem 1.2rem !important;
        transition: background-color 0.2s ease;
    }
    .stButton > button[kind="primary"]:hover,
    .stDownloadButton > button:hover {
        background-color: #007832 !important;
        color: #FFFFFF !important;
    }

    [data-testid="stMetric"] {
        background-color: #F6F6F6;
        border-left: 4px solid #39A900;
        padding: 14px 18px;
        border-radius: 8px;
    }
    [data-testid="stMetricValue"] {
        color: #00304D !important;
        font-weight: 700 !important;
    }

    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        border-bottom: 2px solid #F6F6F6;
    }
    .stTabs [data-baseweb="tab"] {
        font-weight: 600;
        color: #00304D;
    }
    .stTabs [aria-selected="true"] {
        color: #39A900 !important;
        border-bottom-color: #39A900 !important;
    }

    .sena-footer {
        margin-top: 40px;
        padding: 14px 20px;
        background-color: #F6F6F6;
        border-top: 3px solid #39A900;
        border-radius: 8px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        font-size: 0.85rem;
        color: #00304D;
    }
    .sena-footer span.web {
        color: #39A900;
        font-weight: 600;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- ENCABEZADO INSTITUCIONAL CON LOGOSÍMBOLO VERDE SENA ---
st.markdown(
    f"""
    <div class="sena-header">
        <div class="sena-logo-box">
            <img src="data:image/png;base64,{LOGO_SENA_B64}" alt="Logosímbolo SENA">
        </div>
        <div class="sena-divider"></div>
        <div class="sena-title-block">
            <h1>Evaluación Práctica: Tablas de Distribución de Frecuencias para Datos Agrupados en Intervalos</h1>
            <p>Tecnólogo en Desarrollo de Procesos de Mercadeo (DPM 8 • DPM 9 • DPM 10)</p>
            <span class="sena-badge">Calificación Automatizada en Excel (.xlsx)</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)


@st.fragment(run_every="10s")
def mostrar_reloj_examen():
    estado = obtener_estado_examen()
    if estado["abierto"]:
        mins, segs = divmod(estado["segundos_restantes"], 60)
        horas, mins = divmod(mins, 60)
        formato_reloj = f"{horas:02d}:{mins:02d}:{segs:02d}" if horas else f"{mins:02d}:{segs:02d}"
        if estado["segundos_restantes"] <= 300:
            st.error(f"⏳ **¡ÚLTIMOS MINUTOS! Tiempo restante para entregar:** `{formato_reloj}`")
        else:
            st.info(f"⏱️ **Examen habilitado — Tiempo restante:** `{formato_reloj}`")
    else:
        st.error("🔒 **Recepción cerrada:** El instructor aún no ha iniciado el temporizador o el tiempo finalizó.")


tab_examen, tab_docente = st.tabs(["🎓 Entrega del Examen (Aprendices)", "🔐 Panel del Instructor"])

# ==============================================================================
# PESTAÑA 1: FORMULARIO DE EXAMEN PARA APRENDICES
# ==============================================================================
with tab_examen:
    mostrar_reloj_examen()
    estado_actual = obtener_estado_examen()

    st.subheader("🔑 Identificación Obligatoria del Aprendiz")
    col_g, col_a = st.columns([1, 2])
    grupo_sel = col_g.selectbox("1. Seleccione su Grupo *", list(GRUPOS.keys()))
    aprendiz_sel = col_a.selectbox("2. Busque y seleccione su Nombre *", sorted(GRUPOS[grupo_sel]))

    excusa_aprobada = tiene_excusa_autorizada(grupo_sel, aprendiz_sel)
    bloqueado_por_ausencia = esta_ausente(grupo_sel, aprendiz_sel) and not excusa_aprobada

    if bloqueado_por_ausencia:
        st.error(
            f"🚫 **Acceso bloqueado por inasistencia:** **{aprendiz_sel}** figura como **AUSENTE** "
            "en el llamado a lista de hoy y no puede presentar el examen de forma remota.\n\n"
            "Si llegó al ambiente de formación o cuenta con excusa médica, repórtelo al instructor."
        )
    else:
        if estado_actual["abierto"]:
            col_tipo, col_doc, col_pin = st.columns([1, 2, 2])
            tipo_doc_sel = col_tipo.selectbox("3. Tipo de Documento *", ["TI", "CC", "PPT"])
            doc_ingresado = col_doc.text_input(
                "4. Número de Documento (sin puntos ni espacios) *",
                type="password",
                placeholder="Digite su número de identificación",
            )
            pin_ingresado = col_pin.text_input(
                "5. PIN de Aula (dictado por el instructor) *",
                type="password",
                placeholder="Código de sala",
            )
        else:
            col_tipo, col_doc = st.columns([1, 2])
            tipo_doc_sel = col_tipo.selectbox("3. Tipo de Documento *", ["TI", "CC", "PPT"])
            doc_ingresado = col_doc.text_input(
                "4. Número de Documento (solo aprendices con excusa médica autorizada) *",
                type="password",
                placeholder="Digite su número de identificación",
            )
            pin_ingresado = ""

        if not estado_actual["abierto"] and not excusa_aprobada:
            st.warning(
                "🔒 El examen general está cerrado. Si usted presentó **excusa médica**, "
                "solicite al instructor activar su autorización individual para ingresar con su documento."
            )
        elif not doc_ingresado or (estado_actual["abierto"] and not excusa_aprobada and not pin_ingresado):
            st.info("Complete sus datos de identificación para desbloquear su formulario de entrega.")
        elif estado_actual["abierto"] and not excusa_aprobada and pin_ingresado.strip().upper() != estado_actual["pin_aula"]:
            st.error("❌ **PIN de Aula incorrecto.** Verifique el código proyectado en sala.")
        elif not validar_credenciales_aprendiz(grupo_sel, aprendiz_sel, tipo_doc_sel, doc_ingresado):
            st.error(
                "❌ **Tipo o número de documento incorrecto.** "
                "Si ya tramitó su **CC** y es mayor de edad, repórtelo al instructor para habilitarla."
            )
        else:
            entrega_previa = obtener_entrega_aprendiz(grupo_sel, aprendiz_sel)
            asignacion = obtener_asignacion_aprendiz(grupo_sel, aprendiz_sel)

            if not entrega_previa and not excusa_aprobada and asignacion["modalidad"] == "PAREJA" and asignacion["aprendiz_2"]:
                entrega_previa = obtener_entrega_aprendiz(grupo_sel, asignacion["aprendiz_2"])

            if entrega_previa:
                st.success(
                    f"🔒 **Entrega ya registrada y bloqueada** (ID #{entrega_previa['id']} — {entrega_previa['fecha_hora']}). "
                    "No se permiten envíos adicionales."
                )
                c1, c2, c3 = st.columns(3)
                c1.metric("Nota Final Registrada", f"{entrega_previa['nota_final']:.2f} / {entrega_previa['nota_maxima']:.1f}")
                c2.metric("Hoja Continua", f"{entrega_previa['nota_continua']:.2f} / 2.5")
                c3.metric("Hoja Discreta", f"{entrega_previa['nota_discreta']:.2f} / 2.5")
                st.info(f"**Retroalimentación:** {entrega_previa['retroalimentacion']}")
            else:
                st.success(f"✅ Identidad verificada ({tipo_doc_sel}): **{aprendiz_sel}**")

                st.subheader("👥 Modalidad de Presentación")
                puede_presentar = True
                if excusa_aprobada:
                    modalidad_final = "INDIVIDUAL"
                    companero_final = None
                    st.info(
                        f"🩺 **Modalidad: Trabajo Individual (Excusa Médica Autorizada)** — "
                        f"Habilitado exclusivamente para **{aprendiz_sel}** sin modificar las parejas del grupo."
                    )
                elif asignacion["modalidad"] == "PAREJA":
                    modalidad_final = "PAREJA"
                    companero_final = asignacion["aprendiz_2"]
                    st.info(
                        f"**Integrante 1:** {asignacion['aprendiz_1']}  \n"
                        f"**Integrante 2 (Pareja asignada):** {companero_final}"
                    )
                    st.markdown(f"**🔐 Validación del compañero:** {companero_final} debe digitar su propio documento.")
                    col_pt, col_pd = st.columns([1, 2])
                    tipo_doc_comp = col_pt.selectbox(
                        "Tipo de documento del compañero *", ["TI", "CC", "PPT"], key="tipo_doc_companero"
                    )
                    doc_comp = col_pd.text_input(
                        f"Número de documento de {companero_final} *",
                        type="password",
                        key="doc_companero",
                        placeholder="Lo digita el compañero",
                    )
                    if not doc_comp:
                        puede_presentar = False
                        st.info(
                            "El examen se habilita cuando su compañero valide su documento. "
                            "Si su compañero no asistió, avise al instructor para que lo registre como ausente."
                        )
                    elif not validar_credenciales_aprendiz(grupo_sel, companero_final, tipo_doc_comp, doc_comp):
                        puede_presentar = False
                        st.error(f"❌ El documento no corresponde a **{companero_final}**. El examen no se habilita.")
                    else:
                        st.success(f"✅ Compañero verificado: **{companero_final}**")
                else:
                    modalidad_final = "INDIVIDUAL"
                    companero_final = None
                    st.warning(
                        f"**Modalidad: Trabajo Individual** — {asignacion['aprendiz_1']} quedó sin pareja asignada en {grupo_sel}."
                    )

                if puede_presentar:
                    if not excusa_aprobada:
                        with st.expander("📋 Ver lista completa de parejas sorteadas en este grupo"):
                            st.dataframe(obtener_tabla_parejas(grupo_sel), width="stretch", hide_index=True)

                    st.divider()

                    st.subheader("📌 Instrucciones del Archivo Excel (.xlsx)")
                    st.markdown("""
                    Suba un único libro de Excel (`.xlsx`) con **dos hojas** nombradas exactamente **`Continua`** y **`Discreta`**, cumpliendo:
                    1. **Bases de datos:** Creadas con `=ALEATORIO()` en la hoja `Continua` y `=ALEATORIO.ENTRE(# menor, # mayor)` en la hoja `Discreta`.
                    2. **Parámetros:** Total de datos, Máximo, Mínimo, Rango, Intervalos (Regla de Sturges) y Amplitud (**continua** en `Continua` y **discreta/entera** en `Discreta`).
                    3. **Tabla de frecuencias completa:** Límites (`Lim inf`, `Lim sup`), Marca de clase (`Xi`), `fi` (`=FRECUENCIA`), `ni`, `ni%` y acumuladas (`Fi Baja`, `Fi Alta`, `Ni Baja`, `Ni Alta`, `Ni% Baja`, `Ni% Alta`) usando fórmulas dinámicas.
                    4. **Gráfica obligatoria:** **Polígono de frecuencias para datos agrupados** (gráfico de líneas con `Xi` en el eje horizontal y `fi` en el vertical) en **ambas hojas**.

                    **Calificación:** si la hoja no tiene la estructura de una tabla de frecuencias en intervalos, **no se califica**. La tabla completa con todos sus procedimientos vale hasta **3.0**; con el polígono bien elaborado, hasta **5.0**. Un histograma no reemplaza el polígono.
                    """)

                    archivo_excel = st.file_uploader("6. Adjunte su archivo de Excel finalizado (.xlsx) *", type=["xlsx"])

                    if st.button("🚀 Entregar y Calificar Examen", type="primary", width="stretch"):
                        if not obtener_estado_examen()["abierto"] and not tiene_excusa_autorizada(grupo_sel, aprendiz_sel):
                            st.error("⏰ El tiempo del examen acaba de finalizar. No se recibió la entrega.")
                        elif esta_ausente(grupo_sel, aprendiz_sel) and not tiene_excusa_autorizada(grupo_sel, aprendiz_sel):
                            st.error("🚫 Acceso bloqueado: usted figura como ausente en la sesión de hoy.")
                        elif ya_entrego(grupo_sel, aprendiz_sel) or (companero_final and ya_entrego(grupo_sel, companero_final)):
                            st.error("🚫 Ya existe una entrega registrada para usted o su pareja en este examen.")
                        elif companero_final and not validar_credenciales_aprendiz(
                            grupo_sel, companero_final, st.session_state.get("tipo_doc_companero", ""), st.session_state.get("doc_companero", "")
                        ):
                            st.error("🚫 Su compañero debe validar su documento antes de enviar.")
                        elif not archivo_excel:
                            st.error("⚠️ Debe adjuntar el archivo de Excel (.xlsx) antes de enviar.")
                        else:
                            with st.spinner("Auditando fórmulas, bases aleatorias, tablas de frecuencia y gráficos en ambas hojas..."):
                                archivo_bytes = archivo_excel.getvalue()
                                archivo_excel.seek(0)
                                resultado, auditoria = evaluar_examen_estadistica(archivo_excel)

                                registro = {
                                    "grupo": grupo_sel,
                                    "aprendiz_1": aprendiz_sel,
                                    "aprendiz_2": companero_final,
                                    "modalidad": modalidad_final,
                                    "nota_final": resultado.nota_total,
                                    "nota_maxima": resultado.nota_maxima,
                                    "nota_continua": resultado.nota_hoja_continua,
                                    "nota_discreta": resultado.nota_hoja_discreta,
                                    "retroalimentacion": resultado.retroalimentacion_general,
                                    "autor_excel": auditoria["metadatos"]["creador"],
                                    "editor_excel": auditoria["metadatos"]["ultimo_editor"],
                                    "fecha_creacion_excel": auditoria["metadatos"]["fecha_creacion"],
                                    "huella_datos": auditoria["huella_datos"],
                                    "nombre_archivo": archivo_excel.name,
                                    "archivo_blob": archivo_bytes,
                                }
                                alertas = guardar_entrega(registro)

                            st.success(
                                f"✅ Examen calificado y registrado para **{aprendiz_sel}**"
                                + (f" y **{companero_final}**" if companero_final else "")
                            )

                            for alerta in alertas:
                                st.warning(alerta)

                            c1, c2, c3 = st.columns(3)
                            c1.metric("Nota Final", f"{resultado.nota_total:.2f} / {resultado.nota_maxima:.1f}")
                            c2.metric("Hoja Continua", f"{resultado.nota_hoja_continua:.2f} / 2.5")
                            c3.metric("Hoja Discreta", f"{resultado.nota_hoja_discreta:.2f} / 2.5")

                            st.write("### Retroalimentación General")
                            st.write(resultado.retroalimentacion_general)

                            st.write("### Desglose por Criterios")
                            for item in resultado.desglose_rubrica:
                                st.markdown(
                                    f"- **[{item.hoja}] {item.criterio}** (`{item.puntaje_obtenido}/{item.puntaje_maximo} pts`): {item.observacion}"
                                )

# ==============================================================================
# PESTAÑA 2: PANEL DEL INSTRUCTOR
# ==============================================================================
with tab_docente:
    clave_ingresada = st.text_input("Ingrese la contraseña del instructor", type="password")

    if clave_ingresada == CLAVE_DOCENTE:
        st.success("Acceso concedido al panel de control.")

        # --- SECCIÓN 1: TEMPORIZADOR Y PIN ---
        st.subheader("1. Control de Tiempo y PIN de Acceso en Aula")
        estado_admin = obtener_estado_examen()
        if estado_admin["abierto"]:
            mins_rest = estado_admin["segundos_restantes"] // 60
            segs_rest = estado_admin["segundos_restantes"] % 60
            st.success(
                f"🟢 **Examen ABIERTO** | Tiempo restante: **{mins_rest:02d}:{segs_rest:02d}** | "
                f"PIN vigente en sala: **`{estado_admin['pin_aula']}`**"
            )
        else:
            st.warning("🔴 **Examen CERRADO** (los aprendices no pueden subir archivos en este momento).")

        col_t1, col_t2, col_t3 = st.columns([1, 1, 1])
        minutos_examen = col_t1.number_input("Duración (minutos)", min_value=5, max_value=240, value=60, step=5)
        pin_sala = col_t2.text_input("PIN de Aula (para proyectar)", value=estado_admin["pin_aula"])

        if col_t3.button("▶️ Iniciar / Reiniciar Tiempo", type="primary", width="stretch"):
            configurar_temporizador(int(minutos_examen), pin_sala)
            st.success(f"Temporizador iniciado por {minutos_examen} minutos con PIN '{pin_sala.upper()}'.")
            st.rerun()

        if st.button("⏹️ Cerrar Entregas Ahora"):
            detener_temporizador()
            st.warning("Recepción de exámenes cerrada.")
            st.rerun()

        st.markdown("**⏱️ Ajustar tiempo sin reiniciar el examen** (por ejemplo, si se cae el internet)")
        col_aj1, col_aj2, col_aj3 = st.columns([1, 1, 1])
        minutos_ajuste = col_aj1.number_input("Minutos a ajustar", min_value=1, max_value=120, value=5, step=1)
        if col_aj2.button("➕ Añadir tiempo", width="stretch"):
            ajustar_tiempo_examen(int(minutos_ajuste))
            st.session_state["msg_tiempo"] = f"Se añadieron {int(minutos_ajuste)} minutos al examen."
            st.rerun()
        if col_aj3.button("➖ Restar tiempo", width="stretch"):
            ajustar_tiempo_examen(-int(minutos_ajuste))
            st.session_state["msg_tiempo"] = f"Se restaron {int(minutos_ajuste)} minutos al examen."
            st.rerun()
        if st.session_state.get("msg_tiempo"):
            st.success(st.session_state.pop("msg_tiempo"))

        st.divider()

        # --- SECCIÓN 2: GESTIÓN DE SORTEO Y AUSENTES ---
        st.subheader("2. Gestión de Sorteo y Ausentes por Grupo")
        g_admin = st.selectbox("Seleccione grupo a gestionar", list(GRUPOS.keys()), key="admin_g")
        opciones_grupo = sorted(GRUPOS[g_admin])
        ausentes_guardados = [a for a in obtener_ausentes_grupo(g_admin) if a in opciones_grupo]
        ausentes_sel = st.multiselect(
            f"Marque los aprendices ausentes hoy en {g_admin} ({len(opciones_grupo)} aprendices). Quedará bloqueado su ingreso al examen y se rearmarán las parejas:",
            options=opciones_grupo,
            default=ausentes_guardados,
            key=f"ausentes_{g_admin}",
        )
        if ausentes_guardados:
            st.warning(f"🔒 Aprendices bloqueados por inasistencia en {g_admin}: **{', '.join(ausentes_guardados)}**")

        modo_parejas = st.radio(
            "Modo de conformación de parejas",
            ["✋ Manual (ajustar sin desarmar las parejas actuales)", "🎲 Aleatorio (re-sortear todo el grupo)"],
            key=f"modo_parejas_{g_admin}",
            horizontal=True,
        )

        if st.session_state.get("msg_parejas"):
            st.success(st.session_state.pop("msg_parejas"))

        if modo_parejas.startswith("✋"):
            if st.button("💾 Guardar Ausentes sin Re-sortear", type="primary", key=f"aus_manual_{g_admin}"):
                guardar_ausentes_sin_resorteo(g_admin, ausentes_sel)
                st.session_state["msg_parejas"] = (
                    f"Ausentes de {g_admin} guardados. Solo se retiraron de sus equipos; "
                    "si su compañero quedó solo, pasó a trabajo individual. Las demás parejas no cambiaron."
                )
                st.rerun()

            st.markdown("**Formar pareja manualmente**")
            disponibles_manual = [a for a in opciones_grupo if a not in ausentes_guardados]
            SOLO = "— Trabajo individual —"
            col_m1, col_m2 = st.columns(2)
            m_a1 = col_m1.selectbox("Integrante 1", disponibles_manual, key=f"man_a1_{g_admin}")
            m_a2 = col_m2.selectbox(
                "Integrante 2",
                [SOLO] + [a for a in disponibles_manual if a != m_a1],
                key=f"man_a2_{g_admin}",
            )
            companero_manual = None if m_a2 == SOLO else m_a2

            for persona in [m_a1] + ([companero_manual] if companero_manual else []):
                actual = obtener_asignacion_aprendiz(g_admin, persona)
                texto_actual = f"con {actual['aprendiz_2']}" if actual["aprendiz_2"] else "individual"
                aviso = " ⚠️ ya tiene entrega registrada" if ya_entrego(g_admin, persona) else ""
                st.caption(f"Hoy: **{persona}** está {texto_actual}.{aviso}")

            if st.button("🤝 Asignar Pareja", key=f"btn_manual_{g_admin}"):
                asignar_pareja_manual(g_admin, m_a1, companero_manual)
                st.session_state["msg_parejas"] = (
                    f"Listo: {m_a1}" + (f" y {companero_manual} quedaron en pareja." if companero_manual else " quedó en trabajo individual.")
                    + " Si alguno tenía otro compañero, ese compañero pasó a individual."
                )
                st.rerun()
        else:
            st.warning(
                "⚠️ El re-sorteo desarma **todas** las parejas de este grupo. "
                "No lo use si el examen ya comenzó."
            )
            confirmar_sorteo = st.checkbox(
                f"Entiendo que se re-sortearán todas las parejas de {g_admin}", key=f"conf_sorteo_{g_admin}"
            )
            if st.button("🔄 Guardar Ausentes y Re-sortear Parejas", type="primary", disabled=not confirmar_sorteo):
                nueva_semilla = random.randint(10000, 99999)
                generar_parejas_grupo(
                    g_admin,
                    ausentes=ausentes_sel,
                    forzar_nuevo=True,
                    semilla=nueva_semilla,
                )
                st.success(f"Ausentes bloqueados y parejas de {g_admin} actualizadas automáticamente.")
                st.rerun()

        st.dataframe(obtener_tabla_parejas(g_admin), width="stretch", hide_index=True)

        st.divider()

        # --- SECCIÓN 3: VALIDACIÓN DE CAMBIO DE DOCUMENTO (TI -> CC) ---
        st.subheader("3. Aprobar Cambio de Documento (TI → CC)")
        st.caption(
            "Si un aprendiz registrado con TI ya cumplió la mayoría de edad y presenta su Cédula de Ciudadanía, "
            "valide el documento físico y regístrelo aquí para habilitar su ingreso."
        )
        col_d1, col_d2, col_d3 = st.columns([1, 2, 1])
        g_doc = col_d1.selectbox("Ficha del aprendiz", list(GRUPOS.keys()), key="doc_g")
        a_doc = col_d2.selectbox("Seleccione al aprendiz", sorted(GRUPOS[g_doc]), key="doc_a")
        tipo_actual, num_actual = obtener_documento_vigente(g_doc, a_doc)
        nuevo_num_cc = col_d3.text_input(
            f"Nuevo número CC (actual: {tipo_actual} {num_actual})",
            placeholder="Ej: 1045123456",
        )
        if st.button("✅ Aprobar y Actualizar a CC"):
            if nuevo_num_cc.strip().isdigit() and len(nuevo_num_cc.strip()) >= 6:
                actualizar_documento_aprendiz(g_doc, a_doc, nuevo_num_cc, "CC")
                st.success(f"Documento de **{a_doc}** actualizado a **CC {nuevo_num_cc.strip()}**.")
                st.rerun()
            else:
                st.error("⚠️ Ingrese un número de cédula válido (solo dígitos, sin puntos ni espacios).")

        st.divider()

        # --- SECCIÓN 4: HABILITAR EXAMEN INDIVIDUAL POR EXCUSA MÉDICA ---
        st.subheader("4. Autorizar Examen Individual por Excusa Médica / Incapacidad")
        st.caption(
            "Habilita el acceso individual a un aprendiz que presentó soporte de incapacidad, "
            "sin re-sortear parejas y aunque el temporizador general del grupo esté cerrado."
        )
        col_e1, col_e2 = st.columns([1, 2])
        g_exc = col_e1.selectbox("Ficha del aprendiz", list(GRUPOS.keys()), key="exc_g")
        a_exc = col_e2.selectbox("Seleccione al aprendiz", sorted(GRUPOS[g_exc]), key="exc_a")

        estado_exc_actual = tiene_excusa_autorizada(g_exc, a_exc)
        check_exc = st.checkbox(
            f"✔️ El aprendiz {a_exc} me entregó evidencia de incapacidad médica (habilitar examen individual)",
            value=estado_exc_actual,
            key=f"chk_exc_{g_exc}_{a_exc}",
        )
        obs_exc = st.text_input(
            "Soporte / Observación (opcional)",
            placeholder="Ej: Incapacidad EPS 2 días verificada",
            key="obs_exc",
        )
        if st.button("💾 Guardar Estado de Excusa Médica", type="primary"):
            autorizar_excusa_medica(g_exc, a_exc, check_exc, obs_exc)
            if check_exc:
                st.success(f"🩺 Examen individual habilitado para **{a_exc}** ({g_exc}).")
            else:
                st.warning(f"Autorización retirada para **{a_exc}**.")
            st.rerun()

        df_excusas = obtener_excusas_autorizadas()
        if not df_excusas.empty:
            st.dataframe(df_excusas, width="stretch", hide_index=True)

        st.divider()

        # --- SECCIÓN 5: CONSOLIDADO Y DESCARGAS ---
        st.subheader("5. Consolidado de Calificaciones y Auditoría Anti-Plagio")

        st.markdown("**Notas definitivas por aprendiz**")
        st.caption(
            "Quien asistió y no entregó queda con 0.0 al cerrar el examen. Para presentarlo en otra fecha, "
            "habilítelo en la sección 4; mientras esté habilitado aparece como pendiente y no como cero."
        )
        g_cons = st.multiselect("Grupos", list(GRUPOS.keys()), default=list(GRUPOS.keys()), key="g_cons")
        df_cons = obtener_consolidado_por_aprendiz(g_cons, examen_abierto=obtener_estado_examen()["abierto"])
        if not df_cons.empty:
            resumen = df_cons["Estado"].value_counts()
            st.caption(" • ".join(f"{k}: {v}" for k, v in resumen.items()))
        st.dataframe(df_cons, width="stretch", hide_index=True)
        buffer_cons = io.BytesIO()
        with pd.ExcelWriter(buffer_cons, engine="openpyxl") as writer:
            df_cons.to_excel(writer, index=False, sheet_name="Notas_Definitivas")
        st.download_button(
            label="📥 Descargar Notas Definitivas por Aprendiz (.xlsx)",
            data=buffer_cons.getvalue(),
            file_name="Notas_Definitivas_por_Aprendiz.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

        st.markdown("**Detalle de entregas**")
        df_notas = obtener_todas_las_entregas()

        if df_notas.empty:
            st.info("Aún no se han recibido entregas de los aprendices.")
        else:
            filtro_g = st.multiselect("Filtrar por grupo", list(GRUPOS.keys()), default=list(GRUPOS.keys()))
            df_filtrado = df_notas[df_notas["grupo"].isin(filtro_g)]
            st.dataframe(df_filtrado, width="stretch", hide_index=True)

            buffer = io.BytesIO()
            with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
                df_filtrado.to_excel(writer, index=False, sheet_name="Notas_Examen")

            zip_bytes, total_archivos = generar_zip_entregas(filtro_g)

            col_dl1, col_dl2 = st.columns(2)
            col_dl1.download_button(
                label="📥 Descargar Consolidado de Notas en Excel (.xlsx)",
                data=buffer.getvalue(),
                file_name="Consolidado_Notas_Estadistica.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                width="stretch",
            )
            col_dl2.download_button(
                label=f"📦 Descargar Evidencias Excel en ZIP ({total_archivos} archivos)",
                data=zip_bytes,
                file_name="Evidencias_Excel_SENA.zip",
                mime="application/zip",
                disabled=(total_archivos == 0),
                width="stretch",
            )

            st.divider()

            # --- SECCIÓN 6: HABILITAR REENVÍO ---
            st.subheader("6. Habilitar Reenvío (Eliminar Entrega por Error)")
            opciones_borrar = {
                f"ID {row['id']} | {row['grupo']} — {row['aprendiz_1']}"
                + (f" y {row['aprendiz_2']}" if row["aprendiz_2"] else " (Individual)"): int(row["id"])
                for _, row in df_filtrado.iterrows()
            }
            entrega_a_borrar = st.selectbox(
                "Seleccione la entrega que desea anular para que el aprendiz vuelva a subir su archivo:",
                list(opciones_borrar.keys()),
            )
            if st.button("🗑️ Eliminar Entrega y Habilitar Nuevo Envío"):
                eliminar_entrega(opciones_borrar[entrega_a_borrar])
                st.success("✅ Entrega eliminada. El aprendiz o pareja ya puede volver a subir su archivo.")
                st.rerun()
    elif clave_ingresada:
        st.error("Contraseña incorrecta.")

# --- PIE DE PÁGINA INSTITUCIONAL Y AUTORÍA ---
st.markdown(
    """
    <div class="sena-footer" style="flex-wrap: wrap; gap: 10px;">
        <div>
            <strong>Servicio Nacional de Aprendizaje — SENA</strong> • Formación Profesional Integral<br>
            <span style="font-size: 0.82rem; color: #007832; font-weight: 600;">
                By Jesús D. Zamora Thowinsson. &nbsp;|&nbsp; © Copyright 2026, Msc. Jesús Zamora Thowinsson.
            </span>
        </div>
        <div style="text-align: right;">
            <span class="web">www.sena.edu.co</span> &nbsp;|&nbsp; @SENAcomunica
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)
