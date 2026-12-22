###############################################################################
# Tablas Working Paper v4.R
# Cifras que faltan para las Tablas 8, 9, 10 y 11 del working paper con los
# modelos v4 "sin_como" (etiqueta "garantías del puesto"; 8 variables que
# pregunta el simulador + año; ingreso real dic 2025, solo observados):
#   A. Formalidad: AUC con IC (DeLong) de logit y Random Forest, prueba pareada
#      logit vs RF, Brier, y Wald chi2 por variable del logit (reemplaza
#      "Wald chi2 (gl), logit" de la Tabla 9).
#   B. Ingreso: R2 (log) en test de OLS y Random Forest, y F por variable del
#      OLS con errores robustos HC1 (reemplaza "F (gl)" de la Tabla 11).
# Mismas particiones que Validacion Formalidad v4.R y Validacion Ingreso v4
# sin_como.R (aleatoria 70/30, semilla 123; ingreso solo con observados).
# LightGBM NO se re-estima: se reutilizan metricas_formalidad_v4.csv,
# metricas_ingreso_v4_sin_como.csv e importancia_shap.csv (insumos_pagina_v4).
# Random Forest: SIN tuning; hiperparámetros de las corridas anteriores
# (formalidad nodo 50; ingreso mtry 4, nodo 10; 300 árboles, fracción 0,5).
# NO modifica ningún archivo existente. NO genera gráficos.
# Salida: Modelos R/resultados_tablas_wp_v4/
###############################################################################

for (p in c("car", "ranger", "pROC")) if (!requireNamespace(p, quietly = TRUE)) install.packages(p)
library(readr); library(dplyr); library(ranger); library(pROC)
t0 <- Sys.time(); options(width = 200)

## 0. Parámetros --------------------------------------------------------------
ruta_csv <- "./Base de Años 2023-2025/df_ocupados_carac_2023_2025.csv"
dir_res  <- "./Modelos R"
dir_out  <- file.path(dir_res, "resultados_tablas_wp_v4")
dir.create(dir_out, showWarnings = FALSE, recursive = TRUE)

N_HILOS <- max(1, parallel::detectCores() - 1)
ARBOLES <- 300; FRACCION_MUEST <- 0.5
RF_FORM <- list(mtry = 4, nodo = 50)     # 9 predictores (8 + año)
RF_ING  <- list(mtry = 4, nodo = 10)     # 12 predictores (11 + año)

vars_f <- c("edad", "estado_civil", "nivel_educativo", "area_titulo_campo_amplio",
            "departamento", "zona", "sector_economico_seccion", "oficio_gran_grupo", "anio")
x_ing  <- c("edad", "sexo", "estado_civil", "sabe_leer_escribir", "asiste_institucion_educ",
            "nivel_educativo", "area_titulo_campo_amplio", "departamento", "zona",
            "sector_economico_seccion", "oficio_gran_grupo", "anio")
y_ing  <- "log_ingreso_laboral_real"

## 1. Datos y partición -----------------------------------------------------------
cols <- unique(c("empleo_formal_pleno", y_ing, "ingreso_imputado", vars_f, x_ing))
df <- read_csv(ruta_csv, col_select = all_of(cols), show_col_types = FALSE)
df <- df %>% mutate(across(where(is.character), factor))
df$anio <- factor(df$anio)
df <- as.data.frame(df)
stopifnot(nrow(df) == 541539, !anyNA(df), all(df$empleo_formal_pleno %in% 0:1))

set.seed(123)
idx_a <- sample(seq_len(nrow(df)), size = 0.7 * nrow(df))   # idéntica a los demás scripts
resto <- setdiff(seq_len(nrow(df)), idx_a)

