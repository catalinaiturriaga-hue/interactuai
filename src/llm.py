"""Generación de respuestas con Claude, solo a partir de los documentos."""

from src import config
from src.knowledge import Fragmento


def respuesta_sin_evidencia(derivacion: str) -> str:
    return (
        "No tengo ese dato en los documentos oficiales que manejo. "
        f"Para resolverlo con certeza, te recomiendo consultar {derivacion}."
    )


def respuesta_tope_alcanzado(derivacion: str) -> str:
    return (
        "Llegaste al máximo de preguntas de esta sesión del prototipo. "
        f"Para seguir resolviendo dudas, visita {derivacion}."
    )


def _bloque_contexto(fragmentos: list[Fragmento]) -> str:
    partes = []
    for i, f in enumerate(fragmentos, 1):
        ref = f.fuente + (f", p. {f.pagina}" if f.pagina else "")
        partes.append(f"<documento n=\"{i}\" fuente=\"{ref}\">\n{f.texto}\n</documento>")
    return "\n\n".join(partes)


def generar_respuesta(cliente, sistema: str, pregunta: str, fragmentos: list[Fragmento],
                      historial: list[dict]) -> str:
    """historial: mensajes previos [{'rol','texto'}], ya enmascarados."""
    mensajes = []
    previos = historial[-(config.TURNOS_DE_HISTORIAL * 2):] if config.TURNOS_DE_HISTORIAL else []
    for m in previos:
        mensajes.append({"role": "user" if m["rol"] == "user" else "assistant",
                         "content": m["texto"]})
    contenido = (
        "Documentos oficiales disponibles para responder:\n\n"
        f"{_bloque_contexto(fragmentos)}\n\n"
        f"Pregunta del postulante: {pregunta}"
    )
    mensajes.append({"role": "user", "content": contenido})
    # El historial debe empezar con un mensaje del usuario.
    while mensajes and mensajes[0]["role"] != "user":
        mensajes.pop(0)

    resp = cliente.messages.create(
        model=config.MODELO_RESPUESTA,
        max_tokens=config.MAX_TOKENS_RESPUESTA,
        # El prompt de sistema se repite en cada llamada: se cachea para abaratarlo.
        system=[{"type": "text", "text": sistema, "cache_control": {"type": "ephemeral"}}],
        messages=mensajes,
    )
    return "".join(b.text for b in resp.content if getattr(b, "type", "") == "text").strip()
