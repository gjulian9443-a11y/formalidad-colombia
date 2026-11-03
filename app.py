"""Formalidad en Colombia · página web (Streamlit).

Correr en local:  streamlit run app.py
"""
import streamlit as st

from nucleo import componentes as C
from nucleo import textos as T

st.set_page_config(
    page_title=T.TITULO_NAVEGADOR,
    page_icon="assets/robot.svg",
    layout="wide",
    initial_sidebar_state="expanded",
)
C.cargar_estilos()

PAGINAS = {
    "portada": st.Page("paginas/portada.py", title=T.TITULO_NAVEGADOR, default=True),
    "inicio": st.Page("paginas/inicio.py", title=T.PAGINAS["inicio"][0], url_path="inicio"),
    "preguntas": st.Page("paginas/preguntas.py", title=T.PAGINAS["preguntas"][0], url_path="preguntas"),
    "simulador": st.Page("paginas/simulador.py", title=T.PAGINAS["simulador"][0], url_path="simulador"),
    "explorar": st.Page("paginas/explorar.py", title=T.PAGINAS["explorar"][0], url_path="explorar"),
    "metodologia": st.Page("paginas/metodologia.py", title=T.PAGINAS["metodologia"][0], url_path="como-se-hizo"),
}
st.session_state["_paginas"] = PAGINAS

actual = st.navigation(list(PAGINAS.values()), position="hidden")
activa = next(k for k, p in PAGINAS.items() if p.url_path == actual.url_path)

if activa == "portada":
    # La portada va a pantalla completa, sin barra lateral ni pie del tablero.
    actual.run()
else:
    C.barra_lateral(PAGINAS, activa)
    C.barra_movil(PAGINAS, activa)
    C.barra_superior(activa)
    actual.run()
    C.pie()
    C.boton_asistente()
