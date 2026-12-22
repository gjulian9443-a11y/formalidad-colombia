###############################################################################
# Modelo LightGBM Ingresos laborales.R
# Benchmark ML #4 — LightGBM vs OLS v4 para log_ingreso_laboral_total
#
# - Mismos datos y preparación que el OLS v4 (script Gamma, bloque final):
#   15 variables + anio, mismo fct_collapse de medio_consiguio_empleo,
#   categóricas a factor con niveles de la base completa.
# - Mismo split 70/30 (set.seed(123)). SIN edad² (los árboles capturan la curva).
# - Modelo puntual: objective "regression" (L2) sobre el log, categóricas nativas
#   (códigos de data.matrix con niveles de la base completa, como en empleabilidad).
# - Tuning: CV 5-fold DENTRO de train (folds fijos) con early stopping (l2).
#   RE_TUNEAR = FALSE salta la grilla y usa num_leaves = 127 / min_data_in_leaf = 50.
# - Intervalo 80%: dos modelos quantile (alpha 0.1 y 0.9) con los mismos
#   hiperparámetros de árbol; nº de rondas por CV con early stopping (pérdida quantile).
#   Además: predicción puntual + cuantiles de residuos out-of-fold por grupo
#   (el método v4b aplicado al LightGBM).
# - Controles en el mismo script: OLS v4 reajustado sobre el mismo train
#   (debe dar R² 0.6031, MAPE 35.70%) e intervalo v4b (cobertura 80.09%).
# - Métricas como el OLS: R² test = cor(pred_log, real_log)^2; MAPE, MAE, MedAE
#   en pesos con expm1(pred_log) contra ingreso_laboral_total.
# - Regla a priori: LightGBM reemplaza al OLS solo si MAPE <= 33.7% o R² >= 0.623.
#   Se reporta también la lectura relativa (OLS - 2 pp MAPE / OLS + 0.02 R²).
# - NO modifica ningún script existente. NO genera gráficos.
#   Tablas y modelos en Modelos R/resultados_lgbm_ingreso/
#
# Tiempo estimado (11 hilos): ~30-45 min con RE_TUNEAR = TRUE (6 combinaciones, ~18 min de grilla);
#   ~12-18 min con RE_TUNEAR = FALSE (usa 255/50, lo que ganó el tuning).
#   Tuning ~2-4 min por combinación | OLS v4 ~1 min | modelos quantile (CV + final)
#   ~4-7 min cada uno | importancia y SHAP ~2 min.
###############################################################################

library(readr); library(dplyr); library(forcats); library(lightgbm)

t_script <- Sys.time()
options(width = 200)   # tablas del resumen en una sola línea

## 0. Parámetros --------------------------------------------------------------
ruta_csv <- "./Base de Años 2023-2025/df_ocupados_carac_2023_2025.csv"
dir_out  <- "./Modelos R/resultados_lgbm_ingreso"
dir.create(dir_out, showWarnings = FALSE, recursive = TRUE)

RE_TUNEAR     <- FALSE   # tuning ya hecho (19 oct): grilla plana, L2 CV 0.16398-0.16408; ganó 255/50
N_HILOS       <- max(1, parallel::detectCores() - 1)
TASA_APREND   <- 0.05
MAX_RONDAS    <- 5000
PARADA_TEMP   <- 100
N_FOLDS       <- 5
GRID_HOJAS    <- c(63, 127, 255)
GRID_MIN_HOJA <- c(50, 200)
ALFAS         <- c(0.1, 0.9)
N_SUB_PERM    <- 50000
N_SUB_SHAP    <- 20000

UMBRAL_MAPE <- 33.7;  UMBRAL_R2 <- 0.623      # regla fija a priori
MARGEN_MAPE <- 2;     MARGEN_R2 <- 0.02       # lectura relativa
REF_OLS <- c(R2_test = 0.6031, MAPE = 35.70, MAE = 620767, MedAE = 312547)
REF_COB_V4B <- 80.09

cat("lightgbm", as.character(packageVersion("lightgbm")), "| hilos:", N_HILOS,
    "| re-tunear:", RE_TUNEAR, "\n")

