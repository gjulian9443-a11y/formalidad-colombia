###############################################################################
# Validacion Formalidad v4.R
# Re-estimación del modelo de formalidad con la NUEVA etiqueta ("garantías del
# puesto", dataset v4) y validaciones pedidas por el tutor:
#   [35] variante SIN las variables que no coinciden con la pregunta del simulador
#   [36] partición por hogar y validación temporal (entrenar 2023-2024, probar 2025)
#   [37] IC del AUC (DeLong), prueba pareada GLM vs LightGBM, curva de fiabilidad
#        (intercepto y pendiente), PR-AUC, matriz de confusión
#   [26] calibración ponderada (factor_expansion)
#   [34] GLM y LightGBM con EXACTAMENTE las mismas variables
#
# Variantes de variables (todas SIN tipo_contrato y SIN asiste_institucion_educ):
#   base           : edad, estado_civil, nivel_educativo, area_titulo_campo_amplio,
#                    departamento, zona, lugar_trabajo, medio_consiguio_empleo,
#                    sector_economico_seccion, oficio_gran_grupo, minutos_desplazamiento
#   sin_como       : base menos medio_consiguio_empleo, lugar_trabajo, minutos_desplazamiento
#   sin_como_dpto  : sin_como menos departamento
# (anio se agrega como control en las particiones aleatoria y por hogar; en la
#  temporal se omite porque 2025 no existe en el entrenamiento.)
#
# Modelos: GLM logit (edad + edad^2) y LightGBM (63 hojas, min 50, lr 0.05;
# nº de rondas por CV 5 folds en el train aleatorio de cada variante).
# Umbral de clasificación 0.5 (decisión previa del proyecto).
#
# NO modifica ningún script ni resultado existente. NO genera gráficos.
# Tablas en Modelos R/resultados_formalidad_v4/
#
# Poner RAPIDO <- TRUE para correr LightGBM solo en la variante "base" (~15 min).
# Tiempo estimado completo: ~40-60 min (11 hilos).
###############################################################################

if (!requireNamespace("tidyr", quietly = TRUE)) install.packages("tidyr")
library(readr); library(dplyr); library(forcats); library(lightgbm); library(pROC)
t_script <- Sys.time()
options(width = 200)

## 0. Parámetros --------------------------------------------------------------
ruta_csv <- "./Base de Años 2023-2025/df_ocupados_carac_2023_2025.csv"
dir_out  <- "./Modelos R/resultados_formalidad_v4"
dir.create(dir_out, showWarnings = FALSE, recursive = TRUE)

RAPIDO      <- FALSE
N_HILOS     <- max(1, parallel::detectCores() - 1)
MAX_RONDAS  <- 5000
PARADA_TEMP <- 100
N_FOLDS     <- 5
UMBRAL      <- 0.5
num_vars    <- c("edad", "minutos_desplazamiento")

vars_base <- c("edad", "estado_civil", "nivel_educativo", "area_titulo_campo_amplio",
               "departamento", "zona", "lugar_trabajo", "medio_consiguio_empleo",
               "sector_economico_seccion", "oficio_gran_grupo", "minutos_desplazamiento")
variantes <- list(
  base          = vars_base,
  sin_como      = setdiff(vars_base, c("medio_consiguio_empleo", "lugar_trabajo", "minutos_desplazamiento")),
  sin_como_dpto = setdiff(vars_base, c("medio_consiguio_empleo", "lugar_trabajo", "minutos_desplazamiento", "departamento"))
)
variantes_lgb <- if (RAPIDO) variantes["base"] else variantes

params_e <- list(objective = "binary", metric = "auc", learning_rate = 0.05,
                 num_leaves = 63, min_data_in_leaf = 50,
                 feature_fraction = 0.8, bagging_fraction = 0.8, bagging_freq = 1,
                 lambda_l2 = 1, num_threads = N_HILOS, seed = 123, verbose = -1,
                 feature_pre_filter = FALSE)

## 1. Datos -------------------------------------------------------------------
cols <- unique(c("empleo_formal_pleno", "directorio", "secuencia_p", "factor_expansion",
                 "anio", vars_base))
