"""
Detector de casualidad para quipus — Hackatón Global del Quipu 2026
Ejecutar:  streamlit run app.py
"""
import numpy as np
import pandas as pd
import streamlit as st

import quipu_core as qc
import viz
import theme
import taller

st.set_page_config(page_title="Quipus: ¿coincidencia real o casual?", page_icon="🪢", layout="wide")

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

# ---------------------------------------------------------------- barra lateral
st.sidebar.title("Ajustes")
with st.sidebar.expander("Regla de dos bloques (pestaña Método)", expanded=False):
    target = st.slider("Objetivo por bloque", 500, 8000, 2000, 50,
                       help="El modelo de Huánuco (1549) espera dos bloques de 2.000.")
    tol_pct = st.slider("Tolerancia (± %)", 1, 30, 10, 1,
                        help="Un quipu es 'compatible' si CADA bloque está dentro de este margen.")
    mode_label = st.radio("Cómo buscar los bloques", ["Quipu completo (método original)", "Ventana libre (mejora)"],
                          help="Completo: un corte divide todas las colgantes de la ficha en dos. "
                               "Ventana: dos bloques seguidos en cualquier parte de la ficha.")
    vac_label = st.radio("Valores vacíos", ["Bloque incompleto (bases)", "Vacío = 0 (sensibilidad)"],
                         help="Según las bases, un vacío deja el bloque incompleto: no es cero.")
    subs = st.toggle("Sumar subsidiarias a su colgante", False,
                     help="En la ficha de Huánuco las subsidiarias 3.1 y 4.1 NO entran en las sumas, "
                          "por eso viene apagado.")
tol = tol_pct / 100
mode = "completo" if mode_label.startswith("Quipu") else "ventana"
vacios = "estricto" if vac_label.startswith("Bloque") else "cero"
st.sidebar.caption("Vacío = sin dato, nunca cero. Datos: Open Quipu (Medium) · "
                   "commit " + qc.COMMIT[:7])

arrays = get_arrays(subs)
rank = get_ranking(target, tol, mode, subs, vacios)
corpus = rank[rank.quipu_id != "QU1001"].reset_index(drop=True)
corpus.index += 1
top5 = corpus.head(5)
fq = dict(zip(rank.quipu_id, rank.ficha))

# ---------------------------------------------------------------- encabezado
theme.header(st)
tab_res, tab_hc, tab_m, tab_t = st.tabs(["Resultado", "Huánuco y candidato", "Método", "Taller del quipucamayoc"])
tab_r, tab_v, tab_d, tab_c = tab_m.tabs(["Ranking de dos bloques", "Visor de quipus", "Detector de casualidad",
                                         "Conclusiones de dos bloques"])
R = get_resultados()
res6, ctl, fich6 = R["r6_resumen"], R["controles"], R["r6_fichas"]
fich_c = fich6[fich6.quipu_id != "QU1001"]
pick = lambda c, perfil="Huánuco", d=qc.R6_DELTA: res6[(res6.control == c) & (res6.perfil == perfil)
                                                       & np.isclose(res6.delta, d)].iloc[0]
main = pick("A")
pos = ctl[ctl.prueba == "control positivo QU1001 (D)"].set_index("control").p_inferior
iny = ctl[ctl.prueba.str.startswith("poder")].iloc[0]
iny_sola = (R["r6_inyeccion"].query("~se_une_a_vecinas").D_con <= qc.R6_DELTA).mean()
p2 = ctl[ctl.prueba == "control positivo QU1001 (error)"].p_inferior.iloc[0]
CONTROLES = {"Control A": "Se mezclan las colgantes dentro de cada ficha; cada cuerda se lleva su valor, su vacío y su color.",
             "Control B": "Los colores quedan fijos; los valores (con sus vacíos) se mezclan sólo entre cuerdas del "
                          "mismo color dentro de la ficha.",
             "Regla de dos bloques": "Comparación: la regla original (dos bloques seguidos de 2.000 ±10 % por ficha, "
                                     "vacío = bloque incompleto) frente a 1.000 mezclas dentro de cada ficha."}

