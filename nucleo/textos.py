"""Todos los textos de la página "Formalidad en Colombia" en un solo lugar.

Español de Colombia, frases cortas, sin jerga. Si un texto cambia, cambia aquí.
"""

# ---------------------------------------------------------------------------
# Marca y navegación
# ---------------------------------------------------------------------------
MARCA_SIGLA = "FC"
MARCA_VOLVER = "Volver a la portada"
MARCA_PORTADA_CORTO = "Portada"
MARCA_NOMBRE = "Formalidad<br>en Colombia"
TITULO_NAVEGADOR = "Formalidad en Colombia"
PERIODO = "GEIH · 2023 – 2025"

SECCION_EXPLORAR = "Explorar"
SECCION_INFO = "Información"

# clave: (etiqueta del menú, título de la barra superior, subtítulo, ícono material)
PAGINAS = {
    "inicio": (
        "Inicio",
        "Formalidad en Colombia",
        "Cómo están las condiciones de los empleados en Colombia, con datos de la encuesta de hogares del DANE.",
        ":material/home:",
    ),
    "preguntas": (
        "Formalidad en 7 preguntas",
        "Formalidad en 7 preguntas",
        "Lo que más se preguntan las personas sobre el trabajo formal, respondido con los datos.",
        ":material/help:",
    ),
    "simulador": (
        "Simula un trabajo",
        "Simula un trabajo",
        "Probabilidad de que un trabajo así sea formal pleno, e ingreso estimado.",
        ":material/calculate:",
    ),
    "explorar": (
        "Explora los datos",
        "Explora los datos",
        "Filtra por departamento, sexo, educación u oficio; el asistente te explica lo que ves.",
        ":material/bar_chart:",
    ),
    "metodologia": (
        "Cómo se hizo",
        "Cómo se hizo",
        "Definiciones, datos, modelos y límites. Esta página es orientativa.",
        ":material/menu_book:",
    ),
}
PAGINAS_EXPLORAR = ["inicio", "preguntas", "simulador", "explorar"]
PAGINAS_INFO = ["metodologia"]

# ---------------------------------------------------------------------------
# Las 6 garantías (iguales en todas partes)
# ---------------------------------------------------------------------------
GARANTIAS_TITULO = "Formal pleno = las 6 garantías"
GARANTIAS_DEFINICION = (
    "Un trabajo de empleado o empleada es formal pleno si tiene las 6. "
    "Si le falta al menos una, es no formal."
)
GARANTIAS = [
    ("pension", "Pensión", "Cotizas para tu pensión (o ya estás pensionado)."),
    ("salud", "Salud contributiva", "EPS por el trabajo, no por el régimen subsidiado."),
    ("arl", "ARL", "Seguro de riesgos laborales."),
    ("vacaciones", "Vacaciones pagadas", "Descansas sin dejar de recibir el pago."),
    ("cesantias", "Cesantías", "Te las consignan en un fondo cada año."),
    ("caja", "Caja de compensación", "Subsidios, recreación, educación y vivienda."),
]
BOTON_GARANTIAS = "Las 6 garantías"

# ---------------------------------------------------------------------------
# Avisos fijos
# ---------------------------------------------------------------------------
AVISO_ORIENTATIVO = (
    "Herramienta orientativa: describe lo que pasa con personas parecidas en la "
    "encuesta del DANE. No garantiza un empleo ni un salario y no sirve para "
    "seleccionar o descartar personas."
)
AVISO_ORIENTATIVO_HTML = (
    "<b>Uso orientativo.</b> Describe lo que pasa con personas parecidas en la "
    "encuesta del DANE. <b>No garantiza un empleo ni un salario y no sirve para "
    "seleccionar o descartar personas.</b>"
)

# Ruta humana (enlaces verificados el 1 nov 2026)
URL_SPE = "https://www.serviciodeempleo.gov.co"
URL_SENA = "https://agenciapublicadeempleo.sena.edu.co"
RUTA_HUMANA_TITULO = "¿Prefieres hablar con una persona?"
RUTA_HUMANA_TEXTO = (
    "Esta página no reemplaza la orientación de una persona. Las decisiones sobre "
    "tu vida laboral las tomas tú, con apoyo de personas si lo necesitas."
)
RUTA_HUMANA_PRESENCIAL = (
    "También hay orientación presencial gratuita en los centros de empleo del SENA, "
    "las cajas de compensación y las alcaldías."
)
ENLACE_SPE = "Servicio Público de Empleo"
ENLACE_SENA = "Agencia Pública de Empleo del SENA"

PIE_FUENTE = "Fuente: DANE, Gran Encuesta Integrada de Hogares (GEIH) 2023–2025. Cálculos propios."
PIE_TESIS = "Tesis de Maestría en Analítica y Gerencia de Datos · Universidad Sergio Arboleda"

# ---------------------------------------------------------------------------
# Asistente
# ---------------------------------------------------------------------------
ASISTENTE_NOMBRE = "Asistente"
ASISTENTE_CAJA_TEXTO = "Sube tu hoja de vida o conversa, y el asistente llena el simulador por ti."
ASISTENTE_BOTON = "Abrir asistente"
TREEMAP_OTROS = "Otros {n} sectores"
TREEMAP_ZOOM = "Toca para ver el detalle"
TREEMAP_TODOS = "Todos los sectores"
ASISTENTE_ETIQUETA = "Con IA"
ASISTENTE_ALCANCE = "Solo explica los datos de esta página. No da recomendaciones."
ASISTENTE_FUERA_DE_SERVICIO = "El asistente está fuera de servicio en este momento."

# ---------------------------------------------------------------------------
# Textos de construcción (se reemplazan fase a fase)
# ---------------------------------------------------------------------------
EN_CONSTRUCCION = "Esta sección se construye en la fase {fase}."

# ---------------------------------------------------------------------------
# Portada
# ---------------------------------------------------------------------------
PORTADA_KICKER = "GEIH · DANE · 2023–2025"
PORTADA_TITULO = "Formalidad e informalidad<br><em>en Colombia</em>"
PORTADA_FRASES = [
    "¿Cuántos trabajadores tienen todas las garantías de ley?",
    "¿En qué departamento es más común el trabajo formal?",
    "¿Qué sector paga mejor?",
    "¿Qué condiciones hacen formal un trabajo?",
]
PORTADA_CIFRAS = [
    ("registros_empleados", "registros de empleados"),
    ("anios_encuesta", "años de encuesta"),
    ("departamentos", "departamentos"),
    ("sectores", "sectores"),
]
# (número, título, texto, destino)  destino: clave de página o "asistente"
PORTADA_PUERTAS = [
    ("01", "Formalidad en 7 preguntas", "Lo que más se preguntan las personas, respondido con datos.", "preguntas"),
    ("02", "Simula un trabajo", "Probabilidad de que un trabajo así sea formal pleno, e ingreso estimado.", "simulador"),
    ("03", "Explora los datos", "Filtra por departamento, sexo, educación u oficio.", "explorar"),
    ("04 · IA", "Habla con el asistente", "Sube tu hoja de vida o conversa, y te explica los datos.", "asistente"),
]
PORTADA_TABLERO = "Ir al tablero completo →"
PORTADA_DESLIZA = "Desliza para conocer la historia"

# ---------------------------------------------------------------------------
# Relato y "Formalidad en 7 preguntas" (misma fuente de contenido)
# ---------------------------------------------------------------------------
# Nombres cortos de los sectores (sección CIIU)
SECTOR_CORTO = {
    "G": "Comercio", "C": "Industria", "I": "Alojamiento y comida", "F": "Construcción",
    "P": "Educación", "Q": "Salud", "T": "Hogares (trabajo doméstico)", "H": "Transporte",
    "O": "Administración pública", "N": "Servicios administrativos", "A": "Agricultura",
    "K": "Financiero", "M": "Profesionales", "J": "Información y comunicaciones",
    "S": "Otros servicios", "L": "Inmobiliario", "B": "Minas", "R": "Arte y recreación",
    "E": "Agua y saneamiento", "D": "Electricidad y gas", "U": "Organismos extraterritoriales",
}
# Garantías con artículo, para frases
GARANTIA_CON_ARTICULO = {
    "g_pension": "la pensión", "g_salud": "la salud contributiva", "g_arl": "la ARL",
    "g_vacaciones": "las vacaciones pagadas", "g_cesantias": "las cesantías", "g_caja": "la caja de compensación",
}
MEDIO_CORTO = {
    "Familiares / amigos / colegas": "Familiares o amigos",
    "Envió hoja de vida a empresas": "Hoja de vida",
    "Convocatoria": "Convocatoria",
    "Agencia / bolsa de empleo / SENA / SPE": "Agencia, SENA o SPE",
    "Otro medio": "Otro",
    "Avisos clasificados": "Avisos",
}

