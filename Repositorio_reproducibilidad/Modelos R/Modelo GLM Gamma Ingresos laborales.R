## =====================================================================
## MODELO GLM GAMMA (enlace log) -- INGRESO LABORAL
## Tesis: Solución web para análisis descriptivo y predicción de
## empleabilidad en Colombia -- Universidad Sergio Arboleda
## ---------------------------------------------------------------------
## Continúa "Modelo Lineal Ingresos laborales.R" (OLS v3 sobre log1p).
## Mismas 15 variables + edad^2 y misma partición 70/30 (semilla 123),
## para comparar OLS v3 vs GLM Gamma en igualdad de condiciones.
##
## Por qué Gamma con enlace log:
##  - El ingreso es > 0 y asimétrico, y su varianza crece con el nivel
##    (Var(Y) proporcional a mu^2). El GLM Gamma modela directamente la
##    heterocedasticidad que el OLS v3 mostró (Breusch-Pagan = 29,185).
##  - Predice la MEDIA en pesos sin retransformar. El OLS en log, al
##    devolverse con expm1(), predice aproximadamente la MEDIANA.
##  - Los coeficientes se siguen leyendo como exp(beta) - 1 (efecto %).
##
## Script AUTOCONTENIDO: corre en una sesión de R limpia.
## Lección aplicada del OLS: fórmula EXPLÍCITA (no "~ .") para que
## ninguna columna auxiliar se cuele como predictor (fuga de datos).
## =====================================================================

library(readr)
library(dplyr)
library(forcats)
library(car)
library(sandwich)
library(lmtest)
library(ggplot2)

## ----------------------------------------------------------------------
## 1. CARGA DE DATOS
## ----------------------------------------------------------------------
df_ocupados_carac_2023_2025 <- read_csv(
  "./Base de Años 2023-2025/df_ocupados_carac_2023_2025.csv",
  show_col_types = FALSE
)

## ----------------------------------------------------------------------
## 2. VARIABLES -- las mismas 15 del OLS v3 (edad^2 se crea en la fórmula)
## ----------------------------------------------------------------------
## Fuera (ya decidido en el OLS): etnia (ningún nivel significativo) y
## posicion_ocupacional (GVIF ajustado 4.61, redundante con tipo_contrato).
vars_modelo <- c(
  "ingreso_laboral_total", "log_ingreso_laboral_total",
  "edad", "sexo", "estado_civil", "sabe_leer_escribir",
  "asiste_institucion_educ", "nivel_educativo", "area_titulo_campo_amplio",
  "departamento", "zona", "tipo_contrato", "lugar_trabajo",
  "medio_consiguio_empleo", "sector_economico_seccion",
  "oficio_gran_grupo", "minutos_desplazamiento"
)

df <- df_ocupados_carac_2023_2025 %>% dplyr::select(all_of(vars_modelo))
rm(df_ocupados_carac_2023_2025); invisible(gc())

## ----------------------------------------------------------------------
## 3. COLAPSO DE "No aplica" en medio_consiguio_empleo (idéntico al OLS)
## ----------------------------------------------------------------------
df$medio_consiguio_empleo <- factor(df$medio_consiguio_empleo) %>%
  fct_collapse("No sabe" = c("No sabe", "No aplica")) %>%
  fct_collapse("Otro" = c("Otro medio", "No sabe"))

## Todas las categóricas a factor con los niveles de la base COMPLETA
## (orden alfabético = mismas categorías de referencia que el OLS), así
## predict() sobre test nunca encuentra un nivel desconocido.
df <- df %>% mutate(across(where(is.character), factor))

## ----------------------------------------------------------------------
## 4. TARGET EN PESOS -- Gamma exige y > 0 estricto
## ----------------------------------------------------------------------
df <- df %>% rename(ingreso = ingreso_laboral_total)

cat("Resumen del ingreso (pesos):\n"); print(summary(df$ingreso))
n_no_positivos <- sum(df$ingreso <= 0, na.rm = TRUE)
cat("Filas con ingreso <= 0:", n_no_positivos, "\n")
cat("Filas con ingreso NA:  ", sum(is.na(df$ingreso)), "\n")
## Si n_no_positivos > 0, esas filas se excluyen SOLO del ajuste y la
## evaluación del Gamma (paso 6), y la comparación final se hace sobre
## el mismo subconjunto de test para ambos modelos.