# ---------------------------------------------------------------- resultado
with tab_res:
    st.markdown(f"### Con el umbral calibrado (δ = {dec(qc.R6_DELTA)}), {int(main.real)} piezas del corpus se parecen a "
                f"Huánuco en el orden registrado, frente a {dec(main.media_azar)} al mezclar sus cuerdas (p = "
                f"{dec(main.p_exceso, 3)}): " + ("el orden real supera al azar." if main.p_exceso < 0.05 else
                                                 "**el parecido con Huánuco no supera al azar.**"))
    st.markdown(f"**Regla de seis categorías (R6):** buscamos en cada ficha 6 tramos de color seguidos que alternen dos "
                f"colores (A-B-A-B-A-B), sin vacíos, y medimos su distancia D a las proporciones de las cuerdas 7–21 de "
                f"Huánuco (360 · 440 · 240 · 180 · 40 · 120). Una pieza se parece si D ≤ {dec(qc.R6_DELTA)}; ese umbral se "
                "calibró sólo con la ficha de Huánuco, antes de mirar el corpus.")
    ctrl = st.segmented_control("Prueba", list(CONTROLES), default="Control A") or "Control A"
    st.caption(CONTROLES[ctrl])
    if ctrl == "Regla de dos bloques":
        d2, n2 = R["dos_bloques"], R["dos_bloques_nulos"]
        row = d2[(d2.vacios == "estricto") & np.isclose(d2.tolerancia, 0.10)].iloc[0]
        null = n2[n2.vacios == "estricto"]["0.10"].values
        real, media, lo, hi, p = int(row.compatibles_reales), row.promedio_azar, row.ic95_inf, row.ic95_sup, row.valor_p
        unidad, ev, sin = "Piezas evaluadas / sin evaluar", int(row.piezas_evaluadas), len(R["dos_bloques_piezas"]) - int(row.piezas_evaluadas)
        xlabel, ttl = "Piezas compatibles (±10 %)", f"Dos bloques de 2.000 ±10 % · p = {dec(p, 3)}"
    else:
        c = ctrl[-1]
        row = pick(c)
        null = R["r6_nulos"].query("control == @c")[f"{qc.R6_DELTA:.2f}"].values
        real, media, lo, hi, p = int(row.real), row.media_azar, row.ic95_inf, row.ic95_sup, row.p_exceso
        unidad, ev = "Fichas evaluadas / sin evaluar", int((fich_c.estado == "evaluable").sum())
        sin = len(fich_c) - ev
        xlabel, ttl = f"Piezas con D ≤ {dec(qc.R6_DELTA)}", f"Control {c} · piezas con D ≤ {dec(qc.R6_DELTA)} · p = {dec(p, 3)}"
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Piezas en el orden real", real)
    m2.metric("Media de las mezclas (IC 95 %)", f"{dec(media)} ({lo:.0f}–{hi:.0f})")
    m3.metric("Valor p", dec(p, 3), help="(1 + mezclas con tantas piezas o más que el orden real) / (1 + 1.000)")
    m4.metric(unidad, f"{ev} / {sin}")
    st.plotly_chart(viz.global_hist(null, real, 0.10, p, title=ttl, xlabel=xlabel), width="stretch")
    st.markdown(f"**Control positivo:** la ficha de Huánuco da D = 0 y p = {dec(pos['A'], 3)} (control A) y "
                f"{dec(pos['B'], 3)} (control B): R6 sí la reconoce, mientras que la regla de dos bloques no (p = {dec(p2, 3)}). "
                f"**Poder:** al insertar las cuerdas 7–21 de Huánuco con ±20 % de ruido en 200 fichas reales, R6 la detecta en el "
                f"{dec(100 * iny.real, 1)} % de los casos ({100 * iny_sola:.0f} % si el bloque no se une por color con sus "
                f"vecinas), frente a {100 * iny.media_azar:.0f} % sin inyección.")
    with st.expander("Análisis secundarios: umbral δ, especificidad y fichas evaluables"):
        c = "B" if ctrl == "Control B" else "A"
        st.plotly_chart(viz.delta_curve_fig(res6[(res6.control == c) & (res6.perfil == "Huánuco")], qc.R6_DELTA),
                        width="stretch")
        spec = pd.DataFrame([dict(perfil=pf, proporciones=" · ".join(str(x) for x in qc.R6_PERFILES[pf]), δ=d,
                                  orden_real=int(r.real), media_mezclas=round(r.media_azar, 2), valor_p=round(r.p_exceso, 3))
                             for pf in qc.R6_PERFILES for d in (qc.R6_DELTA, 0.20) for r in [pick(c, pf, d)]])
        st.dataframe(spec, hide_index=True, width="stretch")
        h20, plano = pick(c, d=0.20), pick(c, "plano", 0.20)
        evr = ctl[(ctl.prueba == "fichas evaluables") & (ctl.control == c)].iloc[0]
        st.markdown(f"""
**Cómo leerlo.** Con el δ calibrado ninguna pieza queda a menos de {dec(qc.R6_DELTA)} del perfil de Huánuco, y las mezclas
tampoco producen casi ninguna: el corpus no tiene copias bien conservadas del tramo local de Huánuco (frente a un
registro aislado o dañado, o con otras cifras, la prueba tiene poco poder; ver README). Con un umbral laxo (δ = 0,20) aparecen
{int(h20.real)} piezas frente a {dec(h20.media_azar)} al azar (p = {dec(h20.p_exceso, 3)}): el orden real **sí** tiene estructura
(tramos de color alternos con subtotales parecidos). Pero esa estructura **no es propia de Huánuco**: el perfil plano
(seis partes iguales) la capta mejor ({int(plano.real)} frente a {dec(plano.media_azar)}), y el invertido y el creciente también
superan al azar. Es una regularidad del corpus, no una firma de Huánuco.

**Fichas evaluables** (con al menos una ventana completa y alternante): {int(evr.real)} en el orden real frente a
{dec(evr.media_azar, 1)} en las mezclas del control {c} (IC 95 %: {evr.ic95_inf:.0f}–{evr.ic95_sup:.0f}).
""")
        st.dataframe(fich_c.estado.value_counts().reindex(qc.R6_ESTADOS).rename("fichas").rename_axis("estado en el orden real"),
                     width="stretch")

