"""Herramienta `consultar_datos` del asistente (function calling compatible con OpenAI).

Le permite al chat responder preguntas como «¿qué oficio paga más en Bogotá?» o «¿cuánto gana un profesional
en Antioquia?» con cifras ponderadas reales de la base reducida (nucleo/explorar.py). Reglas:
- Ingresos: solo 2025, en pesos de 2025 (aunque se filtre por otros años, el ingreso siempre es de 2025).
- Grupos con < 30 casos no se dan; de 30 a 99 casos van con aviso ("pocos casos").
- La GEIH solo trae 10 grandes grupos de oficio, no cargos específicos: «el mayor ingreso» se responde con el
  ingreso del 10 % que más gana (p90), nunca con el máximo de una persona."""
from __future__ import annotations

from nucleo import datos as D
from nucleo import explorar as X
from nucleo import textos as T

# Nombre que usa la IA → columna de la base
GRUPOS = {
    "departamento": "departamento", "oficio": "oficio_gran_grupo", "sector": "sector_codigo",
    "nivel_educativo": "nivel_educativo_agrupado", "sexo": "sexo", "edad": "tramo_edad", "zona": "zona", "anio": "anio",
}
FILTROS = {
    "anio": "anio", "departamento": "departamento", "sexo": "sexo", "nivel_educativo": "nivel_educativo_agrupado",
    "oficio": "oficio_gran_grupo", "sector": "sector_codigo", "zona": "zona",
}
MAX_GRUPOS = 12


def _oficios() -> dict[str, str]:
    """Nombre corto («Profesionales») → valor en la base."""
    return {v: k for k, v in T.EXP_ETIQUETAS["oficio_gran_grupo"].items()}


def _sectores() -> dict[str, str]:
    return {nombre: cod for cod, nombre in T.SECTOR_CORTO.items()}


def _a_valor(filtro: str, texto) -> str | int | None:
    """Texto que manda la IA → valor de la base (o None si no existe)."""
    t = str(texto).strip()
    if filtro == "anio":
        try:
            return int(t)
        except ValueError:
            return None
    if filtro == "oficio":
        return _oficios().get(t, t if t in T.EXP_ETIQUETAS["oficio_gran_grupo"] else None)
    if filtro == "sector":
        return _sectores().get(t, t if t in T.SECTOR_CORTO else None)
    if filtro == "sexo":
        return {"Mujeres": "Femenino", "Hombres": "Masculino"}.get(t, t)
    if filtro == "zona":
        return {"Zona rural": "Resto"}.get(t, t)
    return t


def esquema() -> dict:
    """Definición de la herramienta para la API (con las opciones válidas)."""
    deps = X.opciones_filtro("departamento")
    niveles = X.opciones_filtro("nivel_educativo_agrupado")
    oficios = list(_oficios())
    sectores = list(_sectores())
    lista = lambda xs: {"type": "array", "items": {"type": "string", "enum": xs}}
    return {
        "type": "function",
        "function": {
            "name": "consultar_datos",
            "description": (
                "Consulta la encuesta GEIH 2023–2025 (empleados) y devuelve, por grupo: % formal pleno, ingreso típico "
                "(mediana) de 2025, ingreso típico formal y no formal, el ingreso desde el cual está el 10 % que más gana "
                "(p90) y el 10 % que menos gana (p10), y los casos de la encuesta. Úsala para preguntas de ingresos o "
                "formalidad por oficio, departamento, sector, nivel educativo, sexo, edad, zona o año, y para «quién gana "
                "más». Oficios (los 10 grandes grupos del DANE; no hay cargos específicos): Profesionales = ingenieros, "
                "médicos, docentes, abogados, contadores, analistas; Técnicos y tecnólogos = técnicos, tecnólogos, auxiliares "
                "de enfermería, programadores técnicos; Dirección o gerencia = gerentes y directores; Apoyo administrativo = "
                "secretarias, recepción, cajeros, auxiliares de oficina; Servicios y ventas = vendedores, meseros, "
                "cocineros, peluqueros, vigilantes; Operarios y artesanos = construcción, mecánicos, electricistas, "
                "costureras; Operadores de máquinas = conductores, operarios de máquinas, ensambladores; Oficios básicos "
                "= aseo, carga, mensajería, ayudantes; Agricultura y pesca; Fuerzas militares."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "agrupar_por": {"type": "string", "enum": list(GRUPOS) + ["ninguno"],
                                    "description": "Variable para comparar grupos; 'ninguno' da una sola cifra para los filtros."},
                    "ordenar_por": {"type": "string", "enum": ["ingreso", "formalidad"],
                                    "description": "Cómo ordenar los grupos (de mayor a menor)."},
                    "orden": {"type": "string", "enum": ["mayor_primero", "menor_primero"]},
                    "filtros": {
                        "type": "object",
                        "properties": {
                            "anio": {"type": "array", "items": {"type": "integer", "enum": [2023, 2024, 2025]},
                                     "description": "Solo cambia el % formal; el ingreso siempre es de 2025."},
                            "departamento": lista(deps), "nivel_educativo": lista(niveles), "oficio": lista(oficios),
                            "sector": lista(sectores), "sexo": lista(["Mujeres", "Hombres"]),
                            "zona": lista(["Cabecera", "Zona rural"]),
                        },
                        "additionalProperties": False,
                    },
                },
                "required": ["agrupar_por"],
                "additionalProperties": False,
            },
        },
    }


def _redondear(x, paso=-3):
    return None if x is None else round(float(x), paso)


