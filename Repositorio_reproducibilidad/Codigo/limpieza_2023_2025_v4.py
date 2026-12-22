import os
import re
import json
import pandas as pd
import numpy as np

BASE = r"."
BASE_ANIOS = fr"{BASE}\Base de Años 2023-2025"
CROSSWALKS = fr"{BASE}\Datos Crudos\Crosswalks"

# =============================================================
# PASO 0: CARGA DE DATOS CONCATENADOS (2023-2025)
# Generados por pipeline_2023_2025.py
# =============================================================

df_demogra = pd.read_csv(fr"{BASE_ANIOS}\caracteristicas_2023_2025.csv", low_memory=False)
df_Ocupados = pd.read_csv(fr"{BASE_ANIOS}\ocupados_2023_2025.csv", low_memory=False)

print(f"Características cargadas: {df_demogra.shape[0]:,} filas x {df_demogra.shape[1]} columnas")
# [v4b] Distribución cruda de P6430 (posición ocupacional) por año, para el anexo [22]
_p6430 = (df_Ocupados.groupby(['PER', 'P6430']).size().unstack(fill_value=0))
print("\nP6430 crudo por año:\n", _p6430)
print(f"Ocupados cargados:        {df_Ocupados.shape[0]:,} filas x {df_Ocupados.shape[1]} columnas")

# -------------------------------------------------------------
# Métricas para analisis_pipeline_objetivo.py (ver ese script para
# las gráficas — este archivo solo acumula números, cero matplotlib).
# -------------------------------------------------------------
metricas = {
    'p6430_crudo_por_anio': {str(a): {str(int(k)): int(v) for k, v in fila.items()}
                             for a, fila in _p6430.iterrows()},
    'filas_pre_merge': {
        'caracteristicas_generales': int(df_demogra.shape[0]),
        'ocupados': int(df_Ocupados.shape[0]),
    }
}

# =============================================================
# PASO 1: SELECCIÓN DE VARIABLES — MÓDULO CARACTERÍSTICAS
# =============================================================
#
# NOTA IMPORTANTE — cambios respecto a la versión 2023 (Pruebas.py):
#
# 'Campesina', 'Discapacidad', 'Dificultad' y las variables LGB/Trans
# se EXCLUYEN del pipeline 2023-2025. Estas variables derivadas por el
# DANE solo existen en los archivos crudos de 2023; no están presentes
# en 2024 ni 2025. Se intentó reconstruirlas desde las preguntas base
# (P1906S1-S8) con la metodología Washington Group, pero el match con
# los valores oficiales de 2023 fue de solo ~91-98%, insuficiente para
# usarse como verdad derivada en 2024-2025. Decisión: excluir para
# mantener el dataset consistente entre los tres años.
#
# Como consecuencia también se excluyen las preguntas base asociadas
# (P1906S1-S8, P2057/P2059/P2061) ya que solo servían para construir
# esas variables consolidadas.
#
# También se excluye P6050 (parentesco_jefe_hogar) desde pipeline_2023_2025.py:
# revisada internamente, no aporta peso ni representación real para el
# target ni para el simulador de predicción. Por eso ya no aparece en
# caracteristicas_2023_2025.csv ni en la selección de abajo.

cols_demogra = [
    # Llave de unión
    'DIRECTORIO', 'SECUENCIA_P', 'ORDEN',

    # Contexto geográfico y muestral
    'DPTO',       # Departamento
    'CLASE',      # Urbano (1) / Rural (2)
    'FEX_C18',    # Factor de expansión — solo para estadísticas descriptivas ponderadas
    'MES',        # Mes de la encuesta
    'PER',        # Año de la encuesta

    # Sociodemográficas
    'P3271',      # Sexo al nacer
    'P6040',      # Edad (años cumplidos)
    'P6070',      # Estado civil
    'P6080',      # Pertenencia étnica

    # Educación
    'P6160',      # ¿Sabe leer y escribir?
    'P6170',      # ¿Asiste a institución educativa?
    'P3041',      # Tipo de institución (pública/privada)
    'P3042',      # Nivel educativo alcanzado
    'P3042S1',    # Último grado o semestre aprobado
    'P3043',      # Título de mayor nivel
    'P3043S1',    # Área del título

    # Salud
    'P6090',      # ¿Afiliado a seguridad social en salud?
    'P6100',      # Régimen de salud (contributivo, subsidiado…)
    'P6110',      # [v4] ¿Quién paga la afiliación a salud? (5 = no paga, es beneficiario)
]

df_demogra_sel = df_demogra[cols_demogra].copy()

print(f"\nColumnas originales: {df_demogra.shape[1]}")
print(f"Columnas retenidas:  {df_demogra_sel.shape[1]}")
print(f"Filas:               {df_demogra_sel.shape[0]:,}")

metricas['seleccion_variables'] = {
    'caracteristicas_generales': {
        'originales': int(df_demogra.shape[1]),
        'retenidas': int(df_demogra_sel.shape[1]),
    }
}

# =============================================================
# PASO 2: RENOMBRAR COLUMNAS Y RECODIFICAR VALORES — CARACTERÍSTICAS
# =============================================================

rename_cols = {
    'DIRECTORIO'  : 'directorio',
    'SECUENCIA_P' : 'secuencia_p',
    'ORDEN'       : 'orden',
    'DPTO'        : 'departamento',
    'CLASE'       : 'zona',
    'FEX_C18'     : 'factor_expansion',
    'MES'         : 'mes',
    'PER'         : 'anio',
    'P3271'       : 'sexo',
    'P6040'       : 'edad',
    'P6070'       : 'estado_civil',
    'P6080'       : 'etnia',
    'P6160'       : 'sabe_leer_escribir',
    'P6170'       : 'asiste_institucion_educ',
    'P3041'       : 'tipo_institucion_educ',
    'P3042'       : 'nivel_educativo',
    'P3042S1'     : 'ultimo_grado_aprobado',
    'P3043'       : 'titulo_mayor_nivel',
    'P3043S1'     : 'area_titulo',
    'P6090'       : 'afiliado_salud',
    'P6100'       : 'regimen_salud',
    'P6110'       : 'quien_paga_salud',   # [v4]
}

df_demogra_sel = df_demogra_sel.rename(columns=rename_cols)

# --- Recodificación de valores categóricos ---

df_demogra_sel['zona'] = df_demogra_sel['zona'].map({
    1: 'Cabecera',
    2: 'Resto'
})

df_demogra_sel['departamento'] = df_demogra_sel['departamento'].map({
    5: 'Antioquia', 8: 'Atlántico', 11: 'Bogotá D.C.', 13: 'Bolívar',
    15: 'Boyacá', 17: 'Caldas', 18: 'Caquetá', 19: 'Cauca',
    20: 'Cesar', 23: 'Córdoba', 25: 'Cundinamarca', 27: 'Chocó',
    41: 'Huila', 44: 'La Guajira', 47: 'Magdalena', 50: 'Meta',
    52: 'Nariño', 54: 'Norte de Santander', 63: 'Quindío',
    66: 'Risaralda', 68: 'Santander', 70: 'Sucre', 73: 'Tolima',
    76: 'Valle del Cauca', 81: 'Arauca', 85: 'Casanare',
    86: 'Putumayo', 88: 'San Andrés', 91: 'Amazonas', 94: 'Guainía',
    95: 'Guaviare', 97: 'Vaupés', 99: 'Vichada'
})

df_demogra_sel['sexo'] = df_demogra_sel['sexo'].map({
    1: 'Masculino',
    2: 'Femenino'
})

df_demogra_sel['estado_civil'] = df_demogra_sel['estado_civil'].map({
    1: 'Unión libre < 2 años',
    2: 'Unión libre >= 2 años',
    3: 'Casado(a)',
    4: 'Separado(a) / divorciado(a)',
    5: 'Viudo(a)',
    6: 'Soltero(a)'
})

df_demogra_sel['etnia'] = df_demogra_sel['etnia'].map({
    1: 'Indígena',
    2: 'Gitano (Rom)',
    3: 'Raizal del archipiélago',
    4: 'Palenquero',
    5: 'Negro / afrodescendiente',
    6: 'Ninguno'
})

df_demogra_sel['sabe_leer_escribir'] = df_demogra_sel['sabe_leer_escribir'].map({
    1: 'Sí',
    2: 'No'
})

df_demogra_sel['asiste_institucion_educ'] = df_demogra_sel['asiste_institucion_educ'].map({
    1: 'Sí',
    2: 'No'
})

df_demogra_sel['tipo_institucion_educ'] = df_demogra_sel['tipo_institucion_educ'].map({
    1: 'Pública',
    2: 'Privada'
})

df_demogra_sel['nivel_educativo'] = df_demogra_sel['nivel_educativo'].map({
    1:  'Ninguno',
    2:  'Preescolar',
    3:  'Básica primaria',
    4:  'Básica secundaria',
    5:  'Media académica',
    6:  'Media técnica',
    7:  'Normalista',
    8:  'Técnica profesional',
    9:  'Tecnológica',
    10: 'Universitaria',
    11: 'Especialización',
    12: 'Maestría',
    13: 'Doctorado',
    99: 'No sabe / No informa'
})

df_demogra_sel['titulo_mayor_nivel'] = df_demogra_sel['titulo_mayor_nivel'].map({
    1:  'Ninguno',
    2:  'Media académica (Bachillerato clásico)',
    3:  'Media técnica (Bachillerato técnico)',
    4:  'Normalista',
    5:  'Técnica profesional',
    6:  'Tecnológica',
    7:  'Universitaria',
    8:  'Especialización',
    9:  'Maestría',
    10: 'Doctorado',
    99: 'No sabe / No informa'
})

df_demogra_sel['afiliado_salud'] = df_demogra_sel['afiliado_salud'].map({
    1: 'Sí',
    2: 'No',
    9: 'No sabe'
})

df_demogra_sel['regimen_salud'] = df_demogra_sel['regimen_salud'].map({
    1: 'Contributivo',
    2: 'Especial',
    3: 'Subsidiado',
    9: 'No sabe'
})

# [v4] Quién paga la afiliación a salud (P6110). 5 = beneficiario (no paga).
# SOLO para construir el target. NO debe entrar como predictor en los modelos
# (se deriva del target).
df_demogra_sel['quien_paga_salud'] = df_demogra_sel['quien_paga_salud'].map({
    1: 'Comparte con la empresa',
    2: 'Le descuentan de la pensión',
    3: 'Paga la totalidad',
    4: 'Paga completamente la empresa',
    5: 'Beneficiario (no paga)',
    9: 'No sabe',
})

print("\nShape final características:", df_demogra_sel.shape)
print(df_demogra_sel.dtypes)

# =============================================================
# DECODIFICACIÓN DE area_titulo (P3043S1) con índice CINE-F
# =============================================================

df_cine = pd.read_excel(
    fr"{CROSSWALKS}\indice-CINE-F-2013-AC-2024.xlsx",
    sheet_name='INDICE_CINE_F',
    header=3
)
df_cine.columns = ['codigo', 'descripcion']
df_cine = df_cine.dropna(subset=['codigo'])
df_cine['codigo'] = df_cine['codigo'].astype(str).str.strip()
# Algunas descripciones traen tabs/espacios sueltos en el Excel fuente
# (ej. "\tContabilidad e Impuestos") — sin este strip quedan como texto
# roto en cualquier tabla o gráfica que use area_titulo.
df_cine['descripcion'] = df_cine['descripcion'].astype(str).str.strip()
df_cine = df_cine[df_cine['codigo'].str.match(r'^\d{4}$')]
mapa_cine = (
    df_cine
    .drop_duplicates(subset='codigo', keep='first')
    .set_index('codigo')['descripcion']
    .to_dict()
)

