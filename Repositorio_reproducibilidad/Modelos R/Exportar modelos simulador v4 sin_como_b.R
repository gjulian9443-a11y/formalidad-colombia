###############################################################################
# Exportar modelos simulador v4 sin_como.R
# PASO 3 (v4 sin_como, 28 nov 2026) — Empaquetar los LightGBM de ingreso y formalidad para el
# simulador en Python, con las decisiones de la revisión del tutor:
#   - Opción A [35]: sin medio_consiguio_empleo, lugar_trabajo ni minutos_desplazamiento
#   - Formalidad: etiqueta v4 "garantías del puesto" (8 variables + anio), 616 rondas (CV de
#     resultados_formalidad_v4/cv_rondas_lgbm.csv), 100% de la base
#   - Ingreso: target log1p(ingreso REAL dic 2025), entrenado SOLO con ingresos observados,
#     11 variables + anio; rondas por CV 5 folds en el train 70% observado (misma partición
#     seed 123 / folds seed 2026 que Validacion Ingreso v4 sin_como.R)
#   - Intervalo 80%: cuantiles 10/90 de residuos OOF por grupo educativo x banda de edad
#     (celdas con n < 200 usan el cuantil del grupo) [41]
#   - Smearing de Duan por grupo (media = exp(pred_log) * S - 1)
#
# NO modifica ningún script ni carpeta existente. Salida: Modelos R/simulador_export_v4_sin_como_b/ (v_b: agrega par departamento_zona y regla A6 solo-capital)
#   lgbm_ingreso_full.txt, lgbm_formalidad_full.txt, simulador_config.json,
#   perfiles_prueba_R.csv, shap_perfiles_ingreso_R.csv, shap_perfiles_formalidad_R.csv
# NO genera gráficos. Termina con el bloque "RESUMEN PARA PEGAR". Tiempo estimado ~8-12 min.
###############################################################################

library(readr); library(dplyr); library(lightgbm); library(jsonlite); library(pROC)

t_script <- Sys.time()
options(width = 200)

## 0. Parámetros --------------------------------------------------------------
dir_base <- "."
ruta_csv <- file.path(dir_base, "Base de Años 2023-2025/df_ocupados_carac_2023_2025.csv")
dir_cv   <- file.path(dir_base, "Modelos R/resultados_formalidad_v4")
dir_out  <- file.path(dir_base, "Modelos R/simulador_export_v4_sin_como_b")
dir.create(dir_out, showWarnings = FALSE, recursive = TRUE)

N_HILOS         <- max(1, parallel::detectCores() - 1)
ANIO_REF        <- "2025"
UMBRAL_FORMAL   <- 0.5
NIVEL_INTERVALO <- 0.80
MAX_RONDAS      <- 5000
PARADA_TEMP     <- 100
MIN_CELDA       <- 200   # celdas grupo x banda con menos casos usan el cuantil del grupo
N_BLOQUEO       <- 3
N_RARO          <- 50
N_NIVEL_RARO    <- 100
N_PERFILES      <- c("Posgrado gran ciudad" = 5, "Posgrado resto" = 5, "Sin posgrado" = 10)
SEMILLA_PERFILES <- 2025

NIVELES_POSGRADO   <- c("Especialización", "Maestría", "Doctorado")
DEPTOS_GRAN_CIUDAD <- c("Bogotá D.C.", "Antioquia", "Valle del Cauca", "Atlántico")
BANDAS_CORTES <- c(17, 24, 34, 44, 54, 64)
BANDAS_ETIQ   <- c("15-17", "18-24", "25-34", "35-44", "45-54", "55-64", "65+")
banda_de <- function(e) cut(e, c(-Inf, BANDAS_CORTES, Inf), labels = BANDAS_ETIQ)

PARES <- list(
  nivel_x_oficio  = c("nivel_educativo", "oficio_gran_grupo"),
  nivel_x_area    = c("nivel_educativo", "area_titulo_campo_amplio"),
  nivel_x_lectura = c("nivel_educativo", "sabe_leer_escribir"),
  departamento_zona = c("departamento", "zona"))

num_vars <- c("edad")
x_ing <- c("edad", "sexo", "estado_civil", "sabe_leer_escribir", "asiste_institucion_educ",
           "nivel_educativo", "area_titulo_campo_amplio", "departamento", "zona",
           "sector_economico_seccion", "oficio_gran_grupo", "anio")
