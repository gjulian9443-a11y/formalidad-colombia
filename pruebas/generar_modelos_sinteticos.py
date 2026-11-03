# Uso: python pruebas/generar_modelos_sinteticos.py <carpeta_destino>  (NUNCA apuntar a simulador_export/)
"""Genera un simulador_export SINTÉTICO (config + 2 LightGBM entrenados con datos inventados)
con la misma estructura que el de R. Solo para probar la página en el entorno del asistente."""
import json
import random
import sys
from pathlib import Path

import lightgbm as lgb
import numpy as np

random.seed(3)
np.random.seed(3)
OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)

NIVELES = {
    "sexo": ["Femenino", "Masculino"],
    "estado_civil": ["Casado(a)", "Separado(a) / divorciado(a)", "Soltero(a)", "Unión libre < 2 años", "Unión libre >= 2 años", "Viudo(a)"],
    "sabe_leer_escribir": ["No", "Sí"],
    "asiste_institucion_educ": ["No", "Sí"],
    "nivel_educativo": ["Básica primaria", "Básica secundaria", "Doctorado", "Especialización", "Maestría", "Media académica",
                        "Media técnica", "Ninguno", "Normalista", "Preescolar", "Técnica profesional", "Tecnológica", "Universitaria"],
    "area_titulo_campo_amplio": ["00 PROGRAMAS Y CERTIFICACIONES GENÉRICOS", "01 EDUCACIÓN", "02 ARTES Y HUMANIDADES",
                                 "03 CIENCIAS SOCIALES, PERIODISMO E INFORMACIÓN", "04 ADMINISTRACIÓN DE EMPRESAS Y DERECHO",
                                 "05 CIENCIAS NATURALES, MATEMÁTICAS Y ESTADÍSTICA", "06 TECNOLOGÍAS DE LA INFORMACIÓN Y LA COMUNICACIÓN (TIC)",
                                 "07 INGENIERÍA, INDUSTRIA Y CONSTRUCCIÓN", "08 AGROPECUARIO, SILVICULTURA, PESCA Y VETERINARIA",
                                 "09 SALUD Y BIENESTAR", "10 SERVICIOS", "Sin título"],
    "departamento": ["Amazonas", "Antioquia", "Arauca", "Atlántico", "Bogotá D.C.", "Bolívar", "Boyacá", "Caldas", "Caquetá", "Casanare",
                     "Cauca", "Cesar", "Chocó", "Córdoba", "Cundinamarca", "Guainía", "Guaviare", "Huila", "La Guajira", "Magdalena", "Meta",
                     "Nariño", "Norte de Santander", "Putumayo", "Quindío", "Risaralda", "San Andrés", "Santander", "Sucre", "Tolima",
                     "Valle del Cauca", "Vaupés", "Vichada"],
    "zona": ["Cabecera", "Resto"],
    "lugar_trabajo": ["De puerta en puerta", "En el campo / mar / río", "En kiosco / caseta", "En la calle (ambulante)", "En mina o cantera",
                      "En obra de construcción", "En otras viviendas", "En vehículo", "En vivienda propia", "Local fijo / oficina / fábrica", "Otro"],
    "medio_consiguio_empleo": ["Agencia / bolsa de empleo / SENA / SPE", "Avisos clasificados", "Convocatoria",
                               "Envió hoja de vida a empresas", "Familiares / amigos / colegas", "Otro"],
    "sector_economico_seccion": [
        "A - AGRICULTURA, GANADERÍA, CAZA, SILVICULTURA Y PESCA", "B - EXPLOTACIÓN DE MINAS Y CANTERAS", "C - INDUSTRIAS MANUFACTURERAS",
        "D - SUMINISTRO DE ELECTRICIDAD, GAS, VAPOR Y AIRE ACONDICIONADO",
        "E - DISTRIBUCIÓN DE AGUA; EVACUACIÓN Y TRATAMIENTO DE AGUAS RESIDUALES, GESTIÓN DE DESECHOS Y ACTIVIDADES DE SANEAMIENTO AMBIENTAL",
        "F - CONSTRUCCIÓN", "G - COMERCIO AL POR MAYOR Y AL POR MENOR; REPARACIÓN DE VEHÍCULOS AUTOMOTORES Y MOTOCICLETAS",
        "H - TRANSPORTE Y ALMACENAMIENTO", "I - ALOJAMIENTO Y SERVICIOS DE COMIDA", "J - INFORMACIÓN Y COMUNICACIONES",
        "K - ACTIVIDADES FINANCIERAS Y DE SEGUROS", "L - ACTIVIDADES INMOBILIARIAS", "M - ACTIVIDADES PROFESIONALES, CIENTÍFICAS Y TÉCNICAS",
        "N - ACTIVIDADES DE SERVICIOS ADMINISTRATIVOS Y DE APOYO",
        "O - ADMINISTRACIÓN PÚBLICA Y DEFENSA; PLANES DE SEGURIDAD SOCIAL DE AFILIACIÓN OBLIGATORIA", "P - EDUCACIÓN",
        "Q - ACTIVIDADES DE ATENCIÓN DE LA SALUD HUMANA Y DE ASISTENCIA SOCIAL", "R - ACTIVIDADES ARTÍSTICAS, DE ENTRETENIMIENTO Y RECREACIÓN",
        "S - OTRAS ACTIVIDADES DE SERVICIOS", "Sin información",
        "T - ACTIVIDADES DE LOS HOGARES INDIVIDUALES EN CALIDAD DE EMPLEADORES; ACTIVIDADES NO DIFERENCIADAS DE LOS HOGARES INDIVIDUALES COMO PRODUCTORES DE BIENES Y SERVICIOS PARA USO PROPIO",
        "U - ACTIVIDADES DE ORGANIZACIONES Y ENTIDADES EXTRATERRITORIALES"],
    "oficio_gran_grupo": ["AGRICULTORES Y TRABAJADORES CALIFICADOS AGROPECUARIOS, FORESTALES Y PESQUEROS", "DIRECTORES Y GERENTES",
                          "FUERZAS MILITARES", "OCUPACIONES ELEMENTALES", "OFICIALES, OPERARIOS, ARTESANOS Y OFICIOS RELACIONADOS",
                          "OPERADORES DE INSTALACIONES Y MÁQUINAS Y ENSAMBLADORES", "PERSONAL DE APOYO ADMINISTRATIVO",
                          "PROFESIONALES, CIENTÍFICOS E INTELECTUALES", "TÉCNICOS Y PROFESIONALES DEL NIVEL MEDIO",
                          "TRABAJADORES DE LOS SERVICIOS Y VENDEDORES DE COMERCIOS Y MERCADOS"],
    "anio": ["2023", "2024", "2025"],
}
FORM = ["edad", "sexo", "estado_civil", "sabe_leer_escribir", "asiste_institucion_educ", "nivel_educativo", "area_titulo_campo_amplio",
        "departamento", "zona", "lugar_trabajo", "medio_consiguio_empleo", "sector_economico_seccion", "oficio_gran_grupo",
        "minutos_desplazamiento"]
