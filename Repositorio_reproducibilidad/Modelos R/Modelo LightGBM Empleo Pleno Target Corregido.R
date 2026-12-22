###############################################################################
# Modelo LightGBM Empleo Pleno Target Corregido.R
# Benchmark ML #2 repetido con el TARGET CORREGIDO de empleo_formal_pleno
# (cotiza_pension %in% c("Sí", "Ya es pensionado")). Requiere el CSV regenerado.
#
# - Mismos datos, mismo split 70/30 (set.seed(123)), mismas 13 variables + anio,
#   sin edad², mismos hiperparámetros base y misma grilla de tuning.
# - Tuning: CV estratificada 5-fold DENTRO de train con early stopping (AUC).
#   RE_TUNEAR = FALSE salta la grilla y usa num_leaves=127 / min_data_in_leaf=50
#   (lo elegido antes), con CV solo para fijar el nº de rondas (~3-4 min menos x combinación).
# - Controles en el mismo script:
#     * GLM v2 re-ajustado con el target corregido (mismo train).
#     * LightGBM ANTERIOR (lgbm_empleo.txt guardado) evaluado sobre el mismo test:
#       con etiquetas anteriores debe reproducir AUC 0.9176.
# - Umbral de cambio de modelo: se reportan DOS lecturas
#     (1) fija a priori:  AUC >= 0.915
#     (2) relativa:       AUC >= AUC GLM corregido + 0.010 (espíritu de la regla original)
# - NO modifica "Modelo LightGBM Empleo Pleno.R" ni resultados_lgbm_empleo/.
# - NO genera gráficos. Tablas y modelo en Modelos R/resultados_lgbm_empleo_tc/
#
# Tiempo estimado (11 hilos): ~20 min con RE_TUNEAR = TRUE; ~8 min con FALSE.
###############################################################################

library(readr); library(dplyr); library(forcats); library(lightgbm); library(pROC)

t_script <- Sys.time()

## 0. Parámetros --------------------------------------------------------------
ruta_csv  <- "./Base de Años 2023-2025/df_ocupados_carac_2023_2025.csv"
dir_out   <- "./Modelos R/resultados_lgbm_empleo_tc"
dir_ant   <- "./Modelos R/resultados_lgbm_empleo"   # modelo y tablas anteriores
dir.create(dir_out, showWarnings = FALSE, recursive = TRUE)

RE_TUNEAR     <- TRUE
N_HILOS       <- max(1, parallel::detectCores() - 1)
TASA_APREND   <- 0.05
MAX_RONDAS    <- 3000
PARADA_TEMP   <- 100
N_FOLDS       <- 5
GRID_HOJAS    <- c(31, 63, 127)
GRID_MIN_HOJA <- c(50, 200)
N_SUB_PERM    <- 50000
N_SUB_SHAP    <- 20000
UMBRAL_AUC    <- 0.915
MARGEN_REL    <- 0.010

N_FORMAL_ANTERIOR <- 287361
N_FORMAL_NUEVO    <- 291052

cat("lightgbm", as.character(packageVersion("lightgbm")), "| hilos:", N_HILOS,
    "| re-tunear:", RE_TUNEAR, "\n")

## 1. Datos -------------------------------------------------------------------
vars_emp <- c("empleo_formal_pleno", "cotiza_pension", "edad", "estado_civil",
              "asiste_institucion_educ", "nivel_educativo", "area_titulo_campo_amplio",
              "departamento", "zona", "tipo_contrato", "lugar_trabajo", "medio_consiguio_empleo",
              "sector_economico_seccion", "oficio_gran_grupo", "minutos_desplazamiento", "anio")
x_vars   <- c("edad", "estado_civil", "asiste_institucion_educ", "nivel_educativo",
              "area_titulo_campo_amplio", "departamento", "zona", "tipo_contrato",
              "lugar_trabajo", "medio_consiguio_empleo", "sector_economico_seccion",
              "oficio_gran_grupo", "minutos_desplazamiento", "anio")   # mismo orden que antes
