"""
Análisis descriptivo de la base objetivo — Parte 1: panorama general
=======================================================================
Primero de tres scripts que analizan df_ocupados_carac_2023_2025.csv
(salida de limpieza_2023_2025.py: 541,543* trabajadores dependientes,
target e imputaciones ya construidos). Cuenta la primera mitad de la
historia:

  Parte 0 — Radiografía general de Colombia en el mercado laboral
            dependiente, ANTES de dividir por target: cómo se contrata,
            afiliación a seguridad social, y el rango de ingresos.
            Puntos 1-2 sin ponderar (tamaño de muestra / balance de
            clases); puntos 3-7 ponderados (ya describen población).
  Parte 1 — El mapa de la formalidad (empleo_formal_pleno) por variable
            sociodemográfica: edad, sexo, zona, educación, etnia,
            departamento. Todo ponderado.
  Parte 2 — El mapa del ingreso (ingreso_laboral_total) por las mismas
            variables sociodemográficas, más su evolución 2023-2025.
            Todo ponderado, usando MEDIANA (no promedio) por la cola
            larga típica de los ingresos.

(*) la cifra exacta depende del corte vigente en el CSV.

Los otros dos scripts de esta fase:
  analisis_objetivo_empleo.py       — características del empleo y
                                       beneficios × formalidad e ingreso
  analisis_objetivo_percepcion.py   — satisfacción, movilidad y cierre

Este script NO modifica el dataset — solo lee y grafica. La construcción
del dataset (selección, merge, filtro, target, imputación) vive
únicamente en limpieza_2023_2025.py.
"""

import os
import glob
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

# ---------------------------------------------------------------
# Paleta y tipografía — Sistema_Diseño_Visual_Tesis_V01.md
# ---------------------------------------------------------------
BLANCO           = '#FFFFFF'
VINOTINTO        = '#6E1423'
VINOTINTO_OSCURO = '#4A0E1A'
VINOTINTO_CLARO  = '#EAD9DB'
NEGRO_EDITORIAL  = '#111111'
GRIS_CARBON      = '#2C2C2C'
GRIS_MEDIO       = '#5A5A5A'
GRIS_CLARO_UI    = '#888888'
GRIS_FONDO       = '#F0F0F0'

CMAP_VINOTINTO = LinearSegmentedColormap.from_list('vinotinto_seq', [GRIS_FONDO, VINOTINTO])
plt.rcParams['font.family'] = 'Montserrat'  # cae a la fuente por defecto si no está instalada

BASE = r"."
BASE_ANIOS = fr"{BASE}\Base de Años 2023-2025"
GRAFICAS_DIR = os.path.join(BASE, "Documentación", "EDA Formalidad e Ingreso", "01 - Panorama General")
os.makedirs(GRAFICAS_DIR, exist_ok=True)

for _f in glob.glob(os.path.join(GRAFICAS_DIR, "*.png")):
    try:
        os.remove(_f)
    except OSError:
        pass

W = 'factor_expansion'

# =================================================================
# CARGA
# =================================================================
cols_necesarias = [
    'departamento', 'zona', 'factor_expansion', 'mes', 'anio',
    'sexo', 'edad', 'etnia', 'nivel_educativo', 'area_titulo',
    'afiliado_salud', 'regimen_salud',
    'posicion_ocupacional', 'contrato_escrito', 'tipo_contrato',
    'salario_base', 'ingreso_laboral_total',
    'empleo_formal_pleno',
]

df = pd.read_csv(
    fr"{BASE_ANIOS}\df_ocupados_carac_2023_2025.csv",
    usecols=cols_necesarias, low_memory=False,
)
print(f"Cargado: {df.shape[0]:,} filas x {df.shape[1]} columnas")

df['banda_edad'] = pd.cut(
    df['edad'], bins=[-1, 17, 28, 40, 60, 150],
    labels=['0-17', '18-28', '29-40', '41-60', '60+'],
)

REGION = {
    'Atlántico': 'Caribe', 'Bolívar': 'Caribe', 'Cesar': 'Caribe',
    'Córdoba': 'Caribe', 'La Guajira': 'Caribe', 'Magdalena': 'Caribe',
    'Sucre': 'Caribe', 'San Andrés': 'Caribe',
    'Antioquia': 'Andina', 'Bogotá D.C.': 'Andina', 'Boyacá': 'Andina',
    'Caldas': 'Andina', 'Cundinamarca': 'Andina', 'Huila': 'Andina',
    'Norte de Santander': 'Andina', 'Quindío': 'Andina', 'Risaralda': 'Andina',
    'Santander': 'Andina', 'Tolima': 'Andina',
    'Cauca': 'Pacífica', 'Chocó': 'Pacífica', 'Nariño': 'Pacífica',
    'Valle del Cauca': 'Pacífica',
    'Arauca': 'Orinoquía', 'Casanare': 'Orinoquía', 'Meta': 'Orinoquía',
    'Vichada': 'Orinoquía',
    'Amazonas': 'Amazonía', 'Caquetá': 'Amazonía', 'Guainía': 'Amazonía',
    'Guaviare': 'Amazonía', 'Putumayo': 'Amazonía', 'Vaupés': 'Amazonía',
}
df['region'] = df['departamento'].map(REGION)

ANIO_REF = int(df['anio'].max())
print(f"Año de referencia para rankings/snapshots: {ANIO_REF}")

# =================================================================
# HELPERS DE CÁLCULO PONDERADO
# =================================================================

