"""
preparar_datos.py — datos precalculados para la página "Formalidad en Colombia".

Lee la base final de ocupados dependientes (GEIH 2023-2025) y guarda en datos/:
  - base_reducida.parquet       solo las columnas que usa la página (tipos category)
  - agregados_inicio.json       tablero de Inicio y cifras de la portada
  - agregados_preguntas.json    cifras de los 7 capítulos (tabla 4.3 de la especificación)
  - referencias_simulador.json  promedio real 2025 por departamento (marca del simulador)

Reglas:
  - Todo % y mediana ponderado por factor_expansion; mediana con percentil_ponderado().
  - Totales poblacionales = promedio mensual (suma de factor_expansion / n.º de meses), nunca la suma de meses.
  - Cada celda lleva n sin ponderar y la marca de muestra: <30 "oculto" (valor = null), 30–99 "pocos", ≥100 "ok".
  - ETIQUETA v4 (28 nov 2026): "garantías del puesto". Salud = contributivo/especial Y cotizante
    (P6110 != beneficiario); pensión = cotiza o ya es pensionado; los pensionados se evalúan solo con las
    4 garantías del puesto (ARL, vacaciones, cesantías, caja) y cuentan como que cumplen pensión y salud.
  - INGRESOS (v4, 28 nov 2026): INGRESO REAL en pesos de dic 2025 (ingreso_laboral_real, deflactado con el IPC
    del DANE), SOLO ingresos observados (los 7.670 imputados quedan en NaN, igual que el modelo). Las medianas
    usan SOLO 2025 (igual que el simulador, anio_ref = 2025). Los % de formalidad siguen siendo 2023-2025.
    La serie anual usa la mediana de cada año, ya en pesos de dic 2025 (comparable entre años).
    Las celdas de ingreso llevan su propio conteo (n_ingreso) y marca (muestra_ingreso).
  - Nada de gráficos. Nombres semánticos en español sin cambiar.

Uso:
  python preparar_datos.py                      # rutas por defecto del proyecto
  python preparar_datos.py --csv RUTA --salida CARPETA
"""

import argparse
import json
import math
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
CSV_DEFECTO = AQUI.parents[1] / "Base de Años 2023-2025" / "df_ocupados_carac_2023_2025.csv"
SALIDA_DEFECTO = AQUI / "datos"

W = "factor_expansion"
TARGET = "empleo_formal_pleno"
INGRESO = "ingreso_laboral_real"
ANIO_REF = 2025
ANIO_INGRESO = 2025      # año de las medianas de ingreso (pesos de 2025)
N_OCULTO = 30
N_POCOS = 100

COLUMNAS = [
    # filtros
    "anio", "mes", "departamento", "sexo", "nivel_educativo",
    # grupos
    "zona", "edad", "estado_civil", "sector_economico_seccion", "oficio_gran_grupo",
    "medio_consiguio_empleo", "lugar_trabajo", "tipo_contrato", "posicion_ocupacional",
    "area_titulo_campo_amplio",
    # target, ingreso y peso
    TARGET, INGRESO, "ingreso_imputado", W,
    # las 6 garantías
    "cotiza_pension", "regimen_salud", "quien_paga_salud", "afiliado_arl", "tiene_vacaciones",
    "tiene_cesantias", "afiliado_caja_compensacion",
]

# Las 6 garantías (textos iguales a la especificación, sección 2)
GARANTIAS = [
    ("g_pension", "Pensión", "Cotizas para tu pensión (o ya estás pensionado)."),
    ("g_salud", "Salud contributiva", "EPS como cotizante por tu trabajo: no como beneficiario ni en el régimen subsidiado."),
    ("g_arl", "ARL", "Seguro de riesgos laborales."),
    ("g_vacaciones", "Vacaciones pagadas", "Descansas sin dejar de recibir el pago."),
    ("g_cesantias", "Cesantías", "Te las consignan en un fondo cada año."),
    ("g_caja", "Caja de compensación", "Subsidios, recreación, educación y vivienda."),
]

