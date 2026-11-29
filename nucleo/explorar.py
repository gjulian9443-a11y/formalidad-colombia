"""Cálculos en vivo de "Explora los datos" sobre base_reducida.parquet.

Todo ponderado con factor_expansion; la regla de muestra pequeña usa casos sin ponderar.
Ingresos: reales (pesos de dic 2025), solo observados; sin filtro de año se usa solo 2025; con filtro de año, los años elegidos.
Para que sea rápido se trabaja con arreglos de numpy (códigos de categoría + bincount), no con groupby."""
from __future__ import annotations

import numpy as np
import pandas as pd
import streamlit as st

from nucleo import datos as D
from nucleo import textos as T

W, Y, ING = "factor_expansion", "empleo_formal_pleno", "ingreso_laboral_real"
SECTOR_EXCLUIDO = "Sin información"
ANIO_INGRESO = 2025
NUMERICAS = ("anio", "mes")


# Solo las columnas que usa Explora; el texto se lee como categoría (diccionario) para ahorrar memoria.
COLUMNAS = [W, Y, ING, "edad", "anio", "mes", "departamento", "sexo", "nivel_educativo_agrupado", "zona", "tramo_edad",
            "estado_civil", "tipo_contrato", "posicion_ocupacional", "lugar_trabajo", "sector_economico_seccion",
            "oficio_gran_grupo", "medio_agrupado"]


def base() -> pd.DataFrame:
    """Lee la base reducida (sin caché: arreglos() guarda lo necesario)."""
    import pyarrow.parquet as pq
    ruta = D.DATOS / "base_reducida.parquet"
    nombres = pq.read_schema(ruta).names
    cols = [c for c in COLUMNAS if c in nombres]
    texto = [c for c in cols if c not in (W, Y, ING, "edad", "anio", "mes")]
    df = pq.read_table(ruta, columns=cols, read_dictionary=texto).to_pandas()
    for c in texto:
        if str(df[c].dtype) != "category":
            df[c] = df[c].astype(str).astype("category")
    # Código del sector (letra) sin convertir 541 mil textos: se mapea sobre las categorías
    sec = df["sector_economico_seccion"]
    cods = [str(c).split(" - ")[0] for c in sec.cat.categories]
    unicos = sorted(set(cods))
    mapa = np.array([unicos.index(c) for c in cods] + [-1])          # -1 = sin dato
    df["sector_codigo"] = pd.Categorical.from_codes(mapa[sec.cat.codes.to_numpy()], categories=unicos)
    return df


@st.cache_resource(show_spinner=False)
def arreglos() -> dict:
    """Columnas como arreglos de numpy; las de texto como (códigos, etiquetas)."""
    df = base()
    a = {"y": df[Y].to_numpy().astype(np.float64), "w": df[W].to_numpy().astype(np.float64),
         "ing": df[ING].to_numpy().astype(np.float64), "edad": df["edad"].to_numpy().astype(np.float32), "cod": {}}
    a["yw"] = a["y"] * a["w"]
    for c in df.columns:
        if c in NUMERICAS:
            vals, inv = np.unique(df[c].to_numpy(), return_inverse=True)
            a["cod"][c] = (inv.astype(np.int32).ravel(), [int(v) for v in vals])
        elif str(df[c].dtype) == "category":
            a["cod"][c] = (df[c].cat.codes.to_numpy().astype(np.int32), [str(x) for x in df[c].cat.categories])
    del df
    return a


def total_registros() -> int:
    return len(arreglos()["w"])


def opciones_filtro(col: str) -> list:
    etiquetas = arreglos()["cod"][col][1]
    if col == "nivel_educativo_agrupado":
        return [n for n in T.EXP_NIVEL_ORDEN if n in etiquetas]
    return sorted(etiquetas) if col not in NUMERICAS else list(etiquetas)


# ---------------------------------------------------------------------------
# Filtrado (filtros = tupla de (columna, (valores…)) ordenada)
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner=False, max_entries=32)
def indices(filtros: tuple) -> np.ndarray:
    a = arreglos()
    m = np.ones(len(a["w"]), dtype=bool)
    for col, vals in filtros:
        codes, etq = a["cod"][col]
        quiero_txt = {str(v) for v in vals}
        quiero = [i for i, e in enumerate(etq) if str(e) in quiero_txt]
        m &= np.isin(codes, quiero)
    return np.flatnonzero(m).astype(np.int64)