def pct_ponderado_por_grupo(data, mask, group_cols):
    """% ponderado (factor_expansion) de las filas donde mask es True,
    dentro de cada grupo de group_cols."""
    total = data.groupby(group_cols, observed=True)[W].sum()
    positivo = data[mask].groupby(group_cols, observed=True)[W].sum()
    return (positivo.reindex(total.index).fillna(0) / total * 100)


def composicion_ponderada(data, col):
    """% ponderado de cada categoría de col sobre el total de data."""
    pesos = data.groupby(col)[W].sum()
    return (pesos / pesos.sum() * 100).sort_values(ascending=False)


def percentil_ponderado(valores, pesos, q):
    """Percentil ponderado (q entre 0 y 1) — cada observación pesa según
    factor_expansion, no cuenta como 1 unidad."""
    d = pd.DataFrame({'v': valores, 'w': pesos}).dropna()
    d = d.sort_values('v')
    cum = d['w'].cumsum()
    corte = q * d['w'].sum()
    idx = cum.searchsorted(corte)
    idx = min(idx, len(d) - 1)
    return d['v'].iloc[idx]


def mediana_ponderada_por_grupo(data, value_col, group_cols):
    """Mediana ponderada de value_col dentro de cada grupo de group_cols."""
    return data.groupby(group_cols, observed=True)[[value_col, W]].apply(
        lambda g: percentil_ponderado(g[value_col], g[W], 0.5)
    )


def caja_ponderada(valores, pesos):
    """Estadísticos de caja (Q1, mediana, Q3, bigotes P5/P95) ponderados
    por factor_expansion, en el formato que espera matplotlib ax.bxp().
    Se usa P5/P95 en vez de 1.5×IQR para los bigotes porque el ingreso
    tiene una cola larga de outliers reales (no errores) — 1.5×IQR
    dejaría casi todo como "atípico". Sin fliers individuales: un punto
    sin su propio peso no es comparable al resto de la caja."""
    d = pd.DataFrame({'v': valores, 'w': pesos}).dropna()
    if d.empty or d['w'].sum() == 0:
        return None
    return {
        'q1': percentil_ponderado(d['v'], d['w'], 0.25),
        'med': percentil_ponderado(d['v'], d['w'], 0.50),
        'q3': percentil_ponderado(d['v'], d['w'], 0.75),
        'whislo': percentil_ponderado(d['v'], d['w'], 0.05),
        'whishi': percentil_ponderado(d['v'], d['w'], 0.95),
        'fliers': [],
    }


# =================================================================
# HELPERS DE GRÁFICA (línea gráfica oficial)
# =================================================================

def estilo_ejes(ax, eje='y'):
    ax.tick_params(colors=GRIS_MEDIO)
    for spine in ax.spines.values():
        spine.set_visible(False)
    if eje == 'y':
        ax.yaxis.grid(True, color=GRIS_FONDO, alpha=0.9)
    else:
        ax.xaxis.grid(True, color=GRIS_FONDO, alpha=0.9)
    ax.set_axisbelow(True)


def guardar(fig, nombre):
    ruta = os.path.join(GRAFICAS_DIR, nombre)
    fig.tight_layout()
    fig.savefig(ruta, dpi=200, facecolor=BLANCO, bbox_inches='tight')
    plt.close(fig)
    print(f"Gráfica guardada: {ruta}")


def barra_conteo(serie, titulo, xlabel, nombre_archivo, color=VINOTINTO, nota=None):
    fig, ax = plt.subplots(figsize=(7.5, max(3, 0.5 * len(serie) + 1.4)), facecolor=BLANCO)
    ax.set_facecolor(BLANCO)
    y_pos = range(len(serie))
    colores = color if isinstance(color, list) else [color] * len(serie)
    ax.barh(y_pos, serie.values, color=colores, height=0.6)
    for i, v in enumerate(serie.values):
        ax.text(v + max(serie.values) * 0.012, i, f"{v:,.0f}", va='center',
                ha='left', color=GRIS_CARBON, fontsize=10, fontweight='bold')
    ax.set_yticks(list(y_pos))
    ax.set_yticklabels(serie.index, color=GRIS_CARBON, fontsize=10.5)
    ax.invert_yaxis()
    ax.set_xlabel(xlabel, color=GRIS_MEDIO, fontsize=11)
    ax.set_title(titulo, color=NEGRO_EDITORIAL, fontsize=14, fontweight='bold', pad=15, loc='left')
    if nota:
        ax.text(0, -1.0 / max(len(serie), 1), nota, transform=ax.transAxes,
                ha='left', va='top', color=GRIS_CLARO_UI, fontsize=8, style='italic')
    estilo_ejes(ax, eje='x')
    guardar(fig, nombre_archivo)


def barra_composicion(serie, titulo, xlabel, nombre_archivo, top_n=None, nota=None):
    if top_n:
        serie = serie.head(top_n)
    fig, ax = plt.subplots(figsize=(8, 0.55 * len(serie) + 1.5), facecolor=BLANCO)
    ax.set_facecolor(BLANCO)
    y_pos = range(len(serie))
    colores = [VINOTINTO] + [GRIS_CLARO_UI] * (len(serie) - 1)
    ax.barh(y_pos, serie.values, color=colores, height=0.6)
    for i, v in enumerate(serie.values):
        ax.text(v + max(serie.values) * 0.015, i, f"{v:.1f}%", va='center',
                ha='left', color=GRIS_CARBON, fontsize=10, fontweight='bold')
    ax.set_yticks(list(y_pos))
    ax.set_yticklabels(serie.index, color=GRIS_CARBON, fontsize=10.5)
    ax.invert_yaxis()
    ax.set_xlabel(xlabel, color=GRIS_MEDIO, fontsize=11)
    ax.set_title(titulo, color=NEGRO_EDITORIAL, fontsize=14, fontweight='bold', pad=15, loc='left')
    if nota:
        ax.text(0, -1.0 / max(len(serie), 1), nota, transform=ax.transAxes,
                ha='left', va='top', color=GRIS_CLARO_UI, fontsize=8, style='italic')
    estilo_ejes(ax, eje='x')
    guardar(fig, nombre_archivo)


