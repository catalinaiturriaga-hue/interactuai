"""Descarga las páginas públicas de Admisión de www.uai.cl y las guarda como
documentos de texto en data/docs/ para construir la base de conocimiento.

Se usa de dos formas:
  - Automática: si la app arranca sin data/knowledge.jsonl, la construye.
  - Manual: python scripts/fetch_uai.py (para refrescar el contenido).

Solo lee páginas públicas; no usa credenciales.
"""

import csv
import json
import re
import time
import urllib.request
from datetime import date
from pathlib import Path

from bs4 import BeautifulSoup

RAIZ = Path(__file__).resolve().parent.parent
DOCS = RAIZ / "data" / "docs"

SITIO = "https://www.uai.cl"
API = "https://api.uai.cl/api/v1/corporativo/admision"
PAGINAS_SEMILLA = [
    f"{SITIO}/admision",
    f"{SITIO}/admision/becas-y-aranceles/becas",
    f"{SITIO}/admision/como-postular/admision-directa-especial",
]
EXCLUIR = ("noticias-y-eventos",)
CABECERAS = {"User-Agent": "Mozilla/5.0 (InteractUAI prototipo academico)"}


def _get(url: str, timeout: int = 25) -> bytes:
    req = urllib.request.Request(url, headers=CABECERAS)
    return urllib.request.urlopen(req, timeout=timeout).read()


def _txt(html: str) -> str:
    return re.sub(r"\s+", " ", BeautifulSoup(html or "", "html.parser").get_text(" ", strip=True))


def descubrir_urls() -> list[str]:
    urls = set()
    for semilla in PAGINAS_SEMILLA:
        html = _get(semilla).decode("utf-8", "ignore")
        for a in BeautifulSoup(html, "html.parser").find_all("a", href=True):
            h = a["href"].split("#")[0].split("?")[0].rstrip("/")
            if h.startswith("/"):
                h = SITIO + h
            if re.match(r"https://(www|admision)\.uai\.cl/admision", h) and \
                    not any(x in h for x in EXCLUIR):
                urls.add(h.replace("admision.uai.cl", "www.uai.cl"))
    return sorted(urls)


def _texto_pagina(html: str) -> tuple[str, str]:
    s = BeautifulSoup(html, "html.parser")
    titulo = (s.title.string or "").strip() if s.title else ""
    for t in s(["script", "style", "noscript", "svg", "header", "footer", "nav", "form", "iframe"]):
        t.decompose()
    raiz = s.find("main") or s.body
    lineas, vistas = [], set()
    for el in raiz.find_all(["h1", "h2", "h3", "h4", "h5", "p", "li", "td", "th", "span", "div", "a"]):
        if el.find(["h1", "h2", "h3", "h4", "h5", "p", "li", "td", "div"]):
            continue
        tx = re.sub(r"\s+", " ", el.get_text(" ", strip=True))
        if len(tx) < 2:
            continue
        if el.name in ("h1", "h2", "h3", "h4", "h5"):
            tx = "\n## " + tx
        clave = tx.strip()
        if (lineas and lineas[-1] == tx) or (len(clave) > 60 and clave in vistas):
            continue
        vistas.add(clave)
        lineas.append(tx)
    cuerpo = "\n".join(lineas)
    cuerpo = re.sub(r"https://api\.uai\.cl\S*|getip=\S*|\b\d{1,3}(?:\.\d{1,3}){3}\b", "", cuerpo)
    cuerpo = re.sub(r"^(\|.*|ADMISION|[A-ZÁÉÍÓÚÑ ]{3,40}|Saber \+|Agenda aquí|Contáctanos|"
                    r"Chatear|Revisa aquí)$\n?", "", cuerpo, flags=re.M)
    cuerpo = re.sub(r"\[email\s+protected\]", "(correo indicado en el sitio oficial)", cuerpo)
    return titulo, cuerpo


def _tablas(datos) -> list[str]:
    """Las tablas del sitio vienen en la API como {'headings': [...], <filas>: [[...]]}."""
    def celda(c):
        return _txt(c.get("text") or c.get("content") or "") if isinstance(c, dict) else _txt(str(c))

    def recorrer(o, ctx=""):
        if isinstance(o, dict):
            enc = o.get("headings")
            if isinstance(enc, list) and enc and all(isinstance(h, str) for h in enc):
                for v in o.values():
                    if isinstance(v, list) and v and all(isinstance(r, list) for r in v):
                        yield (o.get("title") or ctx, [_txt(h) for h in enc],
                               [[celda(c) for c in r] for r in v])
            t = o.get("title") if isinstance(o.get("title"), str) else ctx
            for v in o.values():
                yield from recorrer(v, t)
        elif isinstance(o, list):
            for v in o:
                yield from recorrer(v, ctx)

    salida = []
    for titulo, enc, filas in recorrer(datos):
        salida.append(f"\n## Tabla: {titulo}")
        for f in filas:
            pares = [f"{h}: {v}" for h, v in zip(enc, f) if v]
            if pares:
                salida.append(f"{titulo} — " + "; ".join(pares) + ".")
    return salida


def descargar(pausa: float = 0.2, log=print) -> int:
    DOCS.mkdir(parents=True, exist_ok=True)
    hoy = date.today().isoformat()
    filas_fuentes = []
    n = 0
    for url in descubrir_urls():
        ruta = url.split("uai.cl/admision", 1)[1].strip("/")
        slug = ruta.replace("/", "_") or "inicio"
        try:
            titulo, cuerpo = _texto_pagina(_get(url).decode("utf-8", "ignore"))
        except Exception as e:
            log(f"  error {url}: {e}")
            continue
        try:
            datos = json.loads(_get(f"{API}/{ruta}" if ruta else API))
            extra = _tablas(datos)
        except Exception:
            extra = []
        if "puntajes" in slug:  # los puntajes publicados son del proceso anterior
            extra = [x.replace("Tabla: CAMPUS", "Tabla: Puntajes Admisión 2026, CAMPUS")
                      .replace("CAMPUS PEÑALOLÉN (SANTIAGO) —", "Puntajes Admisión 2026, CAMPUS PEÑALOLÉN (SANTIAGO) —")
                      .replace("CAMPUS VIÑA DEL MAR —", "Puntajes Admisión 2026, CAMPUS VIÑA DEL MAR —")
                     for x in extra]
        nombre = f"uai_{slug}.md"
        texto = f"# {titulo}\n\nFuente: {url}\n\n{cuerpo}\n" + ("\n".join(extra) + "\n" if extra else "")
        (DOCS / nombre).write_text(texto, encoding="utf-8")
        filas_fuentes.append({"archivo": nombre, "fuente": "", "url": url, "fecha": hoy})
        n += 1
        log(f"  {nombre}")
        time.sleep(pausa)
    ruta_csv = DOCS / "fuentes.csv"
    existentes = []
    if ruta_csv.exists():
        with ruta_csv.open(newline="", encoding="utf-8") as fh:
            nombres = {f["archivo"] for f in filas_fuentes}
            existentes = [f for f in csv.DictReader(fh) if f["archivo"] not in nombres]
    with ruta_csv.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["archivo", "fuente", "url", "fecha"])
        w.writeheader()
        w.writerows(existentes + filas_fuentes)
    return n
