"""Formalidad en 7 preguntas: lista a la izquierda y detalle a la derecha.

El contenido (textos con cifras y gráficas) sale de nucleo/relato.py, la misma fuente
del relato de la portada, en versión clara."""
import streamlit as st

from nucleo import datos as D
from nucleo import graficas as G
from nucleo import relato as R
from nucleo import textos as T

PAGINAS = st.session_state["_paginas"]
NUMS = [c["num"] for c in T.CAPITULOS]
TOTAL = len(NUMS)

# Abre en la pregunta que pidió otra página (Inicio pone "02"); si no, en la última vista.
if st.session_state.get("pregunta_activa") in NUMS:
    st.session_state["preg_i"] = NUMS.index(st.session_state.pop("pregunta_activa"))
st.session_state.setdefault("preg_i", 0)


def _leyenda() -> str:
    return (f'<div class="leg"><span><i style="background:{G.FORMAL}"></i>{T.LEYENDA_FORMAL}</span>'
            f'<span><i style="background:{G.NO_FORMAL}"></i>{T.LEYENDA_NO_FORMAL}</span></div>')


def _sub(texto: str) -> None:
    st.html(f'<div class="qsub">{texto}</div>')


def _graf(fig, clave: str) -> None:
    st.plotly_chart(fig, config=G.CONFIG, theme=None, key=clave)


# ---------------------------------------------------------------------------
# Gráficas de cada pregunta (versión clara)
# ---------------------------------------------------------------------------
def _piruleta_departamentos() -> None:
    p2 = D.preguntas()["p02"]
    filas = sorted([d for d in p2["por_departamento"] if D.visible(d)], key=lambda d: -d["pct_formal_pleno"])
    fig = G.piruleta([d["departamento"] + (f" ({T.POCOS_CASOS})" if D.pocos(d) else "") for d in filas],
                     [d["pct_formal_pleno"] for d in filas], referencia=p2["pais_pct_formal_pleno"],
                     apagados=[D.pocos(d) for d in filas], alto=50 + 21 * len(filas))
    _sub(f"{T.PREG_G02_LISTA}. {T.PREG_G02_LISTA_NOTA}")
    _graf(fig, "g_q02_lolli")


def _brechas_html() -> str:
    p6 = D.preguntas()["p06"]
    celdas = ""
    for clave, lista, campo, texto in T.PREG_BRECHAS:
        b = p6[clave]
        grupos = {x[campo]: x for x in p6[lista]}
        a_fila, b_fila = grupos.get(b["grupo_a"], {}), grupos.get(b["grupo_b"], {})
        if not (D.visible(a_fila) and D.visible(b_fila)):
            celdas += f'<div><b class="pc">—</b><span>{texto}</span><small>{T.MUY_POCOS_CASOS}</small></div>'
            continue
        ingreso = ""
        if D.visible(a_fila, ingreso=True) and D.visible(b_fila, ingreso=True):
            tag = f' <span class="tag">{T.POCOS_CASOS}</span>' if (D.pocos(a_fila, True) or D.pocos(b_fila, True)) else ""
            ingreso = (f'<small class="ing">{T.PREG_BRECHA_INGRESO.format(b=D.millones(b_fila["mediana_ingreso"]), a=D.millones(a_fila["mediana_ingreso"]))}'
                       f"{tag}</small>")
        celdas += (f'<div><b class="pc">{D.pct(b["pct_formal_b"])}&nbsp;% vs. {D.pct(b["pct_formal_a"])}&nbsp;%</b>'
                   f"<span>{texto}</span>"
                   f'<small>{T.PREG_BRECHA_PUNTOS.format(pp=D.pct(b["brecha_pp"], 1))}</small>{ingreso}</div>')
    return (f'<div class="qsub">{T.PREG_BRECHA_TITULO}</div><div class="brechas">{celdas}</div>'
            f'<div class="nota-ing">{D.notas()["nota_ingresos"]}</div>')


def _graficas(i: int, num: str) -> None:
    figs = R.figuras(i, oscuro=False)
    if i == 0:
        a, b = st.columns([1, 1.6], vertical_alignment="center")
        with a:
            _sub(T.PREG_G01[0])
            _graf(figs[0], f"g_q{num}_0")
            st.html(_leyenda())
        with b:
            _sub(T.PREG_G01[1])
            _graf(figs[1], f"g_q{num}_1")
    elif i == 1:
        a, b = st.columns([1.15, 1], vertical_alignment="center")
        with a:
            _sub(T.PREG_G02_MAPA)
            figs[0].update_layout(height=560)
            _graf(figs[0], f"g_q{num}_0")
        with b:
            _piruleta_departamentos()
    elif i == 5:
        a, b = st.columns([1.4, 1], vertical_alignment="center")
        with a:
            _graf(figs[0], f"g_q{num}_0")
        with b:
            st.html(_brechas_html())
    elif i == 6:
        a, b = st.columns([1, 1], vertical_alignment="center")
        with a:
            _sub(T.PREG_G07[0])
            _graf(figs[0], f"g_q{num}_0")
        with b:
            _sub(T.PREG_G07[1])
            _graf(figs[1], f"g_q{num}_1")
    else:
        for j, fig in enumerate(figs):
            _graf(fig, f"g_q{num}_{j}")


# ---------------------------------------------------------------------------
# Lista + detalle (fragmento: cambiar de pregunta no recarga toda la página)
# ---------------------------------------------------------------------------
def _ir(i: int) -> None:
    st.session_state["preg_i"] = i
    st.rerun(scope="fragment")


@st.fragment
def siete_preguntas() -> None:
    i = st.session_state["preg_i"]
    caps = R.capitulos(oscuro=False)
    cap = caps[i]

    with st.container(key="q_lay"):
        izq, der = st.columns([1, 3.1])
        with izq:
            with st.container(key="q_lista"):
                for k, c in enumerate(caps):
                    with st.container(key=f"q_on_{k}" if k == i else f"q_item_{k}"):
                        if st.button(f"**{c['num']}** {c['pregunta']}", key=f"q_btn_{k}", width="stretch"):
                            _ir(k)
        with der:
            with st.container(key="card_qd"):
                st.html(f'<div class="qd"><div class="kk">{T.PREG_KICKER.format(n=i + 1, total=TOTAL)}</div>'
                        f'<h2>{cap["pregunta"]}</h2><p class="ans">{cap["respuesta_html"]}</p></div>')
                with st.container(key="q_viz"):
                    st.html(f'<div class="tipo">{cap["grafica"]}</div>')
                    _graficas(i, cap["num"])
                st.html(f'<div class="qd"><div class="kk">{T.RELATO_POR_QUE}</div><p class="why">{cap["por_que_html"]}</p>'
                        f'<div class="src">{cap["fuente_html"]}</div></div>')
                with st.container(key="q_pie", horizontal=True, vertical_alignment="center"):
                    if st.button(cap["boton"] + " →", key="q_cta"):
                        st.session_state["simulador_entrada"] = cap["destino"]
                        st.switch_page(PAGINAS["simulador"])
                    with st.container(key="q_nav", horizontal=True):
                        if st.button(T.PREG_ANTERIOR, key="q_prev", disabled=i == 0):
                            _ir(i - 1)
                        ultima = i == TOTAL - 1
                        if st.button(T.PREG_ULTIMA if ultima else T.PREG_SIGUIENTE, key="q_next", type="primary"):
                            if ultima:
                                st.switch_page(PAGINAS["simulador"])
                            _ir(i + 1)


siete_preguntas()