TRAMOS_EDAD = ["15–17", "18–28", "29–40", "41–60", "60+"]
TRAMOS_PIRAMIDE = ["18–28", "29–40", "41–60", "60+"]   # 15–17 queda fuera de la pirámide

NIVEL_AGRUPADO = {
    "Ninguno": "Primaria o menos", "Preescolar": "Primaria o menos", "Básica primaria": "Primaria o menos",
    "Básica secundaria": "Bachillerato", "Media académica": "Bachillerato", "Media técnica": "Bachillerato",
    "Técnica profesional": "Técnica o tecnológica", "Tecnológica": "Técnica o tecnológica",
    "Normalista": "Técnica o tecnológica",
    "Universitaria": "Universitaria",
    "Especialización": "Posgrado", "Maestría": "Posgrado", "Doctorado": "Posgrado",
}
ORDEN_NIVEL = ["Primaria o menos", "Bachillerato", "Técnica o tecnológica", "Universitaria", "Posgrado"]

MEDIO_AGRUPADO = {"No sabe": "Otro medio", "No aplica": "Otro medio"}   # igual que en el modelo
SECTOR_EXCLUIDO = "Sin información"                                     # fuera de los capítulos 03 y 04


# ---------------------------------------------------------------------------
# Utilidades ponderadas
# ---------------------------------------------------------------------------
def percentil_ponderado(valores, pesos, q):
    """Percentil ponderado (q entre 0 y 1) — cada observación pesa según
    factor_expansion, no cuenta como 1 unidad. (Misma función que Codigo/Analisis Descriptivo.)"""
    d = pd.DataFrame({'v': valores, 'w': pesos}).dropna()
    d = d.sort_values('v')
    cum = d['w'].cumsum()
    corte = q * d['w'].sum()
    idx = cum.searchsorted(corte)
    idx = min(idx, len(d) - 1)
    return d['v'].iloc[idx]


def marca_muestra(n):
    return "oculto" if n < N_OCULTO else ("pocos" if n < N_POCOS else "ok")


def pct_ponderado(d, col):
    w = d[W].sum()
    return 100 * (d[col] * d[W]).sum() / w if w > 0 else None


def mediana(d):
    return float(percentil_ponderado(d[INGRESO], d[W], 0.5)) if len(d) else None


def red(x, nd=2):
    if x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x))):
        return None
    return round(float(x), nd)


def celda(d, n_meses, total_w=None, con_ingreso=True, con_formal_no_formal=False, anio_ingreso=ANIO_INGRESO):
    """Cifras de un grupo: n sin ponderar, % formal pleno, participación, empleados (promedio mensual)
    y medianas de ingreso. Si n < 30 las cifras quedan en null.
    Las medianas de ingreso se calculan solo con anio_ingreso (2025); anio_ingreso=None usa todo d
    (para la serie anual, donde d ya es un solo año)."""
    n = int(len(d))
    m = marca_muestra(n)
    out = {"n": n, "muestra": m}
    if m == "oculto":
        out.update({"pct_formal_pleno": None, "pct_no_formal": None, "participacion": None,
                    "empleados_prom_mes": None})
    else:
        pf = pct_ponderado(d, TARGET)
        out["pct_formal_pleno"] = red(pf)
        out["pct_no_formal"] = red(100 - pf)
        out["participacion"] = red(100 * d[W].sum() / total_w) if total_w else None
        out["empleados_prom_mes"] = red(d[W].sum() / n_meses, 0)

    if con_ingreso or con_formal_no_formal:
        di = d if anio_ingreso is None else d[d["anio"] == anio_ingreso]
        di = di[di[INGRESO].notna()]                     # solo ingresos observados
        ni = int(len(di))
        mi = marca_muestra(ni)
        out["anio_ingreso"] = anio_ingreso if anio_ingreso is not None else "año del grupo"
        out["n_ingreso"] = ni
        out["muestra_ingreso"] = mi
        if con_ingreso:
            out["mediana_ingreso"] = red(mediana(di), 0) if mi != "oculto" else None
        if con_formal_no_formal:
            f, nf = di[di[TARGET] == 1], di[di[TARGET] == 0]
            out["mediana_ingreso_formal"] = red(mediana(f), 0) if len(f) >= N_OCULTO else None
            out["mediana_ingreso_no_formal"] = red(mediana(nf), 0) if len(nf) >= N_OCULTO else None
    return out


