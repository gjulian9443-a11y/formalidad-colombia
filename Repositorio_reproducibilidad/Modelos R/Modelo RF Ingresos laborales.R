###############################################################################
# Modelo RF Ingresos laborales.R
# Benchmark ML #3 — Random Forest (ranger) vs OLS v4 para log_ingreso_laboral_total
#
# - Mismos datos y preparación que el OLS v4 (script Gamma, bloque final):
#   15 variables + anio, mismo fct_collapse de medio_consiguio_empleo,
#   categóricas a factor con niveles de la base completa.
# - Mismo split 70/30 (set.seed(123)). RF SIN edad² (los árboles capturan la curva).
# - Tuning de mtry y min.node.size por OOB sobre una submuestra de train.
# - RF final con quantreg = TRUE -> intervalo 80% nativo (p10 / p90).
# - Controles en el mismo script: OLS v4 reajustado sobre el mismo train
#   (debe dar R² 0.6031, MAPE 35.70%) e intervalo v4b (cobertura 80.09%).
# - Métricas como el OLS: R² test = cor(pred_log, real_log)^2; MAPE, MAE, MedAE
#   en pesos con expm1(pred_log) contra ingreso_laboral_total.
# - Regla a priori: el RF reemplaza al OLS solo si MAPE <= 33.7% o R² >= 0.623.
#   Se reporta también la lectura relativa (OLS - 2 pp MAPE / OLS + 0.02 R²).
# - NO modifica ningún script existente. NO genera gráficos.
#   Tablas en Modelos R/resultados_rf_ingreso/
#
# Tiempo estimado (PC con 8-12 hilos): ~20-30 min.
#   Tuning ~6-10 min | OLS v4 ~1 min | RF final + quantreg ~6-12 min
#   | predicción de cuantiles ~1 min | permutación ~3-4 min.
#   El script imprime una estimación del RF final antes de ajustarlo.
# RAM: el paso quantreg crea temporalmente una matriz de nodos terminales
#   de train (~0.5-1 GB). Si la máquina se queda corta, subir GRID_NODO.
###############################################################################

# install.packages("ranger")   # descomentar si falta
library(readr); library(dplyr); library(forcats); library(ranger)

t_script <- Sys.time()
options(width = 200)   # tablas del resumen en una sola línea

## 0. Parámetros --------------------------------------------------------------
ruta_csv <- "./Base de Años 2023-2025/df_ocupados_carac_2023_2025.csv"
dir_out  <- "./Modelos R/resultados_rf_ingreso"
dir.create(dir_out, showWarnings = FALSE, recursive = TRUE)

N_HILOS        <- max(1, parallel::detectCores() - 1)
N_SUB_TUNING   <- 100000
ARBOLES_TUNING <- 150
ARBOLES_FINAL  <- 300
FRACCION_MUEST <- 0.5          # 50% sin reemplazo por árbol (OOB disponible)
GRID_MTRY      <- c(3, 4, 6, 8, 11)   # p = 16 -> default ranger floor(sqrt(16)) = 4
GRID_NODO      <- c(10, 25, 50, 100)
LIMITE_GB_RF   <- 2            # si el RF final se estima más pesado, se sube min.node.size
GUARDAR_MAX_MB <- 150
N_SUB_PERM     <- 50000

UMBRAL_MAPE <- 33.7;  UMBRAL_R2 <- 0.623      # regla fija a priori
MARGEN_MAPE <- 2;     MARGEN_R2 <- 0.02       # lectura relativa
REF_OLS <- c(R2_test = 0.6031, MAPE = 35.70, MAE = 620767, MedAE = 312547)
REF_COB_V4B <- 80.09

cat("ranger", as.character(packageVersion("ranger")), "| hilos:", N_HILOS, "\n")

## 1. Datos (idéntico al OLS v4) ----------------------------------------------
x15 <- c("edad", "sexo", "estado_civil", "sabe_leer_escribir", "asiste_institucion_educ",
         "nivel_educativo", "area_titulo_campo_amplio", "departamento", "zona",
         "tipo_contrato", "lugar_trabajo", "medio_consiguio_empleo",
         "sector_economico_seccion", "oficio_gran_grupo", "minutos_desplazamiento")
x_vars <- c(x15, "anio")
y_var  <- "log_ingreso_laboral_total"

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

