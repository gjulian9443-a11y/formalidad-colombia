"""Simula un trabajo: entrada (3 opciones), 14 preguntas, resumen editable, resultado con ¿Y si…?
y verificador de las 6 garantías. Todo dentro de fragmentos para no recargar la página."""
import streamlit as st

from nucleo import componentes as C
from nucleo import datos as D
from nucleo import graficas as G
from nucleo import ia as IA
from nucleo import modelo as M
from nucleo import textos as T

PAGINAS = st.session_state["_paginas"]
ss = st.session_state
ss.setdefault("sim_paso", "inicio")
ss.setdefault("sim_resp", {})
ss.setdefault("sim_i", 0)


def listo() -> bool:
    r = ss["sim_resp"]
    return M.completo(r) and M.validar(r)["ok"]


# Entrada desde otras páginas (botones de los capítulos, Inicio, portada)
_ent = ss.pop("simulador_entrada", None)
if _ent == "verificador":
    ss["sim_paso"] = "verificador"
elif _ent:
    if _ent in T.SIM_FOCO_NOMBRE:
        ss["sim_foco"] = _ent
    if listo():
        ss["sim_paso"] = "resultado"
    elif ss["sim_paso"] in ("verificador", "resultado"):
        ss["sim_paso"] = "inicio"


def ir(paso: str, **extra) -> None:
    ss["sim_paso"] = paso
    for k, v in extra.items():
        ss[k] = v
    st.rerun(scope="fragment")


def _dif_100(a: float, b: float) -> str:
    """Diferencia en puntos («+6 puntos»), con las cifras redondeadas que se ven."""
    n = round(b) - round(a)
    return T.YS_DIF_IGUAL if n == 0 else (T.YS_DIF_MAS if n > 0 else T.YS_DIF_MENOS).format(n=abs(n))


def _signo(x: float, dec: int = 0) -> str:
    return ("+" if x >= 0 else "−") + D.pct(abs(x), dec)


# ---------------------------------------------------------------------------
# 1. Entrada
# ---------------------------------------------------------------------------
def vista_inicio() -> None:
    with st.container(key="card_sim_intro"):
        st.html(f'<div class="ch"><h3>{T.SIM_INTRO_TITULO}</h3><p class="sim-intro">{T.SIM_INTRO.format(t=C.termino())}</p></div>')
        foco = ss.get("sim_foco")
        if foco:
            st.html(f'<div class="warn">{T.SIM_FOCO_AVISO.format(var=T.SIM_FOCO_NOMBRE[foco])}</div>')
    with st.container(key="fila_entradas", horizontal=True):
        for clave, titulo, texto, ic in T.SIM_ENTRADAS:
            with st.container(key=f"clic_sim_{clave}"):
                acento = " acc" if clave == "preguntas" else ""
                st.html(f'<div class="go go-col"><span class="ic{acento}">{C.icono(ic, "#A3520F" if acento else "#164E63")}</span>'
                        f'<span><b>{titulo}</b><small>{texto}</small></span>'
                        f'<span class="cta{acento}">{T.SIM_ENTRADA_CTA[clave]} ›</span></div>')
                if st.button(titulo, key=f"btn_sim_{clave}"):
                    if clave == "asistente":
                        C.dialogo_asistente()
                    elif clave == "verificador":
                        ir("verificador")
                    else:
                        ir("preguntas")
    st.html(f'<div class="nota-ing">{T.SIM_DATOS_AVISO}</div>')


# ---------------------------------------------------------------------------
# 2. Preguntas, una a la vez
# ---------------------------------------------------------------------------
def _widget(var: str, actual):
    clave = f"w_{var}"
    if var == "edad":
        return st.number_input(var, min_value=15, max_value=99, step=1, value=int(actual) if actual is not None else None,
                               placeholder="Ej.: 30", key=clave, label_visibility="collapsed")
    if var == "minutos_desplazamiento":
        # Por rangos: la persona elige y el modelo recibe un valor representativo del rango.
        valores = [v for v, *_ in T.MINUTOS_OPCIONES]
        idx = M.minutos_rango(actual) if actual is not None else None
        elegido = st.radio(var, list(range(len(valores))), index=idx, format_func=lambda i: T.MINUTOS_OPCIONES[i][1],
                           key=clave + "_r", label_visibility="collapsed")
        if elegido is None:
            return None
        # Si ya venía un número (asistente) dentro del mismo rango, se conserva.
        if actual is not None and M.minutos_rango(actual) == elegido:
            return actual
        return valores[elegido]
    ops = M.opciones(var)
    idx = ops.index(actual) if actual in ops else None
    fmt = lambda o: M.texto_opcion(var, o)
    if len(ops) <= 6:
        return st.radio(var, ops, index=idx, format_func=fmt, key=clave, label_visibility="collapsed")
    return st.selectbox(var, ops, index=idx, format_func=fmt, key=clave, placeholder=T.SIM_ELEGIR,
                        label_visibility="collapsed")


