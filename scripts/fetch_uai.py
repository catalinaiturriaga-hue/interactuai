"""Descarga las páginas de Admisión de www.uai.cl y reconstruye la base de conocimiento.

Uso (desde la raíz del repo):
    python scripts/fetch_uai.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.build_knowledge import main as construir  # noqa: E402
from src.fuente_uai import descargar  # noqa: E402

if __name__ == "__main__":
    print(f"Páginas descargadas: {descargar()}")
    sys.exit(construir())