# ---------------------------------------------------------------- Huánuco y candidato
with tab_hc:
    st.markdown("A la izquierda, la ficha de Huánuco (QU1001) con sus **6 categorías** (cuerdas 7–21). A la derecha, un "
                "candidato del corpus con su **ventana más parecida**, sombreada igual. Las cuerdas fuera de la ventana "
                "van en gris y los vacíos se marcan con ∅.")
    top = fich_c[np.isfinite(fich_c.D)].sort_values("D").head(6)
    dD = dict(zip(zip(top.quipu_id, top.ficha), top.D))
    prov = lambda q: meta.provenance.get(q) if pd.notna(meta.provenance.get(q)) else "s/procedencia"
    k = st.selectbox("Candidato (las 6 fichas con menor D)", list(dD),
                     format_func=lambda k: f"{k[0]} · ficha {k[1]} · {meta.alias.get(k[0], '')} · {prov(k[0])} · D = {dec(dD[k], 3)}")
    fichas = get_fichas()
    fc = fichas[k]
    qa_h, cat_h, _ = qc.r6_view(fichas[("QU1001", 1)])
    qa_c, cat_c, D_c = qc.r6_view(fc)
    izq, der = st.columns(2)
    izq.plotly_chart(viz.draw_quipu(qa_h, cords, title="QU1001 · Huánuco: 6 categorías", categories=cat_h), width="stretch")
    der.plotly_chart(viz.draw_quipu(qa_c, cords, title=f"{k[0]} · ficha {k[1]}: ventana más parecida", categories=cat_c),
                     width="stretch")
    tot_c = sum(np.nansum(fc.values[a:b]) for a, b in cat_c)
    tot_h = sum(c[3] for c in qc.R6_CATEGORIAS)
    tabla = pd.DataFrame([{"categoría": nom, "Huánuco: cuerdas": f"{a}–{b}" if a != b else str(a), "Huánuco: color": col,
                           "Huánuco: subtotal": h, "Huánuco: %": round(100 * h / tot_h, 1),
                           "candidato: cuerdas": f"{fc.orders[x]:.0f}–{fc.orders[y - 1]:.0f}" if y - x > 1 else f"{fc.orders[x]:.0f}",
                           "candidato: color": fc.colors[x], "candidato: subtotal": np.nansum(fc.values[x:y]),
                           "candidato: %": round(100 * np.nansum(fc.values[x:y]) / tot_c, 1),
                           "|diferencia| (puntos)": round(abs(100 * np.nansum(fc.values[x:y]) / tot_c - 100 * h / tot_h), 1)}
                          for (nom, a, b, h, col), (x, y) in zip(qc.R6_CATEGORIAS, cat_c)])
    st.dataframe(tabla, hide_index=True, width="stretch",
                 column_config={"candidato: subtotal": st.column_config.NumberColumn(format="%.0f")})
    st.markdown(f"**D = ½ · Σ |% candidato − % Huánuco| = {dec(D_c, 3)}** (umbral calibrado δ = {dec(qc.R6_DELTA)}). "
                + ("Este candidato **no** llega al umbral: es el más parecido del corpus, pero no lo bastante."
                   if D_c > qc.R6_DELTA else "Este candidato está dentro del umbral."))
    st.caption("La regla sólo exige que alternen dos colores, no que sean los mismos de Huánuco (AB y W). "
               "Se muestran fichas (quipu_id, record_index); una pieza con varias fichas aparece por cada una.")


