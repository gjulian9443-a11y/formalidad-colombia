"""
Análisis descriptivo de la base objetivo — Parte 3: satisfacción,
movilidad y cierre
=======================================================================
Tercero y último de los scripts que analizan df_ocupados_carac_2023_2025.csv
(salida de limpieza_2023_2025.py). Sigue a analisis_objetivo_general.py
(panorama + mapa sociodemográfico) y analisis_objetivo_empleo.py
(características del empleo + beneficios). Cierra la historia con lo
más subjetivo/circunstancial del trabajo y una tarjeta resumen final:

  Parte 5 — Satisfacción y percepción laboral × formalidad e ingreso:
            satisfacción con el trabajo/beneficios/jornada, deseo de
            cambiar de trabajo, percepción de estabilidad.
  Parte 6 — Movilidad al trabajo × formalidad e ingreso: medio de
            transporte y minutos de desplazamiento (agrupado en bandas).
  Cierre  — Tarjeta resumen final: la fotografía completa de quién
            tiene empleo formal pleno y cuánto gana.

Todo ponderado por factor_expansion. Ingreso siempre en mediana, no
promedio (ver analisis_objetivo_general.py para la nota metodológica).

Este script NO modifica el dataset — solo lee y grafica.
"""

import os
import glob
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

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

plt.rcParams['font.family'] = 'Montserrat'  # cae a la fuente por defecto si no está instalada

BASE = r"."
BASE_ANIOS = fr"{BASE}\Base de Años 2023-2025"
GRAFICAS_DIR = os.path.join(BASE, "Documentación", "EDA Formalidad e Ingreso",
                             "03 - Satisfaccion y Movilidad")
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
    'factor_expansion', 'anio',
    'satisfecho_trabajo', 'satisfecho_beneficios', 'satisfecho_jornada',
    'desea_cambiar_trabajo', 'empleo_estable_percibido',
    'medio_transporte_trabajo', 'minutos_desplazamiento',
    'ingreso_laboral_total', 'empleo_formal_pleno',
]

df = pd.read_csv(
    fr"{BASE_ANIOS}\df_ocupados_carac_2023_2025.csv",
    usecols=cols_necesarias, low_memory=False,
)
print(f"Cargado: {df.shape[0]:,} filas x {df.shape[1]} columnas")

ingreso_valido = df.dropna(subset=['ingreso_laboral_total'])
ANIO_REF = int(df['anio'].max())

# =================================================================
# HELPERS DE CÁLCULO PONDERADO (mismos que los otros 2 scripts)
# =================================================================

def pct_ponderado_por_grupo(data, mask, group_cols):
    total = data.groupby(group_cols, observed=True)[W].sum()
    positivo = data[mask].groupby(group_cols, observed=True)[W].sum()
    return (positivo.reindex(total.index).fillna(0) / total * 100)


def percentil_ponderado(valores, pesos, q):
    d = pd.DataFrame({'v': valores, 'w': pesos}).dropna()
    d = d.sort_values('v')
    cum = d['w'].cumsum()
    corte = q * d['w'].sum()
    idx = cum.searchsorted(corte)
    idx = min(idx, len(d) - 1)
    return d['v'].iloc[idx]


def mediana_ponderada_por_grupo(data, value_col, group_cols):
    return data.groupby(group_cols, observed=True)[[value_col, W]].apply(
        lambda g: percentil_ponderado(g[value_col], g[W], 0.5)
    )


def pct_positivo_ponderado_condicional(data, col_condicion, valor_si, mask_target):
    sub = data[data[col_condicion] == valor_si]
    total = sub[W].sum()
    if total == 0:
        return np.nan
    return sub[mask_target(sub)][W].sum() / total * 100


def mediana_condicional(data, col_condicion, valor_si, value_col):
    sub = data[data[col_condicion] == valor_si].dropna(subset=[value_col])
    if sub.empty:
        return np.nan
    return percentil_ponderado(sub[value_col], sub[W], 0.5)


def medianas_condicionales_formal_informal(data, col_condicion, valor_si, value_col):
    """Mediana formal y mediana no formal, ambas DENTRO del subconjunto
    donde col_condicion == valor_si (ej. quienes respondieron Sí)."""
    sub = data[data[col_condicion] == valor_si].dropna(subset=[value_col])
    sub_f = sub[sub['empleo_formal_pleno'] == 1]
    sub_i = sub[sub['empleo_formal_pleno'] == 0]
    mf = percentil_ponderado(sub_f[value_col], sub_f[W], 0.5) if len(sub_f) else np.nan
    mi = percentil_ponderado(sub_i[value_col], sub_i[W], 0.5) if len(sub_i) else np.nan
    return mf, mi