## ----------------------------------------------------------------------
## 5. PARTICIÓN 70/30 -- idéntica a la del OLS v3 (mismo n, misma semilla)
## ----------------------------------------------------------------------
set.seed(123)
n <- nrow(df)
indices_train <- sample(seq_len(n), size = 0.7 * n)
train <- df[indices_train, ]
test  <- df[-indices_train, ]
cat("Train:", nrow(train), "| Test:", nrow(test), "\n")   # esperado 379,077 | 162,462

## Fórmulas explícitas (mismo orden de términos en ambas -> los
## coeficientes del OLS sirven como valores iniciales del Gamma)
rhs <- paste(
  "edad + I(edad^2) + sexo + estado_civil + sabe_leer_escribir +",
  "asiste_institucion_educ + nivel_educativo + area_titulo_campo_amplio +",
  "departamento + zona + tipo_contrato + lugar_trabajo +",
  "medio_consiguio_empleo + sector_economico_seccion +",
  "oficio_gran_grupo + minutos_desplazamiento"
)
f_ols   <- as.formula(paste("log_ingreso_laboral_total ~", rhs))
f_gamma <- as.formula(paste("ingreso ~", rhs))

## ----------------------------------------------------------------------
## 6. MODELOS SOBRE TRAIN
## ----------------------------------------------------------------------
## 6a. OLS v3 (referencia). Chequeo de reproducción: en test debe dar
##     R² = 0.5897 y MAPE = 36.67% (paso 8).
modelo_ols <- lm(f_ols, data = train)

## 6b. GLM Gamma(log)
train_g <- train[train$ingreso > 0, ]
test_g  <- test[test$ingreso > 0, ]

valores_iniciales <- coef(modelo_ols)
valores_iniciales[is.na(valores_iniciales)] <- 0

tiempo_gamma <- system.time(
  modelo_gamma <- glm(f_gamma,
                      family  = Gamma(link = "log"),
                      data    = train_g,
                      start   = valores_iniciales,
                      control = glm.control(maxit = 50))
)
cat("Tiempo de ajuste (seg):", round(tiempo_gamma["elapsed"], 1), "\n")
cat("¿Convergió?:", modelo_gamma$converged, "| Iteraciones:", modelo_gamma$iter, "\n")

## ----------------------------------------------------------------------
## 7. RESULTADOS DEL GLM GAMMA
## ----------------------------------------------------------------------
summary(modelo_gamma)

phi   <- summary(modelo_gamma)$dispersion   # dispersión estimada
shape <- 1 / phi                            # parámetro de forma de la Gamma
cat("Dispersión (phi):", round(phi, 4), "| Forma (1/phi):", round(shape, 3), "\n")
cat("Coef. de variación implícito (sqrt(phi)):", round(sqrt(phi), 3), "\n")

pseudo_r2 <- 1 - modelo_gamma$deviance / modelo_gamma$null.deviance
cat("Pseudo-R² de devianza (train):", round(pseudo_r2, 4), "\n")
cat("AIC:", round(AIC(modelo_gamma), 1), "\n")

## 7a. VIF (control: debe quedar igual que en el OLS)
car::vif(modelo_gamma)

## 7b. Efectos porcentuales exp(beta) - 1 con errores robustos HC1
##     (por si la función de varianza Gamma no es exactamente la correcta)
coef_rob_gamma <- coeftest(modelo_gamma,
                           vcov = vcovHC(modelo_gamma, type = "HC1"))

tabla_efectos <- data.frame(
  termino    = rownames(coef_rob_gamma),
  beta       = coef_rob_gamma[, 1],
  se_robusto = coef_rob_gamma[, 2],
  p_robusto  = coef_rob_gamma[, 4],
  efecto_pct = (exp(coef_rob_gamma[, 1]) - 1) * 100,
  row.names  = NULL
)
print(tabla_efectos %>% arrange(desc(abs(efecto_pct))) %>% head(25), digits = 4)