def por_grupo(d, col, n_meses, orden=None, **kw):
    total_w = d[W].sum()
    filas = []
    niveles = orden if orden is not None else sorted(d[col].dropna().unique().tolist())
    for k in niveles:
        g = d[d[col] == k]
        if len(g) == 0:
            continue
        filas.append({col: k, **celda(g, n_meses, total_w, **kw)})
    return filas


def ordenar_por(filas, clave, desc=True):
    con = [f for f in filas if f.get(clave) is not None]
    sin = [f for f in filas if f.get(clave) is None]
    return sorted(con, key=lambda f: f[clave], reverse=desc) + sin


def n_meses_de(d):
    return int(d.groupby(["anio", "mes"], observed=True).ngroups)


# ---------------------------------------------------------------------------
# Carga y columnas derivadas
# ---------------------------------------------------------------------------
def cargar(ruta_csv):
    df = pd.read_csv(ruta_csv, usecols=COLUMNAS, encoding="utf-8-sig", low_memory=False)
    faltan = df[COLUMNAS].isna().sum()
    if faltan.sum():
        print("AVISO: hay nulos en columnas de la página:\n", faltan[faltan > 0])

    df["tramo_edad"] = pd.cut(df["edad"], bins=[-np.inf, 17, 28, 40, 60, np.inf], labels=TRAMOS_EDAD)
    df["nivel_educativo_agrupado"] = df["nivel_educativo"].map(NIVEL_AGRUPADO)
    sin_mapa = df.loc[df["nivel_educativo_agrupado"].isna(), "nivel_educativo"].unique()
    if len(sin_mapa):
        raise ValueError(f"Niveles educativos sin grupo: {list(sin_mapa)}")
    df["medio_agrupado"] = df["medio_consiguio_empleo"].replace(MEDIO_AGRUPADO)

    # Indicadores de las 6 garantías (1 = la tiene)
    es_pensionado = df["cotiza_pension"] == "Ya es pensionado"
    salud_cotizante = df["regimen_salud"].isin(["Contributivo", "Especial"]) & (df["quien_paga_salud"] != "Beneficiario (no paga)")
    df["g_pension"] = (df["cotiza_pension"].isin(["Sí", "Ya es pensionado"])).astype("int8")
    df["g_salud"] = (salud_cotizante | es_pensionado).astype("int8")      # pensionados: no se les exige cotizar salud
    df["g_arl"] = (df["afiliado_arl"] == "Sí").astype("int8")
    df["g_vacaciones"] = (df["tiene_vacaciones"] == "Sí").astype("int8")
    df["g_cesantias"] = (df["tiene_cesantias"] == "Sí").astype("int8")
    df["g_caja"] = (df["afiliado_caja_compensacion"] == "Sí").astype("int8")
    claves = [g[0] for g in GARANTIAS]
    df["n_garantias"] = df[claves].sum(axis=1).astype("int8")

    # Control: el target debe ser exactamente las 6 garantías (pensionados: las 4 del puesto, ya contadas como 6)
    reconstruido = (df["n_garantias"] == 6).astype(int)
    df.loc[df["ingreso_imputado"] == 1, INGRESO] = np.nan          # ingresos imputados: fuera de las medianas
    coincide = float((reconstruido == df[TARGET]).mean())
    if coincide < 1:
        print(f"AVISO: el target coincide con las 6 garantías en {100 * coincide:.3f}% de las filas")
    return df, coincide


def guardar_parquet(df, ruta):
    out = df.copy()
    texto = [c for c in out.columns if out[c].dtype == object or str(out[c].dtype) == "category"]
    for c in texto:
        out[c] = out[c].astype("category")
    out["anio"] = out["anio"].astype("int16")
    out["mes"] = out["mes"].astype("int8")
    out["edad"] = out["edad"].astype("int16")
    out[TARGET] = out[TARGET].astype("int8")
    out[W] = out[W].astype("float64")
    out[INGRESO] = out[INGRESO].astype("float64")
    out = out.drop(columns=["ingreso_imputado"])
    out.to_parquet(ruta, index=False)
    return out