## 1. Datos (idéntico al OLS v4) ----------------------------------------------
x15 <- c("edad", "sexo", "estado_civil", "sabe_leer_escribir", "asiste_institucion_educ",
         "nivel_educativo", "area_titulo_campo_amplio", "departamento", "zona",
         "tipo_contrato", "lugar_trabajo", "medio_consiguio_empleo",
         "sector_economico_seccion", "oficio_gran_grupo", "minutos_desplazamiento")
x_vars   <- c(x15, "anio")
num_vars <- c("edad", "minutos_desplazamiento")
cat_vars <- setdiff(x_vars, num_vars)
y_var    <- "log_ingreso_laboral_total"

df <- read_csv(ruta_csv, col_select = all_of(c("ingreso_laboral_total", y_var, x_vars)),
               show_col_types = FALSE)
df$medio_consiguio_empleo <- factor(df$medio_consiguio_empleo) %>%
  fct_collapse("No sabe" = c("No sabe", "No aplica")) %>%
  fct_collapse("Otro" = c("Otro medio", "No sabe"))
df <- df %>% mutate(across(where(is.character), factor), anio = factor(anio)) %>%
  rename(ingreso = ingreso_laboral_total)
df <- as.data.frame(df)
stopifnot(nrow(df) == 541539, !anyNA(df), all(df$ingreso > 0))
cat("Niveles medio_consiguio_empleo:", nlevels(df$medio_consiguio_empleo), "(esperado 6)\n")

X_all <- data.matrix(df[, x_vars])            # factores -> códigos enteros (niveles de la base completa)
reglas_niveles <- lapply(df[, cat_vars], levels)

## 2. Split idéntico -----------------------------------------------------------
set.seed(123)
indices_train <- sample(seq_len(nrow(df)), size = 0.7 * nrow(df))
train <- df[indices_train, ]; test <- df[-indices_train, ]
X_tr <- X_all[indices_train, ]; X_te <- X_all[-indices_train, ]
y_tr <- train[[y_var]]
cat("Train:", nrow(train), "| Test:", nrow(test), "\n")   # esperado 379,077 | 162,462
real_log <- test[[y_var]]; real <- test$ingreso
n_tr <- nrow(train)

## 3. Funciones comunes --------------------------------------------------------
grupo_de <- function(d) ifelse(
  d$nivel_educativo %in% c("Especialización", "Maestría", "Doctorado"),
  ifelse(d$departamento %in% c("Bogotá D.C.", "Antioquia", "Valle del Cauca", "Atlántico"),
         "Posgrado gran ciudad", "Posgrado resto"),
  "Sin posgrado")
train$grupo <- grupo_de(train); test$grupo <- grupo_de(test)

metricas <- function(pred_log, real_log, real) {
  p <- expm1(pred_log)
  c(R2_test    = cor(pred_log, real_log)^2,   # definición del OLS v4 (decide la regla)
    R2_sse_log = 1 - sum((real_log - pred_log)^2) / sum((real_log - mean(real_log))^2),
    RMSE_log   = sqrt(mean((pred_log - real_log)^2)),
    MAPE       = mean(abs((p - real) / real)) * 100,
    MAE        = mean(abs(p - real)),
    MedAE      = median(abs(p - real)),
    RMSE       = sqrt(mean((p - real)^2)),
    Cociente_mediano = median(p / real))      # 1 = sin sesgo; < 1 subestima
}

q_por_grupo <- function(residuos, grupo) data.frame(grupo = grupo, r = residuos) %>%
  group_by(grupo) %>%
  summarise(q10 = unname(quantile(r, 0.10)), q90 = unname(quantile(r, 0.90)), .groups = "drop")

intervalo_grupo <- function(pred_log, grupo, qg) {
  q <- qg[match(grupo, qg$grupo), ]
  list(lo = expm1(pred_log + q$q10), hi = expm1(pred_log + q$q90))
}

# Interval score (Winkler) en escala log, alfa = 0.2: ancho + penalización por quedar fuera.
winkler <- function(lo, hi, y, a = 0.2) (hi - lo) + (2 / a) * pmax(lo - y, 0) + (2 / a) * pmax(y - hi, 0)

