###############################################################################
# Validacion Ingreso v4 sin_como.R
# Modelo de ingreso laboral con INGRESO REAL (pesos de dic 2025) y las
# validaciones pedidas por el tutor:
#   [38] target = log1p(ingreso REAL); retransformación con Duan (smearing);
#        errores estándar robustos HC1 del OLS
#   [25] evaluar SOLO con ingresos observados (sin los 7,670 imputados) y entrenar
#        sin ellos; se compara contra entrenar/evaluar con todos
#   [36] partición por hogar y validación temporal (2023-24 -> 2025)
#   [39] método del rango: nivel nominal 80%, cobertura global y ancho
#   [40][41] cobertura y sesgo por subgrupo (edad incl. 15-17, sexo, nivel educativo,
#        zona, año, grupo, departamentos de solo capital)
#   [34] justificación de sexo en el modelo (aporte, F test, sesgo del efecto)
#
# Modelos (sin tipo_contrato): OLS (edad + edad^2) y LightGBM (255 hojas, min 50,
# lr 0.05, rondas por CV en el train del escenario principal).
# Intervalo 80%: predicción puntual + cuantiles 10/90 de los residuos por grupo
# (grupo = Posgrado gran ciudad / Posgrado resto / Sin posgrado). OLS: residuos del
# propio ajuste; LightGBM: residuos fuera de muestra (OOF) del escenario principal.
#
# REQUIERE el dataset de la limpieza v4 con la columna `ingreso_imputado`
# (limpieza_2023_2025_v4.py, versión v4b). Si no existe, el script se detiene.
#
# VARIANTE sin_como (Opción A, 28 nov 2026): quita medio_consiguio_empleo, lugar_trabajo y
# minutos_desplazamiento para alinear el modelo con lo que pregunta el simulador [35].
# Además: intervalo 80% con cuantiles por grupo x banda de edad (celdas con n<200 usan el
# cuantil del grupo) [41]; se reporta junto al intervalo original (modelos *_int_edad).
# Compara contra resultados_ingreso_v4/metricas_ingreso_v4.csv (variables completas).

# NO modifica ningún script ni resultado existente. NO genera gráficos.
# Tablas en Modelos R/resultados_ingreso_v4_sin_como/
#
# RAPIDO <- TRUE: omite LightGBM (solo OLS, ~10 min). Completo: ~40-60 min.
###############################################################################

for (pk in c("sandwich", "lmtest")) if (!requireNamespace(pk, quietly = TRUE)) install.packages(pk)
library(readr); library(dplyr); library(forcats); library(lightgbm)
library(sandwich); library(lmtest)
t_script <- Sys.time()
options(width = 200)

## 0. Parámetros --------------------------------------------------------------
ruta_csv <- "./Base de Años 2023-2025/df_ocupados_carac_2023_2025.csv"
dir_out  <- "./Modelos R/resultados_ingreso_v4_sin_como"
dir.create(dir_out, showWarnings = FALSE, recursive = TRUE)

RAPIDO      <- FALSE
N_HILOS     <- max(1, parallel::detectCores() - 1)
MAX_RONDAS  <- 5000
PARADA_TEMP <- 100
N_FOLDS     <- 5
num_vars    <- c("edad")

x_ing <- c("edad", "sexo", "estado_civil", "sabe_leer_escribir", "asiste_institucion_educ",
           "nivel_educativo", "area_titulo_campo_amplio", "departamento", "zona",
           "sector_economico_seccion", "oficio_gran_grupo", "anio")
y_var <- "log_ingreso_laboral_real"

params_i <- list(objective = "regression", metric = "l2", learning_rate = 0.05,
                 num_leaves = 255, min_data_in_leaf = 50,
                 feature_fraction = 0.8, bagging_fraction = 0.8, bagging_freq = 1,
                 lambda_l2 = 1, num_threads = N_HILOS, seed = 123, verbose = -1,
                 feature_pre_filter = FALSE)

## 1. Datos -------------------------------------------------------------------
cols <- unique(c("ingreso_laboral_real", y_var, "ingreso_imputado", "directorio", "secuencia_p", x_ing))
hdr <- names(read_csv(ruta_csv, n_max = 0, show_col_types = FALSE))
faltan <- setdiff(cols, hdr)
if (length(faltan)) stop("Faltan columnas en el CSV: ", paste(faltan, collapse = ", "),
                         ". Corre limpieza_2023_2025_v4.py (v4b) para generarlas.")
