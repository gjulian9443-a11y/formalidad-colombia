"""Inicio: tablero con dona y KPIs, mapa y ranking, por dónde empezar, líneas por año y las 6 garantías."""
import streamlit as st

from nucleo import componentes as C
from nucleo import datos as D
from nucleo import graficas as G
from nucleo import textos as T

PAGINAS = st.session_state["_paginas"]
A = D.inicio()
nac = A["nacional_2023_2025"]
nota_ing = D.notas()["nota_ingresos"]


def kpi_ingreso(etiqueta: str, valor: float | None, n_ingreso: int | None) -> str:
    estado = D.estado_muestra(n_ingreso)
    if estado == "oculto" or valor is None:
        cifra = f'<b style="font-size:14px">{T.MUY_POCOS_CASOS}</b>'
    else:
        cifra = f"<b>{D.millones(valor)}</b>" + (f' <span class="tag">{T.POCOS_CASOS}</span>' if estado == "pocos" else "")
    return f'<div class="tile"><span>{etiqueta}</span>{cifra}<small>{T.INICIO_KPI_INGRESO_NOTA}</small></div>'


# ---------------------------------------------------------------------------
# 1. Héroe: dona + texto + KPIs
# ---------------------------------------------------------------------------
with st.container(key="hero"):
    c1, c2 = st.columns([1, 3.4], vertical_alignment="center")
    with c1:
        st.plotly_chart(G.dona(nac["pct_formal_pleno"], alto=200), config=G.CONFIG, theme=None, key="g_ini_dona")
    with c2:
        texto = T.INICIO_HERO_TEXTO.format(pct=D.pct(nac["pct_formal_pleno"]), nf=D.pct(nac["pct_no_formal"]), t=C.termino())
        emp = A["empleados_representados"]
        st.html(
            f'<div class="hero-t"><h2>{T.INICIO_HERO_TITULO}</h2><p>{texto}</p>'
            '<div class="tiles">'
            + kpi_ingreso(T.INICIO_KPI_FORMAL, nac.get("mediana_ingreso_formal"), nac.get("n_ingreso"))
            + kpi_ingreso(T.INICIO_KPI_NO_FORMAL, nac.get("mediana_ingreso_no_formal"), nac.get("n_ingreso"))
            + f'<div class="tile"><span>{T.INICIO_KPI_EMPLEADOS}</span><b>{D.poblacion(emp["promedio_mensual_anio_ref"])}</b>'
              f'<small>{T.INICIO_KPI_EMPLEADOS_NOTA.format(anio=emp["anio_ref"])}</small></div>'
            f'</div><div class="nota-ing" style="margin-top:10px">{nota_ing}</div></div>'
        )

# ---------------------------------------------------------------------------
# 2. Mapa + ranking | Por dónde empezar
# ---------------------------------------------------------------------------
with st.container(key="fila_1"):
    izq, der = st.columns([7, 5])
    with izq:
        with st.container(key="card_mapa"):
            st.html(f'<div class="ch"><h3>{T.INICIO_MAPA_TITULO}</h3><p>{T.INICIO_MAPA_SUB}</p></div>')
            m1, m2 = st.columns([1.15, 1], vertical_alignment="center")
            with m1:
                st.plotly_chart(G.mapa_departamentos(A["por_departamento"], alto=380), config=G.CONFIG, theme=None, key="g_ini_mapa")
            with m2:
                def filas(lista, color):
                    out = ""
                    for d in lista:
                        if not D.visible(d):
                            continue
                        v = d["pct_formal_pleno"]
                        out += (f'<div class="r"><span>{d["departamento"]}</span><span class="bar"><i style="width:{v:.0f}%;'
                                f'background:{color}"></i></span><b>{D.pct(v)}&nbsp;%</b></div>')
                    return out
                rk = A["ranking_departamentos"]
                st.html(f'<div class="rk"><div class="k">{T.INICIO_MAS}</div>{filas(rk["mas_formales"], G.FORMAL)}'
                        f'<div class="k menos">{T.INICIO_MENOS}</div>{filas(rk["menos_formales"], G.NO_FORMAL)}</div>')
                with st.container(key="ver_p02"):
                    if st.button(T.INICIO_MAPA_VER, key="btn_ver_p02"):
                        st.session_state["pregunta_activa"] = "02"
                        st.switch_page(PAGINAS["preguntas"])
    with der:
        with st.container(key="card_empezar"):
            st.html(f'<div class="ch"><h3>{T.INICIO_EMPEZAR_TITULO}</h3><p>{T.INICIO_EMPEZAR_SUB}</p></div>')
            for clave, titulo, texto, destino in T.INICIO_EMPEZAR:
                with st.container(key=f"clic_{clave}"):
                    acento = " acc" if clave == "preguntas" else ""
                    color_ic = "#A3520F" if acento else "#164E63"
                    st.html(f'<div class="go"><span class="ic{acento}">{C.icono(clave, color_ic)}</span>'
                            f'<span><b>{titulo}</b><small>{texto}</small></span>'
                            f'<span class="ar">{C.icono("flecha", "#94A3A8")}</span></div>')
                    if destino == "asistente":
                        if st.button(titulo, key=f"btn_clic_{clave}"):
                            C.dialogo_asistente()
                    else:
                        st.page_link(PAGINAS[destino], label=titulo)

# ---------------------------------------------------------------------------
# 3. Líneas por año | 6 garantías
# ---------------------------------------------------------------------------
with st.container(key="fila_2"):
    izq, der = st.columns([5, 7])
    with izq:
        with st.container(key="card_lineas"):
            st.html(f'<div class="ch"><h3>{T.INICIO_LINEAS_TITULO}</h3><p>{T.INICIO_LINEAS_SUB.format(t=C.termino())}</p></div>')
            st.plotly_chart(G.lineas_anuales(A["serie_anual"]), config=G.CONFIG, theme=None, key="g_ini_lineas")
            st.html(f'<div class="leg"><span><i style="background:{G.FORMAL}"></i>{T.LEYENDA_FORMAL}</span>'
                    f'<span><i style="background:{G.NO_FORMAL}"></i>{T.LEYENDA_NO_FORMAL}</span></div>')
    with der:
        with st.container(key="card_garantias"):
            st.html(f'<div class="ch"><h3>{T.INICIO_GARANTIAS_TITULO}</h3><p>{T.INICIO_GARANTIAS_SUB}</p></div>'
                    + C.garantias_html())
