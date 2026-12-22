###############################################################################
## Insumos pagina web v4.R — insumos de los modelos para la página "Formalidad en Colombia"
## (v4 sin_como, 28 nov 2026)
##
## Qué hace:
## - Entrena los modelos de TRAIN (70 %, set.seed(123)) con las mismas variables, parámetros y
##   rondas de los modelos del simulador (lee simulador_export_v4_sin_como/simulador_config.json):
##     Formalidad: etiqueta v4, 8 variables + anio, 616 rondas, todas las filas de train.
##     Ingreso: log1p(ingreso REAL dic 2025), 11 variables + anio, 220 rondas, solo ingresos observados.
## - Evalúa en test (30 %, sin ponderar; ingreso solo con observados) y guarda en Modelos R/insumos_pagina_v4/:
##     auditoria_equidad_formalidad.csv · auditoria_equidad_ingreso.csv
##     metricas_modelos.json · importancia_shap.csv · calibracion_formalidad.csv
## - El intervalo del 80 % usa los cuantiles OOF por grupo educativo x banda de edad del JSON.
## - Imprime al final el bloque "RESUMEN PARA PEGAR". Sin gráficos. No modifica nada existente.
###############################################################################

t_script <- Sys.time()
options(width = 200)
library(readr); library(dplyr); library(lightgbm); library(pROC); library(jsonlite)

## 0. Parámetros --------------------------------------------------------------
ruta_csv <- "./Base de Años 2023-2025/df_ocupados_carac_2023_2025.csv"
dir_exp  <- "./Modelos R/simulador_export_v4_sin_como"
dir_out  <- "./Modelos R/insumos_pagina_v4"
dir.create(dir_out, showWarnings = FALSE, recursive = TRUE)

N_HILOS      <- max(1, parallel::detectCores() - 1)
UMBRAL       <- 0.5
N_SUB_SHAP   <- 20000
SEMILLA_SHAP <- 654
DIF_CALIB_PP <- 5
COB_MIN <- 75; COB_MAX <- 85
N_MIN_AVISO <- 100
num_vars <- c("edad")

cfg <- fromJSON(file.path(dir_exp, "simulador_config.json"), simplifyVector = FALSE)
x_ing <- unlist(cfg$modelos$ingreso$x_vars);     x_emp <- unlist(cfg$modelos$formalidad$x_vars)
rondas_ing <- cfg$modelos$ingreso$nrounds;       rondas_emp <- cfg$modelos$formalidad$nrounds
cat_ing <- setdiff(x_ing, num_vars); cat_emp <- setdiff(x_emp, num_vars)
NIVELES_POSGRADO   <- unlist(cfg$modelos$ingreso$grupos$niveles_posgrado)
DEPTOS_GRAN_CIUDAD <- unlist(cfg$modelos$ingreso$grupos$deptos_gran_ciudad)
BANDAS_CORTES <- unlist(cfg$modelos$ingreso$intervalo$bandas_edad$cortes_superiores)
BANDAS_ETIQ   <- unlist(cfg$modelos$ingreso$intervalo$bandas_edad$etiquetas)
banda_de <- function(e) cut(e, c(-Inf, BANDAS_CORTES, Inf), labels = BANDAS_ETIQ)
grupo_de <- function(d) ifelse(
  d$nivel_educativo %in% NIVELES_POSGRADO,
  ifelse(d$departamento %in% DEPTOS_GRAN_CIUDAD, "Posgrado gran ciudad", "Posgrado resto"),
  "Sin posgrado")
q_grupo <- bind_rows(lapply(names(cfg$modelos$ingreso$intervalo$cuantiles_por_grupo), function(g)
  data.frame(grupo = g, q10 = cfg$modelos$ingreso$intervalo$cuantiles_por_grupo[[g]]$q10,
             q90 = cfg$modelos$ingreso$intervalo$cuantiles_por_grupo[[g]]$q90)))
q_tab <- bind_rows(lapply(names(cfg$modelos$ingreso$intervalo$cuantiles_por_grupo_banda), function(g) {
  b <- cfg$modelos$ingreso$intervalo$cuantiles_por_grupo_banda[[g]]
  bind_rows(lapply(names(b), function(bn) data.frame(grupo = g, banda = bn, q10 = b[[bn]]$q10, q90 = b[[bn]]$q90, n = b[[bn]]$n)))
}))
cat("Formalidad:", length(x_emp), "vars,", rondas_emp, "rondas | Ingreso:", length(x_ing), "vars,", rondas_ing, "rondas\n")

