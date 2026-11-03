# Uso: python pruebas/generar_sinteticos.py <carpeta_destino>  (NUNCA apuntar a datos/)
"""Genera JSON SINTÉTICOS con la misma estructura que los de preparar_datos.py.
Solo para probar la página en el entorno del asistente. Las cifras son inventadas."""
import json, random, sys
from pathlib import Path

random.seed(7)
OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)

META = {
    "generado": "SINTÉTICO", "fuente": "DATOS SINTÉTICOS DE PRUEBA", "filas": 500000,
    "ponderacion": "factor_expansion",
    "regla_muestra": {"oculto": "n < 30", "pocos": "30 <= n < 100", "ok": "n >= 100"},
    "unidades": "pct en 0-100; ingresos en COP mensuales (mediana ponderada)",
    "periodo_formalidad": "2023-2025 (36 meses)",
    "periodo_ingresos": "2025, en pesos de 2025 (la serie anual usa la mediana de cada año, en pesos de ese año)",
    "textos_para_la_pagina": {
        "nota_ingresos": "Los ingresos son de 2025, en pesos de 2025: ingreso laboral mensual típico (mediana) de los empleados.",
        "nota_comparabilidad": "Formal pleno no es la cifra oficial de informalidad del DANE ni la meta del CONPES 3918: aquí solo se cuentan empleados y se exigen las 6 garantías; el DANE incluye a los independientes y mira salud y pensión. Por eso las cifras no se pueden comparar.",
        "nota_5_millones": "Muchas personas reportan exactamente $5.000.000; cuando una mediana cae ahí se escribe 'alrededor de $5 millones'.",
    },
}
DEPS = ['Bogotá D.C.', 'Amazonas', 'Cundinamarca', 'San Andrés', 'Bolívar', 'Antioquia', 'Atlántico', 'Caldas', 'Casanare', 'Valle del Cauca', 'Norte de Santander', 'Arauca', 'Santander', 'Meta', 'Risaralda', 'Vaupés', 'Quindío', 'Vichada', 'Huila', 'Tolima', 'Cauca', 'Cesar', 'Boyacá', 'La Guajira', 'Caquetá', 'Magdalena', 'Nariño', 'Sucre', 'Putumayo', 'Córdoba', 'Guaviare', 'Guainía', 'Chocó']
SECT = [('G','Comercio al por mayor y al por menor; reparación de vehículos automotores y motocicletas'),('C','Industrias manufactureras'),('I','Alojamiento y servicios de comida'),('F','Construcción'),('P','Educación'),('Q','Actividades de atención de la salud humana y de asistencia social'),('T','Actividades de los hogares individuales en calidad de empleadores; actividades no diferenciadas de los hogares individuales como productores de bienes y servicios para uso propio'),('H','Transporte y almacenamiento'),('O','Administración pública y defensa; planes de seguridad social de afiliación obligatoria'),('N','Actividades de servicios administrativos y de apoyo'),('A','Agricultura, ganadería, caza, silvicultura y pesca'),('K','Actividades financieras y de seguros'),('M','Actividades profesionales, científicas y técnicas'),('J','Información y comunicaciones'),('S','Otras actividades de servicios'),('L','Actividades inmobiliarias'),('B','Explotación de minas y canteras'),('R','Actividades artísticas, de entretenimiento y recreación'),('E','Distribución de agua; evacuación y tratamiento de aguas residuales, gestión de desechos y actividades de saneamiento ambiental'),('D','Suministro de electricidad, gas, vapor y aire acondicionado'),('U','Actividades de organizaciones y entidades extraterritoriales')]
MIN = 1423500


def muestra(n):
    return "oculto" if n < 30 else ("pocos" if n < 100 else "ok")


def ing():
    return random.choice([MIN, MIN, 1200000, 1500000, 1600000, 1800000, 2200000, 2600000, 3100000, 5000000])