# En la GEIH los códigos vienen sin cero inicial (488 en vez de 0488)
codigo_area_titulo_4d = (
    df_demogra_sel['area_titulo']
    .dropna()
    .astype(int)
    .astype(str)
    .str.zfill(4)
)
df_demogra_sel['area_titulo'] = codigo_area_titulo_4d.map(mapa_cine)

print("\nValores únicos decodificados (area_titulo):", df_demogra_sel['area_titulo'].nunique())
print(f"Nulos: {df_demogra_sel['area_titulo'].isna().sum()} (personas sin título = esperado)")

# --- Nivel agregado: campo amplio CINE-F (11 categorías, primeros 2
#     dígitos del código de 4 dígitos) — útil para el modelo, donde 111
#     categorías de campo detallado son demasiadas dummies para un glm.
#     area_titulo (detallado) se conserva intacto para el análisis
#     descriptivo; area_titulo_campo_amplio es la versión agregada para
#     modelar. Se reconstruye "propagando hacia abajo" el encabezado de
#     CAMPO AMPLIO de la estructura original del Excel (no está en
#     df_cine porque esas filas de encabezado no tienen código de 4
#     dígitos y quedaron fuera al construir mapa_cine). ---
df_cine_bruto = pd.read_excel(
    fr"{CROSSWALKS}\indice-CINE-F-2013-AC-2024.xlsx",
    sheet_name='INDICE_CINE_F',
    header=None
)
# IMPORTANTE: este archivo es un ÍNDICE ALFABÉTICO por palabra clave, no
# una lista ordenada por código — un código como "0231" puede aparecer
# listado primero bajo el encabezado "01 EDUCACIÓN" (entrada cruzada de
# "formación docente en artes") antes de llegar a su propio bloque "02".
# Por eso NO se puede derivar el campo amplio rastreando bajo qué
# encabezado aparece cada código (eso asignaría el campo amplio
# equivocado a los códigos con entradas cruzadas). En cambio, se arma la
# tabla de los 11 campos amplios directamente de los encabezados
# "CAMPO AMPLIO" (fijos y sin ambigüedad: 00 a 10) y cada código se
# clasifica por su propio prefijo numérico de 2 dígitos contra esa
# tabla — así el resultado no depende de en qué bloque del índice
# aparece el código.
mapa_campo_amplio = {}
for _, fila in df_cine_bruto.iterrows():
    c1 = fila[1]
    if pd.notna(c1) and str(c1).strip().startswith('CAMPO AMPLIO'):
        texto = str(c1).strip().replace('CAMPO AMPLIO', '').strip().strip('"')
        mapa_campo_amplio[texto[:2]] = texto

df_demogra_sel['area_titulo_campo_amplio'] = codigo_area_titulo_4d.str[:2].map(mapa_campo_amplio)
print(f"Valores únicos (area_titulo_campo_amplio): {df_demogra_sel['area_titulo_campo_amplio'].nunique()}")

# =============================================================
# PASO 1: SELECCIÓN DE VARIABLES — MÓDULO OCUPADOS
# =============================================================

cols_ocupados = [
    # --- Llave de unión con Características Generales ---
    'DIRECTORIO', 'SECUENCIA_P', 'ORDEN',
    #
    # NOTA: horas_semana_normales, horas_semana_pasada, meses_trabajados_12m,
    # quien_paga_pension, como_cubre_salud_enfermedad, empresa_camara_comercio,
    # empresa_personeria_juridica y empresa_lleva_contabilidad se excluyeron
    # desde pipeline_2023_2025.py — revisadas internamente, no aportan peso ni
    # representación real para el target ni para el simulador de predicción.
    # Ya no están en ocupados_2023_2025.csv, por eso no aparecen abajo.

    # --- Variables para construir empleo_formal (variable objetivo) ---
    'P6450',      # Contrato verbal o escrito
    'P6920',      # ¿Cotizando actualmente a fondo de pensiones?
    'P6990',      # ¿Afiliado a ARL (riesgos laborales)?
    'P6424S1',    # ¿Tiene derecho a vacaciones pagadas?
    'P6424S2',    # ¿Tiene derecho a prima de navidad?
    'P6424S3',    # ¿Tiene derecho a cesantías?

    # --- Características del contrato y empleo ---
    'P6440',      # ¿Tiene algún tipo de contrato (verbal o escrito)?
    'P6460',      # Contrato a término indefinido (1) o fijo (2)
    'P6430',      # Posición ocupacional
    'P6426',      # Tiempo continuo trabajando en esta empresa
    'P6780',      # El trabajo es permanente / temporal / estacional
    'P6410',      # La empresa contratante es (pública, privada, mixta…)

    # --- Ingresos ---
    # NOTA: P6500 (salario_base) se excluye a propósito. La variable
    # objetivo continua del simulador es ingreso_laboral_total (INGLABO),
    # que ya incorpora salario_base + horas extra + pagos en especie/
    # beneficios (definición DANE). Mantener salario_base como predictor
    # sería casi tautológico para modelar ingreso_laboral_total (se estaría
    # prediciendo el todo a partir de casi todas sus partes) — el mismo
    # criterio de no-circularidad que ya se aplicó a los componentes de
    # empleo_formal_pleno (ver sección 13.2 de contexto_proyecto.md).
    # Además, al quitarla, la imputación cuantitativa pendiente se reduce
    # a una sola variable (ingreso_laboral_total) en vez de dos variables
    # correlacionadas que habría que reconciliar entre sí.
    'INGLABO',    # Ingresos laborales consolidados (DANE) — variable objetivo continua del simulador

    # --- Horas extras ---
    'P6510',      # ¿Recibió ingresos por horas extras el mes pasado?

    # --- Beneficios y prestaciones ---
    'P6424S5',    # ¿Tiene licencia por enfermedad pagada?
    'P6545',      # ¿Recibió primas mensuales el mes pasado?
    'P6580',      # ¿Recibió bonificaciones mensuales el mes pasado?
    'P6590',      # ¿Recibió alimentación como pago en especie?
    'P6600',      # ¿Recibió vivienda como pago en especie?
    'P6610',      # ¿Utiliza transporte de la empresa?
    'P6585S1',    # ¿Recibió auxilio de alimentación?
    'P6585S2',    # ¿Recibió auxilio de transporte?
    'P6630S1',    # ¿Recibió prima de servicios en los últimos 12 meses?
    'P6630S2',    # ¿Recibió prima de navidad en los últimos 12 meses?
    'P6630S3',    # ¿Recibió prima de vacaciones en los últimos 12 meses?
    'P6630S4',    # ¿Recibió viáticos o bonificaciones anuales?

    # --- Seguridad social ---
    'P9450',      # ¿Afiliado a caja de compensación familiar?

    # --- Formalidad de la empresa ---
    'P3069',      # Tamaño de la empresa

    # --- Lugar de trabajo ---
    'P6880',      # Dónde realiza principalmente su trabajo

    # --- Cómo consiguió el empleo ---
    'P3363',      # Medio principal para conseguir el empleo actual
    'P9440',      # ¿Lo consiguió a través de internet?

    # --- Retención en la fuente ---
    'P3364',      # ¿Le descontaron retención en la fuente el mes pasado?

    # --- Satisfacción y percepción laboral ---
    'P7170S1',    # ¿Satisfecho con su trabajo actual?
    'P7170S5',    # ¿Satisfecho con beneficios y prestaciones?
    'P7170S6',    # ¿Satisfecho con su jornada laboral?
    'P7130',      # ¿Desea cambiar de trabajo?
    'P514',       # ¿Considera su empleo estable?

    # --- Movilidad al trabajo ---
    'P1881',      # Medio de transporte al trabajo
    'P1882',      # Tiempo de desplazamiento al trabajo

    # --- Clasificaciones derivadas DANE ---
    'RAMA4D_R4',  # Sector económico CIIU 4 dígitos
    'OFICIO_C8',  # Código de oficio / ocupación (CNO C8)
]

df_ocupados_sel = df_Ocupados[cols_ocupados].copy()

print(f"\nColumnas originales:  {df_Ocupados.shape[1]}")
print(f"Columnas retenidas:   {df_ocupados_sel.shape[1]}")
print(f"Filas:                {df_ocupados_sel.shape[0]:,}")

metricas['seleccion_variables']['ocupados'] = {
    'originales': int(df_Ocupados.shape[1]),
    'retenidas': int(df_ocupados_sel.shape[1]),
}

# =============================================================
# PASO 2: RENOMBRAR COLUMNAS Y RECODIFICAR VALORES — OCUPADOS
# =============================================================

rename_cols_oc = {
    'DIRECTORIO'  : 'directorio',
    'SECUENCIA_P' : 'secuencia_p',
    'ORDEN'       : 'orden',

    'P6450'       : 'contrato_escrito',
    'P6920'       : 'cotiza_pension',
    'P6990'       : 'afiliado_arl',
    'P6424S1'     : 'tiene_vacaciones',
    'P6424S2'     : 'tiene_prima_navidad',
    'P6424S3'     : 'tiene_cesantias',

    'P6440'       : 'tiene_contrato',
    'P6460'       : 'tipo_contrato',
    'P6430'       : 'posicion_ocupacional',
    'P6426'       : 'meses_en_empresa',
    'P6780'       : 'permanencia_trabajo',
    'P6410'       : 'tipo_empresa_contratante',

    # P6500 (salario_base) excluida — ver nota en cols_ocupados arriba
    'INGLABO'     : 'ingreso_laboral_total',

    'P6510'       : 'recibio_horas_extra',

    'P6424S5'     : 'tiene_licencia_enfermedad',
    'P6545'       : 'recibio_prima_mensual',
    'P6580'       : 'recibio_bonificacion_mensual',
    'P6590'       : 'beneficio_alimentacion_especie',
    'P6600'       : 'beneficio_vivienda_especie',
    'P6610'       : 'beneficio_transporte_empresa',
    'P6585S1'     : 'auxilio_alimentacion',
    'P6585S2'     : 'auxilio_transporte',
    'P6630S1'     : 'recibio_prima_servicios_anual',
    'P6630S2'     : 'recibio_prima_navidad_anual',
    'P6630S3'     : 'recibio_prima_vacaciones_anual',
    'P6630S4'     : 'recibio_viaticos_anuales',

    'P9450'       : 'afiliado_caja_compensacion',

    'P3069'       : 'tamano_empresa',

    'P6880'       : 'lugar_trabajo',

    'P3363'       : 'medio_consiguio_empleo',
    'P9440'       : 'consiguio_empleo_internet',

    'P3364'       : 'retencion_fuente',

    'P7170S1'     : 'satisfecho_trabajo',
    'P7170S5'     : 'satisfecho_beneficios',
    'P7170S6'     : 'satisfecho_jornada',
    'P7130'       : 'desea_cambiar_trabajo',
    'P514'        : 'empleo_estable_percibido',

    'P1881'       : 'medio_transporte_trabajo',
    'P1882'       : 'minutos_desplazamiento',

    'RAMA4D_R4'   : 'sector_economico_4d',
    'OFICIO_C8'   : 'codigo_oficio',
}

df_ocupados_sel = df_ocupados_sel.rename(columns=rename_cols_oc)

# --- Recodificación de valores categóricos ---

mapa_si_no = {1: 'Sí', 2: 'No', 9: 'No sabe'}

df_ocupados_sel['contrato_escrito'] = df_ocupados_sel['contrato_escrito'].map({
    1: 'Verbal',
    2: 'Escrito',
    9: 'No sabe'
})

for col in ['tiene_vacaciones', 'tiene_prima_navidad',
            'tiene_cesantias', 'tiene_licencia_enfermedad']:
    df_ocupados_sel[col] = df_ocupados_sel[col].map({1: 'Sí', 2: 'No'})

df_ocupados_sel['cotiza_pension'] = df_ocupados_sel['cotiza_pension'].map({
    1: 'Sí',
    2: 'No',
    3: 'Ya es pensionado'
})

