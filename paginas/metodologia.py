"""Cómo se hizo: definiciones, datos, modelos y métricas reales, auditoría de equidad, tus datos, ruta humana, ODS 8 y fuentes."""
import streamlit as st

from nucleo import componentes as C
from nucleo import datos as D
from nucleo import graficas as G
from nucleo import textos as T

S = T.MET_SECCIONES
met = D.metricas()
fo, ing = met["formalidad"], met["ingreso"]


def _num(x: float, dec: int = 3) -> str:
    return f"{x:.{dec}f}".replace(".", ",")


def _tile(nombre: str, valor: str, ayuda: str) -> str:
    return f'<div class="tile mt"><span>{nombre}</span><b>{valor}</b><small>{ayuda}</small></div>'


st.html(f'<div class="met-intro">{T.MET_INTRO}</div>')

# 1. Definición
with st.expander(S["definicion"], expanded=True, icon=":material/verified_user:"):
    st.html(f'<p class="met-p">{T.MET_DEF_TEXTO.format(t=C.termino())}</p>' + C.garantias_html(tres_columnas=True)
            + f'<div class="met-caja"><b>{T.MET_DEF_DANE_TITULO}</b><p>{T.MET_DEF_DANE}</p>'
              f'<p>{D.notas()["nota_comparabilidad"]}</p></div>')

# 2. Datos
with st.expander(S["datos"], icon=":material/database:"):
    items = "".join(f"<li>{x.format(filas=D.entero(met['datos']['filas']))}</li>" for x in T.MET_DATOS)
    muestra = "".join(f'<div class="tile"><span>{a}</span><b class="sm">{b}</b></div>' for a, b in T.MET_MUESTRA)
    st.html(f'<ul class="met-ul">{items}</ul>'
            f'<div class="nota-ing">{D.notas()["nota_ingresos"]}</div><div class="nota-ing">{D.notas()["nota_5_millones"]}</div>'
            f'<div class="nota-ing">{T.MET_SALARIO}</div>'
            f'<h4 class="met-h4">{T.MET_MUESTRA_TITULO}</h4><div class="tiles">{muestra}</div><p class="note">{T.MET_MUESTRA_NOTA}</p>')

# 3. Modelos
with st.expander(S["modelos"], icon=":material/model_training:"):
    d = met["datos"]
    calib = D.tabla_modelo("calibracion_formalidad.csv")
    max_cal = max(abs(r["dif_pp"]) for r in calib) if calib else 0
    st.html(f'<p class="met-p">{T.MET_MOD_INTRO.format(test_pct=round(100 * d["test"] / d["filas"]), test=D.entero(d["test"]))}</p>')
    a, b = st.columns(2)
    with a:
        st.html(f'<h4 class="met-h4">{T.MET_MOD_FORMAL}</h4><div class="tiles one">'
                + _tile(T.MET_AUC[0], f'{_num(fo["AUC"])} <small>({_num(fo["AUC_IC95"][0])}–{_num(fo["AUC_IC95"][1])})</small>', T.MET_AUC[1])
                + _tile(T.MET_CALIB[0], f"±{_num(max_cal, 1)} pts", T.MET_CALIB[1].format(max=_num(max_cal, 1)))
                + _tile(T.MET_BRIER[0], _num(fo["Brier"]), T.MET_BRIER[1]) + "</div>")
    with b:
        st.html(f'<h4 class="met-h4">{T.MET_MOD_INGRESO}</h4><div class="tiles one">'
                + _tile(T.MET_R2[0], _num(ing["R2"], 2), T.MET_R2[1])
                + _tile(T.MET_MEDAE[0], D.cop(round(ing["MedAE"], -3)), T.MET_MEDAE[1])
                + _tile(T.MET_COB[0], f'{D.pct(ing["Cobertura_80"], 1)} %', T.MET_COB[1]) + "</div>")
    st.html(f'<h4 class="met-h4">{T.MET_SHAP_TITULO}</h4><p class="note">{T.MET_SHAP}</p>')
    shap = D.tabla_modelo("importancia_shap.csv")
    a, b = st.columns(2)
    for col, modelo, titulo, color in ((a, "formalidad", T.MET_MOD_FORMAL, G.FORMAL), (b, "ingreso", T.MET_MOD_INGRESO, G.ACENTO)):
        filas = sorted([r for r in shap if r["modelo"] == modelo], key=lambda r: -r["shap_pct"])
        with col:
            st.html(f'<div class="qsub">{titulo}</div>')
            st.plotly_chart(G.barras_h([T.SIM_ETIQUETA.get(r["variable"], "Año (fijo en 2025)") for r in filas],
                                       [r["shap_pct"] for r in filas], color=color, max_x=max(r["shap_pct"] for r in filas) * 1.1),
                            config=G.CONFIG, theme=None, key=f"g_met_shap_{modelo}")
    st.html(f'<div class="met-caja">{T.MET_LIMITES}</div>')

