"""Arma el prompt de sistema según la voz elegida."""

from functools import lru_cache
from pathlib import Path

from src import config

RUTA_PROMPTS = Path(__file__).resolve().parent.parent / "prompts"


@lru_cache(maxsize=None)
def _leer(nombre: str) -> str:
    return (RUTA_PROMPTS / f"{nombre}.md").read_text(encoding="utf-8").strip()


def prompt_sistema(voz: str, derivacion: str) -> str:
    if voz not in config.VOCES:
        voz = config.VOZ_POR_DEFECTO
    base = _leer("base").replace("{DERIVACION}", derivacion)
    return f"{base}\n\n## Voz para esta conversación\n\n{_leer(voz)}"


def es_perspectiva_simulada(voz: str) -> bool:
    return voz != "admision"
