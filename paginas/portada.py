"""Portada: primera pantalla oscura (mapa, título, frases, cifras, 4 puertas) y,
al bajar, el relato de los 7 capítulos con su cierre."""
import base64
import json
import re

import streamlit as st

from nucleo import componentes as C
from nucleo import datos as D
from nucleo import graficas as G
from nucleo import relato as R
from nucleo import textos as T

PAGINAS = st.session_state["_paginas"]


@st.cache_resource(show_spinner=False)
def _css() -> str:
    return (D.RAIZ / "nucleo" / "portada.css").read_text(encoding="utf-8")


def ir(destino: str, preset: str | None = None) -> None:
    """Navega a una página o abre el asistente."""
    if destino == "asistente":
        C.dialogo_asistente()
        return
    if preset:
        st.session_state["simulador_entrada"] = preset
    st.switch_page(PAGINAS[destino])


# Fondos: mapa de Colombia arriba y, al bajar por los capítulos, mapas con un departamento destacado
# (concepto de la portada anterior). El JS del índice enciende el fondo que corresponde a cada capítulo.
FONDOS = ["mapa_colombia_oscuro.svg", "mapa_bogota.svg", "mapa_medellin.svg", "mapa_cartagena.svg"]
# Capítulo → fondo (0 Colombia, 1 Bogotá, 2 Antioquia, 3 Bolívar). El 02 nombra a Bogotá como el más formal.
FONDO_CAP = {"01": 0, "02": 1, "03": 2, "04": 3, "05": 1, "06": 2, "07": 3}


@st.cache_resource(show_spinner=False)
def _fondo_uri(nombre: str) -> str:
    """Mapa como data URI. A los de departamento se les quitan la etiqueta y su línea guía
    (quedan el departamento resaltado y el punto naranja) para que no choquen con el texto."""
    svg = (D.RAIZ / "assets" / nombre).read_text(encoding="utf-8")
    if nombre != FONDOS[0]:
        svg = re.sub(r"<text[^>]*>.*?</text>", "", svg)
        svg = re.sub(r'<path d="M[\d.]+ [\d.]+l34 -34h120"[^>]*/>', "", svg)
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode()


_vars = "".join(f"--fondo{i}:url('{_fondo_uri(f)}');" for i, f in enumerate(FONDOS))
st.html(f"<style>{_css()}\n:root{{{_vars}}}</style>"
        + '<div class="cv-bg base"></div>'
        + "".join(f'<div class="cv-bg b{i}{" on" if i == 0 else ""}"></div>' for i in range(len(FONDOS))))

# ---------------------------------------------------------------------------
# Primera pantalla
# ---------------------------------------------------------------------------
cifras = D.inicio()["portada"]
with st.container(key="cv_top"):
    frases = "".join(f"<span>{f}</span>" for f in T.PORTADA_FRASES)
    stats = "".join(f"<div><b>{D.entero(cifras[k])}</b><span>{txt}</span></div>" for k, txt in T.PORTADA_CIFRAS)
    st.html(f'<div class="cv-kick">{T.PORTADA_KICKER}</div><h1 class="cv-title">{T.PORTADA_TITULO}</h1>'
            f'<div class="frases">{frases}</div><div class="cv-stats">{stats}</div>')
    with st.container(key="puertas", horizontal=True):
        for num, titulo, texto, destino in T.PORTADA_PUERTAS:
            with st.container(key=f"puerta_{destino}"):
                st.html(f'<div class="door"><div class="n">{num}</div><h3>{titulo}</h3><p>{texto}</p></div>')
                if destino == "asistente":
                    if st.button(titulo, key="puerta_btn_asistente"):
                        ir("asistente")
                else:
                    st.page_link(PAGINAS[destino], label=titulo)
    with st.container(key="cv_tablero"):
        st.page_link(PAGINAS["inicio"], label=T.PORTADA_TABLERO)
    st.html(f'<div class="cv-scroll">{T.PORTADA_DESLIZA}<i></i></div>')

