"""Contenido de los 7 capítulos: textos (de textos.py) con las cifras de los JSON,
y sus gráficas. Lo usan el relato de la portada y la página "Formalidad en 7 preguntas"."""
from __future__ import annotations

import streamlit as st

from nucleo import componentes as C
from nucleo import datos as D
from nucleo import graficas as G
from nucleo import textos as T


def _cifras() -> list[dict]:
    """Valores que llenan las plantillas de cada capítulo, en el orden de T.CAPITULOS."""
    P = D.preguntas()
    notas = D.notas()
    comunes = {"geih": T.FUENTE_GEIH, "nota_ingresos": notas["nota_ingresos"], "banrep": T.FUENTE_BANREP,
               "dane_juventud": T.FUENTE_DANE_JUVENTUD}

    # 01
    p1 = P["p01"]
    falta = sorted(p1["garantias"], key=lambda g: -g["pct_le_falta_entre_no_formales"])
    dist = {d["n_garantias"]: d["participacion"] for d in p1["distribucion_n_garantias"]}
    no_formal = p1["nacional"]["pct_no_formal"]
    ninguna = dist.get(0, 0)
    if no_formal and ninguna / no_formal > 0.5:
        ninguna_frase = (f"Más de la mitad de los no formales no tiene <b>ninguna</b> de las 6 "
                         f"({D.pct(ninguna, 1)} % de todos los empleados).")
    else:
        ninguna_frase = f"{D.pct(ninguna, 1)} % de todos los empleados no tiene <b>ninguna</b> de las 6."
    c1 = dict(pct=D.pct(p1["nacional"]["pct_formal_pleno"]),
              falta1=T.GARANTIA_CON_ARTICULO[falta[0]["clave"]], falta1_pct=D.pct(falta[0]["pct_le_falta_entre_no_formales"], 1),
              falta2=T.GARANTIA_CON_ARTICULO[falta[1]["clave"]], falta2_pct=D.pct(falta[1]["pct_le_falta_entre_no_formales"], 1),
              ninguna_frase=ninguna_frase, cinco_pct=D.pct(dist.get(5, 0), 1))

    # 02
    p2 = P["p02"]
    c2 = dict(mas=p2["mas_formal"]["departamento"], mas_pct=D.pct(p2["mas_formal"]["pct_formal_pleno"]),
              menos=p2["menos_formal"]["departamento"], menos_pct=D.pct(p2["menos_formal"]["pct_formal_pleno"]),
              shap=T.SHAP_DEPARTAMENTO, brecha=D.pct(p2["brecha_max_min_pp"]))

    # 03
    sec = {s["codigo"]: s for s in P["p03"]["por_sector"]}
    top = max(P["p03"]["por_sector"], key=lambda s: s["participacion"] or 0)
    c3 = dict(top=T.SECTOR_CORTO[top["codigo"]], top_part=D.pct(top["participacion"]), top_pct=D.pct(top["pct_formal_pleno"]))
    for k in "ITOK":
        c3[f"{k}_part"] = D.pct(sec[k]["participacion"], 1)
        c3[f"{k}_pct"] = D.pct(sec[k]["pct_formal_pleno"], 1)

    # 04: los 3 con mayor ingreso típico formal (sin celdas de pocos casos)
    pag = sorted([s for s in P["p04"]["por_sector"] if D.estado_muestra(s["n_ingreso"]) == "ok" and s.get("mediana_ingreso_formal")],
                 key=lambda s: -s["mediana_ingreso_formal"])
    c4 = {}
    for i, s in enumerate(pag[:3], 1):
        c4[f"s{i}"] = T.SECTOR_CORTO[s["codigo"]].lower()
        c4[f"s{i}_ing"] = D.millones(s["mediana_ingreso_formal"])
    c4["P_f"] = D.millones(sec["P"]["mediana_ingreso_formal"])
    c4["P_nf"] = D.millones(sec["P"]["mediana_ingreso_no_formal"])

    # 05
    niv = {n["nivel_educativo_agrupado"]: n for n in P["p05"]["por_nivel"]}
    u, b = niv["Universitaria"], niv["Bachillerato"]
    c5 = dict(uni_pct=D.pct(u["pct_formal_pleno"]), bach_pct=D.pct(b["pct_formal_pleno"]),
              bach_ing=D.ingreso_texto(b["mediana_ingreso"]), uni_ing=D.millones(u["mediana_ingreso"]),
              aumento=D.pct((u["mediana_ingreso"] / b["mediana_ingreso"] - 1) * 100))

    # 06
    p6 = P["p06"]
    zona = {z["zona"]: z for z in p6["por_zona"]}
    tr = {x["tramo_edad"]: x for x in p6["por_tramo_edad"]}
    sx = {x["sexo"]: x for x in p6["por_sexo"]}
    c6 = dict(rural=D.pct(zona["Resto"]["pct_formal_pleno"]), cab=D.pct(zona["Cabecera"]["pct_formal_pleno"]),
              jov=D.pct(tr["18–28"]["pct_formal_pleno"]), adu=D.pct(tr["29–40"]["pct_formal_pleno"]),
              may=D.pct(tr["60+"]["pct_formal_pleno"]),
              muj=D.pct(sx["Femenino"]["pct_formal_pleno"], 1), hom=D.pct(sx["Masculino"]["pct_formal_pleno"], 1))

    # 07
    med = {m["medio_agrupado"]: m for m in P["p07"]["por_medio"]}
    c7 = dict(fam_part=D.pct(med["Familiares / amigos / colegas"]["participacion"]),
              fam_pct=D.pct(med["Familiares / amigos / colegas"]["pct_formal_pleno"]),
              age_pct=D.pct(med["Agencia / bolsa de empleo / SENA / SPE"]["pct_formal_pleno"]),
              conv_pct=D.pct(med["Convocatoria"]["pct_formal_pleno"]), shap=T.SHAP_MEDIO)

    return [{**comunes, **c} for c in (c1, c2, c3, c4, c5, c6, c7)]


