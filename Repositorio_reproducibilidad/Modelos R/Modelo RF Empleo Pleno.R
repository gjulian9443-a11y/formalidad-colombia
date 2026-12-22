###############################################################################
# Modelo RF Empleo Pleno.R
# Benchmark ML #1 — Random Forest (ranger) vs GLM v2 para empleo_formal_pleno
#
# - Mismos datos, mismo split 70/30 (set.seed(123)), mismas 13 variables + anio.
#   Sin edad² (los árboles capturan la no linealidad solos).
# - Tuning de mtry y min.node.size por OOB sobre una submuestra de train;
#   modelo final sobre todo train.
# - Criterio FIJADO A PRIORI: RF reemplaza al GLM v2 solo si AUC test >= 0.915.
# - NO genera gráficos. Tablas en Modelos R/resultados_rf_empleo/
#
# Tiempo estimado total (PC Windows 4-8 núcleos): ~15-35 min.
#   Tuning ~5-10 min | GLM v2 de control ~1-2 min | RF final ~5-15 min
#   | importancia por permutación ~3-6 min. El script imprime una estimación
#   más precisa del RF final antes de ajustarlo (con base en el tuning).
###############################################################################

# install.packages(c("ranger", "pROC"))   # descomentar si falta alguno
library(readr); library(dplyr); library(forcats); library(ranger); library(pROC)

t_script <- Sys.time()

## 0. Parámetros --------------------------------------------------------------
ruta_csv <- "./Base de Años 2023-2025/df_ocupados_carac_2023_2025.csv"
dir_rf   <- "./Modelos R/resultados_rf_empleo"
dir.create(dir_rf, showWarnings = FALSE, recursive = TRUE)

N_HILOS        <- max(1, parallel::detectCores() - 1)  # deja 1 núcleo libre para Windows
N_SUB_TUNING   <- 100000   # filas de train usadas en el tuning OOB
ARBOLES_TUNING <- 150
ARBOLES_FINAL  <- 300
FRACCION_MUEST <- 0.5      # cada árbol ve 50% de las filas SIN reemplazo (más rápido y
                           # árboles más chicos que bootstrap; OOB sigue disponible)
GRID_MTRY      <- c(2, 3, 4, 6, 8)        # p = 14 -> default ranger = 3
GRID_NODO      <- c(10, 25, 50, 100)
MAX_PROF       <- NULL     # NULL = sin tope; la profundidad la controla min.node.size
LIMITE_GB_RF   <- 2        # si el RF final se estima más pesado, se sube min.node.size
GUARDAR_MAX_MB <- 150      # guardar el modelo .rds solo si pesa menos que esto
N_SUB_PERM     <- 50000    # filas de test para la importancia por permutación
UMBRAL_AUC     <- 0.915

ref_glm <- c(AUC = 0.9050, Accuracy = 0.8461, Sensitivity = 0.9449,
             Specificity = 0.7340, Precision = 0.8014, F1 = 0.8672)

cat("Hilos usados:", N_HILOS, "\n")

## 1. Datos (mismas 13 variables + anio, mismo fct_collapse) -------------------
vars_emp <- c("empleo_formal_pleno", "edad", "estado_civil", "asiste_institucion_educ",
              "nivel_educativo", "area_titulo_campo_amplio", "departamento", "zona",
              "tipo_contrato", "lugar_trabajo", "medio_consiguio_empleo",
              "sector_economico_seccion", "oficio_gran_grupo", "minutos_desplazamiento", "anio")
x_vars <- setdiff(vars_emp, "empleo_formal_pleno")

df_emp <- read_csv(ruta_csv, col_select = all_of(vars_emp), show_col_types = FALSE)

df_emp$medio_consiguio_empleo <- factor(df_emp$medio_consiguio_empleo) %>%
  fct_collapse("No sabe" = c("No sabe", "No aplica")) %>%
  fct_collapse("Otro" = c("Otro medio", "No sabe"))
df_emp <- df_emp %>% mutate(across(where(is.character), factor), anio = factor(anio))
df_emp <- as.data.frame(df_emp)
df_emp$y <- factor(df_emp$empleo_formal_pleno, levels = c(0, 1))  # ranger probability necesita factor

