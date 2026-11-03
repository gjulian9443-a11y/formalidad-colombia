"""Panel del asistente (dentro de st.dialog): conversar y subir hoja de vida.
No guarda nada: el historial vive en st.session_state mientras la página está abierta."""
from __future__ import annotations

import re

import streamlit as st

from nucleo import cv as CV
from nucleo import datos as D
from nucleo import ia as IA
from nucleo import modelo as M
from nucleo import textos as T

ss = st.session_state


# ---------------------------------------------------------------------------
# Contexto de datos para el chat (solo cifras agregadas de la página)
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def _contexto_base() -> dict:
    A, P = D.inicio(), D.preguntas()
    r1 = lambda x: None if x is None else round(float(x), 1)
    nac = A["nacional_2023_2025"]
    ctx = {
        "definicion_formal_pleno": T.GARANTIAS_DEFINICION + " " + "; ".join(f"{t}: {d}" for _, t, d in T.GARANTIAS),
        "notas": D.notas(),
        "salario_minimo_2025": D.SALARIO_MINIMO_2025,
        "pais_2023_2025": {"pct_formal_pleno": r1(nac["pct_formal_pleno"]), "pct_no_formal": r1(nac["pct_no_formal"]),
                           "ingreso_tipico_formal_2025": nac.get("mediana_ingreso_formal"),
                           "ingreso_tipico_no_formal_2025": nac.get("mediana_ingreso_no_formal")},
        "por_anio": [{"anio": s["anio"], "pct_formal_pleno": r1(s["pct_formal_pleno"])} for s in A["serie_anual"]],
        "por_departamento": {d["departamento"]: r1(d["pct_formal_pleno"]) for d in P["p02"]["por_departamento"] if D.visible(d)},
        "garantias_pct_tiene": {g["nombre"]: r1(g["pct_tiene"]) for g in P["p01"]["garantias"]},
        "por_sector": [{"sector": T.SECTOR_CORTO.get(s["codigo"], s["codigo"]), "pct_del_empleo": r1(s["participacion"]),
                        "pct_formal_pleno": r1(s["pct_formal_pleno"]),
                        "ingreso_tipico_formal_2025": s.get("mediana_ingreso_formal") if D.visible(s, True) else None,
                        "ingreso_tipico_no_formal_2025": s.get("mediana_ingreso_no_formal") if D.visible(s, True) else None}
                       for s in P["p04"]["por_sector"] if D.visible(s)],
        "por_nivel_educativo": [{"nivel": n["nivel_educativo_agrupado"], "pct_formal_pleno": r1(n["pct_formal_pleno"]),
                                 "ingreso_tipico_2025": n.get("mediana_ingreso")} for n in P["p05"]["por_nivel"]],
        "por_zona": {z["zona"].replace("Resto", "Zona rural"): r1(z["pct_formal_pleno"]) for z in P["p06"]["por_zona"]},
        "por_edad": {t["tramo_edad"]: r1(t["pct_formal_pleno"]) for t in P["p06"]["por_tramo_edad"] if D.visible(t)},
        "por_sexo": {T.EXP_ETIQUETAS["sexo"].get(s["sexo"], s["sexo"]): r1(s["pct_formal_pleno"]) for s in P["p06"]["por_sexo"]},
        "como_consiguieron_el_trabajo": [{"camino": T.MEDIO_CORTO.get(m["medio_agrupado"], m["medio_agrupado"]),
                                          "pct_de_empleados": r1(m["participacion"]), "pct_formal_pleno": r1(m["pct_formal_pleno"])}
                                         for m in P["p07"]["por_medio"]],
    }
    return ctx


def contexto() -> dict:
    ctx = dict(_contexto_base())
    res = ss.get("sim_ultimo")
    if res:
        ctx["resultado_del_simulador_de_esta_persona"] = res
    return ctx


# ---------------------------------------------------------------------------
# Llenar el simulador conversando
# ---------------------------------------------------------------------------
def _faltantes(resp: dict) -> list[str]:
    return [v for v in M.preguntas_activas(resp) if resp.get(v) in (None, "")]


