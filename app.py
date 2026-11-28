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
def get_ranking(target, tol, mode, subs):
    return qc.ranking(get_arrays(subs), target, tol, mode)


@st.cache_data(show_spinner="Mezclando cuerdas 1.000 veces…")
def get_perm(q, target, mode, subs, n_perm=1000):
    real, perm, p = qc.permutation_test(get_arrays(subs)[q], target, mode, n_perm)
    return real, perm, p


@st.cache_data(show_spinner="Prueba global: mezclando el corpus completo…")
def get_global(target, mode, subs, n_perm):
    return qc.global_test(get_arrays(subs), target, (0.05, 0.10, 0.20), mode, n_perm)


@st.cache_data(show_spinner="Probando otros objetivos…")
def get_curve(tol, mode, subs):
    return qc.target_curve(get_arrays(subs), np.arange(500, 8001, 50), tol, mode)


cords, quipus = get_data()
meta = quipus.set_index("quipu_id")
fmt = lambda x: "—" if pd.isna(x) else f"{x:,.0f}".replace(",", ".")

# ---------------------------------------------------------------- barra lateral
st.sidebar.title("Ajustes")
target = st.sidebar.slider("Objetivo por bloque", 500, 8000, 2000, 50,
                           help="El modelo de Huánuco (1549) espera dos bloques de 2.000.")
tol_pct = st.sidebar.slider("Tolerancia (± %)", 1, 30, 10, 1,
                            help="Un quipu es 'compatible' si CADA bloque está dentro de este margen.")
tol = tol_pct / 100
mode_label = st.sidebar.radio("Cómo buscar los bloques", ["Quipu completo (método original)", "Ventana libre (mejora)"],
                              help="Completo: un corte divide todas las colgantes en dos. "
                                   "Ventana: dos bloques seguidos en cualquier parte del quipu.")
mode = "completo" if mode_label.startswith("Quipu") else "ventana"
subs = st.sidebar.toggle("Sumar subsidiarias a su colgante", False,
                         help="En la ficha de Huánuco las subsidiarias 3.1 y 4.1 NO entran en las sumas, "
                              "por eso viene apagado.")
st.sidebar.caption("Vacío = sin dato, nunca cero. Datos: Open Quipu (Medium) · "
                   "commit " + qc.COMMIT[:7])

arrays = get_arrays(subs)
rank = get_ranking(target, tol, mode, subs)
corpus = rank[rank.quipu_id != "QU1001"].reset_index(drop=True)
corpus.index += 1
top5 = corpus.head(5)

# ---------------------------------------------------------------- encabezado
theme.header(st)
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

tab_r, tab_v, tab_d, tab_c = st.tabs(["Ranking", "Visor de quipus", "Detector de casualidad", "Conclusiones"])

# ---------------------------------------------------------------- ranking
with tab_r:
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
    qa = arrays[q]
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
    d.metric("Subsidiarias", int((cords.quipu_id == q).sum() - len(qa.values)))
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
    real, perm, p = get_perm(qd, target, mode, subs)
    st.plotly_chart(viz.perm_histogram(perm, real, p, f"{qd}: valor p = {p:.3f}"), width="stretch")
    total = np.nansum(arrays[qd].values)
    floor = abs(total - 2 * target)
    if mode == "completo":
        st.info(f"**Por qué pasa esto:** {qd} suma {fmt(total)} en total. Con un solo corte, el error nunca puede bajar de "
                f"|total − {fmt(2*target)}| = **{fmt(floor)}**, y mezclar no cambia el total. "
                f"El {np.mean(perm <= floor + 1e-9):.0%} de las mezclas llega exactamente a ese piso.")
    if p < 0.05:
        st.success(f"p = {p:.3f}: el orden real de {qd} es mejor que el 95% de las mezclas. Señal de estructura.")
    else:
        st.warning(f"p = {p:.3f}: el {p:.0%} de las mezclas iguala o supera al orden real. "
                   "**El parecido se explica por el azar** (sobre todo por el total del quipu, que la mezcla no cambia).")

    st.subheader("2 · Prueba global: ¿hay más quipus compatibles de los que daría el azar?")
    n_perm = st.select_slider("Mezclas del corpus completo", [50, 100, 200, 500], 200)
    g, null = get_global(target, mode, subs, n_perm)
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
    st.plotly_chart(viz.target_curve_fig(get_curve(tol, mode, subs), target), width="stretch")

# ---------------------------------------------------------------- conclusiones
with tab_c:
    st.subheader(f"Top 5 con los ajustes actuales (objetivo {fmt(target)}, ±{tol_pct}%, modo {mode})")
    rows = []
    for _, r in top5.iterrows():
        _, _, pv = get_perm(r.quipu_id, target, mode, subs)
        qa_ = arrays[r.quipu_id]
        rows.append(dict(quipu=r.quipu_id, alias=meta.alias.get(r.quipu_id), procedencia=meta.provenance.get(r.quipu_id) if pd.notna(meta.provenance.get(r.quipu_id)) else "sin dato",
                         bloque_1=fmt(r.bloque_1), bloque_2=fmt(r.bloque_2), compatible="sí" if r.compatible else "no",
                         vacios=f"{r.pct_vacios:.0%}", puntaje=round(r.puntaje, 3), valor_p=round(pv, 3)))
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    _, _, p_ref = get_perm("QU1001", target, mode, subs)
    g, _ = get_global(target, mode, subs, 200)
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
   y sus series de color, no sólo los dos totales.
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
