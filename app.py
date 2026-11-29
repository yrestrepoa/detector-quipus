"""
Detector de casualidad para quipus — Hackatón Global del Quipu 2026
Ejecutar:  streamlit run app.py
"""
import numpy as np
import pandas as pd
import streamlit as st

import cuerda
import quipu_core as qc
import viz
import viz3d
import theme
import taller

st.set_page_config(page_title="Quipus: ¿coincidencia real o casual?", page_icon=theme.ICONO, layout="wide")

# ---------------------------------------------------------------- datos (cache)
@st.cache_data(show_spinner="Descargando el corpus Open Quipu (edición Medium)…")
def get_data():
    return qc.load_data()


@st.cache_resource
def get_arrays(subs: bool):
    cords, _ = get_data()
    return qc.build_arrays(cords, include_subsidiaries=subs)


@st.cache_data
def get_ranking(target, tol, mode, subs, vacios):
    return qc.ranking(get_arrays(subs), target, tol, mode, vacios)


@st.cache_data(show_spinner="Mezclando cuerdas 1.000 veces…")
def get_perm(q, ficha, target, mode, subs, vacios, n_perm=1000):
    real, perm, p = qc.permutation_test(get_arrays(subs)[(q, ficha)], target, mode, n_perm, vacios=vacios)
    return real, perm, p


@st.cache_data(show_spinner="Prueba global: mezclando el corpus completo…")
def get_global(target, mode, subs, vacios, n_perm):
    return qc.global_test(get_arrays(subs), target, (0.05, 0.10, 0.20), mode, n_perm, vacios=vacios)


@st.cache_data(show_spinner="Probando otros objetivos…")
def get_curve(tol, mode, subs, vacios):
    return qc.target_curve(get_arrays(subs), np.arange(500, 8001, 50), tol, mode, vacios=vacios)


@st.cache_data
def get_resultados():
    return {f.stem: pd.read_csv(f) for f in qc.RESULTADOS.glob("*.csv")}


@st.cache_resource
def get_fichas():
    return qc.build_fichas(get_data()[0])


cords, quipus = get_data()
meta = quipus.set_index("quipu_id")
fmt = lambda x: "—" if pd.isna(x) else f"{x:,.0f}".replace(",", ".")
dec = lambda x, n=2: f"{x:.{n}f}".replace(".", ",")
prov = lambda q: meta.provenance.get(q) if pd.notna(meta.provenance.get(q)) else "sin procedencia"
posiciones = lambda ficha, ids: [i for i, c in enumerate(ficha.cord_ids) if c in ids]

# ---------------------------------------------------------------- datos de la página «Una sola cuerda»
CAND_6G = {"QU0225": (32, 37), "QU0158": (39, 44), "QU0007": (105, 110)}  # cuerdas del README (patrón 6G)


