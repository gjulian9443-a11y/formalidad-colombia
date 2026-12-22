import pandas as pd
from pathlib import Path

BASE = Path(r".")
RAW = BASE / "Datos Crudos"
SALIDA = BASE / "Base de Años 2023-2025"
SALIDA.mkdir(exist_ok=True)

ANIOS = [2023, 2024, 2025]
MESES = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
         'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre']

# Variables derivadas del DANE que solo existen en los archivos crudos de
# 2023 (no están en 2024 ni 2025). Se excluyen desde este punto (antes de
# concatenar) para que caracteristicas_2023_2025.csv sea consistente entre
# los tres años. Se intentó reconstruirlas desde P1906S1-S8 con la
# metodología Washington Group, pero el match con los valores oficiales de
# 2023 fue de solo ~91-98%, insuficiente para usarse en 2024-2025.
COLS_EXCLUIR_DEM = [
    'Campesina', 'Discapacidad', 'Dificultad',
    'LGB_Numerica', 'LGB_sectores', 'LGBT_Numerica', 'Trans_numerica',

    # P6050 (parentesco_jefe_hogar): revisada internamente, no aporta
    # peso ni representación real para el target ni para el simulador
    # de predicción. Se descarta desde la concatenación.
    'P6050',
]

# Variables del módulo Ocupados descartadas por el mismo criterio: no
# tienen peso ni representación para lo que se busca predecir/simular
# (empleo_formal_pleno y el simulador interactivo). Se excluyen desde
# este punto para no arrastrarlas por todo el pipeline de limpieza.
COLS_EXCLUIR_OCU = [
    'P6800',   # horas_semana_normales
    'P6850',   # horas_semana_pasada
    'P6790',   # meses_trabajados_12m
    'P6940',   # quien_paga_pension
    'P6915',   # como_cubre_salud_enfermedad
    'P3045S1', # empresa_camara_comercio
    'P3045S3', # empresa_personeria_juridica
    'P3046',   # empresa_lleva_contabilidad
]

frames_dem = []
frames_ocu = []

# Unión de columnas crudas vistas en TODOS los meses/años, antes de
# excluir nada. Se usa unión (no el conteo de un solo mes) porque el
# esquema de columnas varía entre años (p. ej. 2023 trae variables
# derivadas —Campesina, Discapacidad, LGB/Trans— que 2024 y 2025 no
# traen, y 2025 trae un par de columnas nuevas que 2023-2024 no tienen).
# Sirve para la gráfica de "variables por módulo" más abajo.
cols_crudas_dem_vistas = set()
cols_crudas_ocu_vistas = set()

for anio in ANIOS:
    for mes in MESES:
        carpeta = RAW / str(anio) / mes

        # El nombre del archivo de características varía levemente entre meses
        # (p. ej. doble espacio en 2025/Agosto), por eso se busca por patrón
        # en vez de usar el nombre exacto.
        candidatos_dem = list(carpeta.glob("Características*.CSV")) + \
                          list(carpeta.glob("Caracteristicas*.CSV"))
        if not candidatos_dem:
            raise FileNotFoundError(f"No se encontró archivo de características en {carpeta}")
        archivo_dem = candidatos_dem[0]

        archivo_ocu = carpeta / "Ocupados.CSV"
        if not archivo_ocu.exists():
            raise FileNotFoundError(f"No se encontró Ocupados.CSV en {carpeta}")

        df_dem = pd.read_csv(archivo_dem, sep=';', low_memory=False, encoding='latin-1')
        df_ocu = pd.read_csv(archivo_ocu, sep=';', low_memory=False, encoding='latin-1')

        cols_crudas_dem_vistas |= set(df_dem.columns)
        cols_crudas_ocu_vistas |= set(df_ocu.columns)

        # Excluir variables derivadas que no son consistentes entre años,
        # y variables sin peso/representación para el objetivo del proyecto
        df_dem = df_dem.drop(columns=COLS_EXCLUIR_DEM, errors='ignore')
        df_ocu = df_ocu.drop(columns=COLS_EXCLUIR_OCU, errors='ignore')

        # Trazabilidad: año/mes de origen (útil para EDA y control de calidad)
        df_dem['ANIO_ARCHIVO'] = anio
        df_dem['MES_ARCHIVO'] = mes
        df_ocu['ANIO_ARCHIVO'] = anio
        df_ocu['MES_ARCHIVO'] = mes

        frames_dem.append(df_dem)
        frames_ocu.append(df_ocu)
        print(f"{anio} {mes}: dem={len(df_dem):,}  ocu={len(df_ocu):,}")

dem_2023_2025 = pd.concat(frames_dem, ignore_index=True, sort=False)
ocu_2023_2025 = pd.concat(frames_ocu, ignore_index=True, sort=False)