x_emp <- c("edad", "estado_civil", "nivel_educativo", "area_titulo_campo_amplio", "departamento",
           "zona", "sector_economico_seccion", "oficio_gran_grupo", "anio")
cat_ing <- setdiff(x_ing, num_vars); cat_emp <- setdiff(x_emp, num_vars)
x_form   <- setdiff(x_ing, "anio")            # preguntas del formulario (cubre las de formalidad)
cat_form <- setdiff(x_form, num_vars)
stopifnot(all(setdiff(x_emp, "anio") %in% x_form))
y_ing <- "log_ingreso_laboral_real"; y_emp <- "empleo_formal_pleno"

params_ing <- list(objective = "regression", metric = "l2", learning_rate = 0.05,
                   num_leaves = 255, min_data_in_leaf = 50, feature_fraction = 0.8,
                   bagging_fraction = 0.8, bagging_freq = 1, lambda_l2 = 1,
                   num_threads = N_HILOS, seed = 123, verbose = -1, feature_pre_filter = FALSE)
params_emp <- list(objective = "binary", metric = "auc", learning_rate = 0.05,
                   num_leaves = 63, min_data_in_leaf = 50, feature_fraction = 0.8,
                   bagging_fraction = 0.8, bagging_freq = 1, lambda_l2 = 1,
                   num_threads = N_HILOS, seed = 123, verbose = -1, feature_pre_filter = FALSE)

cv_tab <- read_csv(file.path(dir_cv, "cv_rondas_lgbm.csv"), show_col_types = FALSE)
rondas_emp <- cv_tab$rondas[cv_tab$variante == "sin_como"]
stopifnot(length(rondas_emp) == 1, rondas_emp > 0)

cat("lightgbm", as.character(packageVersion("lightgbm")), "| jsonlite", as.character(packageVersion("jsonlite")),
    "| hilos:", N_HILOS, "| rondas formalidad (CV sin_como):", rondas_emp, "\n")

## 1. Datos ---------------------------------------------------------------------
cols <- unique(c("ingreso_laboral_real", y_ing, "ingreso_imputado", y_emp, x_ing, x_emp))
df <- read_csv(ruta_csv, col_select = all_of(cols), show_col_types = FALSE)
df <- df %>% mutate(across(where(is.character), factor), anio = factor(anio)) %>%
  rename(real = ingreso_laboral_real)
df <- as.data.frame(df)
stopifnot(nrow(df) == 541539, !anyNA(df), all(df$real > 0), all(df$ingreso_imputado %in% 0:1),
          sum(df[[y_emp]]) == 290721)                 # etiqueta v4

cat_all <- union(cat_ing, cat_emp)
reglas_niveles <- lapply(df[, cat_all], levels)
stopifnot(ANIO_REF %in% reglas_niveles$anio,
          all(NIVELES_POSGRADO %in% reglas_niveles$nivel_educativo),
          all(DEPTOS_GRAN_CIUDAD %in% reglas_niveles$departamento))

X_ing <- data.matrix(df[, x_ing]); rownames(X_ing) <- NULL
X_emp <- data.matrix(df[, x_emp]); rownames(X_emp) <- NULL

grupo_de <- function(d) ifelse(
  d$nivel_educativo %in% NIVELES_POSGRADO,
  ifelse(d$departamento %in% DEPTOS_GRAN_CIUDAD, "Posgrado gran ciudad", "Posgrado resto"),
  "Sin posgrado")
grupo_all <- grupo_de(df)
GRUPOS <- c("Posgrado gran ciudad", "Posgrado resto", "Sin posgrado")
banda_all <- banda_de(df$edad)
cat(sprintf("Filas: %d | imputadas: %d | formal pleno: %d\n", nrow(df), sum(df$ingreso_imputado), sum(df[[y_emp]])))

## 2. Ingreso: rondas por CV y residuos OOF (train 70% observado) -------------------------
cat("\n== Ingreso: CV 5 folds en el train 70% observado ==\n")
t0 <- Sys.time()
set.seed(123)
idx_a  <- sample(seq_len(nrow(df)), size = 0.7 * nrow(df))
idx_tr <- idx_a[df$ingreso_imputado[idx_a] == 0]
n_tr <- length(idx_tr)
set.seed(2026)
fold_id <- sample(rep_len(seq_len(5), n_tr))
folds   <- unname(split(seq_len(n_tr), fold_id))