df_ocupados_sel['afiliado_arl'] = df_ocupados_sel['afiliado_arl'].map(mapa_si_no)

df_ocupados_sel['tiene_contrato'] = df_ocupados_sel['tiene_contrato'].map({1: 'Sí', 2: 'No'})

df_ocupados_sel['tipo_contrato'] = df_ocupados_sel['tipo_contrato'].map({
    1: 'Indefinido',
    2: 'Fijo',
    9: 'No sabe'
})

df_ocupados_sel['posicion_ocupacional'] = df_ocupados_sel['posicion_ocupacional'].map({
    1: 'Empleado particular',
    2: 'Empleado gobierno',
    3: 'Empleado doméstico',
    4: 'Cuenta propia',
    5: 'Patrón / empleador',
    6: 'Familiar sin remuneración',
    7: 'Sin remuneración en negocio ajeno',
    8: 'Jornalero / peón',
    9: 'Otro'
})

df_ocupados_sel['permanencia_trabajo'] = df_ocupados_sel['permanencia_trabajo'].map({
    1: 'Ocasional',
    2: 'Estacional',
    3: 'Permanente',
    4: 'Otro'
})

df_ocupados_sel['tipo_empresa_contratante'] = df_ocupados_sel['tipo_empresa_contratante'].map({
    1: 'Empresa de servicios temporales',
    2: 'Cooperativa de trabajo asociado',
    3: 'Empresa asociativa de trabajo',
    4: 'Otra'
})

df_ocupados_sel['recibio_horas_extra'] = df_ocupados_sel['recibio_horas_extra'].map(mapa_si_no)

cols_beneficios = [
    'recibio_prima_mensual', 'recibio_bonificacion_mensual',
    'beneficio_alimentacion_especie', 'beneficio_vivienda_especie',
    'beneficio_transporte_empresa', 'auxilio_alimentacion', 'auxilio_transporte',
]
for col in cols_beneficios:
    df_ocupados_sel[col] = df_ocupados_sel[col].map(mapa_si_no)

for col in ['recibio_prima_servicios_anual', 'recibio_prima_navidad_anual',
            'recibio_prima_vacaciones_anual', 'recibio_viaticos_anuales']:
    df_ocupados_sel[col] = df_ocupados_sel[col].map({1: 'Sí', 2: 'No'})

df_ocupados_sel['afiliado_caja_compensacion'] = df_ocupados_sel['afiliado_caja_compensacion'].map(mapa_si_no)

df_ocupados_sel['tamano_empresa'] = df_ocupados_sel['tamano_empresa'].map({
    1:  'Solo',
    2:  '2 a 3',
    3:  '4 a 5',
    4:  '6 a 10',
    5:  '11 a 19',
    6:  '20 a 30',
    7:  '31 a 50',
    8:  '51 a 100',
    9:  '101 a 200',
    10: '201 o más'
})

df_ocupados_sel['lugar_trabajo'] = df_ocupados_sel['lugar_trabajo'].map({
    1:  'En vivienda propia',
    2:  'En otras viviendas',
    3:  'En kiosco / caseta',
    4:  'En vehículo',
    5:  'De puerta en puerta',
    6:  'En la calle (ambulante)',
    7:  'Local fijo / oficina / fábrica',
    8:  'En el campo / mar / río',
    9:  'En obra de construcción',
    10: 'En mina o cantera',
    11: 'Otro'
})

df_ocupados_sel['medio_consiguio_empleo'] = df_ocupados_sel['medio_consiguio_empleo'].map({
    1: 'Familiares / amigos / colegas',
    2: 'Envió hoja de vida a empresas',
    3: 'Agencia / bolsa de empleo / SENA / SPE',
    4: 'Avisos clasificados',
    5: 'Convocatoria',
    6: 'Otro medio',
    9: 'No sabe'
})

df_ocupados_sel['consiguio_empleo_internet'] = df_ocupados_sel['consiguio_empleo_internet'].map({1: 'Sí', 2: 'No'})

df_ocupados_sel['retencion_fuente'] = df_ocupados_sel['retencion_fuente'].map(mapa_si_no)

for col in ['satisfecho_trabajo', 'satisfecho_beneficios', 'satisfecho_jornada',
            'desea_cambiar_trabajo', 'empleo_estable_percibido']:
    df_ocupados_sel[col] = df_ocupados_sel[col].map({1: 'Sí', 2: 'No'})

df_ocupados_sel['medio_transporte_trabajo'] = df_ocupados_sel['medio_transporte_trabajo'].map({
    1:  'Bus intermunicipal',
    2:  'Bus urbano',
    3:  'A pie',
    4:  'Metro',
    5:  'Transporte articulado (TM / MIO)',
    6:  'Taxi',
    7:  'Transporte de la empresa',
    8:  'Automóvil particular',
    9:  'Lancha / canoa',
    10: 'Caballo',
    11: 'Moto',
    12: 'Mototaxi',
    13: 'Bicicleta',
    14: 'No se desplaza',
    15: 'Otro'
})

# sector_economico_4d, codigo_oficio — se dejan con código numérico para
# cruce posterior con clasificadores CIIU y CNO

print("\nShape final ocupados:", df_ocupados_sel.shape)
print(df_ocupados_sel.dtypes)

# =============================================================
# DECODIFICACIÓN DE sector_economico_4d con CIIU 4 A.C. (2022)
# =============================================================

df_ciiu_bruto = pd.read_excel(
    fr"{CROSSWALKS}\Estructura-detallada-CIIU-4AC-2022.xlsx",
    sheet_name='CIIU 4 A.C. (2022)',
    header=None
)

df_ciiu = df_ciiu_bruto[df_ciiu_bruto[2].notna() & (df_ciiu_bruto[2] != 'Clase')][[2, 3]].copy()
df_ciiu.columns = ['codigo', 'descripcion']
df_ciiu['codigo'] = df_ciiu['codigo'].astype(str).str.strip()

mapa_ciiu = df_ciiu.set_index('codigo')['descripcion'].to_dict()

codigo_sector_4d = (
    df_ocupados_sel['sector_economico_4d']
    .dropna()
    .astype(int)
    .astype(str)
    .str.zfill(4)
)
df_ocupados_sel['sector_economico_4d'] = codigo_sector_4d.map(mapa_ciiu)

print(f"\nValores únicos decodificados (sector_economico_4d): {df_ocupados_sel['sector_economico_4d'].nunique()}")
print(f"Nulos: {df_ocupados_sel['sector_economico_4d'].isna().sum()} (esperado ~0)")

# --- Nivel agregado: sección CIIU (21 categorías, letra A-U) — útil
#     para el modelo, donde 497 clases de 4 dígitos son demasiadas
#     dummies para un glm. sector_economico_4d (detallado) se conserva
#     intacto para el análisis descriptivo; sector_economico_seccion es
#     la versión agregada para modelar. La sección no es un prefijo
#     numérico del código de clase (a diferencia de CINE-F/CUOC), así
#     que se reconstruye "propagando hacia abajo" el encabezado
#     "SECCIÓN X" de la estructura original del Excel hasta la
#     siguiente clase de 4 dígitos. ---
mapa_seccion = {}
seccion_actual = None
for _, fila in df_ciiu_bruto.iterrows():
    division, clase, desc = fila[0], fila[2], fila[3]
    if pd.notna(division) and str(division).strip().startswith('SECCIÓN'):
        letra = str(division).strip().replace('SECCIÓN', '').strip()
        seccion_actual = f"{letra} - {str(desc).strip()}"
        continue
    if pd.notna(clase) and str(clase).strip() != 'Clase':
        mapa_seccion[str(clase).strip()] = seccion_actual

df_ocupados_sel['sector_economico_seccion'] = codigo_sector_4d.map(mapa_seccion)
print(f"Valores únicos (sector_economico_seccion): {df_ocupados_sel['sector_economico_seccion'].nunique()}")

# =============================================================
# DECODIFICACIÓN DE codigo_oficio con CUOC 2025
# =============================================================

df_cuoc_bruto = pd.read_excel(
    fr"{CROSSWALKS}\Anexo_6_Perfiles_Ocupacionales_CUOC_2025.xlsx",
    sheet_name='Ocupación'
)

df_cuoc = df_cuoc_bruto[['Unnamed: 6', 'Unnamed: 7']].copy()
df_cuoc.columns = ['codigo', 'descripcion']
df_cuoc = df_cuoc[df_cuoc['codigo'].notna() & (df_cuoc['codigo'] != 'Código del Grupo Primario')]
df_cuoc['codigo'] = df_cuoc['codigo'].astype(str).str.strip()

mapa_cuoc = (
    df_cuoc
    .drop_duplicates(subset='codigo', keep='first')
    .set_index('codigo')['descripcion']
    .to_dict()
)

codigo_oficio_4d = (
    df_ocupados_sel['codigo_oficio']
    .dropna()
    .astype(int)
    .astype(str)
    .str.zfill(4)
)
df_ocupados_sel['codigo_oficio'] = codigo_oficio_4d.map(mapa_cuoc)

print(f"\nValores únicos decodificados (codigo_oficio): {df_ocupados_sel['codigo_oficio'].nunique()}")
print(f"Nulos: {df_ocupados_sel['codigo_oficio'].isna().sum()} (esperado ~0)")

# --- Nivel agregado: Gran Grupo CUOC (10 categorías, primer dígito del
#     código de grupo primario) — útil para el modelo, donde 443 grupos
#     primarios son demasiadas dummies para un glm. codigo_oficio
#     (detallado) se conserva intacto para el análisis descriptivo;
#     oficio_gran_grupo es la versión agregada para modelar. El Gran
#     Grupo ya viene como columna propia en la misma hoja del CUOC
#     (Unnamed: 0 / Unnamed: 1), y el primer dígito del código de grupo
#     primario coincide con el código de Gran Grupo por construcción
#     jerárquica de la clasificación. ---
df_gran_grupo = df_cuoc_bruto.iloc[:, [0, 1]].copy()
df_gran_grupo.columns = ['codigo', 'nombre']
# NOTA: se seleccionan estas dos columnas por POSICIÓN (no por nombre
# 'Unnamed: 0'/'Unnamed: 1' como en el resto del script) porque la
# celda superior izquierda de esta hoja sí trae texto (el título de la
# hoja fusionado en varias celdas), así que pandas nombra esa primera
# columna con ese texto largo en vez de 'Unnamed: 0'.
df_gran_grupo = df_gran_grupo[
    df_gran_grupo['codigo'].notna() & (df_gran_grupo['codigo'] != 'Código del Gran Grupo')
].copy()
df_gran_grupo['codigo'] = df_gran_grupo['codigo'].astype(str).str.strip()
mapa_gran_grupo = (
    df_gran_grupo
    .drop_duplicates(subset='codigo', keep='first')
    .set_index('codigo')['nombre']
    .to_dict()
)

df_ocupados_sel['oficio_gran_grupo'] = codigo_oficio_4d.str[:1].map(mapa_gran_grupo)
print(f"Valores únicos (oficio_gran_grupo): {df_ocupados_sel['oficio_gran_grupo'].nunique()}")

# =============================================================
# MERGE — Características Generales + Ocupados
# Llave compuesta: directorio + secuencia_p + orden
# =============================================================
#
# NOTA: se verificó con muestras de los 3 años que directorio+secuencia_p+orden
# no se repite entre meses/años distintos (el DIRECTORIO ya codifica la ronda
# de la encuesta), por lo que la llave de 2023 sigue siendo válida. Aun así se
# deja el chequeo de duplicados abajo como salvaguarda al correr el dataset completo.

df_ocupados_carac = pd.merge(
    df_demogra_sel,
    df_ocupados_sel,
    on=['directorio', 'secuencia_p', 'orden'],
    how='inner'
)