def _pregunta_html(var: str) -> str:
    _, pregunta, ayuda = T.SIM_PREGUNTAS[var]
    out = f"<b>{pregunta}</b>" + (f"<br><small>{ayuda}</small>" if ayuda else "")
    if var == "minutos_desplazamiento":
        out += f"<br><small>{T.LLENAR_MINUTOS_AYUDA}</small>"
    if not M.es_numerica(var):
        ops = M.opciones(var)
        if len(ops) <= 13:
            out += f"<br><small>{T.LLENAR_OPCIONES} " + " · ".join(f"{i}. {M.texto_opcion(var, o)}" for i, o in enumerate(ops, 1)) + "</small>"
    return out


def mapear(var: str, texto: str):
    """Respuesta libre → opción válida del modelo (reglas primero; la IA solo recibe esta respuesta corta)."""
    n = CV._norm(texto).strip(" .¡!¿?")
    if M.es_numerica(var):
        m = re.search(r"\d{1,3}", n)
        if not m:
            return None
        v = int(m.group())
        return v if (15 <= v <= 99 if var == "edad" else 0 <= v <= 300) else None
    ops = M.opciones(var)
    disp = {o: M.texto_opcion(var, o) for o in ops}
    if re.fullmatch(r"\d{1,2}", n) and 1 <= int(n) <= len(ops):
        return ops[int(n) - 1]
    if var == "sexo":
        if re.search(r"\b(mujer|femenin|f)\b", n):
            return "Femenino"
        if re.search(r"\b(hombre|masculin|m)\b", n):
            return "Masculino"
    if set(ops) == {"Sí", "No"}:
        if re.match(r"^(si|claro|correcto|afirmativo|s)\b", n):
            return "Sí"
        if re.match(r"^(no|n)\b", n):
            return "No"
    if var == "zona":
        if re.search(r"rural|campo|vereda|finca|corregimiento|centro poblado", n):
            return "Resto"
        if re.search(r"cabecera|ciudad|urbano|casco|pueblo|municipio", n):
            return "Cabecera"
    if var == "departamento":
        for dep, pats in CV.CIUDADES.items():
            if re.search(r"\b(" + pats + r")\b", n) and dep in ops:
                return dep
    if var == "sector_economico_seccion":
        r = CV._primer_match(CV.SECTOR_PALABRAS, n)
        cand = [o for o in ops if r and o.startswith(r[0] + " -")]
        if cand:
            return cand[0]
    if var == "oficio_gran_grupo":
        if re.search(r"^profesional|\bprofesional (en|de)\b", n):
            return "PROFESIONALES, CIENTÍFICOS E INTELECTUALES"
        r = CV._primer_match(CV.OFICIO_PALABRAS, n)
        if r and r[0] in ops:
            return r[0]
    if var == "medio_consiguio_empleo":
        for pat, op in ((r"amig|famil|conocid|colega|recomend|contacto|referid", "Familiares / amigos / colegas"),
                        (r"agencia|\bsena\b|bolsa|servicio publico|portal|computrabajo|elempleo|plataforma", "Agencia / bolsa de empleo / SENA / SPE"),
                        (r"convocatoria|concurso|meritos", "Convocatoria"), (r"aviso|clasificad|anuncio|periodico", "Avisos clasificados"),
                        (r"hoja de vida|\bcv\b|curriculum|aplique|aplicando|envie|enviando", "Envió hoja de vida a empresas")):
            if re.search(pat, n) and op in ops:
                return op
    exactas = [o for o in ops if n in (CV._norm(o), CV._norm(disp[o]))]
    if len(exactas) == 1:
        return exactas[0]
    contiene = [o for o in ops if len(n) >= 4 and (n in CV._norm(disp[o]) or n in CV._norm(o))]
    if len(contiene) == 1:
        return contiene[0]
    palabras = [w for w in re.findall(r"[a-z]{4,}", n) if w not in ("trabajo", "donde", "seria", "tengo", "estoy", "para", "como")]
    puntos = {o: sum(1 for w in palabras if re.search(r"\b" + w[:5], CV._norm(disp[o]))) for o in ops}
    mejor = sorted(puntos.items(), key=lambda x: -x[1])
    if mejor and mejor[0][1] > 0 and (len(mejor) == 1 or mejor[0][1] > mejor[1][1]):
        return mejor[0][0]
    return IA.elegir_opcion(T.SIM_PREGUNTAS[var][1], texto, disp)