cat("Filas:", nrow(df_emp), "(esperado 541,539) | NAs:", sum(is.na(df_emp)), "\n")
cat("Niveles medio_consiguio_empleo:", nlevels(df_emp$medio_consiguio_empleo), "(esperado 6)\n")
stopifnot(!anyNA(df_emp))

## 2. Split idéntico al GLM v2 ------------------------------------------------
set.seed(123)
idx <- sample(seq_len(nrow(df_emp)), size = 0.7 * nrow(df_emp))
train_e <- df_emp[idx, ]; test_e <- df_emp[-idx, ]
cat("Train:", nrow(train_e), "| Test:", nrow(test_e), "\n")   # esperado 379,077 | 162,462
y_test <- test_e$empleo_formal_pleno

## Función de métricas (umbral 0.5, igual que el GLM) --------------------------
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

## 3. Tuning por OOB sobre submuestra de train ---------------------------------
set.seed(2026)
idx_sub <- sample(nrow(train_e), N_SUB_TUNING)
sub_tr  <- train_e[idx_sub, c("y", x_vars)]
y_sub   <- train_e$empleo_formal_pleno[idx_sub]

grid <- expand.grid(mtry = GRID_MTRY, min.node.size = GRID_NODO)
grid$auc_oob <- NA_real_; grid$brier_oob <- NA_real_
grid$segundos <- NA_real_; grid$mb_bosque <- NA_real_

cat("\n== Tuning:", nrow(grid), "combinaciones x", ARBOLES_TUNING, "árboles sobre",
    format(N_SUB_TUNING, big.mark = ","), "filas ==\n")
for (i in seq_len(nrow(grid))) {
  t0 <- Sys.time()
  fit <- ranger(dependent.variable.name = "y", data = sub_tr,
                num.trees = ARBOLES_TUNING, mtry = grid$mtry[i],
                min.node.size = grid$min.node.size[i], max.depth = MAX_PROF,
                probability = TRUE, respect.unordered.factors = "order",
                replace = FALSE, sample.fraction = FRACCION_MUEST,
                num.threads = N_HILOS, seed = 123, verbose = FALSE)
  p_oob <- fit$predictions[, "1"]
  ok <- !is.na(p_oob)
  grid$auc_oob[i]   <- as.numeric(auc(roc(y_sub[ok], p_oob[ok], quiet = TRUE)))
  grid$brier_oob[i] <- fit$prediction.error          # error OOB de ranger (Brier)
  grid$segundos[i]  <- as.numeric(difftime(Sys.time(), t0, units = "secs"))
  grid$mb_bosque[i] <- as.numeric(object.size(fit)) / 1024^2
  cat(sprintf("  [%2d/%d] mtry=%d nodo=%3d | AUC OOB=%.4f | Brier OOB=%.4f | %.0f s | %.0f MB\n",
              i, nrow(grid), grid$mtry[i], grid$min.node.size[i], grid$auc_oob[i],
              grid$brier_oob[i], grid$segundos[i], grid$mb_bosque[i]))
  rm(fit); invisible(gc(verbose = FALSE))
}
grid <- grid[order(-grid$auc_oob, grid$brier_oob), ]
write_csv(grid, file.path(dir_rf, "tuning_oob_rf.csv"))
cat("\nTop 5 del tuning (orden: AUC OOB desc, Brier asc):\n"); print(head(grid, 5), row.names = FALSE)

mejor <- grid[1, ]

## 3b. Estimación de tiempo y tamaño del RF final (con guardia de RAM) ----------
n_tr <- nrow(train_e)
f_filas  <- (n_tr / N_SUB_TUNING) * log(n_tr) / log(N_SUB_TUNING)   # O(n log n)
f_arbol  <- ARBOLES_FINAL / ARBOLES_TUNING
estimar <- function(fila) c(min = fila$segundos * f_filas * f_arbol / 60,
                            mb  = fila$mb_bosque * (n_tr / N_SUB_TUNING) * f_arbol)
