"""
Análisis descriptivo — del dato crudo a la base de trabajo (2023-2025)
=======================================================================
Script independiente de limpieza_2023_2025.py. Cuenta, en gráficas, la
historia de cómo se llegó de los módulos crudos (Características +
Ocupados) a la base final de 541,543* trabajadores dependientes con la
variable objetivo `empleo_formal_pleno` ya construida:

  Parte 0 — Punto de partida: tamaño de cada módulo antes del merge y
            cuántas variables se retuvieron de cada uno.
  Parte 1 — Las piezas del target: distribución completa de
            posicion_ocupacional (antes de filtrar) y de los 6
            componentes Sí/No que arman empleo_formal_pleno.
  Parte 2 — El embudo: características -> ocupados -> merge -> filtro
            de dependientes, qué se excluyó y cómo queda por año.
  Parte 3 — Columnas eliminadas por nulos estructurales.
  Parte 4 — Imputaciones aplicadas (y lo que queda pendiente).
  Cierre  — Tarjeta resumen de la base de trabajo final.

(*) La cifra exacta depende del corte vigente en metricas_embudo.json,
generado por limpieza_2023_2025.py — no se hardcodea acá.

Este script NO construye el dataset — solo lee metricas_embudo.json
(generado por limpieza_2023_2025.py) y los CSV pre-merge para las dos
primeras gráficas de tamaño de módulo. Cero lógica de negocio acá,
sigue la misma separación de responsabilidades que analisis_descriptivo.py.
"""

import os
import json
import glob
import pandas as pd
import matplotlib.pyplot as plt

# ---------------------------------------------------------------
# Paleta y tipografía — Sistema_Diseño_Visual_Tesis_V01.md
# Minimalista, fondo blanco, un solo color de acento (vinotinto).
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
METRICAS_PATH = os.path.join(BASE, "Documentación", "Pipeline Inicial", "metricas_embudo.json")
GRAFICAS_DIR = os.path.join(BASE, "Documentación", "EDA Base Objetivo")
os.makedirs(GRAFICAS_DIR, exist_ok=True)

for _f in glob.glob(os.path.join(GRAFICAS_DIR, "*.png")):
    try:
        os.remove(_f)
    except OSError:
        pass  # archivo abierto en otro programa — se sobrescribe igual

with open(METRICAS_PATH, encoding='utf-8') as f:
    M = json.load(f)

print(f"Métricas cargadas desde: {METRICAS_PATH}")
print(f"Claves disponibles: {list(M.keys())}")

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


def barra_horizontal(serie, titulo, xlabel, nombre_archivo, color=VINOTINTO,
                      formato='{:,.0f}', nota=None):
    """Barra horizontal genérica de conteos, ya ordenada desc por el caller."""
    fig, ax = plt.subplots(figsize=(8.5, max(3, 0.5 * len(serie) + 1.4)), facecolor=BLANCO)
    ax.set_facecolor(BLANCO)
    y_pos = range(len(serie))
    colores = color if isinstance(color, list) else [color] * len(serie)
    ax.barh(y_pos, serie.values, color=colores, height=0.62)
    for i, v in enumerate(serie.values):
        ax.text(v + max(serie.values) * 0.012, i, formato.format(v), va='center',
                ha='left', color=GRIS_CARBON, fontsize=9.5, fontweight='bold')
    ax.set_yticks(list(y_pos))
    ax.set_yticklabels(serie.index, color=GRIS_CARBON, fontsize=10)
    ax.invert_yaxis()
    ax.set_xlabel(xlabel, color=GRIS_MEDIO, fontsize=11)
    ax.set_title(titulo, color=NEGRO_EDITORIAL, fontsize=14, fontweight='bold', pad=15, loc='left')
    if nota:
        ax.text(0, -1.0 / max(len(serie), 1), nota, transform=ax.transAxes,
                ha='left', va='top', color=GRIS_CLARO_UI, fontsize=8, style='italic')
    estilo_ejes(ax, eje='x')
    guardar(fig, nombre_archivo)