print(f"\nFilas Características Generales: {df_demogra_sel.shape[0]:,}")
print(f"Filas Ocupados:                  {df_ocupados_sel.shape[0]:,}")
print(f"Filas después del merge:         {df_ocupados_carac.shape[0]:,}")
print(f"Columnas:                        {df_ocupados_carac.shape[1]}")

# Distribución completa de posicion_ocupacional ANTES de filtrar a
# dependientes — para la gráfica que justifica visualmente el filtro.
metricas['posicion_ocupacional_completa'] = {
    k: int(v) for k, v in
    df_ocupados_carac['posicion_ocupacional']
    .value_counts(dropna=False)
    .rename(index={np.nan: 'Sin información'})
    .items()
}

duplicados = df_ocupados_carac.duplicated(subset=['directorio', 'secuencia_p', 'orden']).sum()
print(f"\nFilas duplicadas en llave: {duplicados}")
if duplicados > 0:
    print(">> ATENCIÓN: con varios años/meses la llave directorio+secuencia_p+orden")
    print(">> puede no ser única. Revisar antes de continuar con el filtro de dependientes.")

# =============================================================
# Guardado intermedio (hasta el merge) — para inspección antes
# de continuar con el filtro de dependientes, targets e imputación
# =============================================================
#
# NOTA: con los 3 años completos el merge supera 1,077,520 filas, por
# encima del límite de Excel (1,048,576 filas por hoja). Por eso este
# checkpoint intermedio se guarda en .csv en vez de .xlsx. El dataset
# final (después del filtro de dependientes) sí quedará dentro del
# límite y podrá guardarse en .xlsx como en Pruebas.py.

# =============================================================
# FILTRO — Solo trabajadores dependientes (asalariados)
# =============================================================
#
# Se excluyen las siguientes posiciones ocupacionales:
# - Cuenta propia (4): formalidad medida por tamaño de empresa, lógica diferente
# - Patrón / empleador (5): mismo caso que cuenta propia
# - Familiar sin remuneración (6): por definición no puede tener relación laboral formal
# - Sin remuneración en negocio ajeno (7): ídem
# - Otro (9): categoría residual sin clasificación clara
#
# Se conservan:
# - Empleado particular
# - Empleado gobierno
# - Empleado doméstico
# - Jornalero / peón

filas_antes_filtro = df_ocupados_carac.shape[0]

posiciones_dependientes = [
    'Empleado particular',
    'Empleado gobierno',
    'Empleado doméstico',
    'Jornalero / peón'
]

# Guardar el detalle de lo excluido, para tener registro de qué se filtró
excluidos = df_ocupados_carac[
    ~df_ocupados_carac['posicion_ocupacional'].isin(posiciones_dependientes)
].copy()

df_ocupados_carac = df_ocupados_carac[
    df_ocupados_carac['posicion_ocupacional'].isin(posiciones_dependientes)
].copy()

print(f"Filas antes del filtro:   {filas_antes_filtro:,}")
print(f"Filas excluidas:          {excluidos.shape[0]:,}")
print(f"Filas después del filtro: {df_ocupados_carac.shape[0]:,}")
print(f"\nDistribución de lo excluido por posición ocupacional:")
print(excluidos['posicion_ocupacional'].value_counts(dropna=False))
print(f"\nDistribución final por posición ocupacional (dependientes):")
print(df_ocupados_carac['posicion_ocupacional'].value_counts())

# Desglose del filtro por año, para verificar que el criterio se aplica
# de forma consistente en 2023, 2024 y 2025
print(f"\nFilas después del filtro por año:")
print(df_ocupados_carac.groupby('anio').size())

metricas['embudo'] = {
    'caracteristicas_generales': int(df_demogra_sel.shape[0]),
    'ocupados': int(df_ocupados_sel.shape[0]),
    'despues_del_merge': int(filas_antes_filtro),
    'trabajadores_dependientes': int(df_ocupados_carac.shape[0]),
}
metricas['excluidos_por_posicion'] = {
    k: int(v) for k, v in
    excluidos['posicion_ocupacional']
    .value_counts(dropna=False)
    .rename(index={np.nan: 'Sin información'})
    .items()
}
metricas['filas_dependientes_por_anio'] = {
    str(k): int(v) for k, v in df_ocupados_carac.groupby('anio').size().items()
}

# =============================================================
# CREACIÓN DE VARIABLE OBJETIVO — empleo_formal_pleno
# =============================================================
#
# A partir de este pipeline (2023-2025) se trabaja SOLO con
# empleo_formal_pleno. empleo_formal_dane queda descartado como target.
#
# Definición (piso legal mínimo de un contrato laboral formal en Colombia,
# según se implementó y validó en Pruebas.py para 2023):
#   - Cotiza a fondo de pensiones, O ya es pensionado (P6920 = 3)
#   - Afiliado a ARL (riesgos laborales)
#   - Tiene derecho a vacaciones pagadas
#   - Tiene derecho a cesantías
#   - Régimen de salud contributivo (el empleador aporta)
#   - Afiliado a caja de compensación familiar
#
# [FIX 18 oct 2026] Pensionados que trabajan: por ley no cotizan, así que
# exigir cotiza_pension == 'Sí' los dejaba 100% como no formales (7,386
# filas; 3,691 cumplen las otras 5 condiciones). Subestimaba la formalidad
# en 55+ hasta ~10 pp. Ver Modelos R/Descriptivo Formalidad Edad Sexo.R.
#
# NOTA: contrato_escrito y tiene_prima_navidad NO se incluyen aquí,
# a diferencia de la definición documentada originalmente en
# contexto_proyecto.md (7 condiciones). Se mantiene la versión de 6
# condiciones porque es la que ya se implementó y validó en el pipeline
# de 2023.

# [v4 · 28 nov 2026] Nueva definición ("garantías del puesto"), a raíz de los
# comentarios [11]-[13] del tutor:
#   - Salud: debe ser cotizante (régimen Contributivo/Especial Y quien_paga_salud
#     distinto de 'Beneficiario (no paga)'). Un beneficiario no tiene la
#     garantía por el puesto.
#   - Pensión: cotiza ('Sí'), salvo pensionados, que no cotizan por ley. Para
#     ellos solo se evalúan las 4 garantías del puesto (ARL, vacaciones,
#     cesantías, caja de compensación) y no se exige salud ni pensión.
d = df_ocupados_carac
es_pensionado = d['cotiza_pension'] == 'Ya es pensionado'
cuatro_puesto = (
    (d['afiliado_arl']               == 'Sí') &
    (d['tiene_vacaciones']           == 'Sí') &
    (d['tiene_cesantias']            == 'Sí') &
    (d['afiliado_caja_compensacion'] == 'Sí')
)
salud_cotizante = (
    d['regimen_salud'].isin(['Contributivo', 'Especial']) &
    (d['quien_paga_salud'] != 'Beneficiario (no paga)')
)
d['empleo_formal_pleno'] = np.where(
    es_pensionado,
    cuatro_puesto,
    (d['cotiza_pension'] == 'Sí') & salud_cotizante & cuatro_puesto
).astype(int)

# Auditoría del cambio de definición (se guarda en metricas)
_def_anterior = (
    d['cotiza_pension'].isin(['Sí', 'Ya es pensionado']) & cuatro_puesto &
    d['regimen_salud'].isin(['Contributivo', 'Especial'])
).astype(int)
print(f"\n[v4] Formal pleno, definición anterior: {_def_anterior.mean()*100:.2f}% | "
      f"nueva: {d['empleo_formal_pleno'].mean()*100:.2f}%")
print(f"[v4] Filas que cambian de 1 a 0: {int(((_def_anterior==1)&(d['empleo_formal_pleno']==0)).sum()):,} | "
      f"de 0 a 1: {int(((_def_anterior==0)&(d['empleo_formal_pleno']==1)).sum()):,}")
metricas['cambio_definicion_target_v4'] = {
    'pct_anterior': round(float(_def_anterior.mean()*100), 3),
    'pct_nueva': round(float(d['empleo_formal_pleno'].mean()*100), 3),
    '1_a_0': int(((_def_anterior==1)&(d['empleo_formal_pleno']==0)).sum()),
    '0_a_1': int(((_def_anterior==0)&(d['empleo_formal_pleno']==1)).sum()),
    'beneficiarios_salud': int((d['quien_paga_salud']=='Beneficiario (no paga)').sum()),
}

# -------------------------------------------------------------
# Verificación
# -------------------------------------------------------------
total = len(df_ocupados_carac)
formales = df_ocupados_carac['empleo_formal_pleno'].sum()

print(f"Total trabajadores dependientes: {total:,}")
print(f"Empleo formal pleno = 1:         {formales:,} ({formales/total*100:.1f}%)")
print(f"Empleo formal pleno = 0:         {total-formales:,} ({(total-formales)/total*100:.1f}%)")

# Desglose por año, para verificar que no hay un sesgo temporal fuerte
# en la variable objetivo
print(f"\n% de empleo formal pleno por año:")
print(df_ocupados_carac.groupby('anio')['empleo_formal_pleno'].mean().mul(100).round(1))

metricas['target'] = {
    'total': int(total),
    'formal_pleno_1': int(formales),
    'formal_pleno_0': int(total - formales),
}

pens_formales = int(((df_ocupados_carac['cotiza_pension'] == 'Ya es pensionado') &
                     (df_ocupados_carac['empleo_formal_pleno'] == 1)).sum())
print(f"Pensionados que cuentan como formal pleno: {pens_formales:,}")  # esperado 3,691
metricas['target']['pensionados_formal_pleno'] = pens_formales

# Distribución Sí/No (u otro) de cada uno de los 6 componentes que arman
# empleo_formal_pleno — para mostrar de dónde sale el % final
componentes_target = [
    'cotiza_pension', 'afiliado_arl', 'tiene_vacaciones',
    'tiene_cesantias', 'regimen_salud', 'quien_paga_salud', 'afiliado_caja_compensacion',
]
metricas['componentes_target'] = {
    col: {
        k: int(v) for k, v in
        df_ocupados_carac[col].value_counts(dropna=False)
        .rename(index={np.nan: 'Sin información'})
        .items()
    }
    for col in componentes_target
}

# =============================================================
# ANÁLISIS DE NULOS — df_ocupados_carac (2023-2025, dependientes)
# =============================================================

total = len(df_ocupados_carac)

nulos = (df_ocupados_carac
         .isnull()
         .sum()
         .reset_index()
         .rename(columns={'index': 'columna', 0: 'nulos'}))

nulos['porcentaje'] = (nulos['nulos'] / total * 100).round(1)
nulos = nulos.sort_values('porcentaje', ascending=False)

print(f"Total filas:     {total:,}")
print(f"Total columnas:  {df_ocupados_carac.shape[1]}")
print(f"\nSin nulos: {(nulos['nulos'] == 0).sum()} columnas")
print(f"Con nulos: {(nulos['nulos'] > 0).sum()} columnas")
print(f"\n{'Columna':<40} {'Nulos':>7} {'%':>7}")
print("-" * 57)
for _, row in nulos[nulos['nulos'] > 0].iterrows():
    print(f"{row['columna']:<40} {int(row['nulos']):>7,} {row['porcentaje']:>6.1f}%")

metricas['nulos_totales'] = {'antes_de_imputar': int(nulos['nulos'].sum())}

# -------------------------------------------------------------
# Desglose de nulos por año — para las columnas con más nulos
# (permite ver si el problema es parejo en 2023-2025 o si algún
# año concentra el faltante, p. ej. por un cambio de cuestionario)
# -------------------------------------------------------------
cols_con_nulos = nulos[nulos['nulos'] > 0]['columna'].tolist()