@st.cache_resource
def get_datos_cuerda() -> dict:
    R, fichas = get_resultados(), get_fichas()
    res6, ctl, fich6 = R["r6_resumen"], R["controles"], R["r6_fichas"]
    fich_c = fich6[fich6.quipu_id != "QU1001"]
    pick = lambda c, perfil="Huánuco", d=qc.R6_DELTA: res6[(res6.control == c) & (res6.perfil == perfil)
                                                           & np.isclose(res6.delta, d)].iloc[0]
    main = pick("A")
    pos = ctl[ctl.prueba == "control positivo QU1001 (D)"].set_index("control").p_inferior
    iny = ctl[ctl.prueba.str.startswith("poder")].iloc[0]
    iny_sola = (R["r6_inyeccion"].query("~se_une_a_vecinas").D_con <= qc.R6_DELTA).mean()
    p2 = ctl[ctl.prueba == "control positivo QU1001 (error)"].p_inferior.iloc[0]
    d2 = R["dos_bloques"]
    row2 = d2[(d2.vacios == "estricto") & np.isclose(d2.tolerancia, 0.10)].iloc[0]
    n2 = R["dos_bloques_nulos"]
    reconoce = lambda p: "la prueba sí la reconoce" if p < 0.05 else "esta regla no la reconoce"

    nulos = {c: R["r6_nulos"].query("control == @c")[f"{qc.R6_DELTA:.2f}"].astype(int).tolist() for c in "AB"}
    nulos["2B"] = n2[n2.vacios == "estricto"]["0.10"].astype(int).tolist()
    real = {"A": int(pick("A").real), "B": int(pick("B").real), "2B": int(row2.compatibles_reales)}
    media = {"A": float(pick("A").media_azar), "B": float(pick("B").media_azar), "2B": float(row2.promedio_azar)}
    p = {"A": float(pick("A").p_exceso), "B": float(pick("B").p_exceso), "2B": float(row2.valor_p)}
    ic = {"A": [int(pick("A").ic95_inf), int(pick("A").ic95_sup)], "B": [int(pick("B").ic95_inf), int(pick("B").ic95_sup)],
          "2B": [int(row2.ic95_inf), int(row2.ic95_sup)]}
    evaluables = fich_c[fich_c.estado == "evaluable"]
    g6 = pd.read_csv(qc.RESULTADOS / "exploratorio_g6.csv").query("perfil == 'huanuco'")
    g6 = g6[np.isclose(g6.delta, qc.R6_DELTA)].iloc[0]

    if main.p_exceso < 0.05:
        frase = "El orden real de las cuerdas se parece a Huánuco más de lo que daría el azar."
    elif int(main.real) == 0:
        frase = "Ninguna pieza del corpus se parece a Huánuco más de lo que daría el azar."
    else:
        frase = "El parecido con Huánuco no supera al azar."

    fh = fichas[("QU1001", 1)]
    _, cat_h, _ = qc.r6_view(fh)
    on_h = {fh.cord_ids[i] for a, b in cat_h for i in range(a, b)}
    huanuco3d = viz3d.fila(cords, "QU1001", 1, on=on_h, marcas=[(a, b - 1, str(k + 1)) for k, (a, b) in enumerate(cat_h)])

    top = fich_c[np.isfinite(fich_c.D)].sort_values("D").head(3)
    rk2 = get_ranking(2000.0, 0.10, "completo", False, "cero")
    top2 = rk2[rk2.quipu_id != "QU1001"].head(2).set_index("quipu_id")
    explica = {"6G": "Las cuerdas 7–12 de Huánuco: cuatro cuerdas de un color que repiten un par de valores (a b a b) y dos "
                     "de otro color (c d). Análisis exploratorio, planteado después del resultado negativo.",
               "R6": f"Las fichas más cercanas al perfil de las cuerdas 7–21 de Huánuco; el umbral calibrado es "
                     f"D ≤ {dec(qc.R6_DELTA)}.",
               "2B": "La regla original del hackatón: dos bloques seguidos que sumen 2.000 ±10 %."}
    tipo_nombre = {"6G": "Patrón 6G (exploratorio)", "R6": "Seis categorías", "2B": "Dos bloques de 2.000"}
    candidatos = []
    opciones = ([("6G", q, 1) for q in CAND_6G] + [("R6", r.quipu_id, int(r.ficha)) for r in top.itertuples()]
                + [("2B", q, int(top2.ficha[q])) for q in top2.index])
    for tipo, q, fi in opciones:
        fc = fichas[(q, fi)]
        Dc = None
        if tipo == "R6":
            _, cat_c, Dc = qc.r6_view(fc)
            rh, rc = [list(range(a, b)) for a, b in cat_h], [list(range(a, b)) for a, b in cat_c]
            nombres = [x[0].split(" · ")[1] for x in qc.R6_CATEGORIAS]
            mh = [(r[0], r[-1], str(m + 1)) for m, r in enumerate(rh)]
            mc = [(r[0], r[-1], str(m + 1)) for m, r in enumerate(rc)]
            hv, cv = [x[3] for x in qc.R6_CATEGORIAS], [float(np.nansum(fc.values[r])) for r in rc]
            etiqueta = f"{q} ({prov(q)}), ficha {fi}: D = {dec(Dc, 3)}"
            veredicto = ("No llega al umbral: es de las más parecidas del corpus, pero no lo bastante."
                         if Dc > qc.R6_DELTA else "Está dentro del umbral.")
        elif tipo == "6G":
            a6, b6 = CAND_6G[q]
            pc = [i for i, o in enumerate(fc.orders) if a6 <= o <= b6]
            ph = [i for i, o in enumerate(fh.orders) if 7 <= o <= 12]
            rh, rc = [[i] for i in ph], [[i] for i in pc]
            nombres = [f"{'ababcd'[m]}: cuerda {fh.orders[i]:.0f} y {fc.orders[j]:.0f}" for m, (i, j) in enumerate(zip(ph, pc))]
            mh = [(i, i, "ababcd"[m]) for m, i in enumerate(ph)]
            mc = [(i, i, "ababcd"[m]) for m, i in enumerate(pc)]
            hv, cv = [float(fh.values[i]) for i in ph], [float(fc.values[i]) for i in pc]
            etiqueta = f"{q} ({prov(q)}), cuerdas {a6}–{b6}"
            veredicto = ("Repite un par de valores en un color y luego, en otro color, cambia de escala, como las cuerdas "
                         "7–12 de Huánuco. La distancia D6 de cada candidato está en el README (patrón 6G).")
        else:
            r2 = top2.loc[q]
            qa2 = get_arrays(False)[(q, fi)]
            fin = lambda g: qa2.group_starts[g] if g < qa2.n_groups else len(qa2.values)
            i, j, k = int(r2.g_ini), int(r2.g_corte), int(r2.g_fin)
            bloques = [set(qa2.cord_ids[qa2.group_starts[i]:fin(j)]), set(qa2.cord_ids[qa2.group_starts[j]:fin(k)])]
            modelo = [{"huanuco:cord:" + s for s in qc.HUANUCO_ESTATAL}, {"huanuco:cord:" + s for s in qc.HUANUCO_LOCAL}]
            rh, rc = [posiciones(fh, ids) for ids in modelo], [posiciones(fc, ids) for ids in bloques]
            nombres = ["estatal / bloque 1", "local / bloque 2"]
            hv, cv = [float(np.nansum(fh.values[r])) for r in rh], [float(np.nansum(fc.values[r])) for r in rc]
            mh = sum((viz3d.tramos(r, f"{n} = {fmt(v)}") for r, n, v in zip(rh, ("estatal", "local"), hv)), [])
            mc = sum((viz3d.tramos(r, f"bloque {m + 1} = {fmt(v)}") for m, (r, v) in enumerate(zip(rc, cv))), [])
            etiqueta = f"{q} ({prov(q)}): bloques de {fmt(r2.bloque_1)} y {fmt(r2.bloque_2)}"
            veredicto = (f"La regla de dos bloques no supera al azar en el corpus ni reconoce a la propia ficha de "
                         f"Huánuco (p = {dec(p2, 3)}).")
        on_h2 = {fh.cord_ids[x] for r in rh for x in r}
        on_c = {fc.cord_ids[x] for r in rc for x in r}
        museo = meta.museum.get(q)
        candidatos.append(dict(
            id=f"{q}-{tipo}", tipo=tipo, tipo_nombre=tipo_nombre[tipo], explica=explica[tipo], etiqueta=etiqueta,
            q=q, prov=prov(q), museo=museo if pd.notna(museo) else "",
            filas=[viz3d.fila(cords, "QU1001", 1, on=on_h2, marcas=mh), viz3d.fila(cords, q, fi, on=on_c, marcas=mc)],
            nombres=nombres, h=hv, c=cv, D=Dc, veredicto=veredicto))

    neg = ("<strong>Resultado negativo.</strong> Con el umbral calibrado, la regla de seis categorías no encuentra en el "
           "corpus más piezas parecidas a Huánuco que el azar. Frente a un registro aislado, dañado o con otras cifras, "
           "la prueba tiene poco poder." if main.p_exceso >= 0.05 else
           "<strong>Resultado positivo</strong> con el umbral calibrado; revisar las piezas una por una.")
    eh = pd.read_csv(qc.RESULTADOS / "exploratorio_etnohistoria.csv").set_index("hipotesis")
    cifra = lambda x, n: fmt(x) if abs(x) >= 1000 else dec(round(x, n) + 0, n)
    regularidades = [f"<strong>{et}</strong>: {cifra(eh.real[h], nr)} frente a {cifra(eh.media_azar[h], na)} al azar "
                     f"(p con Holm = {dec(eh.holm[h], 3)})."
                     for et, h, nr, na in [
                         ("Grupos con todos sus valores redondos", "H1 grupos con todos sus valores múltiplos de 10", 0, 1),
                         ("Grupos que suman centenas exactas (pachaka)", "H3 grupos que suman un múltiplo de 100", 0, 1),
                         ("Totales de grupo que decrecen a lo largo del quipu (ρ)", "H5 ρ posición-total de grupo (270 fichas)", 3, 3),
                         ("La fijación recto/verso cambia poco: arma secciones (cambios)", "H4a cambios recto↔verso (94 fichas)", 0, 0)]]
    res_a = res6[res6.control == "A"]
    aflojar = {pf: [[round(float(x.delta), 2), int(x.real), round(float(x.media_azar), 2), int(x.ic95_inf), int(x.ic95_sup),
                     round(float(x.p_exceso), 3)] for x in d.sort_values("delta").itertuples()]
               for pf, d in res_a.groupby("perfil")}
    plantillas = {
        "Una fecha": [("Día", 29, "Blanco (algodón)"), ("Mes", 11, "Amarillo"), ("Año", 2026, "Rojo (cochinilla)")],
        "Mi edad y mi familia": [("Mi edad", 27, "Marrón claro (alpaca)"), ("Personas en casa", 5, "Azul índigo"),
                                 ("Hermanos", 2, "Rojo (cochinilla)")],
        "Como en Huánuco: servicios": [("Cultivar", 800, "Blanco (algodón)"), ("Construir", 700, "Marrón oscuro"),
                                       ("Tejer", 500, "Marrón claro (alpaca)")],
        "Empiezo de cero": [("Cuerda 1", 1, "Blanco (algodón)")],
    }
    return dict(
        three=viz3d.THREE, delta=qc.R6_DELTA, frase=frase, n_piezas=int(fich_c.quipu_id.nunique()),
        M=len(nulos["A"]),
        cifras=[[str(int(main.real)), f"{'pieza' if int(main.real) == 1 else 'piezas'} del corpus parecidas a Huánuco", "real"],
                [dec(main.media_azar), f"en promedio al mezclar las cuerdas (IC 95 %: {main.ic95_inf:.0f}–{main.ic95_sup:.0f})", "azar"],
                [dec(main.p_exceso, 3), "valor p: qué tan seguido el azar iguala o supera al orden real", None],
                [dec(pos["A"], 3), f"valor p de la propia ficha de Huánuco: {reconoce(pos['A'])}", "huanuco"]],
        limites=[neg,
                 f"<strong>Exploratorio.</strong> Con las seis categorías delimitadas por grupos registrados en vez de "
                 f"color, hay {int(g6.N_real)} {'pieza' if int(g6.N_real) == 1 else 'piezas'} frente a {dec(g6.N_azar)} "
                 f"al azar (p = {dec(g6.p)}). Los otros patrones (valores grandes primero, color ligado a la magnitud, "
                 "patrón 6G) se buscaron después de este resultado.",
                 "<strong>Candidato, no confirmación.</strong> QU0225 es la pieza más cercana a una estructura de Huánuco; "
                 "falta que la revise un arqueólogo."],
        regularidades=regularidades,
        cuerdas=[dict(n=int(c), v=int(v), hex=viz3d.hex_ascher(col), claro=col == "W")
                 for c, v, col, nivel, _ in qc.HUANUCO if nivel == 1 and 7 <= int(c) <= 21],
        categorias=[dict(nombre=nom.split(" · ")[1], a=a, b=b, sub=h, hex=viz3d.hex_ascher(col), claro=col == "W")
                    for nom, a, b, h, col in qc.R6_CATEGORIAS],
        fichas=[dict(q=r.quipu_id, f=int(r.ficha), D=float(r.D), prov=prov(r.quipu_id)) for r in evaluables.itertuples()],
        embudo=dict(total=len(fich_c), comparables=len(evaluables)),
        nulos=nulos, real=real, media=media, p=p, ic=ic,
        tipos=[["A", "Mezcla libre (A)"], ["B", "Por color (B)"], ["2B", "Regla de dos bloques"]],
        control_positivo={"A": float(pos["A"]), "B": float(pos["B"]), "2B": float(p2)},
        poder=dict(total=round(100 * float(iny.real), 1), sola=round(100 * float(iny_sola)), sin=round(100 * float(iny.media_azar))),
        aflojar=aflojar,
        huanuco3d=huanuco3d,
        candidatos=candidatos,
        taller=dict(plantillas={k: [[e, v, c] for e, v, c in vs] for k, vs in plantillas.items()},
                    colores=[[nombre, cod, viz3d.hex_ascher(cod)] for nombre, cod in taller.COLORES.items()],
                    reto_colores=["RM", "AB", "PB"]),
    )