# ---------------------------------------------------------------------------
# Agregados
# ---------------------------------------------------------------------------
def agregados_inicio(df):
    nm = n_meses_de(df)
    nac = celda(df, nm, df[W].sum(), con_formal_no_formal=True)

    serie = []
    for a in sorted(df["anio"].unique()):
        d = df[df["anio"] == a]
        serie.append({"anio": int(a), **celda(d, n_meses_de(d), None, con_formal_no_formal=True, anio_ingreso=None)})

    deptos = ordenar_por(por_grupo(df, "departamento", nm), "pct_formal_pleno")
    validos = [f for f in deptos if f["pct_formal_pleno"] is not None]

    d_ref = df[df["anio"] == ANIO_REF]
    return {
        "portada": {
            "registros_empleados": int(len(df)),
            "anios_encuesta": int(df["anio"].nunique()),
            "departamentos": int(df["departamento"].nunique()),
            "sectores": int(df.loc[df["sector_economico_seccion"] != SECTOR_EXCLUIDO,
                                   "sector_economico_seccion"].nunique()),
        },
        "nacional_2023_2025": nac,
        "empleados_representados": {
            "anio_ref": ANIO_REF,
            "promedio_mensual_anio_ref": red(d_ref[W].sum() / max(n_meses_de(d_ref), 1), 0),
            "promedio_mensual_2023_2025": red(df[W].sum() / nm, 0),
            "nota": "Promedio mensual de la suma de factor_expansion (no la suma de los 36 meses).",
        },
        "serie_anual": serie,
        "por_departamento": deptos,
        "ranking_departamentos": {
            "mas_formales": validos[:5],
            "menos_formales": validos[-5:][::-1],
        },
    }


