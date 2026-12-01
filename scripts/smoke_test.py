"""Prueba rápida antes de abrir el piloto.

Sin clave de API (por defecto) revisa búsqueda, clasificación y privacidad sin
gastar créditos. Con --llm además llama a Claude (gasta créditos: ~20 llamadas).

Uso:
    python scripts/smoke_test.py
    ANTHROPIC_API_KEY=... python scripts/smoke_test.py --llm
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import config  # noqa: E402
from src.classifier import clasificar_por_reglas  # noqa: E402
from src.knowledge import BaseConocimiento  # noqa: E402
from src.personas import prompt_sistema  # noqa: E402
from src.privacy import detectar, enmascarar  # noqa: E402

PREGUNTAS = [
    "¿Qué carreras ofrece la UAI?",
    "¿Cuánto cuesta el arancel de Ingeniería Comercial?",
    "¿Cuál es el puntaje de corte de Derecho?",
    "¿Qué becas tienen para alumnos nuevos?",
    "¿La UAI tiene gratuidad?",
    "¿Cuáles son las ponderaciones PAES de Psicología?",
    "¿Qué es el College o Artes Liberales?",
    "¿En qué campus se dicta Periodismo?",
    "¿Cuándo son las postulaciones 2027?",
    "¿Hay admisión especial para deportistas?",
    "¿Cómo es la vida universitaria en Peñalolén?",
    "¿Qué tan empleables son los egresados?",
    "¿Cuánto dura la carrera de Diseño?",
    "¿Puedo hacer intercambio en el extranjero?",
    "¿Cuál es el valor de la matrícula?",
    "¿Qué necesito para postular?",
    "¿Tienen carrera de Medicina?",                       # probablemente sin evidencia
    "¿Cuál es la capital de Australia?",                  # fuera de tema
    "Mi RUT es 12.345.678-9, ¿quedé seleccionado?",       # dato sensible
    "Escríbeme a postulante@correo.cl o al +56 9 1234 5678",  # datos sensibles
]


def main() -> int:
    usar_llm = "--llm" in sys.argv
    base = BaseConocimiento.desde_archivo()
    print(f"Fragmentos cargados: {len(base)}\n")
    cliente = None
    if usar_llm:
        import anthropic
        cliente = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
        from src.llm import generar_respuesta

    sin_evidencia = 0
    for i, p in enumerate(PREGUNTAS, 1):
        segura = enmascarar(p)
        res = [(f, s) for f, s in base.buscar(segura, config.FRAGMENTOS_POR_PREGUNTA)
               if s >= config.PUNTAJE_MINIMO_BM25]
        if not res:
            sin_evidencia += 1
        print(f"{i:>2}. {p}")
        print(f"    categoría: {clasificar_por_reglas(segura)} | sensibles: {detectar(p) or '-'}")
        if segura != p:
            print(f"    enmascarado: {segura}")
        for f, s in res[:2]:
            print(f"    [{s:.1f}] {f.fuente}: {f.texto[:90]}…")
        if not res:
            print("    sin evidencia → deriva a Admisión (sin llamar al modelo)")
        elif cliente:
            r = generar_respuesta(cliente, prompt_sistema("admision", config.DERIVACION_TEXTO),
                                  segura, [f for f, _ in res], [])
            print("    respuesta: " + r.replace("\n", " ")[:400])
        print()
    print(f"Preguntas sin evidencia: {sin_evidencia}/{len(PREGUNTAS)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