theme.estilos(st)
VISTAS = ("El resultado", "Arma tu quipu")
vista = st.segmented_control("Vista", VISTAS, default=VISTAS[0], label_visibility="collapsed")
if vista == VISTAS[1]:
    st.iframe(cuerda.html(dict(get_datos_cuerda(), metodo=False), modulos=("quipu3d.js", "taller3d.js", "cuerda.js")),
              height="content")
    st.stop()
st.iframe(cuerda.html(dict(get_datos_cuerda(), otras={"taller": VISTAS[1]}),
                      modulos=tuple(m for m in cuerda.MODULOS if m != "taller3d.js")), height="content")

# ---------------------------------------------------------------- método para especialistas
st.markdown('<div id="metodo"></div>', unsafe_allow_html=True)
st.header("Método para especialistas", anchor=False)
st.markdown("Aquí está la regla original del hackatón, la de dos bloques de 2.000, con sus controles. "
            "Los ajustes cambian sólo esta sección.")
with st.expander("Ajustes de la regla de dos bloques", expanded=False):
    aj1, aj2 = st.columns(2, gap="large")
    target = aj1.slider("Objetivo por bloque", 500, 8000, 2000, 50,
                        help="El modelo de Huánuco (1549) espera dos bloques de 2.000.")
    tol_pct = aj1.slider("Tolerancia (± %)", 1, 30, 10, 1,
                         help="Un quipu es 'compatible' si CADA bloque está dentro de este margen.")
    mode_label = aj2.radio("Cómo buscar los bloques", ["Quipu completo (método original)", "Ventana libre (mejora)"],
                           help="Completo: un corte divide todas las colgantes de la ficha en dos. "
                                "Ventana: dos bloques seguidos en cualquier parte de la ficha.")
    vac_label = aj2.radio("Valores vacíos", ["Bloque incompleto (bases)", "Vacío = 0 (sensibilidad)"],
                          help="Según las bases, un vacío deja el bloque incompleto: no es cero.")
    subs = aj1.toggle("Sumar subsidiarias a su colgante", False,
                      help="En la ficha de Huánuco las subsidiarias 3.1 y 4.1 NO entran en las sumas, "
                           "por eso viene apagado.")
    st.caption(f"Un vacío es un dato que falta, nunca un cero. Datos: Open Quipu (Medium), commit {qc.COMMIT[:7]}.")