eval_intervalo <- function(metodo, lo, hi, real, grupo) {
  d <- data.frame(grupo = grupo, dentro = real >= lo & real <= hi, ancho = hi - lo,
                  score = winkler(log1p(lo), log1p(hi), log1p(real)))
  bind_rows(d, mutate(d, grupo = "Global")) %>%
    group_by(grupo) %>%
    summarise(n = n(), cobertura_80 = round(100 * mean(dentro), 2),
              ancho_mediano = round(median(ancho)), score_log = round(mean(score), 4),
              .groups = "drop") %>%
    mutate(metodo = metodo, .before = 1)
}

tramo_edad <- function(e) cut(e, c(14, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 100))

imp_permutacion <- function(pred_fun, d, real_log, real, vars) {
  p0 <- pred_fun(d)
  mse0 <- mean((p0 - real_log)^2); mape0 <- mean(abs((expm1(p0) - real) / real)) * 100
  out <- data.frame(variable = vars, aumento_mse_log = NA_real_, aumento_mape_pp = NA_real_)
  for (j in seq_along(vars)) {
    tmp <- d; set.seed(1000 + j); tmp[[vars[j]]] <- sample(tmp[[vars[j]]])
    p <- pred_fun(tmp)
    out$aumento_mse_log[j] <- mean((p - real_log)^2) - mse0
    out$aumento_mape_pp[j] <- mean(abs((expm1(p) - real) / real)) * 100 - mape0
  }
  out
}

nuevo_dataset <- function() lgb.Dataset(data = X_tr, label = y_tr, categorical_feature = cat_vars,
                                        free_raw_data = FALSE, params = list(feature_pre_filter = FALSE))

# Predicciones out-of-fold (cada fila de train predicha por el modelo que no la vio)
pred_oof <- function(cv, folds) {
  oof <- rep(NA_real_, n_tr)
  for (k in seq_along(folds))
    oof[folds[[k]]] <- predict(cv$boosters[[k]]$booster, X_tr[folds[[k]], , drop = FALSE],
                               num_iteration = cv$best_iter)
  stopifnot(!anyNA(oof))
  oof
}

## 4. OLS v4 reajustado sobre el MISMO train (control) --------------------------
cat("\n== OLS v4 sobre train (control) ==\n")
f_v4 <- as.formula(paste(y_var, "~ edad + I(edad^2) + sexo + estado_civil + sabe_leer_escribir +",
  "asiste_institucion_educ + nivel_educativo + area_titulo_campo_amplio +",
  "departamento + zona + tipo_contrato + lugar_trabajo + medio_consiguio_empleo +",
  "sector_economico_seccion + oficio_gran_grupo + minutos_desplazamiento + anio"))
m_ols <- lm(f_v4, data = train, model = FALSE)
p_ols <- as.numeric(predict(m_ols, newdata = test))
met_ols <- metricas(p_ols, real_log, real)
cat(sprintf("OLS v4 reajustado: R² %.4f (ref 0.6031) | MAPE %.2f%% (ref 35.70) | MAE %s | MedAE %s\n",
            met_ols["R2_test"], met_ols["MAPE"], format(round(met_ols["MAE"]), big.mark = ","),
            format(round(met_ols["MedAE"]), big.mark = ",")))
if (abs(met_ols["R2_test"] - REF_OLS["R2_test"]) > 5e-4 || abs(met_ols["MAPE"] - REF_OLS["MAPE"]) > 0.01)
  warning("El OLS v4 NO reproduce R² 0.6031 / MAPE 35.70: revisar datos o split antes de comparar.")

q_v4b  <- q_por_grupo(residuals(m_ols), train$grupo)
iv_v4b <- intervalo_grupo(p_ols, test$grupo, q_v4b)
q_glob <- quantile(residuals(m_ols), c(0.10, 0.90))
m_ols$residuals <- NULL; m_ols$fitted.values <- NULL; m_ols$effects <- NULL   # se guarda para la permutación
invisible(gc(verbose = FALSE))

## 5. Folds fijos dentro de train (los mismos para todos los CV) ----------------
set.seed(2026)
fold_id <- sample(rep_len(seq_len(N_FOLDS), n_tr))
folds   <- unname(split(seq_len(n_tr), fold_id))