X_tr <- X_ing[idx_tr, ]; y_tr <- df[[y_ing]][idx_tr]
d_tr <- lgb.Dataset(data = X_tr, label = y_tr, categorical_feature = cat_ing,
                    free_raw_data = FALSE, params = list(feature_pre_filter = FALSE))
cv <- lgb.cv(params = params_ing, data = d_tr, nrounds = MAX_RONDAS, folds = folds,
             early_stopping_rounds = PARADA_TEMP, verbose = -1L, eval_freq = 1000L)
rondas_ing <- cv$best_iter
oof <- rep(NA_real_, n_tr)
for (k in seq_along(folds))
  oof[folds[[k]]] <- as.numeric(predict(cv$boosters[[k]]$booster, X_tr[folds[[k]], , drop = FALSE],
                                        num_iteration = rondas_ing))
stopifnot(!anyNA(oof))
rm(cv, d_tr, X_tr); invisible(gc(verbose = FALSE))
min_oof <- as.numeric(difftime(Sys.time(), t0, units = "mins"))

r_oof <- y_tr - oof
g_tr  <- grupo_all[idx_tr]; b_tr <- banda_all[idx_tr]
r2_oof <- cor(oof, y_tr)^2
cat(sprintf("Rondas ingreso (CV) = %d | R2 OOF = %.4f | %.1f min\n", rondas_ing, r2_oof, min_oof))

q_guardado <- data.frame(grupo = g_tr, r = r_oof) %>% group_by(grupo) %>%
  summarise(q10 = unname(quantile(r, 0.10)), q90 = unname(quantile(r, 0.90)), .groups = "drop") %>%
  as.data.frame()
celdas <- data.frame(grupo = g_tr, banda = as.character(b_tr), r = r_oof) %>%
  group_by(grupo, banda) %>%
  summarise(n = n(), q10 = unname(quantile(r, 0.10)), q90 = unname(quantile(r, 0.90)), .groups = "drop") %>%
  as.data.frame()
# tabla completa grupo x banda: celdas con n < MIN_CELDA o ausentes usan el cuantil del grupo
q_tab <- expand.grid(grupo = GRUPOS, banda = BANDAS_ETIQ, stringsAsFactors = FALSE)
k <- match(paste(q_tab$grupo, q_tab$banda), paste(celdas$grupo, celdas$banda))
q_tab$n <- ifelse(is.na(k), 0L, celdas$n[k])
q_tab$q10 <- celdas$q10[k]; q_tab$q90 <- celdas$q90[k]
usa_grupo <- is.na(k) | q_tab$n < MIN_CELDA
q_tab$q10[usa_grupo] <- q_guardado$q10[match(q_tab$grupo[usa_grupo], q_guardado$grupo)]
q_tab$q90[usa_grupo] <- q_guardado$q90[match(q_tab$grupo[usa_grupo], q_guardado$grupo)]
q_tab$origen <- ifelse(usa_grupo, "grupo", "celda")
q_tab <- q_tab[order(match(q_tab$grupo, GRUPOS), match(q_tab$banda, BANDAS_ETIQ)), ]
rownames(q_tab) <- NULL
write_csv(q_tab, file.path(dir_out, "cuantiles_oof_grupo_banda.csv"))

smear <- data.frame(grupo = g_tr, r = r_oof) %>% group_by(grupo) %>%
  summarise(n = n(), smearing = mean(exp(r)), media_res = mean(r), q50_res = median(r), .groups = "drop") %>%
  as.data.frame()
S_global <- mean(exp(r_oof))

# Control del smearing sobre los residuos OOF: media real vs expm1 vs smearing (pesos dic 2025)
d_sm <- data.frame(grupo = g_tr, real = df$real[idx_tr], p = oof) %>%
  mutate(S = smear$smearing[match(grupo, smear$grupo)])
