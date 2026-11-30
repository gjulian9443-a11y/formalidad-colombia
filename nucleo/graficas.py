"""Gráficas Plotly con la identidad del proyecto (sección 3 y 9 de la especificación).

Cada función recibe `oscuro`: True para el relato de la portada (tarjetas oscuras
translúcidas), False para el tablero claro."""
from __future__ import annotations

import plotly.graph_objects as go

from nucleo import datos as D
from nucleo import textos as T

FORMAL = "#164E63"
NO_FORMAL = "#5FA89C"
ACENTO = "#E07B1F"
MENTA = "#CFE8E4"
TINTE = "#E8F1EE"
TINTA = "#0B1D27"
PROFUNDO = "#0E3340"
LINEAS = "#E3E8E7"
FUENTE = "Inter, sans-serif"
FUENTE_TITULOS = "Manrope, sans-serif"

CONFIG = {"displayModeBar": False, "responsive": True, "scrollZoom": False, "locale": "es"}


def _tema(oscuro: bool) -> dict:
    if oscuro:
        return {"texto": "#E2E8F0", "suave": "#9FB0B7", "rejilla": "rgba(255,255,255,.08)",
                "hueco": PROFUNDO, "borde": "rgba(255,255,255,.25)", "fondo_barra": "rgba(255,255,255,.08)"}
    return {"texto": "#16262E", "suave": "#66767D", "rejilla": "#EEF2F1",
            "hueco": "#FFFFFF", "borde": "#FFFFFF", "fondo_barra": "#F4F6F5"}


def _base(fig: go.Figure, oscuro: bool, alto: int = 320, margen: dict | None = None) -> go.Figure:
    t = _tema(oscuro)
    fig.update_layout(
        height=alto,
        margin=margen or dict(l=8, r=8, t=8, b=8),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FUENTE, size=12, color=t["texto"]),
        hoverlabel=dict(font=dict(family=FUENTE, size=12), bgcolor="#FFFFFF", bordercolor=LINEAS, font_color=TINTA),
        showlegend=False,
        separators=",.",
    )
    fig.update_xaxes(gridcolor=t["rejilla"], zeroline=False, linecolor=t["rejilla"], tickfont=dict(color=t["suave"]))
    fig.update_yaxes(gridcolor=t["rejilla"], zeroline=False, linecolor=t["rejilla"], tickfont=dict(color=t["suave"]))
    return fig


# ---------------------------------------------------------------------------
# Dona formal pleno / no formal
# ---------------------------------------------------------------------------
def dona(pct_formal: float, oscuro: bool = False, alto: int = 220, etiqueta: str = "formal pleno") -> go.Figure:
    t = _tema(oscuro)
    fig = go.Figure(go.Pie(
        labels=[T.LEYENDA_FORMAL, T.LEYENDA_NO_FORMAL],
        values=[pct_formal, 100 - pct_formal],
        hole=0.68, sort=False, direction="clockwise", rotation=0,
        marker=dict(colors=[FORMAL, NO_FORMAL], line=dict(color=t["hueco"], width=2)),
        textinfo="none",
        hovertemplate="%{label}: %{value:.1f} %<extra></extra>",
    ))
    fig.add_annotation(text=("<b>&lt;1 %</b>" if 0 <= pct_formal < 0.5 else f"<b>{D.pct(pct_formal)} %</b>"), x=0.5, y=0.54, showarrow=False,
                       font=dict(family=FUENTE_TITULOS, size=26, color=t["texto"]))
    fig.add_annotation(text=etiqueta, x=0.5, y=0.38, showarrow=False, font=dict(size=11, color=t["suave"]))
    return _base(fig, oscuro, alto)