def _ingresos(r: dict) -> dict:
    """Ingresos de 2025 con la regla de muestra pequeña aplicada a cada cifra."""
    out = {}
    for clave, sub in (("todos", r["todos"]), ("formal", r["formal"]), ("no_formal", r["no_formal"])):
        estado = D.estado_muestra(sub["n"])
        if estado == "oculto" or sub["mediana"] is None:
            out[clave] = None
            continue
        out[clave] = {"mediana": _redondear(sub["mediana"]), "pocos_casos": estado == "pocos"}
        if clave == "todos":
            out[clave].update(p10=_redondear(sub["p10"]), p90=_redondear(sub["p90"]))
    return out


def _fila(etiqueta: str, n: int, pct: float | None, ing_n: int, ing: dict) -> dict:
    todos, f, nf = ing.get("todos"), ing.get("formal"), ing.get("no_formal")
    return {
        "grupo": etiqueta, "casos_encuesta": n,
        "muestra": "pocos casos: tomar con cuidado" if D.estado_muestra(n) == "pocos" else "suficiente",
        "pct_formal_pleno": None if pct is None else round(pct, 1),
        "ingreso_tipico_2025": todos["mediana"] if todos else None,
        "ingreso_tipico_formal_2025": f["mediana"] if f else None,
        "ingreso_tipico_no_formal_2025": nf["mediana"] if nf else None,
        "el_10pct_que_mas_gana_recibe_desde": todos["p90"] if todos else None,
        "el_10pct_que_menos_gana_recibe_hasta": todos["p10"] if todos else None,
        "ingreso_con_pocos_casos": bool(todos and todos["pocos_casos"]),
        "casos_con_ingreso_2025": ing_n,
    }


def consultar(args: dict) -> dict:
    """Ejecuta la consulta. Nunca lanza error: si algo no sirve, lo dice en el resultado."""
    agrupar = args.get("agrupar_por") or "ninguno"
    ordenar = args.get("ordenar_por") or "ingreso"
    menor = args.get("orden") == "menor_primero"
    filtros_in = args.get("filtros") or {}
    filtros, aplicados, ignorados = [], {}, []
    for nombre, vals in filtros_in.items():
        if nombre not in FILTROS or not vals:
            continue
        vals = vals if isinstance(vals, list) else [vals]
        conv = [v for v in (_a_valor(nombre, x) for x in vals) if v is not None]
        if not conv:
            ignorados.append(nombre)
            continue
        filtros.append((FILTROS[nombre], tuple(sorted(conv, key=str))))
        aplicados[nombre] = [str(x) for x in vals]
    filtros = tuple(sorted(filtros))
    # El ingreso siempre es de 2025 (pesos de 2025)
    filtros_ing = tuple(sorted([f for f in filtros if f[0] != "anio"] + [("anio", (X.ANIO_INGRESO,))]))

    base = {"filtros_aplicados": aplicados or "ninguno (todo el país)",
            "periodo_formalidad": ", ".join(map(str, sorted(dict(filtros).get("anio", ())))) or "2023–2025",
            "ingresos": "de 2025, en pesos de diciembre de 2025 (mediana = ingreso típico)",
            "salario_minimo_2025": D.SALARIO_MINIMO_2025}
    if ignorados:
        base["filtros_no_reconocidos"] = ignorados

    if agrupar == "ninguno" or agrupar not in GRUPOS:
        r = X.resumen(filtros)
        if D.estado_muestra(r["n"]) == "oculto":
            return {**base, "resultado": f"Muy pocos casos en la encuesta ({r['n']}): no se dan cifras."}
        ri = X.resumen(filtros_ing)
        n_ing = ri["ingresos"]["todos"]["n"]
        return {**base, "resultado": _fila("selección", r["n"], r["pct"], n_ing, _ingresos(ri["ingresos"]))}

    var = GRUPOS[agrupar]
    if var == "sector_codigo":
        filas_f = {f["valor"]: f for f in X._grupos(X._sin_excluido(X.indices(filtros)), var, filtros, con_ingreso=False)}
        filas_i = {f["valor"]: f for f in X._grupos(X._sin_excluido(X.indices(filtros_ing)), var, filtros_ing)}
    else:
        filas_f = {f["valor"]: f for f in X.por_grupo(filtros, var)}
        filas_i = {f["valor"]: f for f in X.por_grupo(filtros_ing, var)} if var != "anio" else {}
    filas, ocultos = [], 0
    for valor, f in filas_f.items():
        if D.estado_muestra(f["n"]) == "oculto":
            ocultos += 1
            continue
        fi = filas_i.get(valor)
        ing = _ingresos(fi["ingresos"]) if fi else {}
        etiqueta = T.SECTOR_CORTO.get(str(valor), str(valor)) if var == "sector_codigo" else X.etiqueta(var, valor)
        filas.append(_fila(etiqueta, f["n"], f["pct_formal_pleno"], fi["n_ingreso"] if fi else 0, ing))
    clave = (lambda f: f["ingreso_tipico_2025"]) if ordenar == "ingreso" else (lambda f: f["pct_formal_pleno"])
    filas.sort(key=lambda f: (clave(f) is None, (1 if menor else -1) * (clave(f) or 0)))
    out = {**base, "agrupado_por": agrupar, "ordenado_por": f"{ordenar}, {'menor' if menor else 'mayor'} primero",
           "grupos": filas[:MAX_GRUPOS]}
    if len(filas) > MAX_GRUPOS:
        out["grupos_no_mostrados"] = len(filas) - MAX_GRUPOS
    if ocultos:
        out["grupos_omitidos_por_menos_de_30_casos"] = ocultos
    if agrupar == "anio":
        out["nota"] = "Por año solo se da el % formal pleno; el ingreso es de 2025."
    return out