if cols_con_nulos:
    print("\n% de nulos por año (columnas con nulos):")
    nulos_por_anio = (
        df_ocupados_carac
        .groupby('anio')[cols_con_nulos]
        .apply(lambda x: (x.isnull().sum() / len(x) * 100).round(1))
    )
    print(nulos_por_anio.T)

# -------------------------------------------------------------
# Diagnóstico de tipo_contrato — 100% estructural, sin residuales.
# Confirmado con el profesor en sesión de agosto 2026: se trata con
# 'Sin contrato escrito' (ver bloque de imputación más abajo).
# -------------------------------------------------------------
print(pd.crosstab(df_ocupados_carac['contrato_escrito'],
                   df_ocupados_carac['tipo_contrato'].isna(),
                   margins=True))

# =============================================================
# ELIMINACIÓN DE COLUMNAS — nulos estructurales / no aplican
# =============================================================
# permanencia_trabajo, tipo_institucion_educ y tipo_empresa_contratante:
# nulos estructurales confirmados (~92-100%, consistentes en los 3 años).
#
# (quien_paga_pension, empresa_camara_comercio, empresa_personeria_juridica
# y empresa_lleva_contabilidad ya no llegan hasta acá — se excluyeron desde
# pipeline_2023_2025.py por no aportar peso ni representación al target
# ni al simulador.)

cols_eliminar = [
    'permanencia_trabajo',       # ~99.9% — solo independientes
    'tipo_institucion_educ',     # ~94%   — solo quienes estudian actualmente
    'tipo_empresa_contratante',  # ~92-93% — solo empleados tercerizados
]

cols_eliminar_presentes = [c for c in cols_eliminar if c in df_ocupados_carac.columns]

print("Columnas eliminadas:")
metricas['columnas_eliminadas_nulos_pct'] = {}
for c in cols_eliminar_presentes:
    pct = df_ocupados_carac[c].isnull().mean() * 100
    print(f"  {c}: {pct:.1f}% nulos")
    metricas['columnas_eliminadas_nulos_pct'][c] = round(float(pct), 1)

df_ocupados_carac = df_ocupados_carac.drop(columns=cols_eliminar_presentes)

print(f"\nColumnas después de eliminar: {df_ocupados_carac.shape[1]}")

# =============================================================
# area_titulo — 'Sin título' solo para quien realmente no tiene título
# =============================================================
# Los 256 casos donde titulo_mayor_nivel indica un título formal pero
# area_titulo quedó nulo (no-respuesta genuina, confirmado que
# nivel_educativo es coherente con el título) se resuelven más abajo,
# agrupados también bajo 'Sin título' por su volumen insignificante.

titulos_formales = ['Técnica profesional', 'Tecnológica', 'Universitaria',
                     'Especialización', 'Maestría', 'Doctorado']

mask_sin_titulo = (
    ~df_ocupados_carac['titulo_mayor_nivel'].isin(titulos_formales) &
    df_ocupados_carac['area_titulo'].isna()
)

print(f"\nFilas etiquetadas 'Sin título': {mask_sin_titulo.sum():,}")

df_ocupados_carac.loc[mask_sin_titulo, 'area_titulo'] = 'Sin título'

nulos_restantes_area = df_ocupados_carac['area_titulo'].isna().sum()
print(f"Nulos restantes en area_titulo (título sí, área no — a resolver): {nulos_restantes_area}")
filas_area_titulo_estructural = int(mask_sin_titulo.sum())
filas_area_titulo_residual = int(nulos_restantes_area)

# Los 256 casos residuales (título formal confirmado, pero sin área de
# estudio registrada) son no-respuesta genuina y quedan como fracción
# mínima del dataset (0.05%). No se justifica un modelo de imputación
# aparte para tan pocos casos: se agrupan también bajo 'Sin título' por
# consistencia con el resto de la columna, en vez de dejarlos en NaN.
df_ocupados_carac['area_titulo'] = df_ocupados_carac['area_titulo'].fillna('Sin título')
print(f"Nulos finales en area_titulo: {df_ocupados_carac['area_titulo'].isna().sum()}")

# area_titulo_campo_amplio se derivó del mismo código crudo que
# area_titulo (antes de esta imputación) — donde el código era nulo,
# ambas columnas quedaron nulas por igual. Se replica aquí la misma
# imputación 'Sin título' para que la columna agregada no se quede
# desincronizada del estado final de area_titulo (bug detectado: sin
# este fillna, area_titulo_campo_amplio conservaba ~59% de nulos aun
# cuando area_titulo ya no tenía ninguno).
df_ocupados_carac['area_titulo_campo_amplio'] = df_ocupados_carac['area_titulo_campo_amplio'].fillna('Sin título')
print(f"Nulos finales en area_titulo_campo_amplio: {df_ocupados_carac['area_titulo_campo_amplio'].isna().sum()}")

metricas.setdefault('imputaciones', {})['area_titulo'] = {
    'valor_imputado': 'Sin título',
    'filas_estructurales': filas_area_titulo_estructural,
    'filas_residuales': filas_area_titulo_residual,
}

# =============================================================
# titulo_mayor_nivel — mismo patrón: nulos por bajo nivel educativo
# =============================================================
# Diagnóstico primero: revisar si los nulos de titulo_mayor_nivel se
# concentran en nivel_educativo bajo (todavía no alcanza un nivel que
# produzca título formal), igual que hicimos con area_titulo.

print("nivel_educativo vs titulo_mayor_nivel nulo:")
print(pd.crosstab(df_ocupados_carac['nivel_educativo'],
                   df_ocupados_carac['titulo_mayor_nivel'].isna(), margins=True))

# Niveles donde todavía no se puede tener un título formal
niveles_sin_titulo = ['Ninguno', 'Preescolar', 'Básica primaria', 'Básica secundaria']

mask_sin_titulo_nivel = (
    df_ocupados_carac['nivel_educativo'].isin(niveles_sin_titulo) &
    df_ocupados_carac['titulo_mayor_nivel'].isna()
)

print(f"\nFilas etiquetadas 'Ninguno' en titulo_mayor_nivel: {mask_sin_titulo_nivel.sum():,}")

df_ocupados_carac.loc[mask_sin_titulo_nivel, 'titulo_mayor_nivel'] = 'Ninguno'

nulos_restantes_titulo = df_ocupados_carac['titulo_mayor_nivel'].isna().sum()
print(f"Nulos restantes en titulo_mayor_nivel (nivel medio/alto, sin título registrado): {nulos_restantes_titulo}")
filas_titulo_estructural = int(mask_sin_titulo_nivel.sum())
filas_titulo_residual = int(nulos_restantes_titulo)

# Solo quedan 4 filas (0.001% del dataset) con nivel_educativo medio/alto
# pero sin título mayor registrado (probablemente todavía cursando, sin
# terminar). Volumen insignificante — se agrupan bajo 'Sin título' por
# consistencia con area_titulo, en vez de dejarlas en NaN.
df_ocupados_carac['titulo_mayor_nivel'] = df_ocupados_carac['titulo_mayor_nivel'].fillna('Sin título')
print(f"Nulos finales en titulo_mayor_nivel: {df_ocupados_carac['titulo_mayor_nivel'].isna().sum()}")

metricas['imputaciones']['titulo_mayor_nivel'] = {
    'valor_imputado': 'Ninguno / Sin título',
    'filas_estructurales': filas_titulo_estructural,
    'filas_residuales': filas_titulo_residual,
}

# =============================================================
# ANÁLISIS DE NULOS — después de estos cambios
# =============================================================

total = len(df_ocupados_carac)

nulos = (df_ocupados_carac
         .isnull()
         .sum()
         .reset_index()
         .rename(columns={'index': 'columna', 0: 'nulos'}))

nulos['porcentaje'] = (nulos['nulos'] / total * 100).round(1)
nulos = nulos.sort_values('porcentaje', ascending=False)

print(f"\nTotal filas:     {total:,}")
print(f"Total columnas:  {df_ocupados_carac.shape[1]}")
print(f"\nSin nulos: {(nulos['nulos'] == 0).sum()} columnas")
print(f"Con nulos: {(nulos['nulos'] > 0).sum()} columnas")
print(f"\n{'Columna':<40} {'Nulos':>7} {'%':>7}")
print("-" * 57)
for _, row in nulos[nulos['nulos'] > 0].iterrows():
    print(f"{row['columna']:<40} {int(row['nulos']):>7,} {row['porcentaje']:>6.1f}%")

# =============================================================
# IMPUTACIÓN — Jornalero / peón: nulos estructurales por salto
# de cuestionario (no no-respuesta)
# =============================================================
# Verificado con crosstab: 433 filas quedan nulas simultáneamente en 17
# columnas de beneficios/prestaciones/formalidad de empresa, y 76 de esas
# 433 (los que además tienen tiene_contrato == 'No') también nulas en 5
# columnas de tipo de contrato/prestaciones asociadas. El 100% de ambos
# grupos son posicion_ocupacional == 'Jornalero / peón', consistente en
# los tres años — el cuestionario del GEIH no les hace esas preguntas
# porque no aplican a su forma de contratación informal por jornal.
# Se categoriza como 'No aplica' en vez de imputar estadísticamente.

cols_no_aplica_jornalero = [
    # Grupo de 433: beneficios/prestaciones (menos empresa_personeria_juridica
    # y empresa_lleva_contabilidad, que ya no están en el dataset — se
    # excluyeron desde pipeline_2023_2025.py por no aportar al target)
    'beneficio_vivienda_especie', 'retencion_fuente',
    'recibio_prima_navidad_anual', 'recibio_horas_extra',
    'recibio_prima_vacaciones_anual', 'recibio_bonificacion_mensual', 'auxilio_transporte',
    'beneficio_transporte_empresa', 'auxilio_alimentacion', 'medio_consiguio_empleo',
    'consiguio_empleo_internet', 'recibio_prima_servicios_anual', 'recibio_viaticos_anuales',
    'recibio_prima_mensual', 'beneficio_alimentacion_especie',
    # Grupo de 76: subconjunto sin contrato (tiene_contrato == 'No')
    'tiene_prima_navidad', 'tiene_cesantias', 'contrato_escrito',
    'tiene_vacaciones', 'tiene_licencia_enfermedad',
]

mask_jornalero = df_ocupados_carac['posicion_ocupacional'] == 'Jornalero / peón'

print("\nResolviendo nulos estructurales de Jornalero / peón -> 'No aplica':")
imputacion_jornalero_por_columna = {}
for col in cols_no_aplica_jornalero:
    mask_col = mask_jornalero & df_ocupados_carac[col].isna()
    df_ocupados_carac.loc[mask_col, col] = 'No aplica'
    print(f"  {col:<35} filas etiquetadas 'No aplica': {mask_col.sum()}")
    imputacion_jornalero_por_columna[col] = int(mask_col.sum())

metricas['imputaciones']['jornalero_no_aplica'] = {
    'valor_imputado': 'No aplica',
    'filas_jornaleros_afectadas': int(mask_jornalero.sum()),
    'columnas_afectadas': len(cols_no_aplica_jornalero),
    'detalle_por_columna': imputacion_jornalero_por_columna,
}

# =============================================================
# IMPUTACIÓN — minutos_desplazamiento: estructural, no missing
# =============================================================
# Confirmado 100% en ambos sentidos: nulo si y solo si
# medio_transporte_trabajo == 'No se desplaza'. No es no-respuesta,
# es un cero real (no tiene tiempo de desplazamiento que reportar).

mask_no_desplaza = df_ocupados_carac['medio_transporte_trabajo'] == 'No se desplaza'
filas_no_desplaza_imputadas = int((mask_no_desplaza & df_ocupados_carac['minutos_desplazamiento'].isna()).sum())
print(f"\nFilas con 'No se desplaza' imputadas a 0 minutos: {filas_no_desplaza_imputadas}")
df_ocupados_carac.loc[mask_no_desplaza, 'minutos_desplazamiento'] = 0
print(f"Nulos restantes en minutos_desplazamiento: {df_ocupados_carac['minutos_desplazamiento'].isna().sum()}")

