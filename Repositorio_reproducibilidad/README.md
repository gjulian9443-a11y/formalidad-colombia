# Formalidad laboral plena en Colombia: código y reproducibilidad

Trabajo de grado, Maestría en Analítica y Gerencia de Datos, Universidad Sergio Arboleda.
Julián González Barreto y Jorge Riaño Roa. Datos: GEIH (DANE) 2023-2025.

Los microdatos no se incluyen; se descargan del DANE y se ubican en `Datos Crudos/`.
La limpieza usa además las tablas CINE-F 2013, CIIU Rev. 4 A.C. (2022) y CUOC 2025.

## Orden de ejecución (desde la raíz del repositorio)

1. `Codigo/pipeline_2023_2025.py` (une los archivos mensuales)
2. `Codigo/limpieza_2023_2025_v4.py` (base final y variable objetivo)
3. `Codigo/Analisis Descriptivo/`
4. `Modelos R/Validacion Formalidad v4.R` (validación y número de rondas)
5. `Modelos R/Validacion Ingreso v4 sin_como.R`
6. `Modelos R/Exportar modelos simulador v4 sin_como_b.R` (modelos finales)
7. `Modelos R/Insumos pagina web v4.R`
8. `Modelos R/Tablas Working Paper v4.R` y `Figuras Working Paper v4.R`

Las rutas de estas copias se cambiaron a rutas relativas. No se han vuelto a ejecutar desde un clon limpio.

## Selección de hiperparámetros

| Modelo | Búsqueda | Valores probados | Elegido en la búsqueda | Usado en el modelo final |
|---|---|---|---|---|
| LightGBM formalidad | Rejilla, validación cruzada 5 grupos, AUC, parada temprana 100 | num_leaves 31, 63, 127; min_data_in_leaf 50, 200 | 63 y 50 | 63 y 50; 616 rondas |
| LightGBM ingreso | Rejilla, validación cruzada 5 grupos, L2, parada temprana 100 | num_leaves 63, 127, 255; min_data_in_leaf 50, 200 | 255 y 50 | 255 y 50; 220 rondas |
| Random Forest formalidad | Error fuera de bolsa sobre submuestra | ver `tuning_oob_rf.csv` | mtry 6, nodo 50 | mtry 4, nodo 50; 300 árboles |
| Random Forest ingreso | Error fuera de bolsa sobre submuestra | ver `tuning_oob_rf_ingreso.csv` | mtry 4, nodo 10 | mtry 4, nodo 10; 300 árboles |

Fijos en LightGBM: tasa de aprendizaje 0,05; feature_fraction 0,8; bagging_fraction 0,8; bagging_freq 1; lambda_l2 1; semilla 123.

Las búsquedas se hicieron con un conjunto de variables anterior (incluía tipo de contrato) y no se repitieron con las variables finales.
Sus métricas no son comparables con las del documento.

## Versiones

R 4.4.3: LightGBM 4.6.0, ranger 0.18.0, pROC 1.19.0.1, car 3.1.5, readr 2.2.0, dplyr 1.2.1, sandwich 3.1.3, lmtest 0.9.40.
Python 3.13.14: pandas 3.0.3, NumPy 2.4.6, pyarrow 24.0.0, LightGBM 4.7.0, Streamlit 1.66.1.
