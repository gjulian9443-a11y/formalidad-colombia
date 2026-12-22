"""
Análisis descriptivo — módulo Características Generales (2023-2025)
=====================================================================
Script independiente de limpieza_2023_2025.py. Lee directamente
caracteristicas_2023_2025.csv (salida de pipeline_2023_2025.py, antes
del merge con Ocupados) y cuenta, en gráficas, la historia de "quién
es nuestro universo" antes de pasar al tema laboral:

  Parte 0 — La muestra: cuántas personas se encuestaron, sin ponderar
            (para poder leer con criterio los rankings por departamento
            más adelante — un departamento con poca muestra puede dar
            extremos de 0%/100% que no son un error, ver nota en 03).
  Parte 1 — Radiografía sociodemográfica ponderada: sexo, edad
            (pirámide poblacional), estado civil, etnia, alfabetismo,
            educación y afiliación a salud. Siempre de lo general
            (Colombia) a lo específico (departamento), con evolución
            2023-2025 donde aplica.
  Parte 2 — Cruces: nivel educativo × área de título, área de título
            × sexo — el puente hacia el tema laboral.
  Parte 3 — Mirada regional: mapa de calor por región natural.
  Cierre  — Tarjeta resumen: la fotografía completa del universo.

Decisión metodológica: todos los porcentajes de la Parte 1 en adelante
se calculan ponderados por factor_expansion (FEX_C18), el factor de
expansión de la GEIH. Sin ponderar, los porcentajes reflejarían la
composición de la muestra encuestada, no la de la población colombiana
real — cada persona encuestada representa a un número distinto de
personas según departamento/zona/edad. La Parte 0 es la única sección
que se muestra deliberadamente SIN ponderar: ahí el objetivo es
mostrar el tamaño real de la muestra, no estimar población.

Este script NO modifica ni construye el dataset de trabajo — es
puramente de análisis/visualización. La construcción del dataset final
(selección de variables, merge, filtro, target, imputación) vive
únicamente en limpieza_2023_2025.py.
"""

import os
import json
import glob
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

# ---------------------------------------------------------------
# Paleta y tipografía — Sistema_Diseño_Visual_Tesis_V01.md
# Principio: minimalista, fondo blanco, un solo color de acento
# (vinotinto). Los mapas de calor usan una rampa secuencial
# blanco -> vinotinto en vez de una paleta arcoíris, para no romper
# la regla de "un solo color de acento" del sistema de diseño.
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
CROSSWALKS = fr"{BASE}\Datos Crudos\Crosswalks"
GRAFICAS_DIR = os.path.join(BASE, "Documentación", "EDA Pre-Merge")
os.makedirs(GRAFICAS_DIR, exist_ok=True)

# Se limpia la carpeta antes de regenerar — el guion de gráficas se
# renumeró completo en esta versión, no queremos que queden archivos
# viejos con nombres que ya no existen en este script.
for _f in glob.glob(os.path.join(GRAFICAS_DIR, "*.png")):
    try:
        os.remove(_f)
    except OSError:
        pass  # archivo abierto en otro programa (ej. visor de imágenes) — se sobrescribe igual

W = 'factor_expansion'  # alias corto usado en todo el script

# =================================================================
# CARGA — solo las columnas necesarias para este análisis
# =================================================================
cols_necesarias = {
    'DPTO': 'departamento',
    'CLASE': 'zona',
    'MES': 'mes',
    'PER': 'anio',
    'FEX_C18': 'factor_expansion',
    'P3271': 'sexo',
    'P6040': 'edad',
    'P6070': 'estado_civil',
    'P6080': 'etnia',
    'P6160': 'sabe_leer_escribir',
    'P3042': 'nivel_educativo',
    'P3043S1': 'area_titulo',
    'P6090': 'afiliado_salud',
    'P6100': 'regimen_salud',
}

df = pd.read_csv(
    fr"{BASE_ANIOS}\caracteristicas_2023_2025.csv",
    usecols=list(cols_necesarias.keys()),
    low_memory=False,
)
df = df.rename(columns=cols_necesarias)
print(f"Cargado: {df.shape[0]:,} filas x {df.shape[1]} columnas")

# --- Recodificación (misma que limpieza_2023_2025.py) ---
df['zona'] = df['zona'].map({1: 'Cabecera', 2: 'Resto'})

MAPA_DEPARTAMENTO = {
    5: 'Antioquia', 8: 'Atlántico', 11: 'Bogotá D.C.', 13: 'Bolívar',
    15: 'Boyacá', 17: 'Caldas', 18: 'Caquetá', 19: 'Cauca',
    20: 'Cesar', 23: 'Córdoba', 25: 'Cundinamarca', 27: 'Chocó',
    41: 'Huila', 44: 'La Guajira', 47: 'Magdalena', 50: 'Meta',
    52: 'Nariño', 54: 'Norte de Santander', 63: 'Quindío',
    66: 'Risaralda', 68: 'Santander', 70: 'Sucre', 73: 'Tolima',
    76: 'Valle del Cauca', 81: 'Arauca', 85: 'Casanare',
    86: 'Putumayo', 88: 'San Andrés', 91: 'Amazonas', 94: 'Guainía',
    95: 'Guaviare', 97: 'Vaupés', 99: 'Vichada',
}
df['departamento'] = df['departamento'].map(MAPA_DEPARTAMENTO)

# Regiones naturales de Colombia — para la mirada regional (Parte 3)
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

df['sexo'] = df['sexo'].map({1: 'Masculino', 2: 'Femenino'})