def vista_preguntas() -> None:
    resp = dict(ss["sim_resp"])
    activas = M.preguntas_activas(resp)
    i = min(ss["sim_i"], len(activas) - 1)
    var = activas[i]
    bloque, pregunta, ayuda = T.SIM_PREGUNTAS[var]
    editando = ss.get("sim_editando", False)

    with st.container(key="card_sim_q"):
        avance = (i + 1) / len(activas) * 100
        st.html(f'<div class="prog"><span>{T.SIM_PROGRESO.format(n=i + 1, total=len(activas), bloque=T.SIM_BLOQUES[bloque])}</span>'
                f'<div class="pbar"><i style="width:{avance:.0f}%"></i></div></div>'
                f'<div class="simq"><h2>{pregunta}</h2>' + (f"<p>{ayuda}</p>" if ayuda else "") + "</div>")
        valor = _widget(var, resp.get(var))

        errores, avisos = [], []
        if valor is not None:
            tent = M.ajustar({**resp, var: valor})
            v = M.validar(tent, parcial=True)
            errores = [M.mensaje(e, tent) for e in v["errores"] if var in M.variables_de(e)]
            avisos = [M.mensaje(a, tent) for a in v["advertencias"] if var in M.variables_de(a)]
        for m in errores:
            st.html(f'<div class="err">{m}</div>')
        for m in avisos:
            st.html(f'<div class="warn">{m}</div>')

        ultima = i == len(activas) - 1
        etiqueta = T.SIM_VOLVER_RESUMEN if editando else (T.SIM_IR_RESUMEN if ultima else T.SIM_SIGUIENTE)
        with st.container(key="sim_nav", horizontal=True):
            if st.button(T.SIM_ATRAS, key="sim_atras", disabled=editando):
                if i == 0:
                    ir("inicio")
                ss["sim_i"] = i - 1
                st.rerun(scope="fragment")
            numerica = M.es_numerica(var) and var != "minutos_desplazamiento"
            if st.button(etiqueta, key="sim_sig", type="primary", disabled=(valor is None and not numerica) or bool(errores)):
                if valor is None:      # la edad se escribe y se hace clic sin Enter: avisar si quedó vacía
                    ss["sim_falta_num"] = True
                    st.rerun(scope="fragment")
                ss.pop("sim_falta_num", None)
                if resp.get(var) != valor:
                    ss.get("sim_origen", set()).discard(var)
                resp[var] = valor
                resp = M.ajustar(resp)
                ss["sim_resp"] = resp
                nuevas = M.preguntas_activas(resp)
                if editando:
                    # Si cambió el nivel y ahora pide área, se pregunta antes de volver.
                    if var == "nivel_educativo" and "area_titulo_campo_amplio" in nuevas and \
                            resp.get("area_titulo_campo_amplio") in (None, T.SIN_TITULO):
                        ss["sim_i"] = nuevas.index("area_titulo_campo_amplio")
                        st.rerun(scope="fragment")
                    ss.pop("sim_editando", None)
                    ir("resumen")
                pos = nuevas.index(var) + 1
                if ss.get("sim_faltan"):   # viene del asistente: solo las preguntas sin respuesta
                    pos = next((k for k in range(pos, len(nuevas)) if resp.get(nuevas[k]) in (None, "")), len(nuevas))
                    if pos >= len(nuevas):
                        ss.pop("sim_faltan", None)
                if pos >= len(nuevas):
                    ir("resumen")
                ss["sim_i"] = pos
                st.rerun(scope="fragment")
        if valor is None:
            falta_num = ss.pop("sim_falta_num", False) and M.es_numerica(var)
            st.html(f'<div class="{"warn" if falta_num else "nota-ing"}">{T.SIM_FALTA_NUMERO if falta_num else T.SIM_FALTA}</div>')


