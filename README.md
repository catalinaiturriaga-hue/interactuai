# InteractUAI

Prototipo académico de asistente conversacional para Admisión UAI, con experimento A/B de voces (Admisión, Profesor, Alumno y Egresado). Proyecto del diplomado en Marketing Digital e IA, UAI.

> Prototipo académico. No es un canal oficial de la Universidad Adolfo Ibáñez.

## Cómo funciona

- **Interfaz:** Streamlit (`app.py`), publicada en Streamlit Community Cloud.
- **Experimento A/B:** cada visitante recibe un `session_id` anónimo en la URL (`?sid=…`). El grupo (A o B) se calcula a partir de ese identificador, 50/50, y se mantiene al recargar. El grupo A ve solo la voz de Admisión; el B puede elegir además Profesor, Alumno o Egresado.
- **Respuestas solo con documentos:** cada pregunta busca los 5 fragmentos más relevantes (BM25) en las páginas oficiales de Admisión de www.uai.cl y Claude responde solo con ellos, citando la fuente. Si no hay evidencia, deriva a los canales oficiales sin llamar al modelo.
- **Base de conocimiento:** la primera vez que arranca, la app descarga las páginas públicas de www.uai.cl/admision (carreras, ponderaciones, puntajes, becas, aranceles, cómo postular, vida universitaria) y las procesa en `data/knowledge.jsonl`. Tarda alrededor de un minuto y medio; después queda en memoria.
- **Registro:** una fila por pregunta en Google Sheets (pestaña `logs`) con 12 columnas; el clic en el CTA y la encuesta actualizan la última fila de la sesión. Los correos van a la pestaña `leads`, solo con consentimiento. Sin Google configurado, guarda en CSV local (modo prueba).
- **Privacidad:** RUT, teléfonos y correos escritos en el chat se ocultan antes de guardarse.

## Control de gasto (API de Anthropic)

En `src/config.py`:

| Parámetro | Valor | Qué hace |
|---|---|---|
| `MODELO_RESPUESTA` | `claude-sonnet-5-5` | Modelo que responde |
| `MAX_TOKENS_RESPUESTA` | 550 | Largo máximo de cada respuesta |
| `MAX_PREGUNTAS_POR_SESION` | 15 | Tope por visitante |
| `TURNOS_DE_HISTORIAL` | 2 | Contexto previo que se reenvía |
| `CLASIFICAR_CON_LLM` | `False` | La categoría se asigna por palabras clave, sin costo |

Además, fija un límite mensual de gasto en console.anthropic.com → Settings → Limits.

## Publicar en Streamlit Community Cloud

1. Entra a [share.streamlit.io](https://share.streamlit.io) con tu cuenta de GitHub.
2. **Create app** → repositorio `catalinaiturriaga-hue/interactuai`, rama `main`, archivo `app.py`.
3. En **Advanced settings → Secrets** pega el contenido de `.streamlit/secrets.toml.example` con tus valores reales. Como mínimo, `ANTHROPIC_API_KEY`.
4. **Deploy.** La primera carga tarda más porque descarga los documentos.

Las claves van solo en Secrets de Streamlit. Nunca en el repositorio ni en el chat.

## Google Sheets (registro)

1. Crea una hoja de cálculo en Google Sheets. Copia su ID (lo que va entre `/d/` y `/edit` en la URL).
2. En [console.cloud.google.com](https://console.cloud.google.com): crea un proyecto, activa **Google Sheets API**, crea una **cuenta de servicio** y descarga su clave JSON.
3. Comparte la hoja con el correo de la cuenta de servicio como **Editor**.
4. En Secrets de Streamlit agrega `SHEET_ID` y la sección `[gcp_service_account]` con los campos del JSON.

La app crea las pestañas `logs` y `leads` con sus encabezados si no existen.

## Correr en local

```bash
pip install -r requirements.txt
python scripts/fetch_uai.py        # descarga documentos y arma la base
python scripts/smoke_test.py       # 20 preguntas de prueba, sin gastar créditos
streamlit run app.py
```

Para agregar documentos propios (PDF, .txt o .md), déjalos en `data/docs/`, regístralos en `data/docs/fuentes.csv` y corre `python scripts/build_knowledge.py`.

## Estructura

```
app.py                     Interfaz: aviso, chat, voces, CTA, encuesta y lead
src/config.py              Modelos, topes de gasto, textos, enlaces, categorías y columnas
src/session.py             session_id anónimo, reloj y contador
src/ab_test.py             Asignación 50/50 persistente
src/knowledge.py           Búsqueda BM25
src/fuente_uai.py          Descarga de páginas públicas de www.uai.cl/admision
src/personas.py            Prompt según la voz
src/llm.py                 Llamada a Claude
src/classifier.py          categoria_pregunta
src/privacy.py             Enmascarado de RUT, teléfono y correo
src/logger.py              Google Sheets o CSV local
prompts/                   Reglas comunes y una voz por archivo
scripts/fetch_uai.py       Refresca documentos y base
scripts/build_knowledge.py Documentos → fragmentos
scripts/smoke_test.py      Prueba antes del piloto
```

## Pendientes antes del piloto real

- [ ] Reemplazar `AVISO_PROTOTIPO` y `PIE_DE_PAGINA` en `src/config.py` por los textos exactos del curso.
- [ ] Confirmar que `COLUMNAS_LOGS` coincide con las 12 columnas exigidas.
- [ ] Validar con el profesor guía el texto de consentimiento del formulario de correo.
- [ ] Los puntajes de corte publicados corresponden a Admisión 2026; el bot lo advierte.

## Calendario

1. **3 dic:** publicación en Streamlit Cloud y prueba con 20 preguntas.
2. **4–8 dic:** piloto suave con compañeros (datos marcados como prueba).
3. **9 dic, Revisor 1:** problema, objetivos, metodología y bibliografía.
4. **9–20 dic:** difusión del piloto real.
5. **22 dic, Revisor 2:** EDA con los logs al 20 dic, modelo y KPI principal.
6. **21 dic–2 ene:** piloto abierto; cierre de datos el 2 ene.
7. **5 ene, entrega final:** resultados A/B y evaluación económica.