# ---------------------------------------------------------------- ranking
with tab_r:
    st.markdown(
        "En **1549** los chupaychos de **Huánuco** declararon sus servicios al Inca. El modelo del hackatón "
        "propone que ese registro se ordenó en **dos bloques de 2.000**. Esta app busca quipus del corpus con esa "
        "estructura… **y luego comprueba si el parecido aparecería igual por puro azar.**")
    st.markdown('<div class="nota">Los <b>khipu</b> eran registros de cuerdas anudadas que se usaban en los Andes; '
                'los <b>khipukamayuq</b> eran los especialistas que los anudaban y leían. Cada nudo guarda un número '
                'en base diez; los colores ayudaban a distinguir categorías.</div>', unsafe_allow_html=True)
    st.write("")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Quipus evaluados", len(corpus))
    c2.metric(f"Compatibles (±{tol_pct}%)", int(corpus.compatible.sum()))
    c3.metric("Mejor candidato", top5.iloc[0].quipu_id if len(top5) else "—")
    c4.metric("Modo", "completo" if mode == "completo" else "ventana libre")

    st.subheader("Ranking en vivo")
    st.markdown(f"**Puntaje = 1 − error / {fmt(2*target)} − 0,5 × % de vacíos**, donde error = "
                f"|bloque 1 − {fmt(target)}| + |bloque 2 − {fmt(target)}|. Mueve los deslizadores de la izquierda "
                "y la tabla se recalcula al instante.")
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
    st.caption("QU1001 es la ficha moderna de Huánuco: aparece como **control positivo**, no compite en el top 5.")