# ---------------------------------------------------------------------------
# 3. Resumen editable
# ---------------------------------------------------------------------------
def vista_resumen() -> None:
    resp = M.ajustar(ss["sim_resp"])
    activas = M.preguntas_activas(resp)
    v = M.validar(resp)
    con_error = {x for e in v["errores"] for x in M.variables_de(e)}

    with st.container(key="card_sim_resumen"):
        st.html(f'<div class="ch"><h3>{T.SIM_RESUMEN_TITULO}</h3><p>{T.SIM_RESUMEN_SUB}</p></div>')
        if ss.get("sim_origen"):
            st.html(f'<div class="warn sm">{T.SIM_HV_NOTA}</div>')
        for bloque, nombre in T.SIM_BLOQUES.items():
            st.html(f'<div class="kk-s">{nombre}</div>')
            for var in [x for x in activas if T.SIM_PREGUNTAS[x][0] == bloque]:
                clave = f"res_err_{var}" if var in con_error else f"res_{var}"
                with st.container(key=clave, horizontal=True, vertical_alignment="center"):
                    hv = '<i class="hv">HV</i>' if var in ss.get("sim_origen", set()) else ""
                    st.html(f'<div class="rr"><span>{T.SIM_ETIQUETA[var]}</span><b>{M.texto_opcion(var, resp.get(var))}</b>{hv}</div>')
                    if st.button(T.SIM_CAMBIAR, key=f"cam_{var}", type="tertiary"):
                        ir("preguntas", sim_i=activas.index(var), sim_editando=True)
        if v["errores"]:
            st.html(f'<div class="err"><b>{T.SIM_HAY_ERRORES}</b><br>'
                    + "<br>".join(M.mensaje(e, resp) for e in v["errores"]) + "</div>")
        if v["advertencias"]:
            st.html(f'<div class="warn"><b>{T.SIM_AVISOS_TITULO}</b><br>'
                    + "<br>".join(M.mensaje(a, resp) for a in v["advertencias"]) + "</div>")
        with st.container(key="sim_nav", horizontal=True):
            if st.button(T.SIM_ATRAS, key="res_atras"):
                ir("preguntas", sim_i=len(activas) - 1)
            if st.button(T.SIM_VER_RESULTADO, key="res_ver", type="primary", disabled=not v["ok"]):
                ss.pop("sim_ys", None)
                ss.pop("sim_ys_res", None)
                ir("resultado")


# ---------------------------------------------------------------------------
# 4. Resultado
# ---------------------------------------------------------------------------
def _nombre_factor(var: str, resp: dict) -> str:
    return f"{T.SIM_ETIQUETA[var]}: {M.texto_opcion(var, resp[var])}"


def _filas_factores(lista: list[dict], resp: dict, unidad: str, color: str) -> str:
    lista = [f for f in lista if f["tipo"] == "factor"]
    if not lista:
        return f'<p class="note">{T.RES_SIN_FACTORES}</p>'
    mx = max(abs(f["efecto"]) for f in lista) or 1
    out = ""
    for f in lista:
        w = abs(f["efecto"]) / mx * 100
        dec = 1 if unidad == T.RES_UNIDAD_FORMAL else 0
        out += (f'<div class="fx"><span class="n">{_nombre_factor(f["variable"], resp)}</span>'
                f'<span class="b"><i style="width:{w:.0f}%;background:{color}"></i></span>'
                f'<b>{_signo(f["efecto"], dec)} {unidad}</b></div>')
    return out


def _bloque_factores(r: dict, resp: dict, unidad: str) -> None:
    a, b = st.columns(2)
    with a:
        st.html(f'<div class="fx-h sube">{T.RES_SUBE}</div>' + _filas_factores(r["factores_suben"], resp, unidad, G.FORMAL))
    with b:
        st.html(f'<div class="fx-h baja">{T.RES_BAJA}</div>' + _filas_factores(r["factores_bajan"], resp, unidad, G.ACENTO))