# ---------------------------------------------------------------------------
# Barras horizontales simples (p. ej. % que tiene cada garantía)
# ---------------------------------------------------------------------------
def barras_h(etiquetas: list[str], valores: list[float], oscuro: bool = False, color: str = FORMAL,
             alto: int | None = None, sufijo: str = " %", max_x: float = 100) -> go.Figure:
    t = _tema(oscuro)
    color = "#2C7A8F" if (oscuro and color == FORMAL) else color
    fig = go.Figure()
    fig.add_bar(y=etiquetas, x=[max_x] * len(valores), orientation="h", marker_color=t["fondo_barra"],
                hoverinfo="skip", width=0.55)
    fig.add_bar(y=etiquetas, x=valores, orientation="h", marker_color=color, width=0.55,
                text=[f"{D.pct(v)}{sufijo}" for v in valores], textposition="outside", cliponaxis=False,
                textfont=dict(color=t["texto"], size=12),
                hovertemplate="%{y}: %{x:.1f}" + sufijo + "<extra></extra>")
    fig.update_layout(barmode="overlay", bargap=0.35)
    fig.update_xaxes(visible=False, range=[0, max_x * 1.12])
    fig = _base(fig, oscuro, alto or 40 + 34 * len(etiquetas), dict(l=8, r=40, t=4, b=4))
    fig.update_yaxes(autorange="reversed", showgrid=False, automargin=True, ticksuffix="  ", tickfont=dict(color=t["texto"], size=12))
    return fig


# ---------------------------------------------------------------------------
# Mapa de departamentos (coroplético)
# ---------------------------------------------------------------------------
def mapa_departamentos(filas: list[dict], oscuro: bool = False, alto: int = 420) -> go.Figure:
    """Mapa coroplético dibujado con polígonos (no depende de descargar mapas base)."""
    from plotly.colors import sample_colorscale

    t = _tema(oscuro)
    escala = [[0, "#17495A"], [0.5, NO_FORMAL], [1, MENTA]] if oscuro else [[0, TINTE], [0.5, NO_FORMAL], [1, FORMAL]]
    zmin, zmax = 10, 80
    por_dep = {f["departamento"]: f for f in filas}
    fig = go.Figure()
    for feat in D.geojson()["features"]:
        nombre = feat["properties"]["n"]
        fila = por_dep.get(nombre)
        if fila and D.visible(fila):
            v = fila["pct_formal_pleno"]
            color = sample_colorscale(escala, [(min(max(v, zmin), zmax) - zmin) / (zmax - zmin)])[0]
            texto = f"<b>{nombre}</b><br>{D.pct(v, 1)} % formal pleno" + (" · pocos casos" if D.pocos(fila) else "")
        else:
            color = t["fondo_barra"]
            texto = f"<b>{nombre}</b><br>{T.MUY_POCOS_CASOS}"
        geo = feat["geometry"]
        poligonos = geo["coordinates"] if geo["type"] == "MultiPolygon" else [geo["coordinates"]]
        xs, ys = [], []
        for pol in poligonos:
            anillo = pol[0]
            xs += [c[0] for c in anillo] + [None]
            ys += [c[1] for c in anillo] + [None]
        fig.add_scatter(x=xs, y=ys, mode="lines", fill="toself", fillcolor=color,
                        line=dict(color="rgba(255,255,255,.35)" if oscuro else "#FFFFFF", width=0.7),
                        hoveron="fills", text=texto, hoverinfo="text", name=nombre)
    # Barra de color (traza invisible)
    fig.add_scatter(x=[None], y=[None], mode="markers", hoverinfo="skip",
                    marker=dict(colorscale=escala, cmin=zmin, cmax=zmax, color=[zmin], showscale=True,
                                colorbar=dict(title=dict(text="% formal<br>pleno", font=dict(size=11, color=t["suave"])),
                                              thickness=10, len=0.55, x=1.0, y=0.5, ticksuffix=" %",
                                              tickfont=dict(color=t["suave"], size=10), outlinewidth=0)))
    fig = _base(fig, oscuro, alto, dict(l=0, r=0, t=0, b=0))
    fig.update_xaxes(visible=False, fixedrange=True)
    fig.update_yaxes(visible=False, fixedrange=True, scaleanchor="x", scaleratio=1.02)
    fig.update_layout(dragmode=False, hovermode="closest")
    return fig