num_vars <- c("edad", "minutos_desplazamiento")
cat_vars <- setdiff(x_vars, num_vars)

df_emp <- read_csv(ruta_csv, col_select = all_of(vars_emp), show_col_types = FALSE)
df_emp$formal_anterior <- as.integer(df_emp$empleo_formal_pleno == 1 &
                                       df_emp$cotiza_pension == "Sí")
df_emp$pensionado      <- df_emp$cotiza_pension == "Ya es pensionado"
n_nuevo <- sum(df_emp$empleo_formal_pleno); n_ant <- sum(df_emp$formal_anterior)
if (n_nuevo == n_ant) stop("El CSV todavía tiene el target ANTERIOR: corre primero limpieza_2023_2025.py corregido.")
stopifnot(n_ant == N_FORMAL_ANTERIOR, n_nuevo == N_FORMAL_NUEVO)

df_emp$medio_consiguio_empleo <- factor(df_emp$medio_consiguio_empleo) %>%
  fct_collapse("No sabe" = c("No sabe", "No aplica")) %>%
  fct_collapse("Otro" = c("Otro medio", "No sabe"))
df_emp <- df_emp %>% mutate(across(where(is.character), factor), anio = factor(anio))
df_emp <- as.data.frame(df_emp)
stopifnot(!anyNA(df_emp), nrow(df_emp) == 541539)

X_all <- data.matrix(df_emp[, x_vars])
reglas_niveles <- lapply(df_emp[, cat_vars], levels)

## 2. Split idéntico -----------------------------------------------------------
set.seed(123)
idx <- sample(seq_len(nrow(df_emp)), size = 0.7 * nrow(df_emp))
train_e <- df_emp[idx, ]; test_e <- df_emp[-idx, ]
X_tr <- X_all[idx, ];     X_te <- X_all[-idx, ]
y_tr  <- train_e$empleo_formal_pleno
y_nue <- test_e$empleo_formal_pleno; y_ant <- test_e$formal_anterior
cat("Train:", nrow(train_e), "| Test:", nrow(test_e), "\n")   # esperado 379,077 | 162,462

metricas <- function(y, p, umbral = 0.5) {
  pr <- as.integer(p >= umbral)
  VP <- sum(pr == 1 & y == 1); VN <- sum(pr == 0 & y == 0)
  FP <- sum(pr == 1 & y == 0); FN <- sum(pr == 0 & y == 1)
  sens <- VP / (VP + FN); prec <- VP / (VP + FP)
  c(AUC = as.numeric(auc(roc(y, p, quiet = TRUE))),
    Accuracy = (VP + VN) / length(y), Sensitivity = sens, Specificity = VN / (VN + FP),
    Precision = prec, F1 = 2 * prec * sens / (prec + sens),
    Brier = mean((p - y)^2), VN = VN, FP = FP, FN = FN, VP = VP)
}

## 3. LightGBM ANTERIOR (guardado) sobre el mismo test --------------------------
p_lgb_ant <- NULL
f_mod_ant <- file.path(dir_ant, "lgbm_empleo.txt")
f_met_ant <- file.path(dir_ant, "lgbm_empleo_metadatos.rds")
if (file.exists(f_mod_ant) && file.exists(f_met_ant)) {
  meta_ant <- readRDS(f_met_ant)
  if (identical(meta_ant$reglas_niveles, reglas_niveles) && identical(meta_ant$x_vars, x_vars)) {
    m_lgb_ant <- lgb.load(f_mod_ant)
    p_lgb_ant <- predict(m_lgb_ant, X_te)
    cat("LightGBM anterior cargado | AUC con etiquetas anteriores:",
        round(as.numeric(auc(roc(y_ant, p_lgb_ant, quiet = TRUE))), 4), "(debe dar 0.9176)\n")
  } else {
    warning("Niveles/variables distintos a los del modelo anterior: se omite la comparación con lgbm_empleo.txt")
  }
}

## 4. Tuning con el target corregido ------------------------------------------
dtrain <- lgb.Dataset(data = X_tr, label = y_tr, categorical_feature = cat_vars,
                      free_raw_data = FALSE, params = list(feature_pre_filter = FALSE))