def _frases_factores(fs: list[dict], resp: dict, k: int = 2) -> list[str]:
    """Las k características que más pesan, como frases («trabajar en Bogotá D.C.»), sin repetir «en casa»."""
    out, vistas = [], set()
    casa = resp.get("lugar_trabajo") == "En vivienda propia" and int(float(resp.get("minutos_desplazamiento") or 1)) == 0
    for f in fs:
        if f["tipo"] != "factor":
            continue
        var = f["variable"]
        if casa and var in ("lugar_trabajo", "minutos_desplazamiento"):
            if "casa" in vistas:
                continue
            vistas.add("casa")
        out.append(M.frase_factor(var, resp[var]))
        if len(out) == k:
            break
    return out


def _y(xs: list[str]) -> str:
    # «que el trabajo sea en Arauca y que se consiga por avisos»: no repetir «el trabajo»
    xs = [xs[0]] + [x.replace("que el trabajo ", "que ", 1).replace("el trabajo fuera ", "fuera ", 1)
                    .replace("el trabajo se consiguiera ", "se consiguiera ", 1) if "trabajo" in xs[0] else x for x in xs[1:]]
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + T.FRASE_Y + xs[-1]


def _explicacion(pf: dict, pi: dict, resp: dict, ref: dict | None) -> str:
    dep = resp["departamento"]
    prob = pf["porcentaje"]
    frases = [T.RES_EXPLICA[0].format(prob=D.pct(prob), t=C.termino())]
    if ref:
        dif = prob - ref["pct_formal_pleno"]
        args = dict(dep=dep, ref=D.pct(ref["pct_formal_pleno"]))
        frases.append(T.RES_COMP_IGUAL.format(**args) if abs(dif) < 1 else (T.RES_COMP_MAS if dif > 0 else T.RES_COMP_MENOS).format(**args))
    sube, baja = _frases_factores(pf["factores_suben"], resp), _frases_factores(pf["factores_bajan"], resp)
    if sube and baja:
        frases.append(T.RES_EXPLICA[1].format(sube=_y(sube), baja=_y(baja)))
    elif sube:
        frases.append(T.RES_SOLO_SUBE.format(sube=_y(sube)))
    elif baja:
        frases.append(T.RES_SOLO_BAJA.format(baja=_y(baja)))
    frases.append(T.RES_EXPLICA[2].format(med=D.ingreso_texto(pi["ingreso_mediana"]), p10=D.millones(pi["intervalo_80"]["p10"]),
                                          p90=D.millones(pi["intervalo_80"]["p90"])))
    frases.append(T.RES_EXPLICA[3])
    return " ".join(frases)


def _datos_resultado(pf: dict, pi: dict, resp: dict, ref: dict | None) -> dict:
    """JSON que recibe la IA: solo cifras del resultado (nada de la hoja de vida)."""
    r = lambda x: None if x is None else round(float(x), 1)
    fac = lambda fs, dec: [{"caracteristica": T.SIM_ETIQUETA[f["variable"]], "valor": M.texto_opcion(f["variable"], resp[f["variable"]]),
                            "efecto": round(f["efecto"], dec)} for f in fs if f["tipo"] == "factor"]
    return {
        "probabilidad_formal_pleno_pct": round(pf["porcentaje"]), "departamento": resp["departamento"],
        "promedio_departamento_2025_pct": r(ref["pct_formal_pleno"]) if ref else None,
        "diferencia_vs_departamento_puntos": round(pf["porcentaje"] - ref["pct_formal_pleno"]) if ref else None,
        "suben_la_probabilidad_puntos": fac(pf["factores_suben"], 1), "bajan_la_probabilidad_puntos": fac(pf["factores_bajan"], 1),
        "lo_que_mas_ayuda": _frases_factores(pf["factores_suben"], resp),
        "lo_que_mas_la_baja": _frases_factores(pf["factores_bajan"], resp),
        "ingreso_tipico": round(pi["ingreso_mediana"], -3), "ingreso_p10": round(pi["intervalo_80"]["p10"], -3),
        "ingreso_p90": round(pi["intervalo_80"]["p90"], -3),
        "mediana_departamento_2025": ref.get("mediana_ingreso") if ref else None,
        "suben_el_ingreso_pct": fac(pi["factores_suben"], 0), "bajan_el_ingreso_pct": fac(pi["factores_bajan"], 0),
        "menos_preciso": M.menos_preciso(resp), "nota_ingresos": D.notas()["nota_ingresos"],
    }