ctrl_smear <- bind_rows(d_sm, mutate(d_sm, grupo = "Global")) %>% group_by(grupo) %>%
  summarise(n = n(), media_real = mean(real), media_expm1 = mean(expm1(p)),
            media_smearing = mean(exp(p) * S - 1), mediana_real = median(real), mediana_expm1 = median(expm1(p)),
            .groups = "drop") %>%
  mutate(cociente_media_expm1 = media_expm1 / media_real, cociente_media_smearing = media_smearing / media_real,
         cociente_mediana = mediana_expm1 / mediana_real) %>%
  mutate(across(c(media_real, media_expm1, media_smearing, mediana_real, mediana_expm1), round),
         across(starts_with("cociente"), ~ round(.x, 4))) %>% as.data.frame()
rm(d_sm, oof, r_oof); invisible(gc(verbose = FALSE))

## 3. Modelos finales ---------------------------------------------------------------------
cat("\n== Ingreso final: ingresos observados de toda la base (", rondas_ing, "rondas ) ==\n")
t0 <- Sys.time()
idx_obs <- which(df$ingreso_imputado == 0)
d_full_ing <- lgb.Dataset(data = X_ing[idx_obs, ], label = df[[y_ing]][idx_obs], categorical_feature = cat_ing,
                          free_raw_data = FALSE, params = list(feature_pre_filter = FALSE))
m_ing <- lgb.train(params = params_ing, data = d_full_ing, nrounds = rondas_ing, verbose = -1L)
stopifnot(m_ing$current_iter() == rondas_ing)
min_ing <- as.numeric(difftime(Sys.time(), t0, units = "mins"))

cat("== Formalidad final: 100% de la base (", rondas_emp, "rondas ) ==\n")
t0 <- Sys.time()
d_full_emp <- lgb.Dataset(data = X_emp, label = df[[y_emp]], categorical_feature = cat_emp,
                          free_raw_data = FALSE, params = list(feature_pre_filter = FALSE))
m_emp <- lgb.train(params = params_emp, data = d_full_emp, nrounds = rondas_emp, verbose = -1L)
stopifnot(m_emp$current_iter() == rondas_emp)
min_emp <- as.numeric(difftime(Sys.time(), t0, units = "mins"))

lgb.save(m_ing, file.path(dir_out, "lgbm_ingreso_full.txt"))
lgb.save(m_emp, file.path(dir_out, "lgbm_formalidad_full.txt"))
mb_modelos <- file.size(file.path(dir_out, c("lgbm_ingreso_full.txt", "lgbm_formalidad_full.txt"))) / 1024^2

p_ing_full <- as.numeric(predict(m_ing, X_ing))
p_emp_full <- as.numeric(predict(m_emp, X_emp))
ctrl_full <- data.frame(
  modelo = c("Ingreso (observados)", "Formalidad"),
  ajuste_in_sample = c(sprintf("R2 log = %.4f", cor(p_ing_full[idx_obs], df[[y_ing]][idx_obs])^2),
                       sprintf("AUC = %.4f", as.numeric(auc(roc(df[[y_emp]], p_emp_full, quiet = TRUE))))),
  referencia_validacion = c("R2 log test 0.5871 (aleatoria)", "AUC test 0.8448 (aleatoria)"),
  media_pred = c(sprintf("mediana ingreso pred = %.0f", median(expm1(p_ing_full))),
                 sprintf("prob media = %.4f (obs %.4f)", mean(p_emp_full), mean(df[[y_emp]]))))
rm(d_full_ing, d_full_emp); invisible(gc(verbose = FALSE))

## 5. Límites de validación ----------------------------------------------------
cat("== Límites de validación ==\n")
EDAD_MIN <- min(df$edad); EDAD_MAX <- max(df$edad)
stopifnot(all(df$edad == round(df$edad)))

tab_edad_nivel <- df %>% count(nivel_educativo, edad, name = "n") %>% as.data.frame()
lim_nivel <- df %>% group_by(nivel_educativo) %>%
  summarise(n = n(), min = min(edad), p0_1 = unname(quantile(edad, 0.001)), p1 = unname(quantile(edad, 0.01)),
            p5 = unname(quantile(edad, 0.05)), p50 = unname(quantile(edad, 0.50)),
            p95 = unname(quantile(edad, 0.95)), p99 = unname(quantile(edad, 0.99)), max = max(edad),
            .groups = "drop") %>%
  mutate(across(c(p0_1, p1, p5, p50, p95, p99), ~ round(.x, 6))) %>%   # redondeo: R y Python comparan el mismo número
  as.data.frame()