def caja_ponderada(valores, pesos):
    """Estadísticos de caja (Q1, mediana, Q3, bigotes P5/P95) ponderados
    por factor_expansion, formato ax.bxp(). P5/P95 en vez de 1.5×IQR
    porque el ingreso tiene cola larga de outliers reales. Sin fliers
    individuales: un punto sin su propio peso no es comparable al resto."""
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


def top_bottom_por_mediana(data_valida, group_col, top_n=5, min_muestra=15, excluir=None):
    """Elige las top_n categorías con mayor y menor mediana ponderada de
    ingreso, filtrando antes por tamaño de muestra mínimo (sin ponderar)."""
    excluir = excluir or []
    d = data_valida[~data_valida[group_col].isin(excluir)]
    conteo = d.groupby(group_col, observed=True).size()
    categorias_validas = conteo[conteo >= min_muestra].index
    d = d[d[group_col].isin(categorias_validas)]
    medianas = mediana_ponderada_por_grupo(d, 'ingreso_laboral_total', group_col).dropna().sort_values(ascending=False)
    top = list(medianas.head(top_n).index)
    bottom = list(medianas.tail(top_n).index)
    return top + bottom


# =================================================================
# HELPERS DE GRÁFICA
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


def barra_horizontal(serie, titulo, xlabel, nombre_archivo, formato='{:.1f}%',
                      color=VINOTINTO, orden='desc', nota=None, linea_ref=None):
    s = serie.dropna()
    if orden == 'desc':
        s = s.sort_values(ascending=False)
    fig, ax = plt.subplots(figsize=(8.5, max(3, 0.5 * len(s) + 1.4)), facecolor=BLANCO)
    ax.set_facecolor(BLANCO)
    y_pos = range(len(s))
    colores = color if isinstance(color, list) else [color] * len(s)
    ax.barh(y_pos, s.values, color=colores, height=0.6)
    for i, v in enumerate(s.values):
        ax.text(v + max(s.values) * 0.012, i, formato.format(v), va='center',
                ha='left', color=GRIS_CARBON, fontsize=9.5, fontweight='bold')
    if linea_ref is not None:
        ax.axvline(linea_ref, color=GRIS_MEDIO, linestyle='--', linewidth=1.2)
        ax.text(linea_ref, len(s) - 0.3, f" prom. nacional: {formato.format(linea_ref)}",
                color=GRIS_MEDIO, fontsize=8, va='bottom', ha='left', style='italic')
    ax.set_yticks(list(y_pos))
    ax.set_yticklabels(s.index, color=GRIS_CARBON, fontsize=10)
    ax.invert_yaxis()
    ax.set_xlabel(xlabel, color=GRIS_MEDIO, fontsize=11)
    ax.set_title(titulo, color=NEGRO_EDITORIAL, fontsize=14, fontweight='bold', pad=15, loc='left')
    if nota:
        ax.text(0, -1.0 / max(len(s), 1), nota, transform=ax.transAxes,
                ha='left', va='top', color=GRIS_CLARO_UI, fontsize=8, style='italic')
    estilo_ejes(ax, eje='x')
    guardar(fig, nombre_archivo)


def barra_horizontal_formal_informal(pct_formal, titulo, xlabel, nombre_archivo,
                                      orden='desc', nota=None, linea_ref=None):
    """Barras horizontales EMPAREJADAS: % formal pleno vs. % no formal,
    una categoría al lado de la otra — no solo el % formal aislado."""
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
    if linea_ref is not None:
        ax.axvline(linea_ref, color=GRIS_MEDIO, linestyle='--', linewidth=1.2)
        ax.text(0.98, 1.0, f"prom. nacional formal: {linea_ref:.1f}%", transform=ax.transAxes,
                color=GRIS_MEDIO, fontsize=8, va='bottom', ha='right', style='italic')
    ax.legend(frameon=False, labelcolor=GRIS_CARBON, loc='upper center',
              bbox_to_anchor=(0.5, -0.05), ncol=2, fontsize=9.5)
    if nota:
        ax.text(0, -0.12, nota, transform=ax.transAxes,
                ha='left', va='top', color=GRIS_CLARO_UI, fontsize=8, style='italic')
    estilo_ejes(ax, eje='x')
    guardar(fig, nombre_archivo)


