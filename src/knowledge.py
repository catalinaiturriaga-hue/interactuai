"""Carga de fragmentos de documentos oficiales y búsqueda BM25."""

import json
from dataclasses import dataclass
from pathlib import Path

from rank_bm25 import BM25Okapi

from src.text_utils import tokenizar

RUTA_KNOWLEDGE = Path(__file__).resolve().parent.parent / "data" / "knowledge.jsonl"


@dataclass
class Fragmento:
    id: str
    texto: str
    fuente: str
    url: str = ""
    fecha: str = ""
    pagina: str = ""


class BaseConocimiento:
    def __init__(self, fragmentos: list[Fragmento]):
        self.fragmentos = fragmentos
        corpus = [tokenizar(f"{f.fuente} {f.texto}") for f in fragmentos]
        self._bm25 = BM25Okapi(corpus) if fragmentos else None

    @classmethod
    def desde_archivo(cls, ruta: Path = RUTA_KNOWLEDGE) -> "BaseConocimiento":
        fragmentos = []
        if ruta.exists():
            with ruta.open(encoding="utf-8") as fh:
                for linea in fh:
                    linea = linea.strip()
                    if linea:
                        d = json.loads(linea)
                        fragmentos.append(Fragmento(**{k: str(v) for k, v in d.items()
                                                       if k in Fragmento.__dataclass_fields__}))
        return cls(fragmentos)

    def __len__(self) -> int:
        return len(self.fragmentos)

    def buscar(self, consulta: str, k: int = 5) -> list[tuple[Fragmento, float]]:
        if not self._bm25:
            return []
        tokens = tokenizar(consulta)
        if not tokens:
            return []
        puntajes = self._bm25.get_scores(tokens)
        orden = sorted(range(len(puntajes)), key=lambda i: puntajes[i], reverse=True)[:k * 40]
        # Diversidad: máximo 3 fragmentos de la misma sección, para que una tabla
        # larga no copie todo el contexto.
        elegidos, por_seccion = [], {}
        for i in orden:
            if puntajes[i] <= 0 or len(elegidos) == k:
                break
            seccion = self.fragmentos[i].texto.split("]", 1)[0]
            if por_seccion.get(seccion, 0) >= 3:
                continue
            por_seccion[seccion] = por_seccion.get(seccion, 0) + 1
            elegidos.append((self.fragmentos[i], float(puntajes[i])))
        return elegidos