## 6. Tuning del modelo puntual (regression L2) --------------------------------
params_base <- list(objective = "regression", metric = "l2", learning_rate = TASA_APREND,
                    feature_fraction = 0.8, bagging_fraction = 0.8, bagging_freq = 1,
                    lambda_l2 = 1, num_threads = N_HILOS, seed = 123, verbose = -1,
                    feature_pre_filter = FALSE)

grid <- if (RE_TUNEAR) expand.grid(num_leaves = GRID_HOJAS, min_data_in_leaf = GRID_MIN_HOJA) else
  data.frame(num_leaves = 255, min_data_in_leaf = 50)   # elegido en el tuning completo (L2 CV 0.16398, 296 rondas)
grid$l2_cv <- NA_real_; grid$rmse_cv <- NA_real_; grid$mejor_ronda <- NA_integer_; grid$segundos <- NA_real_

cat("\n== CV:", nrow(grid), "combinación(es) x", N_FOLDS, "folds (regression L2) ==\n")
cv_mejor <- NULL; l2_mejor <- Inf
for (i in seq_len(nrow(grid))) {
  t0 <- Sys.time()
  p_i <- modifyList(params_base, list(num_leaves = grid$num_leaves[i],
                                      min_data_in_leaf = grid$min_data_in_leaf[i]))
  cv <- lgb.cv(params = p_i, data = nuevo_dataset(), nrounds = MAX_RONDAS, folds = folds,
               early_stopping_rounds = PARADA_TEMP, verbose = -1L, eval_freq = 1000L)
  grid$l2_cv[i]       <- cv$best_score
  grid$rmse_cv[i]     <- sqrt(cv$best_score)
  grid$mejor_ronda[i] <- cv$best_iter
  grid$segundos[i]    <- as.numeric(difftime(Sys.time(), t0, units = "secs"))
  cat(sprintf("  [%d/%d] hojas=%3d min_hoja=%3d | L2 CV=%.5f | RMSE CV=%.4f | rondas=%4d | %.0f s\n",
              i, nrow(grid), grid$num_leaves[i], grid$min_data_in_leaf[i],
              grid$l2_cv[i], grid$rmse_cv[i], grid$mejor_ronda[i], grid$segundos[i]))
  if (cv$best_score < l2_mejor) { l2_mejor <- cv$best_score; cv_mejor <- cv }
  rm(cv); invisible(gc(verbose = FALSE))
}
grid <- grid[order(grid$l2_cv), ]
write_csv(grid, file.path(dir_out, if (RE_TUNEAR) "tuning_cv_lgbm_ingreso.csv" else "cv_combinacion_fija_lgbm_ingreso.csv"))
mejor <- grid[1, ]
stopifnot(cv_mejor$best_iter == mejor$mejor_ronda)

# Residuos out-of-fold -> cuantiles por grupo (método v4b aplicado al LightGBM)
oof_pt <- pred_oof(cv_mejor, folds)
r2_oof <- cor(oof_pt, y_tr)^2
q_lgb_grupo <- q_por_grupo(y_tr - oof_pt, train$grupo)
rm(cv_mejor); invisible(gc(verbose = FALSE))

## 7. Modelo puntual final -----------------------------------------------------
cat("\n== LightGBM final (regression) ==\n")
params_final <- modifyList(params_base, list(num_leaves = mejor$num_leaves,
                                             min_data_in_leaf = mejor$min_data_in_leaf))
if (exists("m_lgb")) rm(m_lgb)
t0 <- Sys.time()
m_lgb <- lgb.train(params = params_final, data = nuevo_dataset(), nrounds = mejor$mejor_ronda, verbose = -1L)
stopifnot(exists("m_lgb"), m_lgb$current_iter() == mejor$mejor_ronda)
min_lgb <- as.numeric(difftime(Sys.time(), t0, units = "mins"))