# ---------------------------------------------------------------- visor
with tab_v:
    opts = ["QU1001"] + list(corpus.quipu_id)
    lab = lambda q: f"{q} · {meta.alias.get(q, '')} · {meta.provenance.get(q) if pd.notna(meta.provenance.get(q)) else 's/procedencia'}"
    q = st.selectbox("Elige un quipu (ordenados por puntaje)", opts, index=1, format_func=lab)
    qa = arrays[(q, fq[q])]
    row = rank.set_index("quipu_id").loc[q]
    if q == "QU1001":
        model = st.toggle("Mostrar los tramos del modelo (estatal / local) en vez de los bloques encontrados", True)
    else:
        model = False
    if model:
        fig = viz.draw_quipu(qa, cords, title="Huánuco · tramos del modelo",
                             model_sets=(["huanuco:cord:" + s for s in qc.HUANUCO_ESTATAL],
                                         ["huanuco:cord:" + s for s in qc.HUANUCO_LOCAL]))
    else:
        fig = viz.draw_quipu(qa, cords, (row.g_ini, row.g_corte, row.g_fin),
                             title=f"{q}: bloque 1 = {fmt(row.bloque_1)} · bloque 2 = {fmt(row.bloque_2)}")
    st.plotly_chart(fig, width="stretch")
    a, b, c, d = st.columns(4)
    a.metric("Colgantes", len(qa.values))
    b.metric("Grupos", qa.n_groups)
    c.metric("Vacíos (sin dato)", int(np.isnan(qa.values).sum()))
    d.metric("Subsidiarias", int(((cords.quipu_id == q) & (cords.record_index == fq[q])).sum() - len(qa.values)))
    st.caption("Cada línea vertical es una cuerda colgante con sus colores reales (códigos Ascher). Las ramitas "
               "diagonales son subsidiarias. ∅ marca una cuerda sin valor (no es cero). Pasa el cursor para ver detalles.")
    if q == "QU1001" and model:
        st.info("Ojo: en la propia ficha de Huánuco los dos tramos **no son contiguos**: las cuerdas de 500 (25 y 26) "
                "están al final y las cuerdas 22–24 no cuentan. Por eso una búsqueda de 'dos bloques seguidos' "
                "no puede reproducir exactamente el modelo.")
    elif q in meta.index and pd.notna(meta.image_url.get(q)):
        st.markdown(f"[Ver fotografía/dibujo del quipu en Khipu Field Guide]({meta.image_url[q]})")

# ---------------------------------------------------------------- detector
with tab_d:
    st.subheader("1 · ¿El parecido de UN quipu es casual?")
    st.markdown("Mezclamos 1.000 veces las cuerdas colgantes **dentro de cada ficha** (cada cuerda se lleva su valor "
                "y su vacío; los grupos conservan su tamaño) y repetimos exactamente la misma búsqueda. "
                "**Valor p** = proporción de mezclas que salen igual o mejor que el orden real. "
                "Si p es grande, el orden real no tiene nada especial.")
    qd = st.selectbox("Quipu a probar", ["QU1001"] + list(corpus.quipu_id), index=1, format_func=lab, key="qd")
    real, perm, p = get_perm(qd, fq[qd], target, mode, subs, vacios)
    total = np.nansum(arrays[(qd, fq[qd])].values)
    floor = abs(total - 2 * target)
    if not np.isfinite(real):
        st.info(f"Con «vacío = bloque incompleto», ningún corte de {qd} deja los dos bloques completos: "
                "no se puede evaluar. Cambia «Valores vacíos» en los ajustes para verlo con vacío = 0.")
    elif mode == "completo":
        st.plotly_chart(viz.perm_histogram(perm, real, p, f"{qd}: valor p = {p:.3f}"), width="stretch")
        st.info(f"**Por qué pasa esto:** {qd} suma {fmt(total)} en total. Con un solo corte, el error nunca puede bajar de "
                f"|total − {fmt(2*target)}| = **{fmt(floor)}**, y mezclar no cambia el total. "
                f"El {np.mean(perm <= floor + 1e-9):.0%} de las mezclas llega exactamente a ese piso.")
    else:
        st.plotly_chart(viz.perm_histogram(perm[np.isfinite(perm)], real, p, f"{qd}: valor p = {p:.3f}"), width="stretch")
    if np.isfinite(real) and p < 0.05:
        st.success(f"p = {p:.3f}: el orden real de {qd} es mejor que el 95% de las mezclas. Señal de estructura.")
    elif np.isfinite(real):
        st.warning(f"p = {p:.3f}: el {p:.0%} de las mezclas iguala o supera al orden real. "
                   "**El parecido se explica por el azar** (sobre todo por el total del quipu, que la mezcla no cambia).")

    st.subheader("2 · Prueba global: ¿hay más quipus compatibles de los que daría el azar?")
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

    st.subheader("3 · ¿El número 2.000 es especial?")
    st.markdown("Si el modelo fuera la clave del corpus, esperaríamos un pico de quipus compatibles justo en 2.000. "
                "Esta curva repite la búsqueda con otros objetivos.")
    st.plotly_chart(viz.target_curve_fig(get_curve(tol, mode, subs, vacios), target), width="stretch")

