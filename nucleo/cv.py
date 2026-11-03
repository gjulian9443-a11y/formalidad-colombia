"""Hoja de vida: lectura en memoria, anonimización y extracción de los datos del simulador.

Política (Ley 1581 de 2012, Circular SIC 002 de 2024):
- El archivo se lee en memoria (bytes de st.file_uploader); nunca se escribe en disco ni se guarda.
- Primero se extrae con reglas locales (sin IA). Solo para los campos que falten se envían a la IA
  fragmentos recortados (estudios y experiencia, máx. 1.500 caracteres) sin nombre, documento, correo,
  teléfono ni dirección. Nunca se envía la hoja de vida completa.
- Solo PDF y Word: leer una imagen exigiría enviar la hoja de vida completa a la IA.
Las listas de palabras clave vienen de la app del compañero (Trabajo_grado_USA-main/app.py)."""
from __future__ import annotations

import io
import json
import re
import unicodedata
from datetime import date

from nucleo import ia as IA
from nucleo import modelo as M
from nucleo import textos as T

MESES_ES = {m: i + 1 for i, m in enumerate(["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"])}
CIUDADES = {
    "Bogotá D.C.": "bogota|santa fe de bogota", "Cundinamarca": "soacha|chia|zipaquira|cajica|facatativa|fusagasuga|mosquera|funza|madrid cundinamarca|la calera|sopo|cundinamarca",
    "Antioquia": "medellin|envigado|bello|itagui|sabaneta|rionegro|apartado|antioquia|la estrella", "Valle del Cauca": "cali|palmira|buenaventura|tulua|yumbo|jamundi|cartago|valle del cauca",
    "Atlántico": "barranquilla|soledad|malambo|puerto colombia|atlantico", "Bolívar": "cartagena|magangue|bolivar", "Santander": "bucaramanga|floridablanca|giron|piedecuesta|barrancabermeja|santander",
    "Norte de Santander": "cucuta|pamplona|norte de santander|villa del rosario", "Risaralda": "pereira|dosquebradas|risaralda", "Caldas": "manizales|caldas",
    "Quindío": "armenia|calarca|quindio", "Tolima": "ibague|espinal|tolima", "Huila": "neiva|pitalito|huila", "Meta": "villavicencio|acacias|meta",
    "Nariño": "pasto|ipiales|tumaco|narino", "Cauca": "popayan|santander de quilichao|cauca", "Córdoba": "monteria|lorica|cordoba", "Magdalena": "santa marta|cienaga|magdalena",
    "Cesar": "valledupar|aguachica|cesar", "Sucre": "sincelejo|sucre", "Boyacá": "tunja|duitama|sogamoso|chiquinquira|boyaca", "La Guajira": "riohacha|maicao|uribia|la guajira",
    "Chocó": "quibdo|choco", "Caquetá": "florencia|caqueta", "Casanare": "yopal|casanare", "Arauca": "arauca|saravena", "Putumayo": "mocoa|puerto asis|putumayo",
    "Amazonas": "leticia|amazonas", "Guaviare": "san jose del guaviare|guaviare", "Vaupés": "mitu|vaupes", "Vichada": "puerto carreno|vichada", "Guainía": "inirida|guainia",
    "San Andrés": "san andres|providencia"}
AREAS_PALABRAS = [   # orden = prioridad
    ("06", r"sistemas|software|informatica|computaci|telematica|tecnologias? de la informacion|desarrollo de software|telecomunicac|ciberseguridad|ciencia de datos|data science|analitica"),
    ("09", r"medicin|enfermeri|odontolog|salud|fisioterapia|terapia|nutricion|farmacia|bacteriolog|psiquiatr|optometr"),
    ("08", r"agronom|agropecuari|veterinari|zootecn|forestal|pesquer|agroindustri"),
    ("01", r"licenciatur|educacion|pedagog|docencia|normal superior"),
    ("07", r"ingenieria|arquitectura|industrial|civil|mecanic|electric|electronic|construccion|produccion|ambiental|petroleos|minas|geolog"),
    ("03", r"psicolog|sociolog|comunicacion|periodismo|trabajo social|ciencias politicas|antropolog|ciencias sociales|relaciones internacionales|bibliotecolog"),
    ("05", r"matematic|estadistic|fisica|biologia|quimica|ciencias naturales|ciencias exactas"),
    ("04", r"administraci|empresas|negocios|derecho|abogad|contadur|contable|finanzas|economia|mercadeo|marketing|comercio internacional|gestion|gerencia|recursos humanos|talento humano|seguros|banca"),
    ("02", r"arte|diseno|musica|humanidades|literatura|filosofia|historia|idiomas|lenguas"),
    ("10", r"turismo|hoteler|gastronom|cocina|seguridad|deporte|servicios|transporte|peluquer|estetica")]