tol = tol_pct / 100
mode = "completo" if mode_label.startswith("Quipu") else "ventana"
vacios = "estricto" if vac_label.startswith("Bloque") else "cero"

arrays = get_arrays(subs)
rank = get_ranking(target, tol, mode, subs, vacios)
corpus = rank[rank.quipu_id != "QU1001"].reset_index(drop=True)
corpus.index += 1
top5 = corpus.head(5)
fq = dict(zip(rank.quipu_id, rank.ficha))

tab_r, tab_v, tab_d, tab_c = st.tabs(["Ranking de dos bloques", "Visor de quipus", "Detector de casualidad",
                                      "Conclusiones de dos bloques"])

# ---------------------------------------------------------------- ranking
with tab_r:
    st.markdown("El modelo del hackatón propone que el registro de Huánuco se ordenó en **dos bloques de 2.000**. "
                "Esta tabla busca esa estructura en el corpus; el detector de casualidad comprueba si el parecido "
                "aparecería igual por azar.")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Quipus evaluados", len(corpus))
    c2.metric(f"Compatibles (±{tol_pct} %)", int(corpus.compatible.sum()))
    c3.metric("Mejor candidato", top5.iloc[0].quipu_id if len(top5) else "—")
    c4.metric("Modo", "completo" if mode == "completo" else "ventana libre")

    st.subheader("Ranking en vivo", anchor=False)
    st.caption(f"Puntaje = 1 − error / {fmt(2*target)} − 0,5 × % de vacíos, donde error = |bloque 1 − {fmt(target)}| + "
               f"|bloque 2 − {fmt(target)}|. Los ajustes de la regla de dos bloques recalculan la tabla al instante.")
    show = rank.copy()
    show.insert(1, "procedencia", show.quipu_id.map(meta.provenance).fillna("sin dato"))
    show.insert(2, "museo", show.quipu_id.map(meta.museum).fillna(""))
    show["pct_vacios"] = (show.pct_vacios * 100).round(1)
    show = show.drop(columns=["g_ini", "g_corte", "g_fin"])
    show.insert(1, "alias", show.quipu_id.map(meta.alias).fillna(""))
    with st.expander("Filtros", expanded=True):
        f1, f2, f3 = st.columns([2, 2, 2])
        txt = f1.text_input("Buscar por ID o alias", placeholder="ej. QU0152 o AS156")
        procs = f2.multiselect("Procedencia", sorted(show.procedencia.unique()), placeholder="Todas")
        museos = f3.multiselect("Museo", sorted(m for m in show.museo.unique() if m), placeholder="Todos")
        f4, f5, f6 = st.columns([2, 2, 2])
        only = f4.toggle("Sólo compatibles", False)
        max_vac = f5.slider("% de vacíos máximo", 0, 100, 100, 5)
        min_pts = f6.slider("Puntaje mínimo", 0.0, 1.0, 0.0, 0.05, help="0 = sin filtro (hay puntajes negativos cuando el error es muy grande)")
    if txt:
        t = txt.strip().lower()
        show = show[show.quipu_id.str.lower().str.contains(t, regex=False) | show.alias.str.lower().str.contains(t, regex=False)]
    if procs:
        show = show[show.procedencia.isin(procs)]
    if museos:
        show = show[show.museo.isin(museos)]
    if only:
        show = show[show.compatible]
    show = show[show.pct_vacios <= max_vac]
    if min_pts > 0:
        show = show[show.puntaje >= min_pts]
    st.caption(f"{len(show)} quipus cumplen los filtros (se muestran hasta 200).")
    st.dataframe(show.head(200), width="stretch", height=430,
                 column_config={"puntaje": st.column_config.ProgressColumn("puntaje", min_value=0, max_value=1, format="%.3f"),
                                "pct_vacios": st.column_config.NumberColumn("% vacíos", format="%.1f"),
                                "bloque_1": st.column_config.NumberColumn(format="%.0f"),
                                "bloque_2": st.column_config.NumberColumn(format="%.0f"),
                                "error": st.column_config.NumberColumn(format="%.0f")})
    st.caption("QU1001 es la ficha moderna de Huánuco: aparece como control positivo, no compite en el top 5.")

