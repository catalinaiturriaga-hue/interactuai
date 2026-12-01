"""Asigna categoria_pregunta.

Por defecto usa reglas por palabras clave (sin costo). Si CLASIFICAR_CON_LLM
está activo, consulta a Haiku y cae a las reglas si algo falla.
"""

from src import config
from src.text_utils import normalizar


def clasificar_por_reglas(pregunta: str) -> str:
    texto = normalizar(pregunta)
    mejor, mejor_puntaje = config.CATEGORIA_OTRA, 0
    for categoria, claves in config.CATEGORIAS.items():
        puntaje = sum(1 for clave in claves if clave in texto)
        if puntaje > mejor_puntaje:
            mejor, mejor_puntaje = categoria, puntaje
    if mejor_puntaje == 0 and any(n in texto for n in config.NOMBRES_CARRERAS):
        return "carreras_y_mallas"
    return mejor


def clasificar(pregunta: str, cliente=None) -> str:
    if not config.CLASIFICAR_CON_LLM or cliente is None:
        return clasificar_por_reglas(pregunta)
    opciones = list(config.CATEGORIAS) + [config.CATEGORIA_OTRA]
    try:
        resp = cliente.messages.create(
            model=config.MODELO_CLASIFICACION,
            max_tokens=10,
            system=("Clasifica la pregunta de un postulante universitario. Responde solo con "
                    "una de estas etiquetas: " + ", ".join(opciones)),
            messages=[{"role": "user", "content": pregunta}],
        )
        etiqueta = resp.content[0].text.strip().lower()
        return etiqueta if etiqueta in opciones else clasificar_por_reglas(pregunta)
    except Exception:
        return clasificar_por_reglas(pregunta)