def _decir(html: str) -> None:
    ss["ia_chat"].append({"role": "assistant", "content": html})


def _empezar_llenar() -> None:
    ss["ia_modo"] = "llenar"
    ss["ia_resp"] = dict(ss.get("sim_resp", {}))
    _decir(T.LLENAR_INICIO)
    _siguiente()


def _siguiente() -> None:
    falta = _faltantes(ss["ia_resp"])
    if falta:
        ss["ia_var"] = falta[0]
        _decir(_pregunta_html(falta[0]))
    else:
        ss["ia_var"] = None
        ss["ia_modo"] = "listo"
        _decir(T.LLENAR_LISTO)


def _responder_llenar(texto: str) -> None:
    if re.match(T.LLENAR_SALIR, CV._norm(texto).strip()):
        ss["ia_modo"] = None
        ss["sim_resp"] = M.ajustar(ss["ia_resp"])
        _decir(T.LLENAR_CANCELADO)
        return
    var = ss.get("ia_var")
    valor = mapear(var, texto)
    if valor is None:
        _decir(T.LLENAR_NO_ENTENDI + "<br>" + _pregunta_html(var))
        return
    tent = M.ajustar({**ss["ia_resp"], var: valor})
    v = M.validar(tent, parcial=True)
    errores = [M.mensaje(e, tent) for e in v["errores"] if var in M.variables_de(e)]
    if errores:
        _decir(T.LLENAR_ENTENDI.format(valor=M.texto_opcion(var, valor)) + " " + " ".join(errores) + "<br>" + _pregunta_html(var))
        return
    ss["ia_resp"] = tent
    avisos = [M.mensaje(a, tent) for a in v["advertencias"] if var in M.variables_de(a)]
    _decir(T.LLENAR_ENTENDI.format(valor=M.texto_opcion(var, valor)) + (" " + " ".join(avisos) if avisos else ""))
    _siguiente()


def ir_al_simulador(resp: dict, origen: set | None = None) -> None:
    """Deja las respuestas en el simulador: pregunta solo lo que falta y luego muestra el resumen editable."""
    resp = M.ajustar(resp)
    ss["sim_resp"] = resp
    ss["sim_origen"] = set(origen or ())
    for k in ("sim_ys_res", "sim_editando"):
        ss.pop(k, None)
    falta = _faltantes(resp)
    if falta:
        ss["sim_paso"], ss["sim_i"], ss["sim_faltan"] = "preguntas", M.preguntas_activas(resp).index(falta[0]), True
    else:
        ss["sim_paso"] = "resumen"
        ss.pop("sim_faltan", None)
    st.switch_page(ss["_paginas"]["simulador"])


# ---------------------------------------------------------------------------
# Panel
# ---------------------------------------------------------------------------
def _procesar(texto: str) -> None:
    ss["ia_chat"].append({"role": "user", "content": IA.a_html(texto)})
    if ss.get("ia_modo") == "llenar":
        _responder_llenar(texto)
        return
    it = IA.intencion(texto)
    if it == "llenar":
        _empezar_llenar()
        return
    if it == "hv":
        _decir(T.HV_AVISO.split(".")[0] + ". " + "Usa la pestaña «" + T.ASISTENTE_TAB_HV + "».")
        return
    historial = [{"role": m["role"], "content": re.sub(r"<[^>]+>", "", m["content"])} for m in ss["ia_chat"][1:]]
    with st.spinner(T.IA_PENSANDO):
        html, _ = IA.responder(historial, contexto())
    _decir(html)