est <- estimar(mejor)
while (est["mb"] > LIMITE_GB_RF * 1024 && mejor$min.node.size < max(GRID_NODO)) {
  nodo_sig <- min(GRID_NODO[GRID_NODO > mejor$min.node.size])
  cat(sprintf("!! RF final estimado en %.1f GB > %d GB: se sube min.node.size %d -> %d\n",
              est["mb"] / 1024, LIMITE_GB_RF, mejor$min.node.size, nodo_sig))
  mejor <- grid[grid$mtry == mejor$mtry & grid$min.node.size == nodo_sig, ]
  est <- estimar(mejor)
}
cat(sprintf("\nHiperparámetros elegidos: mtry = %d | min.node.size = %d (AUC OOB sub = %.4f)\n",
            mejor$mtry, mejor$min.node.size, mejor$auc_oob))
cat(sprintf(">> RF final: %d árboles sobre %s filas. Tiempo estimado ~%.0f min | tamaño en RAM ~%.0f MB\n",
            ARBOLES_FINAL, format(n_tr, big.mark = ","), est["min"], est["mb"]))

## 4. GLM v2 reajustado sobre el MISMO train (control + residuos comparables) ---
cat("\n== Reajustando GLM v2 sobre train (control) ==\n")
f_glm_v2 <- empleo_formal_pleno ~ edad + I(edad^2) + estado_civil + asiste_institucion_educ +
  nivel_educativo + area_titulo_campo_amplio + departamento + zona + tipo_contrato +
  lugar_trabajo + medio_consiguio_empleo + sector_economico_seccion + oficio_gran_grupo +
  minutos_desplazamiento + anio
m_glm <- glm(f_glm_v2, family = binomial, data = train_e, model = FALSE, y = FALSE)
p_glm <- as.numeric(predict(m_glm, newdata = test_e, type = "response"))
met_glm <- metricas(y_test, p_glm)
cat("AUC GLM v2 reajustado:", round(met_glm["AUC"], 4), "(debe dar 0.9050 -> confirma split idéntico)\n")

## 5. RF final sobre todo train -----------------------------------------------
cat("\n== Ajustando RF final ==\n")
t0 <- Sys.time()
rf_final <- ranger(dependent.variable.name = "y", data = train_e[, c("y", x_vars)],
                   num.trees = ARBOLES_FINAL, mtry = mejor$mtry,
                   min.node.size = mejor$min.node.size, max.depth = MAX_PROF,
                   probability = TRUE, respect.unordered.factors = "order",
                   replace = FALSE, sample.fraction = FRACCION_MUEST,
                   importance = "impurity", num.threads = N_HILOS, seed = 123,
                   verbose = TRUE)
min_rf <- as.numeric(difftime(Sys.time(), t0, units = "mins"))
mb_rf  <- as.numeric(object.size(rf_final)) / 1024^2
cat(sprintf("RF final: %.1f min (estimado %.0f) | %.0f MB en RAM | Brier OOB = %.4f\n",
            min_rf, est["min"], mb_rf, rf_final$prediction.error))
p_oob_full <- rf_final$predictions[, "1"]; ok <- !is.na(p_oob_full)
auc_oob_full <- as.numeric(auc(roc(train_e$empleo_formal_pleno[ok], p_oob_full[ok], quiet = TRUE)))
cat("AUC OOB (train completo):", round(auc_oob_full, 4), "\n")
rf_final$predictions <- NULL; invisible(gc(verbose = FALSE))   # libera ~6 MB y evita confusiones

## 6. Métricas en test --------------------------------------------------------
p_rf <- predict(rf_final, data = test_e[, x_vars], num.threads = N_HILOS)$predictions[, "1"]
met_rf <- metricas(y_test, p_rf)

comp <- rbind(GLM_v2_referencia   = c(ref_glm, Brier = NA, VN = 55833, FP = 20236, FN = 4760, VP = 81633),
              GLM_v2_reajustado   = met_glm,
              RF_ranger           = met_rf)
comp <- rbind(comp, Dif_RF_menos_GLM = comp["RF_ranger", ] - comp["GLM_v2_reajustado", ])
tabla_comp <- data.frame(modelo = rownames(comp), round(comp, 4), row.names = NULL)
write_csv(tabla_comp, file.path(dir_rf, "metricas_test_rf_vs_glm.csv"))