# ---------------------------------------------------------------- visor
with tab_v:
    opts = ["QU1001"] + list(corpus.quipu_id)
    lab = lambda q: f"{q}, {meta.alias.get(q, '')} ({prov(q)})"
    a_, b_ = st.columns([3, 1], vertical_alignment="bottom")
    q = a_.selectbox("Elige un quipu (ordenados por puntaje)", opts, index=1, format_func=lab)
    plana_v = b_.toggle("Vista plana (2D)", False, key="plana_v")
    qa = arrays[(q, fq[q])]
    row = rank.set_index("quipu_id").loc[q]
    model = q == "QU1001" and st.toggle("Mostrar los tramos del modelo (estatal / local) en vez de los bloques encontrados", True)
    fin_g = lambda g: qa.group_starts[g] if g < qa.n_groups else len(qa.values)
    if model:
        grupos = [["huanuco:cord:" + s for s in qc.HUANUCO_ESTATAL], ["huanuco:cord:" + s for s in qc.HUANUCO_LOCAL]]
        nombres_b = ("estatal", "local")
    elif not np.isnan(row.g_ini):
        i, j, k = int(row.g_ini), int(row.g_corte), int(row.g_fin)
        grupos = [list(qa.cord_ids[qa.group_starts[i]:fin_g(j)]), list(qa.cord_ids[qa.group_starts[j]:fin_g(k)])]
        nombres_b = ("bloque 1", "bloque 2")
    else:
        grupos, nombres_b = [], ()
    if plana_v:
        if model:
            fig = viz.draw_quipu(qa, cords, title="Huánuco: tramos del modelo",
                                 model_sets=(grupos[0], grupos[1]))
        else:
            fig = viz.draw_quipu(qa, cords, (row.g_ini, row.g_corte, row.g_fin),
                                 title=f"{q}: bloque 1 = {fmt(row.bloque_1)}, bloque 2 = {fmt(row.bloque_2)}")
        st.plotly_chart(fig, width="stretch")
    else:
        fv = get_fichas()[(q, fq[q])]
        vals = dict(zip(qa.cord_ids, qa.values))
        marcas = sum((viz3d.tramos(posiciones(fv, set(g)), f"{n} = {fmt(np.nansum([vals[c] for c in g]))}")
                      for g, n in zip(grupos, nombres_b)), [])
        on = {c for g in grupos for c in g} or None
        viz3d.mostrar(st, [viz3d.fila(cords, q, fq[q], on=on, marcas=marcas)], "vitrina",
                      f"{q} con {len(qa.values)} colgantes" + (", resaltados los dos bloques." if on else "."), alto=620)
    a, b, c, d = st.columns(4)
    a.metric("Colgantes", len(qa.values))
    b.metric("Grupos", qa.n_groups)
    c.metric("Vacíos (sin dato)", int(np.isnan(qa.values).sum()))
    d.metric("Subsidiarias", int(((cords.quipu_id == q) & (cords.record_index == fq[q])).sum() - len(qa.values)))
    if q == "QU1001" and model:
        st.info("En la propia ficha de Huánuco los dos tramos no son contiguos: las cuerdas de 500 (25 y 26) están al "
                "final y las cuerdas 22–24 no cuentan. Una búsqueda de «dos bloques seguidos» no puede reproducir "
                "exactamente el modelo.")
    elif q in meta.index and pd.notna(meta.image_url.get(q)):
        st.markdown(f"[Ver fotografía o dibujo del quipu en el Khipu Field Guide]({meta.image_url[q]})")