# Importancia SHAP del modelo de formalidad (Modelos R/insumos_pagina_v4/importancia_shap.csv, v4 sin_como)
SHAP_DEPARTAMENTO = 25   # 24,66 %: segunda variable del modelo, tras el sector (27,59 %)

FUENTE_GEIH = "Fuente: DANE, GEIH 2023–2025, empleados. Cálculos propios, ponderados."
FUENTE_BANREP = "Banco de la República, Documento de Trabajo DTSER 332, p. 2–3."
FUENTE_DANE_JUVENTUD = "DANE, mercado laboral de la juventud, oct–dic 2025, tabla 5."

# Plantillas: {t} = término emergente "formal pleno"; las cifras salen de los JSON (nucleo/relato.py)
CAPITULOS = [
    {
        "num": "01",
        "pregunta": "¿Cuántos empleados tienen un trabajo formal?",
        "respuesta": "<b>{pct} %</b> de los empleados tiene trabajo {t}: las 6 garantías completas.",
        "por_que": (
            "La garantía que más falta es <b>{falta1}</b>: {falta1_pct} % de los no formales no la tiene, "
            "y le siguen {falta2} ({falta2_pct} %). {ninguna_frase} "
            "Además, {cinco_pct} % tiene 5 de 6 y queda por fuera por una sola."
        ),
        "grafica": "Dona y % que tiene cada garantía",
        "fuente": "{geih}",
        "boton": "Simular un trabajo",
        "destino": None,
    },
    {
        "num": "02",
        "pregunta": "¿En qué departamento es más común el trabajo formal?",
        "respuesta": "En <b>{mas}</b>, {mas_pct} % de los empleados tiene trabajo {t}; en <b>{menos}</b>, solo {menos_pct} %.",
        "por_que": (
            "El lugar pesa más que casi cualquier otra característica: es la variable "
            "n.º 2 del modelo, después del sector, con {shap} % de la importancia. La brecha entre el departamento más formal y "
            "el menos formal es de <b>{brecha} puntos</b>."
        ),
        "grafica": "% formal pleno por departamento",
        "fuente": "{geih}",
        "boton": "¿Y si el trabajo fuera en otro departamento?",
        "destino": "departamento",
    },
    {
        "num": "03",
        "pregunta": "¿Dónde se mueve el empleo?",
        "respuesta": "<b>{top}</b> es el sector con más empleados ({top_part} %), y {top_pct} % tiene trabajo {t}.",
        "por_que": (
            "Los sectores que más emplean no siempre son los más formales. Alojamiento y comida reúne "
            "{I_part} % del empleo con {I_pct} % formal, y el trabajo doméstico en hogares, {T_part} % con "
            "{T_pct} %. La administración pública ({O_pct} %) y el sector financiero ({K_pct} %) son muy "
            "formales pero emplean menos."
        ),
        "grafica": "Tamaño = % del empleo · color = % formal pleno · toca «Otros sectores» para ampliar y el título de arriba para volver",
        "fuente": "{geih}",
        "boton": "¿Y si fuera en otro sector?",
        "destino": "sector_economico_seccion",
    },
    {
        "num": "04",
        "pregunta": "¿Qué sector paga mejor?",
        "respuesta": (
            "En <b>{s1}</b>, lo más común es ganar <b>{s1_ing}</b> al mes si el trabajo es {t}; "
            "en {s2}, {s2_ing}; en {s3}, {s3_ing} (2025)."
        ),
        "por_que": (
            "Los sectores que pagan más suelen ser también los más formales. Aun así, dentro de un mismo "
            "sector el trabajo no formal paga menos: en educación, {P_f} formal frente a {P_nf} no formal. "
            "En comercio, construcción, agricultura y otros, el ingreso típico es un salario mínimo "
            "($1.423.500). Por eso el simulador muestra un rango."
        ),
        "grafica": "Ingreso típico · % formal pleno · tamaño = empleados",
        "fuente": "{geih} {nota_ingresos}",
        "boton": "Simular un trabajo",
        "destino": "simulador",
    },
    {
        "num": "05",
        "pregunta": "¿Estudiar paga?",
        "respuesta": (
            "Con título universitario, <b>{uni_pct} %</b> tiene trabajo {t}; con bachillerato, "
            "<b>{bach_pct} %</b>. El ingreso típico pasa de {bach_ing} a <b>{uni_ing}</b>, un {aumento} % más (2025)."
        ),
        "por_que": (
            "Estudiar se asocia con más formalidad, pero no alcanza solo, porque también pesan el sector y el "
            "lugar. Un año más de educación se asocia con más de 2 puntos menos de probabilidad de "
            "informalidad (Banco de la República)."
        ),
        "grafica": "% formal pleno e ingreso típico por nivel de estudios",
        "fuente": "{geih} {nota_ingresos} {banrep}",
        "boton": "¿Y si tuviera otro nivel de estudios?",
        "destino": "nivel_educativo",
    },
    {
        "num": "06",
        "pregunta": "¿Quién se queda por fuera?",
        "respuesta": (
            "Las personas en <b>zona rural</b> ({rural} % formal frente a {cab} % en cabeceras) y los "
            "<b>jóvenes de 18 a 28</b> ({jov} % frente a {adu} % de 29 a 40) tienen trabajo {t} con menos "
            "frecuencia. También los mayores de 60 ({may} %). Entre mujeres y hombres la diferencia es "
            "menor: {muj} % frente a {hom} %."
        ),
        "por_que": (
            "Además, el 21,4 % de los jóvenes de 15 a 28 años no estudia ni trabaja (DANE). Empezar sin "
            "garantías deja huella en la vida laboral."
        ),
        "grafica": "% formal pleno por edad: mujeres y hombres",
        "fuente": "{geih} {dane_juventud}",
        "boton": "¿Y si fuera en otra zona?",
        "destino": "zona",
    },
    {
        "num": "07",
        "pregunta": "¿Cómo se consigue un trabajo formal?",
        "respuesta": (
            "La mayoría consigue trabajo por <b>familiares o amigos</b> ({fam_part} %), pero de ellos solo "
            "{fam_pct} % tiene trabajo {t}. Quienes llegan por una <b>agencia o bolsa de empleo (SENA, "
            "Servicio Público de Empleo)</b> o por <b>convocatoria</b> lo tienen con mucha más frecuencia: "
            "{age_pct} % y {conv_pct} %."
        ),
        "por_que": (
            "El camino por el que se llega a un trabajo dice mucho de sus condiciones, pero es una asociación, "
            "no una causa. El simulador no usa esta variable: solo se conoce cuando el trabajo ya se consiguió."
        ),
        "grafica": "Cómo consiguieron el trabajo y % formal pleno por camino",
        "fuente": "{geih}",
        "boton": "Simular un trabajo",
        "destino": "simulador",
    },
]
RELATO_POR_QUE = "Por qué importa"
RELATO_CIERRE_KICKER = "Fin del recorrido"
RELATO_CIERRE_TITULO = "¿Y tu caso? Ahora simula un trabajo"
RELATO_CIERRE_TEXTO = (
    "Simula un trabajo con sus características, pregúntale al asistente qué significan las cifras "
    "o explora los datos de tu departamento."
)
RELATO_CIERRE_BOTONES = [("Simula un trabajo", "simulador"), ("Habla con el asistente", "asistente"), ("Explora los datos", "explorar")]
LEYENDA_FORMAL = "Formal pleno"
LEYENDA_NO_FORMAL = "No formal"
POCOS_CASOS = "pocos casos"
MUY_POCOS_CASOS = "Muy pocos casos para dar un dato confiable"