def celda(n=None, pct=None, part=None, con_fnf=True, n_ing=None):
    n = n or random.randint(2000, 90000)
    pct = round(pct if pct is not None else random.uniform(15, 85), 2)
    ni = n_ing if n_ing is not None else n // 3
    c = {"n": n, "muestra": muestra(n), "pct_formal_pleno": pct, "pct_no_formal": round(100 - pct, 2),
         "participacion": part, "empleados_prom_mes": float(random.randint(50000, 2500000)),
         "anio_ingreso": 2025, "n_ingreso": ni, "muestra_ingreso": muestra(ni), "mediana_ingreso": float(ing())}
    if con_fnf:
        c["mediana_ingreso_formal"] = float(max(c["mediana_ingreso"], ing()))
        c["mediana_ingreso_no_formal"] = float(min(c["mediana_ingreso"], ing()))
    return c


def partes(k):
    w = [random.random() ** 2 for _ in range(k)]
    s = sum(w)
    return [round(100 * x / s, 2) for x in w]


nac = celda(500000, 57.3, 100.0)
nac.update(mediana_ingreso=1500000.0, mediana_ingreso_formal=1750000.0, mediana_ingreso_no_formal=1300000.0)
deps = []
for d, p in zip(DEPS, partes(len(DEPS))):
    c = celda(pct=random.uniform(12, 78), part=p, con_fnf=False)
    deps.append({"departamento": d, **c})
deps.sort(key=lambda x: -x["pct_formal_pleno"])
serie = []
for i, a in enumerate([2023, 2024, 2025]):
    c = celda(160000, 54.0 + 2.1 * i, None)
    c["anio_ingreso"] = "año del grupo"
    serie.append({"anio": a, **c})
inicio = {
    "meta": META,
    "portada": {"registros_empleados": 500000, "anios_encuesta": 3, "departamentos": 33, "sectores": 21},
    "nacional_2023_2025": nac,
    "empleados_representados": {"anio_ref": 2025, "promedio_mensual_anio_ref": 12000000.0, "promedio_mensual_2023_2025": 11500000.0, "nota": "sintético"},
    "serie_anual": serie,
    "por_departamento": deps,
    "ranking_departamentos": {"mas_formales": deps[:5], "menos_formales": deps[::-1][:5]},
}

gar = [("g_pension", "Pensión"), ("g_salud", "Salud contributiva"), ("g_arl", "ARL"), ("g_vacaciones", "Vacaciones pagadas"), ("g_cesantias", "Cesantías"), ("g_caja", "Caja de compensación")]
garantias = [{"clave": k, "nombre": nm, "descripcion": "…", "pct_tiene": round(random.uniform(60, 78), 2), "pct_le_falta_entre_no_formales": round(random.uniform(60, 88), 2)} for k, nm in gar]
mf = max(garantias, key=lambda g: g["pct_le_falta_entre_no_formales"])
dist = [{"n_garantias": i, "n": 20000, "muestra": "ok", "participacion": p} for i, p in enumerate([23.1, 4.2, 3.0, 2.8, 3.5, 7.9, 55.5])]
deps2 = [{**d, "dif_vs_pais_pp": round(d["pct_formal_pleno"] - nac["pct_formal_pleno"], 2)} for d in deps]
sect = []
for (cod, nom), p in zip(SECT, sorted(partes(len(SECT)), reverse=True)):
    n = 214 if cod == "U" else None
    c = celda(n=n, part=p, n_ing=56 if cod == "U" else None)
    if cod == "U":
        c["mediana_ingreso_no_formal"] = None
    sect.append({"sector_economico_seccion": f"{cod} - {nom.upper()}", **c, "codigo": cod, "nombre": nom})
niveles = []
for i, nv in enumerate(['Primaria o menos', 'Bachillerato', 'Técnica o tecnológica', 'Universitaria', 'Posgrado']):
    c = celda(pct=25 + 15 * i, part=20.0)
    c.update(mediana_ingreso=float([1300000, MIN, 1650000, 2400000, 5000000][i]))
    niveles.append({"nivel_educativo_agrupado": nv, **c})