def agregados_preguntas(df):
    nm = n_meses_de(df)
    total_w = df[W].sum()
    nac = celda(df, nm, total_w, con_formal_no_formal=True)
    pf_nac = nac["pct_formal_pleno"]

    # 01 — ¿Cuántos empleados tienen un trabajo formal?
    nf = df[df[TARGET] == 0]
    garantias = []
    for clave, nombre, desc in GARANTIAS:
        garantias.append({
            "clave": clave, "nombre": nombre, "descripcion": desc,
            "pct_tiene": red(pct_ponderado(df, clave)),
            "pct_le_falta_entre_no_formales": red(100 - pct_ponderado(nf, clave)) if len(nf) else None,
        })
    mas_falta = max(garantias, key=lambda g: g["pct_le_falta_entre_no_formales"] or -1)
    dist_n = []
    for k in range(7):
        d = df[df["n_garantias"] == k]
        dist_n.append({"n_garantias": k, "n": int(len(d)), "muestra": marca_muestra(len(d)),
                       "participacion": red(100 * d[W].sum() / total_w) if len(d) >= N_OCULTO else None})
    p01 = {"nacional": nac, "garantias": garantias,
           "garantia_que_mas_falta": {"clave": mas_falta["clave"], "nombre": mas_falta["nombre"],
                                      "pct_le_falta_entre_no_formales": mas_falta["pct_le_falta_entre_no_formales"]},
           "distribucion_n_garantias": dist_n}

    # 02 — ¿En qué departamento es más común el trabajo formal?
    deptos = ordenar_por(por_grupo(df, "departamento", nm), "pct_formal_pleno")
    validos = [f for f in deptos if f["pct_formal_pleno"] is not None]
    for f in deptos:
        f["dif_vs_pais_pp"] = red(f["pct_formal_pleno"] - pf_nac) if f["pct_formal_pleno"] is not None else None
    p02 = {"pais_pct_formal_pleno": pf_nac, "por_departamento": deptos,
           "mas_formal": validos[0] if validos else None,
           "menos_formal": validos[-1] if validos else None,
           "brecha_max_min_pp": red(validos[0]["pct_formal_pleno"] - validos[-1]["pct_formal_pleno"]) if validos else None}

    # 03 y 04 — sectores (sin "Sin información")
    ds = df[df["sector_economico_seccion"] != SECTOR_EXCLUIDO]
    sectores = por_grupo(ds, "sector_economico_seccion", nm, con_formal_no_formal=True)
    for f in sectores:
        s = f["sector_economico_seccion"]
        f["codigo"] = s.split(" - ")[0] if " - " in s else s
        f["nombre"] = s.split(" - ", 1)[1].capitalize() if " - " in s else s
    p03 = {"nota": "participacion = % del empleo dependiente (ponderado); color = % formal pleno",
           "excluido": SECTOR_EXCLUIDO, "por_sector": ordenar_por(sectores, "participacion")}
    p04 = {"nota": "x = mediana de ingreso, y = % formal pleno, tamaño = empleados_prom_mes",
           "pais_mediana_ingreso": nac["mediana_ingreso"],
           "por_sector": ordenar_por([dict(f) for f in sectores], "mediana_ingreso")}

    # 05 — ¿Estudiar paga?
    p05 = {"agrupacion": NIVEL_AGRUPADO,
           "por_nivel": por_grupo(df, "nivel_educativo_agrupado", nm, orden=ORDEN_NIVEL, con_formal_no_formal=True)}

    # 06 — ¿Quién se queda por fuera?
    piramide = []
    for t in TRAMOS_PIRAMIDE:
        for s in sorted(df["sexo"].unique()):
            g = df[(df["tramo_edad"] == t) & (df["sexo"] == s)]
            piramide.append({"tramo_edad": t, "sexo": s, **celda(g, nm, total_w)})
    zona = por_grupo(df, "zona", nm, con_formal_no_formal=True)
    jov = por_grupo(df, "tramo_edad", nm, orden=["18–28", "29–40"], con_formal_no_formal=True)
    sexo = por_grupo(df, "sexo", nm, con_formal_no_formal=True)

    def brecha(filas, col, a, b):
        fa = next((f for f in filas if f[col] == a), None)
        fb = next((f for f in filas if f[col] == b), None)
        if not fa or not fb or fa["pct_formal_pleno"] is None or fb["pct_formal_pleno"] is None:
            return None
        return {"grupo_a": a, "grupo_b": b,
                "pct_formal_a": fa["pct_formal_pleno"], "pct_formal_b": fb["pct_formal_pleno"],
                "brecha_pp": red(fa["pct_formal_pleno"] - fb["pct_formal_pleno"]),
                "mediana_a": fa["mediana_ingreso"], "mediana_b": fb["mediana_ingreso"]}

    p06 = {"nota": "Pirámide sin 15–17 años. 41–60 incluye los 60; 60+ desde 61.",
           "piramide_edad_sexo": piramide,
           "por_zona": zona, "por_tramo_edad": por_grupo(df, "tramo_edad", nm, orden=TRAMOS_EDAD),
           "por_sexo": sexo,
           "brecha_rural_cabecera": brecha(zona, "zona", "Cabecera", "Resto"),
           "brecha_jovenes": brecha(jov, "tramo_edad", "29–40", "18–28")}

    # 07 — ¿Cómo se consigue un trabajo formal?
    medios = ordenar_por(por_grupo(df, "medio_agrupado", nm), "participacion")
    p07 = {"nota": "torta = participacion; piruleta = % formal pleno por camino. 'No sabe' y 'No aplica' van en 'Otro medio'.",
           "por_medio": medios,
           "ranking_pct_formal": ordenar_por([dict(f) for f in medios], "pct_formal_pleno")}

    return {"p01": p01, "p02": p02, "p03": p03, "p04": p04, "p05": p05, "p06": p06, "p07": p07}