# ---------------------------------------------------------------------------
# Piruleta (lollipop) ordenada
# ---------------------------------------------------------------------------
def piruleta(etiquetas: list[str], valores: list[float], oscuro: bool = False, referencia: float | None = None,
             ref_texto: str = "País", alto: int | None = None, apagados: list[bool] | None = None) -> go.Figure:
    t = _tema(oscuro)
    color = MENTA if oscuro else FORMAL
    apagados = apagados or [False] * len(valores)
    fig = go.Figure()
    for e, v, a in zip(etiquetas, valores, apagados):
        fig.add_shape(type="line", layer="below", x0=0, x1=v, y0=e, y1=e, line=dict(color=t["rejilla"] if not oscuro else "rgba(255,255,255,.18)", width=2))
    fig.add_scatter(x=valores, y=etiquetas, mode="markers+text",
                    marker=dict(size=11, color=[NO_FORMAL if a else color for a in apagados],
                                opacity=1, line=dict(width=0)),
                    text=[f"{D.pct(v)} %" for v in valores], textposition="middle right",
                    textfont=dict(size=11, color=t["texto"]), hovertemplate="%{y}: %{x:.1f} %<extra></extra>",
                    cliponaxis=False)
    if referencia is not None:
        fig.add_vline(x=referencia, line=dict(color=ACENTO, width=1.5, dash="dot"))
        fig.add_annotation(x=referencia, y=1.02, yref="paper", text=f"{ref_texto} {D.pct(referencia)} %",
                           showarrow=False, font=dict(size=11, color=ACENTO), yanchor="bottom")
    fig.update_xaxes(range=[0, 105], ticksuffix=" %", showgrid=False, visible=False)
    fig = _base(fig, oscuro, alto or 30 + 26 * len(etiquetas), dict(l=8, r=50, t=30, b=4))
    fig.update_yaxes(autorange="reversed", showgrid=False, automargin=True, ticksuffix="  ", tickfont=dict(color=t["texto"], size=11.5))
    return fig


# ---------------------------------------------------------------------------
# Treemap de sectores
# ---------------------------------------------------------------------------
def treemap_sectores(sectores: list[dict], oscuro: bool = False, alto: int = 420, umbral: float = 5.0) -> go.Figure:
    """Sectores con al menos `umbral` % del empleo como cuadros propios; el resto, dentro de «Otros sectores».
    Al tocar «Otros sectores» se hace zoom (los cuadros pequeños se vuelven legibles); la barra de arriba regresa."""
    vis = [s for s in sectores if D.visible(s) and s["participacion"] is not None]
    grandes = [s for s in vis if s["participacion"] >= umbral]
    chicos = [s for s in vis if s["participacion"] < umbral]
    nombre = lambda s: T.SECTOR_CORTO.get(s["codigo"], s["nombre"])
    escala = [[0, NO_FORMAL], [1, FORMAL]] if not oscuro else [[0, NO_FORMAL], [1, "#17495A"]]

    # Raíz explícita: con maxdepth=2 se ven los sectores grandes y «Otros» cerrado; al entrar a «Otros» se ven sus sectores.
    total = sum(s["participacion"] for s in vis)
    ids, labels, parents, values = ["todos"], [T.TREEMAP_TODOS], [""], [total]
    colores = [sum(s["participacion"] * s["pct_formal_pleno"] for s in vis) / total]
    datos = [[D.pct(total, 1), D.pct(colores[0]), ""]]
    for s in grandes + chicos:
        ids.append(s["codigo"]); labels.append(nombre(s)); parents.append("otros" if s in chicos else "todos")
        values.append(s["participacion"]); colores.append(s["pct_formal_pleno"])
        datos.append([D.pct(s["participacion"], 1), D.pct(s["pct_formal_pleno"]), ""])
    if chicos:
        part = sum(s["participacion"] for s in chicos)
        formal = sum(s["participacion"] * s["pct_formal_pleno"] for s in chicos) / part
        ids.append("otros"); labels.append(T.TREEMAP_OTROS.format(n=len(chicos))); parents.append("todos")
        values.append(part); colores.append(formal)
        datos.append([D.pct(part, 1), D.pct(formal), T.TREEMAP_ZOOM])

    fig = go.Figure(go.Treemap(
        ids=ids, labels=labels, parents=parents, values=values, branchvalues="total", maxdepth=2,
        marker=dict(colors=colores, colorscale=escala, cmin=10, cmax=90,
                    line=dict(width=2, color=PROFUNDO if oscuro else "#FFFFFF"), pad=dict(t=26, l=3, r=3, b=3)),
        customdata=datos,
        texttemplate=["<b>%{label}</b>"] + ["<b>%{label}</b><br>%{customdata[0]} % del empleo · %{customdata[1]} % formal"
                                            "<br><i>%{customdata[2]}</i>"] * (len(ids) - 1),
        hovertemplate="<b>%{label}</b><br>%{customdata[0]} % del empleo<br>%{customdata[1]} % formal pleno<extra></extra>",
        textfont=dict(family=FUENTE, size=13, color="#FFFFFF"), tiling=dict(pad=2), sort=True,
        pathbar=dict(visible=True, side="top", thickness=24, textfont=dict(family=FUENTE, size=12)),
        root=dict(color=PROFUNDO if oscuro else "#FFFFFF"),
    ))
    return _base(fig, oscuro, alto, dict(l=0, r=0, t=0, b=0))