def barras_agrupadas(categorias, series_dict, titulo, ylabel, nombre_archivo,
                      colores=(GRIS_CLARO_UI, VINOTINTO), nota=None):
    """Barras verticales agrupadas — para comparar 2 series por categoría."""
    x = range(len(categorias))
    ancho = 0.32
    fig, ax = plt.subplots(figsize=(8, 5.5), facecolor=BLANCO)
    ax.set_facecolor(BLANCO)
    n = len(series_dict)
    offsets = [(-((n - 1) / 2) + i) * ancho for i in range(n)]
    max_val = 0
    for (nombre, valores), off, color in zip(series_dict.items(), offsets, colores):
        pos = [i + off for i in x]
        barras = ax.bar(pos, valores, width=ancho, color=color, label=nombre)
        max_val = max(max_val, max(valores))
        for b in barras:
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + max_val * 0.015,
                    f"{int(b.get_height()):,}", ha='center', va='bottom',
                    color=GRIS_CARBON, fontsize=9.5, fontweight='bold')
    ax.set_xticks(list(x))
    ax.set_xticklabels(categorias, color=GRIS_CARBON, fontsize=11)
    ax.set_ylabel(ylabel, color=GRIS_MEDIO, fontsize=11)
    ax.set_ylim(0, max_val * 1.22)
    ax.set_title(titulo, color=NEGRO_EDITORIAL, fontsize=15, fontweight='bold', pad=15, loc='left')
    ax.legend(frameon=False, labelcolor=GRIS_CARBON, loc='upper center',
              bbox_to_anchor=(0.5, 1.0), ncol=n, fontsize=9.5)
    if nota:
        ax.text(0.5, -0.14, nota, transform=ax.transAxes, ha='center', va='top',
                color=GRIS_CLARO_UI, fontsize=8.5, style='italic')
    estilo_ejes(ax)
    guardar(fig, nombre_archivo)


def embudo(etapas, valores, titulo, nombre_archivo):
    """Barras horizontales decrecientes tipo embudo, con el % de retención
    respecto a la etapa anterior anotado entre barras."""
    fig, ax = plt.subplots(figsize=(9, 5.5), facecolor=BLANCO)
    ax.set_facecolor(BLANCO)
    y_pos = range(len(etapas))
    max_val = max(valores)
    colores = [VINOTINTO_CLARO, GRIS_CLARO_UI, GRIS_CARBON, VINOTINTO][:len(etapas)]
    ax.barh(y_pos, valores, color=colores, height=0.55)
    for i, v in enumerate(valores):
        ax.text(v + max_val * 0.012, i, f"{v:,.0f}", va='center', ha='left',
                color=GRIS_CARBON, fontsize=10.5, fontweight='bold')
        if i > 0:
            pct = v / valores[i - 1] * 100
            ax.text(max_val * 1.02, i - 0.5, f"{pct:.1f}% de la etapa anterior",
                    va='center', ha='left', color=VINOTINTO, fontsize=8.5, style='italic')
    ax.set_yticks(list(y_pos))
    ax.set_yticklabels(etapas, color=GRIS_CARBON, fontsize=11)
    ax.invert_yaxis()
    ax.set_xlim(0, max_val * 1.5)
    ax.set_xlabel('Filas', color=GRIS_MEDIO, fontsize=11)
    ax.set_title(titulo, color=NEGRO_EDITORIAL, fontsize=15, fontweight='bold', pad=15, loc='left')
    estilo_ejes(ax, eje='x')
    guardar(fig, nombre_archivo)


# =================================================================
# PARTE 0 — Punto de partida: tamaño de módulos y selección de variables
# =================================================================

# --- 01: filas por módulo, antes del merge ---
filas_pre = M['filas_pre_merge']
serie = pd.Series(
    {'Características\ngenerales': filas_pre['caracteristicas_generales'],
     'Ocupados': filas_pre['ocupados']}
).sort_values(ascending=False)
barra_horizontal(
    serie,
    'Punto de partida: filas por módulo (antes del merge)',
    'Filas', '01_filas_por_modulo_pre_merge.png',
    nota='Cada módulo del GEIH encuesta a la misma persona con preguntas distintas; '
         'se unen más adelante por directorio + secuencia_p + orden.'
)