def anios_filtro(filtros: tuple) -> list[int]:
    return sorted(int(a) for c, v in filtros if c == "anio" for a in v)


def idx_ingreso(idx: np.ndarray, filtros: tuple) -> np.ndarray:
    """Filas con ingreso observado (los imputados van en NaN) del año de referencia o de los años elegidos."""
    ing = arreglos()["ing"]
    if anios_filtro(filtros):
        return idx[~np.isnan(ing[idx])]
    codes, etq = arreglos()["cod"]["anio"]
    k = etq.index(ANIO_INGRESO) if ANIO_INGRESO in etq else -1
    sel = idx[codes[idx] == k]
    return sel[~np.isnan(ing[sel])]


def nota_ingresos(filtros: tuple) -> str:
    anios = anios_filtro(filtros)
    if not anios or anios == [ANIO_INGRESO]:
        return D.notas()["nota_ingresos"]
    return T.EXP_NOTA_INGRESO_ANIOS.format(anios=", ".join(map(str, anios)))


# ---------------------------------------------------------------------------
# Cálculos ponderados
# ---------------------------------------------------------------------------
def pct_idx(idx: np.ndarray) -> float | None:
    a = arreglos()
    w = a["w"][idx].sum()
    return float(100 * a["yw"][idx].sum() / w) if len(idx) and w > 0 else None


def _pct_q(v: np.ndarray, w: np.ndarray, q: float) -> float:
    """Igual que percentil_ponderado() de preparar_datos.py, con v ya ordenado."""
    cw = np.cumsum(w)
    return float(v[min(int(np.searchsorted(cw, q * cw[-1])), len(v) - 1)])


def percentil(v: np.ndarray, w: np.ndarray, q: float) -> float | None:
    if len(v) == 0:
        return None
    o = np.argsort(v, kind="mergesort")
    return _pct_q(v[o], w[o], q)


def _rango(idx: np.ndarray) -> dict:
    a = arreglos()
    v, w = a["ing"][idx], a["w"][idx]
    if len(v) == 0:
        return {"n": 0, "mediana": None, "p10": None, "p90": None}
    o = np.argsort(v, kind="mergesort")
    v, w = v[o], w[o]
    return {"n": int(len(v)), "mediana": _pct_q(v, w, .5), "p10": _pct_q(v, w, .1), "p90": _pct_q(v, w, .9)}


def ingresos_idx(idx: np.ndarray) -> dict:
    y = arreglos()["y"][idx]
    return {"todos": _rango(idx), "formal": _rango(idx[y == 1]), "no_formal": _rango(idx[y == 0])}


def _rangos_grupo(idx: np.ndarray, codes: np.ndarray, k: int) -> list[dict]:
    """Mediana y p10/p90 por grupo en una sola pasada (orden por grupo e ingreso)."""
    a = arreglos()
    out = [{"n": 0, "mediana": None, "p10": None, "p90": None} for _ in range(k)]
    if len(idx) == 0:
        return out
    c, v, w = codes, a["ing"][idx], a["w"][idx]
    o = np.lexsort((v, c))
    c, v, w = c[o], v[o], w[o]
    ini = np.searchsorted(c, np.arange(k), side="left")
    fin = np.searchsorted(c, np.arange(k), side="right")
    for g in range(k):
        s, e = ini[g], fin[g]
        if e > s:
            out[g] = {"n": int(e - s), "mediana": _pct_q(v[s:e], w[s:e], .5), "p10": _pct_q(v[s:e], w[s:e], .1),
                      "p90": _pct_q(v[s:e], w[s:e], .9)}
    return out


def _n_meses(idx: np.ndarray) -> int:
    a = arreglos()
    if not len(idx):
        return 1
    clave = a["cod"]["anio"][0][idx] * 100 + a["cod"]["mes"][0][idx]
    return max(1, len(np.unique(clave)))


# ---------------------------------------------------------------------------
# Etiquetas y orden
# ---------------------------------------------------------------------------
def etiqueta(var: str, v) -> str:
    s = str(v)
    if var in ("sector_economico_seccion", "sector_codigo"):
        return T.SECTOR_CORTO.get(s.split(" - ")[0], s)
    if var == "mes":
        return T.EXP_MESES[int(v) - 1]
    if var == "medio_agrupado":
        return T.MEDIO_CORTO.get(s, s)
    if var in T.EXP_ETIQUETAS and s in T.EXP_ETIQUETAS[var]:
        return T.EXP_ETIQUETAS[var][s]
    return s