df <- read_csv(ruta_csv, col_select = all_of(cols), show_col_types = FALSE)
df$medio_consiguio_empleo <- factor(df$medio_consiguio_empleo) %>%
  fct_collapse("No sabe" = c("No sabe", "No aplica")) %>%
  fct_collapse("Otro" = c("Otro medio", "No sabe"))
df <- df %>% mutate(across(where(is.character), factor))
df$hogar <- paste(df$directorio, df$secuencia_p)
df <- as.data.frame(df)
stopifnot(nrow(df) == 541539, !anyNA(df), all(df$empleo_formal_pleno %in% 0:1))
cat("Filas:", nrow(df), "| formal pleno:", sum(df$empleo_formal_pleno),
    sprintf("(%.2f%% sin ponderar | %.2f%% ponderado)\n",
            100 * mean(df$empleo_formal_pleno),
            100 * weighted.mean(df$empleo_formal_pleno, df$factor_expansion)))
cat("Hogares distintos:", length(unique(df$hogar)), "\n")

## 2. Particiones -------------------------------------------------------------
# (a) aleatoria 70/30 — idéntica a los scripts anteriores (seed 123)
set.seed(123)
idx_a <- sample(seq_len(nrow(df)), size = 0.7 * nrow(df))
# (b) por hogar: ningún hogar aparece en train y test a la vez
set.seed(123)
hogares <- unique(df$hogar)
h_tr    <- sample(hogares, size = round(0.7 * length(hogares)))
idx_h   <- which(df$hogar %in% h_tr)
# (c) temporal: entrenar 2023-2024, probar 2025
idx_t   <- which(df$anio %in% c(2023, 2024))

particiones <- list(
  aleatoria = list(tr = idx_a, te = setdiff(seq_len(nrow(df)), idx_a), anio = TRUE),
  hogar     = list(tr = idx_h, te = setdiff(seq_len(nrow(df)), idx_h), anio = TRUE),
  temporal  = list(tr = idx_t, te = setdiff(seq_len(nrow(df)), idx_t), anio = FALSE)
)
df$anio <- factor(df$anio)
stopifnot(length(intersect(df$hogar[particiones$hogar$tr], df$hogar[particiones$hogar$te])) == 0)

# Quitar del test filas cuyo nivel de una variable categórica no está en el train
# (el GLM no puede predecirlas). Se informa cuántas.
for (nm in names(particiones)) {
  pt <- particiones[[nm]]
  ok <- rep(TRUE, length(pt$te))
  for (v in setdiff(vars_base, num_vars))
    ok <- ok & (df[[v]][pt$te] %in% unique(df[[v]][pt$tr]))
  cat(sprintf("Partición %-9s | train %7d | test %7d | filas de test con nivel no visto (se excluyen): %d\n",
              nm, length(pt$tr), length(pt$te), sum(!ok)))
  particiones[[nm]]$te <- pt$te[ok]
}
cat(sprintf("Temporal: %% formal train (2023-24) %.1f | test (2025) %.1f\n",
            100 * mean(df$empleo_formal_pleno[particiones$temporal$tr]),
            100 * mean(df$empleo_formal_pleno[particiones$temporal$te])))

## 3. Funciones ---------------------------------------------------------------
pr_auc <- function(y, p) {            # precisión promedio (área bajo curva PR)
  o <- order(p, decreasing = TRUE); y <- y[o]
  prec <- cumsum(y) / seq_along(y)
  sum(prec[y == 1]) / sum(y)
}

# Logit ponderado de y ~ a + b*lp por Newton-Raphson (pesos normalizados a media 1).
# Se usa en lugar de glm(weights=) porque con los pesos de la GEIH esa versión
# devolvió pendientes absurdas (~1e15) en la primera corrida.
logit_pond <- function(y, lp, w) {
  w <- w / mean(w); X <- cbind(1, lp); b <- c(0, 1)
  for (i in 1:50) {
    mu <- plogis(as.numeric(X %*% b))
    g  <- crossprod(X, w * (y - mu))
    H  <- crossprod(X, X * (w * mu * (1 - mu)))
    db <- as.numeric(solve(H, g)); b <- b + db
    if (max(abs(db)) < 1e-8) break
  }
  b
}