# ---------------------------------------------------------------- detector
with tab_d:
    st.subheader("1. ¿El parecido de un quipu es casual?", anchor=False)
    st.markdown("Mezclamos 1.000 veces las colgantes dentro de cada ficha (cada cuerda se lleva su valor y su vacío; "
                "los grupos conservan su tamaño) y repetimos la misma búsqueda. El valor p es la proporción de mezclas "
                "que salen igual o mejor que el orden real.")
    qd = st.selectbox("Quipu a probar", ["QU1001"] + list(corpus.quipu_id), index=1, format_func=lab, key="qd")
    real, perm, p = get_perm(qd, fq[qd], target, mode, subs, vacios)
    total = np.nansum(arrays[(qd, fq[qd])].values)
    floor = abs(total - 2 * target)
    if not np.isfinite(real):
        st.info(f"Con «vacío = bloque incompleto», ningún corte de {qd} deja los dos bloques completos: "
                "no se puede evaluar. Cambia «Valores vacíos» en los ajustes para verlo con vacío = 0.")
    elif mode == "completo":
        st.plotly_chart(viz.perm_histogram(perm, real, p, f"{qd}: valor p = {p:.3f}"), width="stretch")
        st.info(f"Por qué pasa esto: {qd} suma {fmt(total)} en total. Con un solo corte, el error nunca puede bajar de "
                f"|total − {fmt(2*target)}| = {fmt(floor)}, y mezclar no cambia el total. "
                f"El {np.mean(perm <= floor + 1e-9):.0%} de las mezclas llega exactamente a ese piso.")
    else:
        st.plotly_chart(viz.perm_histogram(perm[np.isfinite(perm)], real, p, f"{qd}: valor p = {p:.3f}"), width="stretch")
    if np.isfinite(real) and p < 0.05:
        st.success(f"p = {p:.3f}: el orden real de {qd} es mejor que el 95 % de las mezclas. Señal de estructura.")
    elif np.isfinite(real):
        st.warning(f"p = {p:.3f}: el {p:.0%} de las mezclas iguala o supera al orden real. "
                   "El parecido se explica por el azar (sobre todo por el total del quipu, que la mezcla no cambia).")

    st.subheader("2. ¿Hay más quipus compatibles de los que daría el azar?", anchor=False)
    n_perm = st.select_slider("Mezclas del corpus completo", [50, 100, 200, 500], 200)
    g, null, _ = get_global(target, mode, subs, vacios, n_perm)
    cols = st.columns(3)
    for i, col in enumerate(cols):
        col.plotly_chart(viz.global_hist(null[:, i], int(g.compatibles_reales[i]), g.tolerancia[i], g.valor_p[i]),
                         width="stretch")
    gg = g.copy()
    gg["tolerancia"] = (gg.tolerancia * 100).astype(int).astype(str) + "%"
    st.dataframe(gg.rename(columns={"compatibles_reales": "compatibles (real)", "promedio_azar": "promedio al azar",
                                    "p95_azar": "percentil 95 al azar", "valor_p": "valor p"}),
                 hide_index=True, width="stretch")

    st.subheader("3. ¿El número 2.000 es especial?", anchor=False)
    st.markdown("Si el modelo fuera la clave del corpus, habría un pico de quipus compatibles justo en 2.000. "
                "La curva repite la búsqueda con otros objetivos.")
    st.plotly_chart(viz.target_curve_fig(get_curve(tol, mode, subs, vacios), target), width="stretch")

