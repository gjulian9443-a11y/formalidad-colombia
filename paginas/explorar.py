"""Explora los datos: filtros, explicación de la selección y pestañas Formalidad / Ingresos / Ficha de sector.
Todo en un fragmento: cambiar un filtro no recarga la barra lateral ni el resto de la página."""
import streamlit as st

from nucleo import componentes as C
from nucleo import datos as D
from nucleo import explorar as X
from nucleo import graficas as G
from nucleo import ia as IA
from nucleo import modelo as M
from nucleo import textos as T

PAGINAS = st.session_state["_paginas"]
ss = st.session_state


def _leyenda() -> str:
    return (f'<div class="leg"><span><i style="background:{G.FORMAL}"></i>{T.LEYENDA_FORMAL}</span>'
            f'<span><i style="background:{G.NO_FORMAL}"></i>{T.LEYENDA_NO_FORMAL}</span></div>')


def _graf(fig, clave: str) -> None:
    st.plotly_chart(fig, config=G.CONFIG, theme=None, key=clave)


def _limpiar() -> None:
    for col, _ in T.EXP_FILTROS:
        ss[f"f_{col}"] = []


def _ingreso_tile(etiqueta: str, r: dict) -> str:
    estado = D.estado_muestra(r["n"])
    if estado == "oculto" or r["mediana"] is None:
        cifra = f'<b style="font-size:14px">{T.MUY_POCOS_CASOS}</b>'
    else:
        cifra = f"<b>{D.millones(r['mediana'])}</b>" + (f' <span class="tag">{T.POCOS_CASOS}</span>' if estado == "pocos" else "")
    return f'<div class="tile"><span>{etiqueta}</span>{cifra}</div>'


# ---------------------------------------------------------------------------
# Explicación de la selección (por reglas; en la fase 7 la escribe la IA con este respaldo)
# ---------------------------------------------------------------------------
def explicacion(filtros: tuple) -> str:
    if not filtros:
        return T.EXP_IA_SIN_FILTROS
    x = X.datos_seleccion(filtros)
    filtros_txt = "; ".join(f"{k.lower()}: {', '.join(v)}" for k, v in x["filtros"].items())
    pct, pais = x["pct_formal_pleno_seleccion"], x["pct_formal_pleno_pais"]
    dif = pct - pais
    args = dict(pp=D.pct(abs(dif)), pais=D.pct(pais))
    comp = T.EXP_IA_COMP_IGUAL.format(**args) if abs(dif) < 1 else (T.EXP_IA_COMP_MAS if dif > 0 else T.EXP_IA_COMP_MENOS).format(**args)
    frases = [T.EXP_IA[0].format(filtros=filtros_txt, pct=D.pct(pct), t=C.termino(), comp=comp)]
    if x["top_sectores"]:
        s = x["top_sectores"][0]
        if s["pct_formal_pleno"] is not None:
            frases.append(T.EXP_IA[1].format(sector=s["sector"].lower(), part=D.pct(s["participacion"]), sec_pct=D.pct(s["pct_formal_pleno"])))
    if x["mediana_ingreso_formal"] and x["mediana_ingreso_no_formal"]:
        frases.append(T.EXP_IA[2].format(mf=D.ingreso_texto(x["mediana_ingreso_formal"]), mnf=D.ingreso_texto(x["mediana_ingreso_no_formal"])))
    if x["muestra"] != "ok":
        frases.append(T.EXP_IA[3].format(n=D.entero(x["n_sin_ponderar"])))
    return " ".join(frases)


# ---------------------------------------------------------------------------
# Selector de grupo (compartido por Formalidad e Ingresos, con claves distintas)
# ---------------------------------------------------------------------------
def selector_grupo(sufijo: str, ordenes: list[str]) -> tuple[str, str, str]:
    nombres = [g for g, _ in T.EXP_GRUPOS]
    with st.container(key=f"exp_ctrl_{sufijo}", horizontal=True, vertical_alignment="bottom"):
        grupo = st.pills("Grupo", nombres, default=nombres[0], key=f"exp_grupo_{sufijo}",
                         label_visibility="collapsed") or nombres[0]
        vars_ = dict(T.EXP_GRUPOS)[grupo]
        if len(vars_) > 1:
            nombre_var = st.selectbox("Variable", [n for _, n in vars_], key=f"exp_var_{sufijo}_{grupo}", label_visibility="collapsed")
            var = next(v for v, n in vars_ if n == nombre_var)
        else:
            var, nombre_var = vars_[0]
        orden = st.selectbox("Orden", ordenes, key=f"exp_orden_{sufijo}", label_visibility="collapsed")
    return var, nombre_var, orden