OFICIO_PALABRAS = [   # (grupo, patrón); gana la coincidencia más temprana en la zona de experiencia
    ("DIRECTORES Y GERENTES", r"gerente|director[a]?\b|jefe de area|coordinador[a]? general|vicepresident|president[ea]|subgerente"),
    ("FUERZAS MILITARES", r"soldado|militar|ejercito|armada nacional|fuerza aerea"),
    ("PROFESIONALES, CIENTÍFICOS E INTELECTUALES", r"ingenier[oa]|medic[oa]\b|abogad[oa]|docente|profesor[a]?|contador[a]?|psicolog[oa]|arquitect[oa]|desarrollador[a]?|programador[a]?|cientific[oa]|economista|consultor[a]?|investigador[a]?|disenador[a]?|analista (de datos|de sistemas|senior|financier[oa]|de negocios)|administrador[a]? de empresas|enfermer[oa] jefe|especialista|data scientist|abogad"),
    ("TÉCNICOS Y PROFESIONALES DEL NIVEL MEDIO", r"tecnico|tecnologo|analista|supervisor[a]?|asistente tecnico|inspector[a]?|programador junior"),
    ("PERSONAL DE APOYO ADMINISTRATIVO", r"auxiliar (administrativ|contable|de nomina|de oficina)|asistente|secretari[oa]|recepcionist|digitador|oficinista|archivista|auxiliar"),
    ("TRABAJADORES DE LOS SERVICIOS Y VENDEDORES DE COMERCIOS Y MERCADOS", r"vendedor[a]?|asesor[a]? (comercial|de servicio|de ventas)|cajer[oa]|mesero|cocinero|barista|peluquer|vigilante|guarda de seguridad|promotor[a]?|ejecutiv[oa] (comercial|de ventas|de cuenta)|call center|agente de servicio"),
    ("AGRICULTORES Y TRABAJADORES CALIFICADOS AGROPECUARIOS, FORESTALES Y PESQUEROS", r"agricultor|ganadero|campesino|pescador|jornalero|operario agricola"),
    ("OFICIALES, OPERARIOS, ARTESANOS Y OFICIOS RELACIONADOS", r"albanil|electricista|soldador|mecanico|carpintero|plomero|pintor[a]?|maestro de obra|ebanista|modista|confeccionista"),
    ("OPERADORES DE INSTALACIONES Y MÁQUINAS Y ENSAMBLADORES", r"operador[a]? de|conductor|operario de (maquina|produccion|planta)|ensamblador|montacarga|chofer"),
    ("OCUPACIONES ELEMENTALES", r"servicios generales|mensajer[oa]|aseadora|aseo|ayudante|recolector|obrero|bodeguero|empacador|domiciliario|auxiliar de bodega")]