def linea_tiempo(serie, titulo, ylabel, nombre_archivo, formato='{:.1f}%'):
    fig, ax = plt.subplots(figsize=(7.5, 5), facecolor=BLANCO)
    ax.set_facecolor(BLANCO)
    ax.plot(serie.index, serie.values, color=VINOTINTO, marker='o',
            linewidth=2.5, markersize=7)
    for x, y in zip(serie.index, serie.values):
        ax.annotate(formato.format(y), (x, y), textcoords="offset points",
                    xytext=(0, 10), ha='center', color=VINOTINTO,
                    fontsize=11, fontweight='bold')
    ax.set_xticks(list(serie.index))
    ax.set_ylabel(ylabel, color=GRIS_MEDIO, fontsize=11)
    ax.set_title(titulo, color=NEGRO_EDITORIAL, fontsize=15, fontweight='bold', pad=15, loc='left')
    ax.set_ylim(0, serie.values.max() * 1.3)
    estilo_ejes(ax)
    guardar(fig, nombre_archivo)


def linea_tiempo_ingreso_pareada(data_valida, group_col, titulo, nombre_archivo, nota=None):
    """Evolución en el tiempo con DOS líneas: mediana formal pleno vs.
    mediana no formal — no una sola línea combinada."""
    med_f = mediana_ponderada_por_grupo(
        data_valida[data_valida['empleo_formal_pleno'] == 1], 'ingreso_laboral_total', group_col
    )
    med_i = mediana_ponderada_por_grupo(
        data_valida[data_valida['empleo_formal_pleno'] == 0], 'ingreso_laboral_total', group_col
    )
    fig, ax = plt.subplots(figsize=(7.5, 5), facecolor=BLANCO)
    ax.set_facecolor(BLANCO)
    for serie, color, etiqueta in [(med_f, VINOTINTO, 'Empleo formal pleno'),
                                    (med_i, GRIS_CLARO_UI, 'No formal pleno')]:
        ax.plot(serie.index, serie.values, color=color, marker='o', linewidth=2.5,
                markersize=7, label=etiqueta)
        for x, y in zip(serie.index, serie.values):
            ax.annotate(f"${y:,.0f}", (x, y), textcoords="offset points",
                        xytext=(0, 10), ha='center', color=color, fontsize=9.5, fontweight='bold')
    ax.set_xticks(list(med_f.index))
    ax.set_ylabel('Mediana de ingreso ($)', color=GRIS_MEDIO, fontsize=11)
    ax.set_title(titulo, color=NEGRO_EDITORIAL, fontsize=15, fontweight='bold', pad=15, loc='left')
    ax.set_ylim(0, max(med_f.max(), med_i.max()) * 1.25)
    ax.legend(frameon=False, labelcolor=GRIS_CARBON, loc='upper center',
              bbox_to_anchor=(0.5, -0.15), ncol=2, fontsize=9.5)
    if nota:
        ax.text(0.5, -0.28, nota, transform=ax.transAxes, ha='center', va='top',
                color=GRIS_CLARO_UI, fontsize=8.5, style='italic')
    estilo_ejes(ax)
    guardar(fig, nombre_archivo)


def barras_agrupadas_si_no(categorias, pct_si, titulo, ylabel, nombre_archivo, nota=None):
    """Barras verticales agrupadas: % con la condición vs. % sin ella,
    por categoría (ej. banda de edad, sexo, zona)."""
    pct_no = [100 - v for v in pct_si]
    x = range(len(categorias))
    ancho = 0.32
    fig, ax = plt.subplots(figsize=(8, 5.5), facecolor=BLANCO)
    ax.set_facecolor(BLANCO)
    b1 = ax.bar([i - ancho / 2 for i in x], pct_si, width=ancho, color=VINOTINTO, label='Empleo formal pleno')
    b2 = ax.bar([i + ancho / 2 for i in x], pct_no, width=ancho, color=GRIS_CLARO_UI, label='No formal pleno')
    for barras in (b1, b2):
        for b in barras:
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.5,
                    f"{b.get_height():.1f}%", ha='center', va='bottom',
                    color=GRIS_CARBON, fontsize=9, fontweight='bold')
    ax.set_xticks(list(x))
    ax.set_xticklabels(categorias, color=GRIS_CARBON, fontsize=10.5)
    ax.set_ylabel(ylabel, color=GRIS_MEDIO, fontsize=11)
    ax.set_ylim(0, 100)
    ax.set_title(titulo, color=NEGRO_EDITORIAL, fontsize=15, fontweight='bold', pad=15, loc='left')
    ax.legend(frameon=False, labelcolor=GRIS_CARBON, loc='upper center',
              bbox_to_anchor=(0.5, 1.0), ncol=2, fontsize=9.5)
    if nota:
        ax.text(0.5, -0.14, nota, transform=ax.transAxes, ha='center', va='top',
                color=GRIS_CLARO_UI, fontsize=8.5, style='italic')
    estilo_ejes(ax)
    guardar(fig, nombre_archivo)


