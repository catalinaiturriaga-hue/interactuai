"""Detección y enmascarado de datos personales antes de guardarlos."""

import re

PATRONES = {
    "RUT": re.compile(r"\b\d{1,2}\.?\d{3}\.?\d{3}\s?-\s?[\dkK]\b"),
    "CORREO": re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"),
    "TELEFONO": re.compile(r"(?:\+?56\s?)?\b9\s?\d{4}\s?\d{4}\b"),
}


def detectar(texto: str) -> list[str]:
    return [tipo for tipo, patron in PATRONES.items() if patron.search(texto)]


def enmascarar(texto: str) -> str:
    for tipo, patron in PATRONES.items():
        texto = patron.sub(f"[{tipo} OCULTO]", texto)
    return texto


AVISO_DATOS = (
    "Por tu seguridad, no compartas tu RUT, teléfono ni correo en este chat. "
    "Si escribiste alguno, lo ocultamos antes de guardar la conversación."
)
