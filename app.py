"""InteractUAI · prototipo académico de asistente de Admisión UAI con test A/B de voces."""

import anthropic
import streamlit as st

from src import config
from src.ab_test import GRUPO_B, asignar_grupo
from src.classifier import clasificar
from src.knowledge import BaseConocimiento
from src.llm import (generar_respuesta, respuesta_sin_evidencia,
                     respuesta_tope_alcanzado)
from src.logger import ahora, crear_registro
from src.personas import es_perspectiva_simulada, prompt_sistema
from src.privacy import AVISO_DATOS, detectar, enmascarar
from src.session import (iniciar_estado, marcar_inicio_si_corresponde,
                         obtener_session_id, segundos_en_chat)

st.set_page_config(page_title=config.TITULO_APP, page_icon="🎓", layout="centered")


# --- Recursos compartidos ----------------------------------------------------

def secreto(nombre: str, defecto=None):
    try:
        return st.secrets.get(nombre, defecto)
    except Exception:  # no hay secrets.toml (por ejemplo, en local)
        return defecto


@st.cache_resource(show_spinner="Preparando los documentos oficiales de Admisión (solo la primera vez)…")
def cargar_conocimiento() -> BaseConocimiento:
    base = BaseConocimiento.desde_archivo()
    if len(base) == 0:
        # Primera vez en el servidor: descarga las páginas públicas de uai.cl y arma la base.
        from scripts.build_knowledge import main as construir
        from src.fuente_uai import descargar
        try:
            descargar()
            construir()
        except Exception as e:
            print(f"[conocimiento] no se pudo construir la base: {e}")
        base = BaseConocimiento.desde_archivo()
    return base


@st.cache_resource
def _cliente_para(clave: str):
    return anthropic.Anthropic(api_key=clave)


def cliente_anthropic():
    # La clave se lee en cada carga: si se agrega en Secrets después, se toma sin reiniciar.
    clave = secreto("ANTHROPIC_API_KEY")
    return _cliente_para(clave) if clave else None


@st.cache_resource
def _registro_para(sheet_id):
    try:
        return crear_registro(st.secrets)
    except Exception:
        return crear_registro({})


def registro():
    return _registro_para(secreto("SHEET_ID"))


CTA_URL = secreto("CTA_URL", config.CTA_URL)
AGENDAR_URL = secreto("AGENDAR_URL", config.AGENDAR_URL)
DERIVACION = f"{config.DERIVACION_TEXTO} ({secreto('DERIVACION_URL', config.DERIVACION_URL)})"

conocimiento = cargar_conocimiento()
cliente = cliente_anthropic()
reg = registro()

# --- Sesión y grupo ---------------------------------------------------------

sid = obtener_session_id()
grupo = asignar_grupo(sid)
iniciar_estado()
estado = st.session_state
estado.setdefault("voz", config.VOZ_POR_DEFECTO)


def registrar_cambios(cambios: dict) -> None:
    """Actualiza la última fila de la sesión (clic CTA, encuesta)."""
    if estado.ultima_fila is None:
        return
    cambios = {**cambios, "tiempo_en_chat_segundos": segundos_en_chat()}
    try:
        reg.actualizar_log(estado.ultima_fila, cambios)
    except Exception as e:  # el registro nunca debe botar la app
        print(f"[logger] error al actualizar: {e}")


# --- Encabezado --------------------------------------------------------------

st.warning(config.AVISO_PROTOTIPO)
st.title(config.TITULO_APP)
st.caption(config.SUBTITULO_APP)

if cliente is None:
    st.error("Falta la clave ANTHROPIC_API_KEY en Secrets. La app no puede responder todavía.")
if len(conocimiento) == 0:
    st.error("Aún no hay documentos cargados (data/knowledge.jsonl está vacío).")

# --- Selector de voces (solo grupo B) ---------------------------------------

if grupo == GRUPO_B:
    claves = list(config.VOCES)
    estado.voz = st.radio(
        "¿Desde qué perspectiva quieres que te responda?",
        claves,
        index=claves.index(estado.voz),
        format_func=lambda k: config.VOCES[k],
        horizontal=True,
    )
    if es_perspectiva_simulada(estado.voz):
        st.caption("Perspectiva simulada: el tono cambia, pero la información sale de los "
                   "mismos documentos oficiales.")
else:
    estado.voz = config.VOZ_POR_DEFECTO

# --- CTA fijo ----------------------------------------------------------------

if st.button(config.CTA_TEXTO, type="primary", use_container_width=True):
    estado.cta_clic = True
    registrar_cambios({"conversion_clic_cta": True})
if estado.cta_clic:
    col1, col2 = st.columns(2)
    col1.link_button("Cómo postular ↗", CTA_URL, use_container_width=True)
    col2.link_button("Agendar asesoría ↗", AGENDAR_URL, use_container_width=True)

# --- Historial ----------------------------------------------------------------