calibracion <- function(y, p, w = NULL) {
  p <- pmin(pmax(p, 1e-6), 1 - 1e-6); lp <- qlogis(p)
  if (is.null(w)) {
    pend <- unname(coef(glm(y ~ lp, family = binomial))[2])
    citl <- unname(coef(glm(y ~ 1 + offset(lp), family = binomial))[1])
  } else {
    wn   <- w / mean(w)
    pend <- logit_pond(y, lp, wn)[2]
    citl <- unname(coef(glm(y ~ 1 + offset(lp), family = quasibinomial, weights = wn))[1])
  }
  c(CITL = citl, pendiente = pend)
}

metricas <- function(y, p, w) {
  pr <- as.integer(p >= UMBRAL)
  VP <- sum(pr == 1 & y == 1); VN <- sum(pr == 0 & y == 0)
  FP <- sum(pr == 1 & y == 0); FN <- sum(pr == 0 & y == 1)
  sens <- VP / (VP + FN); prec <- VP / (VP + FP)
  r <- roc(y, p, levels = c(0, 1), direction = "<", quiet = TRUE)
  ic <- as.numeric(ci.auc(r, method = "delong"))
  cal <- calibracion(y, p); calw <- calibracion(y, p, w)
  c(AUC = as.numeric(auc(r)), AUC_inf = ic[1], AUC_sup = ic[3], PR_AUC = pr_auc(y, p),
    Accuracy = (VP + VN) / length(y), Sensibilidad = sens, Especificidad = VN / (VN + FP),
    Precision = prec, F1 = 2 * prec * sens / (prec + sens),
    Brier = mean((p - y)^2), Brier_pond = weighted.mean((p - y)^2, w),
    CITL = cal[["CITL"]], pendiente = cal[["pendiente"]],
    CITL_pond = calw[["CITL"]], pendiente_pond = calw[["pendiente"]],
    prev_obs = mean(y), prev_pred = mean(p),
    prev_obs_pond = weighted.mean(y, w), prev_pred_pond = weighted.mean(p, w),
    VN = VN, FP = FP, FN = FN, VP = VP)
}

fiabilidad <- function(y, p, w, k = 10) {
  data.frame(y = y, p = p, w = w, decil = ntile(p, k)) %>%
    group_by(decil) %>%
    summarise(n = n(), p_media = mean(p), obs = mean(y),
              p_media_pond = weighted.mean(p, w), obs_pond = weighted.mean(y, w),
              .groups = "drop")
}

vars_de <- function(variante, con_anio) c(variantes[[variante]], if (con_anio) "anio")

fit_glm <- function(d_tr, vars) {
  rhs <- c(setdiff(vars, "edad"), "edad", "I(edad^2)")
  f <- as.formula(paste("empleo_formal_pleno ~", paste(rhs, collapse = " + ")))
  glm(f, family = binomial, data = d_tr[, c("empleo_formal_pleno", vars)],
      model = FALSE, y = FALSE)
}

fit_lgb <- function(d_tr, vars, nrounds) {
  cat_v <- setdiff(vars, num_vars)
  ds <- lgb.Dataset(data = data.matrix(d_tr[, vars]), label = d_tr$empleo_formal_pleno,
                    categorical_feature = cat_v, free_raw_data = FALSE,
                    params = list(feature_pre_filter = FALSE))
  lgb.train(params = params_e, data = ds, nrounds = nrounds, verbose = -1L)
}