# ---------------------------------------------------------------- conclusiones
with tab_c:
    st.subheader(f"Top 5 con los ajustes actuales (objetivo {fmt(target)}, ±{tol_pct}%, modo {mode})")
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
   tienen ambos bloques a ±{tol_pct}%. El top 5 lo encabeza **{top5.iloc[0].quipu_id}**.
2. **Pero el parecido no supera la prueba de casualidad.** {n_sig} de los 5 candidatos tienen valor p < 0,05{mc}.
   {why}
3. **A nivel de corpus tampoco hay exceso.** Con ±5/10/20% los compatibles reales son
   {', '.join(str(x) for x in g.compatibles_reales)} frente a {', '.join(f'{x:.1f}' for x in g.promedio_azar)} en promedio al azar
   (valores p {', '.join(f'{x:.2f}' for x in g.valor_p)}). El corpus real tiene {excess} quipus compatibles que sus versiones mezcladas.
4. **Control positivo:** la propia ficha de Huánuco (QU1001) pasada por el mismo detector obtiene p = {p_ref:.2f}.
   Es decir, **la regla "dos bloques de 2.000" por sí sola no puede distinguir ni siquiera al modelo verdadero del azar**:
   le falta poder estadístico. Para reconocer el género de Huánuco habría que usar sus subdivisiones (800 + 700 + 500)
   y sus series de color, no sólo los dos totales: eso hace la regla de seis categorías de la pestaña «Resultado».
5. Procedencia del top 5: {procs}. {hu}

### Qué no pudimos comprobar
- Si los grupos registrados (okr_group_id) son los mismos "tramos" que pensaba el khipukamayuq.
- Valores vacíos: no sabemos si eran ceros reales o nudos perdidos; por eso penalizan y no se rellenan.
- En la ficha moderna los tramos estatal/local **no son contiguos**; la búsqueda por bloques seguidos simplifica el modelo.
- Una coincidencia numérica no es una traducción: no prueba que el quipu registre servicios a los Inca.

### Mejoras respecto al método original (cada una se puede activar/desactivar)
- **Ventana libre:** permite que sobren cuerdas antes o después de los bloques (como las cuerdas 22–24 de Huánuco).
  Encuentra muchos más compatibles… y la prueba global muestra que el azar también los encuentra: más flexibilidad = más casualidades.