df['estado_civil'] = df['estado_civil'].map({
    1: 'Unión libre < 2 años', 2: 'Unión libre ≥ 2 años', 3: 'Casado(a)',
    4: 'Separado(a) / divorciado(a)', 5: 'Viudo(a)', 6: 'Soltero(a)',
})

df['etnia'] = df['etnia'].map({
    1: 'Indígena', 2: 'Gitano (Rom)', 3: 'Raizal del archipiélago',
    4: 'Palenquero', 5: 'Negro / afrodescendiente', 6: 'Ninguno',
})

df['sabe_leer_escribir'] = df['sabe_leer_escribir'].map({1: 'Sí', 2: 'No'})

df['nivel_educativo'] = df['nivel_educativo'].map({
    1: 'Ninguno', 2: 'Preescolar', 3: 'Básica primaria', 4: 'Básica secundaria',
    5: 'Media académica', 6: 'Media técnica', 7: 'Normalista',
    8: 'Técnica profesional', 9: 'Tecnológica', 10: 'Universitaria',
    11: 'Especialización', 12: 'Maestría', 13: 'Doctorado',
    99: 'No sabe / No informa',
})

df['afiliado_salud'] = df['afiliado_salud'].map({1: 'Sí', 2: 'No', 9: 'No sabe'})
df['regimen_salud'] = df['regimen_salud'].map({
    1: 'Contributivo', 2: 'Especial', 3: 'Subsidiado', 9: 'No sabe',
})

# --- Decodificación de area_titulo con el índice CINE-F (igual que limpieza) ---
df_cine = pd.read_excel(
    fr"{CROSSWALKS}\indice-CINE-F-2013-AC-2024.xlsx",
    sheet_name='INDICE_CINE_F', header=3,
)
df_cine.columns = ['codigo', 'descripcion']
df_cine = df_cine.dropna(subset=['codigo'])
df_cine['codigo'] = df_cine['codigo'].astype(str).str.strip()
df_cine['descripcion'] = df_cine['descripcion'].astype(str).str.strip()
df_cine = df_cine[df_cine['codigo'].str.match(r'^\d{4}$')]
mapa_cine = df_cine.drop_duplicates('codigo', keep='first').set_index('codigo')['descripcion'].to_dict()

df['area_titulo'] = (
    df['area_titulo'].dropna().astype(int).astype(str).str.zfill(4).map(mapa_cine)
)

# --- Grupos etarios (para la pirámide poblacional) ---
df['banda_edad'] = pd.cut(
    df['edad'], bins=[-1, 17, 28, 40, 60, 150],
    labels=['0-17', '18-28', '29-40', '41-60', '60+'],
)

NIVELES_SUPERIOR = [
    'Técnica profesional', 'Tecnológica', 'Universitaria',
    'Especialización', 'Maestría', 'Doctorado',
]
ANIO_REF = int(df['anio'].max())
df_ref = df[df['anio'] == ANIO_REF]
print(f"Año de referencia para rankings/snapshots: {ANIO_REF}")

# =================================================================
# HELPERS DE CÁLCULO PONDERADO
# =================================================================

def pct_ponderado_por_grupo(data, mask, group_cols):
    """% ponderado (factor_expansion) de las filas donde mask es True,
    dentro de cada grupo de group_cols."""
    total = data.groupby(group_cols)[W].sum()
    positivo = data[mask].groupby(group_cols)[W].sum()
    return (positivo.reindex(total.index).fillna(0) / total * 100)


def composicion_ponderada(data, col):
    """% ponderado de cada categoría de col sobre el total de data."""
    pesos = data.groupby(col)[W].sum()
    return (pesos / pesos.sum() * 100).sort_values(ascending=False)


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


def barra_conteo(serie, titulo, xlabel, nombre_archivo, color=VINOTINTO):
    """Barra horizontal de conteos simples (sin ponderar) — Parte 0."""
    fig, ax = plt.subplots(figsize=(8, max(3, 0.32 * len(serie) + 1.2)), facecolor=BLANCO)
    ax.set_facecolor(BLANCO)
    y_pos = range(len(serie))
    ax.barh(y_pos, serie.values, color=color, height=0.65)
    for i, v in enumerate(serie.values):
        ax.text(v + serie.values.max() * 0.012, i, f"{v:,.0f}", va='center',
                ha='left', color=GRIS_CARBON, fontsize=9.5, fontweight='bold')
    ax.set_yticks(list(y_pos))
    ax.set_yticklabels(serie.index, color=GRIS_CARBON, fontsize=10)
    ax.invert_yaxis()
    ax.set_xlabel(xlabel, color=GRIS_MEDIO, fontsize=11)
    ax.set_title(titulo, color=NEGRO_EDITORIAL, fontsize=14, fontweight='bold', pad=15, loc='left')
    estilo_ejes(ax, eje='x')
    guardar(fig, nombre_archivo)


def linea_tiempo_nacional(serie, titulo, ylabel, nombre_archivo):
    fig, ax = plt.subplots(figsize=(7.5, 5), facecolor=BLANCO)
    ax.set_facecolor(BLANCO)
    ax.plot(serie.index, serie.values, color=VINOTINTO, marker='o',
            linewidth=2.5, markersize=7)
    for x, y in zip(serie.index, serie.values):
        ax.annotate(f"{y:.1f}%", (x, y), textcoords="offset points",
                    xytext=(0, 10), ha='center', color=VINOTINTO,
                    fontsize=11, fontweight='bold')
    ax.set_xticks(list(serie.index))
    ax.set_ylabel(ylabel, color=GRIS_MEDIO, fontsize=11)
    ax.set_title(titulo, color=NEGRO_EDITORIAL, fontsize=15, fontweight='bold',
                 pad=15, loc='left')
    ax.set_ylim(0, min(100, serie.values.max() * 1.3))
    estilo_ejes(ax)
    guardar(fig, nombre_archivo)