X_ING = FORM + ["anio"]
X_FOR = [v for v in X_ING if v not in ("sexo", "sabe_leer_escribir")]
NUM = ["edad", "minutos_desplazamiento"]

# Datos inventados
N = 6000
datos = {v: np.random.randint(1, len(NIVELES[v]) + 1, N).astype(float) for v in NIVELES}
datos["edad"] = np.random.randint(15, 80, N).astype(float)
datos["minutos_desplazamiento"] = np.random.choice([0, 10, 20, 30, 45, 60, 90], N).astype(float)
lin = (0.04 * datos["departamento"] - 0.3 * (datos["medio_consiguio_empleo"] == 5) + 0.05 * datos["nivel_educativo"]
       + 0.02 * (datos["edad"] - 40) * -0.1 + np.random.normal(0, 1, N))
y_for = (lin > np.median(lin)).astype(int)
y_ing = 14.1 + 0.03 * datos["nivel_educativo"] + 0.02 * datos["oficio_gran_grupo"] - 0.08 * (datos["sexo"] == 1) + np.random.normal(0, .4, N)


def entrenar(x_vars, y, obj, archivo):
    X = np.column_stack([datos[v] for v in x_vars])
    cats = [v for v in x_vars if v not in NUM]
    ds = lgb.Dataset(X, y, feature_name=x_vars, categorical_feature=cats, free_raw_data=False)
    m = lgb.train({"objective": obj, "num_leaves": 15, "min_data_in_leaf": 30, "verbose": -1}, ds, num_boost_round=60)
    m.save_model(str(OUT / archivo))