df <- read_csv(ruta_csv, col_select = all_of(cols), show_col_types = FALSE)
df <- df %>% mutate(across(where(is.character), factor)) %>%
  rename(real = ingreso_laboral_real)
df$hogar <- paste(df$directorio, df$secuencia_p)
anio_num <- df$anio
df$anio  <- factor(df$anio)
df$depto_solo_capital <- ave(df$zona == "Resto", df$departamento, FUN = sum) == 0
df <- as.data.frame(df)
stopifnot(nrow(df) == 541539, !anyNA(df), all(df$real > 0), all(df$ingreso_imputado %in% 0:1))
cat(sprintf("Filas: %d | imputadas: %d (%.2f%%)\n", nrow(df), sum(df$ingreso_imputado),
            100 * mean(df$ingreso_imputado)))
cat("Departamentos solo capital:", paste(sort(unique(as.character(df$departamento[df$depto_solo_capital]))), collapse = ", "), "\n")

grupo_de <- function(d) ifelse(
  d$nivel_educativo %in% c("Especialización", "Maestría", "Doctorado"),
  ifelse(d$departamento %in% c("Bogotá D.C.", "Antioquia", "Valle del Cauca", "Atlántico"),
         "Posgrado gran ciudad", "Posgrado resto"),
  "Sin posgrado")
df$grupo <- grupo_de(df)
df$banda_edad <- cut(df$edad, c(-Inf, 17, 24, 34, 44, 54, 64, Inf),
                     labels = c("15-17", "18-24", "25-34", "35-44", "45-54", "55-64", "65+"))
cat("Rango de edad:", range(df$edad), "| n 15-17 años:", sum(df$banda_edad == "15-17"), "\n")

## 2. Particiones y escenarios -----------------------------------------------------
set.seed(123); idx_a <- sample(seq_len(nrow(df)), size = 0.7 * nrow(df))
set.seed(123); hogares <- unique(df$hogar); h_tr <- sample(hogares, size = round(0.7 * length(hogares)))
idx_h <- which(df$hogar %in% h_tr)
idx_t <- which(anio_num %in% c(2023, 2024))
particiones <- list(
  aleatoria = list(tr = idx_a, anio = TRUE),
  hogar     = list(tr = idx_h, anio = TRUE),
  temporal  = list(tr = idx_t, anio = FALSE))
for (nm in names(particiones)) particiones[[nm]]$te <- setdiff(seq_len(nrow(df)), particiones[[nm]]$tr)
stopifnot(length(intersect(df$hogar[particiones$hogar$tr], df$hogar[particiones$hogar$te])) == 0)

escenarios <- list(
  aleatoria_obs   = list(part = "aleatoria", tr_obs = TRUE,  te_obs = TRUE),   # principal [25]
  aleatoria_todos = list(part = "aleatoria", tr_obs = FALSE, te_obs = FALSE),  # como antes
  hogar_obs       = list(part = "hogar",     tr_obs = TRUE,  te_obs = TRUE),
  temporal_obs    = list(part = "temporal",  tr_obs = TRUE,  te_obs = TRUE))

armar <- function(es) {
  pt <- particiones[[es$part]]
  tr <- pt$tr; te <- pt$te
  if (es$tr_obs) tr <- tr[df$ingreso_imputado[tr] == 0]
  if (es$te_obs) te <- te[df$ingreso_imputado[te] == 0]
  ok <- rep(TRUE, length(te))                                  # niveles no vistos en train
  # en la partición temporal anio no es predictor (2025 no está en el train): no se revisa
  vars_chk <- setdiff(x_ing, c(num_vars, if (!pt$anio) "anio"))
  for (v in vars_chk) ok <- ok & (df[[v]][te] %in% unique(df[[v]][tr]))
  list(tr = tr, te = te[ok], n_excl = sum(!ok), anio = pt$anio)
}