piso <- tab_edad_nivel %>% filter(n >= N_BLOQUEO) %>% group_by(nivel_educativo) %>%
  summarise(edad_min_plausible = min(edad), .groups = "drop")
lim_nivel <- left_join(lim_nivel, piso, by = "nivel_educativo") %>%
  mutate(edad_min_plausible = coalesce(edad_min_plausible, min))   # nivel sin celdas >= N_BLOQUEO: usa el mínimo

tabs_pares <- lapply(PARES, function(p) df %>% count(.data[[p[1]]], .data[[p[2]]], name = "n") %>% as.data.frame())
conteo_niveles <- lapply(df[, cat_form], function(f) table(f))

buscar_n <- function(tab, a, b, va, vb) {
  n <- tab$n[match(paste(va, vb, sep = "\r"), paste(tab[[a]], tab[[b]], sep = "\r"))]
  ifelse(is.na(n), 0L, n)
}

# Departamentos donde la GEIH solo cubre la capital (sin observaciones en zona Resto) -> regla A6
deptos_solo_cap <- df %>% group_by(departamento) %>%
  summarise(n_resto = sum(zona == "Resto"), .groups = "drop") %>%
  filter(n_resto == 0) %>% pull(departamento) %>% as.character()
cat("Departamentos solo capital:", paste(deptos_solo_cap, collapse = ", "), "\n")

# Reglas (las MISMAS que simulador.py: E = bloquea, A = advierte). d = data.frame con el formulario.
evaluar_reglas <- function(d) {
  nv <- as.character(d$nivel_educativo); e <- d$edad
  ln <- lim_nivel[match(nv, as.character(lim_nivel$nivel_educativo)), ]
  err <- data.frame(E1_edad_rango = e < EDAD_MIN | e > EDAD_MAX,
                    E2_edad_min_nivel = e < ln$edad_min_plausible)
  adv <- data.frame(A2_edad_fuera_p1_p99 = e < ln$p1 | e > ln$p99)
  for (nm in names(PARES)) {
    p <- PARES[[nm]]
    n <- buscar_n(tabs_pares[[nm]], p[1], p[2], as.character(d[[p[1]]]), as.character(d[[p[2]]]))
    err[[paste0("E3_", nm)]] <- n < N_BLOQUEO
    adv[[paste0("A3_", nm)]] <- n >= N_BLOQUEO & n < N_RARO
  }
  adv$A6_solo_capital <- as.character(d$departamento) %in% deptos_solo_cap &
                         as.character(d$zona) == "Cabecera"
  for (v in cat_form) adv[[paste0("A5_", v)]] <- as.integer(conteo_niveles[[v]][as.character(d[[v]])]) < N_NIVEL_RARO
  list(err = err, adv = adv)
}
reglas_base <- evaluar_reglas(df)
n_err_base <- rowSums(reglas_base$err); n_adv_base <- rowSums(reglas_base$adv)
impacto <- data.frame(regla = c(names(reglas_base$err), names(reglas_base$adv)),
                      pct_filas_base = round(100 * c(colMeans(reglas_base$err), colMeans(reglas_base$adv)), 3),
                      n_filas = c(colSums(reglas_base$err), colSums(reglas_base$adv)))

## 6. Perfiles de prueba (filas reales sin bloqueo, anio = 2025) -----------------
set.seed(SEMILLA_PERFILES)
cand <- which(n_err_base == 0)
idx_perf <- unlist(lapply(names(N_PERFILES), function(g) {
  c_g <- cand[grupo_all[cand] == g]; c_g[sample.int(length(c_g), N_PERFILES[[g]])] }))
n_perf <- length(idx_perf)

perf <- df[idx_perf, x_form]
perf_txt <- perf %>% mutate(across(where(is.factor), as.character))
perf_txt$anio <- ANIO_REF