## ¿Cuántos coeficientes cambian de significancia (5%) clásica vs robusta?
p_clasico_g <- summary(modelo_gamma)$coefficients[, 4]
p_robusto_g <- coef_rob_gamma[, 4]
cambios_g <- data.frame(p_clasico_g, p_robusto_g)[(p_clasico_g < 0.05) != (p_robusto_g < 0.05), ]
cat("Coeficientes que cambian de significancia:", nrow(cambios_g), "\n")
print(cambios_g)

## 7c. Edad del pico de ingreso (comparar con 53.9 años del OLS)
b <- coef(modelo_gamma)
cat("Edad del pico (Gamma):", round(-b["edad"] / (2 * b["I(edad^2)"]), 1), "años\n")

## 7d. Ranking de relevancia por variable (Wald tipo II, como en el
##     informe de empleabilidad)
ranking_gamma <- car::Anova(modelo_gamma, type = "II", test.statistic = "Wald")
print(ranking_gamma[order(-ranking_gamma$Chisq), ])

## ----------------------------------------------------------------------
## 8. DIAGNÓSTICOS DEL GLM (sobre muestra de train para graficar)
## ----------------------------------------------------------------------
set.seed(123)
idx_diag <- sample(nrow(train_g), 20000)
diag_df <- data.frame(
  edad       = train_g$edad[idx_diag],
  y          = train_g$ingreso[idx_diag],
  mu         = fitted(modelo_gamma)[idx_diag],
  res_dev    = residuals(modelo_gamma, type = "deviance")[idx_diag],
  res_pear   = residuals(modelo_gamma, type = "pearson")[idx_diag]
)

## 8a. Residuos de devianza vs. valor ajustado: no debería quedar
##     embudo (si la función de varianza es la correcta) ni curva.
ggplot(diag_df, aes(x = log(mu), y = res_dev)) +
  geom_point(alpha = 0.1, size = 0.5) +
  geom_smooth(method = "loess", color = "#6E1423") +
  geom_hline(yintercept = 0, linetype = "dashed") +
  labs(title = "GLM Gamma -- residuos de devianza vs. log(ajustado)",
       x = "log(mu ajustado)", y = "Residuo de devianza")

## 8b. Residuos de devianza vs. edad (¿edad^2 sigue siendo suficiente?)
ggplot(diag_df, aes(x = edad, y = res_dev)) +
  geom_point(alpha = 0.1, size = 0.5) +
  geom_smooth(method = "loess", color = "#6E1423") +
  geom_hline(yintercept = 0, linetype = "dashed") +
  labs(title = "GLM Gamma -- residuos de devianza vs. edad")

## 8c. Prueba de Park: ¿es correcta la función de varianza Var ∝ mu^k?
##     Pendiente de log((y - mu)^2) sobre log(mu):
##       ~1 -> tipo Poisson | ~2 -> Gamma (lo que asumimos) | ~3 -> Inversa Gaussiana
park <- lm(log((y - mu)^2) ~ log(mu), data = diag_df)
cat("Prueba de Park -- pendiente k:", round(coef(park)[2], 3),
    "(IC 95%:", round(confint(park)[2, ], 3), ")\n")

## 8d. QQ de residuos de devianza (para Gamma deben ser aprox. simétricos)
qqnorm(diag_df$res_dev, main = "QQ-plot residuos de devianza (muestra 20,000)")
qqline(diag_df$res_dev, col = "#6E1423")

## ----------------------------------------------------------------------
## 9. COMPARACIÓN EN TEST: OLS v3 vs GLM Gamma
## ----------------------------------------------------------------------
## 9a. Chequeo de reproducción del OLS sobre el test completo
pred_log_ols <- predict(modelo_ols, newdata = test)
cat("OLS -- R² test (log):", round(cor(pred_log_ols, test$log_ingreso_laboral_total)^2, 4),
    "(esperado 0.5897)\n")
cat("OLS -- MAPE test:", round(mean(abs((expm1(pred_log_ols) - test$ingreso) / test$ingreso)) * 100, 2),
    "(esperado 36.67)\n")

## 9b. Predicciones sobre el MISMO subconjunto de test (ingreso > 0)
pred_log_ols_g <- predict(modelo_ols, newdata = test_g)
real <- test_g$ingreso