def barra_ingreso_pareada(data_valida, group_col, categorias, titulo, nombre_archivo, nota=None):
    """Barras horizontales EMPAREJADAS de mediana de ingreso: una barra
    'Formal pleno' y una 'No formal' por categoría — no una sola mediana
    combinada. `categorias` ya viene en el orden deseado."""
    formal_vals, informal_vals = [], []
    for cat in categorias:
        sub = data_valida[data_valida[group_col] == cat]
        sub_f = sub[sub['empleo_formal_pleno'] == 1]
        sub_i = sub[sub['empleo_formal_pleno'] == 0]
        formal_vals.append(percentil_ponderado(sub_f['ingreso_laboral_total'], sub_f[W], 0.5) if len(sub_f) else np.nan)
        informal_vals.append(percentil_ponderado(sub_i['ingreso_laboral_total'], sub_i[W], 0.5) if len(sub_i) else np.nan)
    dibujar_barras_ingreso_pareadas(categorias, formal_vals, informal_vals, titulo, nombre_archivo, nota=nota)


def dibujar_barras_ingreso_pareadas(categorias, formal_vals, informal_vals, titulo, nombre_archivo, nota=None):
    """Motor de dibujo compartido: recibe valores ya calculados (mediana
    formal / mediana no formal por categoría) — lo usan barra_ingreso_pareada()
    y el panel de satisfacción, que arma sus valores pregunta por pregunta."""
    n = len(categorias)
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


def boxplot_ingreso_formal_informal(data_valida, group_col, categorias, titulo, nombre_archivo, nota=None):
    """Boxplot ponderado de ingreso_laboral_total: una caja 'Formal
    pleno' y una 'No formal' por cada categoría de group_col. Muestra el
    RANGO completo (no solo la mediana) — alguien con empleo no formal
    puede ganar tanto como alguien formal; lo que cambia es la forma de
    toda la distribución, no un tope duro."""
    n = len(categorias)
    fig, ax = plt.subplots(figsize=(9, max(3, 0.9 * n + 1.6)), facecolor=BLANCO)
    ax.set_facecolor(BLANCO)
    h = 0.32

    stats_formal, pos_formal = [], []
    stats_informal, pos_informal = [], []

    for i, cat in enumerate(categorias):
        y = n - i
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
    ax.set_yticklabels(categorias, color=GRIS_CARBON, fontsize=10)
    ax.set_ylim(0.3, n + 0.7)
    ax.set_xlabel('Ingreso laboral total ($ mensual)', color=GRIS_MEDIO, fontsize=11)
    ax.set_title(titulo, color=NEGRO_EDITORIAL, fontsize=14, fontweight='bold', pad=15, loc='left')

    handles = [
        plt.Rectangle((0, 0), 1, 1, facecolor=VINOTINTO, edgecolor=VINOTINTO_OSCURO, label='Empleo formal pleno'),
        plt.Rectangle((0, 0), 1, 1, facecolor=GRIS_CLARO_UI, edgecolor=GRIS_MEDIO, label='No formal pleno'),
    ]
    ax.legend(handles=handles, frameon=False, labelcolor=GRIS_CARBON, loc='upper center',
              bbox_to_anchor=(0.5, -0.5 / max(n, 1) - 0.06), ncol=2, fontsize=9.5)
    nota_final = (nota or '') + '\nCaja = P25-P75 (mediana en el centro); bigotes = P5-P95 ponderados por factor_expansion.'
    ax.text(0, -1.0 / max(n, 1) - 0.14, nota_final.strip(), transform=ax.transAxes,
            ha='left', va='top', color=GRIS_CLARO_UI, fontsize=8, style='italic')
    estilo_ejes(ax, eje='x')
    guardar(fig, nombre_archivo)


# =================================================================
# PARTE 5 — SATISFACCIÓN Y PERCEPCIÓN LABORAL × FORMALIDAD E INGRESO
# =================================================================
# Todas Sí/No — se lee "% formal / ingreso mediano ENTRE quienes
# respondieron Sí" a cada pregunta.

SATISFACCION = {
    'satisfecho_trabajo': 'Satisfecho con el trabajo',
    'satisfecho_beneficios': 'Satisfecho con beneficios y prestaciones',
    'satisfecho_jornada': 'Satisfecho con la jornada laboral',
    'desea_cambiar_trabajo': 'Desea cambiar de trabajo',
    'empleo_estable_percibido': 'Percibe su empleo como estable',
}

pct_nacional_formal = df[df['empleo_formal_pleno'] == 1][W].sum() / df[W].sum() * 100
mediana_nacional_ingreso = percentil_ponderado(
    ingreso_valido['ingreso_laboral_total'], ingreso_valido[W], 0.5
)

