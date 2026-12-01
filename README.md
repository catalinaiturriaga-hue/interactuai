# InteractUAI

Prototipo académico de asistente conversacional para Admisión UAI, con experimento A/B de voces (Admisión, Profesor, Alumno y Egresado). Proyecto del diplomado en Marketing Digital e IA, UAI.

> Prototipo académico. No es un canal oficial de la Universidad Adolfo Ibáñez.

## Stack

Streamlit + Streamlit Community Cloud + API de Claude (Anthropic) + Google Sheets, todo en Python y con costo fijo cero. Solo se paga el uso del LLM (estimado bajo US$15 para todo el piloto, supuesto a validar).

| Capa | Opción elegida | Alternativa descartada | Por qué |
|---|---|---|---|
| App + hosting | Streamlit + Community Cloud (gratis) | Next.js + Vercel | Un archivo Python por pantalla, deploy desde GitHub con un clic, secretos en panel. Next.js exige 2 a 3 veces más código. |
| LLM respuestas | Claude Sonnet 5.5 | Gemini (capa gratis) / OpenAI | Sigue bien instrucciones de "solo con los documentos" y de tono por persona. La capa gratis de Gemini tiene límites de cuota. |
| LLM clasificación | Claude Haiku 5.5 | Reglas por palabras clave | Barato y rápido para las 7 categorías; si falla, cae a reglas por palabras clave. |
| RAG | BM25 local (`rank_bm25`) sobre fragmentos de los PDF | Embeddings + base vectorial | Pocos documentos, en español y con términos exactos ("Beca", "PAES"). Sin servicio ni clave extra. |
| Logs | Google Sheets vía `gspread` + cuenta de servicio | Supabase | Visible para los profesores, exporta a CSV para el EDA, sin esquema SQL. |
| Leads (correos) | Pestaña separada en la misma hoja | Mezclarlo en los logs | Separa datos personales de las métricas anónimas. |

## Cómo funciona

**Experimento A/B.** Al primer ingreso se genera un `session_id` anónimo (UUID) y se sortea el grupo 50/50. Ambos se guardan en la URL (`?sid=…`) para que un recargo mantenga el mismo grupo. El grupo A ve solo la voz de Admisión; el B ve además los botones Profesor, Alumno y Egresado.

**Respuestas solo con documentos.** Cada pregunta busca los 5 fragmentos más relevantes y el modelo responde únicamente con ellos, citando el documento. Si no hay evidencia, responde que no tiene ese dato y deriva al canal oficial de Admisión. Las voces cambian el tono y el énfasis, nunca los datos.

**Logging.** Una fila por pregunta con las 12 columnas definidas. Los clics en CTA, el lead y la encuesta actualizan la última fila de esa sesión; `duda_resuelta` parte en `Sin respuesta`. `tiempo_en_chat_segundos` se mide desde el primer mensaje.

**Conversión.** Botón fijo "Ir a postular / Agendar asesoría personalizada" que abre el enlace oficial y registra `conversion_clic_cta = True`. Formulario opcional de correo con casilla de consentimiento, guardado en la pestaña `leads`.

**Resguardos.** Banner fijo con el aviso de prototipo académico. Si el usuario escribe un RUT o dato sensible, se enmascara antes de guardarlo y el bot pide no compartirlo. Sin logo oficial de la UAI.

## Estructura del repositorio

```
interactuai/
├── app.py                        # Interfaz Streamlit: banner, chat, selector de voces, CTA, encuesta
├── requirements.txt              # streamlit, anthropic, gspread, google-auth, rank_bm25, pypdf
├── README.md
├── .gitignore                    # Excluye secrets.toml, .env y credenciales JSON
├── .streamlit/
│   ├── config.toml               # Tema visual y opciones del servidor
│   └── secrets.toml.example      # Plantilla de secretos sin valores reales
├── src/
│   ├── config.py                 # Constantes: modelos, URLs de CTA, texto del aviso, categorías
│   ├── session.py                # session_id anónimo, reloj de sesión y contador de mensajes
│   ├── ab_test.py                # Sorteo 50/50 y persistencia del grupo en la URL
│   ├── knowledge.py              # Carga fragmentos y búsqueda BM25
│   ├── personas.py               # Arma el prompt según la voz elegida
│   ├── llm.py                    # Llamada a Claude, citas y respuesta de "no tengo ese dato"
│   ├── classifier.py             # categoria_pregunta con Haiku y respaldo por palabras clave
│   ├── privacy.py                # Detecta y enmascara RUT, teléfonos y correos
│   └── logger.py                 # Escribe y actualiza filas en Google Sheets (logs y leads)
├── prompts/
│   ├── base.md                   # Reglas comunes: solo documentos, derivar, no pedir RUT
│   ├── admision.md
│   ├── profesor.md
│   ├── alumno.md
│   └── egresado.md
├── data/
│   ├── docs/                     # PDF y textos oficiales de Admisión
│   └── knowledge.jsonl           # Fragmentos procesados (generado por script)
├── scripts/
│   ├── build_knowledge.py        # PDF → texto → fragmentos con fuente y página
│   └── smoke_test.py             # 20 preguntas de prueba antes de abrir el piloto
└── analysis/
    ├── eda.ipynb                 # (22 dic) Exploración visual de los logs
    └── ab_results.ipynb          # (5 ene) Test A/B y evaluación económica
```

## Secretos

Las claves (API de Anthropic y JSON de la cuenta de servicio de Google) se cargan en Streamlit Cloud, en Settings → Secrets. Nunca se suben al repositorio.

## Calendario

1. **1–2 dic:** insumos bloqueantes, código y procesamiento de documentos.
2. **3 dic:** publicación en Streamlit Cloud y prueba con 20 preguntas.
3. **4–8 dic:** piloto suave con compañeros (datos marcados como prueba).
4. **9 dic, Revisor 1:** problema, objetivos, metodología y bibliografía.
5. **9–20 dic:** difusión del piloto real.
6. **22 dic, Revisor 2:** EDA con los logs al 20 dic, modelo y KPI principal.
7. **21 dic–2 ene:** piloto abierto; cierre de datos el 2 ene.
8. **5 ene, entrega final:** resultados A/B y evaluación económica.

## Supuestos y riesgos

- "Persistente por sesión" significa que el grupo se mantiene al recargar; un nuevo navegador o dispositivo cuenta como sesión nueva.
- Costo de LLM estimado bajo US$15 para unas 500 conversaciones; se verifica con precios vigentes antes de la evaluación económica.
- Las voces Profesor, Alumno y Egresado no inventan experiencias y la interfaz las rotula como "perspectiva simulada".
- Con 100 a 300 sesiones no se detectará una diferencia pequeña en clics al CTA; `duda_resuelta` y `calificacion` funcionan como KPI secundarios y se reportan intervalos de confianza.
- Streamlit Community Cloud suspende apps sin tráfico por varios días; revisarla antes de cada difusión.
- Si los documentos son del proceso 2026, el bot lo dirá y derivará a Admisión.