## 2. Split idéntico -----------------------------------------------------------
set.seed(123)
indices_train <- sample(seq_len(nrow(df)), size = 0.7 * nrow(df))
train <- df[indices_train, ]; test <- df[-indices_train, ]
cat("Train:", nrow(train), "| Test:", nrow(test), "\n")   # esperado 379,077 | 162,462
real_log <- test[[y_var]]; real <- test$ingreso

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

# Intervalo v4b: cuantiles de residuos de train por grupo
q_v4b <- q_por_grupo(residuals(m_ols), train$grupo)
iv_v4b <- intervalo_grupo(p_ols, test$grupo, q_v4b)
q_glob <- quantile(residuals(m_ols), c(0.10, 0.90))
m_ols$residuals <- NULL; m_ols$fitted.values <- NULL; m_ols$effects <- NULL   # se guarda para la permutación
invisible(gc(verbose = FALSE))

## 5. Tuning por OOB sobre submuestra de train ---------------------------------
set.seed(2026)
idx_sub <- sample(nrow(train), N_SUB_TUNING)
sub_tr  <- train[idx_sub, c(y_var, x_vars)]
ing_sub <- train$ingreso[idx_sub]

grid <- expand.grid(mtry = GRID_MTRY, min.node.size = GRID_NODO)
grid$mse_oob <- NA_real_; grid$r2_oob <- NA_real_; grid$mape_oob <- NA_real_
grid$segundos <- NA_real_; grid$mb_bosque <- NA_real_

cat("\n== Tuning:", nrow(grid), "combinaciones x", ARBOLES_TUNING, "árboles sobre",
    format(N_SUB_TUNING, big.mark = ","), "filas ==\n")
for (i in seq_len(nrow(grid))) {
  t0 <- Sys.time()
  fit <- ranger(dependent.variable.name = y_var, data = sub_tr,
                num.trees = ARBOLES_TUNING, mtry = grid$mtry[i],
                min.node.size = grid$min.node.size[i],
                respect.unordered.factors = "order",
                replace = FALSE, sample.fraction = FRACCION_MUEST,
                num.threads = N_HILOS, seed = 123, verbose = FALSE)
  p_oob <- fit$predictions; ok <- !is.na(p_oob)
  grid$mse_oob[i]   <- fit$prediction.error
  grid$r2_oob[i]    <- cor(p_oob[ok], sub_tr[[y_var]][ok])^2
  grid$mape_oob[i]  <- mean(abs((expm1(p_oob[ok]) - ing_sub[ok]) / ing_sub[ok])) * 100
  grid$segundos[i]  <- as.numeric(difftime(Sys.time(), t0, units = "secs"))
  grid$mb_bosque[i] <- as.numeric(object.size(fit)) / 1024^2
  cat(sprintf("  [%2d/%d] mtry=%2d nodo=%3d | MSE OOB=%.5f | R² OOB=%.4f | MAPE OOB=%.2f%% | %.0f s | %.0f MB\n",
              i, nrow(grid), grid$mtry[i], grid$min.node.size[i], grid$mse_oob[i],
              grid$r2_oob[i], grid$mape_oob[i], grid$segundos[i], grid$mb_bosque[i]))
  rm(fit); invisible(gc(verbose = FALSE))
}
grid <- grid[order(grid$mse_oob), ]          # criterio: pérdida del modelo (MSE en log)
write_csv(grid, file.path(dir_out, "tuning_oob_rf_ingreso.csv"))
mejor <- grid[1, ]

## 5b. Estimación de tiempo/tamaño del RF final con guardia de RAM ---------------
n_tr <- nrow(train)
f_filas <- (n_tr / N_SUB_TUNING) * log(n_tr) / log(N_SUB_TUNING)
f_arbol <- ARBOLES_FINAL / ARBOLES_TUNING
estimar <- function(fila) c(min = fila$segundos * f_filas * f_arbol / 60 * 1.3,   # +30% por quantreg
                            mb  = fila$mb_bosque * (n_tr / N_SUB_TUNING) * f_arbol)