# DeLong pareado: ¿la diferencia de AUC es estadísticamente distinta de 0?
roc_rf  <- roc(y_test, p_rf,  quiet = TRUE)
roc_glm <- roc(y_test, p_glm, quiet = TRUE)
dl      <- roc.test(roc_rf, roc_glm, method = "delong", paired = TRUE)
ic_rf   <- ci.auc(roc_rf, method = "delong")

# Matrices de confusión (umbral 0.5)
mc <- data.frame(modelo = c("RF_ranger", "GLM_v2_reajustado"),
                 VN = c(met_rf["VN"], met_glm["VN"]), FP = c(met_rf["FP"], met_glm["FP"]),
                 FN = c(met_rf["FN"], met_glm["FN"]), VP = c(met_rf["VP"], met_glm["VP"]))
write_csv(mc, file.path(dir_rf, "matriz_confusion_test.csv"))

## 7. Residuo medio (obs - pred) por tramo de edad, en test --------------------
res_edad <- data.frame(edad = test_e$edad, y = y_test, p_glm = p_glm, p_rf = p_rf) %>%
  mutate(tramo = cut(edad, c(14, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 100))) %>%
  group_by(tramo) %>%
  summarise(n = n(), obs = mean(y), pred_glm = mean(p_glm), pred_rf = mean(p_rf),
            res_glm = mean(y - p_glm), res_rf = mean(y - p_rf), .groups = "drop") %>%
  mutate(across(c(obs:res_rf), ~ round(.x, 4)))
write_csv(res_edad, file.path(dir_rf, "residuos_por_edad_test.csv"))

## 8. Importancia de variables -------------------------------------------------
# 8a. Impurity (Gini) del RF final — sesgada a favor de variables continuas/muchos niveles
imp_imp <- data.frame(variable = names(rf_final$variable.importance),
                      impurity = as.numeric(rf_final$variable.importance)) %>%
  mutate(impurity_pct = round(100 * impurity / sum(impurity), 2)) %>%
  arrange(desc(impurity))
write_csv(imp_imp, file.path(dir_rf, "importancia_impurity_rf.csv"))

# 8b. Permutación sobre submuestra de test: caída de AUC al desordenar cada variable.
#     Mismo procedimiento para RF y GLM -> rankings comparables entre modelos.
cat("\n== Importancia por permutación (", format(N_SUB_PERM, big.mark = ","), "filas de test) ==\n")
set.seed(321)
idx_p <- sample(nrow(test_e), N_SUB_PERM)
tp <- test_e[idx_p, ]; y_p <- tp$empleo_formal_pleno
pred_rf_fun  <- function(d) predict(rf_final, data = d[, x_vars], num.threads = N_HILOS)$predictions[, "1"]
pred_glm_fun <- function(d) as.numeric(predict(m_glm, newdata = d, type = "response"))
auc_de <- function(p) as.numeric(auc(roc(y_p, p, quiet = TRUE)))
auc0_rf <- auc_de(pred_rf_fun(tp)); auc0_glm <- auc_de(pred_glm_fun(tp))

imp_perm <- data.frame(variable = x_vars, caida_auc_rf = NA_real_, caida_auc_glm = NA_real_)
for (j in seq_along(x_vars)) {
  v <- x_vars[j]; tmp <- tp
  set.seed(1000 + j); tmp[[v]] <- sample(tmp[[v]])
  imp_perm$caida_auc_rf[j]  <- auc0_rf  - auc_de(pred_rf_fun(tmp))
  imp_perm$caida_auc_glm[j] <- auc0_glm - auc_de(pred_glm_fun(tmp))
  cat(sprintf("  %-26s RF -%.4f | GLM -%.4f\n", v, imp_perm$caida_auc_rf[j], imp_perm$caida_auc_glm[j]))
}
imp_perm <- imp_perm %>%
  mutate(rank_rf = rank(-caida_auc_rf), rank_glm = rank(-caida_auc_glm),
         across(starts_with("caida"), ~ round(.x, 5))) %>%
  arrange(rank_rf)