params_ing <- list(objective = "regression", metric = "l2", learning_rate = 0.05,
                   num_leaves = 255, min_data_in_leaf = 50, feature_fraction = 0.8,
                   bagging_fraction = 0.8, bagging_freq = 1, lambda_l2 = 1,
                   num_threads = N_HILOS, seed = 123, verbose = -1, feature_pre_filter = FALSE)
params_emp <- list(objective = "binary", metric = "auc", learning_rate = 0.05,
                   num_leaves = 63, min_data_in_leaf = 50, feature_fraction = 0.8,
                   bagging_fraction = 0.8, bagging_freq = 1, lambda_l2 = 1,
                   num_threads = N_HILOS, seed = 123, verbose = -1, feature_pre_filter = FALSE)

## 1. Datos ---------------------------------------------------------------------
cols <- unique(c("empleo_formal_pleno", "ingreso_laboral_real", "log_ingreso_laboral_real", "ingreso_imputado",
                 x_ing, x_emp))
df <- read_csv(ruta_csv, col_select = all_of(cols), show_col_types = FALSE)
df <- df %>% mutate(across(where(is.character), factor), anio = factor(anio)) %>%
  rename(real = ingreso_laboral_real)
df <- as.data.frame(df)
stopifnot(nrow(df) == 541539, !anyNA(df), sum(df$empleo_formal_pleno) == 290721, all(df$real > 0))
for (v in union(cat_ing, cat_emp))
  if (!identical(levels(df[[v]]), unlist(cfg$niveles[[v]]))) stop("Niveles distintos a los del simulador en: ", v)

X_emp <- data.matrix(df[, x_emp]); X_ing <- data.matrix(df[, x_ing])
rownames(X_emp) <- NULL; rownames(X_ing) <- NULL

## 2. Split 70/30 y modelos de train -----------------------------------------------
set.seed(123)
idx <- sample(seq_len(nrow(df)), size = 0.7 * nrow(df))
idx_ing <- idx[df$ingreso_imputado[idx] == 0]
te_f <- setdiff(seq_len(nrow(df)), idx)
te_i <- te_f[df$ingreso_imputado[te_f] == 0]
cat("Train:", length(idx), "| Test:", length(te_f), "| train ingreso obs:", length(idx_ing), "| test ingreso obs:", length(te_i), "\n")

m_emp <- lgb.train(params = params_emp, nrounds = rondas_emp, verbose = -1L,
                   data = lgb.Dataset(X_emp[idx, ], label = df$empleo_formal_pleno[idx], categorical_feature = cat_emp,
                                      free_raw_data = FALSE, params = list(feature_pre_filter = FALSE)))
m_ing <- lgb.train(params = params_ing, nrounds = rondas_ing, verbose = -1L,
                   data = lgb.Dataset(X_ing[idx_ing, ], label = df$log_ingreso_laboral_real[idx_ing], categorical_feature = cat_ing,
                                      free_raw_data = FALSE, params = list(feature_pre_filter = FALSE)))

## 3. Predicciones en test ------------------------------------------------------------
test_f <- df[te_f, ]; test_i <- df[te_i, ]
p_e <- predict(m_emp, X_emp[te_f, ]); y_e <- test_f$empleo_formal_pleno
pred_lg <- predict(m_ing, X_ing[te_i, ]); real_lg <- test_i$log_ingreso_laboral_real
real <- test_i$real; pred_i <- expm1(pred_lg)
g_i <- grupo_de(test_i); b_i <- as.character(banda_de(test_i$edad))
qq <- q_tab[match(paste(g_i, b_i), paste(q_tab$grupo, q_tab$banda)), ]
stopifnot(!anyNA(qq$q10))
lo <- expm1(pred_lg + qq$q10); hi <- expm1(pred_lg + qq$q90)
dentro <- real >= lo & real <= hi

## 4. Funciones ----------------------------------------------------------------
auc_seguro <- function(y, p) {
  if (length(unique(y)) < 2) return(NA_real_)
  as.numeric(auc(roc(y, p, quiet = TRUE)))
}
metricas_bin <- function(y, p, umbral = UMBRAL) {
  pr <- as.integer(p >= umbral)
  VP <- sum(pr == 1 & y == 1); VN <- sum(pr == 0 & y == 0)
  FP <- sum(pr == 1 & y == 0); FN <- sum(pr == 0 & y == 1)
  sens <- VP / (VP + FN); prec <- VP / (VP + FP)
  list(AUC = auc_seguro(y, p), Accuracy = (VP + VN) / length(y),
       Sensibilidad = sens, Especificidad = VN / (VN + FP), Precision = prec,
       F1 = 2 * prec * sens / (prec + sens), Brier = mean((p - y)^2),
       VP = VP, VN = VN, FP = FP, FN = FN)
}
tramo_edad <- function(e) cut(e, breaks = c(-Inf, 17, 28, 40, 60, Inf),
                              labels = c("15–17", "18–28", "29–40", "41–60", "60+"))