def vista_resultado() -> None:
    resp = M.ajustar(ss["sim_resp"])
    if not M.completo(resp):
        ir("resumen")
    pred = M.predecir(resp)
    pf, pi = pred["formalidad"], pred["ingreso"]
    dep = resp["departamento"]
    ref = M.referencia(dep)
    v = M.validar(resp)

    # Encabezado del perfil
    with st.container(key="card_res_perfil"):
        chips = "".join(f"<span>{M.texto_opcion(x, resp[x])}</span>" for x in
                        ("edad", "sexo", "nivel_educativo", "departamento", "sector_economico_seccion", "oficio_gran_grupo"))
        with st.container(horizontal=True, vertical_alignment="center", key="res_cab"):
            st.html(f'<div class="perfil"><b>{T.RES_PERFIL}</b><div class="chips">{chips}</div></div>')
            with st.container(horizontal=True, key="res_cab_btn"):
                if st.button(T.RES_EDITAR, key="res_editar", icon=":material/edit:"):
                    ir("resumen")
                if st.button(T.RES_NUEVO, key="res_nuevo", icon=":material/restart_alt:"):
                    for k in [k for k in ss.keys() if str(k).startswith(("sim_", "w_", "ysw_", "ver_"))]:
                        del ss[k]
                    ir("inicio")
    if v["advertencias"]:
        st.html(f'<div class="warn"><b>{T.SIM_AVISOS_TITULO}</b><br>'
                + "<br>".join(M.mensaje(a, resp) for a in v["advertencias"]) + "</div>")

    # Probabilidad e ingreso: misma fila, mismo peso
    with st.container(key="fila_res"):
        izq, der = st.columns(2)
        with izq:
            with st.container(key="card_res_prob"):
                st.html(f'<div class="ch"><h3>{T.RES_PROB_TITULO.format(t=C.termino())}</h3></div>')
                st.plotly_chart(G.medidor(pf["porcentaje"], ref["pct_formal_pleno"] if ref else None), config=G.CONFIG,
                                theme=None, key="g_medidor")
                if ref:
                    dif = pf["porcentaje"] - ref["pct_formal_pleno"]
                    if abs(dif) < 0.5:
                        pill, cls = T.RES_PROB_PILL_IGUAL.format(dep=dep), ""
                    elif dif > 0:
                        pill, cls = T.RES_PROB_PILL_MAS.format(dep=dep), " up"
                    else:
                        pill, cls = T.RES_PROB_PILL_MENOS.format(dep=dep), " down"
                    st.html(f'<div class="pillc"><span class="pill{cls}">{pill}</span></div>'
                            f'<div class="note c">{T.RES_PROB_REF.format(dep=dep, pct=D.pct(ref["pct_formal_pleno"], 1))}</div>')
        with der:
            with st.container(key="card_res_ing"):
                p10, p90, med = pi["intervalo_80"]["p10"], pi["intervalo_80"]["p90"], pi["ingreso_mediana"]
                ref_med = ref["mediana_ingreso"] if ref and ref.get("mediana_ingreso") else None
                st.html(f'<div class="ch"><h3>{T.RES_ING_TITULO}</h3><p>{T.RES_ING_SUB}</p></div>'
                        f'<div class="big-ing">{D.millones(med)}</div>')
                st.plotly_chart(G.rango_ingreso(p10, med, p90, ref_med), config=G.CONFIG, theme=None, key="g_rango")
                notas = f'<div class="pillc"><span class="pill">{T.RES_ING_PILL.format(p10=D.millones(p10), p90=D.millones(p90))}</span></div>'
                if ref_med:
                    notas += f'<div class="note c">{T.RES_ING_REF.format(dep=dep, med=D.millones(ref_med))}</div>'
                if M.menos_preciso(resp):
                    notas += f'<div class="warn sm">{T.RES_MENOS_PRECISO}</div>'
                notas += f'<div class="nota-ing">{D.notas()["nota_ingresos"]}</div>'
                st.html(notas)

    # Explicación (por reglas; en la fase 7 la escribe el asistente con este mismo respaldo)
    datos_ia = _datos_resultado(pf, pi, resp, ref)
    ss["sim_ultimo"] = datos_ia            # el chat del asistente puede explicarlo
    with st.container(key="card_res_explica"):
        with st.spinner(T.IA_PENSANDO):
            texto, origen = IA.explicar("resultado", datos_ia, _explicacion(pf, pi, resp, ref))
        st.html(f'<div class="explica"><span class="av"></span><div><b>{T.RES_EXPLICA_TITULO}</b>'
                f'<p>{texto}</p><small class="ia-pie">{IA.pie_explicacion(origen)}</small></div></div>')

    # Factores SHAP
    with st.container(key="card_res_fact"):
        st.html(f'<div class="ch"><h3>{T.RES_FACT_TITULO}</h3><p>{T.RES_FACT_SUB}</p></div>')
        t1, t2 = st.tabs([T.RES_TAB_FORMAL, T.RES_TAB_INGRESO])
        with t1:
            _bloque_factores(pf, resp, T.RES_UNIDAD_FORMAL)
        with t2:
            _bloque_factores(pi, resp, "%")
            s = pi["contribuciones"].get("sexo")
            if s is not None:
                import math
                ef = 100 * (math.exp(s) - 1)
                notas = ""
                if abs(ef) >= 1:
                    notas += T.RES_BRECHA_SEXO.format(grupo=T.RES_BRECHA_GRUPO[resp["sexo"]], x=D.pct(abs(ef)),
                                                      sentido="más" if ef > 0 else "menos")
                if resp["sexo"] == "Femenino":
                    notas += (" " if notas else "") + T.RES_NOTA_MUJERES
                if notas:
                    st.html(f'<div class="note brecha">{notas}</div>')

    y_si(resp, pf, pi)

    # 6 garantías + verificador
    with st.container(key="card_res_gar"):
        st.html(f'<div class="ch"><h3>{T.RES_GAR_TITULO}</h3><p>{T.RES_GAR_SUB}</p></div>' + C.garantias_html(tres_columnas=True))
        if st.button(T.RES_GAR_BOTON, key="res_ver_gar", icon=":material/fact_check:"):
            ir("verificador")

    # Aviso y ruta humana
    st.html(f'<div class="aviso-res">{T.AVISO_ORIENTATIVO_HTML}</div>' + C.ruta_humana_html())