write_csv(imp_perm, file.path(dir_rf, "importancia_permutacion_rf_vs_glm.csv"))

## 9. Guardar modelo (solo si pesa poco) ---------------------------------------
ruta_rds <- file.path(dir_rf, "rf_empleo_ranger.rds")
if (mb_rf < GUARDAR_MAX_MB) {
  saveRDS(rf_final, ruta_rds)
  msg_rds <- sprintf("Modelo guardado (%.0f MB en RAM, %.0f MB en disco): %s",
                     mb_rf, file.size(ruta_rds) / 1024^2, basename(ruta_rds))
} else {
  msg_rds <- sprintf("Modelo NO guardado: %.0f MB en RAM > límite %d MB (re-ajustable con los hiperparámetros del tuning)",
                     mb_rf, GUARDAR_MAX_MB)
}

## 10. Decisión (criterio fijado a priori) -------------------------------------
auc_rf <- unname(met_rf["AUC"])
decision <- if (auc_rf >= UMBRAL_AUC) {
  sprintf("RF ALCANZA el umbral (AUC %.4f >= %.3f) -> RF candidato a reemplazar al GLM v2", auc_rf, UMBRAL_AUC)
} else {
  sprintf("RF NO alcanza el umbral (AUC %.4f < %.3f) -> SE QUEDA el GLM v2", auc_rf, UMBRAL_AUC)
}

min_total <- as.numeric(difftime(Sys.time(), t_script, units = "mins"))
write_csv(data.frame(etapa = c("tuning_total", "rf_final", "script_total"),
                     minutos = round(c(sum(grid$segundos) / 60, min_rf, min_total), 2)),
          file.path(dir_rf, "tiempos.csv"))

###############################################################################
## RESUMEN PARA PEGAR
###############################################################################
cat("\n\n==================== RESUMEN PARA PEGAR ====================\n")
cat("Datos:", nrow(df_emp), "filas | Train:", nrow(train_e), "| Test:", nrow(test_e), "\n")
cat("ranger", as.character(packageVersion("ranger")), "| hilos:", N_HILOS,
    "| árboles final:", ARBOLES_FINAL, "| sample.fraction:", FRACCION_MUEST, "sin reemplazo\n")
cat("\n-- Tuning OOB (", format(N_SUB_TUNING, big.mark = ","), "filas,", ARBOLES_TUNING, "árboles) top 5 --\n")
print(head(grid[, c("mtry", "min.node.size", "auc_oob", "brier_oob", "segundos", "mb_bosque")], 5),
      row.names = FALSE, digits = 4)
cat(sprintf("Elegido: mtry = %d | min.node.size = %d\n", mejor$mtry, mejor$min.node.size))
cat(sprintf("RF final: %.1f min | %.0f MB | AUC OOB train = %.4f | Brier OOB = %.4f\n",
            min_rf, mb_rf, auc_oob_full, rf_final$prediction.error))
cat("\n-- Métricas en test (umbral 0.5) --\n")
print(tabla_comp, row.names = FALSE)
cat(sprintf("\nAUC RF IC95%% DeLong: [%.4f, %.4f]\n", ic_rf[1], ic_rf[3]))
cat(sprintf("DeLong pareado RF vs GLM: Z = %.2f | p = %.3g | dif AUC = %+.4f\n",
            dl$statistic, dl$p.value, auc_rf - met_glm["AUC"]))
cat("\n-- Residuo medio (obs - pred) por tramo de edad, test --\n")
print(as.data.frame(res_edad), row.names = FALSE)
cat("\n-- Importancia impurity (RF) --\n")
print(imp_imp[, c("variable", "impurity_pct")], row.names = FALSE)
cat("\n-- Importancia por permutación (caída de AUC, test) --\n")
print(imp_perm, row.names = FALSE)
cat("\n", msg_rds, "\n", sep = "")
cat(sprintf("Tiempo total del script: %.1f min\n", min_total))
cat("\n>>> DECISIÓN:", decision, "\n")
cat("============================================================\n")