def ordenar(filas: list[dict], var: str, orden: str, campo=lambda f: f["pct_formal_pleno"]) -> list[dict]:
    if orden == T.EXP_ORDEN[2] or var in ("anio", "mes", "tramo_edad", "nivel_educativo_agrupado"):
        if var in ("anio", "mes"):
            return sorted(filas, key=lambda f: int(f["valor"]))
        if var == "nivel_educativo_agrupado":
            return sorted(filas, key=lambda f: T.EXP_NIVEL_ORDEN.index(f["valor"]) if f["valor"] in T.EXP_NIVEL_ORDEN else 99)
        if var == "tramo_edad":
            return sorted(filas, key=lambda f: str(f["valor"]))
        return sorted(filas, key=lambda f: f["etiqueta"])
    signo = -1 if orden == T.EXP_ORDEN[0] else 1
    return sorted(filas, key=lambda f: (campo(f) is None, signo * (campo(f) or 0)))


# ---------------------------------------------------------------------------
# Por grupo
# ---------------------------------------------------------------------------
def _sin_excluido(idx: np.ndarray) -> np.ndarray:
    codes, etq = arreglos()["cod"]["sector_economico_seccion"]
    if SECTOR_EXCLUIDO not in etq:
        return idx
    return idx[codes[idx] != etq.index(SECTOR_EXCLUIDO)]


def _grupos(idx: np.ndarray, var: str, filtros: tuple, con_ingreso: bool = True) -> list[dict]:
    a = arreglos()
    codes_all, etq = a["cod"][var]
    k = len(etq)
    c = codes_all[idx]
    n = np.bincount(c, minlength=k)
    ws = np.bincount(c, weights=a["w"][idx], minlength=k)
    ys = np.bincount(c, weights=a["yw"][idx], minlength=k)
    tot = ws.sum()
    if con_ingreso:
        ii = idx_ingreso(idx, filtros)
        ci = codes_all[ii]
        yi = a["y"][ii]
        n_ing = np.bincount(ci, minlength=k)
        r_t = _rangos_grupo(ii, ci, k)
        r_f = _rangos_grupo(ii[yi == 1], ci[yi == 1], k)
        r_n = _rangos_grupo(ii[yi == 0], ci[yi == 0], k)
    filas = []
    for g in range(k):
        if n[g] == 0:
            continue
        f = {"valor": etq[g], "etiqueta": etiqueta(var, etq[g]), "n": int(n[g]),
             "pct_formal_pleno": float(100 * ys[g] / ws[g]) if ws[g] > 0 else None,
             "participacion": float(100 * ws[g] / tot) if tot else 0.0, "peso": float(ws[g])}
        if con_ingreso:
            f["n_ingreso"] = int(n_ing[g])
            f["ingresos"] = {"todos": r_t[g], "formal": r_f[g], "no_formal": r_n[g]}
        filas.append(f)
    return filas


@st.cache_data(show_spinner=False, max_entries=96)
def por_grupo(filtros: tuple, var: str) -> list[dict]:
    idx = indices(filtros)
    if var == "sector_economico_seccion":
        idx = _sin_excluido(idx)
    return _grupos(idx, var, filtros)


# ---------------------------------------------------------------------------
# Resumen de la selección
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner=False, max_entries=48)
def resumen(filtros: tuple) -> dict:
    idx = indices(filtros)
    tiempo = tuple(f for f in filtros if f[0] in NUMERICAS)
    sin_anio = indices(tuple(f for f in filtros if f[0] != "anio"))   # la línea por año ignora el filtro de año
    serie = []
    for f in _grupos(sin_anio, "anio", filtros, con_ingreso=False):
        p = f["pct_formal_pleno"]
        serie.append({"anio": int(f["valor"]), "n": f["n"], "pct_formal_pleno": p, "pct_no_formal": None if p is None else 100 - p})
    return {"n": int(len(idx)), "pct": pct_idx(idx), "pais_pct": pct_idx(indices(tiempo)), "serie": serie,
            "ingresos": ingresos_idx(idx_ingreso(idx, filtros)), "top_sectores": top_sectores(filtros, 3)}