metricas['imputaciones']['minutos_desplazamiento'] = {
    'valor_imputado': '0 (no se desplaza)',
    'filas': filas_no_desplaza_imputadas,
}

# =============================================================
# IMPUTACIÓN — regimen_salud: estructural, gatillado por afiliado_salud
# =============================================================
# Confirmado 100%: nulo si y solo si afiliado_salud es 'No' o 'No sabe'.
# Nunca nulo cuando afiliado_salud == 'Sí'. No aplica, no es no-respuesta.
# (No afecta el target: estas filas ya dan empleo_formal_pleno = 0 por
# no cumplir regimen_salud == 'Contributivo', imputar aquí solo limpia
# la columna como predictora.)

mask_no_afiliado = df_ocupados_carac['afiliado_salud'].isin(['No', 'No sabe'])
filas_regimen_salud_imputadas = int((mask_no_afiliado & df_ocupados_carac['regimen_salud'].isna()).sum())
print(f"\nFilas etiquetadas 'No aplica' en regimen_salud: {filas_regimen_salud_imputadas}")
df_ocupados_carac.loc[mask_no_afiliado, 'regimen_salud'] = 'No aplica'
# [v4] mismo criterio estructural para quien_paga_salud (no afiliado -> no aplica)
df_ocupados_carac.loc[mask_no_afiliado & df_ocupados_carac['quien_paga_salud'].isna(),
                      'quien_paga_salud'] = 'No aplica'
# [v4b] P6110 solo se pregunta a quien paga (contributivo/especial). Subsidiados y
# "No sabe" de régimen quedan sin respuesta de forma estructural -> 'No aplica'.
# Verificado en la corrida v4: 0 nulos entre Contributivo/Especial.
assert not (df_ocupados_carac['regimen_salud'].isin(['Contributivo', 'Especial']) &
            df_ocupados_carac['quien_paga_salud'].isna()).any()
df_ocupados_carac['quien_paga_salud'] = df_ocupados_carac['quien_paga_salud'].fillna('No aplica')
print(f"Nulos restantes en regimen_salud: {df_ocupados_carac['regimen_salud'].isna().sum()}")

metricas['imputaciones']['regimen_salud'] = {
    'valor_imputado': 'No aplica',
    'filas': filas_regimen_salud_imputadas,
}

# =============================================================
# IMPUTACIÓN — tipo_contrato: estructural, gatillado por
# contrato_escrito / tiene_contrato (patrón de salto GEIH)
# =============================================================
# Confirmado 100% sin residuales sobre las 541,543 filas:
#   - contrato_escrito == 'Escrito'            -> tipo_contrato NUNCA nulo (372,165 filas)
#   - contrato_escrito en {'Verbal','No sabe'} -> tipo_contrato SIEMPRE nulo (169,224 + 78)
#   - tiene_contrato == 'No'                   -> tipo_contrato SIEMPRE nulo (76 filas,
#     ni siquiera llegan a tener contrato_escrito registrado)
# 169,224 + 78 + 76 = 169,378, exactamente el total de nulos de tipo_contrato.
# Es la cadena de salto de la GEIH: P6440 (tiene_contrato) -> P6450
# (contrato_escrito) -> P6460 (tipo_contrato). Si no hay contrato, o si el
# contrato no es escrito, la encuesta no pregunta si es Fijo o Indefinido.
# No es no-respuesta: es una pregunta que nunca se le hizo a esa persona.
#
# Se etiqueta como 'Sin contrato escrito' en vez de un genérico 'No aplica'
# para dejar la causa explícita en el propio valor de la categoría (evita
# que quede una etiqueta "flotando" sin relación con el resto del dataframe).
# Cubre ambas causas (sin contrato del todo, o contrato verbal) porque para
# efectos de "tipo de contrato" el resultado es el mismo: no hay un Fijo o
# Indefinido registrado. No se separan en dos categorías porque el grupo
# "sin contrato" es marginal (76 filas, 0.01% del dataset).
#
# Importante para el target: desde que empleo_formal_pleno se redefinió a
# 6 condiciones (sin contrato_escrito, ver sección de creación del target
# más arriba), el nulo de tipo_contrato NO implica automáticamente
# empleo_formal_pleno = 0 — hay 2,949 filas con contrato verbal que igual
# cumplen las 6 condiciones. Por eso no se puede tratar como si no aportara
# señal: se deja como categoría propia en vez de eliminarla o fusionarla
# con otra clase.

mask_sin_contrato_escrito = df_ocupados_carac['tipo_contrato'].isna()
print(f"\nFilas etiquetadas 'Sin contrato escrito' en tipo_contrato: "
      f"{mask_sin_contrato_escrito.sum()}")
df_ocupados_carac['tipo_contrato'] = df_ocupados_carac['tipo_contrato'].fillna('Sin contrato escrito')
print(f"Nulos restantes en tipo_contrato: {df_ocupados_carac['tipo_contrato'].isna().sum()}")

metricas['imputaciones']['tipo_contrato'] = {
    'valor_imputado': 'Sin contrato escrito',
    'filas': int(mask_sin_contrato_escrito.sum()),
}

# =============================================================
# IMPUTACIÓN — codigo_oficio y sector_economico_4d: residual
# disperso, sin patrón estructural
# =============================================================
# codigo_oficio (494, 0.1%): sin gatillo estructural (no correlaciona con
# posicion_ocupacional, año, ni con sector_economico_4d más allá de 13
# casos en común). Es una mezcla de nulo original en la encuesta y
# códigos sin match contra el anexo CUOC 2025 (p. ej. "no informa").
#
# sector_economico_4d (435, 0.08%): tampoco hay gatillo estructural limpio
# (no correlaciona con posición, tamaño de empresa); se concentra más en
# 2023 (287 de 435) que en 2025 (4), lo que sugiere un ajuste de
# codificación entre años frente al crosswalk CIIU 4 A.C. 2022, más que
# no-respuesta pareja.
#
# En ambos casos el volumen es insignificante (<0.1% del dataset) — no se
# justifica perseguir el detalle exacto del crosswalk. Se categorizan
# como 'Sin información'.

filas_codigo_oficio_imputadas = int(df_ocupados_carac['codigo_oficio'].isna().sum())
filas_sector_economico_imputadas = int(df_ocupados_carac['sector_economico_4d'].isna().sum())

df_ocupados_carac['codigo_oficio'] = df_ocupados_carac['codigo_oficio'].fillna('Sin información')
df_ocupados_carac['sector_economico_4d'] = df_ocupados_carac['sector_economico_4d'].fillna('Sin información')
print(f"\nNulos finales codigo_oficio: {df_ocupados_carac['codigo_oficio'].isna().sum()}")
print(f"Nulos finales sector_economico_4d: {df_ocupados_carac['sector_economico_4d'].isna().sum()}")

# oficio_gran_grupo y sector_economico_seccion se derivaron de los mismos
# códigos crudos que codigo_oficio/sector_economico_4d (antes de esta
# imputación) — donde el código era nulo, las columnas agregadas
# quedaron nulas por igual. Se replica aquí la misma imputación 'Sin
# información' para que no se queden desincronizadas del estado final
# de sus columnas detalladas (mismo bug ya corregido para
# area_titulo_campo_amplio arriba).
df_ocupados_carac['oficio_gran_grupo'] = df_ocupados_carac['oficio_gran_grupo'].fillna('Sin información')
df_ocupados_carac['sector_economico_seccion'] = df_ocupados_carac['sector_economico_seccion'].fillna('Sin información')
print(f"Nulos finales oficio_gran_grupo: {df_ocupados_carac['oficio_gran_grupo'].isna().sum()}")
print(f"Nulos finales sector_economico_seccion: {df_ocupados_carac['sector_economico_seccion'].isna().sum()}")

metricas['imputaciones']['codigo_oficio'] = {
    'valor_imputado': 'Sin información',
    'filas': filas_codigo_oficio_imputadas,
}
metricas['imputaciones']['sector_economico_4d'] = {
    'valor_imputado': 'Sin información',
    'filas': filas_sector_economico_imputadas,
}

# =============================================================
# IMPUTACIÓN — ultimo_grado_aprobado: código 99 ("No sabe/No informa")
# tratado como nulo estructural, filas eliminadas (volumen mínimo)
# =============================================================
# El valor 99 en P3042S1 es el código DANE de "no sabe/no informa", no un
# grado real (nadie aprueba "el grado 99"). Se verificó con crosstab que
# las filas con 99 corresponden 100% a nivel_educativo == 'No sabe / No
# informa' (4 de 4), confirmando que no es un error de captura sino
# no-respuesta genuina en la variable de educación, no un valor numérico
# válido que debiera entrar así al análisis o al modelo. Con solo 4 filas
# (<0.001% del dataset), se aplica el mismo criterio ya usado para nulos
# pequeños (1-6 filas) en otras variables del pipeline: eliminar las
# filas en vez de imputar con una categoría o estadístico poco
# representativo para un grupo de 4 casos.

filas_grado_99 = int((df_ocupados_carac['ultimo_grado_aprobado'] == 99).sum())
df_ocupados_carac = df_ocupados_carac[df_ocupados_carac['ultimo_grado_aprobado'] != 99].copy()
print(f"\nFilas eliminadas por ultimo_grado_aprobado == 99 (no sabe/no informa): {filas_grado_99}")

metricas['embudo_final_v4b'] = {
    'despues_del_filtro_dependientes': 541543,
    'eliminadas_por_grado_99': filas_grado_99,
    'base_final': int(len(df_ocupados_carac)),
}
metricas['imputaciones']['ultimo_grado_aprobado'] = {
    'valor_imputado': 'fila eliminada (código 99 = no sabe/no informa)',
    'filas': filas_grado_99,
}

# =============================================================
# ANÁLISIS DE NULOS — estado final de esta sesión de imputación
# =============================================================
# Pendiente, deliberadamente sin resolver todavía:
#   - ingreso_laboral_total: variable cuantitativa, requiere una estrategia
#     de imputación numérica aparte (no es categoría 'Sin información'/
#     'No aplica' como el resto). salario_base ya no aplica: se excluyó
#     del dataset (ver nota en la selección de cols_ocupados) porque
#     ingreso_laboral_total es la variable objetivo continua del simulador
#     y salario_base era casi redundante con ella.

total = len(df_ocupados_carac)
nulos = (df_ocupados_carac
         .isnull()
         .sum()
         .reset_index()
         .rename(columns={'index': 'columna', 0: 'nulos'}))
nulos['porcentaje'] = (nulos['nulos'] / total * 100).round(1)
nulos = nulos.sort_values('porcentaje', ascending=False)

print(f"\nTotal filas:     {total:,}")
print(f"Total columnas:  {df_ocupados_carac.shape[1]}")
print(f"\nSin nulos: {(nulos['nulos'] == 0).sum()} columnas")
print(f"Con nulos: {(nulos['nulos'] > 0).sum()} columnas")
print(f"\n{'Columna':<40} {'Nulos':>7} {'%':>7}")
print("-" * 57)
for _, row in nulos[nulos['nulos'] > 0].iterrows():
    print(f"{row['columna']:<40} {int(row['nulos']):>7,} {row['porcentaje']:>6.1f}%")

metricas['nulos_totales']['despues_de_imputar'] = int(nulos['nulos'].sum())
metricas['pendientes_imputacion_cuantitativa'] = {
    row['columna']: {'filas': int(row['nulos']), 'porcentaje': float(row['porcentaje'])}
    for _, row in nulos[nulos['nulos'] > 0].iterrows()
}