## 4. Nº de rondas de LightGBM por variante (CV 5 folds en el train aleatorio) --------
rondas <- list()
cv_tab <- list()
for (vn in names(variantes_lgb)) {
  t0 <- Sys.time()
  vars <- vars_de(vn, TRUE)
  d_tr <- df[particiones$aleatoria$tr, ]
  ds <- lgb.Dataset(data = data.matrix(d_tr[, vars]), label = d_tr$empleo_formal_pleno,
                    categorical_feature = setdiff(vars, num_vars), free_raw_data = FALSE,
                    params = list(feature_pre_filter = FALSE))
  cv <- lgb.cv(params = params_e, data = ds, nrounds = MAX_RONDAS, nfold = N_FOLDS, stratified = TRUE,
               early_stopping_rounds = PARADA_TEMP, verbose = -1L, eval_freq = 1000L)
  rondas[[vn]] <- cv$best_iter
  cv_tab[[vn]] <- data.frame(variante = vn, auc_cv = cv$best_score, rondas = cv$best_iter,
                             segundos = as.numeric(difftime(Sys.time(), t0, units = "secs")))
  cat(sprintf("CV %-14s | AUC CV = %.4f | rondas = %d | %.0f s\n", vn, cv$best_score, cv$best_iter,
              cv_tab[[vn]]$segundos))
  rm(cv, ds, d_tr); invisible(gc(verbose = FALSE))
}
cv_tab <- bind_rows(cv_tab)
write_csv(cv_tab, file.path(dir_out, "cv_rondas_lgbm.csv"))

## 5. Ajuste y evaluación: variante x partición x modelo -----------------------------
res <- list(); fia <- list(); del <- list(); coefs_glm <- NULL
for (vn in names(variantes)) {
  for (pn in names(particiones)) {
    pt <- particiones[[pn]]
    vars <- vars_de(vn, pt$anio)
    d_tr <- df[pt$tr, ]; d_te <- df[pt$te, ]
    y <- d_te$empleo_formal_pleno; w <- d_te$factor_expansion
    t0 <- Sys.time()

    m_g <- fit_glm(d_tr, vars)
    p_g <- as.numeric(predict(m_g, newdata = d_te, type = "response"))
    res[[paste(vn, pn, "GLM")]] <- data.frame(variante = vn, particion = pn, modelo = "GLM",
                                              n_train = nrow(d_tr), n_test = nrow(d_te), t(metricas(y, p_g, w)))
    fia[[paste(vn, pn, "GLM")]] <- cbind(variante = vn, particion = pn, modelo = "GLM", fiabilidad(y, p_g, w))
    if (vn == "base" && pn == "aleatoria") coefs_glm <- summary(m_g)$coefficients
    rm(m_g); invisible(gc(verbose = FALSE))

    if (vn %in% names(variantes_lgb)) {
      m_l <- fit_lgb(d_tr, vars, rondas[[vn]])
      p_l <- predict(m_l, data.matrix(d_te[, vars]))
      res[[paste(vn, pn, "LightGBM")]] <- data.frame(variante = vn, particion = pn, modelo = "LightGBM",
                                                     n_train = nrow(d_tr), n_test = nrow(d_te), t(metricas(y, p_l, w)))
      fia[[paste(vn, pn, "LightGBM")]] <- cbind(variante = vn, particion = pn, modelo = "LightGBM", fiabilidad(y, p_l, w))
      dl <- roc.test(roc(y, p_l, levels = c(0, 1), direction = "<", quiet = TRUE),
                     roc(y, p_g, levels = c(0, 1), direction = "<", quiet = TRUE),
                     method = "delong", paired = TRUE)
      del[[paste(vn, pn)]] <- data.frame(variante = vn, particion = pn,
                                         dif_AUC_lgb_menos_glm = as.numeric(auc(roc(y, p_l, levels = c(0, 1), direction = "<", quiet = TRUE))) -
                                                                  as.numeric(auc(roc(y, p_g, levels = c(0, 1), direction = "<", quiet = TRUE))),
                                         Z = unname(dl$statistic), p = dl$p.value)
      rm(m_l); invisible(gc(verbose = FALSE))
    }
    cat(sprintf("[%s | %s] listo en %.1f min\n", vn, pn, as.numeric(difftime(Sys.time(), t0, units = "mins"))))
  }
}
tab_res <- bind_rows(res); rownames(tab_res) <- NULL
tab_res <- tab_res %>% mutate(across(where(is.double), ~ round(.x, 4)))
tab_fia <- bind_rows(fia); tab_del <- bind_rows(del)
tab_del <- tab_del %>% mutate(across(where(is.double), ~ signif(.x, 4)))
write_csv(tab_res, file.path(dir_out, "metricas_formalidad_v4.csv"))
write_csv(tab_fia, file.path(dir_out, "fiabilidad_deciles_v4.csv"))
write_csv(tab_del, file.path(dir_out, "delong_lgbm_vs_glm_v4.csv"))