dims <- function(d) list(Total = factor(rep("Total", nrow(d))), sexo = d$sexo,
                         tramo_edad = tramo_edad(d$edad), departamento = d$departamento, zona = d$zona)
dim_f <- dims(test_f); dim_i <- dims(test_i)
marca_txt <- function(...) { m <- c(...); m <- m[!is.na(m) & m != ""]; if (length(m)) paste(m, collapse = "; ") else "" }

## 5. Auditoría de equidad -----------------------------------------------------
aud_f <- list(); aud_i <- list()
for (d in names(dim_f)) {
  g <- droplevels(dim_f[[d]])
  for (k in levels(g)) {
    m <- which(g == k); n <- length(m)
    mb <- metricas_bin(y_e[m], p_e[m])
    tasa <- 100 * mean(y_e[m]); pm <- 100 * mean(p_e[m]); dif <- pm - tasa
    aud_f[[length(aud_f) + 1]] <- data.frame(
      dimension = d, grupo = k, n = n,
      tasa_real = round(tasa, 2), prob_media = round(pm, 2), dif_pp = round(dif, 2),
      auc = round(mb$AUC, 4),
      tfp = round(100 * mb$FP / (mb$FP + mb$VN), 2),
      tfn = round(100 * mb$FN / (mb$FN + mb$VP), 2),
      marca = marca_txt(if (abs(dif) > DIF_CALIB_PP) "calibracion >5pp",
                        if (n < N_MIN_AVISO) "pocos casos (<100)"))
  }
  gi <- droplevels(dim_i[[d]])
  for (k in levels(gi)) {
    m <- which(gi == k); n <- length(m)
    mr <- median(real[m]); mp <- median(pred_i[m]); cob <- 100 * mean(dentro[m])
    aud_i[[length(aud_i) + 1]] <- data.frame(
      dimension = d, grupo = k, n = n,
      mediana_real = round(mr), mediana_pred = round(mp), cociente = round(mp / mr, 3),
      mape = round(100 * mean(abs(pred_i[m] - real[m]) / real[m]), 2),
      cobertura_80 = round(cob, 2),
      marca = marca_txt(if (cob < COB_MIN || cob > COB_MAX) "cobertura fuera de 75-85%",
                        if (n < N_MIN_AVISO) "pocos casos (<100)"))
  }
}
aud_f <- bind_rows(aud_f); aud_i <- bind_rows(aud_i)
write_csv(aud_f, file.path(dir_out, "auditoria_equidad_formalidad.csv"))
write_csv(aud_i, file.path(dir_out, "auditoria_equidad_ingreso.csv"))

## 6. Métricas oficiales -------------------------------------------------------
mb_tot <- metricas_bin(y_e, p_e)
roc_tot <- roc(y_e, p_e, quiet = TRUE); ic <- as.numeric(ci.auc(roc_tot, method = "delong"))
metricas <- list(
  generado = format(Sys.time(), "%Y-%m-%d %H:%M:%S"),
  version = "v4_sin_como",
  datos = list(filas = nrow(df), train = length(idx), test = length(te_f), split = "70/30, set.seed(123)",
               ponderado = FALSE, train_ingreso_observados = length(idx_ing), test_ingreso_observados = length(te_i)),
  formalidad = c(list(modelo = "LightGBM v4 sin_como", target = "empleo_formal_pleno (garantías del puesto)",
                      rondas = rondas_emp, umbral = UMBRAL, AUC_IC95 = c(ic[1], ic[3])), mb_tot),
  ingreso = list(modelo = "LightGBM v4 sin_como", target = "log1p(ingreso laboral real, pesos dic 2025)",
                 rondas = rondas_ing,
                 R2 = cor(pred_lg, real_lg)^2,
                 R2_log = 1 - sum((real_lg - pred_lg)^2) / sum((real_lg - mean(real_lg))^2),
                 RMSE_log = sqrt(mean((pred_lg - real_lg)^2)),
                 MAPE = 100 * mean(abs(pred_i - real) / real),
                 MAE = mean(abs(pred_i - real)),
                 MedAE = median(abs(pred_i - real)),
                 Cociente_mediano = median(pred_i / real),
                 Cobertura_80 = 100 * mean(dentro),
                 Ancho_mediano_80 = median(hi - lo),
                 metodo_intervalo = "expm1(pred_log + q10/q90 de residuos OOF por grupo educativo x banda de edad)",
                 cuantiles_oof = q_grupo,
                 cuantiles_oof_grupo_banda = q_tab))