def ranking_top_bottom(serie, titulo, xlabel, nombre_archivo, top_n=5, formato='{:.1f}%', nota=None):
    serie = serie.dropna().sort_values(ascending=False)
    top = serie.head(top_n)
    bottom = serie.tail(top_n)
    etiquetas = list(top.index) + ['· · ·'] + list(bottom.index)
    valores = list(top.values) + [np.nan] + list(bottom.values)
    colores = [VINOTINTO] * len(top) + [BLANCO] + [GRIS_CLARO_UI] * len(bottom)

    fig, ax = plt.subplots(figsize=(8, 6), facecolor=BLANCO)
    ax.set_facecolor(BLANCO)
    y_pos = range(len(etiquetas))
    valores_plot = [0 if (isinstance(v, float) and np.isnan(v)) else v for v in valores]
    ax.barh(y_pos, valores_plot, color=colores, height=0.6)
    for i, v in enumerate(valores):
        if not (isinstance(v, float) and np.isnan(v)):
            ax.text(v + max(valores_plot) * 0.012, i, formato.format(v), va='center', ha='left',
                    color=GRIS_CARBON, fontsize=10, fontweight='bold')
    ax.set_yticks(list(y_pos))
    ax.set_yticklabels(etiquetas, color=GRIS_CARBON, fontsize=10.5)
    ax.invert_yaxis()
    ax.set_xlabel(xlabel, color=GRIS_MEDIO, fontsize=11)
    ax.set_title(titulo, color=NEGRO_EDITORIAL, fontsize=14, fontweight='bold', pad=15, loc='left')
    if nota:
        ax.text(0, -0.5 / len(etiquetas), nota, transform=ax.transAxes,
                ha='left', va='top', color=GRIS_CLARO_UI, fontsize=8, style='italic')
    estilo_ejes(ax, eje='x')
    guardar(fig, nombre_archivo)


def barra_horizontal_formal_informal(pct_formal, titulo, xlabel, nombre_archivo,
                                      orden='desc', nota=None):
    """Barras horizontales EMPAREJADAS: % formal pleno vs. % no formal,
    una categoría al lado de la otra — no solo el % formal aislado.
    orden='desc' reordena por % formal; orden=None respeta el orden ya
    dado en la serie (para categorías ordinales)."""
    s = pct_formal.dropna()
    if orden == 'desc':
        s = s.sort_values(ascending=False)
    categorias = list(s.index)
    formal_vals = s.values
    informal_vals = 100 - s.values
    n = len(categorias)
    y = np.arange(n)
    h = 0.34

    fig, ax = plt.subplots(figsize=(8.5, max(4.5, 0.62 * n + 1.5)), facecolor=BLANCO)
    ax.set_facecolor(BLANCO)
    ax.barh(y - h / 2, formal_vals, height=h, color=VINOTINTO, label='Empleo formal pleno')
    ax.barh(y + h / 2, informal_vals, height=h, color=GRIS_CLARO_UI, label='No formal pleno')
    for i in range(n):
        ax.text(formal_vals[i] + 1.2, y[i] - h / 2, f"{formal_vals[i]:.1f}%", va='center',
                color=VINOTINTO, fontsize=8.5, fontweight='bold')
        ax.text(informal_vals[i] + 1.2, y[i] + h / 2, f"{informal_vals[i]:.1f}%", va='center',
                color=GRIS_CARBON, fontsize=8.5, fontweight='bold')
    ax.set_yticks(list(y))
    ax.set_yticklabels(categorias, color=GRIS_CARBON, fontsize=10)
    ax.invert_yaxis()
    ax.set_xlim(0, 108)
    ax.set_xlabel(xlabel, color=GRIS_MEDIO, fontsize=11)
    ax.set_title(titulo, color=NEGRO_EDITORIAL, fontsize=14, fontweight='bold', pad=15, loc='left')
    ax.legend(frameon=False, labelcolor=GRIS_CARBON, loc='upper center',
              bbox_to_anchor=(0.5, -0.16), ncol=2, fontsize=9.5)
    if nota:
        ax.text(0, -0.26, nota, transform=ax.transAxes,
                ha='left', va='top', color=GRIS_CLARO_UI, fontsize=8, style='italic')
    estilo_ejes(ax, eje='x')
    guardar(fig, nombre_archivo)


def ranking_top_bottom_formal_informal(pct_formal, titulo, xlabel, nombre_archivo, top_n=5, nota=None):
    """Igual que barra_horizontal_formal_informal pero solo con el top_n
    y bottom_n de la serie (para departamentos, sectores, etc. con
    demasiadas categorías para mostrarlas todas)."""
    s = pct_formal.dropna().sort_values(ascending=False)
    top = s.head(top_n)
    bottom = s.tail(top_n)
    combinado = pd.concat([top, bottom])
    barra_horizontal_formal_informal(
        combinado, titulo, xlabel, nombre_archivo, orden=None,
        nota=nota
    )


