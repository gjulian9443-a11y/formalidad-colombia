###############################################################################
## Figuras Working Paper v4.R — figuras 1 a 14 con los modelos v4 sin_como (29 nov 2026)
##
## CAMBIOS FRENTE A Figuras Working Paper.R (el original no se toca):
## - Etiqueta v4 «garantías del puesto» (formal pleno = 290.721 de 541.539).
## - Ingreso en pesos reales de dic. 2025 (ingreso_laboral_real).
## - Modelos sin medio de consecución, lugar de trabajo ni minutos: logit y Random
##   Forest (sin tuning) se reajustan en train; LightGBM se reentrena en train con las
##   rondas del simulador v4 (simulador_config.json). Figs. 11, 12 y 14 leen insumos_pagina_v4.
## - Mapa (Fig. 4): contorno punteado en los 9 departamentos donde la GEIH solo cubre la capital.
## - Salida en Figuras Working Paper/v4/ (no pisa las figuras anteriores).
##
## Qué hace (12 nov 2026):
## - Lee la base objetivo (541.539 empleados) UNA sola vez y genera las figuras
##   1 a 14 con los colores de la Universidad Sergio Arboleda (azul #00437A,
##   amarillo #FFEC00 como acento, grises, Arial).
## - Descriptivas (Fig. 1–9): ponderadas por factor_expansion, igual que
##   preparar_datos.py de la página (mismos agrupamientos de nivel educativo,
##   tramos de edad, medio y nombres cortos de sector).
## - Modelos (Fig. 10–14): mismo split 70/30 (set.seed(123)) y mismos modelos
##   sin tipo_contrato. Los LightGBM se CARGAN (no se reentrenan). El logit v3b
##   y el Random Forest se reajustan en train solo para la curva ROC (~4 min) y
##   sus predicciones se guardan en caché: la segunda corrida es inmediata.
## - Guarda cada figura como PNG a 300 dpi, 16 cm de ancho (ancho de página
##   del Word), en  Tesis/Figuras Working Paper/
## - Las figuras 15 a 19 (Design Thinking, empatía, perfil, prototipos y
##   arquitectura) NO salen de aquí: son diagramas y ya están como PNG en la
##   misma carpeta.
##
## Cómo correrlo: abrir en RStudio y "Source" (Ctrl + Shift + S).
## Tiempo: ~6-8 min la primera vez; ~2 min después (con la caché de modelos).
## Para rehacer una sola figura: correr las secciones 0 a 3 y luego solo el
## bloque de esa figura.
###############################################################################

t_script <- Sys.time()
options(width = 200, scipen = 999)

# install.packages(c("ggplot2", "dplyr", "tidyr", "readr", "forcats", "scales",
#                    "sf", "pROC", "ranger", "lightgbm", "ragg"))
suppressPackageStartupMessages({
  library(readr); library(dplyr); library(tidyr); library(forcats)
  library(ggplot2); library(scales); library(jsonlite)
})

## 0. Parámetros ---------------------------------------------------------------
dir_tesis <- "."
ruta_csv  <- file.path(dir_tesis, "Base de Años 2023-2025/df_ocupados_carac_2023_2025.csv")
ruta_pre  <- file.path(dir_tesis, "Base de Años 2023-2025/df_ocupados_carac_2023_2025_pre_imputacion.csv")
ruta_geo  <- Filter(file.exists, file.path(dir_tesis, c("APP/pagina_formalidad_v4/assets/departamentos.geojson",
                                                           "APP/pagina_formalidad/assets/departamentos.geojson")))[1]
dir_exp   <- file.path(dir_tesis, "Modelos R/simulador_export_v4_sin_como_b")
ruta_emb  <- file.path(dir_tesis, "Documentación/Pipeline Inicial/metricas_embudo.json")
dir_ins   <- file.path(dir_tesis, "Modelos R/insumos_pagina_v4")
dir_out   <- file.path(dir_tesis, "Figuras Working Paper/v4")
dir_cache <- file.path(dir_out, "_cache")
dir.create(dir_cache, showWarnings = FALSE, recursive = TRUE)

HACER_DESCRIPTIVAS <- TRUE    # Fig. 1-9
HACER_MODELOS      <- FALSE   # Fig. 10-14 (necesita lightgbm, ranger y pROC)
REHACER_CACHE      <- FALSE   # TRUE = vuelve a ajustar logit y RF aunque exista la caché
ANIO_INGRESO       <- 2025    # año de las medianas de ingreso
SMMLV_2025         <- 1423500

cfg   <- fromJSON(file.path(dir_exp, "simulador_config.json"), simplifyVector = FALSE)
x_emp <- unlist(cfg$modelos$formalidad$x_vars); x_ing <- unlist(cfg$modelos$ingreso$x_vars)
solo_cap <- fromJSON(ruta_emb)$depto_solo_capital$departamentos