params_base <- list(objective = "binary", metric = "auc", learning_rate = TASA_APREND,
                    feature_fraction = 0.8, bagging_fraction = 0.8, bagging_freq = 1,
                    lambda_l2 = 1, num_threads = N_HILOS, seed = 123, verbose = -1,
                    feature_pre_filter = FALSE)

grid <- if (RE_TUNEAR) expand.grid(num_leaves = GRID_HOJAS, min_data_in_leaf = GRID_MIN_HOJA) else
  data.frame(num_leaves = 127, min_data_in_leaf = 50)
grid$auc_cv <- NA_real_; grid$mejor_ronda <- NA_integer_; grid$segundos <- NA_real_

cat("\n== CV:", nrow(grid), "combinación(es) x", N_FOLDS, "folds ==\n")
for (i in seq_len(nrow(grid))) {
  t0 <- Sys.time()
  p_i <- modifyList(params_base, list(num_leaves = grid$num_leaves[i],
                                      min_data_in_leaf = grid$min_data_in_leaf[i]))
  cv <- lgb.cv(params = p_i, data = dtrain, nrounds = MAX_RONDAS, nfold = N_FOLDS,
               stratified = TRUE, early_stopping_rounds = PARADA_TEMP,
               verbose = -1L, eval_freq = 1000L)
  grid$auc_cv[i]      <- cv$best_score
  grid$mejor_ronda[i] <- cv$best_iter
  grid$segundos[i]    <- as.numeric(difftime(Sys.time(), t0, units = "secs"))
  cat(sprintf("  [%d/%d] hojas=%3d min_hoja=%3d | AUC CV=%.4f | rondas=%4d | %.0f s\n",
              i, nrow(grid), grid$num_leaves[i], grid$min_data_in_leaf[i],
              grid$auc_cv[i], grid$mejor_ronda[i], grid$segundos[i]))
  rm(cv); invisible(gc(verbose = FALSE))
}
grid <- grid[order(-grid$auc_cv), ]
write_csv(grid, file.path(dir_out, "tuning_cv_lgbm_tc.csv"))
mejor <- grid[1, ]

## 5. GLM v2 con target corregido (control, mismo train) -----------------------
cat("\n== GLM v2 con target corregido (control) ==\n")
f_glm_v2 <- empleo_formal_pleno ~ edad + I(edad^2) + estado_civil + asiste_institucion_educ +
  nivel_educativo + area_titulo_campo_amplio + departamento + zona + tipo_contrato +
  lugar_trabajo + medio_consiguio_empleo + sector_economico_seccion + oficio_gran_grupo +
  minutos_desplazamiento + anio
m_glm <- glm(f_glm_v2, family = binomial, data = train_e, model = FALSE, y = FALSE)
p_glm <- as.numeric(predict(m_glm, newdata = test_e, type = "response"))
met_glm <- metricas(y_nue, p_glm)

## 6. LightGBM final con target corregido --------------------------------------
cat("\n== LightGBM final (target corregido) ==\n")
params_final <- modifyList(params_base, list(num_leaves = mejor$num_leaves,
                                             min_data_in_leaf = mejor$min_data_in_leaf))
if (exists("m_lgb")) rm(m_lgb)
dtrain_final <- lgb.Dataset(data = X_tr, label = y_tr, categorical_feature = cat_vars,
                            free_raw_data = FALSE, params = list(feature_pre_filter = FALSE))
t0 <- Sys.time()
m_lgb <- lgb.train(params = params_final, data = dtrain_final, nrounds = mejor$mejor_ronda, verbose = -1L)
stopifnot(exists("m_lgb"), m_lgb$current_iter() == mejor$mejor_ronda)
min_lgb <- as.numeric(difftime(Sys.time(), t0, units = "mins"))

## 7. Métricas en test ---------------------------------------------------------
p_lgb   <- predict(m_lgb, X_te)
met_lgb <- metricas(y_nue, p_lgb)