pct_por_satisf = {}
med_formal_por_satisf = {}
med_informal_por_satisf = {}
for col, etiqueta in SATISFACCION.items():
    pct_por_satisf[etiqueta] = pct_positivo_ponderado_condicional(
        df, col, 'Sí', lambda s: s['empleo_formal_pleno'] == 1
    )
    mf, mi = medianas_condicionales_formal_informal(ingreso_valido, col, 'Sí', 'ingreso_laboral_total')
    med_formal_por_satisf[etiqueta] = mf
    med_informal_por_satisf[etiqueta] = mi

barra_horizontal_formal_informal(
    pd.Series(pct_por_satisf),
    'Empleo formal pleno vs. no formal, entre quienes respondieron Sí a cada pregunta',
    '% de trabajadores dependientes', '01_satisfaccion_pct_formal.png',
    linea_ref=pct_nacional_formal,
    nota='"Desea cambiar de trabajo" y "percibe su empleo como estable" son preguntas de '
         'percepción, no de formalidad — se leen distinto a las 3 de satisfacción.'
)

# Mismo orden que la gráfica 01, para leer las dos como una sola historia
orden_satisf = pd.Series(pct_por_satisf).sort_values(ascending=False).index.tolist()
dibujar_barras_ingreso_pareadas(
    orden_satisf,
    [med_formal_por_satisf[s] for s in orden_satisf],
    [med_informal_por_satisf[s] for s in orden_satisf],
    'Ingreso laboral total (mediana) entre quienes respondieron Sí a cada pregunta, formal vs. no formal',
    '02_satisfaccion_ingreso_mediano.png',
    nota='Mediana calculada solo entre quienes respondieron Sí, separada por formalidad.'
)

# =================================================================
# PARTE 6 — MOVILIDAD AL TRABAJO × FORMALIDAD E INGRESO
# =================================================================

# --- 03-04: medio de transporte, top 8 por tamaño de muestra ponderado ---
top8_transporte = df.groupby('medio_transporte_trabajo')[W].sum().sort_values(ascending=False).head(8).index
df_top_transp = df[df['medio_transporte_trabajo'].isin(top8_transporte)]
ingreso_top_transp = ingreso_valido[ingreso_valido['medio_transporte_trabajo'].isin(top8_transporte)]

pct_transporte = pct_ponderado_por_grupo(
    df_top_transp, df_top_transp['empleo_formal_pleno'] == 1, 'medio_transporte_trabajo'
)
barra_horizontal_formal_informal(
    pct_transporte, 'Empleo formal pleno vs. no formal, por medio de transporte (top 8 por muestra)',
    '% de trabajadores dependientes', '03_medio_transporte_formal.png'
)
categorias_transporte = pct_transporte.dropna().sort_values(ascending=False).index.tolist()
barra_ingreso_pareada(
    ingreso_top_transp, 'medio_transporte_trabajo', categorias_transporte,
    'Ingreso laboral total (mediana) por medio de transporte (top 8 por muestra), formal vs. no formal',
    '04_medio_transporte_ingreso.png'
)

# --- 05-06: minutos de desplazamiento, agrupado en bandas ---
BANDAS_DESPLAZAMIENTO = [-1, 0, 15, 30, 60, 90, 100000]
ETIQUETAS_DESPLAZAMIENTO = ['No se desplaza', '1-15 min', '16-30 min', '31-60 min', '61-90 min', '90+ min']
df['banda_desplazamiento'] = pd.cut(
    df['minutos_desplazamiento'], bins=BANDAS_DESPLAZAMIENTO, labels=ETIQUETAS_DESPLAZAMIENTO
)
ingreso_valido = ingreso_valido.copy()
ingreso_valido['banda_desplazamiento'] = pd.cut(
    ingreso_valido['minutos_desplazamiento'], bins=BANDAS_DESPLAZAMIENTO, labels=ETIQUETAS_DESPLAZAMIENTO
)

pct_desplazamiento = pct_ponderado_por_grupo(
    df, df['empleo_formal_pleno'] == 1, 'banda_desplazamiento'
).reindex(ETIQUETAS_DESPLAZAMIENTO)
barra_horizontal_formal_informal(
    pct_desplazamiento, 'Empleo formal pleno vs. no formal, por tiempo de desplazamiento al trabajo',
    '% de trabajadores dependientes', '05_desplazamiento_formal.png', orden=None,
    nota='Bandas ordenadas de menor a mayor tiempo (no por valor) para leer la tendencia.'
)
barra_ingreso_pareada(
    ingreso_valido, 'banda_desplazamiento', ETIQUETAS_DESPLAZAMIENTO,
    'Ingreso laboral total (mediana) por tiempo de desplazamiento al trabajo, formal vs. no formal',
    '06_desplazamiento_ingreso.png',
    nota='Bandas ordenadas de menor a mayor tiempo (no por valor) para leer la tendencia.'
)