# --- 02: columnas originales vs. retenidas por módulo (selección fina) ---
sv = M['seleccion_variables']
barras_agrupadas(
    ['Características\ngenerales', 'Ocupados'],
    {
        'Después de pipeline_2023_2025.py': [sv['caracteristicas_generales']['originales'],
                                              sv['ocupados']['originales']],
        'Retenidas en limpieza_2023_2025.py': [sv['caracteristicas_generales']['retenidas'],
                                                sv['ocupados']['retenidas']],
    },
    'Selección fina de variables por módulo',
    'Número de columnas', '02_seleccion_variables_por_modulo.png',
    nota='Columnas de partida = salida de pipeline_2023_2025.py (crudas ya sin variables '
         'inconsistentes 2023-only). La selección fina ocurre en limpieza_2023_2025.py.'
)

# =================================================================
# PARTE 1 — Las piezas del target
# =================================================================

# --- 03: distribución completa de posicion_ocupacional (antes de filtrar) ---
pos = pd.Series(M['posicion_ocupacional_completa']).sort_values(ascending=False)
DEPENDIENTES = {'Empleado particular', 'Empleado gobierno', 'Empleado doméstico', 'Jornalero / peón'}
colores_pos = [VINOTINTO if cat in DEPENDIENTES else GRIS_CLARO_UI for cat in pos.index]
barra_horizontal(
    pos,
    'Posición ocupacional — universo completo (después del merge, antes de filtrar)',
    'Filas', '03_posicion_ocupacional_completa.png',
    color=colores_pos,
    nota='En vinotinto: las 4 categorías que se conservan como "dependientes". '
         'En gris: cuenta propia, patrón, familiar sin remuneración y otros — excluidos.'
)

# --- 04: componentes del target (% Sí de cada uno, sobre dependientes) ---
comp = M['componentes_target']
nombres_comp = {
    'cotiza_pension': 'Cotiza a pensión',
    'afiliado_arl': 'Afiliado a ARL',
    'tiene_vacaciones': 'Tiene vacaciones pagadas',
    'tiene_cesantias': 'Tiene cesantías',
    'regimen_salud': 'Régimen de salud contributivo',
    'afiliado_caja_compensacion': 'Afiliado a caja de compensación',
}
pct_si = {}
for col, etiqueta in nombres_comp.items():
    conteos = comp[col]
    total_col = sum(conteos.values())
    if col == 'regimen_salud':
        positivos = conteos.get('Contributivo', 0)
    else:
        positivos = conteos.get('Sí', 0)
    pct_si[etiqueta] = positivos / total_col * 100
serie_comp = pd.Series(pct_si).sort_values(ascending=False)
barra_horizontal(
    serie_comp,
    'Los 6 componentes de empleo_formal_pleno — % que cumple cada condición',
    '% de trabajadores dependientes', '04_componentes_target.png',
    formato='{:.1f}%',
    nota='empleo_formal_pleno = 1 solo si TODAS las condiciones se cumplen a la vez '
         '(no es el promedio de estas 6 barras).'
)

# =================================================================
# PARTE 2 — El embudo de filas
# =================================================================

# --- 05: embudo característica -> ocupados -> merge -> dependientes ---
emb = M['embudo']
etapas = ['Características\ngenerales', 'Ocupados', 'Merge\n(inner join)', 'Trabajadores\ndependientes']
valores = [emb['caracteristicas_generales'], emb['ocupados'],
           emb['despues_del_merge'], emb['trabajadores_dependientes']]
embudo(etapas, valores, 'Embudo: de los módulos crudos a la base de trabajo', '05_embudo_filas.png')

# --- 06: qué se excluyó al filtrar a dependientes ---
exc = pd.Series(M['excluidos_por_posicion']).sort_values(ascending=False)
barra_horizontal(
    exc,
    'Filas excluidas al filtrar a trabajadores dependientes',
    'Filas excluidas', '06_excluidos_por_posicion.png',
    color=GRIS_CLARO_UI,
    nota='Cuenta propia y patrón/empleador miden formalidad con otra lógica (tamaño de empresa); '
         'familiar sin remuneración y sin remuneración en negocio ajeno no pueden tener relación laboral formal.'
)

