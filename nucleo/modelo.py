"""Envuelve nucleo/simulador.py (el nuestro: copia sin cambios de Codigo/simulador.py, con los modelos de
Modelos R/simulador_export_sin_contrato del 31 oct). Carga en caché, opciones con
textos para la persona, validación (completa y parcial), predicción con SHAP y referencias 2025."""
from __future__ import annotations

import streamlit as st

from nucleo import datos as D
from nucleo import simulador as S
from nucleo import textos as T

DIR_EXPORT = D.RAIZ / "simulador_export"
DEPTOS_MENOS_PRECISOS = {"Guaviare", "Cauca", "Nariño", "Sucre"}


@st.cache_resource(show_spinner=False)
def sim() -> S.Simulador:
    return S.Simulador(DIR_EXPORT)


def variables() -> list[str]:
    """Las 14 variables en el orden de las preguntas v2 (textos.SIM_PREGUNTAS)."""
    vf = sim().vars_form
    return [v for v in T.SIM_PREGUNTAS if v in vf] + [v for v in vf if v not in T.SIM_PREGUNTAS]


def es_numerica(var: str) -> bool:
    return var in sim().num_vars


# ---------------------------------------------------------------------------
# Opciones y textos
# ---------------------------------------------------------------------------
def opciones(var: str) -> list[str]:
    ops = [o for o in sim().opciones(var) if o not in T.OPCIONES_OCULTAS.get(var, [])]
    if var == "nivel_educativo":
        ops = [n for n in T.NIVEL_ORDEN if n in ops] + [n for n in ops if n not in T.NIVEL_ORDEN]
    if var == "area_titulo_campo_amplio" and T.SIN_TITULO in ops:
        ops = [o for o in ops if o != T.SIN_TITULO] + [T.SIN_TITULO]
    if var == "sector_economico_seccion":
        ops = sorted(ops, key=lambda o: texto_opcion(var, o))
    return ops


def texto_opcion(var: str, valor) -> str:
    """Texto que ve la persona para una opción del modelo."""
    if valor is None:
        return "—"
    if var == "edad":
        return f"{int(float(valor))} años"
    if var == "minutos_desplazamiento":
        return minutos_texto(valor)
    v = str(valor)
    if var in T.OPCION_TEXTO and v in T.OPCION_TEXTO[var]:
        return T.OPCION_TEXTO[var][v]
    if var == "sector_economico_seccion":
        return T.SECTOR_OPCION.get(v.split(" - ")[0], v)
    if var == "area_titulo_campo_amplio" and v[:2].isdigit():
        t = v[3:].lower()
        t = t.replace("(tic)", "(TIC)")
        return t[:1].upper() + t[1:]
    return v


def minutos_rango(valor) -> int:
    """Posición en T.MINUTOS_OPCIONES del rango que contiene esos minutos."""
    m = int(round(float(valor)))
    return next((i for i, (_, _, lo, hi) in enumerate(T.MINUTOS_OPCIONES) if lo <= m <= hi), len(T.MINUTOS_OPCIONES) - 1)


def minutos_texto(valor) -> str:
    return T.MINUTOS_OPCIONES[minutos_rango(valor)][1]


def _minuscula(t: str) -> str:
    return t[:1].lower() + t[1:] if t[:2] != t[:2].upper() else t


def frase_factor(var: str, valor) -> str:
    """Frase sencilla para explicar una característica: «trabajar en Bogotá D.C.», «tener 24 años»."""
    if var == "minutos_desplazamiento":
        if int(round(float(valor))) == 0:
            return T.FRASE_MINUTOS_0
        return T.FRASE_MINUTOS.format(v=_minuscula(minutos_texto(valor)))
    if var == "edad":
        return T.FRASE_FACTOR["edad"].format(v=int(float(valor)))
    v = str(valor)
    if v in T.FRASE_VALOR.get(var, {}):
        return T.FRASE_VALOR[var][v]
    if var == "sector_economico_seccion":
        return T.FRASE_FACTOR[var].format(v=T.SECTOR_FRASE.get(v.split(" - ")[0], _minuscula(texto_opcion(var, valor))))
    texto = texto_opcion(var, valor)
    if var != "departamento":
        texto = _minuscula(texto)
    plantilla = T.FRASE_FACTOR.get(var, T.SIM_ETIQUETA.get(var, var).lower() + ": {v}")
    return plantilla.format(v=texto)