# ---------------------------------------------------------------------------
# Inicio
# ---------------------------------------------------------------------------
INICIO_HERO_TITULO = "¿Cuántos empleados tienen un trabajo formal?"
INICIO_HERO_TEXTO = (
    "En 2023–2025, {pct} % de los empleados en Colombia tiene un trabajo {t}: las 6 garantías de ley "
    "completas. El otro {nf} % es no formal: le falta al menos una."
)
INICIO_KPI_FORMAL = "Ingreso típico formal pleno"
INICIO_KPI_NO_FORMAL = "Ingreso típico no formal"
INICIO_KPI_EMPLEADOS = "Empleados representados"
INICIO_KPI_EMPLEADOS_NOTA = "promedio por mes en {anio}"
INICIO_KPI_INGRESO_NOTA = "mensual, 2025"
INICIO_MAPA_TITULO = "¿Dónde es más común el trabajo formal?"
INICIO_MAPA_SUB = "% formal pleno por departamento, 2023–2025. Pasa el cursor por el mapa."
INICIO_MAPA_VER = "Ver la pregunta completa →"
INICIO_MAS = "Más formales"
INICIO_MENOS = "Menos formales"
INICIO_EMPEZAR_TITULO = "Por dónde empezar"
INICIO_EMPEZAR_SUB = "Elige qué quieres hacer."
# (clave, título, texto, destino, color del ícono)
INICIO_EMPEZAR = [
    ("simulador", "Simula un trabajo", "Probabilidad de que sea formal pleno e ingreso estimado", "simulador"),
    ("preguntas", "Formalidad en 7 preguntas", "¿Qué sector paga mejor? ¿Estudiar paga?…", "preguntas"),
    ("explorar", "Explora los datos", "Filtra y el asistente te explica lo que ves", "explorar"),
    ("hoja", "Sube tu hoja de vida", "El asistente llena el simulador por ti", "asistente"),
]
INICIO_LINEAS_TITULO = "¿Cómo ha cambiado?"
INICIO_LINEAS_SUB = "% de empleados con trabajo {t} y no formal, por año."
INICIO_GARANTIAS_TITULO = "Las 6 garantías de un trabajo formal"
INICIO_GARANTIAS_SUB = "Si falta al menos una, el trabajo cuenta como no formal."

# ---------------------------------------------------------------------------
# Formalidad en 7 preguntas (los textos de cada capítulo están en CAPITULOS)
# ---------------------------------------------------------------------------
PREG_KICKER = "Pregunta {n} de {total}"
PREG_ANTERIOR = "‹ Anterior"
PREG_SIGUIENTE = "Siguiente ›"
PREG_ULTIMA = "Simula un trabajo ›"
PREG_FUENTE = "Fuente"
# Títulos cortos de las gráficas de cada pregunta
PREG_G01 = ("Formal pleno y no formal", "% de empleados que tiene cada garantía")
PREG_G02_MAPA = "Mapa por departamento"
PREG_G02_LISTA = "Los 33 departamentos, de más a menos formal"
PREG_G02_LISTA_NOTA = "La línea naranja es el país."
PREG_G07 = ("¿Cómo consiguieron su trabajo?", "% formal pleno según el camino")
PREG_BRECHA_TITULO = "Brechas"
# (clave en p06, texto debajo de la cifra)
PREG_BRECHAS = [
    ("brecha_rural_cabecera", "por_zona", "zona", "Zona rural vs. cabeceras"),
    ("brecha_jovenes", "por_tramo_edad", "tramo_edad", "Jóvenes de 18 a 28 vs. 29 a 40"),
]
PREG_BRECHA_PUNTOS = "{pp} puntos de diferencia en % formal pleno"
PREG_BRECHA_INGRESO = "Ingreso típico: {b} vs. {a}"

# ---------------------------------------------------------------------------
# Simula un trabajo
# ---------------------------------------------------------------------------
SIM_INTRO_TITULO = "¿Qué tan formal sería un trabajo así?"
SIM_INTRO = (
    "Piensa en un trabajo como empleado o empleada: el que tienes, una oferta o uno al que quieres llegar. "
    "Te mostramos la probabilidad de que sea {t} y cuánto suele pagar, según lo que pasa con personas "
    "parecidas en la encuesta del DANE."
)
# (clave, título, texto, ícono)
SIM_ENTRADAS = [
    ("preguntas", "Responde hasta 11 preguntas y descubre qué tan formal sería un trabajo así",
     "En unos 3 minutos conoces la probabilidad de que sea formal pleno y cuánto suele pagar.", "simulador"),
    ("asistente", "Deja que el asistente las responda por ti",
     "Sube tu hoja de vida o conversa con él, y llegas al mismo resultado.", "hoja"),
]
SIM_ENTRADA_CTA = {"preguntas": "Empezar", "asistente": "Abrir el asistente"}
SIM_EMPEZAR = "Empezar"
SIM_FOCO_NOMBRE = {
    "departamento": "el departamento", "sector_economico_seccion": "el sector", "nivel_educativo": "el nivel de estudios",
    "zona": "la zona", "oficio_gran_grupo": "el tipo de labor",
}
SIM_FOCO_AVISO = "Responde las preguntas y en el resultado podrás comparar qué pasa si cambia <b>{var}</b>."
SIM_DATOS_AVISO = "No guardamos tus respuestas: se borran al cerrar la página."

SIM_BLOQUES = {"ti": "Sobre ti", "trabajo": "Sobre el trabajo"}
# variable: (bloque, pregunta, ayuda)
SIM_PREGUNTAS = {
    "edad": ("ti", "¿Cuántos años tienes?", ""),
    "sexo": ("ti", "¿Cuál es tu sexo?", "La encuesta del DANE solo registra dos opciones."),
    "estado_civil": ("ti", "¿Cuál es tu estado civil?", ""),
    "sabe_leer_escribir": ("ti", "¿Sabes leer y escribir?", ""),
    "asiste_institucion_educ": ("ti", "¿Estás estudiando actualmente?", ""),
    "nivel_educativo": ("ti", "¿Cuál es el nivel de estudios más alto que terminaste?", ""),
    "area_titulo_campo_amplio": ("ti", "¿En qué área es tu título?",
                                 "Aparece porque tu nivel es normalista o superior."),
    "departamento": ("trabajo", "¿En qué departamento es el trabajo?",
                     "La encuesta del DANE registra el departamento donde vive la persona: aquí se usa como el del trabajo."),
    "zona": ("trabajo", "¿Es en la cabecera municipal o en zona rural?", "Zona rural: centros poblados o campo."),
    "sector_economico_seccion": ("trabajo", "¿En qué sector estaría el trabajo?", "Es la actividad principal de la empresa o el negocio (comercio, salud, construcción…), no lo que haría la persona."),
    "oficio_gran_grupo": ("trabajo", "¿Qué tipo de labor harías?", ""),
}
# Etiquetas cortas (resumen, factores, ¿Y si…?)
SIM_ETIQUETA = {
    "edad": "Edad", "sexo": "Sexo", "estado_civil": "Estado civil", "sabe_leer_escribir": "Sabe leer y escribir",
    "asiste_institucion_educ": "Estudia actualmente", "nivel_educativo": "Nivel de estudios",
    "area_titulo_campo_amplio": "Área del título", "departamento": "Departamento", "zona": "Zona",
    "sector_economico_seccion": "Sector", "oficio_gran_grupo": "Tipo de labor", "lugar_trabajo": "Lugar de trabajo",
    "medio_consiguio_empleo": "Cómo se consigue", "minutos_desplazamiento": "Desplazamiento",
}
# Orden de los niveles de estudio (el JSON del modelo los trae en orden alfabético)
NIVEL_ORDEN = ["Ninguno", "Preescolar", "Básica primaria", "Básica secundaria", "Media académica", "Media técnica",
               "Normalista", "Técnica profesional", "Tecnológica", "Universitaria", "Especialización", "Maestría", "Doctorado"]