filtrar_test <- function(tr, te, vars) {      # quita filas de test con niveles no vistos en train
  ok <- rep(TRUE, length(te))
  for (v in vars) if (is.factor(df[[v]])) ok <- ok & (df[[v]][te] %in% unique(df[[v]][tr]))
  te[ok]
}
armar_f <- function(y, vars) as.formula(paste(y, "~", paste(c(setdiff(vars, "edad"), "edad", "I(edad^2)"), collapse = " + ")))

## 2. A. Formalidad ------------------------------------------------------------------
tr_f <- idx_a
te_f <- filtrar_test(tr_f, resto, vars_f)
cat(sprintf("Formalidad | train %d | test %d (excluidas por nivel no visto: %d)\n",
            length(tr_f), length(te_f), length(resto) - length(te_f)))
d_tr <- df[tr_f, c("empleo_formal_pleno", vars_f)]
d_te <- df[te_f, c("empleo_formal_pleno", vars_f)]
y_te <- d_te$empleo_formal_pleno

m_g <- glm(armar_f("empleo_formal_pleno", vars_f), family = binomial, data = d_tr)
p_g <- as.numeric(predict(m_g, newdata = d_te, type = "response"))

w_g <- car::Anova(m_g, type = "III", test.statistic = "Wald")
tab_wald <- data.frame(termino = rownames(w_g), gl = w_g$Df, chi2 = w_g$Chisq, p = w_g$`Pr(>Chisq)`)
tab_wald <- tab_wald[tab_wald$termino != "(Intercept)", ]
tab_wald <- tab_wald[order(-tab_wald$chi2), ]
write_csv(tab_wald, file.path(dir_out, "wald_logit_sin_como.csv"))

d_tr$y <- factor(d_tr$empleo_formal_pleno, levels = c(0, 1))
rf_f <- ranger(dependent.variable.name = "y", data = d_tr[, c("y", vars_f)], num.trees = ARBOLES,
               mtry = RF_FORM$mtry, min.node.size = RF_FORM$nodo, probability = TRUE,
               respect.unordered.factors = "order", replace = FALSE, sample.fraction = FRACCION_MUEST,
               num.threads = N_HILOS, seed = 123, verbose = FALSE)
p_r <- predict(rf_f, data = d_te[, vars_f], num.threads = N_HILOS)$predictions[, "1"]

r_g <- roc(y_te, p_g, levels = c(0, 1), direction = "<", quiet = TRUE)
r_r <- roc(y_te, p_r, levels = c(0, 1), direction = "<", quiet = TRUE)
ci_g <- as.numeric(ci.auc(r_g, method = "delong")); ci_r <- as.numeric(ci.auc(r_r, method = "delong"))
prueba <- roc.test(r_g, r_r, method = "delong", paired = TRUE)
met_f <- read_csv(file.path(dir_res, "resultados_formalidad_v4", "metricas_formalidad_v4.csv"), show_col_types = FALSE) %>%
  filter(variante == "sin_como", particion == "aleatoria")
tab_form <- data.frame(
  modelo = c("Logit (GLM)", "Random Forest", "LightGBM"),
  AUC = c(ci_g[2], ci_r[2], met_f$AUC[met_f$modelo == "LightGBM"]),
  IC_inf = c(ci_g[1], ci_r[1], met_f$AUC_inf[met_f$modelo == "LightGBM"]),
  IC_sup = c(ci_g[3], ci_r[3], met_f$AUC_sup[met_f$modelo == "LightGBM"]),
  Brier = c(mean((p_g - y_te)^2), mean((p_r - y_te)^2), met_f$Brier[met_f$modelo == "LightGBM"]))
tab_form$dif_vs_logit <- tab_form$AUC - tab_form$AUC[1]
write_csv(tab_form, file.path(dir_out, "tabla8_formalidad_modelos.csv"))
cat(sprintf("Control: AUC logit aquí %.4f vs metricas_formalidad_v4.csv %.4f\n",
            ci_g[2], met_f$AUC[met_f$modelo == "GLM"]))