# Codificación texto -> código igual que en Python (posición en reglas_niveles)
codificar <- function(d, vars) {
  m <- sapply(vars, function(v) if (v %in% num_vars) as.numeric(d[[v]]) else as.numeric(match(as.character(d[[v]]), reglas_niveles[[v]])))
  matrix(m, nrow = nrow(d), dimnames = list(NULL, vars))
}
Xp_ing <- codificar(perf_txt, x_ing); Xp_emp <- codificar(perf_txt, x_emp)
stopifnot(!anyNA(Xp_ing), !anyNA(Xp_emp))
chk <- df[idx_perf, ]; chk$anio <- factor(ANIO_REF, levels = levels(df$anio))
stopifnot(all(unname(data.matrix(chk[, x_ing])) == unname(Xp_ing)),
          all(unname(data.matrix(chk[, x_emp])) == unname(Xp_emp)))   # misma codificación que data.matrix

g_perf  <- grupo_de(perf)
b_perf  <- banda_de(perf$edad)
q_perf  <- q_tab[match(paste(g_perf, b_perf), paste(q_tab$grupo, q_tab$banda)), ]
stopifnot(!anyNA(q_perf$q10))
S_perf  <- smear$smearing[match(g_perf, smear$grupo)]
pl      <- as.numeric(predict(m_ing, Xp_ing))
prob    <- as.numeric(predict(m_emp, Xp_emp))
shap_i  <- predict(m_ing, Xp_ing, type = "contrib"); colnames(shap_i) <- c(x_ing, "BASE")
shap_e  <- predict(m_emp, Xp_emp, type = "contrib"); colnames(shap_e) <- c(x_emp, "BASE")
stopifnot(max(abs(rowSums(shap_i) - pl)) < 1e-8,
          max(abs(1 / (1 + exp(-rowSums(shap_e))) - prob)) < 1e-8)

reglas_perf <- evaluar_reglas(perf)
ids <- sprintf("P%02d", seq_len(n_perf))
perfiles_out <- data.frame(id = ids, grupo = g_perf, banda_edad = as.character(b_perf), perf_txt[, x_form],
                           pred_log_R = pl,
                           ingreso_mediana_R = expm1(pl),
                           ingreso_p10_R = expm1(pl + q_perf$q10),
                           ingreso_p90_R = expm1(pl + q_perf$q90),
                           ingreso_media_R = exp(pl) * S_perf - 1,
                           prob_formal_R = prob,
                           n_errores_R = rowSums(reglas_perf$err),
                           n_advertencias_R = rowSums(reglas_perf$adv),
                           ingreso_real_referencia = df$real[idx_perf],
                           formal_real_referencia = df[[y_emp]][idx_perf],
                           anio_original = as.character(df$anio[idx_perf]),
                           check.names = FALSE)
write_csv(perfiles_out, file.path(dir_out, "perfiles_prueba_R.csv"))
write_csv(data.frame(id = ids, shap_i, check.names = FALSE), file.path(dir_out, "shap_perfiles_ingreso_R.csv"))
write_csv(data.frame(id = ids, shap_e, check.names = FALSE), file.path(dir_out, "shap_perfiles_formalidad_R.csv"))

## 7. JSON de configuración ------------------------------------------------------
lista_nombrada <- function(valores, nombres) setNames(as.list(valores), as.character(nombres))
conteos_anidados <- function(tab, a, b) {
  partes <- split(tab, as.character(tab[[a]]))
  lapply(partes, function(t) lista_nombrada(as.integer(t$n), as.character(t[[b]])))
}
por_nivel <- lapply(split(lim_nivel, as.character(lim_nivel$nivel_educativo)),
                    function(r) as.list(as.data.frame(r)[1, setdiff(names(r), "nivel_educativo")]))