## OLS "mediana": retransformación simple, como en el OLS v3
pred_ols_mediana <- expm1(pred_log_ols_g)
## OLS "media": corrección smearing de Duan (comparación justa con el Gamma,
## que predice la media)
factor_smearing <- mean(exp(residuals(modelo_ols)))
pred_ols_media  <- exp(pred_log_ols_g) * factor_smearing - 1
## GLM Gamma: predice la media directamente
pred_gamma <- predict(modelo_gamma, newdata = test_g, type = "response")

cat("Factor smearing de Duan:", round(factor_smearing, 4), "\n")

metricas <- function(p, r) c(
  RMSE        = sqrt(mean((p - r)^2)),
  MAE         = mean(abs(p - r)),
  MedAE       = median(abs(p - r)),          # error típico, robusto a la cola
  MAPE        = mean(abs((p - r) / r)) * 100,
  R2_log      = cor(log(p), log(r))^2,       # comparable con el R² del OLS
  Sesgo_medio = mean(p - r),                 # > 0 sobreestima, < 0 subestima
  Ratio_media = mean(p) / mean(r)            # 1 = recupera el ingreso promedio
)

comparacion <- rbind(
  OLS_v3_mediana = metricas(pred_ols_mediana, real),
  OLS_v3_smearing = metricas(pred_ols_media, real),
  GLM_Gamma      = metricas(pred_gamma, real)
)
print(round(comparacion, 4))

## ----------------------------------------------------------------------
## 10. INTERVALOS DE PREDICCIÓN DEL 80% -- cobertura real en test
## ----------------------------------------------------------------------
## OLS: cuantiles empíricos de los residuos de train (el método vigente)
q_res <- quantile(residuals(modelo_ols), c(0.10, 0.90))
lo_ols <- expm1(pred_log_ols_g + q_res[1])
hi_ols <- expm1(pred_log_ols_g + q_res[2])

## Gamma: cuantiles de la distribución Gamma ajustada para cada perfil
##   media = mu, forma = 1/phi -> escala = mu * phi
lo_gam <- qgamma(0.10, shape = shape, scale = pred_gamma * phi)
hi_gam <- qgamma(0.90, shape = shape, scale = pred_gamma * phi)

cobertura <- data.frame(
  modelo          = c("OLS v3 (empírico)", "GLM Gamma (paramétrico)"),
  cobertura_pct   = c(mean(real >= lo_ols & real <= hi_ols),
                      mean(real >= lo_gam & real <= hi_gam)) * 100,   # ideal: 80
  ancho_mediano   = c(median(hi_ols - lo_ols), median(hi_gam - lo_gam))
)
print(cobertura)

## Ejemplo para el simulador: perfil con media predicha de $2,000,000
cat("Gamma -- rango 80% para mu = $2,000,000:",
    format(round(qgamma(c(0.10, 0.90), shape = shape, scale = 2e6 * phi)), big.mark = ","), "\n")

## 10b. Visual: predicho vs. real (Gamma), escala log10
set.seed(123)
idx_vis <- sample(length(real), 20000)
ggplot(data.frame(real = real[idx_vis], pred = pred_gamma[idx_vis]),
       aes(x = real, y = pred)) +
  geom_point(alpha = 0.1, size = 0.5) +
  geom_abline(slope = 1, intercept = 0, color = "#6E1423", linetype = "dashed") +
  scale_x_log10(labels = scales::comma) +
  scale_y_log10(labels = scales::comma) +
  labs(title = "GLM Gamma -- ingreso predicho vs. real (test, escala log10)",
       x = "Ingreso real (COP)", y = "Ingreso predicho (COP)")

## ----------------------------------------------------------------------
## 11. GUARDAR TABLAS PARA EL INFORME (CSV pequeños, sin imágenes)
## ----------------------------------------------------------------------
dir_salida <- "./Modelos R/resultados_glm_gamma"
dir.create(dir_salida, showWarnings = FALSE)
write_csv(tabla_efectos, file.path(dir_salida, "efectos_gamma_hc1.csv"))
write_csv(data.frame(modelo = rownames(comparacion), comparacion),
          file.path(dir_salida, "comparacion_test_ols_vs_gamma.csv"))
write_csv(cobertura, file.path(dir_salida, "cobertura_intervalos_80.csv"))
write_csv(data.frame(variable = rownames(ranking_gamma), as.data.frame(ranking_gamma)),
          file.path(dir_salida, "ranking_wald_gamma.csv"))

