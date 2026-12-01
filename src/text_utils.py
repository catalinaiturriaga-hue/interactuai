"""Normalización de texto en español para búsqueda y clasificación."""

import re
import unicodedata

STOPWORDS = set(
    """a al algo algun alguna algunas alguno algunos ante antes como con contra cual cuales
    cuando de del desde donde dos el ella ellas ellos en entre era es esa esas ese eso esos
    esta estan estas este esto estos fue ha hay la las le les lo los mas me mi mis muy no nos
    o os otra otro para pero poco por porque que quien se ser si sin sobre su sus tambien te
    tiene tienen tu tus un una uno unos y ya yo puedo quiero saber cuanto cuanta cuantos
    cuantas hola gracias necesito""".split()
)


def sin_tildes(texto: str) -> str:
    nfkd = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def normalizar(texto: str) -> str:
    return sin_tildes(texto.lower())


def tokenizar(texto: str) -> list[str]:
    palabras = re.findall(r"[a-z0-9ñ]+", normalizar(texto))
    return [p for p in palabras if p not in STOPWORDS and len(p) > 1]