## 1. Línea gráfica -------------------------------------------------------------
# Colores de la Universidad Sergio Arboleda: azul #00437A y amarillo #FFEC00
# (los nombres "vino*" se conservan por compatibilidad; ahora son tonos de azul)
col <- list(vino = "#00437A", vino_osc = "#002B4F", vino_cla = "#DCE6F0",
            vino_med = "#4A7AA6", amarillo = "#FFEC00", negro = "#111111", carbon = "#2C2C2C",
            gris = "#5A5A5A", gris_cla = "#888888", gris_ui = "#BFBFBF",
            fondo = "#F0F0F0", linea = "#E8E8E8")
COL_FORMAL <- c("Formal pleno" = col$vino, "No formal" = col$gris_ui)
COL_SEXO   <- c("Mujeres" = col$vino, "Hombres" = col$vino_med)

usa_ragg <- requireNamespace("ragg", quietly = TRUE)
FUENTE   <- if (usa_ragg || .Platform$OS.type == "windows") "Arial" else "sans"
if (.Platform$OS.type == "windows" && !usa_ragg) windowsFonts(Arial = windowsFont("Arial"))

tema_usa <- function(base = 9) {
  theme_minimal(base_size = base, base_family = FUENTE) %+replace%
    theme(
      text = element_text(color = col$carbon),
      axis.text = element_text(color = col$gris, size = base - 1),
      axis.title = element_text(color = col$carbon, size = base),
      panel.grid.major = element_line(color = col$linea, linewidth = 0.3),
      panel.grid.minor = element_blank(),
      strip.text = element_text(face = "bold", color = col$vino, size = base, hjust = 0,
                                margin = margin(b = 4)),
      legend.position = "top", legend.justification = "left",
      legend.title = element_blank(), legend.text = element_text(size = base - 0.5),
      legend.key.size = unit(9, "pt"),
      plot.margin = margin(6, 10, 6, 6),
      plot.background = element_rect(fill = "white", color = NA))
}
theme_set(tema_usa())

guardar <- function(p, nombre, alto = 9, ancho = 16) {
  ruta <- file.path(dir_out, paste0(nombre, ".png"))
  if (usa_ragg) {
    ggsave(ruta, p, width = ancho, height = alto, units = "cm", dpi = 300, device = ragg::agg_png, bg = "white")
  } else {
    ggsave(ruta, p, width = ancho, height = alto, units = "cm", dpi = 300, bg = "white")
  }
  cat("  ✓", basename(ruta), "\n")
}

# Formatos en español
num_es  <- label_number(big.mark = ".", decimal.mark = ",")
pct_es  <- function(x, d = 1) paste0(formatC(x, format = "f", digits = d, decimal.mark = ","), "%")
millon  <- function(x) paste0("$", formatC(x / 1e6, format = "f", digits = 2, decimal.mark = ","), " M")
millon1 <- function(x) paste0("$", formatC(x / 1e6, format = "f", digits = 1, decimal.mark = ","), " M")

# Nombres legibles de las variables de los modelos
NOMBRE_VAR <- c(
  departamento = "Departamento", medio_consiguio_empleo = "Medio por el que consiguió el empleo",
  sector_economico_seccion = "Sector económico", lugar_trabajo = "Lugar de trabajo",
  oficio_gran_grupo = "Oficio", edad = "Edad", nivel_educativo = "Nivel educativo",
  minutos_desplazamiento = "Minutos de desplazamiento", area_titulo_campo_amplio = "Área del título",
  anio = "Año de la encuesta", estado_civil = "Estado civil", zona = "Zona (cabecera o resto)",
  asiste_institucion_educ = "Asiste a una institución educativa", sexo = "Sexo",
  sabe_leer_escribir = "Sabe leer y escribir")

## 2. Utilidades ponderadas (mismas reglas que preparar_datos.py) -----------------
pct_w <- function(y, w) 100 * sum(y * w) / sum(w)
mediana_w <- function(v, w, q = 0.5) {         # percentil ponderado (igual que Python)
  o <- order(v); v <- v[o]; cw <- cumsum(w[o])
  v[min(which(cw >= q * sum(w))[1], length(v))]
}

## 3. Datos (una sola lectura) ----------------------------------------------------
cat("Leyendo la base objetivo...\n")
cols <- unique(c("empleo_formal_pleno", "ingreso_laboral_real", "log_ingreso_laboral_real", "ingreso_imputado",
                 "factor_expansion", "mes", "medio_consiguio_empleo", x_emp, x_ing))
raw <- read_csv(ruta_csv, col_select = all_of(cols), show_col_types = FALSE)
stopifnot(nrow(raw) == 541539, sum(raw$empleo_formal_pleno) == 290721)

NIVEL_AGRUPADO <- c(
  "Ninguno" = "Primaria o menos", "Preescolar" = "Primaria o menos", "Básica primaria" = "Primaria o menos",
  "Básica secundaria" = "Bachillerato", "Media académica" = "Bachillerato", "Media técnica" = "Bachillerato",
  "Técnica profesional" = "Técnica o tecnológica", "Tecnológica" = "Técnica o tecnológica",
  "Normalista" = "Técnica o tecnológica", "Universitaria" = "Universitaria",
  "Especialización" = "Posgrado", "Maestría" = "Posgrado", "Doctorado" = "Posgrado")