## 3. Funciones -------------------------------------------------------------------
met_ing <- function(pred_log, real_log, real, smear) {
  p_med <- expm1(pred_log); p_dua <- pmax(exp(pred_log) * smear - 1, 0)
  f <- function(p) c(MAE = mean(abs(p - real)), MedAE = median(abs(p - real)),
                     RMSE = sqrt(mean((p - real)^2)), MAPE = mean(abs(p - real) / real) * 100,
                     sesgo_medio_pct = 100 * (mean(p) / mean(real) - 1))
  a <- f(p_med); b <- f(p_dua)
  c(R2_log = 1 - sum((real_log - pred_log)^2) / sum((real_log - mean(real_log))^2),
    RMSE_log = sqrt(mean((real_log - pred_log)^2)),
    setNames(a, paste0(names(a), "_expm1")), setNames(b, paste0(names(b), "_duan")),
    Cociente_mediano = median(p_med / real), smear = smear)
}

q_por_grupo <- function(res, grupo) data.frame(grupo = grupo, r = res) %>%
  group_by(grupo) %>%
  summarise(q10 = unname(quantile(r, 0.10)), q90 = unname(quantile(r, 0.90)), .groups = "drop")

intervalo <- function(d_te, pred_log, qg) {
  q <- qg[match(d_te$grupo, qg$grupo), ]
  list(lo = expm1(pred_log + q$q10), hi = expm1(pred_log + q$q90))
}

q_por_celda <- function(res, grupo, banda, min_n = 200) {
  base <- q_por_grupo(res, grupo)
  ce <- data.frame(grupo = grupo, banda = banda, r = res) %>%
    group_by(grupo, banda) %>%
    summarise(n = n(), q10 = unname(quantile(r, 0.10)), q90 = unname(quantile(r, 0.90)), .groups = "drop")
  ce <- as.data.frame(ce)
  peq <- ce$n < min_n
  ce$q10[peq] <- base$q10[match(ce$grupo[peq], base$grupo)]
  ce$q90[peq] <- base$q90[match(ce$grupo[peq], base$grupo)]
  ce
}

intervalo_edad <- function(d_te, pred_log, qc, qg) {
  k <- match(paste(d_te$grupo, d_te$banda_edad), paste(qc$grupo, qc$banda))
  q10 <- qc$q10[k]; q90 <- qc$q90[k]
  na <- is.na(k)
  if (any(na)) { q10[na] <- qg$q10[match(d_te$grupo[na], qg$grupo)]
                 q90[na] <- qg$q90[match(d_te$grupo[na], qg$grupo)] }
  list(lo = expm1(pred_log + q10), hi = expm1(pred_log + q90))
}

masks_sub <- function(d) {
  m <- list(Global = rep(TRUE, nrow(d)))
  for (b in levels(d$banda_edad)) m[[paste("edad", b)]] <- d$banda_edad == b
  for (s in levels(d$sexo)) m[[paste("sexo", s)]] <- d$sexo == s
  for (z in levels(d$zona)) m[[paste("zona", z)]] <- d$zona == z
  for (a in levels(d$anio)) m[[paste("anio", a)]] <- d$anio == a
  for (g in unique(d$grupo)) m[[paste("grupo", g)]] <- d$grupo == g
  for (n in levels(d$nivel_educativo)) m[[paste("nivel", n)]] <- d$nivel_educativo == n
  m[["depto solo capital"]] <- d$depto_solo_capital
  m[["depto con resto"]] <- !d$depto_solo_capital
  m
}

tabla_sub <- function(d_te, real, pred_log, iv, esc, mod) {
  p <- expm1(pred_log)
  dentro <- real >= iv$lo & real <= iv$hi
  ancho <- iv$hi - iv$lo
  ms <- masks_sub(d_te)
  out <- lapply(names(ms), function(nm) {
    m <- ms[[nm]]
    if (sum(m) == 0) return(NULL)
    data.frame(escenario = esc, modelo = mod, subgrupo = nm, n = sum(m),
               cobertura_80 = 100 * mean(dentro[m]), ancho_mediano = median(ancho[m]),
               mediana_obs = median(real[m]), mediana_pred = median(p[m]),
               cociente_mediano = median(p[m] / real[m]))
  })
  bind_rows(out)
}

vars_de <- function(con_anio) if (con_anio) x_ing else setdiff(x_ing, "anio")