SECTOR_PALABRAS = [   # (letra, patrón); gana la coincidencia más temprana en la zona de experiencia
    ("J", r"software|tecnologia|telecomunicaciones|informacion y comunicaciones|\bti\b|sistemas de informacion|internet|digital|saas|datos"),
    ("K", r"banco|bancari|financier[oa]|seguros|fiduciaria|credito|fintech"),
    ("P", r"colegio|universidad|institucion educativa|educacion|escuela|\bsena\b|academia"),
    ("Q", r"hospital|clinica|salud|\beps\b|\bips\b|farmaceutic|laboratorio clinico"),
    ("F", r"construccion|constructora|obra civil|infraestructura"),
    ("G", r"comercio|retail|supermercado|tienda|almacen|distribuidora|comercializadora|concesionario"),
    ("C", r"manufactura|industria|fabrica|planta de|alimentos y bebidas|textil|confecciones"),
    ("I", r"restaurante|hotel|alojamiento|turismo|gastronom|comidas"),
    ("H", r"transporte|logistica|almacenamiento|mensajeria|courier|aerolinea|carga"),
    ("M", r"consultoria|asesoria|juridic|legal|contable|auditoria|publicidad|investigacion de mercados"),
    ("N", r"outsourcing|temporal|servicios administrativos|seguridad privada|agencia de empleo|call center|contact center"),
    ("O", r"gobierno|alcaldia|gobernacion|ministerio|entidad publica|secretaria de|\bdane\b|contraloria|fiscalia|ejercito|policia"),
    ("B", r"mineria|petroleo|carbon|cantera|hidrocarburos|\boil\b"),
    ("D", r"energia|electricidad|electrificadora"),
    ("E", r"acueducto|residuos|saneamiento|reciclaje"),
    ("A", r"agricultura|agricola|ganaderia|pesca|agroindustria|cultivo|flores|cafe"),
    ("L", r"inmobiliari|bienes raices"),
    ("R", r"entretenimiento|cultura|recreacion|medios de comunicacion|audiovisual|musica"),
    ("S", r"peluquer|lavander|reparacion|asociacion|iglesia|fundacion|\bong\b"),
    ("T", r"empleada del servicio|hogares|servicio domestico")]



def _norm(t: str) -> str:
    return unicodedata.normalize("NFKD", str(t)).encode("ascii", "ignore").decode().lower()


# ---------------------------------------------------------------------------
# Lectura en memoria
# ---------------------------------------------------------------------------
def leer(nombre: str, datos: bytes) -> str:
    """Texto de un PDF o Word. '' si no se puede leer (p. ej. un PDF escaneado)."""
    nombre = nombre.lower()
    try:
        if nombre.endswith(".pdf"):
            texto = ""
            try:
                from pypdf import PdfReader
                texto = "\n".join((pg.extract_text() or "") for pg in PdfReader(io.BytesIO(datos)).pages)
            except Exception:
                pass
            if len(texto.strip()) < 80:
                try:
                    import pymupdf as fitz
                except ImportError:
                    import fitz
                texto = "\n".join(p.get_text() for p in fitz.open(stream=datos, filetype="pdf"))
            return texto
        if nombre.endswith(".docx"):
            from docx import Document
            doc = Document(io.BytesIO(datos))
            partes = [p.text for p in doc.paragraphs]
            for t in doc.tables:
                for fila in t.rows:
                    partes.append(" | ".join(c.text for c in fila.cells))
            return "\n".join(partes)
    except Exception:
        return ""
    return ""


# ---------------------------------------------------------------------------
# Anonimización (antes de cualquier envío)
# ---------------------------------------------------------------------------
def anonimizar(texto: str) -> str:
    lineas = [l for l in texto.splitlines() if l.strip()]
    if lineas:
        lineas = lineas[1:]                                   # la primera línea suele ser el nombre
    out = []
    for l in lineas:
        n = _norm(l)
        if re.search(r"nombre|c\.?c\.?\b|cedula|documento|identificacion|direccion|calle|carrera|\bcra\b|\bcl\b|#|barrio|"
                     r"correo|e-?mail|telefono|celular|movil|whatsapp|linkedin|github|referencias? (personal|familiar|laboral)", n):
            continue
        l = re.sub(r"\S+@\S+", "[correo]", l)
        l = re.sub(r"https?://\S+|www\.\S+", "[enlace]", l)
        l = re.sub(r"\+?\d[\d\s().-]{6,}\d", "[número]", l)
        out.append(l)
    return "\n".join(out)


