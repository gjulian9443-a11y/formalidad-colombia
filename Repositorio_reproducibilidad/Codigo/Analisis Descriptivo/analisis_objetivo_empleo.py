"""
Análisis descriptivo de la base objetivo — Parte 2: características del
empleo y beneficios
=======================================================================
Segundo de tres scripts que analizan df_ocupados_carac_2023_2025.csv
(salida de limpieza_2023_2025.py). Sigue a analisis_objetivo_general.py
(panorama general + mapa sociodemográfico de formalidad e ingreso) y
cuenta la siguiente parte de la historia: cómo se asocian las
características del empleo en sí — no quién es la persona, sino cómo es
su trabajo — con los dos targets (empleo_formal_pleno, ingreso_laboral_total).

  Parte 3 — Características del empleo × formalidad e ingreso: tipo de
            contrato, posición ocupacional, tamaño de empresa, sector
            económico, cómo consiguió el empleo, régimen de salud.
  Parte 4 — Beneficios y prestaciones × formalidad e ingreso. IMPORTANTE:
            se excluyen a propósito tiene_vacaciones, tiene_cesantias,
            cotiza_pension, afiliado_arl, regimen_salud y
            afiliado_caja_compensacion porque son los 6 componentes que
            arman empleo_formal_pleno — cruzarlos contra el target sería
            circular. Acá solo van los beneficios que NO son parte de
            esa definición (prima de navidad, licencia por enfermedad,
            bonificaciones, pagos en especie, auxilios, primas anuales,
            retención en la fuente).

Todo ponderado por factor_expansion (ver analisis_objetivo_general.py
para la nota metodológica completa). Ingreso siempre en mediana, no
promedio, por la cola larga típica de los salarios.

Este script NO modifica el dataset — solo lee y grafica. La construcción
del dataset vive únicamente en limpieza_2023_2025.py.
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
                             "02 - Caracteristicas y Beneficios")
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
    'tipo_contrato', 'posicion_ocupacional', 'tamano_empresa',
    'sector_economico_4d', 'medio_consiguio_empleo', 'consiguio_empleo_internet',
    'regimen_salud',
    'tiene_prima_navidad', 'tiene_licencia_enfermedad',
    'recibio_prima_mensual', 'recibio_bonificacion_mensual',
    'beneficio_alimentacion_especie', 'beneficio_vivienda_especie',
    'beneficio_transporte_empresa', 'auxilio_alimentacion', 'auxilio_transporte',
    'recibio_prima_servicios_anual', 'recibio_prima_navidad_anual',
    'recibio_prima_vacaciones_anual', 'recibio_viaticos_anuales',
    'retencion_fuente',
    'ingreso_laboral_total', 'empleo_formal_pleno',
]

df = pd.read_csv(
    fr"{BASE_ANIOS}\df_ocupados_carac_2023_2025.csv",
    usecols=cols_necesarias, low_memory=False,
)
print(f"Cargado: {df.shape[0]:,} filas x {df.shape[1]} columnas")

ingreso_valido = df.dropna(subset=['ingreso_laboral_total'])

# =================================================================
# HELPERS DE CÁLCULO PONDERADO (mismos que analisis_objetivo_general.py)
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
    """% ponderado de mask_target=True, dentro del subconjunto donde
    col_condicion == valor_si. Usado para el panel de beneficios:
    '% formal ENTRE quienes sí reciben tal beneficio'."""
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
    donde col_condicion == valor_si (ej. quienes sí reciben tal beneficio)."""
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
    """Barra horizontal genérica. orden='desc' reordena por valor;
    orden=None respeta el orden ya dado en la serie (para categorías
    ordinales como tamaño de empresa)."""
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
    una categoría al lado de la otra — no solo el % formal aislado.
    orden='desc' reordena por % formal; orden=None respeta el orden ya
    dado en la serie (para categorías ordinales, ej. tamaño de empresa)."""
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
    formal / mediana no formal por categoría) en vez de recalcularlos —
    lo usan barra_ingreso_pareada() y el panel de beneficios, que arma
    sus valores columna por columna en vez de agrupar por una sola
    variable."""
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


# =================================================================
# PARTE 3 — CARACTERÍSTICAS DEL EMPLEO × FORMALIDAD E INGRESO
# =================================================================

MASK_FORMAL = df['empleo_formal_pleno'] == 1