# ---------------------------------------------------------------------------
# Burbujas: ingreso típico vs % formal (tamaño = empleados)
# ---------------------------------------------------------------------------
def burbujas_sectores(sectores: list[dict], oscuro: bool = False, alto: int = 420,
                      etiquetar: tuple = ("O", "P", "K", "G", "C", "I", "T", "A", "F"),
                      titulo_x: str = "Ingreso típico 2025 (millones de pesos)") -> go.Figure:
    t = _tema(oscuro)
    vis = [s for s in sectores if D.visible(s, ingreso=True) and s["mediana_ingreso"]]
    xs = [s["mediana_ingreso"] / 1e6 for s in vis]
    ys = [s["pct_formal_pleno"] for s in vis]
    tam = [s["empleados_prom_mes"] for s in vis]
    mx = max(tam) if tam else 1
    nombres = [T.SECTOR_CORTO.get(s["codigo"], s["nombre"]) for s in vis]
    poc = [D.pocos(s, ingreso=True) for s in vis]
    fig = go.Figure(go.Scatter(
        x=xs, y=ys, mode="markers+text",
        text=[n if s["codigo"] in etiquetar else "" for n, s in zip(nombres, vis)],
        textposition="top center", textfont=dict(size=11, color=t["texto"]),
        marker=dict(size=tam, sizemode="area", sizeref=2.0 * mx / (52 ** 2), sizemin=5,
                    color=[NO_FORMAL if p else ("#2C7A8F" if oscuro else FORMAL) for p in poc],
                    opacity=[0.45 if p else 0.85 for p in poc],
                    line=dict(width=1, color="rgba(255,255,255,.7)")),
        customdata=[[n, D.millones(s["mediana_ingreso"], corto=True), D.pct(s["pct_formal_pleno"]), " · pocos casos" if p else ""]
                    for n, s, p in zip(nombres, vis, poc)],
        hovertemplate="<b>%{customdata[0]}</b><br>Ingreso típico: %{customdata[1]}<br>%{customdata[2]} % formal pleno%{customdata[3]}<extra></extra>",
        cliponaxis=False,
    ))
    fig.update_xaxes(title=dict(text=titulo_x, font=dict(size=11, color=t["suave"])),
                     ticksuffix=" M", tickformat=".1f")
    fig.update_yaxes(title=dict(text="% formal pleno", font=dict(size=11, color=t["suave"])), ticksuffix=" %", range=[0, 100])
    return _base(fig, oscuro, alto, dict(l=56, r=16, t=16, b=52))