cfg <- list(
  descripcion = paste("Configuración del simulador de la tesis (LightGBM ingreso + formalidad), versión v4 sin_como (28 nov 2026):",
                      "sin tipo_contrato, medio de consecución, lugar de trabajo ni minutos de desplazamiento.",
                      "Formalidad: etiqueta 'garantías del puesto' v4, 100% de la base. Ingreso: ingreso REAL en pesos de dic 2025 (IPC DANE),",
                      "entrenado con ingresos observados (sin imputados)."),
  version = "v4_sin_como",
  generado = format(Sys.time(), "%Y-%m-%d %H:%M:%S"),
  lightgbm_r = as.character(packageVersion("lightgbm")),
  n_filas_entrenamiento = nrow(df),
  anio_ref = ANIO_REF,
  codificacion = paste("Categóricas: código = posición 1-based del texto en 'niveles' (igual que data.matrix en R),",
                       "como número real. Numéricas tal cual. anio se fija en anio_ref."),
  variables_formulario = x_form,
  variables_numericas = num_vars,
  niveles = reglas_niveles,
  modelos = list(
    ingreso = list(
      archivo = "lgbm_ingreso_full.txt", x_vars = x_ing, cat_vars = cat_ing,
      nrounds = rondas_ing, num_leaves = params_ing$num_leaves,
      min_data_in_leaf = params_ing$min_data_in_leaf,
      target = "log1p(ingreso laboral REAL, pesos dic 2025) | sin_como. Mediana (puntual) = expm1(pred_log).",
      grupos = list(niveles_posgrado = NIVELES_POSGRADO, deptos_gran_ciudad = DEPTOS_GRAN_CIUDAD,
                    regla = "Posgrado + depto gran ciudad -> 'Posgrado gran ciudad'; posgrado en otro depto -> 'Posgrado resto'; resto -> 'Sin posgrado'"),
      intervalo = list(nivel = NIVEL_INTERVALO,
                       metodo = paste("p10 = expm1(pred_log + q10[grupo, banda_edad]); p90 = expm1(pred_log + q90[grupo, banda_edad]);",
                                      "cuantiles de residuos OOF (train 70%, solo observados); celdas con n < 200 usan el cuantil del grupo"),
                       bandas_edad = list(cortes_superiores = BANDAS_CORTES, etiquetas = BANDAS_ETIQ),
                       cuantiles_por_grupo = setNames(lapply(seq_len(nrow(q_guardado)), function(i)
                         list(q10 = q_guardado$q10[i], q90 = q_guardado$q90[i])), q_guardado$grupo),
                       cuantiles_por_grupo_banda = setNames(lapply(unique(q_tab$grupo), function(g) {
                         t <- q_tab[q_tab$grupo == g, ]
                         setNames(lapply(seq_len(nrow(t)), function(i) list(q10 = t$q10[i], q90 = t$q90[i], n = t$n[i])), t$banda)
                       }), unique(q_tab$grupo))),
      smearing = list(metodo = "Duan sobre residuos OOF en log1p: media = exp(pred_log) * S_grupo - 1",
                      global = S_global,
                      por_grupo = lista_nombrada(smear$smearing, smear$grupo))),
    formalidad = list(
      archivo = "lgbm_formalidad_full.txt", x_vars = x_emp, cat_vars = cat_emp,
      nrounds = rondas_emp, num_leaves = params_emp$num_leaves,
      min_data_in_leaf = params_emp$min_data_in_leaf,
      target = "empleo_formal_pleno v4 (garantías del puesto; pensionados evaluados solo en ARL, vacaciones, cesantías y caja) | sin_como. predict = probabilidad.",
      umbral = UMBRAL_FORMAL)),
  validacion = list(
    reglas = list(n_bloqueo = N_BLOQUEO, n_raro = N_RARO, n_nivel_raro = N_NIVEL_RARO,
                  descripcion = paste("E1 edad fuera de [min,max] | E2 edad < edad_min_plausible del nivel",
                                      "(primera edad con >= n_bloqueo casos) | E3 par con < n_bloqueo casos |",
                                      "-> BLOQUEAN.",
                                      "A2 edad fuera de [p1,p99] del nivel (edad_x_nivel se usa solo para E2) |",
                                      "A3 par con n_bloqueo <= n < n_raro |",
                                      "A5 categoría con < n_nivel_raro casos | A6 departamento solo-capital con zona Cabecera -> ADVIERTEN.")),
    edad = list(min = EDAD_MIN, max = EDAD_MAX, por_nivel = por_nivel),
    conteo_niveles = lapply(conteo_niveles, function(t) lista_nombrada(as.integer(t), names(t))),
    edad_x_nivel = list(var_a = "nivel_educativo", var_b = "edad",
                        conteos = conteos_anidados(tab_edad_nivel, "nivel_educativo", "edad")),
    pares = setNames(lapply(names(PARES), function(nm) list(
      var_a = PARES[[nm]][1], var_b = PARES[[nm]][2],
      conteos = conteos_anidados(tabs_pares[[nm]], PARES[[nm]][1], PARES[[nm]][2]))), names(PARES)))
)

