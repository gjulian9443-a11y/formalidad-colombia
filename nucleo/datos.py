"""Carga de agregados, formatos y regla de muestra pequeña."""
from __future__ import annotations

import json
from pathlib import Path

import streamlit as st

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "datos"
ASSETS = RAIZ / "assets"

SALARIO_MINIMO_2025 = 1_423_500
VALOR_AMONTONADO = 5_000_000


# ---------------------------------------------------------------------------
# Carga (una vez por proceso)
# ---------------------------------------------------------------------------
@st.cache_resource(show_spinner=False)
def _json(nombre: str) -> dict:
    return json.loads((DATOS / nombre).read_text(encoding="utf-8"))


def inicio() -> dict:
    return _json("agregados_inicio.json")


def preguntas() -> dict:
    return _json("agregados_preguntas.json")


def referencias() -> dict:
    return _json("referencias_simulador.json")


@st.cache_resource(show_spinner=False)
def geojson() -> dict:
    return json.loads((ASSETS / "departamentos.geojson").read_text(encoding="utf-8"))


def notas() -> dict:
    """nota_ingresos, nota_comparabilidad, nota_5_millones."""
    return inicio()["meta"]["textos_para_la_pagina"]


# ---------------------------------------------------------------------------
# Regla de muestra pequeña (casos sin ponderar)
# ---------------------------------------------------------------------------
def estado_muestra(n: int | None) -> str:
    """'oculto' (<30), 'pocos' (30–99) u 'ok' (≥100)."""
    if n is None or n < 30:
        return "oculto"
    return "pocos" if n < 100 else "ok"


def visible(fila: dict, ingreso: bool = False) -> bool:
    """Si la cifra se puede mostrar. Para ingresos se usa n_ingreso."""
    return estado_muestra(fila.get("n_ingreso" if ingreso else "n")) != "oculto"


def pocos(fila: dict, ingreso: bool = False) -> bool:
    return estado_muestra(fila.get("n_ingreso" if ingreso else "n")) == "pocos"


# ---------------------------------------------------------------------------
# Formatos (español de Colombia)
# ---------------------------------------------------------------------------
def _miles(x: float) -> str:
    return f"{x:,.0f}".replace(",", ".")


def pct(x: float | None, dec: int = 0) -> str:
    """59 → '59'; con dec=1 → '58,9'. Sin el signo %."""
    if x is None:
        return "—"
    return f"{x:.{dec}f}".replace(".", ",")


def entero(x: float) -> str:
    return _miles(x)


def cop(x: float | None) -> str:
    """$1.800.000"""
    if x is None:
        return "—"
    return "$" + _miles(x)


def millones(x: float | None, dec: int | None = None, corto: bool = False) -> str:
    """$3,3 M ; $1,42 M ; $870 mil ; 'alrededor de $5 M' (o '≈ $5 M' en gráficas) para el valor amontonado."""
    if x is None:
        return "—"
    if round(x) == VALOR_AMONTONADO:
        return "≈ $5 M" if corto else "alrededor de $5 M"
    if abs(x) < 995_000:                      # menos de un millón: «$870 mil» (más claro que «$0,87 M»)
        return "$" + f"{round(x / 10_000) * 10:,.0f}".replace(",", ".") + " mil"
    m = x / 1_000_000
    if dec is None:
        dec = 1 if abs(m * 10 - round(m * 10)) < 1e-9 else 2
    return "$" + f"{m:.{dec}f}".replace(".", ",") + " M"


def ingreso_texto(x: float | None) -> str:
    """Para frases: añade 'un salario mínimo' cuando la mediana es exactamente ese valor."""
    if x is None:
        return "—"
    if round(x) == SALARIO_MINIMO_2025:
        return f"un salario mínimo ({millones(x, 2)})"
    return millones(x)


def poblacion(x: float) -> str:
    """12.166.582 → '12,2 millones'."""
    if x >= 1_000_000:
        return f"{x/1_000_000:.1f}".replace(".", ",") + " millones"
    return _miles(x)


def por_clave(lista: list[dict], campo: str, valor) -> dict:
    return next(x for x in lista if x[campo] == valor)


# ---------------------------------------------------------------------------
# Métricas de los modelos y auditoría de equidad (copias de Modelos R/insumos_pagina en datos/modelo/)
# ---------------------------------------------------------------------------
@st.cache_resource(show_spinner=False)
def metricas() -> dict:
    return json.loads((DATOS / "modelo" / "metricas_modelos.json").read_text(encoding="utf-8"))


@st.cache_resource(show_spinner=False)
def tabla_modelo(nombre: str) -> list[dict]:
    """Filas de un CSV de datos/modelo/ (números convertidos a float cuando se puede)."""
    import csv
    filas = []
    with open(DATOS / "modelo" / nombre, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            fila = {}
            for k, v in r.items():
                try:
                    fila[k] = float(v)
                except (TypeError, ValueError):
                    fila[k] = v
            filas.append(fila)
    return filas