- **Subsidiarias:** opcional; en Huánuco no se suman, por eso viene apagado.
- **Prueba global con 5/10/20%, curva de objetivos y control positivo**: para no depender de un solo umbral ni de un solo número.
""")
    st.caption("Uso de IA: el código, los textos y los gráficos se desarrollaron con ayuda de Claude (Anthropic); "
               "el método y las decisiones fueron revisados por el equipo. Ver README.")

# ---------------------------------------------------------------- taller
with tab_t:
    st.subheader("Taller del quipucamayoc: anuda tu propio quipu")
    st.markdown("Los khipukamayuq guardaban números en cuerdas con un sistema **decimal**. Aquí puedes "
                "registrar tus propios datos paso a paso y luego intentar leer un quipu tú mismo.")
    modo_t = st.segmented_control("¿Qué quieres hacer?", ["Construir mi quipu", "Reto: lee el quipu"],
                                  default="Construir mi quipu")
    theme.divider(st)

    if modo_t == "Construir mi quipu":
        # Paso 1
        st.markdown("### Paso 1 · ¿Qué quieres registrar?")
        PLANTILLAS = {
            "Mi edad y mi familia": [("Mi edad", 27, "Marrón claro (alpaca)"), ("Personas en casa", 5, "Azul índigo"),
                                      ("Hermanos", 2, "Rojo (cochinilla)")],
            "Una fecha": [("Día", 29, "Blanco (algodón)"), ("Mes", 11, "Amarillo"), ("Año", 2026, "Rojo (cochinilla)")],
            "Como en Huánuco: servicios": [("Cultivar", 800, "Blanco (algodón)"), ("Construir", 700, "Marrón oscuro"),
                                            ("Tejer", 500, "Marrón claro (alpaca)")],
            "Empiezo de cero": [("Cuerda 1", 1, "Blanco (algodón)")],
        }
        plantilla = st.radio("Elige una idea (luego puedes cambiar todo)", list(PLANTILLAS), horizontal=True)
        if st.session_state.get("_plantilla") != plantilla:
            st.session_state._plantilla = plantilla
            st.session_state.cuerdas = [dict(etiqueta=e, valor=v, color=c) for e, v, c in PLANTILLAS[plantilla]]
        cuerdas = st.session_state.cuerdas

        # Paso 2
        st.markdown("### Paso 2 · Escribe tus números y elige colores")
        st.caption("Cada cuerda colgante guarda un número entre 0 y 9.999. El color sirve para distinguir de qué trata cada cuerda.")
        for i, c in enumerate(cuerdas):
            a, b, d, e = st.columns([3, 2, 3, 1])
            c["etiqueta"] = a.text_input("Qué registra", c["etiqueta"], key=f"et{i}{plantilla}", max_chars=18)
            c["valor"] = int(b.number_input("Número", 0, 9999, int(c["valor"]), key=f"va{i}{plantilla}"))
            c["color"] = d.selectbox("Color", list(taller.COLORES), list(taller.COLORES).index(c["color"]),
                                     key=f"co{i}{plantilla}")
            e.write(""); e.write("")
            if e.button("✕", key=f"del{i}{plantilla}", help="Quitar esta cuerda", disabled=len(cuerdas) == 1):
                cuerdas.pop(i); st.rerun()
        if st.button("＋ Añadir cuerda", disabled=len(cuerdas) >= 8):
            cuerdas.append(dict(etiqueta=f"Cuerda {len(cuerdas) + 1}", valor=1, color="Blanco (algodón)"))
            st.rerun()

        # Paso 3
        st.markdown("### Paso 3 · Mira cómo se convierte en nudos")
        c1, c2, c3 = st.columns(3)
        c1.markdown("**Nudos simples** ●  \nPara millares, centenas y decenas: tantos nudos como la cifra.")
        c2.markdown("**Nudo largo** ▮  \nSólo en las unidades: tantas vueltas como la cifra (2 a 9).")
        c3.markdown("**Nudo en ocho** 8  \nSólo para el 1 de las unidades. El **cero** es un espacio vacío.")
        for c in cuerdas:
            st.markdown(f"- **{c['etiqueta']} = {c['valor']:,}**".replace(",", ".") + f" → {taller.explicar(c['valor'])}")

        # Paso 4
        st.markdown("### Paso 4 · ¿Agregas una cuerda de total?")
        total_on = st.toggle("Sí, añadir una cuerda que sume todas (como hacían los contadores inca)", True)
        tot = sum(c["valor"] for c in cuerdas)
        if total_on and tot > 9999:
            st.warning("El total pasa de 9.999: no cabe en una cuerda de este taller, así que no la dibujo.")
        # Paso 5
        st.markdown("### Paso 5 · Tu quipu")
        dib = [dict(etiqueta=c["etiqueta"], valor=c["valor"], color=taller.COLORES[c["color"]]) for c in cuerdas]
        if total_on and tot <= 9999:
            dib.append(dict(etiqueta="Total", valor=tot, color="W", total=True))
        nombre = st.text_input("Ponle nombre a tu quipu", "Mi quipu")
        fig_t = taller.dibujar(dib, nombre)
        st.plotly_chart(fig_t, width="stretch")
        st.caption("Pasa el cursor sobre una cuerda para ver cómo se lee. Con el ícono de cámara del gráfico la guardas como imagen.")
        d1, d2 = st.columns(2)
        d1.download_button("⬇ Descargar mi quipu (página interactiva)", fig_t.to_html(include_plotlyjs="cdn"),
                           file_name="mi_quipu.html", mime="text/html")
        d2.download_button("⬇ Descargar los datos (mismo formato que el corpus)",
                           taller.tabla(dib).to_csv(index=False).encode("utf-8-sig"),
                           file_name="mi_quipu.csv", mime="text/csv")

    else:
        st.markdown("### Reto · ¿Qué número guarda cada cuerda?")
        st.markdown("Mira los nudos de arriba hacia abajo: **millares, centenas, decenas y unidades**. "
                    "Escribe tu respuesta y comprueba.")
        nivel = st.radio("Dificultad", ["Fácil (hasta 99)", "Medio (hasta 999)", "Difícil (hasta 9.999)"], horizontal=True)
        tope = {"F": 99, "M": 999, "D": 9999}[nivel[0]]
        if st.session_state.get("_nivel") != nivel or "reto" not in st.session_state:
            st.session_state._nivel = nivel
            st.session_state.reto = None
        if st.button("🎲 Nuevo quipu") or st.session_state.reto is None:
            rng = np.random.default_rng()
            st.session_state.reto = [int(v) for v in rng.integers(1, tope + 1, 3)]
            st.session_state.reto_id = int(rng.integers(1e9))
        reto = st.session_state.reto
        cols_r = ["RM", "AB", "PB"]
        dib = [dict(etiqueta=f"Cuerda {chr(65 + i)}", valor=v, color=cols_r[i]) for i, v in enumerate(reto)]
        st.plotly_chart(taller.dibujar(dib, "", mostrar_numeros=False), width="stretch")
        with st.form(f"reto{st.session_state.reto_id}"):
            cs = st.columns(3)
            resp = [cs[i].number_input(f"Cuerda {chr(65 + i)}", 0, 9999, 0, key=f"r{i}{st.session_state.reto_id}")
                    for i in range(3)]
            ok = st.form_submit_button("Comprobar")
        if ok:
            aciertos = sum(int(a == b) for a, b in zip(resp, reto))
            if aciertos == 3:
                st.success("¡3 de 3! Ya lees quipus como un khipukamayuq. 🎉")
                st.balloons()
            else:
                st.warning(f"{aciertos} de 3. Revisa la explicación y vuelve a intentarlo, o pide un nuevo quipu.")
            for i, (a, b) in enumerate(zip(resp, reto)):
                st.markdown(f"{'✅' if a == b else '❌'} **Cuerda {chr(65 + i)} = {b:,}**".replace(",", ".")
                            + f" (dijiste {a:,}) → {taller.explicar(b)}".replace(",", "."))