# ---------------------------------------------------------------------------
# Pestañas
# ---------------------------------------------------------------------------
def tab_formalidad(filtros: tuple, r: dict) -> None:
    with st.container(key="card_exp_grupo"):
        st.html(f'<div class="ch"><h3>{T.EXP_GRUPO_TITULO}</h3><p>{T.EXP_GRUPO_SUB}</p></div>')
        var, _, orden = selector_grupo("f", T.EXP_ORDEN)
        filas = X.por_grupo(filtros, var)
        vis = X.ordenar([f for f in filas if D.visible(f)], var, orden)
        ocultos = len(filas) - len(vis)
        lectura = ""
        if len(vis) >= 2:
            ok = [f for f in vis if not D.pocos(f)] or vis
            mx, mn = max(ok, key=lambda f: f["pct_formal_pleno"]), min(ok, key=lambda f: f["pct_formal_pleno"])
            lectura = T.EXP_LECTURA.format(mayor=mx["etiqueta"], pmayor=D.pct(mx["pct_formal_pleno"]), menor=mn["etiqueta"],
                                           pmenor=D.pct(mn["pct_formal_pleno"]),
                                           brecha=D.pct(mx["pct_formal_pleno"] - mn["pct_formal_pleno"]))
            st.html(f'<div class="franja">{lectura}</div>')
        if vis:
            _graf(G.barras_divididas([f["etiqueta"] for f in vis], [f["pct_formal_pleno"] for f in vis],
                                     [D.pocos(f) for f in vis]), "g_exp_barras")
        notas = _leyenda()
        if ocultos:
            notas += f'<div class="note">{T.EXP_OCULTOS.format(n=ocultos)}</div>'
        if var == "tipo_contrato":
            notas += f'<div class="note">{T.EXP_CONTRATO_NOTA}</div>'
        st.html(notas)


def tab_ingresos(filtros: tuple, r: dict) -> None:
    nota = X.nota_ingresos(filtros)
    ing = r["ingresos"]
    with st.container(key="card_exp_ing"):
        st.html(f'<div class="ch"><h3>{T.EXP_ING_TITULO}</h3></div><div class="tiles">'
                + _ingreso_tile(T.INICIO_KPI_FORMAL, ing["formal"]) + _ingreso_tile(T.INICIO_KPI_NO_FORMAL, ing["no_formal"])
                + _ingreso_tile(T.EXP_ING_TODOS, ing["todos"]) + f'</div><div class="nota-ing">{nota}</div>')
    with st.container(key="fila_exp_ing"):
        a, b = st.columns([1, 1])
        with a:
            with st.container(key="card_exp_burbujas"):
                st.html(f'<div class="ch"><h3>{T.EXP_BURBUJAS_TITULO}</h3><p>{T.EXP_BURBUJAS_SUB}</p></div>')
                sec = X.sectores(filtros)
                if any(D.visible(s, ingreso=True) for s in sec):
                    _graf(G.burbujas_sectores(sec, alto=440, etiquetar=tuple(s["codigo"] for s in sorted(sec, key=lambda s: -s["n"])[:8]),
                                              titulo_x=T.EXP_BURBUJAS_EJE),
                          "g_exp_burbujas")
                st.html(f'<div class="nota-ing">{nota}</div>')
        with b:
            with st.container(key="card_exp_rangos"):
                st.html(f'<div class="ch"><h3>{T.EXP_RANGO_TITULO}</h3><p>{T.EXP_RANGO_SUB}</p></div>')
                var, _, orden = selector_grupo("i", T.EXP_ORDEN_ING)
                filas = [f for f in X.por_grupo(filtros, var) if D.estado_muestra(f["n_ingreso"]) != "oculto"]
                filas = X.ordenar(filas, var, orden, campo=lambda f: f["ingresos"]["todos"]["mediana"])
                if var == "departamento" or len(filas) > 14:
                    filas = filas[:14]

                def serie(f, k):
                    x = f["ingresos"][k]
                    if D.estado_muestra(x["n"]) == "oculto":
                        return None
                    return {**x, "pocos": D.estado_muestra(x["n"]) == "pocos"}
                if filas:
                    _graf(G.rangos_grupo([f["etiqueta"] for f in filas], [serie(f, "formal") for f in filas],
                                         [serie(f, "no_formal") for f in filas]), "g_exp_rangos")
                extra = f'<div class="note">{T.EXP_BRECHA_SEXO_NOTA}</div>' if var == "sexo" else ""
                st.html(extra + f'<div class="nota-ing">{nota}</div>')


def _simular_sector(codigo: str) -> None:
    etiqueta = X.etiqueta_sector_completa(codigo)
    resp = dict(ss.get("sim_resp", {}))
    ss["simulador_entrada"] = "sector_economico_seccion"
    if M.completo(resp) and M.validar(resp)["ok"]:
        ss["sim_ys_preset"] = {"sector_economico_seccion": etiqueta}
    else:
        resp["sector_economico_seccion"] = etiqueta
        ss["sim_resp"] = resp
    st.switch_page(PAGINAS["simulador"])