filas <- list(GLM_v2_corregido = met_glm, LightGBM_corregido = met_lgb)
if (!is.null(p_lgb_ant)) {
  filas$LightGBM_anterior_etiq_anterior  <- metricas(y_ant, p_lgb_ant)
  filas$LightGBM_anterior_etiq_corregida <- metricas(y_nue, p_lgb_ant)
}
comp <- do.call(rbind, filas)
comp <- rbind(comp, Dif_LGBM_menos_GLM_corregidos = comp["LightGBM_corregido", ] - comp["GLM_v2_corregido", ])
tabla_comp <- data.frame(modelo = rownames(comp), round(comp, 4), row.names = NULL)
write_csv(tabla_comp, file.path(dir_out, "metricas_test_lgbm_vs_glm_tc.csv"))

roc_lgb <- roc(y_nue, p_lgb, quiet = TRUE)
roc_glm <- roc(y_nue, p_glm, quiet = TRUE)
dl      <- roc.test(roc_lgb, roc_glm, method = "delong", paired = TRUE)
ic_lgb  <- ci.auc(roc_lgb, method = "delong")
ic_glm  <- ci.auc(roc_glm, method = "delong")
dl_ant  <- if (!is.null(p_lgb_ant))
  roc.test(roc_lgb, roc(y_nue, p_lgb_ant, quiet = TRUE), method = "delong", paired = TRUE) else NULL

write_csv(data.frame(modelo = c("LightGBM_corregido", "GLM_v2_corregido"),
                     VN = c(met_lgb["VN"], met_glm["VN"]), FP = c(met_lgb["FP"], met_glm["FP"]),
                     FN = c(met_lgb["FN"], met_glm["FN"]), VP = c(met_lgb["VP"], met_glm["VP"])),
          file.path(dir_out, "matriz_confusion_test_tc.csv"))

## 8. Pensionados y residuos por edad ------------------------------------------
cambia <- test_e$pensionado & y_nue == 1
pens <- data.frame(
  modelo = c("GLM_v2_corregido", "LightGBM_corregido", if (!is.null(p_lgb_ant)) "LightGBM_anterior"),
  prob_media_pens_que_pasan_a_formal = c(mean(p_glm[cambia]), mean(p_lgb[cambia]),
                                         if (!is.null(p_lgb_ant)) mean(p_lgb_ant[cambia])),
  pct_clasificados_formal = 100 * c(mean(p_glm[cambia] >= 0.5), mean(p_lgb[cambia] >= 0.5),
                                    if (!is.null(p_lgb_ant)) mean(p_lgb_ant[cambia] >= 0.5))
) %>% mutate(across(where(is.double), ~ round(.x, 4)))
cat("\nPensionados que pasan a formal en test:", sum(cambia), "\n")
write_csv(pens, file.path(dir_out, "pensionados_test_tc.csv"))

res_edad <- data.frame(edad = test_e$edad, y = y_nue, p_glm, p_lgb) %>%
  mutate(tramo = cut(edad, c(14, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 100))) %>%
  group_by(tramo) %>%
  summarise(n = n(), obs_corregido = mean(y), res_glm = mean(y - p_glm), res_lgb = mean(y - p_lgb),
            .groups = "drop") %>%
  mutate(across(-c(tramo, n), ~ round(.x, 4)))
write_csv(res_edad, file.path(dir_out, "residuos_por_edad_test_tc.csv"))

## 9. Importancia de variables -------------------------------------------------
imp_gain <- lgb.importance(m_lgb, percentage = TRUE) %>%
  transmute(variable = Feature, gain_pct = round(100 * Gain, 2)) %>% arrange(desc(gain_pct))
write_csv(imp_gain, file.path(dir_out, "importancia_gain_lgbm_tc.csv"))