ORDEN_NIVEL <- c("Primaria o menos", "Bachillerato", "Técnica o tecnológica", "Universitaria", "Posgrado")
SECTOR_CORTO <- c(
  G = "Comercio", C = "Industria", I = "Alojamiento y comida", F = "Construcción",
  P = "Educación", Q = "Salud", T = "Hogares (trabajo doméstico)", H = "Transporte",
  O = "Administración pública", N = "Servicios administrativos", A = "Agricultura",
  K = "Financiero", M = "Profesionales", J = "Información y comunicaciones",
  S = "Otros servicios", L = "Inmobiliario", B = "Minas", R = "Arte y recreación",
  E = "Agua y saneamiento", D = "Electricidad y gas", U = "Organismos extraterritoriales")
TRAMOS <- c("15–17", "18–28", "29–40", "41–60", "60+")

d <- raw %>%
  transmute(
    w = factor_expansion, anio, departamento, zona, edad, ingreso = ingreso_laboral_real,
    y = empleo_formal_pleno,
    formal = factor(ifelse(y == 1, "Formal pleno", "No formal"), levels = c("Formal pleno", "No formal")),
    sexo = recode(sexo, "Femenino" = "Mujeres", "Masculino" = "Hombres"),
    nivel = factor(NIVEL_AGRUPADO[nivel_educativo], levels = ORDEN_NIVEL),
    sector_cod = sub(" - .*$", "", sector_economico_seccion),
    medio = recode(medio_consiguio_empleo, "No sabe" = "Otro medio", "No aplica" = "Otro medio"),
    tramo = cut(edad, breaks = c(-Inf, 17, 28, 40, 60, Inf), labels = TRAMOS))
stopifnot(!anyNA(d$nivel))