def rango_percentiles(p10, p50, p90, minimo, maximo, titulo, nombre_archivo, nota=None):
    """Dot plot horizontal: P10 - mediana - P90, con min/max anotados
    como texto (no como parte de la escala, para no aplastar el rango
    típico con un par de valores extremos)."""
    fig, ax = plt.subplots(figsize=(8, 2.6), facecolor=BLANCO)
    ax.set_facecolor(BLANCO)
    ax.hlines(0, p10, p90, color=GRIS_CLARO_UI, linewidth=4)
    for x, label, color, size in [(p10, 'P10', GRIS_CARBON, 10),
                                   (p50, 'Mediana', VINOTINTO, 12),
                                   (p90, 'P90', GRIS_CARBON, 10)]:
        ax.scatter([x], [0], color=color, s=140 if label == 'Mediana' else 90, zorder=3)
        ax.annotate(f"{label}\n${x:,.0f}", (x, 0), textcoords="offset points",
                    xytext=(0, 18), ha='center', color=color, fontsize=size, fontweight='bold')
    ax.set_ylim(-1, 1.6)
    ax.set_yticks([])
    ax.set_xlabel('Ingreso laboral total ($ mensual)', color=GRIS_MEDIO, fontsize=10)
    ax.set_title(titulo, color=NEGRO_EDITORIAL, fontsize=14, fontweight='bold', pad=10, loc='left')
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.tick_params(colors=GRIS_MEDIO)
    nota_final = (nota or '') + f"\nMínimo observado: ${minimo:,.0f} — Máximo observado: ${maximo:,.0f}."
    ax.text(0, -0.55, nota_final.strip(), transform=ax.transAxes, ha='left', va='top',
            color=GRIS_CLARO_UI, fontsize=8, style='italic')
    guardar(fig, nombre_archivo)


def boxplot_ingreso_formal_informal(data_valida, titulo, nombre_archivo, group_col=None,
                                     categorias=None, nota=None):
    """Boxplot ponderado de ingreso_laboral_total, con una caja 'Formal
    pleno' y una 'No formal' por cada categoría. Si group_col es None,
    dibuja una sola comparación a nivel nacional (2 cajas). Si se pasa
    group_col + categorias (lista ya ordenada, ej. top5+bottom5), dibuja
    un par de cajas por categoría — así se ve el RANGO completo, no solo
    la mediana: alguien con empleo formal puede ganar tanto como alguien
    sin él, lo que cambia es la forma de toda la distribución."""
    if group_col is None:
        categorias = ['Nacional']

    n = len(categorias)
    fig, ax = plt.subplots(figsize=(9, max(3, 0.9 * n + 1.6)), facecolor=BLANCO)
    ax.set_facecolor(BLANCO)
    h = 0.32

    stats_formal, pos_formal = [], []
    stats_informal, pos_informal = [], []
    etiquetas = []

    for i, cat in enumerate(categorias):
        y = n - i
        if group_col is None:
            sub = data_valida
        else:
            sub = data_valida[data_valida[group_col] == cat]
        sub_f = sub[sub['empleo_formal_pleno'] == 1]
        sub_i = sub[sub['empleo_formal_pleno'] == 0]
        st_f = caja_ponderada(sub_f['ingreso_laboral_total'], sub_f[W])
        st_i = caja_ponderada(sub_i['ingreso_laboral_total'], sub_i[W])
        if st_f:
            stats_formal.append(st_f)
            pos_formal.append(y + h / 2)
        if st_i:
            stats_informal.append(st_i)
            pos_informal.append(y - h / 2)
        etiquetas.append(cat)

    if stats_formal:
        ax.bxp(stats_formal, positions=pos_formal, vert=False, widths=h * 0.85,
               patch_artist=True, showfliers=False,
               boxprops=dict(facecolor=VINOTINTO, edgecolor=VINOTINTO_OSCURO),
               medianprops=dict(color=BLANCO, linewidth=1.6),
               whiskerprops=dict(color=VINOTINTO_OSCURO), capprops=dict(color=VINOTINTO_OSCURO))
    if stats_informal:
        ax.bxp(stats_informal, positions=pos_informal, vert=False, widths=h * 0.85,
               patch_artist=True, showfliers=False,
               boxprops=dict(facecolor=GRIS_CLARO_UI, edgecolor=GRIS_MEDIO),
               medianprops=dict(color=BLANCO, linewidth=1.6),
               whiskerprops=dict(color=GRIS_MEDIO), capprops=dict(color=GRIS_MEDIO))

    ax.set_yticks([n - i for i in range(n)])
    ax.set_yticklabels(etiquetas, color=GRIS_CARBON, fontsize=10)
    ax.set_ylim(0.3, n + 0.7)
    ax.set_xlabel('Ingreso laboral total ($ mensual)', color=GRIS_MEDIO, fontsize=11)
    ax.set_title(titulo, color=NEGRO_EDITORIAL, fontsize=14, fontweight='bold', pad=15, loc='left')

    handles = [
        plt.Rectangle((0, 0), 1, 1, facecolor=VINOTINTO, edgecolor=VINOTINTO_OSCURO, label='Empleo formal pleno'),
        plt.Rectangle((0, 0), 1, 1, facecolor=GRIS_CLARO_UI, edgecolor=GRIS_MEDIO, label='No formal pleno'),
    ]
    ax.legend(handles=handles, frameon=False, labelcolor=GRIS_CARBON, loc='upper center',
              bbox_to_anchor=(0.5, -0.5 / max(n, 1) - 0.06 if group_col else -0.14),
              ncol=2, fontsize=9.5)
    nota_final = (nota or '') + '\nCaja = P25-P75 (mediana en el centro); bigotes = P5-P95 ponderados por factor_expansion.'
    ax.text(0, -1.0 / max(n, 1) - 0.14 if group_col else -0.26, nota_final.strip(),
            transform=ax.transAxes, ha='left', va='top', color=GRIS_CLARO_UI, fontsize=8, style='italic')
    estilo_ejes(ax, eje='x')
    guardar(fig, nombre_archivo)