# ---------------------------------------------------------------------------
# 5. ¿Y si…? (fragmento propio: cambiar selectores no recarga el resultado)
# ---------------------------------------------------------------------------
@st.fragment
def y_si(resp: dict, pf: dict, pi: dict) -> None:
    base = {v: resp[v] for v in T.YS_VARS}
    if ss.get("sim_ys_base") != base:
        ss["sim_ys_base"] = base
        ss.pop("sim_ys_res", None)
        for v in T.YS_VARS:
            ss.pop(f"ysw_{v}", None)
    for v, val in ss.pop("sim_ys_preset", {}).items():   # viene de Explora → "Simular un trabajo en este sector"
        ss[f"ysw_{v}"] = val
    foco = ss.get("sim_foco")

    with st.container(key="card_ys"):
        st.html(f'<div class="ch"><h3>{T.YS_TITULO}</h3><p>{T.YS_SUB}</p></div>')
        ys = {}
        with st.container(key="ys_grid"):
            for v in T.YS_VARS:
                ops = M.opciones(v)
                actual = ss.get(f"ysw_{v}", base[v])
                estado = "on" if actual != base[v] else ("foco" if v == foco else "off")
                with st.container(key=f"ys_{estado}_{v}"):
                    if estado == "foco":
                        st.html(f'<span class="ys-foco">{T.YS_FOCO}</span>')
                    extra = {} if f"ysw_{v}" in ss else {"index": ops.index(base[v]) if base[v] in ops else 0}
                    ys[v] = st.selectbox(T.SIM_ETIQUETA[v], ops, format_func=lambda o, v=v: M.texto_opcion(v, o),
                                         key=f"ysw_{v}", **extra)
        cambios = [v for v in T.YS_VARS if ys[v] != base[v]]
        with st.container(key="ys_btns", horizontal=True):
            comparar = st.button(T.YS_COMPARAR, key="ys_comparar", type="primary", disabled=not cambios)
            if st.button(T.YS_RESTABLECER, key="ys_reset", disabled=not cambios):
                for v in T.YS_VARS:
                    ss.pop(f"ysw_{v}", None)
                ss.pop("sim_ys_res", None)
                ss.pop("sim_foco", None)
                st.rerun(scope="fragment")

        if comparar:
            esc = M.ajustar({**resp, **{v: ys[v] for v in cambios}})
            val = M.validar(esc)
            if not val["ok"]:
                ss["sim_ys_res"] = {"cambios": {v: ys[v] for v in cambios},
                                    "error": " ".join(M.mensaje(e, esc) for e in val["errores"])}
            else:
                p2 = M.predecir(esc)
                solos = {}
                for v in cambios:
                    e1 = M.ajustar({**resp, v: ys[v]})
                    if M.validar(e1)["ok"]:
                        solos[v] = M.predecir(e1)["formalidad"]["porcentaje"] - pf["porcentaje"]
                ss["sim_ys_res"] = {"cambios": {v: ys[v] for v in cambios}, "prob": p2["formalidad"]["porcentaje"],
                                    "ing": p2["ingreso"]["ingreso_mediana"], "solos": solos}

        res = ss.get("sim_ys_res")
        if not cambios:
            st.html(f'<div class="nota-ing">{T.YS_SIN_CAMBIOS}</div>')
        if res and res["cambios"] == {v: ys[v] for v in cambios} and cambios:
            if res.get("error"):
                st.html(f'<div class="err">{T.YS_ERROR.format(msg=res["error"])}</div>')
                return
            a, b = pf["porcentaje"], res["prob"]
            ia, ib = pi["ingreso_mediana"], res["ing"]
            dpp, dpct = b - a, (ib / ia - 1) * 100
            n = len(cambios)
            col = T.YS_COL_NUEVO.format(n=n, cambios="cambio" if n == 1 else "cambios")
            cls = lambda x: "up" if x > 0.05 else ("down" if x < -0.05 else "")
            st.html(
                f'<table class="ys-t"><thead><tr><th></th><th>{T.YS_COL_ACTUAL}</th><th>{col}</th><th>{T.YS_COL_DIF}</th></tr></thead><tbody>'
                f'<tr><td>{T.YS_FILA_PROB}</td><td>{D.pct(a)} %</td><td><b>{D.pct(b)} %</b></td>'
                f'<td class="{cls(dpp)}">{_dif_100(a, b)}</td></tr>'
                f'<tr><td>{T.YS_FILA_ING}</td><td>{D.millones(ia)}</td><td><b>{D.millones(ib)}</b></td>'
                f'<td class="{cls(dpct)}">{_signo(dpct)} %</td></tr></tbody></table>'
            )
            si = _y([M.frase_cambio(v, ys[v]) for v in cambios])
            n_dif = abs(round(b) - round(a))
            dif = T.YS_DIF_TEXTO["igual" if n_dif == 0 else ("mas" if b > a else "menos")].format(n=n_dif)
            frases = [T.YS_SIGNIFICA[0].format(cambios=si, a=D.pct(a), b=D.pct(b), dif=dif)]
            ing_args = dict(ia=D.millones(ia), ib=D.millones(ib))
            frases.append((T.YS_ING_IGUAL if abs(dpct) < 1 else (T.YS_ING_SUBE if dpct > 0 else T.YS_ING_BAJA)).format(**ing_args))
            mayor = None
            if n > 1 and res["solos"]:
                mv = max(res["solos"], key=lambda v: abs(res["solos"][v]))
                x = round(res["solos"][mv])
                sentido = T.YS_MAYOR_IGUAL if x == 0 else (T.YS_MAYOR_SUBE if x > 0 else T.YS_MAYOR_BAJA).format(
                    a=D.pct(a), b=D.pct(a + res["solos"][mv]))
                mayor = f"cambiar {T.SIM_FOCO_NOMBRE[mv]}: {sentido}"
                frases.append(T.YS_SIGNIFICA[1].format(mayor=T.SIM_FOCO_NOMBRE[mv], mayor_sentido=sentido))
            if (dpp > 0.5 and dpct < -1) or (dpp < -0.5 and dpct > 1):
                frases.append(T.YS_SIGNIFICA[2])
            frases.append(T.YS_SIGNIFICA[3])
            datos_ia = {
                "cambios": [{"caracteristica": T.SIM_ETIQUETA[v], "antes": M.texto_opcion(v, base[v]), "despues": M.texto_opcion(v, ys[v])}
                            for v in cambios],
                "si_dicho_sencillo": "Si " + si, "cambio_que_mas_pesa": mayor,
                "probabilidad_antes_pct": round(a), "probabilidad_despues_pct": round(b), "diferencia_puntos": round(dpp),
                "ingreso_antes": round(ia, -3), "ingreso_despues": round(ib, -3), "diferencia_ingreso_pct": round(dpct),
                "efecto_de_cada_cambio_solo_puntos": {T.SIM_ETIQUETA[v]: round(x) for v, x in res["solos"].items()},
                "sentidos_opuestos": (dpp > 0.5 and dpct < -1) or (dpp < -0.5 and dpct > 1),
            }
            with st.spinner(T.IA_PENSANDO):
                texto, origen = IA.explicar("y_si", datos_ia, " ".join(frases))
            st.html(f'<div class="explica"><span class="av"></span><div><b>{T.YS_SIGNIFICA_TITULO}</b>'
                    f'<p>{texto}</p><small class="ia-pie">{IA.pie_explicacion(origen)}</small></div></div>')