# ---------------------------------------------------------------------------
# Dos líneas por nivel educativo: % formal (izq.) e ingreso típico (der.)
# ---------------------------------------------------------------------------
def lineas_educacion(niveles: list[dict], oscuro: bool = False, alto: int = 360) -> go.Figure:
    t = _tema(oscuro)
    nombres = [n["nivel_educativo_agrupado"].replace(" o ", " o<br>") for n in niveles]
    pcts = [n["pct_formal_pleno"] if D.visible(n) else None for n in niveles]
    ings = [n["mediana_ingreso"] / 1e6 if D.visible(n, ingreso=True) else None for n in niveles]
    c1 = MENTA if oscuro else FORMAL
    fig = go.Figure()
    fig.add_scatter(x=nombres, y=pcts, mode="lines+markers+text", name="% formal pleno",
                    line=dict(color=c1, width=3), marker=dict(size=9),
                    text=[f"{D.pct(p)} %" if p is not None else "" for p in pcts], textposition="top center",
                    textfont=dict(color=c1, size=11), hovertemplate="%{x}: %{y:.1f} % formal pleno<extra></extra>")
    fig.add_scatter(x=nombres, y=ings, mode="lines+markers+text", name="Ingreso típico 2025", yaxis="y2",
                    line=dict(color=ACENTO, width=3, dash="dot"), marker=dict(size=9),
                    text=[D.millones(i * 1e6, corto=True) if i is not None else "" for i in ings], textposition="bottom center",
                    textfont=dict(color=ACENTO, size=11), hovertemplate="%{x}: %{text}<extra></extra>")
    fig.update_layout(
        yaxis=dict(range=[0, 105], ticksuffix=" %", title=dict(text="% formal pleno", font=dict(size=11, color=c1))),
        yaxis2=dict(overlaying="y", side="right", range=[0, max([i for i in ings if i] or [1]) * 1.6], dtick=1,
                    tickformat=".0f", ticksuffix=" M", showgrid=False,
                    title=dict(text="Ingreso típico", font=dict(size=11, color=ACENTO)), tickfont=dict(color=t["suave"])),
        showlegend=False,
    )
    fig = _base(fig, oscuro, alto, dict(l=56, r=56, t=24, b=56))
    fig.update_layout(showlegend=True, legend=dict(orientation="h", y=1.12, x=0, font=dict(size=11, color=t["texto"])))
    return fig


# ---------------------------------------------------------------------------
# Pirámide edad × sexo (% formal pleno)
# ---------------------------------------------------------------------------
def piramide(filas: list[dict], oscuro: bool = False, alto: int = 300) -> go.Figure:
    t = _tema(oscuro)
    tramos = list(dict.fromkeys(f["tramo_edad"] for f in filas))
    def val(sexo):
        out = []
        for tr in tramos:
            f = next((x for x in filas if x["tramo_edad"] == tr and x["sexo"] == sexo), None)
            out.append(f["pct_formal_pleno"] if f and D.visible(f) else None)
        return out
    muj, hom = val("Femenino"), val("Masculino")
    c_m, c_h = (NO_FORMAL, MENTA) if oscuro else (NO_FORMAL, FORMAL)
    fig = go.Figure()
    fig.add_bar(y=tramos, x=[-v if v is not None else None for v in muj], orientation="h", name="Mujeres",
                marker_color=c_m, text=[f"{D.pct(v)} %" if v is not None else "" for v in muj],
                textposition="inside", insidetextanchor="start", textangle=0, textfont=dict(color=TINTA, size=11),
                customdata=muj, hovertemplate="Mujeres %{y}: %{customdata:.1f} %<extra></extra>")
    fig.add_bar(y=tramos, x=hom, orientation="h", name="Hombres", marker_color=c_h,
                text=[f"{D.pct(v)} %" if v is not None else "" for v in hom], textposition="inside",
                insidetextanchor="start", textangle=0, textfont=dict(color=TINTA if oscuro else "#FFFFFF", size=11),
                hovertemplate="Hombres %{y}: %{x:.1f} %<extra></extra>")
    fig.update_layout(barmode="overlay", bargap=0.25)
    fig.update_xaxes(range=[-100, 100], tickvals=[-100, -50, 0, 50, 100], ticktext=["100 %", "50 %", "0", "50 %", "100 %"])
    fig = _base(fig, oscuro, alto, dict(l=8, r=8, t=30, b=28))
    fig.update_yaxes(autorange="reversed", showgrid=False, automargin=True, tickfont=dict(color=t["texto"], size=12),
                     title=dict(text="Edad", font=dict(size=11, color=t["suave"])))
    fig.add_annotation(x=-50, y=1.08, yref="paper", text="Mujeres", showarrow=False, font=dict(size=12, color=c_m))
    fig.add_annotation(x=50, y=1.08, yref="paper", text="Hombres", showarrow=False, font=dict(size=12, color=c_h))
    return fig