# --- 07: filas finales por año ---
por_anio = pd.Series(M['filas_dependientes_por_anio']).sort_index()
fig, ax = plt.subplots(figsize=(7, 5), facecolor=BLANCO)
ax.set_facecolor(BLANCO)
barras = ax.bar(por_anio.index.astype(str), por_anio.values, color=VINOTINTO, width=0.5)
for b in barras:
    ax.text(b.get_x() + b.get_width() / 2, b.get_height() + max(por_anio.values) * 0.015,
            f"{int(b.get_height()):,}", ha='center', va='bottom',
            color=GRIS_CARBON, fontsize=10.5, fontweight='bold')
ax.set_ylim(0, max(por_anio.values) * 1.18)
ax.set_ylabel('Trabajadores dependientes', color=GRIS_MEDIO, fontsize=11)
ax.set_title('Trabajadores dependientes tras el filtro, por año',
             color=NEGRO_EDITORIAL, fontsize=15, fontweight='bold', pad=15, loc='left')
estilo_ejes(ax)
guardar(fig, '07_filas_finales_por_anio.png')

# =================================================================
# PARTE 3 — Columnas eliminadas por nulos estructurales
# =================================================================

col_nulos = pd.Series(M['columnas_eliminadas_nulos_pct']).sort_values(ascending=False)
barra_horizontal(
    col_nulos,
    'Columnas eliminadas — % de nulos estructurales',
    '% de nulos', '08_columnas_eliminadas_nulos.png',
    formato='{:.1f}%',
    nota='permanencia_trabajo: solo independientes. tipo_institucion_educ: solo quienes estudian '
         'actualmente. tipo_empresa_contratante: solo empleados tercerizados.'
)

# =================================================================
# PARTE 4 — Imputaciones aplicadas
# =================================================================

imp = M['imputaciones']
etiquetas_imp = {
    'area_titulo': "area_titulo\n→ 'Sin título'",
    'titulo_mayor_nivel': "titulo_mayor_nivel\n→ 'Ninguno' / 'Sin título'",
    'jornalero_no_aplica': "17 columnas (jornaleros)\n→ 'No aplica'",
    'minutos_desplazamiento': "minutos_desplazamiento\n→ 0",
    'regimen_salud': "regimen_salud\n→ 'No aplica'",
    'tipo_contrato': "tipo_contrato\n→ 'Sin contrato escrito'",
    'codigo_oficio': "codigo_oficio\n→ 'Sin información'",
    'sector_economico_4d': "sector_economico_4d\n→ 'Sin información'",
}
filas_por_var = {}
for clave, etiqueta in etiquetas_imp.items():
    d = imp[clave]
    if clave == 'area_titulo':
        filas_por_var[etiqueta] = d['filas_estructurales'] + d['filas_residuales']
    elif clave == 'titulo_mayor_nivel':
        filas_por_var[etiqueta] = d['filas_estructurales'] + d['filas_residuales']
    elif clave == 'jornalero_no_aplica':
        filas_por_var[etiqueta] = d['filas_jornaleros_afectadas']
    else:
        filas_por_var[etiqueta] = d['filas']

serie_imp = pd.Series(filas_por_var).sort_values(ascending=False)
barra_horizontal(
    serie_imp,
    'Filas resueltas por imputación — categorías estructurales',
    'Filas imputadas', '09_imputaciones_resumen.png',
    nota="Todas etiquetadas con una categoría explícita ('No aplica'/'Sin información'/etc.), "
         'nunca imputación estadística — en todos los casos el nulo tiene una causa estructural '
         'confirmada (salto de cuestionario GEIH), no es no-respuesta.'
)