def top_bottom_por_mediana(data_valida, group_col, top_n=5, min_muestra=15, excluir=None):
    """Elige las top_n categorías con mayor y menor mediana ponderada de
    ingreso, filtrando antes por tamaño de muestra mínimo (sin ponderar)
    para no dejar que una categoría con 3 encuestados defina un extremo."""
    excluir = excluir or []
    d = data_valida[~data_valida[group_col].isin(excluir)]
    conteo = d.groupby(group_col, observed=True).size()
    categorias_validas = conteo[conteo >= min_muestra].index
    d = d[d[group_col].isin(categorias_validas)]
    medianas = mediana_ponderada_por_grupo(d, 'ingreso_laboral_total', group_col).dropna().sort_values(ascending=False)
    top = list(medianas.head(top_n).index)
    bottom = list(medianas.tail(top_n).index)
    return top + bottom


def barra_ingreso_pareada(data_valida, group_col, categorias, titulo, nombre_archivo, nota=None):
    """Barras horizontales EMPAREJADAS de mediana de ingreso: una barra
    'Formal pleno' y una 'No formal' por categoría — no una sola mediana
    combinada. `categorias` ya viene en el orden deseado (por mediana
    descendente, o el orden ordinal propio de la variable)."""
    n = len(categorias)
    formal_vals, informal_vals = [], []
    for cat in categorias:
        sub = data_valida[data_valida[group_col] == cat]
        sub_f = sub[sub['empleo_formal_pleno'] == 1]
        sub_i = sub[sub['empleo_formal_pleno'] == 0]
        formal_vals.append(percentil_ponderado(sub_f['ingreso_laboral_total'], sub_f[W], 0.5) if len(sub_f) else np.nan)
        informal_vals.append(percentil_ponderado(sub_i['ingreso_laboral_total'], sub_i[W], 0.5) if len(sub_i) else np.nan)
    formal_vals = np.array(formal_vals, dtype=float)
    informal_vals = np.array(informal_vals, dtype=float)
    max_val = np.nanmax(np.concatenate([formal_vals, informal_vals]))

    y = np.arange(n)
    h = 0.34
    fig, ax = plt.subplots(figsize=(8.5, max(4.5, 0.55 * n + 1.6)), facecolor=BLANCO)
    ax.set_facecolor(BLANCO)
    ax.barh(y - h / 2, np.nan_to_num(formal_vals), height=h, color=VINOTINTO, label='Empleo formal pleno')
    ax.barh(y + h / 2, np.nan_to_num(informal_vals), height=h, color=GRIS_CLARO_UI, label='No formal pleno')
    for i in range(n):
        if not np.isnan(formal_vals[i]):
            ax.text(formal_vals[i] + max_val * 0.012, y[i] - h / 2, f"${formal_vals[i]:,.0f}",
                    va='center', color=VINOTINTO, fontsize=8.5, fontweight='bold')
        if not np.isnan(informal_vals[i]):
            ax.text(informal_vals[i] + max_val * 0.012, y[i] + h / 2, f"${informal_vals[i]:,.0f}",
                    va='center', color=GRIS_CARBON, fontsize=8.5, fontweight='bold')
    ax.set_yticks(list(y))
    ax.set_yticklabels(categorias, color=GRIS_CARBON, fontsize=10)
    ax.invert_yaxis()
    ax.set_xlim(0, max_val * 1.25)
    ax.set_xlabel('Mediana de ingreso ($)', color=GRIS_MEDIO, fontsize=11)
    ax.set_title(titulo, color=NEGRO_EDITORIAL, fontsize=14, fontweight='bold', pad=15, loc='left')
    ax.legend(frameon=False, labelcolor=GRIS_CARBON, loc='upper center',
              bbox_to_anchor=(0.5, -0.16), ncol=2, fontsize=9.5)
    if nota:
        ax.text(0, -0.26, nota, transform=ax.transAxes,
                ha='left', va='top', color=GRIS_CLARO_UI, fontsize=8, style='italic')
    estilo_ejes(ax, eje='x')
    guardar(fig, nombre_archivo)


# =================================================================
# PARTE 0 — RADIOGRAFÍA GENERAL (1-2 sin ponderar, 3-7 ponderados)
# =================================================================

# --- 01: tamaño de muestra por año (sin ponderar) ---
muestra_anio = df.groupby('anio').size()
fig, ax = plt.subplots(figsize=(6.5, 5), facecolor=BLANCO)
ax.set_facecolor(BLANCO)
barras = ax.bar(muestra_anio.index.astype(str), muestra_anio.values, color=VINOTINTO, width=0.5)
for b in barras:
    ax.text(b.get_x() + b.get_width() / 2, b.get_height() + max(muestra_anio.values) * 0.015,
            f"{int(b.get_height()):,}", ha='center', va='bottom', color=GRIS_CARBON,
            fontsize=10.5, fontweight='bold')
ax.set_ylim(0, max(muestra_anio.values) * 1.18)
ax.set_ylabel('Filas (sin ponderar)', color=GRIS_MEDIO, fontsize=11)
ax.set_title('Tamaño de la muestra de trabajadores dependientes, por año',
             color=NEGRO_EDITORIAL, fontsize=14, fontweight='bold', pad=15, loc='left')
estilo_ejes(ax)
guardar(fig, '01_tamano_muestra_por_anio.png')

