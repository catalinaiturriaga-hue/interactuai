"""Identificador anónimo de sesión, reloj y contador de preguntas."""

import time
import uuid

import streamlit as st


def obtener_session_id() -> str:
    """Devuelve el session_id anónimo, guardado en la URL (?sid=...) para
    que un recargo de página conserve la misma sesión y el mismo grupo."""
    sid = st.query_params.get("sid")
    if not sid or not _es_uuid(sid):
        sid = str(uuid.uuid4())
        st.query_params["sid"] = sid
    return sid


def _es_uuid(valor: str) -> bool:
    try:
        uuid.UUID(valor)
        return True
    except (ValueError, TypeError):
        return False


def iniciar_estado() -> None:
    estado = st.session_state
    estado.setdefault("mensajes", [])          # [{"rol": "user"|"assistant", "texto": str}]
    estado.setdefault("inicio_chat", None)     # timestamp del primer mensaje
    estado.setdefault("n_preguntas", 0)
    estado.setdefault("ultima_fila", None)     # referencia a la última fila registrada
    estado.setdefault("cta_clic", False)
    estado.setdefault("encuesta_enviada", False)
    estado.setdefault("lead_enviado", False)


def marcar_inicio_si_corresponde() -> None:
    if st.session_state.inicio_chat is None:
        st.session_state.inicio_chat = time.time()


def segundos_en_chat() -> int:
    inicio = st.session_state.inicio_chat
    return int(time.time() - inicio) if inicio else 0