def linea_tiempo_por_grupo(tabla, titulo, ylabel, nombre_archivo,
                            colores=(VINOTINTO, GRIS_CLARO_UI)):
    fig, ax = plt.subplots(figsize=(7.5, 5), facecolor=BLANCO)
    ax.set_facecolor(BLANCO)
    for (col, color) in zip(tabla.columns, colores):
        ax.plot(tabla.index, tabla[col], color=color, marker='o',
                linewidth=2.5, markersize=7, label=col)
        for x, y in zip(tabla.index, tabla[col]):
            ax.annotate(f"{y:.1f}%", (x, y), textcoords="offset points",
                        xytext=(0, 10), ha='center', color=color,
                        fontsize=10, fontweight='bold')
    ax.set_xticks(list(tabla.index))
    ax.set_ylabel(ylabel, color=GRIS_MEDIO, fontsize=11)
    ax.set_title(titulo, color=NEGRO_EDITORIAL, fontsize=15, fontweight='bold',
                 pad=15, loc='left')
    ax.set_ylim(0, min(100, tabla.values.max() * 1.35))
    ax.legend(frameon=False, labelcolor=GRIS_CARBON, loc='upper center',
              bbox_to_anchor=(0.5, 1.0), ncol=len(tabla.columns), fontsize=9.5)
    estilo_ejes(ax)
    guardar(fig, nombre_archivo)


def ranking_top_bottom(serie, titulo, ylabel, nombre_archivo, top_n=5, nota=None):
    """Barra horizontal con los top_n más altos y top_n más bajos de una
    serie (índice = departamento, valores = % ponderado)."""
    serie = serie.dropna().sort_values(ascending=False)
    top = serie.head(top_n)
    bottom = serie.tail(top_n)
    etiquetas = list(top.index) + ['· · ·'] + list(bottom.index)
    valores = list(top.values) + [np.nan] + list(bottom.values)
    colores = [VINOTINTO] * len(top) + [BLANCO] + [GRIS_CLARO_UI] * len(bottom)

    fig, ax = plt.subplots(figsize=(8, 6), facecolor=BLANCO)
    ax.set_facecolor(BLANCO)
    y_pos = range(len(etiquetas))
    valores_plot = [0 if np.isnan(v) else v for v in valores]
    ax.barh(y_pos, valores_plot, color=colores, height=0.6)
    for i, v in enumerate(valores):
        if not np.isnan(v):
            ax.text(v + 0.6, i, f"{v:.1f}%", va='center', ha='left',
                    color=GRIS_CARBON, fontsize=10, fontweight='bold')
    ax.set_yticks(list(y_pos))
    ax.set_yticklabels(etiquetas, color=GRIS_CARBON, fontsize=10.5)
    ax.invert_yaxis()
    ax.set_xlabel(ylabel, color=GRIS_MEDIO, fontsize=11)
    ax.set_title(titulo, color=NEGRO_EDITORIAL, fontsize=14, fontweight='bold',
                 pad=15, loc='left')
    if nota:
        ax.text(0, -0.5 / len(etiquetas), nota, transform=ax.transAxes,
                ha='left', va='top', color=GRIS_CLARO_UI, fontsize=8, style='italic')
    estilo_ejes(ax, eje='x')
    guardar(fig, nombre_archivo)


def barra_composicion(serie, titulo, ylabel, nombre_archivo, top_n=None):
    """Barra horizontal de composición (%) — serie ya ordenada desc."""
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
    ax.set_xlabel(ylabel, color=GRIS_MEDIO, fontsize=11)
    ax.set_title(titulo, color=NEGRO_EDITORIAL, fontsize=14, fontweight='bold',
                 pad=15, loc='left')
    estilo_ejes(ax, eje='x')
    guardar(fig, nombre_archivo)


def barra_agrupada(tabla, titulo, ylabel, nombre_archivo, colores=(VINOTINTO, GRIS_CLARO_UI)):
    """Barras verticales agrupadas — tabla con columnas = grupos (ej. sexo)."""
    categorias = tabla.index.tolist()
    x = np.arange(len(categorias))
    ancho = 0.8 / len(tabla.columns)
    fig, ax = plt.subplots(figsize=(max(8, 0.9 * len(categorias) + 3), 5.5), facecolor=BLANCO)
    ax.set_facecolor(BLANCO)
    for i, (col, color) in enumerate(zip(tabla.columns, colores)):
        offset = (i - (len(tabla.columns) - 1) / 2) * ancho
        barras = ax.bar(x + offset, tabla[col], width=ancho, color=color, label=col)
        for b in barras:
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.4,
                    f"{b.get_height():.1f}%", ha='center', va='bottom',
                    color=GRIS_CARBON, fontsize=8.5, fontweight='bold', rotation=0)
    ax.set_xticks(x)
    ax.set_xticklabels(categorias, color=GRIS_CARBON, fontsize=9.5, rotation=20, ha='right')
    ax.set_ylabel(ylabel, color=GRIS_MEDIO, fontsize=11)
    ax.set_title(titulo, color=NEGRO_EDITORIAL, fontsize=14, fontweight='bold', pad=15, loc='left')
    ax.legend(frameon=False, labelcolor=GRIS_CARBON, loc='upper right')
    estilo_ejes(ax)
    guardar(fig, nombre_archivo)