###############################################################################
## FIGURAS DESCRIPTIVAS (1-9)
###############################################################################
if (HACER_DESCRIPTIVAS) {
cat("\nFiguras descriptivas\n")

## Figura 1 · Embudo de registros (cifras del pipeline, Tabla 3) -------------------
embudo <- tibble(
  etapa = c("Módulo de características generales", "Módulo de ocupados (después de la unión)",
            "Trabajadores dependientes", "Base final para modelación"),
  n = c(2508035, 1077520, 541543, 541539)) %>%
  mutate(etapa = factor(etapa, levels = rev(etapa)),
         etiqueta = paste0(num_es(n), "  (", pct_es(100 * n / first(n)), ")"))
p1 <- ggplot(embudo, aes(x = n, y = etapa)) +
  geom_col(aes(fill = etapa), width = 0.62, show.legend = FALSE) +
  geom_text(aes(label = etiqueta), hjust = -0.05, size = 2.9, family = FUENTE, color = col$carbon) +
  scale_fill_manual(values = c(col$vino, col$vino, col$vino_med, col$vino_cla)) +
  scale_x_continuous(labels = num_es, expand = expansion(mult = c(0, 0.45))) +
  labs(x = "Registros (sin ponderar)", y = NULL) +
  theme(panel.grid.major.y = element_blank())
guardar(p1, "Figura_01_embudo_registros", alto = 6.5)

## Figura 2 · Datos faltantes antes y después de la imputación ----------------------
cat("  leyendo la base pre-imputación (tarda ~1 min)...\n")
pre  <- read_csv(ruta_pre, col_types = cols(.default = col_character()), show_col_types = FALSE)
post <- read_csv(ruta_csv, col_types = cols(.default = col_character()), show_col_types = FALSE)
na_pre  <- colSums(is.na(pre)); na_post <- colSums(is.na(post))
cat(sprintf("  celdas vacías: antes %s | después %s\n", num_es(sum(na_pre)), num_es(sum(na_post))))
falt <- tibble(variable = names(na_pre), antes = 100 * na_pre / nrow(pre)) %>%
  filter(antes > 0) %>%
  mutate(en_final = variable %in% names(post),
         despues = ifelse(en_final, 100 * na_post[variable] / nrow(post), NA_real_),
         variable = ifelse(en_final, variable, paste0(variable, " (eliminada)")),
         variable = fct_reorder(variable, antes))
rm(pre, post); invisible(gc(verbose = FALSE))
falt_l <- falt %>% pivot_longer(c(antes, despues), names_to = "momento", values_to = "pct") %>%
  filter(!is.na(pct)) %>%
  mutate(momento = factor(recode(momento, antes = "Antes de imputar", despues = "Después de imputar"),
                          levels = c("Antes de imputar", "Después de imputar")))
p2 <- ggplot(falt, aes(y = variable)) +
  geom_segment(data = filter(falt, en_final), aes(x = despues, xend = antes, yend = variable),
               color = col$gris_ui, linewidth = 0.5) +
  geom_point(data = falt_l, aes(x = pct, color = momento), size = 1.8) +
  scale_color_manual(values = c("Antes de imputar" = col$vino, "Después de imputar" = col$gris_cla)) +
  scale_x_continuous(labels = function(x) pct_es(x, 0), limits = c(0, 100)) +
  labs(x = "% de registros vacíos", y = NULL) +
  theme(panel.grid.major.y = element_blank(), axis.text.y = element_text(size = 6.8))
guardar(p2, "Figura_02_faltantes_imputacion", alto = max(8, 0.32 * nrow(falt) + 2.5))

## Figura 3 · Formal pleno y no formal por año --------------------------------------
f3 <- bind_rows(d %>% mutate(grupo = as.character(anio)), d %>% mutate(grupo = "2023–2025")) %>%
  group_by(grupo) %>% summarise(pf = pct_w(y, w), .groups = "drop") %>%
  mutate(`Formal pleno` = pf, `No formal` = 100 - pf) %>% select(-pf) %>%
  pivot_longer(-grupo, names_to = "formal", values_to = "pct") %>%
  mutate(formal = factor(formal, levels = c("No formal", "Formal pleno")),
         grupo = factor(grupo, levels = c("2023", "2024", "2025", "2023–2025")))
p3 <- ggplot(f3, aes(x = grupo, y = pct, fill = formal)) +
  geom_col(width = 0.6) +
  geom_text(aes(label = pct_es(pct)), position = position_stack(vjust = 0.5), size = 2.9,
            family = FUENTE, color = ifelse(f3$formal == "Formal pleno", "white", col$carbon)) +
  scale_fill_manual(values = COL_FORMAL, breaks = c("Formal pleno", "No formal")) +
  scale_y_continuous(labels = function(x) pct_es(x, 0), expand = expansion(mult = c(0, 0.02))) +
  labs(x = NULL, y = "% de empleados") +
  theme(panel.grid.major.x = element_blank())
guardar(p3, "Figura_03_formal_por_anio", alto = 8)

## Figura 4 · Mapa por departamento -------------------------------------------------
if (requireNamespace("sf", quietly = TRUE) && file.exists(ruta_geo)) {
  f4 <- d %>% group_by(departamento) %>% summarise(pf = pct_w(y, w), n = n(), .groups = "drop")
  geo <- sf::st_read(ruta_geo, quiet = TRUE) %>% left_join(f4, by = c("n" = "departamento"))
  if (any(is.na(geo$pf))) warning("Departamentos sin dato en el mapa: ", paste(geo$n[is.na(geo$pf)], collapse = ", "))
  sai <- f4$pf[f4$departamento == "San Andrés"]
  p4 <- ggplot(geo) +
    geom_sf(aes(fill = pf), color = "white", linewidth = 0.25) +
    geom_sf(data = geo[geo$n %in% solo_cap, ], fill = NA, color = col$negro, linewidth = 0.45, linetype = "42") +
    scale_fill_gradient(low = col$vino_cla, high = col$vino_osc, labels = function(x) pct_es(x, 0),
                        name = "% formal pleno", limits = c(10, 80)) +
    coord_sf(xlim = c(-79.2, -66.8), ylim = c(-4.3, 12.6), datum = NA) +
    annotate("text", x = -78.9, y = 12.2, hjust = 0, size = 2.7, family = FUENTE, color = col$carbon,
             label = paste0("San Andrés: ", pct_es(sai))) +
    labs(x = NULL, y = NULL,
         caption = paste(strwrap(paste0("Contorno punteado: la GEIH solo cubre la capital del departamento (",
                          paste(solo_cap, collapse = ", "), ")."), width = 80), collapse = "\n")) +
    theme(legend.position = "right", legend.title = element_text(size = 8, color = col$carbon),
          legend.key.height = unit(26, "pt"), panel.grid = element_blank(),
          plot.caption = element_text(size = 6.3, color = col$gris, hjust = 0))
  guardar(p4, "Figura_04_mapa_departamentos", alto = 13.6, ancho = 13)
} else warning("Figura 4: falta el paquete sf o el GeoJSON; no se generó el mapa.")

## Figura 5 · Sector: participación, formalidad e ingreso ---------------------------
f5 <- d %>% filter(sector_cod %in% names(SECTOR_CORTO)) %>%
  group_by(sector_cod) %>%
  summarise(part = sum(w), pf = pct_w(y, w),
            ing = mediana_w(ingreso[anio == ANIO_INGRESO], w[anio == ANIO_INGRESO]), n = n(),
            .groups = "drop") %>%
  mutate(part = 100 * part / sum(part), sector = SECTOR_CORTO[sector_cod]) %>%
  filter(part >= 1)                       # sectores con al menos 1% del empleo
# Dos paneles de barras (como la Figura 9): % del empleo y % con formalidad plena.
# El ingreso por sector queda en la Tabla 5 y en la Figura 6.
f5b <- f5 %>% slice_max(part, n = 12) %>%
  mutate(sector = fct_reorder(sector, part)) %>%
  select(sector, `% del empleo` = part, `% con trabajo formal pleno` = pf) %>%
  pivot_longer(-sector, names_to = "medida", values_to = "pct") %>%
  mutate(medida = factor(medida, levels = c("% del empleo", "% con trabajo formal pleno")))
p5 <- ggplot(f5b, aes(x = pct, y = sector, fill = medida)) +
  geom_col(width = 0.62, show.legend = FALSE) +
  geom_text(aes(label = pct_es(pct)), hjust = -0.1, size = 2.6, family = FUENTE, color = col$carbon) +
  facet_wrap(~medida, ncol = 2) +
  scale_fill_manual(values = c(col$gris_cla, col$vino)) +
  scale_x_continuous(limits = c(0, 112), labels = NULL, expand = expansion(mult = c(0, 0))) +
  labs(x = NULL, y = NULL) +
  theme(panel.grid.major = element_blank())
guardar(p5, "Figura_05_sectores", alto = 8)

## Figura 6 · Distribución del ingreso 2025 ---------------------------------------
f6 <- d %>% filter(anio == ANIO_INGRESO, ingreso > 0) %>% group_by(formal) %>%
  mutate(wn = w / sum(w)) %>% ungroup()
med6 <- f6 %>% group_by(formal) %>% summarise(m = mediana_w(ingreso, w), .groups = "drop")
p6 <- ggplot(f6, aes(x = ingreso, fill = formal, color = formal)) +
  geom_density(aes(weight = wn), alpha = 0.35, adjust = 1.4, linewidth = 0.5) +
  geom_vline(data = med6, aes(xintercept = m, color = formal), linetype = "dashed", linewidth = 0.4,
             show.legend = FALSE) +
  geom_text(data = med6, aes(x = m, y = Inf, label = paste("Mediana", millon(m)), color = formal,
                             hjust = ifelse(formal == "No formal", 1.06, -0.06),
                             vjust = ifelse(formal == "No formal", 1.6, 3.2)),
            size = 2.6, family = FUENTE, show.legend = FALSE) +
  scale_fill_manual(values = COL_FORMAL) + scale_color_manual(values = c(col$vino, col$gris)) +
  scale_x_log10(breaks = c(2e5, 5e5, 1e6, 1.4235e6, 2e6, 5e6, 1e7, 2e7),
                labels = c("$0,2 M", "$0,5 M", "$1 M", "SMMLV", "$2 M", "$5 M", "$10 M", "$20 M")) +
  coord_cartesian(xlim = c(1.5e5, 2.5e7)) +
  guides(color = "none") +
  labs(x = "Ingreso laboral mensual (escala logarítmica)", y = "Densidad") +
  theme(axis.text.y = element_blank(), panel.grid.major.y = element_blank())
guardar(p6, "Figura_06_distribucion_ingreso", alto = 8.5)

## Figura 7 · Nivel educativo: formalidad e ingreso -------------------------------
f7 <- d %>% group_by(nivel) %>%
  summarise(`% con trabajo formal pleno (2023–2025)` = pct_w(y, w),
            `Ingreso típico 2025` = mediana_w(ingreso[anio == ANIO_INGRESO], w[anio == ANIO_INGRESO]),
            .groups = "drop") %>%
  pivot_longer(-nivel, names_to = "medida", values_to = "valor") %>%
  mutate(medida = factor(medida, levels = c("% con trabajo formal pleno (2023–2025)", "Ingreso típico 2025")),
         etiqueta = ifelse(medida == "Ingreso típico 2025", millon(valor), pct_es(valor)))
p7 <- ggplot(f7, aes(x = nivel, y = valor)) +
  geom_col(aes(fill = medida), width = 0.6, show.legend = FALSE) +
  geom_text(aes(label = etiqueta), vjust = -0.4, size = 2.6, family = FUENTE, color = col$carbon) +
  facet_wrap(~medida, scales = "free_y", ncol = 2) +
  scale_fill_manual(values = c(col$vino, col$vino_med)) +
  scale_y_continuous(expand = expansion(mult = c(0, 0.15)), labels = NULL) +
  scale_x_discrete(labels = function(x) gsub(" o ", "\no ", x)) +
  labs(x = NULL, y = NULL) +
  theme(panel.grid.major = element_blank(), axis.text.x = element_text(size = 7))
guardar(p7, "Figura_07_nivel_educativo", alto = 8)

## Figura 8 · Formalidad por tramo de edad y sexo ----------------------------------
f8 <- d %>% filter(tramo != "15–17") %>% group_by(tramo, sexo) %>%
  summarise(pf = pct_w(y, w), .groups = "drop") %>%
  mutate(sexo = factor(sexo, levels = c("Mujeres", "Hombres")))
p8 <- ggplot(f8, aes(x = tramo, y = pf, fill = sexo)) +
  geom_col(position = position_dodge(width = 0.72), width = 0.66) +
  geom_text(aes(label = pct_es(pf)), position = position_dodge(width = 0.72), vjust = -0.4,
            size = 2.6, family = FUENTE, color = col$carbon) +
  scale_fill_manual(values = COL_SEXO) +
  scale_y_continuous(labels = function(x) pct_es(x, 0), limits = c(0, 80), expand = expansion(mult = c(0, 0))) +
  labs(x = "Tramo de edad (años)", y = "% con trabajo formal pleno") +
  theme(panel.grid.major.x = element_blank())
guardar(p8, "Figura_08_edad_sexo", alto = 8)

## Figura 9 · Medio por el que se consiguió el empleo ------------------------------
f9 <- d %>% group_by(medio) %>%
  summarise(`% del empleo` = sum(w), `% con trabajo formal pleno` = pct_w(y, w), .groups = "drop") %>%
  mutate(`% del empleo` = 100 * `% del empleo` / sum(`% del empleo`),
         medio = fct_reorder(medio, `% del empleo`)) %>%
  pivot_longer(-medio, names_to = "medida", values_to = "pct") %>%
  mutate(medida = factor(medida, levels = c("% del empleo", "% con trabajo formal pleno")))
p9 <- ggplot(f9, aes(x = pct, y = medio, fill = medida)) +
  geom_col(width = 0.62, show.legend = FALSE) +
  geom_text(aes(label = pct_es(pct)), hjust = -0.1, size = 2.6, family = FUENTE, color = col$carbon) +
  facet_wrap(~medida, ncol = 2) +
  scale_fill_manual(values = c(col$gris_cla, col$vino)) +
  scale_x_continuous(limits = c(0, 112), labels = NULL, expand = expansion(mult = c(0, 0))) +
  labs(x = NULL, y = NULL) +
  theme(panel.grid.major = element_blank())
guardar(p9, "Figura_09_medio_empleo", alto = 7.5)
}