ruta_json <- file.path(dir_out, "simulador_config.json")
txt_json <- toJSON(cfg, auto_unbox = TRUE, digits = NA, pretty = TRUE)
con <- file(ruta_json, open = "wb"); writeBin(charToRaw(enc2utf8(as.character(txt_json))), con); close(con)

# Relectura de control (codificación UTF-8 y valores)
cfg2 <- fromJSON(ruta_json, simplifyVector = FALSE)
stopifnot(identical(lapply(cfg2$niveles, unlist), reglas_niveles),
          isTRUE(all.equal(cfg2$modelos$ingreso$smearing$global, S_global, tolerance = 1e-12)),
          identical(unlist(cfg2$modelos$ingreso$x_vars), x_ing),
          identical(unlist(cfg2$modelos$formalidad$x_vars), x_emp))
kb_json <- file.size(ruta_json) / 1024


min_total <- as.numeric(difftime(Sys.time(), t_script, units = "mins"))

###############################################################################
## RESUMEN PARA PEGAR
###############################################################################
cat("\n\n==================== RESUMEN PARA PEGAR ====================\n")
cat("Exportar modelos simulador v4 sin_como | filas:", nrow(df), "| lightgbm", as.character(packageVersion("lightgbm")),
    "| hilos:", N_HILOS, "\n")
cat(sprintf("anio_ref = %s (código %d) | ingreso observados de entrenamiento: %d de %d\n",
            ANIO_REF, match(ANIO_REF, reglas_niveles$anio), length(idx_obs), nrow(df)))
cat(sprintf("Ingreso final: %d rondas, %d hojas | %.1f min | Formalidad final: %d rondas, %d hojas | %.1f min\n",
            rondas_ing, params_ing$num_leaves, min_ing, rondas_emp, params_emp$num_leaves, min_emp))
cat(sprintf("Archivos: lgbm_ingreso_full.txt %.1f MB | lgbm_formalidad_full.txt %.1f MB | simulador_config.json %.0f KB\n",
            mb_modelos[1], mb_modelos[2], kb_json))
cat("\n-- Controles de los modelos finales (in-sample = optimista, solo referencia) --\n")
print(ctrl_full, row.names = FALSE)
cat(sprintf("\n-- Ingreso OOF (train 70%% observado): R² OOF %.4f | %.1f min --\n", r2_oof, min_oof))
cat("\nCuantiles OOF por grupo (nivel grupo) y smearing:\n")
print(left_join(q_guardado, smear, by = "grupo") %>% mutate(across(where(is.double), ~ round(.x, 5))), row.names = FALSE)
cat(sprintf("Smearing global: %.5f\n", S_global))
cat("\nCuantiles por grupo x banda de edad (origen = celda propia o grupo si n < 200):\n")
print(q_tab %>% mutate(across(c(q10, q90), ~ round(.x, 4))), row.names = FALSE)
cat("\n-- Control smearing sobre OOF: media real vs expm1 vs smearing --\n")
print(ctrl_smear, row.names = FALSE)
cat("\n-- Validación: edad por nivel educativo --\n")
print(lim_nivel %>% mutate(across(c(p0_1, p1, p5, p50, p95, p99), ~ round(.x, 1))), row.names = FALSE)
cat(sprintf("Edad global [%g, %g]\n", EDAD_MIN, EDAD_MAX))
cat("\nImpacto de las reglas sobre la base real (% de filas):\n")
print(impacto, row.names = FALSE)
cat(sprintf("Filas con >= 1 bloqueo: %.3f%% | con >= 1 advertencia: %.2f%%\n",
            100 * mean(n_err_base > 0), 100 * mean(n_adv_base > 0)))
cat("\n-- Perfiles de prueba (anio = 2025) --\n")
print(perfiles_out %>%
        transmute(id, grupo, banda_edad, edad, nivel = substr(nivel_educativo, 1, 16),
                  oficio = substr(oficio_gran_grupo, 1, 22), depto = substr(departamento, 1, 12),
                  mediana = round(ingreso_mediana_R), p10 = round(ingreso_p10_R), p90 = round(ingreso_p90_R),
                  media = round(ingreso_media_R), prob_formal = round(prob_formal_R, 4), adv = n_advertencias_R),
      row.names = FALSE)
cat(sprintf("\nTiempo total: %.1f min (estimado 8-12)\n", min_total))
cat("============================================================\n")