## 8. Modelos quantile (p10 y p90) --------------------------------------------
m_q <- list(); info_q <- data.frame(); oof_q <- list()
for (a in ALFAS) {
  nm <- sprintf("q%02d", round(100 * a))
  cat(sprintf("\n== LightGBM quantile alpha = %.1f (CV + final) ==\n", a))
  p_q <- modifyList(params_final, list(objective = "quantile", alpha = a, metric = "quantile"))
  t0 <- Sys.time()
  cvq <- lgb.cv(params = p_q, data = nuevo_dataset(), nrounds = MAX_RONDAS, folds = folds,
                early_stopping_rounds = PARADA_TEMP, verbose = -1L, eval_freq = 1000L)
  oof_q[[nm]] <- pred_oof(cvq, folds)
  rondas_q <- cvq$best_iter; perdida_q <- cvq$best_score
  rm(cvq); invisible(gc(verbose = FALSE))
  if (exists("m_tmp")) rm(m_tmp)
  m_tmp <- lgb.train(params = p_q, data = nuevo_dataset(), nrounds = rondas_q, verbose = -1L)
  stopifnot(m_tmp$current_iter() == rondas_q)
  m_q[[nm]] <- m_tmp; rm(m_tmp)
  info_q <- rbind(info_q, data.frame(modelo = nm, alpha = a, rondas = rondas_q,
                                     perdida_quantile_cv = perdida_q,
                                     pct_oof_bajo_cuantil = round(100 * mean(y_tr <= oof_q[[nm]]), 2),
                                     minutos = round(as.numeric(difftime(Sys.time(), t0, units = "mins")), 2)))
  cat(sprintf("  rondas = %d | pérdida CV = %.5f | %% de train (OOF) por debajo = %.2f (objetivo %.0f)\n",
              rondas_q, perdida_q, tail(info_q$pct_oof_bajo_cuantil, 1), 100 * a))
}
cob_oof_q <- 100 * mean(y_tr >= pmin(oof_q$q10, oof_q$q90) & y_tr <= pmax(oof_q$q10, oof_q$q90))
write_csv(info_q, file.path(dir_out, "modelos_quantile_info.csv"))

## 9. Predicciones y métricas en test -------------------------------------------
p_lgb   <- predict(m_lgb, X_te)
q10_te  <- predict(m_q$q10, X_te); q90_te <- predict(m_q$q90, X_te)
pct_cruce   <- 100 * mean(q10_te > q90_te)                       # cuantiles cruzados
pct_fuera_p <- 100 * mean(p_lgb < pmin(q10_te, q90_te) | p_lgb > pmax(q10_te, q90_te))
lo_q <- pmin(q10_te, q90_te); hi_q <- pmax(q10_te, q90_te)

met_lgb <- metricas(p_lgb, real_log, real)
comp <- rbind(OLS_v4_referencia = c(REF_OLS[c("R2_test")], R2_sse_log = NA, RMSE_log = NA,
                                    REF_OLS["MAPE"], REF_OLS["MAE"], REF_OLS["MedAE"],
                                    RMSE = NA, Cociente_mediano = NA),
              OLS_v4_reajustado = met_ols,
              LightGBM          = met_lgb)
comp <- rbind(comp, Dif_LGBM_menos_OLS = comp["LightGBM", ] - comp["OLS_v4_reajustado", ])
tabla_comp <- data.frame(modelo = rownames(comp), round(comp, 4), row.names = NULL)
write_csv(tabla_comp, file.path(dir_out, "metricas_test_lgbm_vs_ols.csv"))

## 10. Intervalos del 80% ------------------------------------------------------
iv_lgb_grupo <- intervalo_grupo(p_lgb, test$grupo, q_lgb_grupo)
tab_iv <- bind_rows(
  eval_intervalo("OLS_v4b_cuantiles_por_grupo", iv_v4b$lo, iv_v4b$hi, real, test$grupo),
  eval_intervalo("OLS_v4_cuantil_global", expm1(p_ols + q_glob[1]), expm1(p_ols + q_glob[2]), real, test$grupo),
  eval_intervalo("LGBM_quantile_p10_p90", expm1(lo_q), expm1(hi_q), real, test$grupo),
  eval_intervalo("LGBM_puntual_+_cuantiles_OOF_por_grupo", iv_lgb_grupo$lo, iv_lgb_grupo$hi, real, test$grupo)
)
write_csv(tab_iv, file.path(dir_out, "intervalos_80_por_grupo.csv"))
cob_v4b <- tab_iv$cobertura_80[tab_iv$metodo == "OLS_v4b_cuantiles_por_grupo" & tab_iv$grupo == "Global"]
cat(sprintf("Cobertura global v4b reajustado: %.2f%% (ref %.2f)\n", cob_v4b, REF_COB_V4B))