def frase_cambio(var: str, valor) -> str:
    """«el trabajo fuera en Antioquia», «tuvieras una maestría», para «Si …» en el ¿Y si…?"""
    f = frase_factor(var, valor)
    for ini, si in T.SI_TRABAJO:
        if f.startswith(ini):
            return si + f[len(ini):]
    verbo, _, resto = f.partition(" ")
    if verbo in T.CONJUGAR_SI:
        if verbo == "no":
            v2, _, r2 = resto.partition(" ")
            return f"no {T.CONJUGAR_SI.get(v2, v2)} {r2}".strip()
        return f"{T.CONJUGAR_SI[verbo]} {resto}".strip()
    return f


def necesita_area(nivel: str | None) -> bool:
    return nivel in T.NIVELES_CON_TITULO


def preguntas_activas(resp: dict) -> list[str]:
    """Las 14 variables, sin el área del título si el nivel no lo pide."""
    return [v for v in variables() if v != "area_titulo_campo_amplio" or necesita_area(resp.get("nivel_educativo"))]


def ajustar(resp: dict) -> dict:
    """Si el nivel no lleva título, el área se fija en 'Sin título'."""
    r = dict(resp)
    if r.get("nivel_educativo") and not necesita_area(r["nivel_educativo"]):
        r["area_titulo_campo_amplio"] = T.SIN_TITULO
    return r


def completo(resp: dict) -> bool:
    return all(resp.get(v) not in (None, "") for v in variables())


# ---------------------------------------------------------------------------
# Validación
# ---------------------------------------------------------------------------
class _Parcial:
    """Vista del simulador que valida solo las variables ya respondidas."""

    def __init__(self, s: S.Simulador, vars_: list[str]):
        self._s, self._v = s, vars_

    def __getattr__(self, k):
        return getattr(self._s, k)

    def _vars_modulo(self, modulo):
        return self._v


def validar(resp: dict, parcial: bool = False) -> dict:
    s = sim()
    if parcial:
        vars_ = [v for v in s.vars_form if resp.get(v) not in (None, "")]
        return S.Simulador.validar_respuestas(_Parcial(s, vars_), resp)
    return s.validar_respuestas(resp)


def variables_de(item: dict) -> list[str]:
    """Variables que toca un error o aviso (E2/A2 comparan la edad con el nivel de estudios)."""
    if item.get("regla") in ("E2", "A2"):
        return ["edad", "nivel_educativo"]
    return str(item.get("variable", "")).split("+")


def mensaje(item: dict, resp: dict) -> str:
    r, cfg = item["regla"], sim().val
    vs = variables_de(item)
    if r == "E0":
        return T.VAL["E0"].format(var=T.SIM_ETIQUETA.get(vs[0], vs[0]).lower())
    if r == "E1":
        return T.VAL["E1"].format(min=int(cfg["edad"]["min"]), max=int(cfg["edad"]["max"]))
    if r == "E4":
        lm = cfg["minutos_desplazamiento"]
        return T.VAL["E4"].format(min=int(lm["min"]), max=int(lm["max"]))
    if r == "A4":
        return T.VAL["A4"].format(p99=int(cfg["minutos_desplazamiento"]["p99"]))
    if r in ("E2", "A2"):
        return T.VAL[r].format(nivel=texto_opcion("nivel_educativo", resp.get("nivel_educativo")).lower(),
                               edad=int(float(resp.get("edad", 0))))
    if r in ("E3", "A3") and len(vs) == 2:
        return T.VAL[r].format(a=texto_opcion(vs[0], resp.get(vs[0])), b=texto_opcion(vs[1], resp.get(vs[1])))
    if r == "A5":
        return T.VAL["A5"].format(op=texto_opcion(vs[0], resp.get(vs[0])))
    return item.get("mensaje", "")


# ---------------------------------------------------------------------------
# Predicción
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner=False, max_entries=500)
def _predecir(clave: tuple) -> dict:
    resp = dict(clave)
    s = sim()
    return {"formalidad": s.predecir_formalidad(resp, validar=False, n_factores=4),
            "ingreso": s.predecir_ingreso(resp, validar=False, n_factores=4)}


def predecir(resp: dict) -> dict:
    """{'formalidad': {...}, 'ingreso': {...}} con los resultados de simulador.py."""
    return _predecir(tuple(sorted((k, resp[k]) for k in variables())))


def referencia(depto: str) -> dict | None:
    """Promedio real 2025 del departamento (formal pleno y mediana de ingreso)."""
    ref = D.referencias()["por_departamento"].get(depto)
    if not ref or not D.visible(ref):
        return None
    return ref


def menos_preciso(resp: dict) -> bool:
    edad = float(resp.get("edad", 30))
    return edad <= 17 or edad >= 61 or resp.get("departamento") in DEPTOS_MENOS_PRECISOS
