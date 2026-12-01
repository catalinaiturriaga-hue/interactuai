"""Asignación 50/50 al grupo A o B.

El grupo se deriva del session_id con un hash: es aleatorio entre sesiones,
pero siempre el mismo para una sesión dada, así que se mantiene al recargar
la página (el session_id vive en la URL).
"""

import hashlib

GRUPO_A = "A"  # solo voz de Admisión
GRUPO_B = "B"  # Admisión + Profesor, Alumno y Egresado


def asignar_grupo(session_id: str) -> str:
    digest = hashlib.sha256(session_id.encode("utf-8")).digest()
    return GRUPO_A if digest[0] % 2 == 0 else GRUPO_B
