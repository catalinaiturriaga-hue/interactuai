"""Convierte los documentos de data/docs/ en fragmentos para la búsqueda.

Uso (desde la raíz del repo):
    python scripts/build_knowledge.py

Lee .pdf, .txt y .md de data/docs/. Si existe data/docs/fuentes.csv
(columnas: archivo,fuente,url,fecha) usa esos datos para citar cada documento.
Escribe data/knowledge.jsonl.
"""

import csv
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DOCS = RAIZ / "data" / "docs"
SALIDA = RAIZ / "data" / "knowledge.jsonl"

PALABRAS_POR_FRAGMENTO = 160
SOLAPE = 40


def leer_fuentes() -> dict:
    ruta = DOCS / "fuentes.csv"
    if not ruta.exists():
        return {}
    with ruta.open(newline="", encoding="utf-8") as fh:
        return {fila["archivo"]: fila for fila in csv.DictReader(fh)}


def paginas(ruta: Path) -> list[tuple[str, str]]:
    """Devuelve [(numero_pagina, texto)]. Para texto plano, una sola 'página'."""
    if ruta.suffix.lower() == ".pdf":
        from pypdf import PdfReader
        lector = PdfReader(str(ruta))
        return [(str(i + 1), p.extract_text() or "") for i, p in enumerate(lector.pages)]
    return [("", ruta.read_text(encoding="utf-8", errors="ignore"))]


def limpiar(texto: str) -> str:
    texto = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", texto)        # imágenes markdown
    texto = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", texto)      # links markdown → texto
    texto = re.sub(r"[ \t]+", " ", texto)
    texto = re.sub(r"\n{3,}", "\n\n", texto)
    return texto.strip()


def fragmentar(texto: str) -> list[str]:
    palabras = texto.split()
    if not palabras:
        return []
    paso = PALABRAS_POR_FRAGMENTO - SOLAPE
    trozos = []
    for i in range(0, len(palabras), paso):
        trozo = palabras[i:i + PALABRAS_POR_FRAGMENTO]
        if len(trozo) >= 15 or not trozos:
            trozos.append(" ".join(trozo))
        if i + PALABRAS_POR_FRAGMENTO >= len(palabras):
            break
    return trozos


def secciones_markdown(texto: str) -> tuple[str, str, list[tuple[str, str]]]:
    """Separa un .md en (titulo, url, [(encabezado, contenido)]) usando las líneas '#'/'##'."""
    titulo, url, actual, cuerpo, salida = "", "", "", [], []
    for linea in texto.splitlines():
        if linea.startswith("# ") and not titulo:
            titulo = linea[2:].strip()
        elif linea.startswith("Fuente: http") and not url:
            url = linea.split(":", 1)[1].strip()
        elif linea.startswith("## "):
            if cuerpo:
                salida.append((actual, "\n".join(cuerpo)))
            actual, cuerpo = linea[3:].strip(), []
        else:
            cuerpo.append(linea)
    if cuerpo:
        salida.append((actual, "\n".join(cuerpo)))
    return titulo, url, salida


def fragmentos_markdown(ruta: Path) -> tuple[str, str, list[str]]:
    """Fragmentos por sección; cada uno parte con [página · sección] para dar contexto."""
    titulo, url, secciones = secciones_markdown(ruta.read_text(encoding="utf-8", errors="ignore"))
    titulo_corto = titulo.split("|")[0].strip() or ruta.stem
    trozos, buffer, buffer_enc = [], [], ""
    for encabezado, contenido in secciones:
        contenido = limpiar(contenido)
        if not contenido:
            continue
        if encabezado.startswith("Tabla"):
            # Cada fila de tabla es un fragmento propio: nunca se corta una fila
            # ni se mezcla el dato de una carrera con el de otra.
            for fila in contenido.splitlines():
                if fila.strip():
                    trozos.append(f"[{titulo_corto} · {encabezado}] {fila.strip()}")
            continue
        palabras = contenido.split()
        # Secciones muy cortas se juntan con la siguiente para no crear fragmentos vacíos.
        if len(palabras) < 25:
            buffer.append(f"{encabezado}: {contenido}" if encabezado else contenido)
            buffer_enc = buffer_enc or encabezado
            if sum(len(b.split()) for b in buffer) < 60:
                continue
            contenido, encabezado, buffer = " ".join(buffer), buffer_enc, []
            buffer_enc = ""
        elif buffer:
            contenido = " ".join(buffer) + " " + contenido
            buffer, buffer_enc = [], ""
        for trozo in fragmentar(contenido):
            trozos.append(f"[{titulo_corto} · {encabezado}] {trozo}" if encabezado
                          else f"[{titulo_corto}] {trozo}")
    if buffer:
        trozos.append(f"[{titulo_corto}] " + " ".join(buffer))
    return titulo_corto, url, trozos


def main() -> int:
    if not DOCS.exists():
        print(f"No existe {DOCS}")
        return 1
    fuentes = leer_fuentes()
    archivos = sorted(p for p in DOCS.iterdir()
                      if p.suffix.lower() in {".pdf", ".txt", ".md"})
    total = 0
    with SALIDA.open("w", encoding="utf-8") as out:
        for ruta in archivos:
            meta = fuentes.get(ruta.name, {})
            nombre = meta.get("fuente") or ruta.stem.replace("_", " ").replace("-", " ")
            n_doc = 0
            if ruta.suffix.lower() == ".md":
                titulo, url, trozos = fragmentos_markdown(ruta)
                for j, trozo in enumerate(trozos):
                    registro = {
                        "id": f"{ruta.stem}-{j}",
                        "texto": trozo,
                        "fuente": meta.get("fuente") or titulo,
                        "url": meta.get("url") or url,
                        "fecha": meta.get("fecha", ""),
                        "pagina": "",
                    }
                    out.write(json.dumps(registro, ensure_ascii=False) + "\n")
                    n_doc += 1
                print(f"{ruta.name}: {n_doc} fragmentos")
                total += n_doc
                continue
            for pagina, texto in paginas(ruta):
                for j, trozo in enumerate(fragmentar(limpiar(texto))):
                    registro = {
                        "id": f"{ruta.stem}-{pagina or 0}-{j}",
                        "texto": trozo,
                        "fuente": nombre,
                        "url": meta.get("url", ""),
                        "fecha": meta.get("fecha", ""),
                        "pagina": pagina,
                    }
                    out.write(json.dumps(registro, ensure_ascii=False) + "\n")
                    n_doc += 1
            print(f"{ruta.name}: {n_doc} fragmentos")
            total += n_doc
    print(f"Total: {total} fragmentos en {SALIDA.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