def _chat() -> None:
    ss.setdefault("ia_chat", [{"role": "assistant", "content": T.ASISTENTE_BIENVENIDA}])
    if not IA.configurada():
        st.html(f'<div class="warn sm">{T.ASISTENTE_FUERA_NOTA}</div>')
    with st.container(height=360, key="ia_mensajes"):
        for m in ss["ia_chat"]:
            with st.chat_message(m["role"], avatar=":material/smart_toy:" if m["role"] == "assistant" else ":material/person:"):
                st.html(f'<div class="ia-msg">{m["content"]}</div>')
    if ss.get("ia_modo") == "listo":
        if st.button(T.LLENAR_REVISAR + " →", key="ia_revisar", type="primary"):
            ss["ia_modo"] = None
            ir_al_simulador(ss["ia_resp"])
    else:
        with st.container(key="ia_rapidas", horizontal=True):
            for clave, texto in T.ASISTENTE_RAPIDAS:
                if st.button(texto, key=f"ia_r_{clave}", type="secondary"):
                    if clave == "llenar":
                        ss["ia_chat"].append({"role": "user", "content": texto})
                        _empezar_llenar()
                    elif clave == "humano":
                        ss["ia_chat"].append({"role": "user", "content": texto})
                        _decir(T.IA_RESP_HUMANO)
                    else:
                        _procesar(T.ASISTENTE_PREGUNTA_DEFINICION)
                    st.rerun(scope="fragment")
    pregunta = st.chat_input(T.ASISTENTE_ESCRIBE, key="ia_input")
    if pregunta:
        _procesar(pregunta)
        st.rerun(scope="fragment")
    if len(ss["ia_chat"]) > 1 and st.button(T.ASISTENTE_REINICIAR, key="ia_borrar", type="tertiary", icon=":material/delete:"):
        for k in ("ia_chat", "ia_modo", "ia_resp", "ia_var"):
            ss.pop(k, None)
        st.rerun(scope="fragment")


def _hoja_de_vida() -> None:
    st.html(f'<div class="hv-aviso">{T.HV_AVISO}</div>')
    ok = st.checkbox(T.HV_AUTORIZO, key="hv_autorizo")
    archivo = st.file_uploader(T.HV_SUBIR, type=["pdf", "docx"], disabled=not ok, key="hv_archivo", help=T.HV_SOLO_PDF)
    st.html(f'<div class="note">{T.HV_SOLO_PDF}</div>')
    if not (ok and archivo):
        return
    clave = f"{archivo.name}-{archivo.size}"
    if ss.get("hv_hecho") != clave:
        with st.spinner(T.IA_PENSANDO):
            texto = CV.leer(archivo.name, archivo.getvalue())      # en memoria; nunca a disco
            ss["hv_datos"] = CV.extraer(texto) if len(texto.strip()) >= 80 else None
            del texto
        ss["hv_hecho"] = clave
    datos = ss.get("hv_datos")
    if datos is None:
        st.html(f'<div class="warn">{T.HV_NO_LEI}</div>')
        return
    if not datos:
        st.html(f'<div class="warn">{T.HV_NADA}</div>')
        return
    filas = "".join(f'<div class="rr"><span>{T.SIM_ETIQUETA[v]}</span><b>{M.texto_opcion(v, datos[v])}</b><i class="hv">HV</i></div>'
                    for v in M.variables() if v in datos)
    falta = _faltantes(M.ajustar(datos))
    st.html(f'<div class="note">{T.HV_ENCONTRE.format(n=len([v for v in M.variables() if v in datos]))}</div>{filas}'
            + (f'<div class="note">{T.HV_FALTAN.format(lista=", ".join(T.SIM_ETIQUETA[v].lower() for v in falta))}</div>' if falta else ""))
    if st.button(T.HV_REVISAR + " →", key="hv_ir", type="primary"):
        ir_al_simulador(datos, origen=set(datos))


def panel() -> None:
    st.html(f'<div class="fc-ia-h"><span class="av"></span><small>{T.ASISTENTE_ALCANCE}</small></div>')
    t1, t2 = st.tabs([T.ASISTENTE_TAB_CHAT, T.ASISTENTE_TAB_HV])
    with t1:
        _chat()
    with t2:
        _hoja_de_vida()
    st.html(f'<div class="note" style="margin-top:8px">{T.RUTA_HUMANA_TITULO} '
            f'<a href="{T.URL_SPE}" target="_blank">{T.ENLACE_SPE}</a> · <a href="{T.URL_SENA}" target="_blank">{T.ENLACE_SENA}</a></div>')