# --- 07: boxplot por medio de transporte — top 5 / bottom 5 por mediana, formal vs. no formal ---
# Igual que en los otros 2 scripts: 04 solo muestra la mediana, acá se ve
# el rango completo formal vs. no formal.
top_bottom_transporte = top_bottom_por_mediana(
    ingreso_valido, 'medio_transporte_trabajo', top_n=5, min_muestra=15
)
boxplot_ingreso_formal_informal(
    ingreso_valido, 'medio_transporte_trabajo', top_bottom_transporte,
    'Rango de ingreso por medio de transporte — top 5 mejor pagados / bottom 5 peor pagados',
    '07_ingreso_boxplot_transporte_top_bottom.png',
    nota='Ranking por mediana combinada (formal + no formal); excluye medios con menos de '
         '15 encuestados.'
)

# --- 08: boxplot por banda de desplazamiento (orden ordinal, no ranking) ---
boxplot_ingreso_formal_informal(
    ingreso_valido, 'banda_desplazamiento', ETIQUETAS_DESPLAZAMIENTO,
    'Rango de ingreso por tiempo de desplazamiento al trabajo, formal vs. no formal',
    '08_ingreso_boxplot_desplazamiento.png',
    nota='Bandas ordenadas de menor a mayor tiempo (no por mediana) para leer la tendencia.'
)

# =================================================================
# CIERRE — TARJETA RESUMEN FINAL
# =================================================================

df_ref = df[df['anio'] == ANIO_REF]
pct_formal_ref = df_ref[df_ref['empleo_formal_pleno'] == 1][W].sum() / df_ref[W].sum() * 100

ingreso_formal = mediana_condicional(ingreso_valido, 'empleo_formal_pleno', 1, 'ingreso_laboral_total')
ingreso_no_formal = mediana_condicional(ingreso_valido, 'empleo_formal_pleno', 0, 'ingreso_laboral_total')
brecha_pct = (ingreso_formal - ingreso_no_formal) / ingreso_no_formal * 100

satisf_ordenada = pd.Series(pct_por_satisf).sort_values(ascending=False)
hallazgo_satisf = satisf_ordenada.index[0]
hallazgo_satisf_val = satisf_ordenada.iloc[0]

fig, ax = plt.subplots(figsize=(9, 5.8), facecolor=BLANCO)
ax.set_facecolor(BLANCO)
ax.axis('off')
ax.add_patch(plt.Rectangle((0, 0), 1, 1, transform=ax.transAxes,
                            facecolor=BLANCO, edgecolor=VINOTINTO, linewidth=2))

lineas = [
    (f"Empleo formal pleno e ingreso — trabajadores dependientes ({ANIO_REF})", NEGRO_EDITORIAL, 15, 'bold'),
    (f"{pct_formal_ref:.1f}% con empleo formal pleno", VINOTINTO, 26, 'bold'),
    ("", GRIS_MEDIO, 4, 'normal'),
    (f"Ingreso mediano — formal pleno: ${ingreso_formal:,.0f}", GRIS_CARBON, 13, 'bold'),
    (f"Ingreso mediano — no formal: ${ingreso_no_formal:,.0f}", GRIS_CARBON, 13, 'bold'),
    (f"Brecha: {brecha_pct:.1f}% más de ingreso con empleo formal pleno", VINOTINTO, 12, 'bold'),
    ("", GRIS_MEDIO, 4, 'normal'),
    (f"Mayor asociación con formalidad en percepción laboral: "
     f"\"{hallazgo_satisf}\" ({hallazgo_satisf_val:.1f}%)", GRIS_CLARO_UI, 9, 'italic'),
    ("Ver también: tamaño de empresa y sector económico "
     "(analisis_objetivo_empleo.py) para los cruces más fuertes con características del empleo.",
     GRIS_CLARO_UI, 9, 'italic'),
]

y = 0.88
for texto, color, size, weight in lineas:
    style = 'italic' if weight == 'italic' else 'normal'
    fw = 'bold' if weight == 'bold' else 'normal'
    ax.text(0.5, y, texto, transform=ax.transAxes, ha='center', va='top',
            color=color, fontsize=size, fontweight=fw, fontstyle=style, wrap=True)
    y -= 0.10 if texto else 0.05

guardar(fig, '09_tarjeta_resumen_final.png')

print(f"\nListo — 9 gráficas generadas en: {GRAFICAS_DIR}")