def barra_apilada_100(tabla, titulo, ylabel, nombre_archivo):
    """Barras verticales apiladas al 100% — tabla index=anio, columnas=categorías."""
    fig, ax = plt.subplots(figsize=(7, 5.5), facecolor=BLANCO)
    ax.set_facecolor(BLANCO)
    colores = [CMAP_VINOTINTO(i) for i in np.linspace(0.25, 1, tabla.shape[1])]
    abajo = np.zeros(len(tabla))
    for col, color in zip(tabla.columns, colores):
        barras = ax.bar(tabla.index.astype(str), tabla[col], bottom=abajo, color=color,
                         width=0.55, label=col)
        for b, base, val in zip(barras, abajo, tabla[col]):
            if val > 3:
                ax.text(b.get_x() + b.get_width() / 2, base + val / 2, f"{val:.0f}%",
                        ha='center', va='center', fontsize=8.5, fontweight='bold',
                        color=BLANCO if val > 20 else GRIS_CARBON)
        abajo += tabla[col].values
    ax.set_ylabel(ylabel, color=GRIS_MEDIO, fontsize=11)
    ax.set_title(titulo, color=NEGRO_EDITORIAL, fontsize=14, fontweight='bold', pad=15, loc='left')
    ax.set_ylim(0, 100)
    ax.legend(frameon=False, labelcolor=GRIS_CARBON, loc='upper center',
              bbox_to_anchor=(0.5, -0.12), ncol=3, fontsize=8.5)
    ax.tick_params(colors=GRIS_MEDIO)
    for spine in ax.spines.values():
        spine.set_visible(False)
    guardar(fig, nombre_archivo)


def piramide_poblacional(tabla_pct, titulo, nombre_archivo, ax=None, fig=None):
    """tabla_pct: index=banda_edad (ordenada joven->viejo), columnas=['Masculino','Femenino']
    con % sobre el total de esa población (hombres+mujeres suman 100%)."""
    standalone = ax is None
    if standalone:
        fig, ax = plt.subplots(figsize=(7, 5.5), facecolor=BLANCO)
    ax.set_facecolor(BLANCO)
    bandas = tabla_pct.index.tolist()
    y_pos = np.arange(len(bandas))
    ax.barh(y_pos, -tabla_pct['Masculino'], color=GRIS_CLARO_UI, height=0.7, label='Masculino')
    ax.barh(y_pos, tabla_pct['Femenino'], color=VINOTINTO, height=0.7, label='Femenino')
    for i in y_pos:
        ax.text(-tabla_pct['Masculino'].iloc[i] - 0.3, i, f"{tabla_pct['Masculino'].iloc[i]:.1f}%",
                va='center', ha='right', color=GRIS_CARBON, fontsize=9, fontweight='bold')
        ax.text(tabla_pct['Femenino'].iloc[i] + 0.3, i, f"{tabla_pct['Femenino'].iloc[i]:.1f}%",
                va='center', ha='left', color=VINOTINTO, fontsize=9, fontweight='bold')
    ax.set_yticks(y_pos)
    ax.set_yticklabels(bandas, color=GRIS_CARBON, fontsize=10.5)
    maxv = max(tabla_pct['Masculino'].max(), tabla_pct['Femenino'].max()) * 1.35
    ax.set_xlim(-maxv, maxv)
    ax.set_xticks([])
    ax.set_title(titulo, color=NEGRO_EDITORIAL, fontsize=13, fontweight='bold', pad=12, loc='left')
    ax.axvline(0, color=GRIS_MEDIO, linewidth=0.8)
    for spine in ax.spines.values():
        spine.set_visible(False)
    if standalone:
        ax.legend(frameon=False, labelcolor=GRIS_CARBON, loc='lower right', fontsize=9)
        guardar(fig, nombre_archivo)
    return fig, ax


def mapa_calor(matriz, titulo, nombre_archivo, cbar_label='%', fmt='{:.1f}'):
    fig, ax = plt.subplots(
        figsize=(max(7, 0.9 * matriz.shape[1] + 2), max(4, 0.55 * matriz.shape[0] + 1.5)),
        facecolor=BLANCO,
    )
    im = ax.imshow(matriz.values, cmap=CMAP_VINOTINTO, aspect='auto')
    ax.set_xticks(range(matriz.shape[1]))
    ax.set_xticklabels(matriz.columns, rotation=35, ha='right', color=GRIS_CARBON, fontsize=9.5)
    ax.set_yticks(range(matriz.shape[0]))
    ax.set_yticklabels(matriz.index, color=GRIS_CARBON, fontsize=9.5)
    vmax = np.nanmax(matriz.values)
    for i in range(matriz.shape[0]):
        for j in range(matriz.shape[1]):
            v = matriz.values[i, j]
            if np.isnan(v):
                continue
            color_texto = BLANCO if v > vmax * 0.55 else GRIS_CARBON
            ax.text(j, i, fmt.format(v), ha='center', va='center',
                    color=color_texto, fontsize=9, fontweight='bold')
    ax.set_title(titulo, color=NEGRO_EDITORIAL, fontsize=14, fontweight='bold', pad=15, loc='left')
    for spine in ax.spines.values():
        spine.set_visible(False)
    cbar = fig.colorbar(im, ax=ax, shrink=0.75)
    cbar.ax.tick_params(colors=GRIS_MEDIO, labelsize=8.5)
    cbar.set_label(cbar_label, color=GRIS_MEDIO, fontsize=9.5)
    cbar.outline.set_visible(False)
    guardar(fig, nombre_archivo)