est <- estimar(mejor)
while (est["mb"] > LIMITE_GB_RF * 1024 && mejor$min.node.size < max(GRID_NODO)) {
  nodo_sig <- min(GRID_NODO[GRID_NODO > mejor$min.node.size])
  cat(sprintf("!! RF final estimado en %.1f GB > %d GB: se sube min.node.size %d -> %d\n",
              est["mb"] / 1024, LIMITE_GB_RF, mejor$min.node.size, nodo_sig))
  mejor <- grid[grid$mtry == mejor$mtry & grid$min.node.size == nodo_sig, ]
  est <- estimar(mejor)
}
cat(sprintf("\nElegido: mtry = %d | min.node.size = %d (MSE OOB sub = %.5f)\n",
            mejor$mtry, mejor$min.node.size, mejor$mse_oob))
cat(sprintf(">> RF final: %d árboles sobre %s filas. Tiempo estimado ~%.0f min | ~%.0f MB en RAM\n",
            ARBOLES_FINAL, format(n_tr, big.mark = ","), est["min"], est["mb"]))

## 6. RF final con quantreg ----------------------------------------------------
cat("\n== Ajustando RF final (quantreg = TRUE) ==\n")
if (exists("rf_final")) rm(rf_final)
t0 <- Sys.time()
rf_final <- ranger(dependent.variable.name = y_var, data = train[, c(y_var, x_vars)],
                   num.trees = ARBOLES_FINAL, mtry = mejor$mtry,
                   min.node.size = mejor$min.node.size,
                   respect.unordered.factors = "order",
                   replace = FALSE, sample.fraction = FRACCION_MUEST,
                   quantreg = TRUE, importance = "impurity",
                   num.threads = N_HILOS, seed = 123, verbose = TRUE)
min_rf <- as.numeric(difftime(Sys.time(), t0, units = "mins"))
mb_rf  <- as.numeric(object.size(rf_final)) / 1024^2
stopifnot(exists("rf_final"), rf_final$num.trees == ARBOLES_FINAL)

# Residuos OOB de train -> cuantiles por grupo (método v4b aplicado al RF)
p_oob_tr <- rf_final$predictions; ok <- !is.na(p_oob_tr)
r2_oob_full <- cor(p_oob_tr[ok], train[[y_var]][ok])^2
q_rf_grupo <- q_por_grupo((train[[y_var]] - p_oob_tr)[ok], train$grupo[ok])
rf_final$predictions <- NULL; invisible(gc(verbose = FALSE))
cat(sprintf("RF final: %.1f min (estimado %.0f) | %.0f MB | MSE OOB = %.5f | R² OOB train = %.4f\n",
            min_rf, est["min"], mb_rf, rf_final$prediction.error, r2_oob_full))

## 7. Predicciones en test -----------------------------------------------------
t0 <- Sys.time()
p_rf <- predict(rf_final, data = test[, x_vars], type = "response",
                num.threads = N_HILOS)$predictions
q_rf <- predict(rf_final, data = test[, x_vars], type = "quantiles",
                quantiles = c(0.1, 0.5, 0.9), num.threads = N_HILOS)$predictions
cat(sprintf("Predicción test (media + cuantiles): %.1f min\n",
            as.numeric(difftime(Sys.time(), t0, units = "mins"))))
p_rf_q50 <- q_rf[, 2]

met_rf     <- metricas(p_rf, real_log, real)
met_rf_q50 <- metricas(p_rf_q50, real_log, real)

comp <- rbind(OLS_v4_referencia = c(REF_OLS[c("R2_test")], R2_sse_log = NA, RMSE_log = NA,
                                    REF_OLS["MAPE"], REF_OLS["MAE"], REF_OLS["MedAE"],
                                    RMSE = NA, Cociente_mediano = NA),
              OLS_v4_reajustado = met_ols,
              RF_media_log      = met_rf,          # predicción principal (fijada a priori)
              RF_mediana_quantreg_secundario = met_rf_q50)
comp <- rbind(comp, Dif_RF_menos_OLS = comp["RF_media_log", ] - comp["OLS_v4_reajustado", ])
tabla_comp <- data.frame(modelo = rownames(comp), round(comp, 4), row.names = NULL)
write_csv(tabla_comp, file.path(dir_out, "metricas_test_rf_vs_ols.csv"))