NIVELES_CON_TITULO = ["Normalista", "Técnica profesional", "Tecnológica", "Universitaria", "Especialización", "Maestría", "Doctorado"]
SIN_TITULO = "Sin título"
OPCIONES_OCULTAS = {"sector_economico_seccion": ["Sin información"]}
# Texto que ve la persona para cada opción del modelo (si no está, se muestra la opción tal cual)
OPCION_TEXTO = {
    "sexo": {"Femenino": "Mujer", "Masculino": "Hombre"},
    "zona": {"Cabecera": "Cabecera municipal", "Resto": "Zona rural (centros poblados o campo)"},
    "nivel_educativo": {"Ninguno": "Ninguno", "Preescolar": "Preescolar", "Media académica": "Bachillerato académico",
                        "Media técnica": "Bachillerato técnico", "Técnica profesional": "Técnico profesional",
                        "Tecnológica": "Tecnólogo", "Universitaria": "Universitario (pregrado)"},
    "oficio_gran_grupo": {
        "AGRICULTORES Y TRABAJADORES CALIFICADOS AGROPECUARIOS, FORESTALES Y PESQUEROS": "Agricultura, ganadería, pesca o trabajo forestal",
        "DIRECTORES Y GERENTES": "Dirección o gerencia",
        "FUERZAS MILITARES": "Fuerzas militares",
        "OCUPACIONES ELEMENTALES": "Oficios básicos (aseo, carga, ayudante, mensajería)",
        "OFICIALES, OPERARIOS, ARTESANOS Y OFICIOS RELACIONADOS": "Obra, mecánica, confección o artesanía",
        "OPERADORES DE INSTALACIONES Y MÁQUINAS Y ENSAMBLADORES": "Manejo de máquinas, ensamble o conducción",
        "PERSONAL DE APOYO ADMINISTRATIVO": "Apoyo administrativo (oficina, recepción, caja)",
        "PROFESIONALES, CIENTÍFICOS E INTELECTUALES": "Profesional (ingeniería, salud, docencia, derecho…)",
        "TÉCNICOS Y PROFESIONALES DEL NIVEL MEDIO": "Técnico o tecnólogo",
        "TRABAJADORES DE LOS SERVICIOS Y VENDEDORES DE COMERCIOS Y MERCADOS": "Servicios o ventas",
    },
    "medio_consiguio_empleo": {
        "Agencia / bolsa de empleo / SENA / SPE": "Agencia o bolsa de empleo (SENA, Servicio Público de Empleo)",
        "Avisos clasificados": "Avisos clasificados",
        "Convocatoria": "Convocatoria",
        "Envió hoja de vida a empresas": "Enviando la hoja de vida a empresas",
        "Familiares / amigos / colegas": "Por familiares, amigos o colegas",
        "Otro": "Otro medio",
    },
}
# Sectores: nombre para la persona (por código CIIU)
SECTOR_OPCION = {
    "A": "Agricultura, ganadería, caza, silvicultura y pesca", "B": "Minas y canteras", "C": "Industria (fábricas, manufactura)",
    "D": "Electricidad y gas", "E": "Agua, saneamiento y desechos", "F": "Construcción", "G": "Comercio y reparación de vehículos",
    "H": "Transporte y almacenamiento", "I": "Alojamiento y comida (hoteles, restaurantes)", "J": "Información y comunicaciones",
    "K": "Financiero y seguros", "L": "Inmobiliario", "M": "Actividades profesionales, científicas y técnicas",
    "N": "Servicios administrativos y de apoyo (vigilancia, aseo, call center)", "O": "Administración pública y defensa",
    "P": "Educación", "Q": "Salud y asistencia social", "R": "Arte, entretenimiento y recreación", "S": "Otros servicios",
    "T": "Hogares (trabajo doméstico)", "U": "Organismos internacionales (embajadas, ONU)",
}
SIM_ELEGIR = "Elige una opción"
SIM_PROGRESO = "Pregunta {n} de {total} · {bloque}"
SIM_ATRAS = "‹ Atrás"
SIM_SIGUIENTE = "Siguiente ›"
SIM_IR_RESUMEN = "Ver resumen ›"
SIM_VOLVER_RESUMEN = "Volver al resumen ›"
SIM_FALTA = "Responde esta pregunta para seguir."
SIM_FALTA_NUMERO = "Escribe tu edad para seguir."
# Tiempo de desplazamiento: (valor que recibe el modelo, texto, desde, hasta)
MINUTOS_OPCIONES = [
    (0, "Trabajo desde mi casa (no me desplazo)", 0, 0),
    (10, "Hasta 15 minutos", 1, 15),
    (25, "De 16 a 30 minutos", 16, 30),
    (40, "De 31 a 45 minutos", 31, 45),
    (55, "De 46 minutos a 1 hora", 46, 60),
    (75, "De 1 hora a 1 hora y media", 61, 90),
    (105, "De 1 hora y media a 2 horas", 91, 120),
    (150, "Más de 2 horas", 121, 9999),
]
SIM_RESUMEN_TITULO = "Revisa tus respuestas"
SIM_RESUMEN_SUB = "Puedes cambiar cualquiera antes de ver el resultado."
SIM_CAMBIAR = "Cambiar"
SIM_VER_RESULTADO = "Ver mi resultado ›"
SIM_HAY_ERRORES = "Corrige lo marcado en rojo para ver el resultado."
SIM_AVISOS_TITULO = "Ten en cuenta"

# Validaciones (reglas de simulador_config.json)
VAL = {
    "E0": "Falta responder: {var}.",
    "E1": "La edad debe estar entre {min} y {max} años.",
    "E2": "Con nivel {nivel} casi no hay personas de {edad} años en la encuesta. Revisa la edad o el nivel de estudios.",
    "E3": "Casi nadie en la encuesta combina «{a}» con «{b}». Revisa tus respuestas.",
    "E4": "Los minutos deben estar entre {min} y {max}.",
    "A2": "Tu edad es poco común para el nivel {nivel}: el resultado es menos preciso.",
    "A3": "Pocas personas en la encuesta combinan «{a}» con «{b}»: el resultado es menos preciso.",
    "A4": "Un desplazamiento de más de {p99} minutos es muy poco común: el resultado es menos preciso.",
    "A5": "Pocas personas en la encuesta eligieron «{op}»: el resultado es menos preciso.",
}

# Resultado
RES_PERFIL = "Tu perfil"
RES_EDITAR = "Editar respuestas"
RES_NUEVO = "Empezar de nuevo"
RES_PROB_TITULO = "Probabilidad de que sea {t}"
RES_PROB_PILL_MAS = "Por encima del promedio de {dep}"
RES_PROB_PILL_MENOS = "Por debajo del promedio de {dep}"
RES_PROB_PILL_IGUAL = "Igual que el promedio de {dep}"
RES_PROB_REF = "La marca naranja es el promedio de {dep} en 2025: {pct} %."
RES_ING_TITULO = "Ingreso mensual estimado"
RES_ING_SUB = "Ingreso típico (mediana) de personas parecidas"
RES_ING_PILL = "8 de cada 10 ganan entre {p10} y {p90}"
RES_ING_REF = "La marca oscura es la mediana de {dep} en 2025: {med}."
RES_MENOS_PRECISO = "En perfiles como este el rango es menos preciso."
RES_MENOS_PRECISO_MENOR = ("Para menores de 18 el resultado y el rango son menos precisos: hay pocos empleados de esa edad "
                           "en la encuesta y sus situaciones son muy distintas.")
VAL_A2_MENOR = "Hay muy pocos empleados de tu edad en la encuesta: el resultado es menos preciso."
RES_EXPLICA_TITULO = "Qué dice este resultado"
RES_EXPLICA = [
    "Un trabajo con estas características tiene <b>{prob} %</b> de probabilidad de ser {t}.",
    "Lo que más ayuda es {sube}. Lo que más la baja es {baja}.",
    "Las personas en un trabajo parecido ganan, por lo general, <b>{med}</b> al mes; 8 de cada 10 ganan entre {p10} y {p90}.",
    "Esto muestra lo que pasa con personas parecidas en la encuesta del DANE: no es una causa ni una garantía.",
]
RES_COMP_MAS = "El promedio en {dep} es {ref} %: este trabajo queda por encima."
RES_COMP_MENOS = "El promedio en {dep} es {ref} %: este trabajo queda por debajo."
RES_COMP_IGUAL = "Es casi igual al promedio de {dep} ({ref} %)."
RES_NINGUNO = "ninguna característica en especial"
RES_SOLO_SUBE = "Lo que más ayuda es {sube}."
RES_SOLO_BAJA = "Lo que más la baja es {baja}."
# Frases sencillas para cada característica ("Lo que más ayuda es …")
FRASE_FACTOR = {
    "departamento": "que el trabajo sea en {v}",
    "sector_economico_seccion": "que el trabajo sea en {v}",
    "area_titulo_campo_amplio": "tener un título en {v}",
    "edad": "tener {v} años",
}
# Sector como lo diría una persona («trabajar en la salud»)
SECTOR_FRASE = {
    "A": "la agricultura", "B": "la minería", "C": "la industria (fábricas)", "D": "electricidad y gas",
    "E": "agua, aseo y saneamiento", "F": "la construcción", "G": "el comercio", "H": "el transporte",
    "I": "hoteles y restaurantes", "J": "información y comunicaciones", "K": "bancos, finanzas o seguros",
    "L": "el sector inmobiliario", "M": "servicios profesionales y técnicos", "N": "servicios de apoyo (vigilancia, aseo, call center)",
    "O": "la administración pública", "P": "la educación", "Q": "la salud", "R": "el arte y la recreación",
    "S": "otros servicios", "T": "hogares (trabajo doméstico)", "U": "un organismo internacional",
}
# Primer verbo de cada frase → forma para «Si …» (¿Y si…?)
CONJUGAR_SI = {"trabajar": "trabajaras", "tener": "tuvieras", "haber": "hubieras", "ser": "fueras", "hacer": "hicieras",
               "estar": "estuvieras", "vivir": "vivieras", "saber": "supieras", "no": "no"}