# =================================================================
# 00 — EMBUDO DE FILAS DEL PIPELINE (métricas de limpieza_2023_2025.py)
# =================================================================
ruta_metricas = os.path.join(GRAFICAS_DIR.replace("EDA Pre-Merge", "Pipeline Inicial"),
                              "metricas_embudo.json")
if os.path.exists(ruta_metricas):
    with open(ruta_metricas, encoding='utf-8') as f:
        m = json.load(f)
    etapas = ['Características\ngenerales', 'Ocupados', 'Después\ndel merge',
              'Trabajadores\ndependientes']
    valores = [m['caracteristicas_generales'], m['ocupados'],
               m['despues_del_merge'], m['trabajadores_dependientes']]
    colores_barras = [GRIS_CLARO_UI, GRIS_CLARO_UI, GRIS_CLARO_UI, VINOTINTO]
    fig, ax = plt.subplots(figsize=(9, 5.5), facecolor=BLANCO)
    ax.set_facecolor(BLANCO)
    y_pos = range(len(etapas))
    ax.barh(y_pos, valores, color=colores_barras, height=0.6)
    for i, v in enumerate(valores):
        ax.text(v + max(valores) * 0.015, i, f"{v:,}", va='center', ha='left',
                color=GRIS_CARBON, fontsize=12, fontweight='bold')
    ax.set_yticks(list(y_pos))
    ax.set_yticklabels(etapas, color=GRIS_CARBON, fontsize=11)
    ax.invert_yaxis()
    ax.set_xlabel('Filas', color=GRIS_MEDIO, fontsize=11)
    ax.set_title('Embudo de datos del pipeline GEIH 2023-2025', color=NEGRO_EDITORIAL,
                 fontsize=15, fontweight='bold', pad=15, loc='left')
    estilo_ejes(ax, eje='x')
    guardar(fig, "00_embudo_filas_pipeline.png")
else:
    print(f"\nAVISO: no se encontró {ruta_metricas}. Corre limpieza_2023_2025.py "
          f"primero para generar las métricas del embudo.")

# =================================================================
# PARTE 0 — NUESTRO UNIVERSO: LA MUESTRA (sin ponderar)
# =================================================================

# 01 — personas encuestadas por año
conteo_anio = df.groupby('anio').size()
fig, ax = plt.subplots(figsize=(6.5, 5), facecolor=BLANCO)
ax.set_facecolor(BLANCO)
ax.bar(conteo_anio.index.astype(str), conteo_anio.values, color=VINOTINTO, width=0.5)
for x, v in zip(conteo_anio.index.astype(str), conteo_anio.values):
    ax.text(x, v + conteo_anio.max() * 0.015, f"{v:,}", ha='center', va='bottom',
            color=GRIS_CARBON, fontsize=11, fontweight='bold')
ax.set_ylabel('Personas encuestadas', color=GRIS_MEDIO, fontsize=11)
ax.set_title('Tamaño de la muestra GEIH por año', color=NEGRO_EDITORIAL,
             fontsize=15, fontweight='bold', pad=15, loc='left')
estilo_ejes(ax)
guardar(fig, "01_muestra_por_anio.png")

# 02 — personas encuestadas por departamento (año de referencia)
conteo_dpto = df_ref.groupby('departamento').size().sort_values(ascending=False)
barra_conteo(
    conteo_dpto, f'Tamaño de la muestra por departamento ({ANIO_REF})',
    'Personas encuestadas', '02_muestra_por_departamento.png', color=GRIS_CLARO_UI
)

# 03 — composición de la muestra por sexo
conteo_sexo = df_ref.groupby('sexo').size()
fig, ax = plt.subplots(figsize=(5.5, 5), facecolor=BLANCO)
ax.set_facecolor(BLANCO)
colores = [VINOTINTO, GRIS_CLARO_UI]
ax.bar(conteo_sexo.index, conteo_sexo.values, color=colores, width=0.5)
for x, v in zip(conteo_sexo.index, conteo_sexo.values):
    ax.text(x, v + conteo_sexo.max() * 0.015, f"{v:,}", ha='center', va='bottom',
            color=GRIS_CARBON, fontsize=11, fontweight='bold')
ax.set_ylabel('Personas encuestadas', color=GRIS_MEDIO, fontsize=11)
ax.set_title(f'Composición de la muestra por sexo ({ANIO_REF})', color=NEGRO_EDITORIAL,
             fontsize=14, fontweight='bold', pad=15, loc='left')
estilo_ejes(ax)
guardar(fig, "03_muestra_composicion_sexo.png")
print(
    "\nNota metodológica clave: los departamentos con menos muestra (Vaupés, "
    "Guainía, San Andrés...) pueden mostrar más adelante rankings con 100% o 0% "
    "exacto. No es un error — es que con pocas observaciones, un solo caso "
    "distinto ya cambia el resultado varios puntos. Ver gráfica 02."
)

# =================================================================
# PARTE 1 — RADIOGRAFÍA SOCIODEMOGRÁFICA (ponderada)
# =================================================================

# --- Sexo ---
# 04 — % mujeres vs hombres en el tiempo (para confirmar que no hay
# sesgo muestral fuerte entre 2023 y 2025)
tabla = pct_ponderado_por_grupo(df, df['sexo'] == 'Femenino', ['anio'])
tabla = pd.DataFrame({'Femenino': tabla, 'Masculino': 100 - tabla})
linea_tiempo_por_grupo(
    tabla, 'Composición por sexo de Colombia (2023-2025)',
    '% de la población', '04_sexo_nacional_tiempo.png'
)

# --- Edad: pirámide poblacional ---
BANDAS = ['0-17', '18-28', '29-40', '41-60', '60+']