## 8. Intervalos del 80% -------------------------------------------------------
iv_rf_grupo <- intervalo_grupo(p_rf, test$grupo, q_rf_grupo)
tab_iv <- bind_rows(
  eval_intervalo("OLS_v4b_cuantiles_por_grupo", iv_v4b$lo, iv_v4b$hi, real, test$grupo),
  eval_intervalo("OLS_v4_cuantil_global", expm1(p_ols + q_glob[1]), expm1(p_ols + q_glob[2]), real, test$grupo),
  eval_intervalo("RF_quantreg_p10_p90", expm1(q_rf[, 1]), expm1(q_rf[, 3]), real, test$grupo),
  eval_intervalo("RF_media_+_cuantiles_OOB_por_grupo", iv_rf_grupo$lo, iv_rf_grupo$hi, real, test$grupo)
)
write_csv(tab_iv, file.path(dir_out, "intervalos_80_por_grupo.csv"))
cob_v4b <- tab_iv$cobertura_80[tab_iv$metodo == "OLS_v4b_cuantiles_por_grupo" & tab_iv$grupo == "Global"]
cat(sprintf("Cobertura global v4b reajustado: %.2f%% (ref %.2f)\n", cob_v4b, REF_COB_V4B))

## 9. Residuos por edad, sesgo por grupo y por decil de ingreso ------------------
res_edad <- data.frame(tramo = tramo_edad(test$edad), y = real_log, ols = p_ols, rf = p_rf) %>%
  group_by(tramo) %>%
  summarise(n = n(), res_log_ols = mean(y - ols), res_log_rf = mean(y - rf),
            cociente_ols = median(expm1(ols) / expm1(y)), cociente_rf = median(expm1(rf) / expm1(y)),
            .groups = "drop") %>%
  mutate(across(-c(tramo, n), ~ round(.x, 4)))
write_csv(res_edad, file.path(dir_out, "residuos_por_edad_test.csv"))

sesgo_grupo <- data.frame(grupo = test$grupo, real, ols = expm1(p_ols), rf = expm1(p_rf)) %>%
  group_by(grupo) %>%
  summarise(n = n(), cociente_ols = median(ols / real), cociente_rf = median(rf / real),
            MAPE_ols = mean(abs(ols - real) / real) * 100, MAPE_rf = mean(abs(rf - real) / real) * 100,
            MedAE_ols = median(abs(ols - real)), MedAE_rf = median(abs(rf - real)), .groups = "drop") %>%
  mutate(across(-c(grupo, n), ~ round(.x, 4)))
write_csv(sesgo_grupo, file.path(dir_out, "cociente_pred_real_por_grupo.csv"))

sesgo_decil <- data.frame(real, ols = expm1(p_ols), rf = expm1(p_rf)) %>%
  mutate(decil_real = ntile(real, 10)) %>%
  group_by(decil_real) %>%
  summarise(n = n(), ingreso_min = min(real), ingreso_max = max(real),
            cociente_ols = median(ols / real), cociente_rf = median(rf / real),
            MAPE_ols = mean(abs(ols - real) / real) * 100, MAPE_rf = mean(abs(rf - real) / real) * 100,
            .groups = "drop") %>%
  mutate(across(starts_with(c("cociente", "MAPE")), ~ round(.x, 4)))
write_csv(sesgo_decil, file.path(dir_out, "cociente_pred_real_por_decil_ingreso.csv"))

## 10. Importancia -------------------------------------------------------------
imp_imp <- data.frame(variable = names(rf_final$variable.importance),
                      impurity = as.numeric(rf_final$variable.importance)) %>%
  mutate(impurity_pct = round(100 * impurity / sum(impurity), 2)) %>% arrange(desc(impurity))
write_csv(imp_imp, file.path(dir_out, "importancia_impurity_rf.csv"))

cat("\n== Importancia por permutación (", format(N_SUB_PERM, big.mark = ","), "filas de test) ==\n")
set.seed(321)
idx_p <- sample(nrow(test), N_SUB_PERM)
tp <- test[idx_p, ]
pred_rf_fun  <- function(d) predict(rf_final, data = d[, x_vars], num.threads = N_HILOS)$predictions
pred_ols_fun <- function(d) as.numeric(predict(m_ols, newdata = d))
perm_rf  <- imp_permutacion(pred_rf_fun,  tp, real_log[idx_p], real[idx_p], x_vars)
perm_ols <- imp_permutacion(pred_ols_fun, tp, real_log[idx_p], real[idx_p], x_vars)
imp_perm <- data.frame(variable = x_vars,
                       mse_rf = perm_rf$aumento_mse_log, mse_ols = perm_ols$aumento_mse_log,
                       mape_pp_rf = perm_rf$aumento_mape_pp, mape_pp_ols = perm_ols$aumento_mape_pp) %>%
  mutate(rank_rf = rank(-mse_rf), rank_ols = rank(-mse_ols),
         across(c(mse_rf, mse_ols), ~ round(.x, 5)), across(starts_with("mape"), ~ round(.x, 2))) %>%
  arrange(rank_rf)