FRASE_VALOR = {
    "sexo": {"Femenino": "ser mujer", "Masculino": "ser hombre"},
    "zona": {"Cabecera": "que el trabajo sea en la cabecera municipal", "Resto": "que el trabajo sea en zona rural"},
    "sabe_leer_escribir": {"Sí": "saber leer y escribir", "No": "no saber leer y escribir"},
    "asiste_institucion_educ": {"Sí": "estar estudiando", "No": "no estar estudiando"},
    "medio_consiguio_empleo": {
        "Agencia / bolsa de empleo / SENA / SPE": "que el trabajo se consiga por una agencia o bolsa de empleo (SENA, SPE)",
        "Avisos clasificados": "que el trabajo se consiga por avisos clasificados",
        "Convocatoria": "que el trabajo se consiga por convocatoria",
        "Envió hoja de vida a empresas": "que el trabajo se consiga enviando la hoja de vida",
        "Familiares / amigos / colegas": "que el trabajo se consiga por familiares, amigos o colegas",
        "Otro": "que el trabajo se consiga por otro medio",
    },
    "lugar_trabajo": {
        "De puerta en puerta": "que el trabajo sea de puerta en puerta", "En el campo / mar / río": "que el trabajo sea en el campo, el mar o el río",
        "En kiosco / caseta": "que el trabajo sea en un kiosco o caseta", "En la calle (ambulante)": "que el trabajo sea en la calle",
        "En mina o cantera": "que el trabajo sea en una mina o cantera", "En obra de construcción": "que el trabajo sea en una obra de construcción",
        "En otras viviendas": "que el trabajo sea en casas de otras personas", "En vehículo": "que el trabajo sea en un vehículo",
        "En vivienda propia": "que el trabajo sea desde la casa", "Local fijo / oficina / fábrica": "que el trabajo sea en un local, oficina o fábrica",
        "Otro": "que el trabajo sea en otro tipo de lugar",
    },
    "nivel_educativo": {
        "Ninguno": "no tener estudios", "Preescolar": "tener solo preescolar", "Básica primaria": "haber terminado la primaria",
        "Básica secundaria": "haber terminado hasta noveno grado", "Media académica": "haber terminado el bachillerato",
        "Media técnica": "haber terminado el bachillerato técnico", "Normalista": "ser normalista",
        "Técnica profesional": "tener un título técnico profesional", "Tecnológica": "tener un título de tecnólogo",
        "Universitaria": "tener título universitario", "Especialización": "tener una especialización",
        "Maestría": "tener una maestría", "Doctorado": "tener un doctorado",
    },
    "area_titulo_campo_amplio": {"Sin título": "no tener título"},
    "estado_civil": {
        "Casado(a)": "estar casado(a)", "Soltero(a)": "estar soltero(a)", "Separado(a) / divorciado(a)": "estar separado(a) o divorciado(a)",
        "Unión libre < 2 años": "vivir en unión libre hace menos de 2 años", "Unión libre >= 2 años": "vivir en unión libre hace 2 años o más",
        "Viudo(a)": "ser viudo(a)",
    },
    "oficio_gran_grupo": {
        "AGRICULTORES Y TRABAJADORES CALIFICADOS AGROPECUARIOS, FORESTALES Y PESQUEROS": "que sea una labor del campo (cultivos, ganado o pesca)",
        "DIRECTORES Y GERENTES": "que sea un cargo de dirección o gerencia",
        "FUERZAS MILITARES": "que sea en las fuerzas militares",
        "OCUPACIONES ELEMENTALES": "que sea un oficio básico (aseo, carga, mensajería)",
        "OFICIALES, OPERARIOS, ARTESANOS Y OFICIOS RELACIONADOS": "que sea una labor de obra, mecánica, confección o artesanía",
        "OPERADORES DE INSTALACIONES Y MÁQUINAS Y ENSAMBLADORES": "que sea manejando máquinas, ensamblando o conduciendo",
        "PERSONAL DE APOYO ADMINISTRATIVO": "que sea apoyo administrativo (oficina, recepción, caja)",
        "PROFESIONALES, CIENTÍFICOS E INTELECTUALES": "que sea una labor profesional",
        "TÉCNICOS Y PROFESIONALES DEL NIVEL MEDIO": "que sea una labor técnica o tecnológica",
        "TRABAJADORES DE LOS SERVICIOS Y VENDEDORES DE COMERCIOS Y MERCADOS": "que sea en servicios o ventas",
    },
}
FRASE_MINUTOS_0 = "que no haya que desplazarse (trabajo desde casa)"
FRASE_MINUTOS = "que el trayecto sea {v}"
# Para «Si …» en el ¿Y si…?: inicio de la frase → forma condicional
SI_TRABAJO = [("que el trabajo sea ", "el trabajo fuera "), ("que el trabajo se consiga ", "el trabajo se consiguiera "),
              ("que sea ", "fuera ")]
FRASE_Y = " y "
RES_FACT_TITULO = "¿Qué sube y qué baja el resultado?"
RES_FACT_SUB = ("Cada característica comparada con un perfil promedio de la encuesta. Son asociaciones, no causas, "
                "y los efectos no suman exacto.")
RES_TAB_FORMAL = "Formalidad"
RES_TAB_INGRESO = "Ingreso"
RES_SUBE = "Sube"
RES_BAJA = "Baja"
RES_UNIDAD_FORMAL = "puntos"
RES_SIN_FACTORES = "Ninguna característica mueve mucho el resultado."
RES_BRECHA_SEXO = ("En la encuesta, {grupo} con un perfil parecido ganan cerca de {x} % {sentido}. "
                   "Es una brecha observada en el mercado laboral, no algo que dependa de ti.")
RES_BRECHA_GRUPO = {"Femenino": "las mujeres", "Masculino": "los hombres"}
RES_NOTA_MUJERES = "Para las mujeres, la estimación del ingreso tiende a quedarse corta: en promedio queda cerca de 5 % por debajo de lo real."

# ¿Y si…?
YS_TITULO = "¿Y si…?"
YS_SUB = ("Cambia una o varias características del trabajo y compara. La edad y el sexo no se cambian. "
          "Es una comparación entre perfiles observados en la encuesta, no el efecto causal de cambiar una característica.")