def tabla_piramide(data):
    tab = data.groupby(['banda_edad', 'sexo'], observed=True)[W].sum().unstack('sexo')
    tab = tab.reindex(BANDAS)
    return tab.div(tab.values.sum()) * 100


# 05 — pirámide poblacional nacional
piramide_poblacional(
    tabla_piramide(df_ref),
    f'Pirámide poblacional de Colombia ({ANIO_REF})',
    '05_piramide_poblacional_nacional.png'
)

# 06 — comparación: Bogotá vs. el departamento con población más joven
pct_menores_29 = pct_ponderado_por_grupo(
    df_ref, df_ref['banda_edad'].isin(['0-17', '18-28']), ['departamento']
)
dpto_joven = pct_menores_29.drop('Bogotá D.C.', errors='ignore').idxmax()
fig, axes = plt.subplots(1, 2, figsize=(13, 5.5), facecolor=BLANCO)
piramide_poblacional(tabla_piramide(df_ref[df_ref['departamento'] == 'Bogotá D.C.']),
                      'Bogotá D.C.', None, ax=axes[0], fig=fig)
piramide_poblacional(tabla_piramide(df_ref[df_ref['departamento'] == dpto_joven]),
                      dpto_joven, None, ax=axes[1], fig=fig)
handles, labels = axes[1].get_legend_handles_labels()
fig.legend(handles, labels, loc='upper center', bbox_to_anchor=(0.5, 1.02),
           ncol=2, frameon=False, labelcolor=GRIS_CARBON, fontsize=10)
fig.suptitle(f'Estructura etaria: capital vs. el departamento más joven ({ANIO_REF})',
             color=NEGRO_EDITORIAL, fontsize=14, fontweight='bold', x=0.02, ha='left', y=1.08)
guardar(fig, "06_piramide_bogota_vs_departamento_joven.png")

# --- Estado civil ---
# 07 — composición nacional y evolución 2023-2025 (barras 100% apiladas)
orden_estado_civil = (
    composicion_ponderada(df_ref.dropna(subset=['estado_civil']), 'estado_civil').index.tolist()
)
tabla = (
    df.dropna(subset=['estado_civil'])
    .groupby(['anio', 'estado_civil'])[W].sum()
    .unstack('estado_civil')[orden_estado_civil]
)
tabla = tabla.div(tabla.sum(axis=1), axis=0) * 100
barra_apilada_100(
    tabla, 'Estado civil de Colombia: composición y evolución (2023-2025)',
    '% de la población', '07_estado_civil_nacional_tiempo.png'
)

# 08 — estado civil por sexo (año de referencia)
tabla_sexo = (
    df_ref.dropna(subset=['estado_civil']).groupby(['estado_civil', 'sexo'])[W].sum().unstack('sexo')
)
tabla_sexo = tabla_sexo.div(tabla_sexo.sum(axis=0), axis=1) * 100
tabla_sexo = tabla_sexo.reindex(orden_estado_civil)
barra_agrupada(
    tabla_sexo, f'Estado civil por sexo ({ANIO_REF})',
    '% dentro de cada sexo', '08_estado_civil_por_sexo.png'
)

# 09 — mapa de calor: estado civil por región
tabla_region = (
    df_ref.dropna(subset=['estado_civil'])
    .groupby(['region', 'estado_civil'])[W].sum().unstack('estado_civil')[orden_estado_civil]
)
tabla_region = tabla_region.div(tabla_region.sum(axis=1), axis=0) * 100
mapa_calor(
    tabla_region, f'Estado civil por región natural ({ANIO_REF})',
    '09_estado_civil_heatmap_regional.png', cbar_label='% dentro de la región'
)

# --- Etnia ---
# 10 — composición étnica nacional
serie_etnia = composicion_ponderada(df.dropna(subset=['etnia']), 'etnia')
barra_composicion(
    serie_etnia, 'Composición étnica de Colombia (2023-2025)',
    '% de la población', '10_composicion_etnica_nacional.png'
)

# 11 — ranking departamentos por % población étnica (no "Ninguno")
serie_dpto = pct_ponderado_por_grupo(df_ref, df_ref['etnia'] != 'Ninguno', ['departamento'])
ranking_top_bottom(
    serie_dpto, f'Población étnica por departamento ({ANIO_REF})',
    '% de la población que se reconoce en un grupo étnico',
    '11_etnia_ranking_departamentos.png'
)

# --- Alfabetismo ---
mask_alfabeta = df['sabe_leer_escribir'] == 'Sí'

# 12 — alfabetismo nacional en el tiempo
serie = pct_ponderado_por_grupo(df, mask_alfabeta, ['anio'])
linea_tiempo_nacional(
    serie, 'Alfabetismo en Colombia (2023-2025)',
    '% que sabe leer y escribir', '12_alfabetismo_nacional_tiempo.png'
)

# 13 — alfabetismo por sexo
tabla = pct_ponderado_por_grupo(df, mask_alfabeta, ['anio', 'sexo']).unstack('sexo')
linea_tiempo_por_grupo(
    tabla, 'Alfabetismo por sexo (2023-2025)',
    '% que sabe leer y escribir', '13_alfabetismo_por_sexo.png'
)

# 14 — alfabetismo ranking departamentos
serie_dpto = pct_ponderado_por_grupo(df_ref, df_ref['sabe_leer_escribir'] == 'Sí', ['departamento'])
ranking_top_bottom(
    serie_dpto, f'Alfabetismo por departamento ({ANIO_REF})',
    '% que sabe leer y escribir', '14_alfabetismo_ranking_departamentos.png',
    nota='Departamentos con muestra pequeña (ver gráfica 02) pueden mostrar extremos poco representativos.'
)