def fragmentos(texto: str, limite: int = 1500) -> str:
    """Solo las secciones de estudios y experiencia (recortadas), ya anonimizadas."""
    a = anonimizar(texto)
    n = _norm(a)
    partes, fin_ant = [], -1
    for pat in (r"formacion|educacion|estudios|academic", r"experiencia|historial laboral|trayectoria|cargo"):
        m = re.search(pat, n)
        if m and m.start() >= fin_ant:
            partes.append(a[m.start(): m.start() + limite // 2])
            fin_ant = m.start() + limite // 2
    if not partes:
        partes = [a[: limite]]
    return "\n...\n".join(partes)[:limite]


# ---------------------------------------------------------------------------
# Extracción
# ---------------------------------------------------------------------------
def _primer_match(patrones, texto):
    mejor = None
    for clave, pat in patrones:
        m = re.search(pat, texto)
        if m and (mejor is None or m.start() < mejor[1]):
            mejor = (clave, m.start())
    return mejor


NIVELES_PATRONES = [
    ("Doctorado", r"doctorad|\bphd\b|ph\.d"), ("Maestría", r"maestri|magister|\bmaster\b|\bmba\b|\bmsc\b"),
    ("Especialización", r"especializacion"),
    ("Universitaria", r"universidad|pregrado|licenciatur|profesional en|ingenieria (de|en|industrial|civil|mecanica|electrica|electronica|quimica|ambiental)|contaduria|derecho"),
    ("Tecnológica", r"tecnologo|tecnologia en|programa tecnologico"),
    ("Técnica profesional", r"tecnico profesional|tecnica profesional|tecnico en|tecnica laboral|tecnico laboral"),
    ("Media técnica", r"bachiller tecnico|media tecnica"), ("Media académica", r"bachiller|bachillerato|educacion media"),
    ("Básica secundaria", r"secundaria"), ("Básica primaria", r"primaria")]


def extraer_local(texto: str) -> dict:
    """Reglas y palabras clave (sin IA). Solo lo que se identifica con razonable seguridad."""
    t = _norm(texto)
    lineas = [l.strip() for l in t.splitlines() if l.strip()]
    d: dict = {}
    hoy = date.today()
    m = re.search(r"edad\s*[:\-]?\s*(\d{2})\b", t) or next(re.finditer(r"\b(\d{2})\s*anos\b(?!\s*(de|en)\b)", t[:2500]), None)
    if m and 15 <= int(m.group(1)) <= 85:
        d["edad"] = int(m.group(1))
    else:
        nac = re.search(r"(?:nacimiento|nacid[oa]|f\.?\s*nac)[^0-9a-z]{0,25}(\d{1,2})\s*(?:[/\-.]|de\s+)\s*(\d{1,2}|[a-z]+)\s*(?:[/\-.]|de\s+)\s*(\d{4})", t)
        if nac:
            dia, mes, anio = int(nac.group(1)), nac.group(2), int(nac.group(3))
            mes = int(mes) if mes.isdigit() else MESES_ES.get(mes, 6)
            edad = hoy.year - anio - ((hoy.month, hoy.day) < (mes, dia))
            if 15 <= edad <= 85:
                d["edad"] = edad
    m = re.search(r"(?:sexo|genero)\s*[:\-]?\s*(femenino|masculino|mujer|hombre)\b", t)
    if m:
        d["sexo"] = "Femenino" if m.group(1) in ("femenino", "mujer") else "Masculino"
    m = re.search(r"estado civil\s*[:\-]?\s*(soltero|soltera|casad[oa]|divorciad[oa]|separad[oa]|viud[oa]|union libre)", t)
    if m:
        g = m.group(1)
        d["estado_civil"] = ("Soltero(a)" if g.startswith("solter") else "Casado(a)" if g.startswith("casad")
                             else "Viudo(a)" if g.startswith("viud") else "Unión libre >= 2 años" if g.startswith("union")
                             else "Separado(a) / divorciado(a)")
    niveles = M.opciones("nivel_educativo")
    enc = [(n, re.search(p, t)) for n, p in NIVELES_PATRONES]
    enc = [(n, mt) for n, mt in enc if mt and n in niveles]
    if enc:
        nivel, mt = enc[0]
        d["nivel_educativo"] = nivel
        d["sabe_leer_escribir"] = "Sí"
        ini = t.rfind("\n", 0, mt.start()) + 1
        fin = t.find("\n", mt.end())
        zona_titulo = t[max(0, ini - 120): (fin if fin != -1 else len(t)) + 160]
        en_curso = re.search(r"cursando|en curso|actualmente|actualidad|presente|sin graduar|no finaliz|trunc", zona_titulo)
        d["asiste_institucion_educ"] = "Sí" if re.search(r"cursando|actualmente estudi|actualmente curso|estudiante de|semestre", t) else "No"
        if M.necesita_area(nivel):
            if en_curso and nivel in ("Técnica profesional", "Tecnológica", "Universitaria"):
                d["area_titulo_campo_amplio"] = T.SIN_TITULO
            else:
                r = _primer_match(AREAS_PALABRAS, zona_titulo)
                if r:
                    d["area_titulo_campo_amplio"] = next(a for a in M.opciones("area_titulo_campo_amplio") if a.startswith(r[0]))
    candidatas = [l for l in lineas if re.search(r"ciudad|residencia|ubicacion|domicilio|vive|reside", l)] + lineas[:25]
    for linea in candidatas:
        dep = next((dep for dep, pats in CIUDADES.items() if re.search(r"\b(" + pats + r")\b", linea)), None)
        if dep:
            d["departamento"] = dep
            d["zona"] = "Resto" if re.search(r"vereda|corregimiento|\bfinca\b|zona rural|rural", linea) else "Cabecera"
            break
    exp = re.search(r"experiencia (laboral|profesional)|historial laboral|trayectoria", t)
    zona = t[exp.end(): exp.end() + 900] if exp else t[:1800]
    of = _primer_match(OFICIO_PALABRAS, zona)
    if of and of[0] in M.opciones("oficio_gran_grupo"):
        d["oficio_gran_grupo"] = of[0]
    sc = _primer_match(SECTOR_PALABRAS, zona)
    if sc and d.get("oficio_gran_grupo") != "FUERZAS MILITARES":
        sector = next((s for s in M.opciones("sector_economico_seccion") if s.startswith(sc[0] + " -")), None)
        if sector:
            d["sector_economico_seccion"] = sector
    if re.search(r"teletrabajo|trabajo remoto|home office|desde casa|trabajo en casa", t):
        d["lugar_trabajo"] = "En vivienda propia"
        d["minutos_desplazamiento"] = 0
    return d


CAMPOS_IA = ["nivel_educativo", "area_titulo_campo_amplio", "sector_economico_seccion", "oficio_gran_grupo", "asiste_institucion_educ"]


def extraer_ia(texto: str, faltan: list[str]) -> dict:
    """Completa con la IA solo los campos de CAMPOS_IA que falten, enviando fragmentos anonimizados."""
    pedir = [c for c in CAMPOS_IA if c in faltan]
    if not pedir or not IA.configurada():
        return {}
    opciones = {c: M.opciones(c) for c in pedir}
    instr = ("Eres un extractor de datos. Te doy fragmentos anónimos de una hoja de vida colombiana (estudios y experiencia). "
             "Devuelve SOLO un objeto JSON con las claves que puedas deducir con seguridad; omite las demás (no inventes). "
             "Cada valor debe ser EXACTAMENTE una de estas opciones: " + json.dumps(opciones, ensure_ascii=False) +
             ". Para oficio y sector usa el cargo y la empresa más recientes. 'nivel_educativo' es el nivel más alto terminado.")
    texto_ia, _ = IA._pedir([{"role": "system", "content": instr}, {"role": "user", "content": fragmentos(texto)}], max_salida=400, temperatura=0)
    try:
        datos = json.loads(texto_ia[texto_ia.index("{"): texto_ia.rindex("}") + 1])
    except Exception:
        return {}
    return {c: v for c, v in datos.items() if c in opciones and v in opciones[c]}


def extraer(texto: str) -> dict:
    """Datos válidos para el simulador, extraídos de la hoja de vida (local + IA para lo que falte)."""
    d = extraer_local(texto)
    d.update({k: v for k, v in extraer_ia(texto, [c for c in CAMPOS_IA if c not in d]).items() if k not in d})
    if d.get("nivel_educativo") and not M.necesita_area(d["nivel_educativo"]):
        d["area_titulo_campo_amplio"] = T.SIN_TITULO
    validos = {}
    for c, v in d.items():
        if c in ("edad", "minutos_desplazamiento"):
            validos[c] = int(v)
        elif v in M.opciones(c) or (c == "area_titulo_campo_amplio" and v == T.SIN_TITULO):
            validos[c] = v
    return validos