fit_ols <- function(d_tr, vars, con_model = FALSE) {
  rhs <- c(setdiff(vars, "edad"), "edad", "I(edad^2)")
  f <- as.formula(paste(y_var, "~", paste(rhs, collapse = " + ")))
  lm(f, data = d_tr[, c(y_var, vars)], model = con_model)
}

lgb_ds <- function(d_tr, vars) lgb.Dataset(data = data.matrix(d_tr[, vars]), label = d_tr[[y_var]],
                                           categorical_feature = setdiff(vars, num_vars),
                                           free_raw_data = FALSE, params = list(feature_pre_filter = FALSE))

## 4. LightGBM: rondas y residuos OOF en el escenario principal ---------------------
q_lgb <- NULL; q_lgb_e <- NULL; smear_lgb <- NA_real_; rondas <- NA_integer_
if (!RAPIDO) {
  a1 <- armar(escenarios$aleatoria_obs)
  d1 <- df[a1$tr, ]
  set.seed(2026)
  fold_id <- sample(rep_len(seq_len(N_FOLDS), nrow(d1)))
  folds <- unname(split(seq_len(nrow(d1)), fold_id))
  t0 <- Sys.time()
  cv <- lgb.cv(params = params_i, data = lgb_ds(d1, x_ing), nrounds = MAX_RONDAS, folds = folds,
               early_stopping_rounds = PARADA_TEMP, verbose = -1L, eval_freq = 1000L)
  rondas <- cv$best_iter
  X1 <- data.matrix(d1[, x_ing]); oof <- rep(NA_real_, nrow(X1))
  for (k in seq_along(folds))
    oof[folds[[k]]] <- predict(cv$boosters[[k]]$booster, X1[folds[[k]], , drop = FALSE],
                               num_iteration = cv$best_iter)
  stopifnot(!anyNA(oof))
  res_oof  <- d1[[y_var]] - oof
  q_lgb    <- q_por_grupo(res_oof, d1$grupo)
  q_lgb_e  <- q_por_celda(res_oof, d1$grupo, d1$banda_edad)
  smear_lgb <- mean(exp(res_oof))
  cat(sprintf("CV LightGBM ingreso: L2 CV = %.5f | rondas = %d | R2 OOF = %.4f | smear = %.4f | %.1f min\n",
              cv$best_score, rondas, cor(oof, d1[[y_var]])^2, smear_lgb,
              as.numeric(difftime(Sys.time(), t0, units = "mins"))))
  write_csv(as.data.frame(q_lgb), file.path(dir_out, "cuantiles_oof_lgbm.csv"))
  write_csv(q_lgb_e, file.path(dir_out, "cuantiles_oof_lgbm_grupo_edad.csv"))
  rm(cv, d1, X1, oof); invisible(gc(verbose = FALSE))
}