# --- 10: nulos totales antes vs. después de imputar + lo que queda pendiente ---
nt = M['nulos_totales']
pendientes = M.get('pendientes_imputacion_cuantitativa', {})
fig, ax = plt.subplots(figsize=(7, 5), facecolor=BLANCO)
ax.set_facecolor(BLANCO)
etiquetas_nt = ['Antes de\nimputar', 'Después de\nimputar']
valores_nt = [nt['antes_de_imputar'], nt['despues_de_imputar']]
colores_nt = [GRIS_CLARO_UI, VINOTINTO]
barras = ax.bar(etiquetas_nt, valores_nt, color=colores_nt, width=0.45)
for b in barras:
    ax.text(b.get_x() + b.get_width() / 2, b.get_height() + max(valores_nt) * 0.015,
            f"{int(b.get_height()):,}", ha='center', va='bottom',
            color=GRIS_CARBON, fontsize=11, fontweight='bold')
ax.set_ylim(0, max(valores_nt) * 1.18)
ax.set_ylabel('Total de celdas nulas en el dataset', color=GRIS_MEDIO, fontsize=11)
ax.set_title('Nulos totales antes vs. después de imputar',
             color=NEGRO_EDITORIAL, fontsize=15, fontweight='bold', pad=15, loc='left')
if pendientes:
    nota_pend = 'Pendiente (imputación cuantitativa, no resuelto aún): ' + ', '.join(
        f"{col} ({d['filas']:,} filas, {d['porcentaje']}%)" for col, d in pendientes.items()
    )
    ax.text(0.5, -0.16, nota_pend, transform=ax.transAxes, ha='center', va='top',
            color=GRIS_CLARO_UI, fontsize=8, style='italic', wrap=True)
estilo_ejes(ax)
guardar(fig, '10_nulos_antes_despues.png')

# =================================================================
# CIERRE — Tarjeta resumen de la base de trabajo final
# =================================================================

tgt = M['target']
pct_formal = tgt['formal_pleno_1'] / tgt['total'] * 100

fig, ax = plt.subplots(figsize=(9, 5.5), facecolor=BLANCO)
ax.set_facecolor(BLANCO)
ax.axis('off')
ax.add_patch(plt.Rectangle((0, 0), 1, 1, transform=ax.transAxes,
                            facecolor=BLANCO, edgecolor=VINOTINTO, linewidth=2))

lineas = [
    ("Base de trabajo — trabajadores dependientes 2023-2025", NEGRO_EDITORIAL, 16, 'bold'),
    (f"{emb['trabajadores_dependientes']:,} filas", VINOTINTO, 30, 'bold'),
    (f"de {emb['despues_del_merge']:,} filas tras el merge "
     f"({emb['caracteristicas_generales']:,} características + {emb['ocupados']:,} ocupados)",
     GRIS_MEDIO, 10, 'normal'),
    ("", GRIS_MEDIO, 4, 'normal'),
    (f"empleo_formal_pleno = 1 → {tgt['formal_pleno_1']:,} ({pct_formal:.1f}%)", GRIS_CARBON, 13, 'bold'),
    (f"empleo_formal_pleno = 0 → {tgt['formal_pleno_0']:,} ({100 - pct_formal:.1f}%)", GRIS_CARBON, 13, 'bold'),
    ("", GRIS_MEDIO, 4, 'normal'),
    (f"Nulos resueltos por imputación estructural: "
     f"{nt['antes_de_imputar'] - nt['despues_de_imputar']:,} de {nt['antes_de_imputar']:,}",
     GRIS_CLARO_UI, 9, 'italic'),
    (f"Pendiente: imputación cuantitativa de {len(pendientes)} variable(s) "
     f"(salario_base, ingreso_laboral_total)", GRIS_CLARO_UI, 9, 'italic'),
]

y = 0.88
for texto, color, size, weight in lineas:
    style = 'italic' if weight == 'italic' else 'normal'
    fw = 'bold' if weight == 'bold' else 'normal'
    ax.text(0.5, y, texto, transform=ax.transAxes, ha='center', va='top',
            color=color, fontsize=size, fontweight=fw, fontstyle=style)
    y -= 0.10 if texto else 0.05

guardar(fig, '11_tarjeta_resumen_cierre.png')

print("\nListo — 11 gráficas generadas en:", GRAFICAS_DIR)