def par_formal_ingreso(col, etiqueta_base, num, orden='desc', nota_formal=None, nota_ingreso=None):
    """Genera el par de gráficas (formal vs. no formal emparejado en %,
    y en ingreso mediano) para una variable categórica, con numeración
    consecutiva num/num+1."""
    pct = pct_ponderado_por_grupo(df, MASK_FORMAL, col)
    barra_horizontal_formal_informal(
        pct, f'Empleo formal pleno vs. no formal, por {etiqueta_base}', '% de trabajadores dependientes',
        f'{num:02d}_{col}_formal.png', orden=orden, nota=nota_formal
    )
    if orden == 'desc':
        categorias = pct.dropna().sort_values(ascending=False).index.tolist()
    else:
        categorias = list(pct.dropna().index)
    barra_ingreso_pareada(
        ingreso_valido, col, categorias,
        f'Ingreso laboral total (mediana) por {etiqueta_base}, formal vs. no formal',
        f'{num + 1:02d}_{col}_ingreso.png', nota=nota_ingreso
    )

# --- 01-02: tipo de contrato ---
par_formal_ingreso('tipo_contrato', 'tipo de contrato', 1)

# --- 03-04: posición ocupacional ---
par_formal_ingreso('posicion_ocupacional', 'posición ocupacional', 3)

# --- 05-06: tamaño de empresa (orden ordinal, no por valor) ---
ORDEN_TAMANO = ['Solo', '2 a 3', '4 a 5', '6 a 10', '11 a 19', '20 a 30',
                '31 a 50', '51 a 100', '101 a 200', '201 o más']
pct_tamano = pct_ponderado_por_grupo(df, MASK_FORMAL, 'tamano_empresa').reindex(ORDEN_TAMANO)
barra_horizontal_formal_informal(
    pct_tamano, 'Empleo formal pleno vs. no formal, por tamaño de empresa', '% de trabajadores dependientes',
    '05_tamano_empresa_formal.png', orden=None,
    nota='Categorías ordenadas de menor a mayor tamaño (no por valor) para leer la tendencia.'
)
barra_ingreso_pareada(
    ingreso_valido, 'tamano_empresa', ORDEN_TAMANO,
    'Ingreso laboral total (mediana) por tamaño de empresa, formal vs. no formal',
    '06_tamano_empresa_ingreso.png',
    nota='Categorías ordenadas de menor a mayor tamaño (no por valor) para leer la tendencia.'
)

# --- 07-08: sector económico, top 10 por tamaño de muestra ponderado ---
top10_sectores = df.groupby('sector_economico_4d')[W].sum().sort_values(ascending=False).head(10).index
df_top_sect = df[df['sector_economico_4d'].isin(top10_sectores)]
ingreso_top_sect = ingreso_valido[ingreso_valido['sector_economico_4d'].isin(top10_sectores)]

pct_sector = pct_ponderado_por_grupo(df_top_sect, df_top_sect['empleo_formal_pleno'] == 1, 'sector_economico_4d')
barra_horizontal_formal_informal(
    pct_sector, 'Empleo formal pleno vs. no formal, por sector económico (top 10 por muestra)',
    '% de trabajadores dependientes', '07_sector_economico_formal.png'
)
categorias_sector = pct_sector.dropna().sort_values(ascending=False).index.tolist()
barra_ingreso_pareada(
    ingreso_top_sect, 'sector_economico_4d', categorias_sector,
    'Ingreso laboral total (mediana) por sector económico (top 10 por muestra), formal vs. no formal',
    '08_sector_economico_ingreso.png'
)

# --- 09-10: cómo consiguió el empleo ---
par_formal_ingreso('medio_consiguio_empleo', 'medio por el cual consiguió el empleo', 9)

# --- 11-12: consiguió el empleo por internet ---
par_formal_ingreso('consiguio_empleo_internet', 'si consiguió el empleo por internet', 11)

# --- 13: régimen de salud → ingreso formal vs. no formal (el % formal NO
# se cruza, ver nota del docstring, pero el ingreso sí puede compararse:
# fuera de "Contributivo" prácticamente no hay empleo formal pleno, así
# que esas categorías muestran la caja/barra "Formal" vacía — es
# información real, no un error) ---
categorias_regimen = mediana_ponderada_por_grupo(
    ingreso_valido, 'ingreso_laboral_total', 'regimen_salud'
).dropna().sort_values(ascending=False).index.tolist()
barra_ingreso_pareada(
    ingreso_valido, 'regimen_salud', categorias_regimen,
    'Ingreso laboral total (mediana) por régimen de salud, formal vs. no formal',
    '13_regimen_salud_ingreso.png',
    nota='Fuera de "Contributivo" casi no hay empleo formal pleno (es una de sus 6 condiciones) — '
         'la barra formal puede no aparecer en esas categorías.'
)