# --- 02: balance de clases del target (sin ponderar) ---
balance = df['empleo_formal_pleno'].value_counts().rename({0: 'No formal pleno', 1: 'Formal pleno'})
fig, ax = plt.subplots(figsize=(6.5, 5), facecolor=BLANCO)
ax.set_facecolor(BLANCO)
colores_bal = [GRIS_CLARO_UI, VINOTINTO]
barras = ax.bar(balance.index, balance.values, color=colores_bal, width=0.5)
total_bal = balance.sum()
for b in barras:
    pct = b.get_height() / total_bal * 100
    ax.text(b.get_x() + b.get_width() / 2, b.get_height() + total_bal * 0.015,
            f"{int(b.get_height()):,}\n({pct:.1f}%)", ha='center', va='bottom',
            color=GRIS_CARBON, fontsize=10.5, fontweight='bold')
ax.set_ylim(0, max(balance.values) * 1.22)
ax.set_ylabel('Filas (sin ponderar)', color=GRIS_MEDIO, fontsize=11)
ax.set_title('Balance de clases — empleo_formal_pleno',
             color=NEGRO_EDITORIAL, fontsize=14, fontweight='bold', pad=15, loc='left')
estilo_ejes(ax)
guardar(fig, '02_balance_clases_target.png')

# --- 03: tipo de contrato, composición nacional ponderada ---
comp_tipo_contrato = composicion_ponderada(df, 'tipo_contrato')
barra_composicion(
    comp_tipo_contrato,
    'Tipo de contrato — composición nacional', '% de trabajadores dependientes',
    '03_tipo_contrato_nacional.png'
)

# --- 04: contrato escrito vs. verbal, composición nacional ponderada ---
comp_contrato_escrito = composicion_ponderada(df, 'contrato_escrito')
barra_composicion(
    comp_contrato_escrito,
    'Contrato verbal o escrito — composición nacional', '% de trabajadores dependientes',
    '04_contrato_escrito_nacional.png'
)

# --- 05: posición ocupacional, composición nacional ponderada ---
comp_posicion = composicion_ponderada(df, 'posicion_ocupacional')
barra_composicion(
    comp_posicion,
    'Posición ocupacional — composición nacional (dependientes)', '% de trabajadores dependientes',
    '05_posicion_ocupacional_nacional.png'
)

# --- 06: régimen de salud, composición nacional ponderada ---
comp_regimen = composicion_ponderada(df, 'regimen_salud')
barra_composicion(
    comp_regimen,
    'Régimen de salud — composición nacional', '% de trabajadores dependientes',
    '06_regimen_salud_nacional.png',
    nota="Panorama general de afiliación — no se usa como predictor del target más adelante "
         "porque es uno de sus 6 componentes."
)

# --- 07: rango de ingresos (P10 / mediana / P90, min-max) ---
ingreso_valido = df.dropna(subset=['ingreso_laboral_total'])
p10 = percentil_ponderado(ingreso_valido['ingreso_laboral_total'], ingreso_valido[W], 0.10)
p50 = percentil_ponderado(ingreso_valido['ingreso_laboral_total'], ingreso_valido[W], 0.50)
p90 = percentil_ponderado(ingreso_valido['ingreso_laboral_total'], ingreso_valido[W], 0.90)
minimo = ingreso_valido['ingreso_laboral_total'].min()
maximo = ingreso_valido['ingreso_laboral_total'].max()
rango_percentiles(
    p10, p50, p90, minimo, maximo,
    'Ingreso laboral total — rango nacional (ponderado)',
    '07_ingreso_rango_percentiles.png',
    nota='Se usa mediana y percentiles (no promedio) por la cola larga típica de los ingresos; '
         'min/max son valores observados, sensibles a outliers/errores de digitación.'
)

# =================================================================
# PARTE 1 — EL MAPA DE LA FORMALIDAD
# =================================================================

MASK_FORMAL = df['empleo_formal_pleno'] == 1

# --- 08: evolución nacional 2023-2025 ---
formal_tiempo = pct_ponderado_por_grupo(df, MASK_FORMAL, 'anio')
linea_tiempo(formal_tiempo, '% de empleo formal pleno — evolución nacional',
             '% formal pleno', '08_formal_evolucion_tiempo.png')

# --- 09: por grupo etario ---
formal_edad = pct_ponderado_por_grupo(df, MASK_FORMAL, 'banda_edad').dropna()
barras_agrupadas_si_no(
    list(formal_edad.index), list(formal_edad.values),
    '% de empleo formal pleno por grupo etario', '% de trabajadores dependientes',
    '09_formal_por_edad.png'
)

# --- 10: por sexo ---
formal_sexo = pct_ponderado_por_grupo(df, MASK_FORMAL, 'sexo').dropna()
barras_agrupadas_si_no(
    list(formal_sexo.index), list(formal_sexo.values),
    '% de empleo formal pleno por sexo', '% de trabajadores dependientes',
    '10_formal_por_sexo.png'
)

# --- 11: por zona ---
formal_zona = pct_ponderado_por_grupo(df, MASK_FORMAL, 'zona').dropna()
barras_agrupadas_si_no(
    list(formal_zona.index), list(formal_zona.values),
    '% de empleo formal pleno por zona', '% de trabajadores dependientes',
    '11_formal_por_zona.png'
)

# --- 12: por nivel educativo — barras emparejadas formal / no formal ---
formal_educ = pct_ponderado_por_grupo(df, MASK_FORMAL, 'nivel_educativo').dropna()
barra_horizontal_formal_informal(
    formal_educ,
    'Empleo formal pleno vs. no formal, por nivel educativo alcanzado', '% de trabajadores dependientes',
    '12_formal_por_nivel_educativo.png'
)