cat("\n== Importancia por permutación ==\n")
set.seed(321)
idx_p <- sample(nrow(test_e), N_SUB_PERM)
tp_df <- test_e[idx_p, ]; tp_X <- X_te[idx_p, ]; y_p <- y_nue[idx_p]
auc_de <- function(p) as.numeric(auc(roc(y_p, p, quiet = TRUE)))
auc0_lgb <- auc_de(predict(m_lgb, tp_X))
auc0_glm <- auc_de(as.numeric(predict(m_glm, newdata = tp_df, type = "response")))
imp_perm <- data.frame(variable = x_vars, caida_auc_lgbm = NA_real_, caida_auc_glm = NA_real_)
for (j in seq_along(x_vars)) {
  v <- x_vars[j]
  set.seed(1000 + j); perm <- sample(N_SUB_PERM)
  Xp <- tp_X; Xp[, v] <- Xp[perm, v]
  dp <- tp_df; dp[[v]] <- dp[[v]][perm]
  imp_perm$caida_auc_lgbm[j] <- auc0_lgb - auc_de(predict(m_lgb, Xp))
  imp_perm$caida_auc_glm[j]  <- auc0_glm - auc_de(as.numeric(predict(m_glm, newdata = dp, type = "response")))
}
imp_perm <- imp_perm %>%
  mutate(rank_lgbm = rank(-caida_auc_lgbm), rank_glm = rank(-caida_auc_glm),
         across(starts_with("caida"), ~ round(.x, 5))) %>% arrange(rank_lgbm)
write_csv(imp_perm, file.path(dir_out, "importancia_permutacion_lgbm_vs_glm_tc.csv"))

set.seed(654)
idx_s <- sample(nrow(X_te), N_SUB_SHAP)
shap  <- predict(m_lgb, X_te[idx_s, ], type = "contrib")
shap  <- shap[, seq_along(x_vars), drop = FALSE]; colnames(shap) <- x_vars
imp_shap <- data.frame(variable = x_vars, shap_medio_abs = colMeans(abs(shap))) %>%
  mutate(shap_pct = round(100 * shap_medio_abs / sum(shap_medio_abs), 2),
         shap_medio_abs = round(shap_medio_abs, 4)) %>% arrange(desc(shap_medio_abs))
write_csv(imp_shap, file.path(dir_out, "importancia_shap_lgbm_tc.csv"))

# SHAP de edad por tramo: corregido vs anterior (tabla guardada del benchmark anterior)
shap_edad <- data.frame(edad = X_te[idx_s, "edad"], shap = shap[, "edad"]) %>%
  mutate(tramo = cut(edad, c(14, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 100))) %>%
  group_by(tramo) %>% summarise(n = n(), shap_edad_corregido = round(mean(shap), 4), .groups = "drop")
f_shap_ant <- file.path(dir_ant, "shap_edad_por_tramo.csv")
if (file.exists(f_shap_ant)) {
  sa <- read_csv(f_shap_ant, show_col_types = FALSE)
  shap_edad$shap_edad_anterior <- sa$shap_edad_medio[match(as.character(shap_edad$tramo), sa$tramo)]
  shap_edad$diferencia <- round(shap_edad$shap_edad_corregido - shap_edad$shap_edad_anterior, 4)
}
write_csv(shap_edad, file.path(dir_out, "shap_edad_por_tramo_tc.csv"))

## 10. Guardar modelo ----------------------------------------------------------
ruta_modelo <- file.path(dir_out, "lgbm_empleo_tc.txt")
lgb.save(m_lgb, ruta_modelo)
saveRDS(list(reglas_niveles = reglas_niveles, x_vars = x_vars, cat_vars = cat_vars,
             params = params_final, nrounds = mejor$mejor_ronda,
             target = "empleo_formal_pleno corregido (pensionado cuenta como cotizante)"),
        file.path(dir_out, "lgbm_empleo_tc_metadatos.rds"))
mb_modelo <- file.size(ruta_modelo) / 1024^2

## 11. Decisión ----------------------------------------------------------------
auc_lgb <- unname(met_lgb["AUC"]); auc_glm <- unname(met_glm["AUC"])
umbral_rel <- auc_glm + MARGEN_REL
txt_fijo <- sprintf("Umbral fijo:     AUC %.4f %s %.3f -> %s", auc_lgb,
                    ifelse(auc_lgb >= UMBRAL_AUC, ">=", "<"), UMBRAL_AUC,
                    ifelse(auc_lgb >= UMBRAL_AUC, "SUPERA", "NO supera"))