# 15 — alfabetismo por grupo étnico
serie_etnia_alfabeta = pct_ponderado_por_grupo(df_ref, df_ref['sabe_leer_escribir'] == 'Sí', ['etnia'])
serie_etnia_alfabeta = serie_etnia_alfabeta.dropna().sort_values(ascending=False)
barra_composicion(
    serie_etnia_alfabeta, f'Alfabetismo por grupo étnico ({ANIO_REF})',
    '% que sabe leer y escribir', '15_alfabetismo_por_etnia.png'
)

# --- Educación superior ---
mask_superior = df['nivel_educativo'].isin(NIVELES_SUPERIOR)

# 16 — % con educación superior, nacional, en el tiempo
serie = pct_ponderado_por_grupo(df, mask_superior, ['anio'])
linea_tiempo_nacional(
    serie, 'Educación superior en Colombia (2023-2025)',
    '% de la población con educación superior', '16_educacion_superior_nacional_tiempo.png'
)

# 17 — lo mismo por sexo
tabla = pct_ponderado_por_grupo(df, mask_superior, ['anio', 'sexo']).unstack('sexo')
linea_tiempo_por_grupo(
    tabla, 'Educación superior por sexo (2023-2025)',
    '% con educación superior', '17_educacion_superior_por_sexo.png'
)

# 18 — ranking departamentos
serie_dpto = pct_ponderado_por_grupo(df_ref, df_ref['nivel_educativo'].isin(NIVELES_SUPERIOR), ['departamento'])
ranking_top_bottom(
    serie_dpto, f'Educación superior por departamento ({ANIO_REF})',
    '% con educación superior', '18_educacion_superior_ranking_departamentos.png'
)

# 19 — educación superior por zona (Cabecera vs. Resto)
tabla = pct_ponderado_por_grupo(df, mask_superior, ['anio', 'zona']).unstack('zona')
linea_tiempo_por_grupo(
    tabla, 'Educación superior: Cabecera vs. Resto (2023-2025)',
    '% con educación superior', '19_educacion_superior_por_zona.png'
)

# --- Salud ---
mask_afiliado = df['afiliado_salud'] == 'Sí'

# 20 — afiliación a salud nacional en el tiempo
serie = pct_ponderado_por_grupo(df, mask_afiliado, ['anio'])
linea_tiempo_nacional(
    serie, 'Afiliación a salud en Colombia (2023-2025)',
    '% afiliado a seguridad social en salud', '20_afiliacion_salud_nacional_tiempo.png'
)

# 21 — ranking departamentos
serie_dpto = pct_ponderado_por_grupo(df_ref, df_ref['afiliado_salud'] == 'Sí', ['departamento'])
ranking_top_bottom(
    serie_dpto, f'Afiliación a salud por departamento ({ANIO_REF})',
    '% afiliado a seguridad social en salud', '21_afiliacion_salud_ranking_departamentos.png',
    nota='Departamentos con muestra pequeña (ver gráfica 02) pueden mostrar extremos poco representativos.'
)

# 22 — régimen de salud en el tiempo (contributivo vs. subsidiado)
mask_regimen = df['regimen_salud'].isin(['Contributivo', 'Subsidiado'])
tabla = (
    df[mask_regimen]
    .groupby(['anio', 'regimen_salud'])[W].sum()
    .unstack('regimen_salud')
)
tabla = tabla.div(tabla.sum(axis=1), axis=0) * 100
linea_tiempo_por_grupo(
    tabla, 'Régimen de salud en el tiempo (2023-2025)',
    '% de afiliados', '22_regimen_salud_tiempo.png'
)

# =================================================================
# PARTE 2 — CRUCES: EL PUENTE HACIA EL TEMA LABORAL
# =================================================================

# 23 — top 5 áreas de título
serie_area = composicion_ponderada(df.dropna(subset=['area_titulo']), 'area_titulo')
barra_composicion(
    serie_area, 'Top 5 áreas de título en Colombia (2023-2025)',
    '% de las personas tituladas', '23_top5_areas_titulo.png', top_n=5
)

# 24 — mapa de calor: nivel educativo (con título) x área de título
TOP_AREAS = serie_area.head(8).index.tolist()
df_titulados = df.dropna(subset=['area_titulo'])
df_titulados = df_titulados[df_titulados['nivel_educativo'].isin(NIVELES_SUPERIOR)]
tabla_cruce = (
    df_titulados.groupby(['nivel_educativo', 'area_titulo'])[W].sum()
    .unstack('area_titulo')
    .reindex(index=NIVELES_SUPERIOR, columns=TOP_AREAS)
    .fillna(0)
)
tabla_cruce = tabla_cruce.div(tabla_cruce.sum(axis=1), axis=0) * 100
mapa_calor(
    tabla_cruce, 'De cada nivel educativo, ¿qué área de título es más común?',
    '24_heatmap_nivel_educativo_area_titulo.png', cbar_label='% dentro del nivel'
)