# --- 13: por etnia — barras emparejadas formal / no formal ---
formal_etnia = pct_ponderado_por_grupo(df, MASK_FORMAL, 'etnia').dropna()
barra_horizontal_formal_informal(
    formal_etnia,
    'Empleo formal pleno vs. no formal, por pertenencia étnica', '% de trabajadores dependientes',
    '13_formal_por_etnia.png'
)

# --- 14: ranking departamentos (año de referencia) — top/bottom emparejado ---
df_ref = df[df['anio'] == ANIO_REF]
formal_dpto = pct_ponderado_por_grupo(df_ref, df_ref['empleo_formal_pleno'] == 1, 'departamento')
ranking_top_bottom_formal_informal(
    formal_dpto,
    f'Empleo formal pleno vs. no formal por departamento — top 5 / bottom 5 ({ANIO_REF})',
    '% de trabajadores dependientes', '14_formal_ranking_departamentos.png',
    nota='Departamentos con poca muestra (ver EDA Pre-Merge, gráfica 02) pueden mostrar '
         'extremos poco representativos — leer con criterio.'
)

# =================================================================
# PARTE 2 — EL MAPA DEL INGRESO (mediana ponderada)
# =================================================================

# --- 15: evolución nacional 2023-2025, formal vs. no formal ---
linea_tiempo_ingreso_pareada(
    ingreso_valido, 'anio',
    'Ingreso laboral total (mediana) — evolución nacional, formal vs. no formal',
    '15_ingreso_evolucion_tiempo.png'
)

# --- 16: por grupo etario, formal vs. no formal ---
orden_edad = [b for b in ['0-17', '18-28', '29-40', '41-60', '60+'] if b in ingreso_valido['banda_edad'].unique()]
barra_ingreso_pareada(
    ingreso_valido, 'banda_edad', orden_edad,
    'Ingreso laboral total (mediana) por grupo etario, formal vs. no formal',
    '16_ingreso_por_edad.png'
)

# --- 17: por sexo, formal vs. no formal ---
categorias_sexo = list(ingreso_valido['sexo'].dropna().unique())
barra_ingreso_pareada(
    ingreso_valido, 'sexo', categorias_sexo,
    'Ingreso laboral total (mediana) por sexo, formal vs. no formal',
    '17_ingreso_por_sexo.png',
    nota='La brecha salarial de género se lee comparando cada color entre sí, no solo el total combinado.'
)

# --- 18: por nivel educativo, formal vs. no formal ---
orden_educ = mediana_ponderada_por_grupo(
    ingreso_valido, 'ingreso_laboral_total', 'nivel_educativo'
).dropna().sort_values(ascending=False).index.tolist()
barra_ingreso_pareada(
    ingreso_valido, 'nivel_educativo', orden_educ,
    'Ingreso laboral total (mediana) por nivel educativo alcanzado, formal vs. no formal',
    '18_ingreso_por_nivel_educativo.png'
)

# --- 19: ranking departamentos (año de referencia), formal vs. no formal ---
ingreso_ref = ingreso_valido[ingreso_valido['anio'] == ANIO_REF]
top_bottom_dpto = top_bottom_por_mediana(ingreso_ref, 'departamento', top_n=5, min_muestra=15)
barra_ingreso_pareada(
    ingreso_ref, 'departamento', top_bottom_dpto,
    f'Ingreso laboral total (mediana) por departamento — top 5 / bottom 5 ({ANIO_REF}), formal vs. no formal',
    '19_ingreso_ranking_departamentos.png',
    nota='Ranking por mediana combinada; departamentos con menos de 15 encuestados quedan fuera '
         'para no dejar que una muestra chica defina un extremo.'
)

# --- 20: boxplot nacional — rango completo de ingreso, formal vs. no formal ---
# La mediana (gráficas 15-19) solo muestra un punto. Acá se ve el RANGO:
# alguien con empleo no formal puede ganar tanto como alguien formal —
# lo que cambia es la forma completa de la distribución, no un tope duro.
boxplot_ingreso_formal_informal(
    ingreso_valido,
    'Rango de ingreso laboral total — empleo formal pleno vs. no formal (nacional)',
    '20_ingreso_boxplot_formal_informal.png',
    nota='Ambos grupos tienen personas que ganan mucho y personas que ganan poco; '
         'lo que cambia es dónde se concentra la mayoría de cada grupo.'
)

# --- 21: boxplot por área de título — top 5 / bottom 5 por mediana, formal vs. no formal ---
# 'Sin título' se excluye porque no es un área de estudio real (es la
# categoría residual de quienes no tienen título formal).
top_bottom_area = top_bottom_por_mediana(
    ingreso_valido, 'area_titulo', top_n=5, min_muestra=15, excluir=['Sin título']
)
boxplot_ingreso_formal_informal(
    ingreso_valido, group_col='area_titulo', categorias=top_bottom_area,
    titulo='Rango de ingreso por área de título — top 5 mejor pagadas / bottom 5 peor pagadas',
    nombre_archivo='21_ingreso_boxplot_area_titulo_top_bottom.png',
    nota='Ranking por mediana combinada (formal + no formal); excluye "Sin título" y áreas con '
         'menos de 15 encuestados. Compara el rango dentro de cada área, no solo el nacional.'
)

print(f"\nListo — 21 gráficas generadas en: {GRAFICAS_DIR}")
