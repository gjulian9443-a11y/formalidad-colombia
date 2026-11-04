"""Componentes transversales: estilos, barra lateral, barra superior, pie,
las 6 garantías, término emergente y botón del asistente."""
from __future__ import annotations

import base64
from pathlib import Path

import streamlit as st

from nucleo import textos as T

RAIZ = Path(__file__).resolve().parent.parent
ASSETS = RAIZ / "assets"

# Íconos de línea (mismos trazos del prototipo)
ICONOS = {
    "pension": '<path d="M12 3v18M17 7.5c0-1.9-2.2-3-5-3s-5 1.1-5 3 2.2 2.7 5 3.2 5 1.4 5 3.3-2.2 3-5 3-5-1.1-5-3"/>',
    "salud": '<path d="M12 21s-7-4.4-9-9.2C1.6 8.3 3.8 5 7 5c2 0 3.3 1 5 3 1.7-2 3-3 5-3 3.2 0 5.4 3.3 4 6.8C19 16.6 12 21 12 21z"/>',
    "arl": '<path d="M12 3l8 3v6c0 4.5-3.4 8.2-8 9-4.6-.8-8-4.5-8-9V6z"/><path d="M9 12l2 2 4-4"/>',
    "vacaciones": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.4 1.4M17.6 17.6L19 19M5 19l1.4-1.4M17.6 6.4L19 5"/>',
    "cesantias": '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M16 7V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v2M3 12h18"/>',
    "caja": '<path d="M4 10l8-6 8 6M6 9v11h12V9M10 20v-5h4v5"/>',
    "simulador": '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M8 7h8M8 12h2M14 12h2M8 16h2M14 16h2"/>',
    "preguntas": '<circle cx="12" cy="12" r="9"/><path d="M9.5 9a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .9-1 1.6V14M12 17.5v.01"/>',
    "explorar": '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
    "hoja": '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5M12 17v-6M9.5 13.5L12 11l2.5 2.5"/>',
    "flecha": '<path d="M9 6l6 6-6 6"/>',
    "marca": '<rect x="3" y="7" width="18" height="13" rx="2.5"/><path d="M8.5 7V5.5a2 2 0 0 1 2-2h3a2 2 0 0 1 2 2V7"/><path d="M8.8 13.6l2.2 2.2 4.3-4.4"/>',
    "calendario": '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
}


def icono(nombre: str, color: str = "#164E63") -> str:
    """Ícono de línea como <img> (st.html elimina los <svg> en línea)."""
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
        f'stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        f"{ICONOS[nombre]}</svg>"
    )
    return f'<img class="i" alt="" src="data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()}">'


# ---------------------------------------------------------------------------
# Recursos (se leen una sola vez por proceso)
# ---------------------------------------------------------------------------
@st.cache_resource(show_spinner=False)
def _css() -> str:
    return (RAIZ / "nucleo" / "estilos.css").read_text(encoding="utf-8")


@st.cache_resource(show_spinner=False)
def svg_data_uri(nombre: str) -> str:
    datos = (ASSETS / nombre).read_bytes()
    return "data:image/svg+xml;base64," + base64.b64encode(datos).decode()


def cargar_estilos() -> None:
    robot = svg_data_uri("robot.svg")
    mapa = svg_data_uri("mapa_colombia.svg")
    st.html(f"<style>{_css()}\n:root{{--robot:url('{robot}');--mapa-claro:url('{mapa}')}}</style>")


# ---------------------------------------------------------------------------
# Las 6 garantías
# ---------------------------------------------------------------------------
def _lista_garantias_html() -> str:
    filas = "".join(
        f'<span class="fc-gl"><span class="ic">{icono(k)}</span><span><b>{t}</b><small>{d}</small></span></span>'
        for k, t, d in T.GARANTIAS
    )
    # Solo <span> para que pueda ir dentro de un párrafo sin romper el HTML.
    return (
        f'<span class="fc-gpop"><span class="h4">{T.GARANTIAS_TITULO}</span>'
        f'<span class="def">{T.GARANTIAS_DEFINICION}</span>{filas}</span>'
    )


def garantias_html(tres_columnas: bool = False) -> str:
    """Rejilla con las 6 garantías (tarjetas pequeñas)."""
    celdas = "".join(
        f'<div><span class="ic">{icono(k)}</span><span><b>{t}</b>{d}</span></div>'
        for k, t, d in T.GARANTIAS
    )
    return f'<div class="gar6 {"c3" if tres_columnas else ""}">{celdas}</div>'


def termino(texto: str = "formal pleno") -> str:
    """'formal pleno' / '6 garantías' con ventana emergente.

    Escritorio: al pasar el cursor. Celular: al tocar (tabindex da el foco)."""
    return (
        f'<span class="term" tabindex="0">{texto}'
        f'<span class="term-pop">{_lista_garantias_html()}</span></span>'
    )


# ---------------------------------------------------------------------------
# Navegación
# ---------------------------------------------------------------------------
def _enlace(pagina, clave: str, activa: str, sufijo: str) -> None:
    etiqueta, _, _, ic = T.PAGINAS[clave]
    if clave == activa:
        with st.container(key=f"nav_activo{sufijo}"):
            st.page_link(pagina, label=etiqueta, icon=ic, width="stretch" if not sufijo else "content")
    else:
        st.page_link(pagina, label=etiqueta, icon=ic, width="stretch" if not sufijo else "content")