for m in estado.mensajes:
    with st.chat_message(m["rol"]):
        if m.get("etiqueta"):
            st.caption(m["etiqueta"])
        st.markdown(m["texto"])

# --- Nueva pregunta -----------------------------------------------------------

pregunta = st.chat_input("Escribe tu pregunta sobre la admisión a la UAI")

if pregunta:
    marcar_inicio_si_corresponde()
    datos_sensibles = detectar(pregunta)
    pregunta_segura = enmascarar(pregunta)
    historial_previo = list(estado.mensajes)

    estado.mensajes.append({"rol": "user", "texto": pregunta_segura})
    with st.chat_message("user"):
        st.markdown(pregunta_segura)

    voz = estado.voz
    etiqueta = f"{config.VOCES[voz]} · perspectiva simulada" if es_perspectiva_simulada(voz) \
        else config.VOCES[voz]

    with st.chat_message("assistant"):
        st.caption(etiqueta)
        with st.spinner("Buscando en los documentos oficiales…"):
            if estado.n_preguntas >= config.MAX_PREGUNTAS_POR_SESION:
                respuesta = respuesta_tope_alcanzado(DERIVACION)
            else:
                resultados = conocimiento.buscar(pregunta_segura, k=config.FRAGMENTOS_POR_PREGUNTA)
                fragmentos = [f for f, p in resultados if p >= config.PUNTAJE_MINIMO_BM25]
                if cliente is None:
                    respuesta = ("El asistente todavía no está configurado para responder. "
                                 f"Mientras tanto, puedes consultar {DERIVACION}.")
                elif not fragmentos:
                    respuesta = respuesta_sin_evidencia(DERIVACION)
                else:
                    try:
                        respuesta = generar_respuesta(
                            cliente, prompt_sistema(voz, DERIVACION), pregunta_segura,
                            fragmentos, historial_previo)
                    except anthropic.APIError as e:
                        print(f"[llm] error: {e}")
                        respuesta = ("Tuve un problema técnico para responder. "
                                     f"Inténtalo de nuevo en un momento o visita {DERIVACION}.")
            if datos_sensibles:
                respuesta = f"{AVISO_DATOS}\n\n{respuesta}"
        st.markdown(respuesta)

    estado.mensajes.append({"rol": "assistant", "texto": respuesta, "etiqueta": etiqueta})
    estado.n_preguntas += 1

    fila = {
        "fecha_hora": ahora(),
        "session_id": sid,
        "grupo_ab": grupo,
        "voz": voz,
        "categoria_pregunta": clasificar(pregunta_segura, cliente),
        "pregunta": pregunta_segura,
        "respuesta": respuesta,
        "numero_pregunta": estado.n_preguntas,
        "tiempo_en_chat_segundos": segundos_en_chat(),
        "conversion_clic_cta": estado.cta_clic,
        "duda_resuelta": config.DUDA_RESUELTA_INICIAL,
        "calificacion": "",
    }
    try:
        estado.ultima_fila = reg.agregar_log(fila)
    except Exception as e:
        print(f"[logger] error al registrar: {e}")

# --- Encuesta y lead (después de la primera respuesta) ----------------------

if estado.n_preguntas > 0:
    with st.expander("¿Te sirvió? Cuéntanos en 10 segundos", expanded=not estado.encuesta_enviada):
        if estado.encuesta_enviada:
            st.success("¡Gracias por tu respuesta!")
        else:
            with st.form("encuesta"):
                duda = st.radio("¿Se resolvió tu duda?", config.OPCIONES_DUDA_RESUELTA,
                                horizontal=True)
                nota = st.slider("¿Qué nota le pones a esta conversación?", 1, 7, 5)
                if st.form_submit_button("Enviar"):
                    estado.encuesta_enviada = True
                    registrar_cambios({"duda_resuelta": duda, "calificacion": nota})
                    st.rerun()

    with st.expander("¿Quieres recibir más información por correo?"):
        if estado.lead_enviado:
            st.success("Listo, guardamos tu correo.")
        else:
            with st.form("lead"):
                correo = st.text_input("Tu correo")
                acepto = st.checkbox("Acepto que el equipo de este prototipo académico use mi "
                                     "correo solo para contactarme sobre la admisión a la UAI.")
                if st.form_submit_button("Enviar"):
                    if not acepto:
                        st.error("Necesitamos tu consentimiento para guardar el correo.")
                    elif "@" not in correo or "." not in correo.split("@")[-1]:
                        st.error("Revisa el formato del correo.")
                    else:
                        try:
                            reg.agregar_lead({"fecha_hora": ahora(), "session_id": sid,
                                              "grupo_ab": grupo, "correo": correo.strip(),
                                              "consentimiento": True})
                            estado.lead_enviado = True
                            st.rerun()
                        except Exception as e:
                            print(f"[logger] error lead: {e}")
                            st.error("No pudimos guardar el correo. Inténtalo más tarde.")

st.divider()
st.caption(config.PIE_DE_PAGINA)