# Pérdida de AUC al quitar variables ([35]) y al cambiar de partición ([36])
perd_vars <- tab_res %>% select(variante, particion, modelo, AUC) %>%
  tidyr::pivot_wider(names_from = variante, values_from = AUC) %>%
  mutate(perdida_sin_como = round(sin_como - base, 4), perdida_sin_como_dpto = round(sin_como_dpto - base, 4))
perd_part <- tab_res %>% select(variante, particion, modelo, AUC) %>%
  tidyr::pivot_wider(names_from = particion, values_from = AUC) %>%
  mutate(dif_hogar = round(hogar - aleatoria, 4), dif_temporal = round(temporal - aleatoria, 4))
write_csv(perd_vars, file.path(dir_out, "perdida_auc_por_variables.csv"))
write_csv(perd_part, file.path(dir_out, "perdida_auc_por_particion.csv"))

## 6. Odds ratios del GLM base (partición aleatoria) -----------------------------------
write_csv(data.frame(termino = rownames(coefs_glm), round(coefs_glm, 5), row.names = NULL),
          file.path(dir_out, "coeficientes_glm_base_v4.csv"))

min_total <- as.numeric(difftime(Sys.time(), t_script, units = "mins"))

###############################################################################
## RESUMEN PARA PEGAR
###############################################################################
cat("\n\n==================== RESUMEN PARA PEGAR ====================\n")
cat("Validación formalidad v4 | etiqueta: garantías del puesto | filas:", nrow(df),
    "| RAPIDO:", RAPIDO, "\n")
cat("\n-- CV LightGBM (rondas) --\n"); print(cv_tab, row.names = FALSE)
cols_res <- c("variante", "particion", "modelo", "n_test", "AUC", "AUC_inf", "AUC_sup", "PR_AUC",
              "Accuracy", "Sensibilidad", "Especificidad", "F1", "Brier")
cat("\n-- Discriminación (test) --\n"); print(as.data.frame(tab_res[, cols_res]), row.names = FALSE)
cols_cal <- c("variante", "particion", "modelo", "CITL", "pendiente", "CITL_pond", "pendiente_pond",
              "Brier_pond", "prev_obs_pond", "prev_pred_pond")
cat("\n-- Calibración (sin ponderar y ponderada por factor_expansion) --\n")
print(as.data.frame(tab_res[, cols_cal]), row.names = FALSE)
cat("\n-- Matriz de confusión (umbral 0.5), variante base --\n")
print(as.data.frame(tab_res[tab_res$variante == "base", c("particion", "modelo", "VN", "FP", "FN", "VP")]), row.names = FALSE)
cat("\n-- DeLong pareado: LightGBM - GLM --\n"); print(as.data.frame(tab_del), row.names = FALSE)
cat("\n-- Pérdida de AUC al quitar variables ([35]) --\n"); print(as.data.frame(perd_vars), row.names = FALSE)
cat("\n-- Cambio de AUC por tipo de partición ([36]) --\n"); print(as.data.frame(perd_part), row.names = FALSE)
cat("\n-- Fiabilidad por deciles (variante base, partición aleatoria, LightGBM) --\n")
print(as.data.frame(tab_fia %>% filter(variante == "base", particion == "aleatoria", modelo == "LightGBM") %>%
                      mutate(across(where(is.double), ~ round(.x, 4)))), row.names = FALSE)
cat(sprintf("\nTiempo total: %.1f min\n", min_total))
cat("============================================================\n")