def _torta(partes: list[dict], k: int, clave: str):
    top = partes[:k]
    resto = sum(p["participacion"] for p in partes[k:])
    etiquetas = [p["etiqueta"] for p in top] + (["Otros"] if resto > 0.05 else [])
    valores = [p["participacion"] for p in top] + ([resto] if resto > 0.05 else [])
    fig = G.torta(etiquetas, valores, alto=230)
    fig.update_layout(legend=dict(x=1.02, font=dict(size=11)))
    _graf(fig, clave)


def tab_ficha(filtros: tuple) -> None:
    sec = sorted([s for s in X.sectores(filtros) if D.visible(s)], key=lambda s: -s["participacion"])
    if not sec:
        st.html(f'<div class="warn">{T.MUY_POCOS_CASOS}</div>')
        return
    codigos = [s["codigo"] for s in sec]
    with st.container(key="exp_ficha_sel", horizontal=True, vertical_alignment="bottom"):
        codigo = st.selectbox(T.EXP_FICHA_ELEGIR, codigos, format_func=lambda c: T.SECTOR_OPCION.get(c, c), key="exp_sector")
        if st.button(T.EXP_FICHA_SIMULAR + " →", key="exp_simular", type="primary"):
            _simular_sector(codigo)
    f = X.ficha(filtros, codigo)
    if D.estado_muestra(f["n"]) == "pocos":
        st.html(f'<div class="warn sm">{T.EXP_FICHA_POCOS}</div>')
    with st.container(key="fila_exp_f1"):
        a, b, c = st.columns([1, 1, 1.2])
        with a:
            with st.container(key="card_exp_fdona"):
                st.html(f'<div class="ch"><h3>{T.EXP_FICHA_DONA}</h3></div>')
                _graf(G.dona(f["pct"], alto=190), "g_exp_fdona")
                st.html(_leyenda() + f'<div class="note">{T.EXP_FICHA_VS.format(pct=D.pct(f["pais_pct"]))}</div>')
        with b:
            with st.container(key="card_exp_fpaga"):
                ing = f["ingresos"]
                st.html(f'<div class="ch"><h3>{T.EXP_FICHA_PAGA}</h3></div><div class="tiles one">'
                        + _ingreso_tile(T.INICIO_KPI_FORMAL, ing["formal"]) + _ingreso_tile(T.INICIO_KPI_NO_FORMAL, ing["no_formal"])
                        + f'</div><div class="nota-ing">{X.nota_ingresos(filtros)}</div>')
        with c:
            with st.container(key="card_exp_fquien"):
                st.html(f'<div class="ch"><h3>{T.EXP_FICHA_QUIEN}</h3></div>')
                if len(f["sexo"]) > 1:
                    _torta(f["sexo"], 2, "g_exp_fsexo")
                elif f["sexo"]:
                    st.html(f'<div class="note">{T.EXP_SOLO_UN_SEXO.format(sexo=f["sexo"][0]["etiqueta"].lower())}</div>')
                niv = f["nivel"][0] if f["nivel"] else None
                st.html('<div class="tiles two">'
                        f'<div class="tile"><span>{T.EXP_FICHA_EDAD}</span><b>{D.entero(f["edad_tipica"] or 0)} años</b></div>'
                        + (f'<div class="tile"><span>{T.EXP_FICHA_ESTUDIO}</span><b class="sm">{niv["etiqueta"]}</b>'
                           f'<small>{D.pct(niv["participacion"])} %</small></div>' if niv else "") + "</div>")
    with st.container(key="fila_exp_f2"):
        a, b, c = st.columns([1.2, 1, 1])
        with a:
            with st.container(key="card_exp_fdeps"):
                st.html(f'<div class="ch"><h3>{T.EXP_FICHA_DEPS}</h3></div>')
                deps = f["departamentos"][:10]
                if deps:
                    _graf(G.piruleta([d["departamento"] for d in deps], [d["pct_formal_pleno"] for d in deps],
                                     referencia=f["pct"], ref_texto="Sector", apagados=[D.pocos(d) for d in deps]), "g_exp_fdeps")
        with b:
            with st.container(key="card_exp_flab"):
                st.html(f'<div class="ch"><h3>{T.EXP_FICHA_LABORES}</h3></div>')
                _torta(f["oficio"], 5, "g_exp_flab")
        with c:
            with st.container(key="card_exp_fmedio"):
                st.html(f'<div class="ch"><h3>{T.EXP_FICHA_MEDIO}</h3></div>')
                _torta(f["medio"], 5, "g_exp_fmedio")