entrenar(X_ING, y_ing, "regression", "lgbm_ingreso_full.txt")
entrenar(X_FOR, y_for, "binary", "lgbm_formalidad_full.txt")

EDAD_MIN = {"Doctorado": 26, "Maestría": 23, "Especialización": 21, "Universitaria": 19, "Tecnológica": 18, "Técnica profesional": 17, "Normalista": 17}
por_nivel = {nv: {"n": 1000, "min": 15, "p0_1": 15, "p1": EDAD_MIN.get(nv, 15) + 1, "p5": 20, "p50": 40, "p95": 64, "p99": 72, "max": 90,
                  "edad_min_plausible": EDAD_MIN.get(nv, 15)} for nv in NIVELES["nivel_educativo"]}


def par(a, b, bloquear=(), raros=()):
    c = {x: {y: 500 for y in NIVELES[b]} for x in NIVELES[a]}
    for x, y in bloquear:
        c[x][y] = 0
    for x, y in raros:
        c[x][y] = 20
    return {"var_a": a, "var_b": b, "conteos": c}


cfg = {
    "descripcion": "SINTÉTICO", "generado": "SINTÉTICO", "lightgbm_r": "sintético", "n_filas_entrenamiento": N, "anio_ref": 2025,
    "codificacion": "igual que R", "variables_formulario": FORM, "variables_numericas": NUM, "niveles": NIVELES,
    "modelos": {
        "ingreso": {"archivo": "lgbm_ingreso_full.txt", "x_vars": X_ING, "cat_vars": [v for v in X_ING if v not in NUM], "nrounds": 60,
                    "num_leaves": 15, "min_data_in_leaf": 30, "target": "sintético",
                    "grupos": {"niveles_posgrado": ["Especialización", "Maestría", "Doctorado"],
                               "deptos_gran_ciudad": ["Bogotá D.C.", "Antioquia", "Valle del Cauca", "Atlántico"]},
                    "intervalo": {"nivel": 0.8, "cuantiles_por_grupo": {"Posgrado gran ciudad": {"q10": -0.62, "q90": 0.65},
                                                                        "Posgrado resto": {"q10": -0.54, "q90": 0.53},
                                                                        "Sin posgrado": {"q10": -0.42, "q90": 0.44}}},
                    "smearing": {"global": 1.09, "por_grupo": {"Posgrado gran ciudad": 1.17, "Posgrado resto": 1.11, "Sin posgrado": 1.09}}},
        "formalidad": {"archivo": "lgbm_formalidad_full.txt", "x_vars": X_FOR, "cat_vars": [v for v in X_FOR if v not in NUM], "nrounds": 60,
                       "num_leaves": 15, "min_data_in_leaf": 30, "target": "sintético", "umbral": 0.5},
    },
    "validacion": {
        "reglas": {"n_bloqueo": 3, "n_raro": 50, "n_nivel_raro": 100, "descripcion": "igual que R"},
        "edad": {"min": 15, "max": 99, "por_nivel": por_nivel},
        "minutos_desplazamiento": {"min": 0, "max": 300, "p99": 120},
        "conteo_niveles": {v: {lab: (60 if lab in ("FUERZAS MILITARES", "Vaupés") else 5000) for lab in labs} for v, labs in NIVELES.items() if v != "anio"},
        "edad_x_nivel": {"var_a": "nivel_educativo", "var_b": "edad", "conteos": {}},
        "pares": {
            "nivel_x_oficio": par("nivel_educativo", "oficio_gran_grupo", bloquear=[("Ninguno", "PROFESIONALES, CIENTÍFICOS E INTELECTUALES")],
                                  raros=[("Básica primaria", "DIRECTORES Y GERENTES")]),
            "nivel_x_area": par("nivel_educativo", "area_titulo_campo_amplio"),
            "nivel_x_lectura": par("nivel_educativo", "sabe_leer_escribir", bloquear=[("Universitaria", "No")]),
        },
    },
}
(OUT / "simulador_config.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")
print("ok", OUT)