@st.cache_data(show_spinner=False)
def capitulos(oscuro: bool) -> list[dict]:
    """Textos ya llenos (HTML) de los 7 capítulos."""
    t = C.termino()
    out = []
    for cap, cif in zip(T.CAPITULOS, _cifras()):
        v = {**cif, "t": t}
        nb = lambda x: x.replace(" %", "&nbsp;%").replace(" M", "&nbsp;M")  # sin cortes antes de % o M
        out.append({**cap,
                    "respuesta_html": nb(cap["respuesta"].format(**v)),
                    "por_que_html": nb(cap["por_que"].format(**v)),
                    "fuente_html": cap["fuente"].format(**v)})
    return out


def figuras(i: int, oscuro: bool) -> list:
    """Gráficas del capítulo i (0–6)."""
    P = D.preguntas()
    if i == 0:
        p1 = P["p01"]
        g = sorted(p1["garantias"], key=lambda x: -x["pct_tiene"])
        return [G.dona(p1["nacional"]["pct_formal_pleno"], oscuro, alto=210),
                G.barras_h([x["nombre"] for x in g], [x["pct_tiene"] for x in g], oscuro)]
    if i == 1:
        return [G.mapa_departamentos(P["p02"]["por_departamento"], oscuro, alto=440)]
    if i == 2:
        return [G.treemap_sectores(P["p03"]["por_sector"], oscuro, alto=440)]
    if i == 3:
        return [G.burbujas_sectores(P["p04"]["por_sector"], oscuro, alto=420)]
    if i == 4:
        return [G.lineas_educacion(P["p05"]["por_nivel"], oscuro, alto=380)]
    if i == 5:
        return [G.piramide(P["p06"]["piramide_edad_sexo"], oscuro, alto=300)]
    if i == 6:
        med = P["p07"]["por_medio"]
        rk = P["p07"]["ranking_pct_formal"]
        return [G.torta([T.MEDIO_CORTO[m["medio_agrupado"]] for m in med], [m["participacion"] for m in med], oscuro, alto=230),
                G.piruleta([T.MEDIO_CORTO[m["medio_agrupado"]] for m in rk], [m["pct_formal_pleno"] for m in rk], oscuro,
                           referencia=P["p01"]["nacional"]["pct_formal_pleno"])]
    return []