def top_sectores(filtros: tuple, k: int) -> list[dict]:
    filas = _grupos(_sin_excluido(indices(filtros)), "sector_codigo", filtros, con_ingreso=False)
    return [{"codigo": f["valor"], "participacion": f["participacion"], "n": f["n"], "pct_formal_pleno": f["pct_formal_pleno"]}
            for f in sorted(filas, key=lambda f: -f["participacion"])[:k]]


# ---------------------------------------------------------------------------
# Sectores (burbujas) y ficha de sector
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner=False, max_entries=48)
def sectores(filtros: tuple) -> list[dict]:
    idx = _sin_excluido(indices(filtros))
    nm = _n_meses(idx)
    out = []
    for f in _grupos(idx, "sector_codigo", filtros):
        out.append({"codigo": f["valor"], "nombre": T.SECTOR_CORTO.get(f["valor"], f["valor"]), "n": f["n"],
                    "pct_formal_pleno": f["pct_formal_pleno"], "participacion": f["participacion"],
                    "empleados_prom_mes": f["peso"] / nm, "n_ingreso": f["n_ingreso"],
                    "mediana_ingreso": f["ingresos"]["todos"]["mediana"]})
    return out


def _partes(idx: np.ndarray, var: str, filtros: tuple) -> list[dict]:
    filas = _grupos(idx, var, filtros, con_ingreso=False)
    return sorted([{"valor": f["valor"], "etiqueta": f["etiqueta"], "n": f["n"], "participacion": f["participacion"]}
                   for f in filas], key=lambda x: -x["participacion"])


@st.cache_data(show_spinner=False, max_entries=48)
def ficha(filtros: tuple, codigo: str) -> dict:
    a = arreglos()
    todo = indices(filtros)
    codes, etq = a["cod"]["sector_codigo"]
    idx = todo[codes[todo] == etq.index(codigo)] if codigo in etq else todo[:0]
    deps = [{"departamento": f["valor"], "n": f["n"], "pct_formal_pleno": f["pct_formal_pleno"]}
            for f in _grupos(idx, "departamento", filtros, con_ingreso=False)]
    return {
        "n": int(len(idx)), "pct": pct_idx(idx), "pais_pct": pct_idx(todo),
        "ingresos": ingresos_idx(idx_ingreso(idx, filtros)),
        "sexo": _partes(idx, "sexo", filtros), "nivel": _partes(idx, "nivel_educativo_agrupado", filtros),
        "edad_tipica": percentil(a["edad"][idx], a["w"][idx], .5),
        "departamentos": sorted([x for x in deps if D.visible(x)], key=lambda x: -x["pct_formal_pleno"]),
        "oficio": _partes(idx, "oficio_gran_grupo", filtros), "medio": _partes(idx, "medio_agrupado", filtros),
    }


def etiqueta_sector_completa(codigo: str) -> str:
    """Texto del sector tal como lo usa el modelo ('G - COMERCIO …')."""
    for e in arreglos()["cod"]["sector_economico_seccion"][1]:
        if e.split(" - ")[0] == codigo:
            return e
    return codigo


# ---------------------------------------------------------------------------
# Datos para la explicación (la IA de la fase 7 recibe este mismo diccionario)
# ---------------------------------------------------------------------------
def datos_seleccion(filtros: tuple) -> dict:
    r = resumen(filtros)
    return {
        "filtros": {T.EXP_FILTRO_NOMBRE[c]: [etiqueta(c, v) for v in vals] for c, vals in filtros},
        "n_sin_ponderar": r["n"], "muestra": D.estado_muestra(r["n"]),
        "pct_formal_pleno_seleccion": r["pct"], "pct_formal_pleno_pais": r["pais_pct"],
        "mediana_ingreso_formal": r["ingresos"]["formal"]["mediana"] if D.visible({"n": r["ingresos"]["formal"]["n"]}) else None,
        "mediana_ingreso_no_formal": r["ingresos"]["no_formal"]["mediana"] if D.visible({"n": r["ingresos"]["no_formal"]["n"]}) else None,
        "top_sectores": [{"sector": T.SECTOR_CORTO.get(s["codigo"], s["codigo"]), "participacion": s["participacion"],
                          "pct_formal_pleno": s["pct_formal_pleno"] if D.visible(s) else None} for s in r["top_sectores"]],
        "nota_ingresos": nota_ingresos(filtros),
    }