# NOTA: la exportación del dataset final (.csv) y de las métricas
# (.json) se movió al final del script (después de la imputación de
# ingreso_laboral_total) — antes se exportaba aquí, ANTES de esa
# imputación, y el CSV final quedaba sin ella. Ver bloque "EXPORTAR
# DATASET FINAL Y MÉTRICAS" al final del archivo.

# Pendiente para próximas sesiones (no implementado todavía):
#   - Análisis de variables más importantes (betas/regresión, correlación
#     con la variable objetivo, cuáles tienen sentido y cuáles no)
#   - Documentación y bibliografía de proyectos similares (3 fuentes:
#     qué hicieron y por qué)

# =============================================================
# DIAGNÓSTICO — nulos de ingreso_laboral_total
# =============================================================
# Antes de definir la estrategia de imputación (mediana por grupo vs.
# otra), revisar si el nulo es no-respuesta dispersa o si concentra en
# algún patrón estructural, igual que se hizo con tipo_contrato,
# regimen_salud, etc.

total = len(df_ocupados_carac)
nulos_ingreso = df_ocupados_carac['ingreso_laboral_total'].isna().sum()
print(f"\nNulos en ingreso_laboral_total: {nulos_ingreso:,} ({nulos_ingreso/total*100:.2f}%)")

# [FIX 24 ago 2026] Ademas de los NaN, hay 105 filas (0.02%) con
# ingreso_laboral_total == 0 sin patron estructural que lo explique
# (diagnosticado en R: aparecen en casi todas las posiciones ocupacionales,
# incluyen contratos Fijo/Indefinido, y 31 de esas 105 son
# empleo_formal_pleno == 1 -- contradictorio con reportar $0). Se tratan
# igual que los NaN: entran a la misma imputacion por mediana ponderada de
# grupo que ya se usa para los nulos dispersos, en vez de quedar como parche
# manual en R (donde se eliminaban esas filas cada sesion).
mask_nulo_ingreso = (
    df_ocupados_carac['ingreso_laboral_total'].isna() |
    (df_ocupados_carac['ingreso_laboral_total'] == 0)
)

# --- Por año: ¿algún año concentra más nulos que otros? ---
print("\n% de nulos en ingreso_laboral_total por año:")
print(df_ocupados_carac.groupby('anio')['ingreso_laboral_total']
      .apply(lambda x: x.isna().mean() * 100).round(2))

# --- Por posición ocupacional: ¿se concentra en algún tipo de dependiente? ---
print("\n% de nulos en ingreso_laboral_total por posición ocupacional:")
print(df_ocupados_carac.groupby('posicion_ocupacional')['ingreso_laboral_total']
      .apply(lambda x: x.isna().mean() * 100).round(2))

# --- Por tipo de contrato ---
print("\n% de nulos en ingreso_laboral_total por tipo_contrato:")
print(df_ocupados_carac.groupby('tipo_contrato')['ingreso_laboral_total']
      .apply(lambda x: x.isna().mean() * 100).round(2))

# --- Por zona (urbano/rural) ---
print("\n% de nulos en ingreso_laboral_total por zona:")
print(df_ocupados_carac.groupby('zona')['ingreso_laboral_total']
      .apply(lambda x: x.isna().mean() * 100).round(2))

# --- Cruce con componentes del target: ¿los nulos se concentran en
#     trabajadores informales (menos "enganchados" con el sistema y por
#     eso menos propensos a reportar ingreso)? ---
print("\n% de nulos en ingreso_laboral_total por empleo_formal_pleno:")
print(df_ocupados_carac.groupby('empleo_formal_pleno')['ingreso_laboral_total']
      .apply(lambda x: x.isna().mean() * 100).round(2))

# --- Tabla resumen: cuántas filas nulas caen en cada combinación
#     posicion_ocupacional x tipo_contrato (para anticipar qué tan
#     dispersos quedarían los grupos de la jerarquía de imputación) ---
print("\nDistribución de filas NULAS por posición ocupacional x tipo_contrato:")
print(pd.crosstab(
    df_ocupados_carac.loc[mask_nulo_ingreso, 'posicion_ocupacional'],
    df_ocupados_carac.loc[mask_nulo_ingreso, 'tipo_contrato'],
    margins=True
))

metricas['diagnostico_ingreso_laboral_total'] = {
    'nulos_totales': int(nulos_ingreso),
    'pct_nulos_total': round(float(nulos_ingreso / total * 100), 2),
    'pct_nulos_por_anio': {
        str(k): round(float(v), 2) for k, v in
        df_ocupados_carac.groupby('anio')['ingreso_laboral_total']
        .apply(lambda x: x.isna().mean() * 100).items()
    },
    'pct_nulos_por_posicion': {
        str(k): round(float(v), 2) for k, v in
        df_ocupados_carac.groupby('posicion_ocupacional')['ingreso_laboral_total']
        .apply(lambda x: x.isna().mean() * 100).items()
    },
    'pct_nulos_por_formalidad': {
        str(k): round(float(v), 2) for k, v in
        df_ocupados_carac.groupby('empleo_formal_pleno')['ingreso_laboral_total']
        .apply(lambda x: x.isna().mean() * 100).items()
    },
}

# =============================================================
# DIAGNÓSTICO 2 — tamaño de los grupos para la jerarquía de imputación
# de ingreso_laboral_total (antes de fijar el umbral mínimo por grupo)
# =============================================================

# --- Nivel 1: posicion_ocupacional x tipo_contrato x nivel_educativo ---
grupos_n1 = (
    df_ocupados_carac
    .groupby(['posicion_ocupacional', 'tipo_contrato', 'nivel_educativo'],
              observed=True)
    .size()
    .reset_index(name='n')
    .sort_values('n')
)

print(f"Nivel 1 — combinaciones posibles: {len(grupos_n1)}")
print(f"Combinaciones con n < 30:  {(grupos_n1['n'] < 30).sum()}")
print(f"Combinaciones con n < 10:  {(grupos_n1['n'] < 10).sum()}")
print(f"Combinaciones con n == 0:  {(grupos_n1['n'] == 0).sum()}")
print("\nGrupos más chicos (top 15):")
print(grupos_n1.head(15))

# --- ¿Cuántas de las 7,567 filas NULAS caen en un grupo (nivel 1) que
#     tiene menos de 30 observaciones válidas para calcular la mediana?
#     (usamos solo filas con ingreso_laboral_total NO nulo para medir
#     el tamaño de grupo "disponible" para la mediana) ---
grupos_n1_validos = (
    df_ocupados_carac[df_ocupados_carac['ingreso_laboral_total'].notna()]
    .groupby(['posicion_ocupacional', 'tipo_contrato', 'nivel_educativo'],
              observed=True)
    .size()
    .rename('n_valido')
)

filas_nulas_n1 = df_ocupados_carac.loc[mask_nulo_ingreso,
    ['posicion_ocupacional', 'tipo_contrato', 'nivel_educativo']].copy()
filas_nulas_n1 = filas_nulas_n1.join(
    grupos_n1_validos,
    on=['posicion_ocupacional', 'tipo_contrato', 'nivel_educativo']
)
filas_nulas_n1['n_valido'] = filas_nulas_n1['n_valido'].fillna(0)

print(f"\nDe las {mask_nulo_ingreso.sum():,} filas nulas:")
print(f"  caen en grupo nivel 1 con n_valido >= 30: "
      f"{(filas_nulas_n1['n_valido'] >= 30).sum():,}")
print(f"  caen en grupo nivel 1 con n_valido < 30 (irían a fallback nivel 2): "
      f"{(filas_nulas_n1['n_valido'] < 30).sum():,}")

# --- Nivel 2: posicion_ocupacional x tipo_contrato (fallback) ---
grupos_n2_validos = (
    df_ocupados_carac[df_ocupados_carac['ingreso_laboral_total'].notna()]
    .groupby(['posicion_ocupacional', 'tipo_contrato'], observed=True)
    .size()
    .reset_index(name='n_valido')
    .sort_values('n_valido')
)
print("\nNivel 2 — tamaño de cada grupo posicion_ocupacional x tipo_contrato:")
print(grupos_n2_validos)


# =============================================================
# [v4] DEFLACTACIÓN DEL INGRESO LABORAL (INGLABO)
# =============================================================
# IPC total nacional, base dic 2018 = 100 (DANE, "Índices - Serie de empalme").
# Ingreso real en pesos de diciembre de 2025.
# Mes de referencia del ingreso = mes anterior al de la encuesta.
# Serie verificada mes a mes contra el archivo oficial del DANE (0 diferencias).
# La imputación del ingreso (más abajo) se hace sobre el ingreso REAL, para que
# las medianas por grupo no mezclen pesos de 2023 con pesos de 2025.

_ipc = pd.read_csv(os.path.join(BASE, "Documentación", "ipc_colombia_2023_2025.csv"))
_MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio',
          'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']
_ipc['mes_num'] = _ipc['mes'].astype(str).str.strip().str.lower().map(
    {m: i + 1 for i, m in enumerate(_MESES)})
assert _ipc['mes_num'].notna().all(), "mes no reconocido en ipc_colombia_2023_2025.csv"
IPC = {(int(a), int(m)): float(v)
       for a, m, v in zip(_ipc['anio'], _ipc['mes_num'], _ipc['indice_ipc'])}
IPC[(2022, 12)] = 126.03          # DANE; necesario para encuestas de enero 2023
IPC_BASE = IPC[(2025, 12)]        # 152.27

def _ipc_mes_anterior(anio, mes):
    a, m = int(anio), int(mes) - 1
    if m == 0:
        a, m = a - 1, 12
    return IPC[(a, m)]

df_ocupados_carac['ipc_referencia'] = [
    _ipc_mes_anterior(a, m)
    for a, m in zip(df_ocupados_carac['anio'], df_ocupados_carac['mes'])
]
df_ocupados_carac['factor_deflactor'] = IPC_BASE / df_ocupados_carac['ipc_referencia']
df_ocupados_carac['ingreso_laboral_real'] = (
    df_ocupados_carac['ingreso_laboral_total'] * df_ocupados_carac['factor_deflactor']
)

print("\n[v4] Factor deflactor (base dic 2025):")
print(df_ocupados_carac['factor_deflactor'].describe().round(4))
print(df_ocupados_carac.groupby('anio')['factor_deflactor'].agg(['min', 'max']).round(4))

metricas['deflactacion'] = {
    'serie': 'IPC total nacional DANE, base dic 2018 = 100 (serie de empalme)',
    'base_precios': 'diciembre de 2025',
    'ipc_base': IPC_BASE,
    'mes_referencia': 'mes anterior a la encuesta',
    'factor_min': round(float(df_ocupados_carac['factor_deflactor'].min()), 4),
    'factor_max': round(float(df_ocupados_carac['factor_deflactor'].max()), 4),
}

# =============================================================
# IMPUTACIÓN — ingreso_laboral_total: mediana ponderada por grupo,
# con jerarquía de respaldo (no-respuesta dispersa, ver diagnóstico
# arriba: MAR condicional a posicion_ocupacional / tipo_contrato, no
# estructural como el resto de imputaciones de este script).
# =============================================================
#
# Jerarquía (de más específico a más general), umbral n >= 30 filas
# válidas para aceptar la mediana de un grupo:
#   Nivel 1: posicion_ocupacional x tipo_contrato x nivel_educativo
#            -> v4: resuelve 7,649 de 7,670 filas (99.7%) (7,565 nulos + 105 ceros)
#   Nivel 2: posicion_ocupacional x tipo_contrato
#            -> fallback, pero varios grupos (Jornalero/peón en
#               particular) tampoco alcanzan n>=30
#   Nivel 3: posicion_ocupacional sola
#            -> fallback real: el grupo más chico (Jornalero/peón)
#               tiene ~427 filas válidas, con margen de sobra
#   Nivel 4: mediana global ponderada -> red de seguridad final
#
# Se usa mediana PONDERADA por factor_expansion (no simple), para ser
# consistentes con la regla de ponderación del proyecto (ver sección
# 13.2 de contexto_proyecto.md). Se replica aquí la misma lógica del
# helper percentil_ponderado() de analisis_objetivo_general.py en vez
# de importarlo, porque limpieza_2023_2025.py no debe depender de los
# scripts de análisis (separación de responsabilidades).