YS_VARS = ["departamento", "zona", "sector_economico_seccion", "oficio_gran_grupo", "nivel_educativo"]
YS_COMPARAR = "Comparar escenario"
YS_RESTABLECER = "Restablecer"
YS_FOCO = "Empieza por aquí"
YS_SIN_CAMBIOS = "Cambia al menos una opción para comparar."
YS_COL_ACTUAL = "Como está"
YS_COL_NUEVO = "Con {n} {cambios}"
YS_COL_DIF = "Diferencia"
YS_DIF_MAS = "+{n} puntos"
YS_DIF_MENOS = "−{n} puntos"
YS_DIF_IGUAL = "Casi igual"
YS_FILA_PROB = "Probabilidad de ser formal pleno"
YS_FILA_ING = "Ingreso típico"
YS_SIGNIFICA_TITULO = "¿Qué significa este cambio?"
YS_SIGNIFICA = [
    "Si {cambios}, la probabilidad de que el trabajo sea formal pleno pasaría de {a} % a <b>{b} %</b>.",
    "De los cambios que hiciste, el que más mueve la probabilidad es cambiar {mayor}: {mayor_sentido}.",
    "Ojo: la formalidad y el ingreso se mueven en sentidos opuestos.",
    "Es una comparación entre personas parecidas en la encuesta, no un resultado seguro.",
]
YS_DIF_TEXTO = {"mas": "", "menos": "", "igual": ""}
YS_ING_SUBE = "El ingreso típico subiría de {ia} a {ib}."
YS_ING_BAJA = "El ingreso típico bajaría de {ia} a {ib}."
YS_ING_IGUAL = "El ingreso típico casi no cambia (unos {ib})."
YS_MAYOR_SUBE = "por sí solo la subiría de {a} % a {b} %"
YS_MAYOR_BAJA = "por sí solo la bajaría de {a} % a {b} %"
YS_MAYOR_IGUAL = "casi no la mueve"
# Nombre del cambio que más pesa («cambiar el departamento»): SIM_FOCO_NOMBRE
YS_ERROR = "Ese escenario casi no existe en la encuesta: {msg}"

# Verificador de las 6 garantías
VER_TITULO = "Revisa las 6 garantías de un trabajo"
VER_SUB = ("Responde por el trabajo que tienes o por una oferta. No usa el modelo: solo revisa si están las 6. "
           "No guardamos tus respuestas.")
VER_PREGUNTAS = {
    "pension": "¿El trabajo paga aportes para pensión (o la persona ya está pensionada)?",
    "salud": "¿Da afiliación a EPS por el trabajo (no por el régimen subsidiado)?",
    "arl": "¿Da afiliación a una ARL?",
    "vacaciones": "¿Tiene vacaciones pagadas?",
    "cesantias": "¿Consigna cesantías en un fondo?",
    "caja": "¿Da afiliación a una caja de compensación?",
}
VER_OPCIONES = ["Sí", "No", "No sé"]
VER_FALTAN = "Responde las 6 preguntas para ver el resultado ({n} de 6)."
VER_FORMAL = ("Formal pleno", "Este trabajo tiene las 6 garantías.")
VER_NO_FORMAL = ("No formal", "Le falta: {lista}.")
VER_NO_SE = ("Aún no se puede saber", "Confirma: {lista}.")
VER_SIMULAR = "Simular un trabajo"
VER_VOLVER = "‹ Volver"

# ---------------------------------------------------------------------------
# Explora los datos
# ---------------------------------------------------------------------------
# (columna, nombre del filtro)
EXP_FILTROS = [("anio", "Año"), ("mes", "Mes"), ("departamento", "Departamento"), ("sexo", "Sexo"),
               ("nivel_educativo_agrupado", "Educación"), ("oficio_gran_grupo", "Oficio")]
EXP_FILTRO_NOMBRE = dict(EXP_FILTROS)
EXP_FILTROS_TITULO = "Filtros"
EXP_TODOS = "Todos"
EXP_LIMPIAR = "Limpiar todo"
EXP_CONTADOR = "<b>{n}</b> de {total} registros"
EXP_SIN_FILTROS = "Sin filtros: ves todo el país, 2023–2025."
EXP_MESES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre",
             "Noviembre", "Diciembre"]
EXP_NIVEL_ORDEN = ["Primaria o menos", "Bachillerato", "Técnica o tecnológica", "Universitaria", "Posgrado"]
EXP_ETIQUETAS = {
    "sexo": {"Femenino": "Mujeres", "Masculino": "Hombres"},
    "zona": {"Cabecera": "Cabecera", "Resto": "Zona rural"},
    "oficio_gran_grupo": {
        "AGRICULTORES Y TRABAJADORES CALIFICADOS AGROPECUARIOS, FORESTALES Y PESQUEROS": "Agricultura y pesca",
        "DIRECTORES Y GERENTES": "Dirección o gerencia", "FUERZAS MILITARES": "Fuerzas militares",
        "OCUPACIONES ELEMENTALES": "Oficios básicos", "OFICIALES, OPERARIOS, ARTESANOS Y OFICIOS RELACIONADOS": "Operarios y artesanos",
        "OPERADORES DE INSTALACIONES Y MÁQUINAS Y ENSAMBLADORES": "Operadores de máquinas",
        "PERSONAL DE APOYO ADMINISTRATIVO": "Apoyo administrativo", "PROFESIONALES, CIENTÍFICOS E INTELECTUALES": "Profesionales",
        "TÉCNICOS Y PROFESIONALES DEL NIVEL MEDIO": "Técnicos y tecnólogos",
        "TRABAJADORES DE LOS SERVICIOS Y VENDEDORES DE COMERCIOS Y MERCADOS": "Servicios y ventas",
    },
    "tipo_contrato": {"Fijo": "Término fijo", "Indefinido": "Término indefinido", "No sabe": "No sabe",
                      "Sin contrato escrito": "Sin contrato escrito"},
}
EXP_NOTA_INGRESO_ANIOS = ("Los ingresos son de {anios}: ingreso laboral mensual típico (mediana) de los empleados, "
                          "en pesos de diciembre de 2025 (ajustados por inflación con el IPC del DANE), solo de quienes declararon su ingreso.")

EXP_IA_TITULO = "Lo que dice el asistente sobre tu selección"
EXP_IA_SIN_FILTROS = ("Elige uno o más filtros —por ejemplo, tu departamento— y aquí te explico, con las cifras de la "
                      "selección, cómo es el trabajo formal pleno en ese grupo.")
EXP_IA = [
    "Escogiste {filtros}. Ahí, <b>{pct} %</b> de los empleados tiene un trabajo {t}. {comp}",
    "Donde más gente trabaja es en {sector} ({part} % de los empleados); allí, {sec_pct} % tiene trabajo formal pleno.",
    "Por lo general, quien tiene trabajo formal pleno gana {mf} al mes, y quien no, {mnf}.",
    "Son pocos casos en la encuesta ({n}): toma estas cifras con cuidado.",
]
EXP_IA_COMP_MAS = "En todo el país es {pais} %: aquí es más alto."
EXP_IA_COMP_MENOS = "En todo el país es {pais} %: aquí es más bajo."
EXP_IA_COMP_IGUAL = "Es casi igual que en todo el país ({pais} %)."
EXP_SELECCION_VACIA = "Ningún registro cumple esos filtros. Quita alguno para ver datos."

EXP_TAB_FORMAL = "Formalidad"
EXP_TAB_INGRESO = "Ingresos"
EXP_TAB_FICHA = "Ficha de sector"

EXP_DONA_TITULO = "Formal pleno y no formal"
EXP_DONA_SUB = "En tu selección."
EXP_PAIS = "País, mismos años y meses"
EXP_MAYOR = "Mayor"
EXP_MENOR = "Menor"
EXP_BRECHA = "Brecha"
EXP_PUNTOS = "puntos"
EXP_DIF_MAS = "+{n} puntos"
EXP_DIF_MENOS = "−{n} puntos"
EXP_LINEAS_TITULO = "¿Cómo ha cambiado?"
EXP_LINEAS_SUB = "% formal pleno y no formal por año, en tu selección."
EXP_GRUPO_TITULO = "Formal pleno y no formal por grupo"
EXP_GRUPO_SUB = "Cada barra suma 100 %. Las atenuadas tienen pocos casos."
EXP_ORDEN = ["Mayor primero", "Menor primero", "A–Z"]
EXP_ORDEN_ING = ["Mayor ingreso", "Menor ingreso", "A–Z"]
# (pestaña, [(columna, nombre)])
EXP_GRUPOS = [
    ("Departamento", [("departamento", "Departamento")]),
    ("Tiempo", [("anio", "Año"), ("mes", "Mes")]),
    ("Educación", [("nivel_educativo_agrupado", "Nivel de estudios")]),
    ("Demografía", [("sexo", "Sexo"), ("tramo_edad", "Edad"), ("estado_civil", "Estado civil"), ("zona", "Zona")]),
    ("Contrato", [("tipo_contrato", "Tipo de contrato"), ("posicion_ocupacional", "Posición"), ("lugar_trabajo", "Lugar de trabajo")]),
    ("Sector", [("sector_economico_seccion", "Sector")]),
    ("Oficio", [("oficio_gran_grupo", "Tipo de labor")]),
]
EXP_LECTURA = "Donde más hay trabajo formal pleno: <b>{mayor}</b> ({pmayor} %). Donde menos: <b>{menor}</b> ({pmenor} %)."
EXP_OCULTOS = "{n} grupo(s) no se muestran: tienen menos de 30 casos."
EXP_CONTRATO_NOTA = "El tipo de contrato se describe aquí, pero no entra al simulador."