# ---------------------------------------------------------------------------
# 6. Verificador de las 6 garantías (sin modelo)
# ---------------------------------------------------------------------------
def vista_verificador() -> None:
    with st.container(key="card_ver"):
        st.html(f'<div class="ch"><h3>{T.VER_TITULO}</h3><p>{T.VER_SUB}</p></div>')
        respuestas = {}
        for k, titulo, _ in T.GARANTIAS:
            with st.container(key=f"ver_fila_{k}", horizontal=True, vertical_alignment="center"):
                st.html(f'<div class="verq"><span class="ic">{C.icono(k)}</span><span><b>{titulo}</b>'
                        f'<small>{T.VER_PREGUNTAS[k]}</small></span></div>')
                respuestas[k] = st.segmented_control(titulo, T.VER_OPCIONES, key=f"ver_{k}", label_visibility="collapsed")
        nombres = {k: t for k, t, _ in T.GARANTIAS}
        hechas = [k for k, r in respuestas.items() if r]
        if len(hechas) < 6:
            st.html(f'<div class="nota-ing">{T.VER_FALTAN.format(n=len(hechas))}</div>')
        else:
            no = [nombres[k] for k, r in respuestas.items() if r == "No"]
            nose = [nombres[k] for k, r in respuestas.items() if r == "No sé"]
            baja = lambda x: x if x.isupper() else x.lower()
            lista = lambda xs: ", ".join(map(baja, xs[:-1])) + (" y " if len(xs) > 1 else "") + baja(xs[-1])
            if no:
                (t, d), cls = T.VER_NO_FORMAL, "nf"
                d = d.format(lista=lista(no))
                if nose:
                    d += " " + T.VER_NO_SE[1].format(lista=lista(nose))
            elif nose:
                (t, d), cls = T.VER_NO_SE, "ns"
                d = d.format(lista=lista(nose))
            else:
                (t, d), cls = T.VER_FORMAL, "fp"
            st.html(f'<div class="ver-res {cls}"><b>{t}</b><span>{d}</span></div>')
        with st.container(key="sim_nav", horizontal=True):
            if st.button(T.VER_VOLVER, key="ver_volver"):
                ir("resultado" if listo() else "inicio")
            if st.button(T.VER_SIMULAR, key="ver_simular", type="primary"):
                ir("resultado" if listo() else "preguntas")
    st.html(C.ruta_humana_html())


VISTAS = {"inicio": vista_inicio, "preguntas": vista_preguntas, "resumen": vista_resumen,
          "resultado": vista_resultado, "verificador": vista_verificador}


@st.fragment
def flujo() -> None:
    VISTAS.get(ss["sim_paso"], vista_inicio)()


flujo()