## 3. B. Ingreso (solo ingresos observados) -----------------------------------------
imp  <- df$ingreso_imputado
tr_i <- idx_a[imp[idx_a] == 0]
te_i <- filtrar_test(tr_i, resto[imp[resto] == 0], x_ing)
cat(sprintf("Ingreso | train %d | test %d\n", length(tr_i), length(te_i)))
i_tr <- df[tr_i, c(y_ing, x_ing)]; i_te <- df[te_i, c(y_ing, x_ing)]
r2 <- function(real, pred) 1 - sum((real - pred)^2) / sum((real - mean(real))^2)

m_o <- lm(armar_f(y_ing, x_ing), data = i_tr)
r2_ols <- r2(i_te[[y_ing]], predict(m_o, newdata = i_te))

f_o <- car::Anova(m_o, type = "III", white.adjust = "hc1")     # F con errores robustos HC1
tab_f <- data.frame(termino = rownames(f_o), gl = f_o$Df, F = f_o$F, p = f_o$`Pr(>F)`)
tab_f <- tab_f[!tab_f$termino %in% c("(Intercept)", "Residuals"), ]
tab_f <- tab_f[order(-tab_f$F), ]
write_csv(tab_f, file.path(dir_out, "f_ols_hc1_sin_como.csv"))

rf_i <- ranger(dependent.variable.name = y_ing, data = i_tr, num.trees = ARBOLES,
               mtry = RF_ING$mtry, min.node.size = RF_ING$nodo,
               respect.unordered.factors = "order", replace = FALSE, sample.fraction = FRACCION_MUEST,
               num.threads = N_HILOS, seed = 123, verbose = FALSE)
r2_rf <- r2(i_te[[y_ing]], predict(rf_i, data = i_te[, x_ing], num.threads = N_HILOS)$predictions)

met_i <- read_csv(file.path(dir_res, "resultados_ingreso_v4_sin_como", "metricas_ingreso_v4_sin_como.csv"), show_col_types = FALSE) %>%
  filter(escenario == "aleatoria_obs")
tab_ing <- data.frame(modelo = c("OLS sobre log del ingreso", "Random Forest", "LightGBM"),
                      R2_log = c(r2_ols, r2_rf, met_i$R2_log[met_i$modelo == "LightGBM"]))
tab_ing$dif_vs_ols <- tab_ing$R2_log - tab_ing$R2_log[1]
write_csv(tab_ing, file.path(dir_out, "tabla10_ingreso_modelos.csv"))
cat(sprintf("Control: R2 log OLS aquí %.4f vs metricas_ingreso_v4_sin_como.csv %.4f\n",
            r2_ols, met_i$R2_log[met_i$modelo == "OLS"]))

## 4. Resumen --------------------------------------------------------------------------
cat("\n==================== RESUMEN PARA PEGAR ====================\n")
cat("Tabla 8 (AUC formalidad, test aleatorio):\n"); print(tab_form %>% mutate(across(where(is.double), ~ round(.x, 4))), row.names = FALSE)
cat(sprintf("Prueba pareada DeLong logit vs RF: Z = %.2f, p = %.3g\n", unname(prueba$statistic), prueba$p.value))
cat("\nWald chi2 del logit por variable (Tabla 9):\n"); print(tab_wald %>% mutate(chi2 = round(chi2, 0), p = signif(p, 3)), row.names = FALSE)
cat("\nTabla 10 (R2 log ingreso, test aleatorio, observados):\n"); print(tab_ing %>% mutate(across(where(is.double), ~ round(.x, 4))), row.names = FALSE)
cat("\nF robusto HC1 del OLS por variable (Tabla 11):\n"); print(tab_f %>% mutate(F = round(F, 0), p = signif(p, 3)), row.names = FALSE)
cat(sprintf("\nTiempo total: %.1f min\n", as.numeric(difftime(Sys.time(), t0, units = "mins"))))
cat("============================================================\n")