###############################################################################
## FIGURAS DE MODELOS (10-14)
###############################################################################
if (HACER_MODELOS) {
cat("\nFiguras de modelos\n")
suppressPackageStartupMessages({ library(lightgbm); library(pROC) })

## Preparación idéntica a Insumos pagina web v4.R ------------------------------------
num_vars <- "edad"; cat_emp <- setdiff(x_emp, num_vars); cat_ing <- setdiff(x_ing, num_vars)
df <- raw %>% select(-factor_expansion, -mes, -medio_consiguio_empleo)
df <- df %>% mutate(across(where(is.character), factor), anio = factor(anio))
df <- as.data.frame(df)
stopifnot(!anyNA(df), all(df$ingreso_laboral_real > 0))
for (v in union(cat_ing, cat_emp))
  if (!identical(levels(df[[v]]), unlist(cfg$niveles[[v]]))) stop("Niveles distintos a los del simulador en: ", v)
X_emp <- data.matrix(df[, x_emp]); X_ing <- data.matrix(df[, x_ing])
rownames(X_emp) <- NULL; rownames(X_ing) <- NULL

set.seed(123)
idx <- sample(seq_len(nrow(df)), size = 0.7 * nrow(df))
idx_ing <- idx[df$ingreso_imputado[idx] == 0]
te_f <- setdiff(seq_len(nrow(df)), idx)
te_i <- te_f[df$ingreso_imputado[te_f] == 0]
cat("  Train:", length(idx), "| Test:", length(te_f), "| test ingreso observado:", length(te_i), "\n")

N_HILOS <- max(1, parallel::detectCores() - 1)
params_emp <- list(objective = "binary", metric = "auc", learning_rate = 0.05, num_leaves = 63,
                   min_data_in_leaf = 50, feature_fraction = 0.8, bagging_fraction = 0.8, bagging_freq = 1,
                   lambda_l2 = 1, num_threads = N_HILOS, seed = 123, verbose = -1, feature_pre_filter = FALSE)
params_ing <- list(objective = "regression", metric = "l2", learning_rate = 0.05, num_leaves = 255,
                   min_data_in_leaf = 50, feature_fraction = 0.8, bagging_fraction = 0.8, bagging_freq = 1,
                   lambda_l2 = 1, num_threads = N_HILOS, seed = 123, verbose = -1, feature_pre_filter = FALSE)
cat("  entrenando LightGBM en train (~1 min)...\n")
m_emp <- lgb.train(params = params_emp, nrounds = cfg$modelos$formalidad$nrounds, verbose = -1L,
                   data = lgb.Dataset(X_emp[idx, ], label = df$empleo_formal_pleno[idx], categorical_feature = cat_emp,
                                      free_raw_data = FALSE, params = list(feature_pre_filter = FALSE)))
m_ing <- lgb.train(params = params_ing, nrounds = cfg$modelos$ingreso$nrounds, verbose = -1L,
                   data = lgb.Dataset(X_ing[idx_ing, ], label = df$log_ingreso_laboral_real[idx_ing], categorical_feature = cat_ing,
                                      free_raw_data = FALSE, params = list(feature_pre_filter = FALSE)))

## Figura 10 · Curvas ROC de los tres modelos de formalidad -------------------------
# Test sin niveles no vistos en train (el logit no puede predecirlos); igual para los tres modelos
ok <- rep(TRUE, length(te_f))
for (v in cat_emp) ok <- ok & (df[[v]][te_f] %in% unique(df[[v]][idx]))
te_ok <- te_f[ok]; y_te <- df$empleo_formal_pleno[te_ok]
cat("  test para la ROC:", length(te_ok), "(excluidas por nivel no visto:", sum(!ok), ")\n")
ruta_cache <- file.path(dir_cache, "pred_test_formalidad_v4.rds")
if (file.exists(ruta_cache) && !REHACER_CACHE) {
  pred <- readRDS(ruta_cache); cat("  predicciones de logit y RF leídas de la caché\n")
  stopifnot(nrow(pred) == length(te_ok))
} else {
  cat("  ajustando logit sin_como en train (~1 min)...\n")
  f_glm <- as.formula(paste("empleo_formal_pleno ~", paste(c(setdiff(x_emp, "edad"), "edad", "I(edad^2)"), collapse = " + ")))
  m_glm <- glm(f_glm, family = binomial, data = df[idx, c("empleo_formal_pleno", x_emp)], model = FALSE, y = FALSE)
  p_glm <- as.numeric(predict(m_glm, newdata = df[te_ok, x_emp], type = "response")); rm(m_glm)

  cat("  ajustando Random Forest sin_como en train, sin tuning (~2 min)...\n")
  suppressPackageStartupMessages(library(ranger))
  tr_rf <- df[idx, x_emp]; tr_rf$y <- factor(df$empleo_formal_pleno[idx], levels = c(0, 1))
  m_rf <- ranger(dependent.variable.name = "y", data = tr_rf, num.trees = 300, mtry = 4,
                 min.node.size = 50, probability = TRUE, respect.unordered.factors = "order",
                 replace = FALSE, sample.fraction = 0.5, num.threads = N_HILOS, seed = 123)
  p_rf <- predict(m_rf, data = df[te_ok, x_emp], num.threads = N_HILOS)$predictions[, "1"]
  rm(m_rf, tr_rf); invisible(gc(verbose = FALSE))
  pred <- data.frame(glm = p_glm, rf = p_rf)
  saveRDS(pred, ruta_cache)
}
pred$lgbm <- predict(m_emp, X_emp[te_ok, ])

roc_df <- function(p, nombre) {
  r <- roc(y_te, p, quiet = TRUE)
  data.frame(modelo = sprintf("%s (AUC %s)", nombre, formatC(as.numeric(auc(r)), format = "f", digits = 3, decimal.mark = ",")),
             fpr = 1 - r$specificities, tpr = r$sensitivities, auc = as.numeric(auc(r)))
}
f10 <- bind_rows(roc_df(pred$glm, "Logit"), roc_df(pred$rf, "Random Forest"), roc_df(pred$lgbm, "LightGBM"))
cat("  AUC:", paste(unique(f10$modelo), collapse = " | "), "\n")
niv10 <- unique(f10$modelo); f10$modelo <- factor(f10$modelo, levels = niv10)
f10 <- f10 %>% group_by(modelo) %>% slice(unique(round(seq(1, n(), length.out = 2000)))) %>% ungroup()
p10 <- ggplot(f10, aes(x = fpr, y = tpr, color = modelo, linetype = modelo)) +
  geom_abline(slope = 1, intercept = 0, color = col$gris_ui, linetype = "dotted") +
  geom_line(linewidth = 0.7) +
  scale_color_manual(values = setNames(c(col$gris_cla, col$vino_med, col$vino), niv10)) +
  scale_linetype_manual(values = setNames(c("dashed", "solid", "solid"), niv10)) +
  scale_x_continuous(labels = function(x) formatC(x, format = "f", digits = 1, decimal.mark = ","), expand = c(0, 0)) +
  scale_y_continuous(labels = function(x) formatC(x, format = "f", digits = 1, decimal.mark = ","), expand = c(0, 0)) +
  coord_equal() +
  labs(x = "Tasa de falsos positivos (1 − especificidad)", y = "Tasa de verdaderos positivos (sensibilidad)") +
  theme(legend.position = c(0.98, 0.04), legend.justification = c(1, 0),
        legend.background = element_rect(fill = "white", color = col$linea))
guardar(p10, "Figura_10_curvas_ROC", alto = 11, ancho = 12)

## Figuras 11 y 12 · Importancia SHAP ---------------------------------------------
imp <- read_csv(file.path(dir_ins, "importancia_shap.csv"), show_col_types = FALSE) %>%
  mutate(nombre = coalesce(NOMBRE_VAR[variable], variable))
barras_shap <- function(mod, color) {
  dd <- imp %>% filter(modelo == mod) %>% mutate(nombre = fct_reorder(nombre, shap_pct))
  ggplot(dd, aes(x = shap_pct, y = nombre)) +
    geom_col(fill = color, width = 0.66) +
    geom_text(aes(label = pct_es(shap_pct)), hjust = -0.12, size = 2.6, family = FUENTE, color = col$carbon) +
    scale_x_continuous(labels = function(x) pct_es(x, 0), expand = expansion(mult = c(0, 0.14))) +
    labs(x = "Participación en la importancia total (media |SHAP|, %)", y = NULL) +
    theme(panel.grid.major.y = element_blank())
}
guardar(barras_shap("formalidad", col$vino), "Figura_11_importancia_SHAP_formalidad", alto = 8.5)
guardar(barras_shap("ingreso", col$vino), "Figura_12_importancia_SHAP_ingreso", alto = 9)

## Figura 13 · Ingreso predicho frente a observado (LightGBM) ----------------------
pred_lg <- predict(m_ing, X_ing[te_i, ]); pred_i <- expm1(pred_lg)
real_lg <- df$log_ingreso_laboral_real[te_i]
f13 <- data.frame(real = df$ingreso_laboral_real[te_i], pred = pred_i) %>% filter(real >= 5e4)
r2 <- 1 - sum((real_lg - pred_lg)^2) / sum((real_lg - mean(real_lg))^2)
cat(sprintf("  R² (log) ingreso test (solo observados): %.4f\n", r2))
p13 <- ggplot(f13, aes(x = real, y = pred)) +
  geom_bin2d(bins = 70) +
  geom_abline(slope = 1, intercept = 0, color = col$negro, linetype = "dashed", linewidth = 0.4) +
  scale_fill_gradient(low = col$vino_cla, high = col$vino_osc, trans = "log10",
                      labels = num_es, name = "Empleados") +
  scale_x_log10(breaks = c(1e5, 5e5, 1e6, 2e6, 5e6, 1e7, 3e7), labels = c("$0,1 M", "$0,5 M", "$1 M", "$2 M", "$5 M", "$10 M", "$30 M")) +
  scale_y_log10(breaks = c(1e5, 5e5, 1e6, 2e6, 5e6, 1e7, 3e7), labels = c("$0,1 M", "$0,5 M", "$1 M", "$2 M", "$5 M", "$10 M", "$30 M")) +
  coord_equal(xlim = c(1e5, 3e7), ylim = c(1e5, 3e7)) +
  annotate("text", x = 1.2e5, y = 2.4e7, hjust = 0, size = 2.7, family = FUENTE, color = col$carbon,
           label = paste0("R² = ", formatC(r2, format = "f", digits = 3, decimal.mark = ","), "\nLínea: predicho = observado")) +
  labs(x = "Ingreso observado (escala logarítmica)", y = "Ingreso predicho (escala logarítmica)") +
  theme(legend.position = "right", legend.title = element_text(size = 8, color = col$carbon),
        legend.key.height = unit(20, "pt"))
guardar(p13, "Figura_13_predicho_vs_observado", alto = 12, ancho = 14)

## Figura 14 · Auditoría de equidad (calibración por subgrupo) ---------------------
aud <- read_csv(file.path(dir_ins, "auditoria_equidad_formalidad.csv"), show_col_types = FALSE) %>%
  filter(dimension != "Total", n >= 100) %>%
  mutate(dim = factor(recode(dimension, sexo = "Sexo", tramo_edad = "Edad", zona = "Zona",
                             departamento = "Departamento"),
                      levels = c("Sexo", "Edad", "Zona", "Departamento")),
         fuera = abs(dif_pp) > 5,
         grupo = ifelse(dimension == "tramo_edad", paste(grupo, "años"), grupo))
# departamentos ordenados por la diferencia; sexo, edad y zona en su orden natural
aud <- aud %>% mutate(orden = ifelse(dimension == "departamento", dif_pp, -1000 * row_number()),
                      grupo = fct_reorder(grupo, orden))
p14 <- ggplot(aud, aes(x = dif_pp, y = grupo)) +
  annotate("rect", xmin = -5, xmax = 5, ymin = -Inf, ymax = Inf, fill = col$fondo) +
  geom_vline(xintercept = 0, color = col$gris_cla, linewidth = 0.3) +
  geom_segment(aes(x = 0, xend = dif_pp, yend = grupo), color = col$gris_ui, linewidth = 0.4) +
  geom_point(aes(color = fuera), size = 1.8, show.legend = FALSE) +
  scale_color_manual(values = c(`FALSE` = col$vino, `TRUE` = col$negro)) +
  facet_grid(dim ~ ., scales = "free_y", space = "free_y", switch = "y") +
  scale_x_continuous(limits = c(-6, 6), breaks = seq(-6, 6, 2),
                     labels = function(x) formatC(x, format = "f", digits = 0, decimal.mark = ",")) +
  labs(x = "Probabilidad media predicha − tasa observada (puntos porcentuales)", y = NULL) +
  theme(strip.placement = "outside", strip.text.y.left = element_text(angle = 0, face = "bold", color = col$vino, hjust = 1),
        panel.grid.major.y = element_blank(), axis.text.y = element_text(size = 6.6),
        panel.spacing = unit(4, "pt"))
guardar(p14, "Figura_14_auditoria_equidad", alto = 18)
}

cat(sprintf("\nListo. Figuras en: %s\nTiempo total: %.1f min\n", normalizePath(dir_out),
            as.numeric(difftime(Sys.time(), t_script, units = "mins"))))