## 5. Ajuste y evaluación por escenario --------------------------------------------
res <- list(); sub_tabs <- list(); coef_hc <- NULL; sexo_tab <- NULL
for (en in names(escenarios)) {
  a <- armar(escenarios[[en]]); vars <- vars_de(a$anio)
  d_tr <- df[a$tr, ]; d_te <- df[a$te, ]
  real_log <- d_te[[y_var]]; real <- d_te$real
  cat(sprintf("\n[%s] train %d | test %d | filas de test excluidas por nivel no visto: %d\n",
              en, nrow(d_tr), nrow(d_te), a$n_excl))
  t0 <- Sys.time()

  # --- OLS ---
  m <- fit_ols(d_tr, vars, con_model = (en == "aleatoria_obs"))
  pr_o <- as.numeric(predict(m, newdata = d_te))
  smear_o <- mean(exp(residuals(m)))
  qg_o <- q_por_grupo(residuals(m), d_tr$grupo)
  res[[paste(en, "OLS")]] <- data.frame(escenario = en, modelo = "OLS", n_train = nrow(d_tr), n_test = nrow(d_te),
                                        t(met_ing(pr_o, real_log, real, smear_o)))
  iv_o <- intervalo(d_te, pr_o, qg_o)
  sub_tabs[[paste(en, "OLS")]] <- tabla_sub(d_te, real, pr_o, iv_o, en, "OLS")
  qc_o <- q_por_celda(residuals(m), d_tr$grupo, d_tr$banda_edad)
  iv_oe <- intervalo_edad(d_te, pr_o, qc_o, qg_o)
  sub_tabs[[paste(en, "OLS_int_edad")]] <- tabla_sub(d_te, real, pr_o, iv_oe, en, "OLS_int_edad")

  if (en == "aleatoria_obs") {
    # [38] errores robustos HC1
    ct_cl <- coeftest(m)
    ct_hc <- coeftest(m, vcov = vcovHC(m, type = "HC1"))
    coef_hc <- data.frame(termino = rownames(ct_hc), beta = ct_hc[, 1], se_clasico = ct_cl[, 2],
                          se_HC1 = ct_hc[, 2], razon_se = ct_hc[, 2] / ct_cl[, 2],
                          p_clasico = ct_cl[, 4], p_HC1 = ct_hc[, 4], row.names = NULL)
    sig_cambia <- sum((coef_hc$p_clasico < 0.05) != (coef_hc$p_HC1 < 0.05))
    cat(sprintf("HC1: razón mediana SE_HC/SE_clásico = %.3f | coeficientes cuya significancia (5%%) cambia: %d\n",
                median(coef_hc$razon_se), sig_cambia))
    write_csv(coef_hc %>% mutate(across(where(is.double), ~ signif(.x, 5))), file.path(dir_out, "ols_coeficientes_HC1.csv"))
    # [34] sexo: efecto y aporte
    b_sexo <- coef_hc[grepl("^sexo", coef_hc$termino), ]
    m_sin <- fit_ols(d_tr, setdiff(vars, "sexo"))
    pr_s <- as.numeric(predict(m_sin, newdata = d_te))
    an <- anova(m_sin, fit_ols(d_tr, vars))
    sexo_tab <- data.frame(
      termino = b_sexo$termino, efecto_pct = round(100 * (exp(b_sexo$beta) - 1), 2),
      ic95_inf_pct = round(100 * (exp(b_sexo$beta - 1.96 * b_sexo$se_HC1) - 1), 2),
      ic95_sup_pct = round(100 * (exp(b_sexo$beta + 1.96 * b_sexo$se_HC1) - 1), 2),
      F_aporte = round(an$F[2], 1), p_F = signif(an$`Pr(>F)`[2], 3),
      R2_log_con = round(1 - sum((real_log - pr_o)^2) / sum((real_log - mean(real_log))^2), 4),
      R2_log_sin = round(1 - sum((real_log - pr_s)^2) / sum((real_log - mean(real_log))^2), 4))
    write_csv(sexo_tab, file.path(dir_out, "ols_aporte_sexo.csv"))
    rm(m_sin); invisible(gc(verbose = FALSE))
  }
  rm(m); invisible(gc(verbose = FALSE))

  # --- LightGBM ---
  if (!RAPIDO) {
    m_l <- lgb.train(params = params_i, data = lgb_ds(d_tr, vars), nrounds = rondas, verbose = -1L)
    pr_l <- predict(m_l, data.matrix(d_te[, vars]))
    res[[paste(en, "LightGBM")]] <- data.frame(escenario = en, modelo = "LightGBM", n_train = nrow(d_tr), n_test = nrow(d_te),
                                               t(met_ing(pr_l, real_log, real, smear_lgb)))
    iv_l <- intervalo(d_te, pr_l, q_lgb)
    sub_tabs[[paste(en, "LightGBM")]] <- tabla_sub(d_te, real, pr_l, iv_l, en, "LightGBM")
    iv_le <- intervalo_edad(d_te, pr_l, q_lgb_e, q_lgb)
    sub_tabs[[paste(en, "LightGBM_int_edad")]] <- tabla_sub(d_te, real, pr_l, iv_le, en, "LightGBM_int_edad")
    rm(m_l); invisible(gc(verbose = FALSE))
  }
  cat(sprintf("[%s] listo en %.1f min\n", en, as.numeric(difftime(Sys.time(), t0, units = "mins"))))
}