## 11. Residuos por edad, sesgo por grupo y por decil de ingreso -----------------
res_edad <- data.frame(tramo = tramo_edad(test$edad), y = real_log, ols = p_ols, lgb = p_lgb) %>%
  group_by(tramo) %>%
  summarise(n = n(), res_log_ols = mean(y - ols), res_log_lgbm = mean(y - lgb),
            cociente_ols = median(expm1(ols) / expm1(y)), cociente_lgbm = median(expm1(lgb) / expm1(y)),
            .groups = "drop") %>%
  mutate(across(-c(tramo, n), ~ round(.x, 4)))
write_csv(res_edad, file.path(dir_out, "residuos_por_edad_test.csv"))

sesgo_grupo <- data.frame(grupo = test$grupo, real, ols = expm1(p_ols), lgb = expm1(p_lgb)) %>%
  group_by(grupo) %>%
  summarise(n = n(), cociente_ols = median(ols / real), cociente_lgbm = median(lgb / real),
            MAPE_ols = mean(abs(ols - real) / real) * 100, MAPE_lgbm = mean(abs(lgb - real) / real) * 100,
            MedAE_ols = median(abs(ols - real)), MedAE_lgbm = median(abs(lgb - real)), .groups = "drop") %>%
  mutate(across(-c(grupo, n), ~ round(.x, 4)))
write_csv(sesgo_grupo, file.path(dir_out, "cociente_pred_real_por_grupo.csv"))

sesgo_decil <- data.frame(real, ols = expm1(p_ols), lgb = expm1(p_lgb)) %>%
  mutate(decil_real = ntile(real, 10)) %>%
  group_by(decil_real) %>%
  summarise(n = n(), ingreso_min = min(real), ingreso_max = max(real),
            cociente_ols = median(ols / real), cociente_lgbm = median(lgb / real),
            MAPE_ols = mean(abs(ols - real) / real) * 100, MAPE_lgbm = mean(abs(lgb - real) / real) * 100,
            .groups = "drop") %>%
  mutate(across(starts_with(c("cociente", "MAPE")), ~ round(.x, 4)))
write_csv(sesgo_decil, file.path(dir_out, "cociente_pred_real_por_decil_ingreso.csv"))

## 12. Importancia: gain, permutación, SHAP ------------------------------------
imp_gain <- lgb.importance(m_lgb, percentage = TRUE) %>%
  transmute(variable = Feature, gain_pct = round(100 * Gain, 2)) %>% arrange(desc(gain_pct))
write_csv(imp_gain, file.path(dir_out, "importancia_gain_lgbm.csv"))

cat("\n== Importancia por permutación (", format(N_SUB_PERM, big.mark = ","), "filas de test) ==\n")
set.seed(321)
idx_p <- sample(nrow(test), N_SUB_PERM)
tp <- test[idx_p, ]
# unname(): sin nombres de fila, predict() de lightgbm 4.x no devuelve un vector con nombres
pred_lgb_fun <- function(d) as.numeric(predict(m_lgb, unname(data.matrix(d[, x_vars]))))   # mismos códigos que X_all
pred_ols_fun <- function(d) as.numeric(predict(m_ols, newdata = d))
stopifnot(isTRUE(all.equal(pred_lgb_fun(tp), p_lgb[idx_p])))           # control de codificación
perm_lgb <- imp_permutacion(pred_lgb_fun, tp, real_log[idx_p], real[idx_p], x_vars)
perm_ols <- imp_permutacion(pred_ols_fun, tp, real_log[idx_p], real[idx_p], x_vars)
imp_perm <- data.frame(variable = x_vars,
                       mse_lgbm = perm_lgb$aumento_mse_log, mse_ols = perm_ols$aumento_mse_log,
                       mape_pp_lgbm = perm_lgb$aumento_mape_pp, mape_pp_ols = perm_ols$aumento_mape_pp) %>%
  mutate(rank_lgbm = rank(-mse_lgbm), rank_ols = rank(-mse_ols),
         across(c(mse_lgbm, mse_ols), ~ round(.x, 5)), across(starts_with("mape"), ~ round(.x, 2))) %>%
  arrange(rank_lgbm)