# ---------------------------------------------------------------------------
# Relato: 7 capítulos
# ---------------------------------------------------------------------------
indice = "".join(f'<a data-cap="{c["num"]}">{c["num"]}</a>' for c in T.CAPITULOS)
st.html(
    f'<nav class="idx" id="fc-idx">{indice}</nav>'
    "<script>(function(){const FONDO = " + json.dumps(FONDO_CAP) + ";"
    """
  const doc = window.parent && window.parent.document ? window.parent.document : document;
  const idx = doc.getElementById('fc-idx') || document.getElementById('fc-idx');
  if (!idx) return;
  const caps = () => [...doc.querySelectorAll('[class*="st-key-cap_"]')];
  idx.querySelectorAll('a').forEach(a => a.onclick = () => {
    const el = doc.querySelector('.st-key-cap_' + a.dataset.cap); if (el) el.scrollIntoView({behavior:'smooth', block:'start'});
  });
  const marcar = () => {
    const h = window.innerHeight; let activo = null;
    caps().forEach(el => { const r = el.getBoundingClientRect(); if (r.top < h * .5 && r.bottom > h * .3) activo = el; });
    const rel = doc.querySelector('.st-key-relato');
    const visible = rel && rel.getBoundingClientRect().top < h * .6 && rel.getBoundingClientRect().bottom > h * .5;
    idx.classList.toggle('on', !!visible && !!activo);
    idx.querySelectorAll('a').forEach(a => a.classList.toggle('on', !!activo && activo.classList.contains('st-key-cap_' + a.dataset.cap)));
    // Fondo: mapa del capítulo activo; mapa de Colombia arriba y en el cierre
    const n = activo && visible ? (FONDO[[...activo.classList].find(c => c.startsWith('st-key-cap_')).slice(11)] || 0) : 0;
    doc.querySelectorAll('.cv-bg').forEach(b => b.classList.toggle('on', b.classList.contains('b' + n)));
  };
  const sc = doc.querySelector('[data-testid="stMain"]') || window;
  sc.addEventListener('scroll', marcar, {passive:true}); window.addEventListener('scroll', marcar, {passive:true});
  setTimeout(marcar, 500);
})();
</script>""",
    unsafe_allow_javascript=True,
)

leyenda = (f'<div class="leg"><span><i style="background:{G.FORMAL}"></i>{T.LEYENDA_FORMAL}</span>'
           f'<span><i style="background:{G.NO_FORMAL}"></i>{T.LEYENDA_NO_FORMAL}</span></div>')

with st.container(key="relato"):
    for i, cap in enumerate(R.capitulos(oscuro=True)):
        with st.container(key=f"cap_{cap['num']}"):
            izq, der = st.columns([0.9, 1.1], vertical_alignment="center")
            with izq:
                st.html(
                    f'<div class="chap"><div class="cnum">{cap["num"]} / 07</div><h2>{cap["pregunta"]}</h2>'
                    f'<p class="big2">{cap["respuesta_html"]}</p>'
                    f'<div class="why-k">{T.RELATO_POR_QUE}</div><p class="why2">{cap["por_que_html"]}</p></div>'
                )
                with st.container(key=f"cta_{cap['num']}"):
                    if st.button(cap["boton"] + " →", key=f"btn_cap_{cap['num']}"):
                        ir("simulador", cap["destino"])
                st.html(f'<div class="src2">{cap["fuente_html"]}</div>')
            with der:
                with st.container(key=f"viz_{cap['num']}"):
                    st.html(f'<div class="tipo">{cap["grafica"]}</div>' + (leyenda if i == 0 else ""))
                    for j, fig in enumerate(R.figuras(i, oscuro=True)):
                        st.plotly_chart(fig, config=G.CONFIG, theme=None, key=f"g_cap_{cap['num']}_{j}")

    # Cierre
    with st.container(key="cierre"):
        st.html(f'<div class="cv-fin"><div class="k">{T.RELATO_CIERRE_KICKER}</div><h2>{T.RELATO_CIERRE_TITULO}</h2>'
                f'<p>{T.RELATO_CIERRE_TEXTO}</p></div>')
        with st.container(key="cierre_botones", horizontal=True):
            for texto, destino in T.RELATO_CIERRE_BOTONES:
                if st.button(texto, key=f"fin_{destino}"):
                    ir(destino)
        st.html(f'<div class="cv-foot">{T.AVISO_ORIENTATIVO}<br>{T.RUTA_HUMANA_TITULO} {C.ruta_humana_enlaces()}'
                f'<br>{T.PIE_FUENTE}</div>')