# ---------------------------------------------------------------------------
# Torta (participación)
# ---------------------------------------------------------------------------
PALETA_TORTA = [FORMAL, NO_FORMAL, ACENTO, MENTA, "#2C7A8F", "#94A3A8", "#1F6F64", "#0E3340"]


def torta(etiquetas: list[str], valores: list[float], oscuro: bool = False, alto: int = 260) -> go.Figure:
    t = _tema(oscuro)
    colores = PALETA_TORTA if not oscuro else ["#2C7A8F", NO_FORMAL, MENTA, ACENTO, "#94A3A8", "#1F6F64"]
    fig = go.Figure(go.Pie(
        labels=etiquetas, values=valores, sort=False, direction="clockwise",
        marker=dict(colors=colores[: len(valores)], line=dict(color=t["hueco"], width=2)),
        text=[f"{v / sum(valores) * 100:.0f} %" for v in valores], textinfo="text", textfont=dict(size=11, color="#FFFFFF"),
        insidetextorientation="horizontal",
        hovertemplate="%{label}: %{value:.1f} %<extra></extra>",
    ))
    fig = _base(fig, oscuro, alto)
    fig.update_layout(showlegend=True, legend=dict(font=dict(size=11, color=t["texto"]), x=1, y=0.5, yanchor="middle"))
    return fig


# ---------------------------------------------------------------------------
# Líneas por año: % formal pleno y % no formal
# ---------------------------------------------------------------------------
def lineas_anuales(serie: list[dict], oscuro: bool = False, alto: int = 260) -> go.Figure:
    t = _tema(oscuro)
    vis = [s for s in serie if D.visible(s)]
    anios = [str(s["anio"]) for s in vis]
    fig = go.Figure()
    for campo, nombre, color in [("pct_formal_pleno", T.LEYENDA_FORMAL, MENTA if oscuro else FORMAL),
                                 ("pct_no_formal", T.LEYENDA_NO_FORMAL, NO_FORMAL)]:
        ys = [s[campo] for s in vis]
        fig.add_scatter(x=anios, y=ys, mode="lines+markers+text", name=nombre,
                        line=dict(color=color, width=3), marker=dict(size=9, color="#FFFFFF" if not oscuro else PROFUNDO,
                                                                     line=dict(color=color, width=2.5)),
                        text=[f"{D.pct(y, 1)} %" for y in ys], textposition="top center",
                        textfont=dict(color=color, size=11.5), cliponaxis=False,
                        hovertemplate=nombre + " %{x}: %{y:.1f} %<extra></extra>")
    ys_all = [s[c] for s in vis for c in ("pct_formal_pleno", "pct_no_formal")] or [0, 100]
    fig = _base(fig, oscuro, alto, dict(l=44, r=16, t=24, b=30))
    fig.update_yaxes(range=[max(0, min(ys_all) - 10), min(100, max(ys_all) + 10)], ticksuffix=" %")
    fig.update_xaxes(showgrid=False, type="category")
    return fig