write_csv(imp_perm, file.path(dir_out, "importancia_permutacion_lgbm_vs_ols.csv"))

set.seed(654)
idx_s <- sample(nrow(X_te), N_SUB_SHAP)
shap  <- predict(m_lgb, X_te[idx_s, ], type = "contrib")
shap  <- shap[, seq_along(x_vars), drop = FALSE]; colnames(shap) <- x_vars
imp_shap <- data.frame(variable = x_vars, shap_medio_abs = colMeans(abs(shap))) %>%
  mutate(shap_pct = round(100 * shap_medio_abs / sum(shap_medio_abs), 2),
         shap_medio_abs = round(shap_medio_abs, 4)) %>% arrange(desc(shap_medio_abs))
write_csv(imp_shap, file.path(dir_out, "importancia_shap_lgbm.csv"))

# SHAP en log: exp(shap) - 1 ~ efecto % sobre el ingreso respecto al promedio del modelo
shap_edad <- data.frame(tramo = tramo_edad(X_te[idx_s, "edad"]), shap = shap[, "edad"]) %>%
  group_by(tramo) %>%
  summarise(n = n(), shap_edad_medio = round(mean(shap), 4),
            efecto_pct = round(100 * (exp(mean(shap)) - 1), 1), .groups = "drop")
write_csv(shap_edad, file.path(dir_out, "shap_edad_por_tramo.csv"))

shap_educ <- data.frame(nivel = reglas_niveles$nivel_educativo[X_te[idx_s, "nivel_educativo"]],
                        shap = shap[, "nivel_educativo"]) %>%
  group_by(nivel) %>%
  summarise(n = n(), shap_medio = round(mean(shap), 4),
            efecto_pct = round(100 * (exp(mean(shap)) - 1), 1), .groups = "drop") %>%
  arrange(shap_medio)
write_csv(shap_educ, file.path(dir_out, "shap_nivel_educativo.csv"))

## 13. Guardar modelos ---------------------------------------------------------
lgb.save(m_lgb,     file.path(dir_out, "lgbm_ingreso.txt"))
lgb.save(m_q$q10,   file.path(dir_out, "lgbm_ingreso_q10.txt"))
lgb.save(m_q$q90,   file.path(dir_out, "lgbm_ingreso_q90.txt"))
saveRDS(list(reglas_niveles = reglas_niveles, x_vars = x_vars, cat_vars = cat_vars,
             params = params_final, nrounds = mejor$mejor_ronda, info_quantile = info_q,
             q_grupo_oof = q_lgb_grupo, grupo_de = grupo_de, anio_ref = "2025",
             target = "log_ingreso_laboral_total (log1p); volver a pesos con expm1"),
        file.path(dir_out, "lgbm_ingreso_metadatos.rds"))
mb_modelos <- sum(file.size(file.path(dir_out, c("lgbm_ingreso.txt", "lgbm_ingreso_q10.txt",
                                                 "lgbm_ingreso_q90.txt")))) / 1024^2

## 14. Decisión ----------------------------------------------------------------
decidir <- function(nombre, m, m_ols) {
  mape <- unname(m["MAPE"]); r2 <- unname(m["R2_test"])
  mape_o <- unname(m_ols["MAPE"]); r2_o <- unname(m_ols["R2_test"])
  fijo <- mape <= UMBRAL_MAPE || r2 >= UMBRAL_R2
  rel  <- mape <= mape_o - MARGEN_MAPE || r2 >= r2_o + MARGEN_R2
  c(sprintf("%s | FIJA:     MAPE %.2f%% (<= %.1f? %s) | R² %.4f (>= %.3f? %s) -> %s",
            nombre, mape, UMBRAL_MAPE, ifelse(mape <= UMBRAL_MAPE, "sí", "no"),
            r2, UMBRAL_R2, ifelse(r2 >= UMBRAL_R2, "sí", "no"), ifelse(fijo, "SUPERA", "NO supera")),
    sprintf("%s | RELATIVA: MAPE %.2f%% (<= %.2f? %s) | R² %.4f (>= %.4f? %s) -> %s",
            nombre, mape, mape_o - MARGEN_MAPE, ifelse(mape <= mape_o - MARGEN_MAPE, "sí", "no"),
            r2, r2_o + MARGEN_R2, ifelse(r2 >= r2_o + MARGEN_R2, "sí", "no"), ifelse(rel, "SUPERA", "NO supera")))
}
txt_dec <- decidir("LightGBM", met_lgb, met_ols)