def _mediana_ponderada(valores, pesos):
    """Mediana ponderada: ordena, acumula pesos y busca dónde el peso
    acumulado cruza la mitad del peso total. Mismo criterio que
    percentil_ponderado(q=0.5) en analisis_objetivo_general.py."""
    valores = np.asarray(valores)
    pesos = np.asarray(pesos)
    orden = np.argsort(valores)
    valores_ord = valores[orden]
    pesos_ord = pesos[orden]
    acumulado = np.cumsum(pesos_ord)
    corte = pesos_ord.sum() / 2
    idx = np.searchsorted(acumulado, corte)
    idx = min(idx, len(valores_ord) - 1)
    return float(valores_ord[idx])

UMBRAL_N_GRUPO = 30

## [FIX 24 ago 2026] Antes solo excluia NaN (.notna()); ahora usa
## ~mask_nulo_ingreso para que los 105 ceros tampoco contaminen el calculo
## de las medianas por grupo (mask_nulo_ingreso ya los incluye, ver arriba).
df_validos_ingreso = df_ocupados_carac[~mask_nulo_ingreso]

def _stats_por_grupo(cols):
    stats = {}
    for key, sub in df_validos_ingreso.groupby(cols, observed=True):
        stats[key] = {
            'n': len(sub),
            'mediana': _mediana_ponderada(
                sub['ingreso_laboral_real'].values,
                sub['factor_expansion'].values
            ),
        }
    return stats

cols_nivel1 = ['posicion_ocupacional', 'tipo_contrato', 'nivel_educativo']
cols_nivel2 = ['posicion_ocupacional', 'tipo_contrato']
cols_nivel3 = ['posicion_ocupacional']

stats_nivel1 = _stats_por_grupo(cols_nivel1)
stats_nivel2 = _stats_por_grupo(cols_nivel2)
stats_nivel3 = _stats_por_grupo(cols_nivel3)
mediana_global_ingreso = _mediana_ponderada(
    df_validos_ingreso['ingreso_laboral_real'].values,
    df_validos_ingreso['factor_expansion'].values
)

def _imputar_ingreso(row):
    key1 = (row['posicion_ocupacional'], row['tipo_contrato'], row['nivel_educativo'])
    if key1 in stats_nivel1 and stats_nivel1[key1]['n'] >= UMBRAL_N_GRUPO:
        return stats_nivel1[key1]['mediana'], 'nivel_1_posicion_contrato_educacion'

    key2 = (row['posicion_ocupacional'], row['tipo_contrato'])
    if key2 in stats_nivel2 and stats_nivel2[key2]['n'] >= UMBRAL_N_GRUPO:
        return stats_nivel2[key2]['mediana'], 'nivel_2_posicion_contrato'

    key3 = (row['posicion_ocupacional'],)
    if key3 in stats_nivel3 and stats_nivel3[key3]['n'] >= UMBRAL_N_GRUPO:
        return stats_nivel3[key3]['mediana'], 'nivel_3_posicion'

    return mediana_global_ingreso, 'nivel_4_global'

resultados_imputacion = (
    df_ocupados_carac.loc[mask_nulo_ingreso]
    .apply(_imputar_ingreso, axis=1, result_type='expand')
)
resultados_imputacion.columns = ['valor_imputado', 'nivel_usado']

# --- Verificación ANTES de aplicar ---
mediana_antes = _mediana_ponderada(
    df_validos_ingreso['ingreso_laboral_total'].values,
    df_validos_ingreso['factor_expansion'].values
)

# [v4b] Marca de ingreso imputado (nulo o cero en la GEIH), para evaluar los modelos
# de ingreso SOLO con ingresos observados.
df_ocupados_carac['ingreso_imputado'] = mask_nulo_ingreso.astype(int)

# [v4] el valor imputado está en pesos reales (dic 2025); se guarda así en
# ingreso_laboral_real y se convierte a nominal con el factor de cada fila.
df_ocupados_carac.loc[mask_nulo_ingreso, 'ingreso_laboral_real'] = (
    resultados_imputacion['valor_imputado'].values
)
df_ocupados_carac.loc[mask_nulo_ingreso, 'ingreso_laboral_total'] = (
    df_ocupados_carac.loc[mask_nulo_ingreso, 'ingreso_laboral_real'] /
    df_ocupados_carac.loc[mask_nulo_ingreso, 'factor_deflactor']
)

conteo_por_nivel = resultados_imputacion['nivel_usado'].value_counts().to_dict()

print("\nImputación de ingreso_laboral_total — filas resueltas por nivel:")
for nivel, n in conteo_por_nivel.items():
    print(f"  {nivel:<40} {n:,}")

# --- Verificación DESPUÉS de aplicar ---
mediana_despues = _mediana_ponderada(
    df_ocupados_carac['ingreso_laboral_total'].values,
    df_ocupados_carac['factor_expansion'].values
)
print(f"\nMediana ponderada ingreso_laboral_total antes de imputar:  ${mediana_antes:,.0f}")
print(f"Mediana ponderada ingreso_laboral_total después de imputar: ${mediana_despues:,.0f}")
print(f"Nulos restantes en ingreso_laboral_total: {df_ocupados_carac['ingreso_laboral_total'].isna().sum()}")

metricas['imputaciones']['ingreso_laboral_total'] = {
    'metodo': 'mediana ponderada por grupo (factor_expansion), jerarquía con fallback',
    'umbral_minimo_grupo': UMBRAL_N_GRUPO,
    'filas_totales_imputadas': int(mask_nulo_ingreso.sum()),
    'filas_por_nivel': {k: int(v) for k, v in conteo_por_nivel.items()},
    'grupos_nivel_1': cols_nivel1,
    'grupos_nivel_2': cols_nivel2,
    'grupos_nivel_3': cols_nivel3,
    'niveles_definidos': 4,   # 3 grupales + mediana global
    'niveles_usados': 3,      # el nivel 4 (global) no se necesitó
    'imputado_en': 'pesos reales de dic 2025 (ingreso_laboral_real); nominal reconstruido con factor_deflactor',
    'mediana_ponderada_antes': round(mediana_antes, 0),
    'mediana_ponderada_despues': round(mediana_despues, 0),
}

# =============================================================
# EXPORTAR DATASET FINAL Y MÉTRICAS — df_ocupados_carac (541,543 filas*, 2023-2025)
# =============================================================
# (*) la cifra exacta depende del corte vigente, ver metricas['embudo'].
#
# Se guarda como .csv (no .xlsx) por consistencia con el resto del
# pipeline: aunque esta base sí cabe bajo el límite de Excel de
# 1,048,576 filas, escribir ~60 columnas x 500k+ filas con openpyxl es
# lento y el archivo resultante pesa mucho más que el csv equivalente.
# Los scripts de análisis descriptivo (Codigo/analisis_objetivo_*.py)
# leen este csv directamente — ninguno reconstruye el dataset por su
# cuenta, para no duplicar la lógica de negocio de este script.
#
# IMPORTANTE: este bloque se movió aquí (antes estaba justo después del
# análisis de nulos, mucho más arriba) porque quedaba ANTES de la
# imputación de ingreso_laboral_total — el CSV final se exportaba sin
# esa imputación aplicada. Debe ir siempre después de la última
# imputación del script.
#
# encoding='utf-8-sig' (con BOM): así Excel y R detectan automáticamente
# que el archivo es UTF-8 y las tildes/eñes no se corrompen al abrirlo
# sin especificar la codificación manualmente.

## [FIX 24 ago 2026] Columnas log ya calculadas aqui en Python, para que R
## no tenga que rehacer log()/log1p() a mano cada sesion (motivo:
## linealidad en el logit para ingreso_laboral_total y meses_en_empresa,
## ver notas de modelado en R). 100% aditivo -- no toca ninguna columna
## existente, no afecta el EDA descriptivo ya generado con este CSV.
df_ocupados_carac['log_ingreso_laboral_total'] = np.log1p(df_ocupados_carac['ingreso_laboral_total'])
df_ocupados_carac['log_meses_en_empresa'] = np.log1p(df_ocupados_carac['meses_en_empresa'])
# [v4b] Departamentos donde la GEIH solo observa la cabecera (capital): ninguna
# fila en zona 'Resto'. Se define con los datos; en la corrida v4 son 9:
# Amazonas, Arauca, Casanare, Guainía, Guaviare, Putumayo, San Andrés, Vaupés, Vichada.
_resto_por_depto = df_ocupados_carac.groupby('departamento')['zona'].apply(lambda z: (z == 'Resto').sum())
_deptos_solo_capital = sorted(_resto_por_depto[_resto_por_depto == 0].index.tolist())
df_ocupados_carac['depto_solo_capital'] = df_ocupados_carac['departamento'].isin(_deptos_solo_capital).astype(int)
print(f"\n[v4b] Departamentos solo capital ({len(_deptos_solo_capital)}): {_deptos_solo_capital}")
print(f"[v4b] Filas en esos departamentos: {int(df_ocupados_carac['depto_solo_capital'].sum()):,}")
metricas['depto_solo_capital'] = {
    'departamentos': _deptos_solo_capital,
    'filas': int(df_ocupados_carac['depto_solo_capital'].sum()),
    'criterio': "departamentos sin ninguna observación en zona 'Resto'",
}

# [v4] target del modelo de ingreso: log del ingreso REAL (pesos dic 2025)
df_ocupados_carac['log_ingreso_laboral_real'] = np.log1p(df_ocupados_carac['ingreso_laboral_real'])

ruta_dataset_final = os.path.join(BASE_ANIOS, "df_ocupados_carac_2023_2025.csv")
# [v4] respaldo del dataset anterior antes de sobrescribirlo
import shutil
_ruta_backup = ruta_dataset_final.replace(".csv", "_v3_backup.csv")
if os.path.exists(ruta_dataset_final) and not os.path.exists(_ruta_backup):
    shutil.copy2(ruta_dataset_final, _ruta_backup)   # no se sobrescribe un respaldo existente
df_ocupados_carac.to_csv(ruta_dataset_final, index=False, encoding="utf-8-sig")
print(f"\nDataset final guardado: {ruta_dataset_final}")
print(f"  {df_ocupados_carac.shape[0]:,} filas x {df_ocupados_carac.shape[1]} columnas")

# Este script solo construye el dataset — no genera gráficas. Todas las
# métricas acumuladas en el dict `metricas` a lo largo del script
# (selección de variables, embudo de filas, filtro de dependientes,
# componentes del target, nulos y cada imputación aplicada, incluida la
# de ingreso_laboral_total) se guardan como un único JSON para que
# Codigo/analisis_pipeline_objetivo.py las lea y dibuje ahí las
# gráficas, con su propia línea gráfica y sin acoplar matplotlib a este
# script.
#
# Se mantiene el nombre metricas_embudo.json por continuidad con la
# documentación ya generada del Pipeline Inicial, aunque ahora el
# contenido es más amplio que solo el embudo (ver clave 'embudo').

METRICAS_DIR = os.path.join(BASE, "Documentación", "Pipeline Inicial")
os.makedirs(METRICAS_DIR, exist_ok=True)

ruta_metricas = os.path.join(METRICAS_DIR, "metricas_embudo.json")
with open(ruta_metricas, 'w', encoding='utf-8') as f:
    json.dump(metricas, f, ensure_ascii=False, indent=2)
print(f"\nMétricas guardadas: {ruta_metricas}")