dem_2023_2025.to_csv(SALIDA / "caracteristicas_2023_2025.csv", index=False)
ocu_2023_2025.to_csv(SALIDA / "ocupados_2023_2025.csv", index=False)

print(f"\nCaracterísticas 2023-2025: {len(dem_2023_2025):,} filas, {dem_2023_2025.shape[1]} columnas")
print(f"Ocupados 2023-2025:        {len(ocu_2023_2025):,} filas, {ocu_2023_2025.shape[1]} columnas")
print("Guardado.")

# =============================================================
# GRÁFICA — Variables por módulo: crudas vs. después de este pipeline
# =============================================================
# Línea gráfica: Sistema_Diseño_Visual_Tesis_V01.md (minimalista, fondo
# blanco, vinotinto #6E1423 como único acento, tipografía Montserrat —
# si no está instalada en la máquina donde corra esto, matplotlib cae
# a su fuente por defecto sin romper la ejecución).
#
# "Crudas" = unión de columnas vistas en los 36 archivos (3 años x 12
# meses) de cada módulo, antes de excluir nada.
# "Después de este pipeline" = columnas del CSV concatenado que se
# acaba de guardar (ya sin COLS_EXCLUIR_DEM/OCU, con ANIO_ARCHIVO y
# MES_ARCHIVO agregadas). La selección de variables más fina para el
# modelo (cols_demogra/cols_ocupados) ocurre después, en
# limpieza_2023_2025.py, y tiene su propia gráfica ahí.

import matplotlib.pyplot as plt

BLANCO        = '#FFFFFF'
VINOTINTO     = '#6E1423'
NEGRO_EDITOR  = '#111111'
GRIS_CARBON   = '#2C2C2C'
GRIS_MEDIO    = '#5A5A5A'
GRIS_CLARO_UI = '#888888'
GRIS_FONDO    = '#F0F0F0'

plt.rcParams['font.family'] = 'Montserrat'

GRAFICAS_DIR = BASE / "Documentación" / "Pipeline Inicial"
GRAFICAS_DIR.mkdir(parents=True, exist_ok=True)

modulos = ['Características\ngenerales', 'Ocupados']
crudas = [len(cols_crudas_dem_vistas), len(cols_crudas_ocu_vistas)]
finales = [dem_2023_2025.shape[1], ocu_2023_2025.shape[1]]
eliminadas = [c - f for c, f in zip(crudas, finales)]

x = range(len(modulos))
ancho = 0.32

fig, ax = plt.subplots(figsize=(8.5, 5.5), facecolor=BLANCO)
ax.set_facecolor(BLANCO)

barras_crudas = ax.bar(
    [i - ancho / 2 for i in x], crudas, width=ancho,
    color=GRIS_CLARO_UI, label='Crudas (unión 2023-2025)'
)
barras_finales = ax.bar(
    [i + ancho / 2 for i in x], finales, width=ancho,
    color=VINOTINTO, label='Después de este pipeline'
)

for barras, color_texto in [(barras_crudas, GRIS_CARBON), (barras_finales, VINOTINTO)]:
    for b in barras:
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 4,
                f"{int(b.get_height())}", ha='center', va='bottom',
                color=color_texto, fontsize=11, fontweight='bold')

ax.set_ylim(0, max(crudas) * 1.22)  # espacio arriba para la leyenda, sin tapar barras
ax.set_xticks(list(x))
ax.set_xticklabels(modulos, color=GRIS_CARBON, fontsize=11)
ax.set_ylabel('Número de variables', color=GRIS_MEDIO, fontsize=11)
ax.set_title('Variables por módulo: crudas vs. después del pipeline',
             color=NEGRO_EDITOR, fontsize=15, fontweight='bold', pad=15,
             loc='left')

ax.tick_params(colors=GRIS_MEDIO)
for spine in ax.spines.values():
    spine.set_visible(False)
ax.yaxis.grid(True, color=GRIS_FONDO, alpha=0.9)
ax.set_axisbelow(True)
ax.legend(frameon=False, labelcolor=GRIS_CARBON, loc='upper center',
          bbox_to_anchor=(0.5, 1.0), ncol=2, fontsize=9.5)

ax.text(
    0.5, -0.16,
    f"Características: {eliminadas[0]} variables eliminadas "
    f"(derivadas 2023-only sin match en 2024-2025, y sin peso para el modelo).\n"
    f"Ocupados: {eliminadas[1]} variables eliminadas (sin peso ni representación "
    f"para el target ni el simulador).",
    transform=ax.transAxes, ha='center', va='top',
    color=GRIS_CLARO_UI, fontsize=8.5, style='italic'
)

plt.tight_layout()
ruta_grafica = GRAFICAS_DIR / "00_variables_pipeline_inicial.png"
plt.savefig(ruta_grafica, dpi=200, facecolor=BLANCO, bbox_inches='tight')
plt.close(fig)
print(f"\nGráfica guardada: {ruta_grafica}")