min_total <- as.numeric(difftime(Sys.time(), t_script, units = "mins"))
write_csv(data.frame(etapa = c("tuning_cv_total", "lgbm_final", "quantile_total", "script_total"),
                     minutos = round(c(sum(grid$segundos) / 60, min_lgb, sum(info_q$minutos), min_total), 2)),
          file.path(dir_out, "tiempos.csv"))

###############################################################################
## RESUMEN PARA PEGAR
###############################################################################
cat("\n\n==================== RESUMEN PARA PEGAR ====================\n")
cat("LightGBM ingreso | Filas:", nrow(df), "| Train:", nrow(train), "| Test:", nrow(test), "\n")
cat("lightgbm", as.character(packageVersion("lightgbm")), "| hilos:", N_HILOS, "| re-tunear:", RE_TUNEAR,
    "| lr:", TASA_APREND, "| folds:", N_FOLDS, "\n")
cat("\n-- Tuning CV (L2 en log, media de folds de train) --\n"); print(grid, row.names = FALSE, digits = 5)
cat(sprintf("Elegido: num_leaves = %d | min_data_in_leaf = %d | rondas = %d | R² OOF train = %.4f\n",
            mejor$num_leaves, mejor$min_data_in_leaf, mejor$mejor_ronda, r2_oof))
cat(sprintf("LightGBM final: %.1f min | modelos (3 .txt): %.1f MB\n", min_lgb, mb_modelos))
cat("\n-- Modelos quantile --\n"); print(info_q, row.names = FALSE)
cat(sprintf("Cobertura OOF train p10-p90: %.2f%% | test: cuantiles cruzados %.2f%% | puntual fuera de [p10,p90] %.2f%%\n",
            cob_oof_q, pct_cruce, pct_fuera_p))
cat("\n-- Métricas en test (pesos con expm1) --\n"); print(tabla_comp, row.names = FALSE)
cat("\n-- Intervalo 80%: cobertura y ancho mediano por grupo --\n")
print(as.data.frame(tab_iv), row.names = FALSE)
cat("\n-- Cuantiles de residuos por grupo (log): v4b train | LightGBM OOF --\n")
print(as.data.frame(left_join(q_v4b, q_lgb_grupo, by = "grupo", suffix = c("_v4b", "_lgbm"))), digits = 4)
cat("\n-- Residuo medio (log) y cociente pred/real por tramo de edad --\n")
print(as.data.frame(res_edad), row.names = FALSE)
cat("\n-- Cociente mediano pred/real por grupo --\n"); print(as.data.frame(sesgo_grupo), row.names = FALSE)
cat("\n-- Cociente mediano pred/real por decil de ingreso real --\n"); print(as.data.frame(sesgo_decil), row.names = FALSE)
cat("\n-- Importancia gain --\n"); print(as.data.frame(imp_gain), row.names = FALSE)
cat("\n-- Importancia por permutación (aumento MSE log / MAPE pp) --\n"); print(imp_perm, row.names = FALSE)
cat("\n-- SHAP medio |valor| (log) --\n"); print(imp_shap, row.names = FALSE)
cat("\n-- SHAP de edad por tramo --\n"); print(as.data.frame(shap_edad), row.names = FALSE)
cat("\n-- SHAP de nivel educativo --\n"); print(as.data.frame(shap_educ), row.names = FALSE)
cat(sprintf("\nTiempo total: %.1f min\n", min_total))
cat("\n>>> DECISIÓN (umbral fijo: MAPE <= 33.7% o R² >= 0.623)\n")
cat(paste0(" ", txt_dec, collapse = "\n"), "\n")
cat("============================================================\n")