tab_res <- bind_rows(res); rownames(tab_res) <- NULL
tab_res <- tab_res %>% mutate(across(where(is.double), ~ round(.x, 4)))
tab_sub <- bind_rows(sub_tabs) %>% mutate(across(where(is.double), ~ round(.x, 2)))
write_csv(tab_res, file.path(dir_out, "metricas_ingreso_v4_sin_como.csv"))
write_csv(tab_sub, file.path(dir_out, "cobertura_subgrupos_ingreso_v4_sin_como.csv"))

glob <- tab_sub %>% filter(subgrupo == "Global") %>%
  select(escenario, modelo, n, cobertura_80, ancho_mediano, mediana_obs, mediana_pred) %>%
  mutate(nivel_nominal = 80, dif_cobertura_pp = round(cobertura_80 - 80, 2))
write_csv(glob, file.path(dir_out, "metodo_rango_global_v4_sin_como.csv"))

min_total <- as.numeric(difftime(Sys.time(), t_script, units = "mins"))

###############################################################################
## RESUMEN PARA PEGAR
###############################################################################
cat("\n\n==================== RESUMEN PARA PEGAR ====================\n")
cat("Ingreso real v4 SIN_COMO (12 vars) | RAPIDO:", RAPIDO, "| imputados:", sum(df$ingreso_imputado), "\n")
cat("\n-- Métricas en test (pesos reales dic 2025; _expm1 = retransformación simple, _duan = con smearing) --\n")
print(as.data.frame(tab_res %>% select(escenario, modelo, n_test, R2_log, RMSE_log,
                                       MAE_expm1, MAPE_expm1, sesgo_medio_pct_expm1,
                                       MAE_duan, RMSE_duan, MAPE_duan, sesgo_medio_pct_duan,
                                       Cociente_mediano, smear)), row.names = FALSE)
cat("\n-- Método del rango: nivel nominal 80% vs cobertura global --\n"); print(as.data.frame(glob), row.names = FALSE)
cat("\n-- Cobertura 80% por subgrupo (escenario aleatoria_obs) --\n")
print(as.data.frame(tab_sub %>% filter(escenario == "aleatoria_obs", grepl("^(Global|edad|sexo|zona|depto)", subgrupo)) %>%
                      select(modelo, subgrupo, n, cobertura_80, ancho_mediano, cociente_mediano)), row.names = FALSE)
cat("\n-- Cobertura 80% por subgrupo (escenario temporal_obs) --\n")
print(as.data.frame(tab_sub %>% filter(escenario == "temporal_obs", grepl("^(Global|edad|sexo|zona|depto)", subgrupo)) %>%
                      select(modelo, subgrupo, n, cobertura_80, ancho_mediano, cociente_mediano)), row.names = FALSE)
cat("\n-- Comparación contra el modelo con variables completas (resultados_ingreso_v4) --\n")
f_prev <- file.path(dirname(dir_out), "resultados_ingreso_v4", "metricas_ingreso_v4.csv")
if (file.exists(f_prev)) {
  prev <- read_csv(f_prev, show_col_types = FALSE) %>%
    select(escenario, modelo, R2_log_completo = R2_log, MAE_expm1_completo = MAE_expm1, MAPE_expm1_completo = MAPE_expm1)
  cmp <- tab_res %>% select(escenario, modelo, R2_log, MAE_expm1, MAPE_expm1) %>%
    inner_join(prev, by = c("escenario", "modelo")) %>%
    mutate(dif_R2 = round(R2_log - R2_log_completo, 4), dif_MAE = round(MAE_expm1 - MAE_expm1_completo, 0))
  write_csv(cmp, file.path(dir_out, "comparacion_vs_completo.csv"))
  print(as.data.frame(cmp), row.names = FALSE)
} else cat("(no se encontró", f_prev, ")\n")
cat("\n-- Aporte de sexo (OLS, escenario principal, IC con HC1) --\n"); print(sexo_tab, row.names = FALSE)
cat("\n-- 10 términos con mayor |beta| y razón de SE (HC1 / clásico) --\n")
print(as.data.frame(coef_hc %>% arrange(desc(abs(beta))) %>% head(10) %>%
                      mutate(across(where(is.double), ~ round(.x, 4)))), row.names = FALSE)
cat(sprintf("\nTiempo total: %.1f min\n", min_total))
cat("============================================================\n")