# 4. Equidad
with st.expander(S["equidad"], icon=":material/balance:"):
    ef = {(r["dimension"], r["grupo"]): r for r in D.tabla_modelo("auditoria_equidad_formalidad.csv")}
    ei = {(r["dimension"], r["grupo"]): r for r in D.tabla_modelo("auditoria_equidad_ingreso.csv")}
    max_dif = max(abs(r["dif_pp"]) for r in ef.values())
    st.html("".join(f'<p class="met-p">{f.format(max=_num(max_dif, 1))}</p>' for f in T.MET_EQ_FRASES))
    filas_html = ""
    for dim, nombre in T.MET_EQ_DIMENSIONES.items():
        claves = [k for k in ei if k[0] == dim]
        if dim == "departamento":
            claves = [k for k in claves if ei[k].get("marca")]
        if not claves:
            continue
        filas_html += f'<tr class="dim"><td colspan="6">{nombre}</td></tr>'
        for k in claves:
            f, i = ef.get(k, {}), ei[k]
            g = T.EXP_ETIQUETAS["sexo"].get(k[1], k[1]) if dim == "sexo" else ("Zona rural" if k[1] == "Resto" else k[1])
            dif = f.get("dif_pp")
            marca = f'<span class="tag">{T.MET_EQ_MARCA}</span>' if i.get("marca") else ""
            filas_html += (f'<tr><td>{g}</td><td>{("+" if dif and dif > 0 else "") + _num(dif, 2) if dif is not None else "—"}</td>'
                           f'<td>{_num(f["auc"]) if f.get("auc") is not None else "—"}</td><td>{_num(i["cociente"])}</td>'
                           f'<td>{D.pct(i["cobertura_80"], 1)} %</td><td>{marca}</td></tr>')
    st.html(f'<div class="tabla-scroll"><table class="eq-t"><thead><tr>{"".join(f"<th>{c}</th>" for c in T.MET_EQ_COLS)}</tr></thead>'
            f'<tbody>{filas_html}</tbody></table></div>')
    muj = ei.get(("sexo", "Femenino"), {}).get("cociente")
    if muj:
        st.html(f'<p class="note">{T.MET_EQ_INGRESO.format(muj=D.pct((1 - muj) * 100))}</p>')

# 5. Tus datos
with st.expander(S["tus_datos"], icon=":material/lock:"):
    st.html('<ul class="met-ul">' + "".join(f"<li>{x}</li>" for x in T.MET_TUS_DATOS) + "</ul>")

# 6. Persona
with st.expander(S["persona"], icon=":material/support_agent:"):
    st.html(C.ruta_humana_html() + f'<p class="note" style="margin-top:10px">{T.MET_PERSONA}</p>')

# 7. ODS 8
with st.expander(S["ods"], icon=":material/public:"):
    st.html("".join(f'<p class="met-p">{x}</p>' for x in T.MET_ODS))

# 8. Fuentes
with st.expander(S["fuentes"], icon=":material/menu_book:"):
    st.html('<ul class="met-ul fuentes">' + "".join(f"<li>{x}</li>" for x in T.MET_FUENTES) + "</ul>")