def barra_lateral(paginas: dict, activa: str) -> None:
    with st.sidebar:
        with st.container(key="logo"):
            st.html(f'<div class="fc-logo"><b>{icono("marca", "#FFFFFF")}</b><span>{T.MARCA_NOMBRE}</span></div>')
            st.page_link(paginas["portada"], label=T.MARCA_VOLVER, help=T.MARCA_VOLVER)
        # Enlace visible (además del logo clicable) para volver a la portada
        with st.container(key="volver_portada"):
            st.page_link(paginas["portada"], label=T.MARCA_VOLVER, icon=":material/arrow_back:")
        st.html(f'<div class="fc-sec">{T.SECCION_EXPLORAR}</div>')
        for c in T.PAGINAS_EXPLORAR:
            _enlace(paginas[c], c, activa, "")
        st.html(f'<div class="fc-sec">{T.SECCION_INFO}</div>')
        for c in T.PAGINAS_INFO:
            _enlace(paginas[c], c, activa, "")
        # Asistente: el robot (antes botón flotante) vive aquí, junto con el botón; toda la caja abre el asistente
        with st.container(key="caja_ia"):
            st.html(f'<div class="fc-ia-top"><span class="av"></span><span><b>{T.ASISTENTE_NOMBRE}</b>'
                    f'<small>{T.ASISTENTE_ETIQUETA}</small></span></div><span class="fc-ia-txt">{T.ASISTENTE_CAJA_TEXTO}</span>')
            if st.button(T.ASISTENTE_BOTON, key="ia_lateral", type="primary", width="stretch"):
                dialogo_asistente()


def barra_movil(paginas: dict, activa: str) -> None:
    """En celular la barra lateral pasa a una barra horizontal arriba."""
    with st.container(key="nav_movil", horizontal=True):
        with st.container(key="logo_m"):
            st.html(f'<div class="fc-logo"><b>{icono("marca", "#FFFFFF")}</b></div>')
            st.page_link(paginas["portada"], label=T.MARCA_VOLVER)
        # Único acceso al asistente en celular (en computador está en la barra lateral); va al inicio para que se vea sin deslizar
        if st.button(T.ASISTENTE_NOMBRE, key="ia_movil", icon=":material/smart_toy:"):
            dialogo_asistente()
        st.page_link(paginas["portada"], label=T.MARCA_PORTADA_CORTO, icon=":material/home:")
        for c in T.PAGINAS_EXPLORAR + T.PAGINAS_INFO:
            _enlace(paginas[c], c, activa, "_m")


def barra_superior(activa: str) -> None:
    _, titulo, subtitulo, _ = T.PAGINAS[activa]
    with st.container(key="barra_superior"):
        izq, der = st.columns([3, 2], vertical_alignment="center")
        with izq:
            st.html(f'<div class="fc-top"><h1>{titulo}</h1><p>{subtitulo}</p></div>')
        with der:
            with st.container(key="top_der", horizontal=True):
                with st.popover(T.BOTON_GARANTIAS, icon=":material/verified_user:"):
                    st.html(_lista_garantias_html())
                st.html(f'<div class="fc-per">{icono("calendario", "#66767D")}{T.PERIODO}</div>')


def ruta_humana_enlaces() -> str:
    return (
        f'<a href="{T.URL_SPE}" target="_blank" rel="noopener">{T.ENLACE_SPE}</a> · '
        f'<a href="{T.URL_SENA}" target="_blank" rel="noopener">{T.ENLACE_SENA}</a>'
    )


def ruta_humana_html() -> str:
    """Tarjeta "¿Prefieres hablar con una persona?" (resultado, verificador, Cómo se hizo, asistente)."""
    return (
        f'<div class="ruta"><span class="ic">{icono("preguntas")}</span><div><b>{T.RUTA_HUMANA_TITULO}</b>'
        f"<p>{T.RUTA_HUMANA_TEXTO}</p><p>{ruta_humana_enlaces()}</p>"
        f'<p class="tenue">{T.RUTA_HUMANA_PRESENCIAL}</p></div></div>'
    )


def pie() -> None:
    st.html(
        f'<div class="fc-pie"><div>{T.AVISO_ORIENTATIVO_HTML}</div>'
        f"<div>{T.RUTA_HUMANA_TITULO} {ruta_humana_enlaces()}</div>"
        f'<div class="tenue">{T.PIE_FUENTE} {T.PIE_TESIS}.</div></div>'
    )


# ---------------------------------------------------------------------------
# Asistente (panel en nucleo/asistente.py)
# ---------------------------------------------------------------------------
@st.dialog(T.ASISTENTE_NOMBRE, width="large")
def dialogo_asistente() -> None:
    from nucleo import asistente   # import tardío: carga el modelo y la IA solo cuando se abre el panel
    asistente.panel()


def en_construccion(fase: int, que: str) -> None:
    st.html(f'<div class="fc-obra"><b>{que}</b>{T.EN_CONSTRUCCION.format(fase=fase)}</div>')