# --- 14: boxplot por sector económico — top 5 / bottom 5 por mediana, formal vs. no formal ---
# Muestra el RANGO salarial completo (no solo la mediana de 07-08):
# alguien con empleo no formal en un sector bien pagado puede ganar más
# que alguien formal en uno mal pagado.
top_bottom_sector = top_bottom_por_mediana(
    ingreso_valido, 'sector_economico_4d', top_n=5, min_muestra=15
)
boxplot_ingreso_formal_informal(
    ingreso_valido, 'sector_economico_4d', top_bottom_sector,
    'Rango de ingreso por sector económico — top 5 mejor pagados / bottom 5 peor pagados',
    '14_ingreso_boxplot_sector_top_bottom.png',
    nota='Ranking por mediana combinada (formal + no formal); excluye sectores con menos de '
         '15 encuestados.'
)

# =================================================================
# PARTE 4 — BENEFICIOS Y PRESTACIONES × FORMALIDAD E INGRESO
# =================================================================
# Excluidos a propósito por ser componentes del target (ver docstring):
# tiene_vacaciones, tiene_cesantias, cotiza_pension, afiliado_arl,
# regimen_salud, afiliado_caja_compensacion.

BENEFICIOS = {
    'tiene_prima_navidad': 'Prima de navidad',
    'tiene_licencia_enfermedad': 'Licencia por enfermedad pagada',
    'recibio_prima_mensual': 'Prima mensual',
    'recibio_bonificacion_mensual': 'Bonificación mensual',
    'beneficio_alimentacion_especie': 'Alimentación en especie',
    'beneficio_vivienda_especie': 'Vivienda en especie',
    'beneficio_transporte_empresa': 'Transporte de la empresa',
    'auxilio_alimentacion': 'Auxilio de alimentación',
    'auxilio_transporte': 'Auxilio de transporte',
    'recibio_prima_servicios_anual': 'Prima de servicios (12 meses)',
    'recibio_prima_navidad_anual': 'Prima de navidad (12 meses)',
    'recibio_prima_vacaciones_anual': 'Prima de vacaciones (12 meses)',
    'recibio_viaticos_anuales': 'Viáticos / bonificaciones anuales',
    'retencion_fuente': 'Retención en la fuente',
}

pct_nacional_formal = df[MASK_FORMAL][W].sum() / df[W].sum() * 100
mediana_nacional_ingreso = percentil_ponderado(
    ingreso_valido['ingreso_laboral_total'], ingreso_valido[W], 0.5
)

pct_por_beneficio = {}
med_formal_por_beneficio = {}
med_informal_por_beneficio = {}
for col, etiqueta in BENEFICIOS.items():
    pct_por_beneficio[etiqueta] = pct_positivo_ponderado_condicional(
        df, col, 'Sí', lambda s: s['empleo_formal_pleno'] == 1
    )
    mf, mi = medianas_condicionales_formal_informal(ingreso_valido, col, 'Sí', 'ingreso_laboral_total')
    med_formal_por_beneficio[etiqueta] = mf
    med_informal_por_beneficio[etiqueta] = mi

serie_pct_beneficio = pd.Series(pct_por_beneficio)
barra_horizontal_formal_informal(
    serie_pct_beneficio,
    'Empleo formal pleno vs. no formal, entre quienes SÍ reciben cada beneficio',
    '% de trabajadores dependientes', '15_beneficios_pct_formal.png',
    linea_ref=pct_nacional_formal,
    nota='No incluye vacaciones, cesantías, pensión, ARL ni caja de compensación — son parte '
         'de la definición del target, cruzarlos sería circular.'
)

# Mismo orden que la gráfica 15, para leer las dos como una sola historia
orden_beneficios = serie_pct_beneficio.sort_values(ascending=False).index.tolist()
dibujar_barras_ingreso_pareadas(
    orden_beneficios,
    [med_formal_por_beneficio[b] for b in orden_beneficios],
    [med_informal_por_beneficio[b] for b in orden_beneficios],
    'Ingreso laboral total (mediana) entre quienes SÍ reciben cada beneficio, formal vs. no formal',
    '16_beneficios_ingreso_mediano.png',
    nota='Mediana calculada solo entre quienes sí reciben cada beneficio, separada por formalidad.'
)

print(f"\nListo — 16 gráficas generadas en: {GRAFICAS_DIR}")