pir = [{"tramo_edad": t, "sexo": s, **celda(con_fnf=False)} for t in ['18–28', '29–40', '41–60', '60+'] for s in ['Femenino', 'Masculino']]
zona = [{"zona": "Cabecera", **celda(pct=60.5, part=89.0)}, {"zona": "Resto", **celda(pct=33.0, part=11.0)}]
tramos = [{"tramo_edad": t, **celda(pct=p, con_fnf=False)} for t, p in zip(['15–17', '18–28', '29–40', '41–60', '60+'], [1.0, 51.0, 63.0, 61.0, 38.0])]
sexo = [{"sexo": "Femenino", **celda(pct=56.0)}, {"sexo": "Masculino", **celda(pct=59.0)}]
medios = []
for m, p, pc in zip(['Familiares / amigos / colegas', 'Envió hoja de vida a empresas', 'Convocatoria', 'Agencia / bolsa de empleo / SENA / SPE', 'Otro medio', 'Avisos clasificados'], [60.0, 22.0, 8.0, 7.0, 1.5, 1.5], [44.0, 75.0, 85.0, 87.0, 58.0, 81.0]):
    medios.append({"medio_agrupado": m, **celda(pct=pc, part=p, con_fnf=False)})
preg = {
    "meta": META,
    "p01": {"nacional": nac, "garantias": garantias, "garantia_que_mas_falta": {"clave": mf["clave"], "nombre": mf["nombre"], "pct_le_falta_entre_no_formales": mf["pct_le_falta_entre_no_formales"]}, "distribucion_n_garantias": dist},
    "p02": {"pais_pct_formal_pleno": nac["pct_formal_pleno"], "por_departamento": deps2, "mas_formal": deps2[0], "menos_formal": deps2[-1], "brecha_max_min_pp": round(deps2[0]["pct_formal_pleno"] - deps2[-1]["pct_formal_pleno"], 2)},
    "p03": {"nota": "…", "excluido": "Sin información", "por_sector": sect},
    "p04": {"nota": "…", "pais_mediana_ingreso": 1500000.0, "por_sector": sorted(sect, key=lambda s: -s["mediana_ingreso"])},
    "p05": {"agrupacion": {}, "por_nivel": niveles},
    "p06": {"nota": "…", "piramide_edad_sexo": pir, "por_zona": zona, "por_tramo_edad": tramos, "por_sexo": sexo,
            "brecha_rural_cabecera": {"grupo_a": "Cabecera", "grupo_b": "Resto", "pct_formal_a": 60.5, "pct_formal_b": 33.0, "brecha_pp": 27.5, "mediana_a": 1600000.0, "mediana_b": float(MIN)},
            "brecha_jovenes": {"grupo_a": "29–40", "grupo_b": "18–28", "pct_formal_a": 63.0, "pct_formal_b": 51.0, "brecha_pp": 12.0, "mediana_a": 1600000.0, "mediana_b": float(MIN)}},
    "p07": {"nota": "…", "por_medio": medios, "ranking_pct_formal": sorted(medios, key=lambda m: -m["pct_formal_pleno"])},
}
ref = {"meta": META, "anio_ref": 2025, "nota": "sintético",
       "nacional": {"n": 160000, "muestra": "ok", "pct_formal_pleno": 59.0, "mediana_ingreso": 1500000.0},
       "por_departamento": {d["departamento"]: {"n": d["n"] // 3, "muestra": "ok", "pct_formal_pleno": d["pct_formal_pleno"], "mediana_ingreso": d["mediana_ingreso"]} for d in deps}}
for nombre, obj in [("agregados_inicio.json", inicio), ("agregados_preguntas.json", preg), ("referencias_simulador.json", ref)]:
    (OUT / nombre).write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
print("ok", OUT)

# ---------------------------------------------------------------------------
# base_reducida.parquet SINTÉTICA (mismas columnas y tipos que preparar_datos.py)
# ---------------------------------------------------------------------------
import numpy as np
import pandas as pd

rng = np.random.default_rng(11)
N = 120_000
NIV = {"Ninguno": "Primaria o menos", "Básica primaria": "Primaria o menos", "Básica secundaria": "Bachillerato",
       "Media académica": "Bachillerato", "Media técnica": "Bachillerato", "Tecnológica": "Técnica o tecnológica",
       "Técnica profesional": "Técnica o tecnológica", "Universitaria": "Universitaria", "Especialización": "Posgrado",
       "Maestría": "Posgrado"}
MED = ['Familiares / amigos / colegas', 'Envió hoja de vida a empresas', 'Convocatoria',
       'Agencia / bolsa de empleo / SENA / SPE', 'Otro medio', 'Avisos clasificados']
OFI = ["OCUPACIONES ELEMENTALES", "TRABAJADORES DE LOS SERVICIOS Y VENDEDORES DE COMERCIOS Y MERCADOS",
       "PROFESIONALES, CIENTÍFICOS E INTELECTUALES", "TÉCNICOS Y PROFESIONALES DEL NIVEL MEDIO", "PERSONAL DE APOYO ADMINISTRATIVO",
       "OFICIALES, OPERARIOS, ARTESANOS Y OFICIOS RELACIONADOS", "OPERADORES DE INSTALACIONES Y MÁQUINAS Y ENSAMBLADORES",
       "DIRECTORES Y GERENTES", "AGRICULTORES Y TRABAJADORES CALIFICADOS AGROPECUARIOS, FORESTALES Y PESQUEROS", "FUERZAS MILITARES"]
sect_labels = [f"{c} - {n.upper()}" for c, n in SECT] + ["Sin información"]
pdep = np.array([d["participacion"] for d in deps]); pdep = pdep / pdep.sum()
dep = rng.choice([d["departamento"] for d in deps], N, p=pdep)
dep[:40] = "Vaupés"
psec = np.array([s["participacion"] for s in sect] + [0.5]); psec = psec / psec.sum()
sec = rng.choice(sect_labels, N, p=psec)
sec[sec == sect_labels[20]] = sect_labels[0]          # casi sin sector U
sec[:60] = sect_labels[20]
niv = rng.choice(list(NIV), N)
edad = rng.integers(15, 80, N)
base_p = {d["departamento"]: d["pct_formal_pleno"] / 100 for d in deps}
prob = np.array([base_p.get(x, .5) for x in dep]) * np.where(np.isin(niv, ["Universitaria", "Especialización", "Maestría"]), 1.25, .9)
y = (rng.random(N) < np.clip(prob, .02, .97)).astype("int8")
garant = np.column_stack([np.where(y == 1, 1, (rng.random(N) < .45)) for _ in range(6)]).astype("int8")
ing = np.round(np.exp(rng.normal(14.2 + .35 * y, .45, N)), -4)
ing[rng.random(N) < .2] = MIN
tramo = pd.cut(edad, bins=[-np.inf, 17, 28, 40, 60, np.inf], labels=['15–17', '18–28', '29–40', '41–60', '60+'], ordered=True)
df = pd.DataFrame({
    "departamento": dep, "zona": rng.choice(["Cabecera", "Resto"], N, p=[.85, .15]), "factor_expansion": rng.uniform(50, 400, N),
    "mes": rng.integers(1, 13, N).astype("int8"), "anio": rng.choice([2023, 2024, 2025], N).astype("int16"),
    "sexo": rng.choice(["Femenino", "Masculino"], N), "edad": edad.astype("int16"),
    "estado_civil": rng.choice(["Casado(a)", "Soltero(a)", "Unión libre >= 2 años", "Separado(a) / divorciado(a)"], N),
    "nivel_educativo": niv, "regimen_salud": np.where(garant[:, 1] == 1, "Contributivo", "Subsidiado"),
    "area_titulo_campo_amplio": "Sin título", "cotiza_pension": np.where(garant[:, 0] == 1, "Sí", "No"),
    "afiliado_arl": np.where(garant[:, 2] == 1, "Sí", "No"), "tiene_vacaciones": np.where(garant[:, 3] == 1, "Sí", "No"),
    "tiene_cesantias": np.where(garant[:, 4] == 1, "Sí", "No"),
    "tipo_contrato": rng.choice(["Fijo", "Indefinido", "No sabe", "Sin contrato escrito"], N),
    "posicion_ocupacional": rng.choice(["Empleado particular", "Empleado gobierno", "Empleado doméstico", "Jornalero / peón"], N, p=[.8, .08, .05, .07]),
    "ingreso_laboral_total": ing, "afiliado_caja_compensacion": np.where(garant[:, 5] == 1, "Sí", "No"),
    "lugar_trabajo": rng.choice(["Local fijo / oficina / fábrica", "En vehículo", "En otras viviendas", "En la calle (ambulante)"], N),
    "medio_consiguio_empleo": rng.choice(MED, N, p=[.6, .2, .08, .07, .03, .02]),
    "sector_economico_seccion": sec, "oficio_gran_grupo": rng.choice(OFI, N), "empleo_formal_pleno": y,
    "tramo_edad": tramo, "nivel_educativo_agrupado": [NIV[x] for x in niv],
})
df["medio_agrupado"] = df["medio_consiguio_empleo"]
for i, k in enumerate(["g_pension", "g_salud", "g_arl", "g_vacaciones", "g_cesantias", "g_caja"]):
    df[k] = garant[:, i]
df["n_garantias"] = garant.sum(axis=1).astype("int8")
df.to_parquet(OUT / "base_reducida.parquet", index=False)
print("parquet sintético", len(df))

# ---------------------------------------------------------------------------
# datos/modelo/ SINTÉTICO (métricas y auditoría de equidad con la misma estructura que Modelos R/insumos_pagina)
# ---------------------------------------------------------------------------
import csv
MOD = OUT / "modelo"
MOD.mkdir(exist_ok=True)
(MOD / "metricas_modelos.json").write_text(json.dumps({
    "generado": "SINTÉTICO", "datos": {"filas": 500000, "train": 350000, "test": 150000, "split": "70/30", "ponderado": False},
    "formalidad": {"modelo": "sintético", "rondas": 100, "umbral": 0.5, "AUC_IC95": [0.85, 0.86], "AUC": 0.855, "Accuracy": 0.78,
                   "Sensibilidad": 0.83, "Especificidad": 0.71, "Precision": 0.77, "F1": 0.8, "Brier": 0.15},
    "ingreso": {"modelo": "sintético", "rondas": 100, "R2": 0.6, "RMSE_log": 0.43, "MAPE": 35.0, "MAE": 600000.0, "MedAE": 270000.0,
                "Cociente_mediano": 0.99, "Cobertura_80": 80.1, "Ancho_mediano_80": 1250000.0}}, ensure_ascii=False, indent=1), encoding="utf-8")
grupos = [("Total", "Total"), ("sexo", "Femenino"), ("sexo", "Masculino")] + [("tramo_edad", t) for t in ['15–17', '18–28', '29–40', '41–60', '60+']] \
    + [("departamento", d) for d in sorted(DEPS)] + [("zona", "Cabecera"), ("zona", "Resto")]
with open(MOD / "auditoria_equidad_formalidad.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["dimension", "grupo", "n", "tasa_real", "prob_media", "dif_pp", "auc", "tfp", "tfn", "marca"])
    for dim, g in grupos:
        w.writerow([dim, g, random.randint(300, 9000), 50, 50, round(random.uniform(-3, 3), 2), round(random.uniform(.7, .95), 4), 25, 15, ""])
with open(MOD / "auditoria_equidad_ingreso.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["dimension", "grupo", "n", "mediana_real", "mediana_pred", "cociente", "mape", "cobertura_80", "marca"])
    for dim, g in grupos:
        cob = round(random.uniform(66, 93), 2)
        w.writerow([dim, g, random.randint(300, 9000), MIN, MIN, round(random.uniform(.85, 1.06), 3), 35, cob,
                    "cobertura fuera de 75-85%" if not 75 <= cob <= 85 else ""])
with open(MOD / "importancia_shap.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["modelo", "variable", "shap_pct"])
    for m in ("formalidad", "ingreso"):
        for v in ["departamento", "medio_consiguio_empleo", "sector_economico_seccion", "lugar_trabajo", "oficio_gran_grupo", "edad",
                  "nivel_educativo", "minutos_desplazamiento", "area_titulo_campo_amplio", "anio", "estado_civil", "zona"]:
            w.writerow([m, v, round(random.uniform(1, 20), 2)])
with open(MOD / "calibracion_formalidad.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["decil", "n", "prob_min", "prob_max", "prob_media", "tasa_real", "dif_pp"])
    for d in range(1, 11):
        w.writerow([d, 15000, 0, 0, d * 9, d * 9, round(random.uniform(-1, 1), 2)])
print("modelo sintético", MOD)