## ----------------------------------------------------------------------
## 12. RESUMEN PARA PEGAR EN LA CONVERSACIÓN
## ----------------------------------------------------------------------
cat("\n================ RESUMEN GLM GAMMA ================\n")
cat("Filas ingreso <= 0 excluidas:", n_no_positivos, "\n")
cat("Convergió:", modelo_gamma$converged, "| iteraciones:", modelo_gamma$iter,
    "| tiempo (s):", round(tiempo_gamma["elapsed"], 1), "\n")
cat("phi:", round(phi, 4), "| forma:", round(shape, 3),
    "| pseudo-R² devianza:", round(pseudo_r2, 4), "\n")
cat("Edad pico:", round(-b["edad"] / (2 * b["I(edad^2)"]), 1),
    "| Park k:", round(coef(park)[2], 3), "\n")
cat("Coeficientes que cambian con HC1:", nrow(cambios_g), "\n")
print(round(comparacion, 4))
print(cobertura)
cat("===================================================\n")

anio <- read_csv("./Base de Años 2023-2025/df_ocupados_carac_2023_2025.csv",
                 col_select = "anio", show_col_types = FALSE)$anio
df$anio <- factor(anio)                      # mismo orden de filas que df
train <- df[indices_train, ]; test <- df[-indices_train, ]

modelo_ols_anio <- lm(update(f_ols, . ~ . + anio), data = train)
coef(modelo_ols_anio)[grep("^anio", names(coef(modelo_ols_anio)))]   # esperado ~ +0.11 y +0.20

pred_anio <- predict(modelo_ols_anio, newdata = test)
cat("R² test con anio:", round(cor(pred_anio, test$log_ingreso_laboral_total)^2, 4), "(v3: 0.5897)\n")
cat("MAPE con anio:", round(mean(abs((expm1(pred_anio) - test$ingreso) / test$ingreso)) * 100, 2), "(v3: 36.67)\n")


## VIF de control (anio debería salir limpio, ~1.0)
car::vif(modelo_ols_anio)["anio", ]

## AIC comparable (mismo train)
AIC(modelo_ols, modelo_ols_anio)

## Métricas completas: mediana vs smearing
smear_v4 <- mean(exp(residuals(modelo_ols_anio)))
cat("Factor smearing v4:", round(smear_v4, 4), "(v3: 1.1009)\n")
print(round(rbind(
  OLS_v4_mediana  = metricas(expm1(pred_anio), test$ingreso),
  OLS_v4_smearing = metricas(exp(pred_anio) * smear_v4 - 1, test$ingreso)
), 4))

## Cobertura del intervalo empírico 80%
q_res_v4 <- quantile(residuals(modelo_ols_anio), c(0.10, 0.90))
lo_v4 <- expm1(pred_anio + q_res_v4[1]); hi_v4 <- expm1(pred_anio + q_res_v4[2])
cat("Cobertura 80% v4:", round(mean(test$ingreso >= lo_v4 & test$ingreso <= hi_v4) * 100, 2),
    "| ancho mediano:", format(round(median(hi_v4 - lo_v4)), big.mark = ","), "(v3: 1,465,243)\n")

## Robustez HC1: ¿algún coeficiente cambia de significancia vs v3?
coef_rob_v4 <- coeftest(modelo_ols_anio, vcov = vcovHC(modelo_ols_anio, type = "HC1"))
coef_rob_v4[grep("^anio", rownames(coef_rob_v4)), ]


## Ajuste final con todos los datos
modelo_ingreso_v4 <- lm(update(f_ols, . ~ . + anio), data = df,
                        model = FALSE, y = FALSE)   # reduce tamaño en disco

simulador_ingreso_v4 <- list(
  modelo   = modelo_ingreso_v4,
  q_res    = quantile(residuals(modelo_ingreso_v4), c(0.10, 0.90)),
  smearing = mean(exp(residuals(modelo_ingreso_v4))),
  anio_ref = "2025"
)

dir_v4 <- "./Modelos R/resultados_ols_v4"
dir.create(dir_v4, showWarnings = FALSE)
saveRDS(simulador_ingreso_v4, file.path(dir_v4, "simulador_ingreso_v4.rds"))