# ---------------------------------------------------------------------------
# Simulador: medidor semicircular y rango de ingreso
# ---------------------------------------------------------------------------
def medidor(pct: float, referencia: float | None = None, alto: int = 210) -> go.Figure:
    """Probabilidad de ser formal pleno (0–100) con la marca naranja del promedio del departamento."""
    gauge = dict(
        shape="angular",
        axis=dict(range=[0, 100], tickvals=[0, 25, 50, 75, 100], ticksuffix=" %", tickfont=dict(size=10, color="#94A3A8"),
                  tickwidth=0, ticklen=0),
        bar=dict(color=FORMAL, thickness=0.32),
        bgcolor=TINTE, borderwidth=0,
        steps=[dict(range=[0, 100], color=TINTE)],
    )
    if referencia is not None:
        gauge["threshold"] = dict(line=dict(color=ACENTO, width=4), thickness=0.9, value=referencia)
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=pct, gauge=gauge,
        number=dict(suffix=" %", valueformat=".0f", font=dict(family=FUENTE_TITULOS, size=40, color=TINTA)),
        domain=dict(x=[0, 1], y=[0, 1]),
    ))
    return _base(fig, False, alto, dict(l=30, r=30, t=20, b=14))


def rango_ingreso(p10: float, mediana: float, p90: float, ref: float | None = None, alto: int = 120) -> go.Figure:
    """Barra p10–p90 con la mediana (punto naranja) y la mediana del departamento (marca oscura)."""
    t = _tema(False)
    xs = [v / 1e6 for v in (p10, mediana, p90)] + ([ref / 1e6] if ref else [])
    lo, hi = min(xs), max(xs)
    pad = (hi - lo) * 0.12 or 0.5
    fig = go.Figure()
    fig.add_shape(type="line", x0=lo - pad, x1=hi + pad, y0=0, y1=0, line=dict(color=t["fondo_barra"], width=14), layer="below")
    fig.add_shape(type="line", x0=p10 / 1e6, x1=p90 / 1e6, y0=0, y1=0, line=dict(color=NO_FORMAL, width=14), layer="below")
    if ref:
        fig.add_shape(type="line", x0=ref / 1e6, x1=ref / 1e6, y0=-0.55, y1=0.55, line=dict(color=TINTA, width=3))
    fig.add_scatter(x=[mediana / 1e6], y=[0], mode="markers", marker=dict(size=20, color=ACENTO, line=dict(color="#FFFFFF", width=3)),
                    hovertemplate=f"Mediana estimada: {D.millones(mediana, corto=True)}<extra></extra>")
    for v, pos in ((p10, "bottom center"), (p90, "bottom center")):
        fig.add_annotation(x=v / 1e6, y=-0.7, text=D.millones(v, corto=True), showarrow=False, font=dict(size=11, color=t["suave"]))
    fig.update_xaxes(visible=False, range=[lo - pad, hi + pad], fixedrange=True)
    fig.update_yaxes(visible=False, range=[-1.1, 0.9], fixedrange=True)
    return _base(fig, False, alto, dict(l=8, r=8, t=4, b=4))