# ---------------------------------------------------------------------------
# Página
# ---------------------------------------------------------------------------
@st.fragment
def explorar() -> None:
    # Filtros
    with st.container(key="card_exp_filtros"):
        with st.container(key="exp_filtros", horizontal=True):
            for col, nombre in T.EXP_FILTROS:
                st.multiselect(nombre, X.opciones_filtro(col), key=f"f_{col}", placeholder=T.EXP_TODOS,
                               format_func=lambda v, col=col: X.etiqueta(col, v))
        filtros = tuple((col, tuple(sorted(ss.get(f"f_{col}") or [], key=str))) for col, _ in T.EXP_FILTROS if ss.get(f"f_{col}"))
        r = X.resumen(filtros)
        chips = "".join(f'<span><small>{T.EXP_FILTRO_NOMBRE[c]}</small> {X.etiqueta(c, v)}</span>' for c, vals in filtros for v in vals)
        with st.container(key="exp_chips", horizontal=True, vertical_alignment="center"):
            st.html(f'<div class="chips exp">{chips or T.EXP_SIN_FILTROS}</div>'
                    f'<div class="contador">{T.EXP_CONTADOR.format(n=D.entero(r["n"]), total=D.entero(X.total_registros()))}</div>')
            if filtros:
                st.button(T.EXP_LIMPIAR, key="exp_limpiar", on_click=_limpiar, type="tertiary", icon=":material/close:")

    if r["n"] == 0:
        st.html(f'<div class="warn">{T.EXP_SELECCION_VACIA}</div>')
        return
    if D.estado_muestra(r["n"]) == "oculto":
        st.html(f'<div class="warn">{T.MUY_POCOS_CASOS} ({D.entero(r["n"])}).</div>')
        return

    # Explicación de la selección
    with st.container(key="card_exp_ia"):
        if filtros:
            datos_ia = X.datos_seleccion(filtros)
            datos_ia["diferencia_vs_pais_puntos"] = round(datos_ia["pct_formal_pleno_seleccion"] - datos_ia["pct_formal_pleno_pais"])
            with st.spinner(T.IA_PENSANDO):
                texto, origen = IA.explicar("filtros", datos_ia, explicacion(filtros))
            pie = f'<small class="ia-pie">{IA.pie_explicacion(origen)}</small>'
        else:
            texto, pie = explicacion(filtros), ""
        st.html(f'<div class="explica"><span class="av"></span><div><b>{T.EXP_IA_TITULO}</b><p>{texto}</p>{pie}</div></div>')

    # Fila resumen: dona + líneas
    with st.container(key="fila_exp_top"):
        a, b = st.columns([1, 1.3])
        with a:
            with st.container(key="card_exp_dona"):
                st.html(f'<div class="ch"><h3>{T.EXP_DONA_TITULO}</h3><p>{T.EXP_DONA_SUB}</p></div>')
                d1, d2 = st.columns([1, 1], vertical_alignment="center")
                with d1:
                    _graf(G.dona(r["pct"], alto=190), "g_exp_dona")
                with d2:
                    dif = r["pct"] - r["pais_pct"]
                    solo_tiempo = all(c in ("anio", "mes") for c, _ in filtros)
                    n_dif = abs(round(r["pais_pct"]) - round(r["pct"]))   # con las cifras que se ven
                    comp = "" if solo_tiempo or n_dif == 0 else (
                        f'<small class="{"up" if dif >= 0 else "down"}">'
                        f'{(T.EXP_DIF_MAS if dif > 0 else T.EXP_DIF_MENOS).format(n=n_dif)}</small>')
                    st.html(f'<div class="mini"><div><span>{T.EXP_PAIS}</span><b>{D.pct(r["pais_pct"])} %</b>{comp}</div>'
                            + (f'<div><span>{T.POCOS_CASOS}</span></div>' if D.estado_muestra(r["n"]) == "pocos" else "")
                            + "</div>" + _leyenda())
        with b:
            with st.container(key="card_exp_lineas"):
                st.html(f'<div class="ch"><h3>{T.EXP_LINEAS_TITULO}</h3><p>{T.EXP_LINEAS_SUB}</p></div>')
                serie = [s for s in r["serie"] if D.visible(s)]
                if serie:
                    _graf(G.lineas_anuales(serie, alto=220), "g_exp_lineas")

    t1, t2, t3 = st.tabs([T.EXP_TAB_FORMAL, T.EXP_TAB_INGRESO, T.EXP_TAB_FICHA])
    with t1:
        tab_formalidad(filtros, r)
    with t2:
        tab_ingresos(filtros, r)
    with t3:
        tab_ficha(filtros)


explorar()