## Coeficientes con errores HC1 para el informe
coef_v4_hc1 <- coeftest(modelo_ingreso_v4, vcov = vcovHC(modelo_ingreso_v4, type = "HC1"))
write_csv(data.frame(termino = rownames(coef_v4_hc1), unclass(coef_v4_hc1),
                     efecto_pct = (exp(coef_v4_hc1[, 1]) - 1) * 100, row.names = NULL),
          file.path(dir_v4, "coeficientes_v4_hc1.csv"))

## Función de predicción (siempre en pesos del año de referencia)
predecir_ingreso <- function(perfil, obj = simulador_ingreso_v4) {
  perfil$anio <- obj$anio_ref
  eta <- predict(obj$modelo, newdata = perfil)
  data.frame(mediana = expm1(eta),
             p10     = expm1(eta + obj$q_res[1]),
             p90     = expm1(eta + obj$q_res[2]))
}

## 1. ¿Se guardaron los archivos?
file.info(list.files(dir_v4, full.names = TRUE))[, c("size", "mtime")]

## 2. Parámetros del simulador (ajuste con las 541k filas)
cat("n:", nobs(simulador_ingreso_v4$modelo),
    "| R² ajustado:", round(summary(simulador_ingreso_v4$modelo)$adj.r.squared, 4), "\n")
cat("Smearing:", round(simulador_ingreso_v4$smearing, 4), "\n")
print(simulador_ingreso_v4$q_res)
print(coef_v4_hc1[grep("^anio|edad", rownames(coef_v4_hc1)), ])

b4 <- coef(simulador_ingreso_v4$modelo)
cat("Edad del pico v4:", round(-b4["edad"] / (2 * b4["I(edad^2)"]), 1), "años (v3: 53.9)\n")

## 3. Prueba de la función con 3 perfiles reales de la base
set.seed(42)
perfiles <- df[sample(nrow(df), 3), ]
cbind(perfiles[, c("edad", "nivel_educativo", "tipo_contrato", "anio", "ingreso")],
      round(predecir_ingreso(perfiles)))

m_lite <- simulador_ingreso_v4$modelo
for (k in c("residuals", "fitted.values", "effects")) m_lite[[k]] <- NULL
m_lite$qr <- list(pivot = m_lite$qr$pivot)      # predict() solo usa el pivote

sim_lite <- simulador_ingreso_v4
sim_lite$modelo <- m_lite

## Debe dar TRUE: mismas predicciones que el objeto completo
all.equal(predecir_ingreso(perfiles), predecir_ingreso(perfiles, sim_lite))

saveRDS(sim_lite, file.path(dir_v4, "simulador_ingreso_v4_lite.rds"))
cat("Tamaño lite (MB):", round(file.size(file.path(dir_v4, "simulador_ingreso_v4_lite.rds")) / 1e6, 2), "\n")


sim <- readRDS("./Modelos R/resultados_ols_v4/simulador_ingreso_v4_lite.rds")
cl
predecir_ingreso <- function(perfil, obj = sim) {
  perfil$anio <- obj$anio_ref
  eta <- predict(obj$modelo, newdata = perfil)
  data.frame(mediana = expm1(eta),
             p10     = expm1(eta + obj$q_res[1]),
             p90     = expm1(eta + obj$q_res[2]))
}

## Perfil escrito a mano, como llegaría desde el simulador
persona <- data.frame(
  edad = 30, sexo = "Femenino", estado_civil = "Soltero(a)", sabe_leer_escribir = "Sí",
  asiste_institucion_educ = "No", nivel_educativo = "Universitaria",
  area_titulo_campo_amplio = "06 TECNOLOGÍAS DE LA INFORMACIÓN Y LA COMUNICACIÓN (TIC)",
  departamento = "Bogotá D.C.", zona = "Cabecera", tipo_contrato = "Indefinido",
  lugar_trabajo = "Local fijo / oficina / fábrica",
  medio_consiguio_empleo = "Envió hoja de vida a empresas",
  sector_economico_seccion = "J - INFORMACIÓN Y COMUNICACIONES",
  oficio_gran_grupo = "PROFESIONALES, CIENTÍFICOS E INTELECTUALES",
  minutos_desplazamiento = 45
)
round(predecir_ingreso(persona))