write_csv(imp_perm, file.path(dir_out, "importancia_permutacion_rf_vs_ols.csv"))

## 11. Guardar modelo (solo si pesa poco) ---------------------------------------
ruta_rds <- file.path(dir_out, "rf_ingreso_ranger.rds")
msg_rds <- if (mb_rf < GUARDAR_MAX_MB) {
  saveRDS(list(modelo = rf_final, q_grupo_oob = q_rf_grupo, grupo_de = grupo_de, anio_ref = "2025"), ruta_rds)
  sprintf("Modelo guardado (%.0f MB en disco): %s", file.size(ruta_rds) / 1024^2, basename(ruta_rds))
} else sprintf("Modelo NO guardado: %.0f MB en RAM > %d MB (re-ajustable con los hiperparámetros elegidos)",
               mb_rf, GUARDAR_MAX_MB)

## 12. Decisión ----------------------------------------------------------------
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
txt_dec <- c(decidir("RF media (principal)", met_rf, met_ols),
             decidir("RF mediana quantreg (secundario)", met_rf_q50, met_ols))

min_total <- as.numeric(difftime(Sys.time(), t_script, units = "mins"))
write_csv(data.frame(etapa = c("tuning_total", "rf_final", "script_total"),
                     minutos = round(c(sum(grid$segundos) / 60, min_rf, min_total), 2)),
          file.path(dir_out, "tiempos.csv"))

###############################################################################
## RESUMEN PARA PEGAR
###############################################################################
cat("\n\n==================== RESUMEN PARA PEGAR ====================\n")
cat("RF (ranger) ingreso | Filas:", nrow(df), "| Train:", nrow(train), "| Test:", nrow(test), "\n")
cat("ranger", as.character(packageVersion("ranger")), "| hilos:", N_HILOS, "| árboles:", ARBOLES_FINAL,
    "| sample.fraction:", FRACCION_MUEST, "sin reemplazo | quantreg = TRUE\n")
cat("\n-- Tuning OOB (", format(N_SUB_TUNING, big.mark = ","), "filas,", ARBOLES_TUNING, "árboles) top 6 --\n")
print(head(grid, 6), row.names = FALSE, digits = 4)
cat(sprintf("Elegido: mtry = %d | min.node.size = %d\n", mejor$mtry, mejor$min.node.size))
cat(sprintf("RF final: %.1f min | %.0f MB | MSE OOB = %.5f | R² OOB train = %.4f\n",
            min_rf, mb_rf, rf_final$prediction.error, r2_oob_full))
cat("\n-- Métricas en test (pesos con expm1) --\n"); print(tabla_comp, row.names = FALSE)
cat("\n-- Intervalo 80%: cobertura y ancho mediano por grupo --\n")
print(as.data.frame(tab_iv), row.names = FALSE)
cat("\n-- Cuantiles de residuos por grupo (log): v4b train | RF OOB --\n")
print(as.data.frame(left_join(q_v4b, q_rf_grupo, by = "grupo", suffix = c("_v4b", "_rf"))), digits = 4)
cat("\n-- Residuo medio (log) y cociente pred/real por tramo de edad --\n")
print(as.data.frame(res_edad), row.names = FALSE)
cat("\n-- Cociente mediano pred/real por grupo --\n"); print(as.data.frame(sesgo_grupo), row.names = FALSE)
cat("\n-- Cociente mediano pred/real por decil de ingreso real --\n"); print(as.data.frame(sesgo_decil), row.names = FALSE)
cat("\n-- Importancia impurity (RF) --\n"); print(imp_imp[, c("variable", "impurity_pct")], row.names = FALSE)
cat("\n-- Importancia por permutación (aumento MSE log / MAPE pp) --\n"); print(imp_perm, row.names = FALSE)
cat("\n", msg_rds, "\n", sep = "")
cat(sprintf("Tiempo total: %.1f min\n", min_total))
cat("\n>>> DECISIÓN (umbral fijo: MAPE <= 33.7% o R² >= 0.623)\n")
cat(paste0(" ", txt_dec, collapse = "\n"), "\n")
cat("============================================================\n")