def referencias_simulador(df):
    d = df[df["anio"] == ANIO_REF]
    nm = n_meses_de(d)
    nac = celda(d, nm, d[W].sum())
    deptos = {f["departamento"]: {k: f[k] for k in ("n", "muestra", "pct_formal_pleno", "mediana_ingreso")}
              for f in por_grupo(d, "departamento", nm)}
    return {"anio_ref": ANIO_REF,
            "nota": "Marca de comparación del resultado del simulador: tasa real ponderada y mediana real del departamento en 2025.",
            "nacional": {k: nac[k] for k in ("n", "muestra", "pct_formal_pleno", "mediana_ingreso")},
            "por_departamento": deptos}


# ---------------------------------------------------------------------------
def guardar_json(obj, ruta, meta):
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump({"meta": meta, **obj}, f, ensure_ascii=False, indent=2, allow_nan=False)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--csv", type=Path, default=CSV_DEFECTO)
    ap.add_argument("--salida", type=Path, default=SALIDA_DEFECTO)
    a = ap.parse_args()
    t0 = time.time()
    a.salida.mkdir(parents=True, exist_ok=True)

    print(f"Leyendo {a.csv} ...")
    df, coincide = cargar(a.csv)
    print(f"Filas: {len(df):,} | meses: {n_meses_de(df)} | target = 6 garantías en {100 * coincide:.3f}%")

    meta = {"generado": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "fuente": "GEIH 2023-2025 (DANE), ocupados dependientes — " + a.csv.name,
            "filas": int(len(df)), "ponderacion": W,
            "regla_muestra": {"oculto": f"n < {N_OCULTO}", "pocos": f"{N_OCULTO} <= n < {N_POCOS}", "ok": f"n >= {N_POCOS}"},
            "unidades": "pct en 0-100; ingresos en COP mensuales (mediana ponderada)",
            "periodo_formalidad": "2023-2025 (36 meses)",
            "periodo_ingresos": f"{ANIO_INGRESO}, en pesos reales de diciembre de 2025 (IPC del DANE); solo ingresos observados (sin imputados); la serie anual usa la mediana de cada año en esos mismos pesos",
            "etiqueta": "empleo_formal_pleno v4: garantías del puesto (salud como cotizante; pensionados evaluados en las 4 garantías del puesto)",
            "textos_para_la_pagina": {
                "nota_ingresos": f"Los ingresos son de {ANIO_INGRESO}, en pesos de diciembre de {ANIO_INGRESO}: ingreso laboral mensual típico (mediana) de los empleados que declararon su ingreso.",
                "nota_comparabilidad": ("Formal pleno no es la cifra oficial de informalidad del DANE ni la meta del CONPES 3918: "
                                        "aquí solo se cuentan empleados y se exigen las 6 garantías; el DANE incluye a los "
                                        "independientes y mira salud y pensión. Por eso las cifras no se pueden comparar."),
                "nota_5_millones": "Muchas personas reportan exactamente $5.000.000; cuando una mediana cae ahí se escribe 'alrededor de $5 millones'.",
            }}

    base = guardar_parquet(df, a.salida / "base_reducida.parquet")
    ini = agregados_inicio(df)
    pre = agregados_preguntas(df)
    ref = referencias_simulador(df)
    guardar_json(ini, a.salida / "agregados_inicio.json", meta)
    guardar_json(pre, a.salida / "agregados_preguntas.json", meta)
    guardar_json(ref, a.salida / "referencias_simulador.json", meta)

    # -------- RESUMEN PARA PEGAR --------
    nac = ini["nacional_2023_2025"]
    print("\n==================== RESUMEN PARA PEGAR ====================")
    print(f"base_reducida.parquet: {len(base):,} filas x {base.shape[1]} columnas "
          f"({(a.salida / 'base_reducida.parquet').stat().st_size / 1e6:.1f} MB)")
    print(f"Portada: {ini['portada']}")
    print(f"Nacional 2023-2025: formal pleno {nac['pct_formal_pleno']}% | no formal {nac['pct_no_formal']}%")
    print(f"Ingresos {ANIO_INGRESO} (pesos reales dic 2025, solo observados, n {nac['n_ingreso']:,}): mediana formal ${nac['mediana_ingreso_formal']:,.0f} | "
          f"no formal ${nac['mediana_ingreso_no_formal']:,.0f} | total ${nac['mediana_ingreso']:,.0f}")
    print(f"Empleados representados: {ini['empleados_representados']}")
    print("Serie anual:")
    for s in ini["serie_anual"]:
        print(f"  {s['anio']}: formal {s['pct_formal_pleno']}% | med. formal {s['mediana_ingreso_formal']} | "
              f"med. no formal {s['mediana_ingreso_no_formal']} | empleados/mes {s['empleados_prom_mes']}")
    print("Departamentos (% formal pleno, n, muestra):")
    for f in ini["por_departamento"]:
        print(f"  {f['departamento']}: {f['pct_formal_pleno']} | n {f['n']} | {f['muestra']}")
    p = pre
    print("\n01 Garantías (% tiene | % le falta entre no formales):")
    for g in p["p01"]["garantias"]:
        print(f"  {g['nombre']}: {g['pct_tiene']} | {g['pct_le_falta_entre_no_formales']}")
    print(f"  La que más falta: {p['p01']['garantia_que_mas_falta']}")
    print("  N.º de garantías (%):", {d['n_garantias']: d['participacion'] for d in p['p01']['distribucion_n_garantias']})
    print(f"02 Más formal: {p['p02']['mas_formal']['departamento']} {p['p02']['mas_formal']['pct_formal_pleno']} | "
          f"menos: {p['p02']['menos_formal']['departamento']} {p['p02']['menos_formal']['pct_formal_pleno']} | "
          f"brecha {p['p02']['brecha_max_min_pp']} pp")
    print(f"03/04 Sectores (código: participación | % formal | n | muestra || ingresos {ANIO_INGRESO}: mediana | formal | no formal | n_ingreso | muestra_ingreso):")
    for f in p["p03"]["por_sector"]:
        print(f"  {f['codigo']}: {f['participacion']} | {f['pct_formal_pleno']} | {f['n']} | {f['muestra']} || "
              f"{f['mediana_ingreso']} | {f['mediana_ingreso_formal']} | {f['mediana_ingreso_no_formal']} | {f['n_ingreso']} | {f['muestra_ingreso']}")
    print(f"05 Nivel (% formal | participación | n || ingresos {ANIO_INGRESO}: mediana | formal | no formal | n_ingreso):")
    for f in p["p05"]["por_nivel"]:
        print(f"  {f['nivel_educativo_agrupado']}: {f['pct_formal_pleno']} | {f['participacion']} | {f['n']} || "
              f"{f['mediana_ingreso']} | {f['mediana_ingreso_formal']} | {f['mediana_ingreso_no_formal']} | {f['n_ingreso']}")
    print(f"06 Medianas {ANIO_INGRESO}: zona {[(f['zona'], f['mediana_ingreso']) for f in p['p06']['por_zona']]} | "
          f"sexo {[(f['sexo'], f['mediana_ingreso']) for f in p['p06']['por_sexo']]} | "
          f"edad {[(f['tramo_edad'], f['mediana_ingreso']) for f in p['p06']['por_tramo_edad']]}")
    print("06 Pirámide (% formal | participación | n):")
    for f in p["p06"]["piramide_edad_sexo"]:
        print(f"  {f['tramo_edad']} {f['sexo']}: {f['pct_formal_pleno']} | {f['participacion']} | {f['n']}")
    print(f"  Rural vs cabecera: {p['p06']['brecha_rural_cabecera']}")
    print(f"  Jóvenes: {p['p06']['brecha_jovenes']}")
    print("  Sexo:", [(f['sexo'], f['pct_formal_pleno'], f['mediana_ingreso']) for f in p['p06']['por_sexo']])
    print("07 Medio (participación | % formal | n):")
    for f in p["p07"]["por_medio"]:
        print(f"  {f['medio_agrupado']}: {f['participacion']} | {f['pct_formal_pleno']} | {f['n']}")
    print(f"\nReferencias simulador {ANIO_REF}: nacional {ref['nacional']}")
    print(f"Archivos en: {a.salida.resolve()} | {time.time() - t0:.0f} s")
    print("============================================================")


if __name__ == "__main__":
    main()