# ---------------------------------------------------------------- conclusiones
with tab_c:
    st.subheader(f"Top 5 con los ajustes actuales (objetivo {fmt(target)}, ±{tol_pct} %, modo {mode})", anchor=False)
    rows = []
    for _, r in top5.iterrows():
        _, _, pv = get_perm(r.quipu_id, r.ficha, target, mode, subs, vacios)
        rows.append(dict(quipu=r.quipu_id, alias=meta.alias.get(r.quipu_id), procedencia=meta.provenance.get(r.quipu_id) if pd.notna(meta.provenance.get(r.quipu_id)) else "sin dato",
                         bloque_1=fmt(r.bloque_1), bloque_2=fmt(r.bloque_2), compatible="sí" if r.compatible else "no",
                         vacios=f"{r.pct_vacios:.0%}", puntaje=round(r.puntaje, 3), valor_p=round(pv, 3)))
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    _, _, p_ref = get_perm("QU1001", 1, target, mode, subs, vacios)
    g, _, _ = get_global(target, mode, subs, vacios, 200)
    n_sig = sum(r["valor_p"] < 0.05 for r in rows)
    mc = ("; ojo: al probar 5 candidatos, el umbral corregido (Bonferroni) es 0,01, y "
          + ("ninguno lo cumple" if not any(r["valor_p"] < 0.01 for r in rows) else "alguno lo cumple: revisarlo")
          ) if n_sig else ""
    why = (f"Mezclar sus propias cuerdas produce cortes igual de buenos, porque con un solo corte lo que decide la coincidencia "
           f"es casi sólo **el total** del quipu (≈ {fmt(2*target)}), y el total no cambia al mezclar." if mode == "completo" else
           "Con ventana libre hay tantas formas de elegir los bloques que las mezclas también encuentran sumas cercanas al objetivo.")
    procs = ", ".join(f"{r['quipu']} ({r['procedencia'] if pd.notna(r['procedencia']) else 'sin dato'})" for r in rows)
    hu = ("**Ninguno procede de Huánuco**, así que aunque la cifra coincida no hay un vínculo geográfico con el documento de 1549."
          if not any("nuco" in str(r["procedencia"]) for r in rows) else "Hay al menos un candidato de Huánuco: revisarlo con prioridad.")
    excess = "menos" if (g.compatibles_reales < g.promedio_azar).all() else "un número parecido o mayor de"
    st.markdown(f"""
### Lo que encontramos
1. **Sí hay quipus con dos bloques cercanos a {fmt(target)}.** Con el modo «{mode}», {int(corpus.compatible.sum())} de {len(corpus)} quipus
   tienen ambos bloques a ±{tol_pct} %. El top 5 lo encabeza **{top5.iloc[0].quipu_id}**.
2. **Pero el parecido no supera la prueba de casualidad.** {n_sig} de los 5 candidatos tienen valor p < 0,05{mc}.
   {why}
3. **A nivel de corpus tampoco hay exceso.** Con ±5/10/20 % los compatibles reales son
   {', '.join(str(x) for x in g.compatibles_reales)} frente a {', '.join(f'{x:.1f}' for x in g.promedio_azar)} en promedio al azar
   (valores p {', '.join(f'{x:.2f}' for x in g.valor_p)}). El corpus real tiene {excess} quipus compatibles que sus versiones mezcladas.
4. **Control positivo:** la propia ficha de Huánuco (QU1001) pasada por el mismo detector obtiene p = {p_ref:.2f}.
   Es decir, **la regla "dos bloques de 2.000" por sí sola no puede distinguir ni siquiera al modelo verdadero del azar**:
   le falta poder estadístico. Para reconocer el género de Huánuco habría que usar sus subdivisiones (800 + 700 + 500)
   y sus series de color, no sólo los dos totales: eso hace la regla de seis categorías del relato, arriba en esta página.
5. Procedencia del top 5: {procs}. {hu}
""")
    with st.expander("Qué no pudimos comprobar y qué mejoramos"):
        st.markdown("""
**Qué no pudimos comprobar**
- Si los grupos registrados (okr_group_id) son los mismos "tramos" que pensaba el khipukamayuq.
- Valores vacíos: no sabemos si eran ceros reales o nudos perdidos; por eso penalizan y no se rellenan.
- En la ficha moderna los tramos estatal/local **no son contiguos**; la búsqueda por bloques seguidos simplifica el modelo.
- Una coincidencia numérica no es una traducción: no prueba que el quipu registre servicios a los Inca.

**Mejoras respecto al método original (cada una se puede activar o desactivar)**
- **Ventana libre:** permite que sobren cuerdas antes o después de los bloques (como las cuerdas 22–24 de Huánuco).
  Encuentra muchos más compatibles… y la prueba global muestra que el azar también los encuentra: más flexibilidad = más casualidades.
- **Subsidiarias:** opcional; en Huánuco no se suman, por eso viene apagado.
- **Prueba global con 5/10/20 %, curva de objetivos y control positivo**: para no depender de un solo umbral ni de un solo número.
""")
    st.caption("Uso de IA: el código, los textos y los gráficos se desarrollaron con ayuda de Claude (Anthropic); "
               "el método y las decisiones fueron revisados por el equipo. Ver README.")
