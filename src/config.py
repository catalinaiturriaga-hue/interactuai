"""Constantes del prototipo InteractUAI.

Todo lo que el equipo puede querer ajustar sin tocar la lógica vive aquí.
"""

# --- Modelos (Anthropic) ---------------------------------------------------
MODELO_RESPUESTA = "claude-sonnet-5-5"
MODELO_CLASIFICACION = "claude-haiku-5-5"

# Clasificar con LLM cuesta créditos. Por defecto se usan reglas por palabras
# clave (gratis). Cambiar a True solo si las reglas fallan mucho.
CLASIFICAR_CON_LLM = False

# --- Control de gasto ------------------------------------------------------
MAX_TOKENS_RESPUESTA = 550        # largo máximo de cada respuesta
MAX_PREGUNTAS_POR_SESION = 15     # tope por visitante para proteger el crédito
TURNOS_DE_HISTORIAL = 2           # pares pregunta/respuesta previos que se envían al modelo
FRAGMENTOS_POR_PREGUNTA = 5       # fragmentos de documentos que recibe el modelo
PUNTAJE_MINIMO_BM25 = 0.5         # bajo esto no hay evidencia y no se llama al modelo

# --- Textos de interfaz ----------------------------------------------------
# PENDIENTE: reemplazar por el texto exacto del aviso exigido por el curso.
AVISO_PROTOTIPO = (
    "⚠️ Prototipo académico desarrollado en el marco de un diplomado de la UAI. "
    "No es un canal oficial de Admisión de la Universidad Adolfo Ibáñez. "
    "La información puede estar incompleta: confírmala siempre en los canales oficiales. "
    "No compartas tu RUT ni otros datos personales en este chat."
)

# PENDIENTE: nombre del equipo y del curso para el pie de página.
PIE_DE_PAGINA = "Prototipo académico · Diplomado en Marketing Digital e IA · UAI"

TITULO_APP = "InteractUAI"
SUBTITULO_APP = "Resuelve tus dudas sobre la admisión a la UAI"

# --- Enlaces oficiales -----------------------------------------------------
# Se sobrescriben desde Secrets (CTA_URL, DERIVACION_URL) si se definen allí.
# Enlaces tomados de www.uai.cl/admision (revisados el 1 de diciembre de 2026).
CTA_URL = "https://www.uai.cl/admision/como-postular"
AGENDAR_URL = "https://quieroagendar.uai.cl/"
CTA_TEXTO = "Ir a postular / Agendar asesoría personalizada"
DERIVACION_URL = "https://www.uai.cl/admision/canales-de-contacto"
DERIVACION_TEXTO = "los canales oficiales de Admisión UAI"

# --- Voces -----------------------------------------------------------------
VOCES = {
    "admision": "Admisión",
    "profesor": "Profesor",
    "alumno": "Alumno",
    "egresado": "Egresado",
}
VOZ_POR_DEFECTO = "admision"

# --- Categorías de pregunta ------------------------------------------------
CATEGORIAS = {
    "carreras_y_mallas": ["carrera", "malla", "ramo", "asignatura", "programa", "college",
                          "artes liberales", "plan de estudio", "titulo", "duracion", "dura ",
                          "especializacion", "magister", "mencion", "ofrece", "estudiar"],
    "requisitos_y_puntajes": ["paes", "puntaje", "ponderacion", "requisito", "corte", "nem",
                              "ranking", "prueba", "nota", "admision especial", "via de ingreso",
                              "postular", "postulacion", "cupo"],
    "becas_y_financiamiento": ["beca", "gratuidad", "cae", "credito", "beneficio", "descuento",
                               "financiamiento", "ayuda economica"],
    "aranceles_y_costos": ["arancel", "matricula", "costo", "precio", "pagar", "valor", "cuota",
                           "mensualidad"],
    "campus_y_vida_universitaria": ["campus", "penalolen", "vina", "sede", "deporte", "casino",
                                    "biblioteca", "vida universitaria", "intercambio", "transporte",
                                    "residencia"],
    "empleabilidad": ["empleabilidad", "trabajo", "sueldo", "egresado", "renta", "practica",
                      "laboral", "red de contactos"],
}
CATEGORIA_OTRA = "otra"

# Nombres de carreras: solo definen la categoría si la pregunta no calza con otra.
NOMBRES_CARRERAS = ["ingenieria", "derecho", "psicologia", "periodismo", "comunicacion",
                    "diseno", "arquitectura", "sociologia", "international management",
                    "computer science", "bachillerato", "comportamiento"]

# --- Columnas de registro (Google Sheets) ----------------------------------
# PENDIENTE: confirmar que coinciden con las 12 columnas exigidas por el curso.
COLUMNAS_LOGS = [
    "fecha_hora",
    "session_id",
    "grupo_ab",
    "voz",
    "categoria_pregunta",
    "pregunta",
    "respuesta",
    "numero_pregunta",
    "tiempo_en_chat_segundos",
    "conversion_clic_cta",
    "duda_resuelta",
    "calificacion",
]
COLUMNAS_LEADS = ["fecha_hora", "session_id", "grupo_ab", "correo", "consentimiento"]

DUDA_RESUELTA_INICIAL = "Sin respuesta"
OPCIONES_DUDA_RESUELTA = ["Sí", "Parcialmente", "No"]

HOJA_LOGS = "logs"
HOJA_LEADS = "leads"