txt_rel  <- sprintf("Umbral relativo: AUC %.4f %s %.4f (GLM corregido %.4f + %.3f) -> %s", auc_lgb,
                    ifelse(auc_lgb >= umbral_rel, ">=", "<"), umbral_rel, auc_glm, MARGEN_REL,
                    ifelse(auc_lgb >= umbral_rel, "SUPERA", "NO supera"))
txt_ic   <- sprintf("IC95%% inferior LightGBM %.4f %s 0.915", ic_lgb[1],
                    ifelse(ic_lgb[1] >= UMBRAL_AUC, ">=", "<"))
min_total <- as.numeric(difftime(Sys.time(), t_script, units = "mins"))
write_csv(data.frame(etapa = c("tuning_cv_total", "lgbm_final", "script_total"),
                     minutos = round(c(sum(grid$segundos) / 60, min_lgb, min_total), 2)),
          file.path(dir_out, "tiempos_tc.csv"))

###############################################################################
## RESUMEN PARA PEGAR
###############################################################################
cat("\n\n==================== RESUMEN PARA PEGAR ====================\n")
cat("LightGBM con target corregido (pensionado = cumple condición de pensión)\n")
cat("Filas:", nrow(df_emp), "| Train:", nrow(train_e), "| Test:", nrow(test_e),
    "| formal anterior:", n_ant, "| corregido:", n_nuevo, "\n")
cat("lightgbm", as.character(packageVersion("lightgbm")), "| hilos:", N_HILOS,
    "| re-tunear:", RE_TUNEAR, "\n")
cat("\n-- Tuning CV (AUC media en folds de train) --\n"); print(grid, row.names = FALSE, digits = 4)
cat(sprintf("Elegido: num_leaves = %d | min_data_in_leaf = %d | rondas = %d\n",
            mejor$num_leaves, mejor$min_data_in_leaf, mejor$mejor_ronda))
cat(sprintf("LightGBM final: %.1f min | modelo: %.1f MB\n", min_lgb, mb_modelo))
cat("\n-- Métricas en test (umbral 0.5) --\n"); print(tabla_comp, row.names = FALSE)
cat(sprintf("\nAUC IC95%% DeLong: LightGBM [%.4f, %.4f] | GLM [%.4f, %.4f]\n",
            ic_lgb[1], ic_lgb[3], ic_glm[1], ic_glm[3]))
cat(sprintf("DeLong LGBM vs GLM (corregidos): Z = %.2f | p = %.3g | dif AUC = %+.4f\n",
            dl$statistic, dl$p.value, auc_lgb - auc_glm))
if (!is.null(dl_ant)) cat(sprintf("DeLong LGBM corregido vs LGBM anterior (etiquetas corregidas): Z = %.2f | p = %.3g\n",
                                  dl_ant$statistic, dl_ant$p.value))
cat("\n-- Pensionados que pasan a formal (test) --\n"); print(pens, row.names = FALSE)
cat("\n-- Residuo medio (obs - pred) por tramo de edad, test --\n")
print(as.data.frame(res_edad), row.names = FALSE)
cat("\n-- Importancia gain --\n"); print(as.data.frame(imp_gain), row.names = FALSE)
cat("\n-- Importancia por permutación (caída de AUC) --\n"); print(imp_perm, row.names = FALSE)
cat("\n-- SHAP medio |valor| (log-odds) --\n"); print(imp_shap, row.names = FALSE)
cat("\n-- SHAP de edad por tramo: corregido vs anterior --\n")
print(as.data.frame(shap_edad), row.names = FALSE)
cat(sprintf("\nTiempo total: %.1f min\n", min_total))
cat("\n>>> DECISIÓN\n", txt_fijo, "\n", txt_rel, "\n", txt_ic, "\n")
cat("============================================================\n")
