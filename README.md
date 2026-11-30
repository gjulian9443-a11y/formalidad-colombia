# Formalidad en Colombia

Página web de la tesis de Maestría en Analítica y Gerencia de Datos (Universidad Sergio Arboleda).
Muestra bajo qué condiciones un trabajo de empleado es **formal pleno** (las 6 garantías: pensión, salud contributiva,
ARL, vacaciones pagadas, cesantías y caja de compensación) y cuánto suele pagar, con datos de la GEIH del DANE 2023–2025.
Es una herramienta **orientativa**: no garantiza un empleo ni un salario y no sirve para seleccionar o descartar personas.

## Correr en local (Windows, Python 3.13)

```
pip install -r requirements.txt
streamlit run app.py
```

- Si cambias un `.css`, detén con Ctrl + C y vuelve a correr `streamlit run app.py`.
- Para probar la clave de la IA: `python pruebas/probar_ia.py` (no muestra la clave).

## Estructura

```
app.py                  navegación (portada sin barra lateral; resto con barra lateral, barra superior, pie y asistente)
paginas/                portada, inicio, preguntas (7 preguntas), simulador, explorar, metodologia (Cómo se hizo)
nucleo/
  textos.py             TODOS los textos de la página
  componentes.py        barra lateral, barra superior, 6 garantías, término emergente, pie, ruta humana
  datos.py              carga de JSON, regla de muestra pequeña, formatos en español, métricas de los modelos
  graficas.py           gráficas Plotly con la identidad visual
  relato.py             los 7 capítulos (portada y 7 preguntas)
  modelo.py             envuelve simulador.py: opciones, validación, predicción con SHAP
  simulador.py          simulador de la tesis (LightGBM + SHAP), sin cambios
  explorar.py           cálculos en vivo de Explora (numpy, ponderados)
  ia.py                 asistente de IA: llamada a la API, reglas, filtro anti-recomendaciones, validación de cifras
  asistente.py          panel del asistente (conversar, llenar el simulador, hoja de vida)
  cv.py                 hoja de vida: lectura en memoria, anonimización y extracción
  estilos.css, portada.css
datos/                  agregados (JSON), base_reducida.parquet, modelo/ (métricas y auditoría de equidad)
simulador_export/       modelos LightGBM y simulador_config.json (de Modelos R/simulador_export_sin_contrato)
assets/                 GeoJSON de departamentos, mapas e ícono del robot
preparar_datos.py       regenera datos/ desde el CSV de la GEIH (no se publica el CSV)
pruebas/                datos y modelos SINTÉTICOS para pruebas; probar_ia.py
```

## Qué no guarda la página

Nada. No hay registro de uso. Las respuestas, la hoja de vida y el chat viven solo en la sesión del navegador
y se borran al cerrarla. La hoja de vida se lee en memoria y nunca se escribe en disco.

## Publicar en Streamlit Community Cloud

1. **Repositorio en GitHub** (se recomienda privado). Sube el *contenido* de esta carpeta, de modo que `app.py`
   quede en la raíz del repositorio. Incluye `datos/`, `simulador_export/`, `assets/`, `.streamlit/config.toml`,
   `requirements.txt` y `packages.txt`. **No subas `.streamlit/secrets.toml`** (ya está en `.gitignore`).
   Ningún archivo pasa de 10 MB, así que no hace falta Git LFS.
2. Entra a https://share.streamlit.io con tu cuenta de GitHub → **Create app** → elige el repositorio, la rama `main`
   y el archivo `app.py`.
3. En **Advanced settings**: Python **3.13** y, en **Secrets**, pega (con tu clave):
   ```
   IA_API_KEY  = "…"
   IA_BASE_URL = "https://api.openai.com/v1/"
   IA_MODEL    = "gpt-5.6-luna"
   ```
4. **Deploy.** La primera instalación tarda unos minutos (LightGBM y PyMuPDF). `packages.txt` instala `libgomp1`,
   que LightGBM necesita en Linux.
5. Revisa en la página publicada: portada y relato, Inicio, 7 preguntas, un resultado del simulador, Explora con un
   filtro, Cómo se hizo y el asistente (una pregunta de datos y una petición de consejo). En celular, que no haya
   desplazamiento horizontal.

Notas:
- Community Cloud da entre 690 MB y 2,7 GB de memoria; la página usa unos 350 MB.
- Si nadie la visita en 12 horas, la app se duerme; cualquiera la despierta con un clic (tarda unos segundos).
- Pon un límite de gasto mensual en tu cuenta de OpenAI. Cada respuesta del asistente cuesta una fracción de centavo
  de dólar; las explicaciones se guardan en caché por combinación de datos.
- Para actualizar los datos: corre `preparar_datos.py` en tu computador, copia los insumos de
  `Modelos R/insumos_pagina/` a `datos/modelo/` si cambiaron, y sube los archivos nuevos al repositorio.
  Streamlit vuelve a desplegar solo.