write_json(metricas, file.path(dir_out, "metricas_modelos.json"), auto_unbox = TRUE, pretty = TRUE, digits = 6)

## 7. Importancia SHAP ---------------------------------------------------------
shap_importancia <- function(m, X, vars, seed = SEMILLA_SHAP) {
  set.seed(seed)
  s <- predict(m, X[sample(nrow(X), min(N_SUB_SHAP, nrow(X))), , drop = FALSE], type = "contrib")
  s <- s[, seq_along(vars), drop = FALSE]
  data.frame(variable = vars, shap_pct = round(100 * colMeans(abs(s)) / sum(colMeans(abs(s))), 2)) %>%
    arrange(desc(shap_pct))
}
imp <- bind_rows(
  shap_importancia(m_emp, X_emp[te_f, ], x_emp) %>% mutate(modelo = "formalidad", .before = 1),
  shap_importancia(m_ing, X_ing[te_i, ], x_ing) %>% mutate(modelo = "ingreso", .before = 1))
write_csv(imp, file.path(dir_out, "importancia_shap.csv"))

## 8. Calibración por deciles --------------------------------------------------
calib <- data.frame(p = p_e, y = y_e) %>% mutate(decil = ntile(p, 10)) %>%
  group_by(decil) %>%
  summarise(n = n(), prob_min = round(100 * min(p), 2), prob_max = round(100 * max(p), 2),
            prob_media = round(100 * mean(p), 2), tasa_real = round(100 * mean(y), 2), .groups = "drop") %>%
  mutate(dif_pp = round(prob_media - tasa_real, 2))
write_csv(calib, file.path(dir_out, "calibracion_formalidad.csv"))

###############################################################################
## RESUMEN PARA PEGAR
###############################################################################
min_total <- as.numeric(difftime(Sys.time(), t_script, units = "mins"))
cat("\n\n==================== RESUMEN PARA PEGAR ====================\n")
cat("Insumos página web v4 sin_como | modelos de train | test sin ponderar\n")
cat("Filas:", nrow(df), "| Train:", length(idx), "| Test:", length(te_f), "| test ingreso observados:", length(te_i), "\n")
cat("\n## A. MÉTRICAS OFICIALES\n")
cat(sprintf("Formalidad: AUC %.4f [%.4f, %.4f] | Accuracy %.4f | Sens %.4f | Espec %.4f | Brier %.4f | rondas %s\n",
            mb_tot$AUC, ic[1], ic[3], mb_tot$Accuracy, mb_tot$Sensibilidad, mb_tot$Especificidad, mb_tot$Brier, rondas_emp))
with(metricas$ingreso, cat(sprintf(
  "Ingreso: R² (cor²) %.4f | R² log %.4f | MAPE %.2f%% | MAE $%s | MedAE $%s | cociente mediano %.3f | cobertura 80%% %.2f%% | ancho $%s | rondas %s\n",
  R2, R2_log, MAPE, format(round(MAE), big.mark = ","), format(round(MedAE), big.mark = ","),
  Cociente_mediano, Cobertura_80, format(round(Ancho_mediano_80), big.mark = ","), rondas)))
cat("\n## B. AUDITORÍA DE EQUIDAD — FORMALIDAD (pp; tfp/tfn en %). Departamentos: solo marcados\n")
print(as.data.frame(aud_f %>% filter(dimension != "departamento" | marca != "")), row.names = FALSE)
cat("\n## C. AUDITORÍA DE EQUIDAD — INGRESO. Departamentos: solo marcados\n")
print(as.data.frame(aud_i %>% filter(dimension != "departamento" | marca != "")), row.names = FALSE)
cat("\nGrupos marcados formalidad:", sum(grepl("calibracion", aud_f$marca)),
    "| ingreso (cobertura):", sum(grepl("cobertura", aud_i$marca)), "\n")
cat("\n## D. IMPORTANCIA SHAP (% del total)\n"); print(as.data.frame(imp), row.names = FALSE)
cat("\n## E. CALIBRACIÓN POR DECILES\n"); print(as.data.frame(calib), row.names = FALSE)
cat(sprintf("\nArchivos en: %s\nTiempo total: %.1f min\n", normalizePath(dir_out), min_total))
cat("============================================================\n")