# ---------------------------------------------------------------------------
# Explora: barras divididas formal / no formal (100 %) y rangos de ingreso por grupo
# ---------------------------------------------------------------------------
def barras_divididas(etiquetas: list[str], pcts: list[float], pocos: list[bool] | None = None, alto: int | None = None) -> go.Figure:
    pocos = pocos or [False] * len(pcts)
    op = [0.45 if p else 1 for p in pocos]
    nf = [100 - x for x in pcts]
    fig = go.Figure()
    fig.add_bar(y=etiquetas, x=pcts, orientation="h", name=T.LEYENDA_FORMAL, marker=dict(color=FORMAL, opacity=op),
                text=[f"{D.pct(x)} %" for x in pcts], textposition="inside", insidetextanchor="start",
                textfont=dict(color="#FFFFFF", size=11), customdata=[" · pocos casos" if p else "" for p in pocos],
                hovertemplate="%{y}: %{x:.1f} % formal pleno%{customdata}<extra></extra>")
    fig.add_bar(y=etiquetas, x=nf, orientation="h", name=T.LEYENDA_NO_FORMAL, marker=dict(color=NO_FORMAL, opacity=op),
                text=[f"{D.pct(x)} %" for x in nf], textposition="inside", insidetextanchor="end",
                textfont=dict(color=TINTA, size=11), hovertemplate="%{y}: %{x:.1f} % no formal<extra></extra>")
    fig.update_layout(barmode="stack", bargap=0.3)
    fig.update_xaxes(range=[0, 100], visible=False, fixedrange=True)
    fig = _base(fig, False, alto or 30 + 28 * len(etiquetas), dict(l=8, r=8, t=4, b=4))
    fig.update_yaxes(autorange="reversed", showgrid=False, automargin=True, ticksuffix="  ", fixedrange=True,
                     tickfont=dict(color=_tema(False)["texto"], size=12))
    return fig


def rangos_grupo(etiquetas: list[str], formal: list[dict | None], no_formal: list[dict | None], alto: int | None = None) -> go.Figure:
    """Para cada grupo, dos líneas p10–p90 (formal y no formal) con su mediana. Cada dict: mediana, p10, p90, pocos."""
    fig = go.Figure()
    n = len(etiquetas)
    for serie, color, dy, nombre in ((formal, FORMAL, -0.17, T.LEYENDA_FORMAL), (no_formal, NO_FORMAL, 0.17, T.LEYENDA_NO_FORMAL)):
        xs, ys, mx, my, txt, op = [], [], [], [], [], []
        for i, r in enumerate(serie):
            if not r or r.get("mediana") is None:
                continue
            xs += [r["p10"] / 1e6, r["p90"] / 1e6, None]
            ys += [i + dy, i + dy, None]
            mx.append(r["mediana"] / 1e6)
            my.append(i + dy)
            txt.append(f"{etiquetas[i]} · {nombre}<br>Típico: {D.millones(r['mediana'], corto=True)}<br>"
                       f"80 % entre {D.millones(r['p10'], corto=True)} y {D.millones(r['p90'], corto=True)}"
                       + (" · pocos casos" if r.get("pocos") else ""))
            op.append(0.45 if r.get("pocos") else 1)
        fig.add_scatter(x=xs, y=ys, mode="lines", line=dict(color=color, width=4), opacity=0.55, hoverinfo="skip", showlegend=False)
        fig.add_scatter(x=mx, y=my, mode="markers", name=nombre, marker=dict(size=11, color=color, opacity=op, line=dict(color="#FFFFFF", width=1.5)),
                        text=txt, hovertemplate="%{text}<extra></extra>")
    fig.add_vline(x=D.SALARIO_MINIMO_2025 / 1e6, line=dict(color=ACENTO, width=1, dash="dot"))
    fig = _base(fig, False, alto or 70 + 38 * n, dict(l=8, r=16, t=30, b=40))
    fig.update_yaxes(tickvals=list(range(n)), ticktext=etiquetas, autorange="reversed", showgrid=False, automargin=True,
                     ticksuffix="  ", fixedrange=True, range=[n - 0.5, -0.5], tickfont=dict(color=_tema(False)["texto"], size=12))
    fig.update_xaxes(ticksuffix=" M", tickformat=".1f", title=dict(text="Millones de pesos al mes", font=dict(size=11, color="#66767D")),
                     fixedrange=True, rangemode="tozero")
    fig.update_layout(showlegend=True, legend=dict(orientation="h", y=1.0, yanchor="bottom", x=0, font=dict(size=11)))
    return fig