EXP_ING_TITULO = "Ingreso típico"
EXP_ING_TODOS = "Todos los empleados"
EXP_BURBUJAS_TITULO = "¿Qué sector paga mejor en tu selección?"
EXP_BURBUJAS_SUB = "Ingreso típico (eje horizontal), % formal pleno (vertical) y tamaño = empleados."
EXP_RANGO_TITULO = "Ingreso por grupo"
EXP_RANGO_SUB = "Punto = ingreso típico (mediana). Línea = rango donde está el 80 % (8 de cada 10). Raya naranja = salario mínimo 2025 ($1.423.500)."
EXP_BRECHA_SEXO_NOTA = "La brecha entre mujeres y hombres es la observada en la encuesta."

EXP_FICHA_ELEGIR = "Sector"
EXP_FICHA_DONA = "¿Qué tan formal es?"
EXP_FICHA_VS = "Tu selección completa: {pct} %"
EXP_FICHA_PAGA = "¿Cuánto paga?"
EXP_FICHA_QUIEN = "¿Quiénes trabajan ahí?"
EXP_FICHA_EDAD = "Edad típica"
EXP_FICHA_ESTUDIO = "Estudios más comunes"
EXP_FICHA_DEPS = "Departamentos donde es más formal"
EXP_FICHA_LABORES = "¿Qué labores hacen?"
EXP_FICHA_MEDIO = "¿Cómo consiguieron el trabajo?"
EXP_FICHA_SIMULAR = "Simular un trabajo en este sector"
EXP_FICHA_POCOS = "Este sector tiene pocos casos con estos filtros."
EXP_BURBUJAS_EJE = "Ingreso típico (millones de pesos)"
EXP_SOLO_UN_SEXO = "En tu selección solo hay {sexo}."

# ---------------------------------------------------------------------------
# Asistente de IA (fase 7)
# ---------------------------------------------------------------------------
IA_PIE_IA = "Escrito por el asistente con las cifras de arriba. Puede equivocarse; las cifras de las tarjetas mandan."
IA_PIE_REGLAS = "Texto automático con las cifras de arriba."
IA_PIE_FUERA = "El asistente está fuera de servicio en este momento. Este es un texto automático con las mismas cifras."
IA_PENSANDO = "El asistente está escribiendo…"
IA_RESP_HUMANO = (
    "Claro. Esta página no reemplaza la orientación de una persona. Puedes buscar orientación gratuita en el "
    f'<a href="{URL_SPE}" target="_blank">Servicio Público de Empleo</a> o en la '
    f'<a href="{URL_SENA}" target="_blank">Agencia Pública de Empleo del SENA</a>. También hay atención presencial en los '
    "centros de empleo del SENA, las cajas de compensación y las alcaldías."
)
IA_RESP_LEGAL = (
    "No puedo dar asesoría legal (despidos, liquidaciones, demandas). Para eso puedes acudir al Ministerio del Trabajo "
    "o a un consultorio jurídico gratuito de una universidad. Lo que sí puedo hacer es explicarte las cifras de esta página."
)
IA_RESP_RECOMENDACION = "No doy recomendaciones: la decisión es tuya. Lo que sí puedo hacer es explicarte qué dicen los datos."
IA_RESP_FILTRADA = "Prefiero no responder eso así. Puedo explicarte qué muestran las cifras de la página; pregúntame por un dato concreto."
IA_RESP_SIN_CIFRA = ("No encontré esa cifra en los datos de la página, así que prefiero no darla. Puedes revisarla en "
                     "Explora los datos o en Formalidad en 7 preguntas.")

ASISTENTE_TAB_CHAT = "Conversar"
ASISTENTE_TAB_HV = "Subir hoja de vida"
ASISTENTE_BIENVENIDA = (
    "Hola. Puedo explicarte las cifras de esta página y consultar los datos por ti: por ejemplo, cuánto se gana en un "
    "oficio, qué sector paga más en tu departamento o qué tan formal es. También puedo llenar el simulador contigo. "
    "No doy recomendaciones: solo explico los datos."
)
LLENAR_MINUTOS_AYUDA = "Escribe los minutos (0 si el trabajo es desde casa)."
ASISTENTE_RAPIDAS = [("llenar", "Llenar el simulador conversando"), ("definicion", "¿Qué es formal pleno?"),
                     ("humano", "Quiero hablar con una persona")]
ASISTENTE_PREGUNTA_DEFINICION = "¿Qué es un trabajo formal pleno?"
ASISTENTE_ESCRIBE = "Escribe tu pregunta…"
ASISTENTE_REINICIAR = "Borrar conversación"
ASISTENTE_FUERA_NOTA = "El asistente está fuera de servicio en este momento. Puedes usar el simulador respondiendo las preguntas."

# Llenar el simulador conversando
LLENAR_INICIO = "Listo, llenemos el simulador. Te pregunto solo lo que falta. Escribe «cancelar» para salir."
LLENAR_ENTENDI = "Entendí: <b>{valor}</b>."
LLENAR_NO_ENTENDI = "No te entendí. Puedes escribir el número de la opción o con tus palabras."
LLENAR_OPCIONES = "Opciones:"
LLENAR_LISTO = "Listo, tengo las 11 respuestas. Revísalas antes de ver el resultado."
LLENAR_REVISAR = "Revisar mis respuestas"
LLENAR_CANCELADO = "Listo, dejamos el simulador. Tus respuestas hasta aquí quedan guardadas mientras tengas abierta la página."
LLENAR_SALIR = r"^(cancelar|salir|parar|detener)$"

# Hoja de vida (Ley 1581 de 2012)
HV_AVISO = (
    "Usamos tu hoja de vida solo para llenar el simulador. No la guardamos: se lee en memoria y se borra al cerrar la página. "
    "Primero la leemos con reglas en tu sesión; al asistente (un modelo GPT de OpenAI) le enviamos, solo si hace falta, fragmentos de estudios "
    "y experiencia sin tu nombre, documento, contacto ni dirección. Nunca la hoja de vida completa. Al subirla aceptas este uso "
    "(Ley 1581 de 2012)."
)
HV_AUTORIZO = "Autorizo el uso de mi hoja de vida en estas condiciones"
HV_SUBIR = "Sube tu hoja de vida (PDF o Word)"
HV_SOLO_PDF = "Solo PDF o Word: leer una imagen exigiría enviar la hoja de vida completa al asistente."
HV_NO_LEI = "No pude leer texto en ese archivo (puede ser un PDF escaneado). Prueba con otro PDF o con un Word, o responde las preguntas."
HV_ENCONTRE = "Encontré {n} de 11 datos. Los marcamos con «HV» para que los revises."
HV_NADA = "No encontré datos que pueda usar con seguridad. Puedes responder las preguntas directamente."
HV_FALTAN = "Te preguntaré los que faltan: {lista}."
HV_REVISAR = "Revisar y completar mis respuestas"
SIM_HV_NOTA = "Los datos con «HV» salieron de tu hoja de vida. El asistente puede equivocarse: corrige lo que haga falta."

# ---------------------------------------------------------------------------
# Cómo se hizo
# ---------------------------------------------------------------------------
MET_INTRO = ("Aquí está todo lo que hay detrás de las cifras: qué cuenta como formal pleno, de dónde salen los datos, "
             "cómo funcionan los modelos, qué tan parejos son con distintos grupos y qué pasa con tus datos.")
MET_SECCIONES = {
    "definicion": "¿Qué es un trabajo formal pleno?",
    "datos": "Los datos",
    "modelos": "Los modelos del simulador",
    "equidad": "¿Funcionan igual para todos? (equidad)",
    "tus_datos": "Tus datos y el asistente",
    "persona": "Hablar con una persona",
    "ods": "Relación con el ODS 8",
    "fuentes": "Fuentes",
}
MET_DEF_TEXTO = ("En esta página, un trabajo es {t} cuando la persona es empleada (no independiente) y tiene las 6 garantías. "
                 "Si le falta al menos una, cuenta como no formal. Es una medida más exigente que la oficial, porque pide las seis.")