# 25 — de las top áreas de título, composición por sexo
tabla_area_sexo = (
    df_titulados[df_titulados['area_titulo'].isin(TOP_AREAS)]
    .groupby(['area_titulo', 'sexo'])[W].sum().unstack('sexo')
)
tabla_area_sexo = (tabla_area_sexo.div(tabla_area_sexo.sum(axis=1), axis=0) * 100)
tabla_area_sexo = tabla_area_sexo.loc[TOP_AREAS]
fig, ax = plt.subplots(figsize=(8.5, 5.5), facecolor=BLANCO)
ax.set_facecolor(BLANCO)
y_pos = np.arange(len(tabla_area_sexo))
ax.barh(y_pos, tabla_area_sexo['Femenino'], color=VINOTINTO, height=0.6, label='Femenino')
ax.barh(y_pos, -tabla_area_sexo['Masculino'], color=GRIS_CLARO_UI, height=0.6, label='Masculino')
for i in y_pos:
    ax.text(tabla_area_sexo['Femenino'].iloc[i] + 1, i, f"{tabla_area_sexo['Femenino'].iloc[i]:.0f}%",
            va='center', ha='left', color=VINOTINTO, fontsize=9, fontweight='bold')
    ax.text(-tabla_area_sexo['Masculino'].iloc[i] - 1, i, f"{tabla_area_sexo['Masculino'].iloc[i]:.0f}%",
            va='center', ha='right', color=GRIS_CARBON, fontsize=9, fontweight='bold')
ax.axvline(0, color=GRIS_MEDIO, linewidth=0.8)
ax.set_yticks(y_pos)
ax.set_yticklabels(tabla_area_sexo.index, color=GRIS_CARBON, fontsize=10)
ax.set_xticks([])
ax.set_title('¿Quién estudia qué? Top áreas de título por sexo', color=NEGRO_EDITORIAL,
             fontsize=14, fontweight='bold', pad=15, loc='left')
ax.legend(frameon=False, labelcolor=GRIS_CARBON, loc='lower right', fontsize=9)
for spine in ax.spines.values():
    spine.set_visible(False)
guardar(fig, "25_area_titulo_por_sexo.png")

# =================================================================
# PARTE 3 — MIRADA REGIONAL
# =================================================================

# 26 — mapa de calor: región x indicadores clave
indicadores = {
    'Educación superior': pct_ponderado_por_grupo(df_ref, df_ref['nivel_educativo'].isin(NIVELES_SUPERIOR), ['region']),
    'Alfabetismo': pct_ponderado_por_grupo(df_ref, df_ref['sabe_leer_escribir'] == 'Sí', ['region']),
    'Afiliación a salud': pct_ponderado_por_grupo(df_ref, df_ref['afiliado_salud'] == 'Sí', ['region']),
    'Población étnica': pct_ponderado_por_grupo(df_ref, df_ref['etnia'] != 'Ninguno', ['region']),
}
tabla_region_ind = pd.DataFrame(indicadores)
tabla_region_ind = tabla_region_ind.sort_values('Educación superior', ascending=False)
mapa_calor(
    tabla_region_ind, f'Colombia por región natural: 4 indicadores clave ({ANIO_REF})',
    '26_heatmap_region_indicadores.png', cbar_label='%'
)

# =================================================================
# CIERRE — LA FOTOGRAFÍA DE NUESTRO UNIVERSO
# =================================================================
# IMPORTANTE: df_ref trae los 12 meses de ANIO_REF, y cada mes de la GEIH ya
# es una estimación completa de la población (encuesta mensual repetida). Sumar
# factor_expansion de los 12 meses multiplicaría la población por 12 — el
# número correcto es el promedio mensual, no la suma.
n_meses_ref = df_ref['mes'].nunique()
total_personas = int(df_ref[W].sum() / n_meses_ref)
pct_salud_nal = (df_ref.loc[df_ref['afiliado_salud'] == 'Sí', W].sum() / df_ref[W].sum()) * 100
pct_superior_nal = (df_ref.loc[df_ref['nivel_educativo'].isin(NIVELES_SUPERIOR), W].sum() / df_ref[W].sum()) * 100
pct_alfabeta_nal = (df_ref.loc[df_ref['sabe_leer_escribir'] == 'Sí', W].sum() / df_ref[W].sum()) * 100
pct_etnica_nal = (df_ref.loc[df_ref['etnia'] != 'Ninguno', W].sum() / df_ref[W].sum()) * 100

tarjetas = [
    (f"{total_personas / 1e6:.1f}M", "personas representadas\nen promedio cada mes de " + str(ANIO_REF)),
    (f"{pct_salud_nal:.0f}%", "afiliados a\nseguridad social en salud"),
    (f"{pct_superior_nal:.0f}%", "con educación\nsuperior"),
    (f"{pct_alfabeta_nal:.0f}%", "sabe leer\ny escribir"),
    (f"{pct_etnica_nal:.0f}%", "se reconoce en un\ngrupo étnico"),
    ("33", "departamentos, con\nrealidades muy distintas entre sí"),
]

fig, ax = plt.subplots(figsize=(11, 5.5), facecolor=BLANCO)
ax.set_facecolor(BLANCO)
ax.axis('off')
cols, rows = 3, 2
for idx, (numero, etiqueta) in enumerate(tarjetas):
    col, row = idx % cols, idx // cols
    x = col / cols + 0.5 / cols
    y = 1 - (row / rows + 0.42 / rows)
    ax.text(x, y, numero, transform=ax.transAxes, ha='center', va='center',
            color=VINOTINTO, fontsize=34, fontweight='bold')
    ax.text(x, y - 0.16, etiqueta, transform=ax.transAxes, ha='center', va='top',
            color=GRIS_MEDIO, fontsize=10.5)
fig.suptitle(f'Así es la fotografía de nuestro universo antes del merge ({ANIO_REF})',
             color=NEGRO_EDITORIAL, fontsize=16, fontweight='bold', y=1.02)
guardar(fig, "27_radiografia_universo.png")

print(f"\nListo. {len(os.listdir(GRAFICAS_DIR))} archivos en {GRAFICAS_DIR}")