MET_DEF_DANE_TITULO = "¿Por qué no coincide con la cifra oficial del DANE?"
MET_DEF_DANE = ("El DANE mide la informalidad de todos los ocupados (también independientes) y mira sobre todo salud y pensión. "
                "Aquí solo se cuentan empleados y se exigen las 6 garantías.")
MET_DATOS = [
    "<b>Fuente:</b> Gran Encuesta Integrada de Hogares (GEIH) del DANE, enero de 2023 a diciembre de 2025 (36 meses).",
    "<b>Quiénes:</b> {filas} registros de empleados: particulares, del gobierno, domésticos y jornaleros. Los independientes "
    "quedan fuera, porque las 6 garantías aplican a quien trabaja para otro.",
    "<b>Ponderación:</b> cada persona pesa según el factor de expansión de la encuesta, para representar a todos los empleados "
    "del país. Por eso los porcentajes y las medianas son ponderados.",
    "<b>Ingreso típico:</b> es la mediana: la mitad gana menos y la otra mitad más. Se usa en vez del promedio porque unos "
    "pocos sueldos muy altos inflan el promedio.",
]
MET_MUESTRA_TITULO = "Regla de muestra pequeña"
MET_MUESTRA = [("Menos de 30 casos", "No se muestra la cifra."), ("De 30 a 99 casos", "Se muestra atenuada, con «pocos casos»."),
               ("100 casos o más", "Se muestra normal.")]
MET_MUESTRA_NOTA = "Se cuentan casos sin ponderar. En los ingresos se cuentan solo los casos con ingreso del periodo."
MET_SALARIO = "El salario mínimo de 2025 fue $1.423.500: muchas medianas son exactamente ese valor."
MET_MOD_INTRO = ("El simulador usa dos modelos LightGBM (árboles de decisión potenciados) entrenados con las preguntas del simulador (formalidad usa 8 de las 11). "
                 "No usan el tipo de contrato, ni cómo se consiguió el trabajo, ni el lugar de trabajo, ni el tiempo de desplazamiento, y fijan el año en 2025. Se evaluaron con el {test_pct} % de los datos que no vieron al "
                 "entrenar ({test} casos); para la página se volvieron a entrenar con todos los datos.")
MET_MOD_FORMAL = "Probabilidad de que el trabajo sea formal pleno"
MET_MOD_INGRESO = "Ingreso mensual típico"
MET_AUC = ("AUC", "Qué tan bien separa trabajos formales de no formales (1 = perfecto, 0,5 = al azar).")
MET_CALIB = ("Calibración", "Por deciles, la probabilidad promedio y lo que pasa en la realidad difieren a lo sumo {max} puntos.")
MET_BRIER = ("Brier", "Error promedio de la probabilidad (más bajo es mejor).")
MET_R2 = ("R²", "Parte de las diferencias de ingreso (en escala logarítmica) que explica el modelo.")
MET_MEDAE = ("Error típico", "La mitad de las estimaciones se equivoca en menos de este valor.")
MET_COB = ("Rango del 80 %", "Porcentaje de personas cuyo ingreso real cayó dentro del rango que muestra el simulador.")
MET_SHAP_TITULO = "¿Qué pesa más en cada modelo?"
MET_SHAP = ("Importancia SHAP: cuánto mueve cada característica el resultado, en promedio. Es la misma técnica que explica tu "
            "resultado en «¿Qué sube y qué baja?». Son asociaciones, no causas.")
MET_LIMITES = ("<b>Lo que el simulador no hace:</b> no predice si alguien consigue empleo ni garantiza un salario. Describe lo que "
               "pasa con personas parecidas en la encuesta.")
MET_EQ_FRASES = [
    "<b>La probabilidad significa lo mismo en todos los grupos:</b> en mujeres y hombres, por edad, zona y departamento, el promedio "
    "de lo que predice el modelo queda a lo sumo a {max} puntos de lo que pasa en la realidad.",
    "<b>Usarla como sí/no daría errores desiguales según el departamento</b> (el modelo acerca a cada persona a la tasa de su "
    "departamento); por eso la página no clasifica personas: muestra una probabilidad.",
]
MET_EQ_INGRESO = ("En el ingreso, la estimación para las mujeres tiende a quedarse corta (cerca de {muj} % por debajo de lo real) y "
                  "la de los hombres, a pasarse un poco. En los grupos marcados el rango del 80 % es menos preciso; el simulador "
                  "lo avisa en 15–17 años, 60+, Guaviare, Cauca, Nariño y Sucre.")
MET_EQ_COLS = ["Grupo", "Formalidad: predicho − real (puntos)", "AUC", "Ingreso: estimado ÷ real", "Rango 80 %: ingresos dentro", ""]
MET_EQ_MARCA = "Rango menos preciso"
MET_EQ_DIMENSIONES = {"Total": "Todos", "sexo": "Sexo", "tramo_edad": "Edad", "zona": "Zona", "departamento": "Departamentos con alguna marca"}
MET_TUS_DATOS = [
    "<b>No guardamos nada.</b> La página no guarda tus respuestas, tu hoja de vida ni lo que escribes al asistente. Todo se borra al cerrar la página.",
    "<b>Hoja de vida (Ley 1581 de 2012):</b> se usa solo para llenar el simulador y solo si marcas la autorización. Se lee en memoria, "
    "nunca se escribe en disco. Primero se lee con reglas en la página; al asistente solo van, si hace falta, fragmentos de estudios "
    "y experiencia sin nombre, documento, contacto ni dirección. Tú revisas y corriges cada dato (marcado «HV») antes del resultado. "
    "Solo PDF y Word: leer una imagen exigiría enviar la hoja de vida completa.",
    "<b>El asistente</b> usa un modelo GPT de OpenAI a través de su API. Por eso solo se le envían cifras agregadas, las cifras y "
    "características de tu resultado del simulador (nunca tu nombre ni tu contacto) y lo que escribes en el chat. "
    "No escribas datos personales en el chat.",
    "<b>El asistente no da recomendaciones.</b> Solo explica los datos. Además de las instrucciones, la página revisa cada respuesta: si "
    "trae una recomendación o una cifra que no está en los datos, la cambia por un texto automático.",
    "Referentes: Ley 1581 de 2012 (protección de datos personales) y Circular Externa 002 de 2024 de la Superintendencia de Industria "
    "y Comercio (tratamiento de datos personales en sistemas de inteligencia artificial).",
]
MET_PERSONA = ("Las decisiones sobre tu vida laboral las tomas tú. Esta página es una ayuda para entender los datos, no un sistema "
               "que decide por ti (Ley 2466 de 2025, art. 30, supervisión humana de sistemas automatizados).")
MET_ODS = [
    "El <b>Objetivo de Desarrollo Sostenible 8</b> busca promover el trabajo decente para todas las personas. Las 6 garantías "
    "son una forma concreta de mirar qué tan decente es un empleo: protección en la vejez, en la salud y ante accidentes, descanso "
    "pagado, ahorro para el desempleo y acceso a la caja de compensación.",
    "La página muestra dónde y para quiénes faltan esas garantías (territorio, sector, edad, zona) y deja ver qué condiciones se "
    "asocian con un trabajo formal pleno.",
    "No mide el indicador oficial de informalidad ni su meta nacional: ver «¿Por qué no coincide con la cifra oficial del DANE?».",
]
MET_FUENTES = [
    "DANE. Gran Encuesta Integrada de Hogares (GEIH), 2023–2025. Microdatos.",
    "DANE. Mercado laboral de la juventud, octubre–diciembre de 2025, tabla 5.",
    "Banco de la República. Documento de Trabajo sobre Economía Regional y Urbana (DTSER) 332, p. 2–3.",
    "Congreso de Colombia. Ley 1581 de 2012, protección de datos personales.",
    "Superintendencia de Industria y Comercio. Circular Externa 002 de 2024.",
    "Congreso de Colombia. Ley 2466 de 2025, art. 30.",
    "Ke, G. et al. (2017). LightGBM. · Lundberg, S. y Lee, S.-I. (2017). SHAP.",
]
