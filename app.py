"""
Detector de casualidad para quipus — Hackatón Global del Quipu 2026
Ejecutar:  streamlit run app.py
"""
import numpy as np
import pandas as pd
import streamlit as st

import quipu_core as qc
import viz
import viz3d
import theme
import taller

st.set_page_config(page_title="Quipus: ¿coincidencia real o casual?", page_icon=theme.ICONO, layout="wide",
                   initial_sidebar_state="collapsed")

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

# ---------------------------------------------------------------- barra lateral
st.sidebar.title("Ajustes del método")
st.sidebar.caption("Cambian sólo la pestaña Método.")
with st.sidebar.expander("Regla de dos bloques", expanded=False):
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
st.sidebar.caption(f"Un vacío es un dato que falta, nunca un cero. Datos: Open Quipu (Medium), commit {qc.COMMIT[:7]}.")

arrays = get_arrays(subs)
rank = get_ranking(target, tol, mode, subs, vacios)
corpus = rank[rank.quipu_id != "QU1001"].reset_index(drop=True)
corpus.index += 1
top5 = corpus.head(5)
fq = dict(zip(rank.quipu_id, rank.ficha))

# ---------------------------------------------------------------- encabezado
theme.header(st)
tab_res, tab_hc, tab_m, tab_t = st.tabs(["Resultado", "Huánuco y candidatos", "Método", "Taller del quipucamayoc"])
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
reconoce = lambda p: "la prueba sí la reconoce" if p < 0.05 else "esta regla no la reconoce"

# ---------------------------------------------------------------- resultado
with tab_res:
    M = int((R["r6_nulos"].control == "A").sum())
    n_piezas = fich_c.quipu_id.nunique()
    if main.p_exceso < 0.05:
        frase = "El orden real de las cuerdas se parece a Huánuco más de lo que daría el azar."
    elif int(main.real) == 0:
        frase = "Ninguna pieza del corpus se parece a Huánuco más de lo que daría el azar."
    else:
        frase = "El parecido con Huánuco no supera al azar."
    st.header(frase, anchor=False)
    cifras = [
        (str(int(main.real)), f"{'pieza' if int(main.real) == 1 else 'piezas'} del corpus parecidas a Huánuco", "real"),
        (dec(main.media_azar), f"en promedio al mezclar las cuerdas (IC 95 %: {main.ic95_inf:.0f}–{main.ic95_sup:.0f})", "azar"),
        (dec(main.p_exceso, 3), "valor p: qué tan seguido el azar iguala o supera al orden real", None),
        (dec(pos["A"], 3), f"valor p de la propia ficha de Huánuco: {reconoce(pos['A'])}", "huanuco"),
    ]
    st.markdown(theme.cuenta(cifras, "en-linea"), unsafe_allow_html=True)

    d2 = R["dos_bloques"]
    row2 = d2[(d2.vacios == "estricto") & np.isclose(d2.tolerancia, 0.10)].iloc[0]
    n2 = R["dos_bloques_nulos"]
    nulos = {c: R["r6_nulos"].query("control == @c")[f"{qc.R6_DELTA:.2f}"].astype(int).tolist() for c in "AB"}
    nulos["2B"] = n2[n2.vacios == "estricto"]["0.10"].astype(int).tolist()
    reales = {"A": int(pick("A").real), "B": int(pick("B").real), "2B": int(row2.compatibles_reales)}
    resumen = {c: (pick(c).media_azar, pick(c).p_exceso) for c in "AB"} | {"2B": (row2.promedio_azar, row2.valor_p)}
    evaluables = fich_c[fich_c.estado == "evaluable"]
    cercanas = evaluables.sort_values("D").quipu_id.head(3).tolist()
    tot_cat = sum(x[3] for x in qc.R6_CATEGORIAS)
    datos_rec = dict(
        delta=qc.R6_DELTA,
        cuerdas=[dict(n=int(c), v=int(v), hex=viz3d.hex_ascher(col), claro=col == "W")
                 for c, v, col, nivel, _ in qc.HUANUCO if nivel == 1 and 7 <= int(c) <= 21],
        categorias=[dict(nombre=nom.split(" · ")[1], a=a, b=b, sub=h, hex=viz3d.hex_ascher(col), claro=col == "W")
                    for nom, a, b, h, col in qc.R6_CATEGORIAS],
        fichas=[dict(q=r.quipu_id, f=int(r.ficha), D=float(r.D), prov=prov(r.quipu_id)) for r in evaluables.itertuples()],
        embudo=dict(total=len(fich_c), comparables=len(evaluables)),
        nulos=nulos, real=reales,
        tipos=[["A", "Mezcla libre (A)"], ["B", "Por color (B)"], ["2B", "Regla de dos bloques"]],
        cierre={c: f"Con las {fmt(len(nulos[c]))} mezclas, el azar encuentra {dec(m)} en promedio; valor p = {dec(pv, 3)}."
                for c, (m, pv) in resumen.items()},
        cuenta=[list(x) for x in cifras],
        pasos=[
            dict(corto="Quipu", titulo="Un quipu guarda números en nudos", prueba="Pruébalo: toca una cuerda y lee su número.",
                 texto="<p>Los quipus son cuerdas de algodón o de lana con nudos, con las que se llevaban cuentas en los "
                       "Andes. Cada cuerda guarda un número: los nudos de arriba valen más (centenas) y los de abajo, "
                       "menos. El color ayuda a separar temas.</p><p>Estas son 15 cuerdas de la ficha de Huánuco, la "
                       "reconstrucción del registro de 1549.</p>"),
            dict(corto="Huánuco", titulo="La huella de Huánuco: seis grupos", prueba="Pruébalo: toca un grupo para ver sus cuerdas.",
                 texto=f"<p>En 1549, los chupaychos de Huánuco declararon sus servicios al Inca. La reconstrucción del "
                       f"hackatón ordena estas cuerdas en seis grupos de colores alternos, que suman {fmt(tot_cat)}.</p>"
                       "<p>No buscamos las mismas cifras sino las mismas proporciones: la barra de abajo es esa huella.</p>"),
            dict(corto="Búsqueda", titulo=f"Buscamos la huella en {n_piezas} quipus",
                 prueba="Pruébalo: toca un punto para ver qué quipu es.",
                 texto=f"<p>Medimos qué tan lejos queda cada ficha de la huella, de 0 (igual) a 1. Sólo {len(evaluables)} "
                       f"de {len(fich_c)} fichas tienen seis grupos de colores alternos sin vacíos y se pueden comparar.</p>"
                       + (f"<p>Ninguna entra en la zona de Huánuco (distancia hasta {dec(qc.R6_DELTA)}). Las más "
                          f"cercanas, {', '.join(cercanas)}, quedan justo afuera.</p>" if int(main.real) == 0 else
                          f"<p>{int(main.real)} entran en la zona de Huánuco (distancia hasta {dec(qc.R6_DELTA)}).</p>")),
            dict(corto="Azar", titulo="¿Y si fuera casualidad? Mezclemos",
                 prueba="Pruébalo: mezcla una vez, luego todas, y mira dónde queda el orden real.",
                 texto={"A": "<p>Desordenamos las cuerdas dentro de cada ficha (cada cuerda se lleva su valor y su color) "
                             "y repetimos la búsqueda. Si el parecido con Huánuco fuera real, el orden verdadero "
                             "encontraría más piezas que casi todas las mezclas.</p>",
                        "B": "<p>Ahora los colores quedan en su sitio y sólo se mezclan los valores entre cuerdas del "
                             "mismo color: una prueba más exigente.</p>",
                        "2B": "<p>La regla original del hackatón: dos bloques seguidos de 2.000 ±10 %, con el mismo tipo "
                              "de mezcla. Sirve de comparación.</p>"}),
            dict(corto="Resultado", titulo="Qué significa", prueba="",
                 texto=(f"<p>El orden real encuentra {int(main.real)} piezas parecidas a Huánuco; las mezclas, "
                        f"{dec(main.media_azar)} en promedio. "
                        + ("El parecido no supera al azar: las cifras de Huánuco aparecen en el corpus por coincidencia."
                           if main.p_exceso >= 0.05 else "El orden real supera al azar.") + "</p>"
                        f"<p>La prueba sí funciona: reconoce la propia ficha de Huánuco (p = {dec(pos['A'], 3)}) y "
                        f"encuentra copias insertadas el {dec(100 * iny.real, 1)} % de las veces. Con un registro "
                        "aislado, dañado o con otras cifras tiene poco poder.</p>"
                        "<p>El candidato más cercano, QU0225, sale de un análisis exploratorio: míralo en 3D en la "
                        "pestaña «Huánuco y candidatos».</p>")),
        ])
    st.iframe(viz3d.recorrido_html(datos_rec), height="content")

    neg = ("<strong>Resultado negativo.</strong> Con el umbral calibrado, la regla de seis categorías no encuentra en el "
           "corpus más piezas parecidas a Huánuco que el azar. Frente a un registro aislado, dañado o con otras cifras, "
           "la prueba tiene poco poder." if main.p_exceso >= 0.05 else
           "<strong>Resultado positivo</strong> con el umbral calibrado; revisar las piezas una por una.")
    st.markdown(theme.limites([
        neg,
        "<strong>Exploratorio.</strong> Los otros patrones (valores grandes primero, color ligado a la magnitud, patrón "
        "6G) se buscaron después de este resultado.",
        "<strong>Candidato, no confirmación.</strong> QU0225 es la pieza más cercana a una estructura de Huánuco; "
        "falta que la revise un arqueólogo.",
    ]), unsafe_allow_html=True)

    with st.expander("Cómo se midió y qué tan fuerte es la prueba"):
        perfil = ", ".join(str(x[3]) for x in qc.R6_CATEGORIAS[:-1]) + f" y {qc.R6_CATEGORIAS[-1][3]}"
        st.markdown(f"""
1. En cada ficha buscamos 6 tramos de color seguidos que alternen dos colores (A-B-A-B-A-B), sin vacíos.
2. Comparamos sus subtotales con las proporciones de las cuerdas 7–21 de Huánuco ({perfil}) mediante una
   distancia D que va de 0 (iguales) a 1.
3. Una pieza se parece a Huánuco si D ≤ {dec(qc.R6_DELTA)}. Ese umbral se calibró sólo con la ficha de Huánuco,
   antes de mirar el corpus.
4. Repetimos la búsqueda en {fmt(M)} mezclas de las cuerdas dentro de cada ficha y contamos cuántas veces el azar
   iguala o supera al orden real.

**Qué tan fuerte es la prueba**
- **Reconoce a Huánuco.** La ficha QU1001 da D = 0 y p = {dec(pos['A'], 3)} (control A) y {dec(pos['B'], 3)}
  (control B). La regla de dos bloques, en cambio, no la reconoce (p = {dec(p2, 3)}).
- **Encuentra copias insertadas.** Al insertar las cuerdas 7–21 de Huánuco con ±20 % de ruido en 200 fichas reales,
  la detecta en el {dec(100 * iny.real, 1)} % de los casos ({100 * iny_sola:.0f} % si el bloque no se une por color con
  sus vecinas), frente a {100 * iny.media_azar:.0f} % sin inyección.
- **Su límite.** Detecta dos o más copias bien conservadas del tramo local; frente a un registro aislado, dañado o con
  otras cifras tiene poco poder (README, «Alcance del resultado negativo»).""")
    with st.expander("Detalles técnicos"):
        t_conteo, t_delta, t_espec, t_fichas = st.tabs(["Conteos", "Umbral δ", "Especificidad", "Fichas evaluables"])
        with t_conteo:
            for c, nombre in (("A", "Control A"), ("B", "Control B"), ("2B", "Regla de dos bloques")):
                vals = np.asarray(nulos[c])
                st.markdown(f"**{nombre}**: orden real {reales[c]}; mezclas por número de piezas encontradas: "
                            + ", ".join(f"{v} → {int((vals == v).sum())}" for v in range(vals.min(), vals.max() + 1)) + ".")
        with t_delta:
            st.plotly_chart(viz.delta_curve_fig(res6[(res6.control == "A") & (res6.perfil == "Huánuco")], qc.R6_DELTA),
                            width="stretch")
        with t_espec:
            spec = pd.DataFrame([dict(perfil=pf, proporciones=", ".join(str(x) for x in qc.R6_PERFILES[pf]), δ=d,
                                      orden_real=int(r.real), media_mezclas=round(r.media_azar, 2),
                                      valor_p=round(r.p_exceso, 3))
                                 for pf in qc.R6_PERFILES for d in (qc.R6_DELTA, 0.20) for r in [pick("A", pf, d)]])
            st.dataframe(spec, hide_index=True, width="stretch")
            h20, plano = pick("A", d=0.20), pick("A", "plano", 0.20)
            st.markdown(f"""
Con un umbral laxo (δ = 0,20) aparecen {int(h20.real)} piezas frente a {dec(h20.media_azar)} al azar
(p = {dec(h20.p_exceso, 3)}): el orden real sí tiene estructura (tramos de color alternos con subtotales parecidos).
Pero no es propia de Huánuco: el perfil plano (seis partes iguales) la capta mejor ({int(plano.real)} frente a
{dec(plano.media_azar)}). Es una regularidad del corpus, no una firma de Huánuco.""")
        with t_fichas:
            for c in "AB":
                evr = ctl[(ctl.prueba == "fichas evaluables") & (ctl.control == c)].iloc[0]
                st.markdown(f"Control {c}: {int(evr.real)} fichas evaluables en el orden real frente a "
                            f"{dec(evr.media_azar, 1)} en las mezclas (IC 95 %: {evr.ic95_inf:.0f}–{evr.ic95_sup:.0f}).")
            st.dataframe(fich_c.estado.value_counts().reindex(qc.R6_ESTADOS).rename("fichas")
                         .rename_axis("estado en el orden real"), width="stretch")
    with st.expander("Otros patrones (exploratorios)"):
        st.markdown("""
- Se buscaron después del resultado negativo y se confirmaron en una mitad del corpus que no se usó para buscarlos:
  valores grandes primero, y el color y el grupo ligados a la magnitud. Son compatibles con el género del modelo,
  pero no exclusivos de Huánuco.
- El patrón «6G» (cuerdas 7–12 de Huánuco) deja tres candidatos; QU0225 es el más cercano. Se ve en la pestaña
  **Huánuco y candidatos**.
- Cifras y planes de cada análisis: README, «Otros patrones».""")

# ---------------------------------------------------------------- Huánuco y candidatos
CAND_6G = {"QU0225": (32, 37), "QU0158": (39, 44), "QU0007": (105, 110)}  # cuerdas del README (patrón 6G)
with tab_hc:
    fichas = get_fichas()
    fh = fichas[("QU1001", 1)]
    top = fich_c[np.isfinite(fich_c.D)].sort_values("D").head(6)
    rk2 = get_ranking(2000.0, 0.10, "completo", False, "cero")
    top2 = rk2[rk2.quipu_id != "QU1001"].head(3).set_index("quipu_id")
    dD = dict(zip(zip(top.quipu_id, top.ficha), top.D))
    TIPOS = {"Patrón 6G (exploratorio)": ("6G", "Las cuerdas 7–12 de Huánuco: cuatro cuerdas de un color que repiten un "
                                                "par de valores (a b a b) y dos de otro color (c d)."),
             "Seis categorías": ("R6", f"Las 6 fichas más cercanas al perfil de las cuerdas 7–21 de Huánuco; el umbral "
                                       f"calibrado es D ≤ {dec(qc.R6_DELTA)}."),
             "Dos bloques de 2.000": ("2B", "La regla original del hackatón: dos bloques seguidos que sumen 2.000 ±10 %.")}
    opciones = {"6G": [(q, 1) for q in CAND_6G], "R6": [(q, int(fi)) for q, fi in zip(top.quipu_id, top.ficha)],
                "2B": [(q, int(top2.ficha[q])) for q in top2.index]}
    etiquetas = {"6G": lambda q, fi: f"{q} ({prov(q)}), cuerdas {CAND_6G[q][0]}–{CAND_6G[q][1]}",
                 "R6": lambda q, fi: f"{q} ({prov(q)}), ficha {fi}: D = {dec(dD[(q, fi)], 3)}",
                 "2B": lambda q, fi: f"{q} ({prov(q)}): bloques de {fmt(top2.bloque_1[q])} y {fmt(top2.bloque_2[q])}"}

    tipo_l = st.segmented_control("Tipo de parecido", list(TIPOS), default=list(TIPOS)[0]) or list(TIPOS)[0]
    tipo, explica = TIPOS[tipo_l]
    sel, vista = st.columns([3, 1], vertical_alignment="bottom")
    q, fi = sel.selectbox("Candidato", opciones[tipo], format_func=lambda o: etiquetas[tipo](*o), help=explica)
    plana = vista.toggle("Vista plana (2D)", False, help="El mismo dibujo en dos dimensiones, sin 3D.")
    st.caption(explica)
    fc = fichas[(q, fi)]
    if tipo == "R6":
        _, cat_h, _ = qc.r6_view(fh)
        qa_c, cat_c, D_c = qc.r6_view(fc)
        nombres = [x[0].split(" · ")[1] for x in qc.R6_CATEGORIAS]
        rangos_h, rangos_c = [list(range(a, b)) for a, b in cat_h], [list(range(a, b)) for a, b in cat_c]
        marcas_h = [(r[0], r[-1], str(m + 1)) for m, r in enumerate(rangos_h)]
        marcas_c = [(r[0], r[-1], str(m + 1)) for m, r in enumerate(rangos_c)]
        h_vals = [x[3] for x in qc.R6_CATEGORIAS]
        c_vals = [float(np.nansum(fc.values[r])) for r in rangos_c]
        que = "las seis categorías"
    elif tipo == "6G":
        a6, b6 = CAND_6G[q]
        pc, ph = [i for i, o in enumerate(fc.orders) if a6 <= o <= b6], [i for i, o in enumerate(fh.orders) if 7 <= o <= 12]
        rangos_h, rangos_c = [[i] for i in ph], [[i] for i in pc]
        marcas_h = [(i, i, "ababcd"[m]) for m, i in enumerate(ph)]
        marcas_c = [(i, i, "ababcd"[m]) for m, i in enumerate(pc)]
        nombres = [f"{'ababcd'[m]}: cuerda {fh.orders[i]:.0f} y {fc.orders[j]:.0f}" for m, (i, j) in enumerate(zip(ph, pc))]
        h_vals, c_vals = [float(fh.values[i]) for i in ph], [float(fc.values[i]) for i in pc]
        que = f"las cuerdas 7–12 de Huánuco y {a6}–{b6} de {q}"
    else:
        r2 = top2.loc[q]
        qa2 = get_arrays(False)[(q, fi)]
        fin = lambda g: qa2.group_starts[g] if g < qa2.n_groups else len(qa2.values)
        i, j, k = int(r2.g_ini), int(r2.g_corte), int(r2.g_fin)
        bloques = [set(qa2.cord_ids[qa2.group_starts[i]:fin(j)]), set(qa2.cord_ids[qa2.group_starts[j]:fin(k)])]
        modelo = [{"huanuco:cord:" + s for s in qc.HUANUCO_ESTATAL}, {"huanuco:cord:" + s for s in qc.HUANUCO_LOCAL}]
        rangos_h = [posiciones(fh, ids) for ids in modelo]
        rangos_c = [posiciones(fc, ids) for ids in bloques]
        nombres = ["estatal / bloque 1", "local / bloque 2"]
        h_vals = [float(np.nansum(fh.values[r])) for r in rangos_h]
        c_vals = [float(np.nansum(fc.values[r])) for r in rangos_c]
        marcas_h = sum((viz3d.tramos(r, f"{n} = {fmt(v)}") for r, n, v in zip(rangos_h, ("estatal", "local"), h_vals)), [])
        marcas_c = sum((viz3d.tramos(r, f"bloque {m + 1} = {fmt(v)}") for m, (r, v) in enumerate(zip(rangos_c, c_vals))), [])
        que = "los tramos estatal y local de Huánuco y los dos bloques del candidato"

    vit, cta = st.columns([7, 5], gap="large")
    with vit:
        if plana:
            for f_, rangos, ttl in ((fh, rangos_h, "QU1001, Huánuco (modelo)"), (fc, rangos_c, f"{q}, ficha {fi}")):
                qa_f, _, _ = qc.r6_view(f_)
                st.plotly_chart(viz.draw_quipu(qa_f, cords, title=ttl, categories=[(r[0], r[-1] + 1) for r in rangos]
                                               if tipo != "2B" else None), width="stretch")
        else:
            on_h = {fh.cord_ids[i] for r in rangos_h for i in r}
            on_c = {fc.cord_ids[i] for r in rangos_c for i in r}
            viz3d.mostrar(st, [viz3d.fila(cords, "QU1001", 1, on=on_h, marcas=marcas_h),
                               viz3d.fila(cords, q, fi, on=on_c, marcas=marcas_c)], "vitrina",
                          f"Arriba, la ficha de Huánuco QU1001; abajo, {q}. En color, {que}; el resto en gris.", alto=700)
        museo = meta.museum.get(q)
        st.caption(f"Arriba, QU1001 (Huánuco, reconstrucción del modelo). Abajo, {q} ({prov(q)})"
                   + (f", {museo}." if pd.notna(museo) else "."))
    with cta:
        th, tc = sum(h_vals), sum(c_vals)
        filas_t = "".join(f"<tr><td>{n}</td><td class='n'>{fmt(h)}</td><td class='n'>{dec(100 * h / th, 1)}&nbsp;%</td>"
                          f"<td class='n'>{fmt(v)}</td><td class='n'>{dec(100 * v / tc, 1) if tc else '—'}&nbsp;%</td></tr>"
                          for n, h, v in zip(nombres, h_vals, c_vals))
        st.markdown(f"<table class='cuenta-tabla'><thead><tr><th></th><th class='n'>Huánuco</th><th></th><th class='n'>{q}</th>"
                    f"<th></th></tr></thead><tbody>{filas_t}</tbody></table>", unsafe_allow_html=True)
        if tipo == "R6":
            st.markdown(theme.cuenta([(dec(D_c, 3), f"distancia D al perfil de Huánuco; el umbral calibrado es "
                                                    f"δ = {dec(qc.R6_DELTA)}", None)]), unsafe_allow_html=True)
            veredicto = ("No llega al umbral: es de las más parecidas del corpus, pero no lo bastante."
                         if D_c > qc.R6_DELTA else "Está dentro del umbral.")
        elif tipo == "6G":
            veredicto = ("Repite un par de valores en un color y luego, en otro color, cambia de escala, como las cuerdas "
                         "7–12 de Huánuco. La distancia D6 de cada candidato está en el README (patrón 6G).")
        else:
            veredicto = (f"La regla de dos bloques no supera al azar en el corpus ni reconoce a la propia ficha de "
                         f"Huánuco (p = {dec(p2, 3)}). Detalle en la pestaña Método.")
        if tc:
            st.plotly_chart(viz.proporciones_fig(nombres, [100 * h / th for h in h_vals], [100 * v / tc for v in c_vals], q),
                            width="stretch", config={"displayModeBar": False})
        st.markdown(theme.limites([veredicto, "<strong>Candidato para que lo revise un arqueólogo, no una "
                                              "confirmación.</strong>"]), unsafe_allow_html=True)
    if tipo == "R6":
        with st.expander("Tabla completa de las seis categorías"):
            tabla = pd.DataFrame([{"categoría": nom, "Huánuco: cuerdas": f"{a}–{b}" if a != b else str(a),
                                   "Huánuco: color": col, "Huánuco: subtotal": h, "Huánuco: %": round(100 * h / th, 1),
                                   "candidato: cuerdas": f"{fc.orders[r[0]]:.0f}–{fc.orders[r[-1]]:.0f}" if len(r) > 1
                                   else f"{fc.orders[r[0]]:.0f}",
                                   "candidato: color": fc.colors[r[0]], "candidato: subtotal": v,
                                   "candidato: %": round(100 * v / tc, 1),
                                   "|diferencia| (puntos)": round(abs(100 * v / tc - 100 * h / th), 1)}
                                  for (nom, a, b, h, col), r, v in zip(qc.R6_CATEGORIAS, rangos_c, c_vals)])
            st.dataframe(tabla, hide_index=True, width="stretch",
                         column_config={"candidato: subtotal": st.column_config.NumberColumn(format="%.0f")})
            st.caption("D = ½ · Σ |% candidato − % Huánuco|. La regla sólo exige que alternen dos colores, no que sean "
                       "los mismos de Huánuco (AB y W).")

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
               f"|bloque 2 − {fmt(target)}|. Los ajustes de la barra lateral recalculan la tabla al instante.")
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
   y sus series de color, no sólo los dos totales: eso hace la regla de seis categorías de la pestaña «Resultado».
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

# ---------------------------------------------------------------- taller
with tab_t:
    modo_t = st.segmented_control("Qué quieres hacer", ["Construir mi quipu", "Leer un quipu"],
                                  default="Construir mi quipu") or "Construir mi quipu"
    if modo_t == "Construir mi quipu":
        PLANTILLAS = {
            "Una fecha": [("Día", 29, "Blanco (algodón)"), ("Mes", 11, "Amarillo"), ("Año", 2026, "Rojo (cochinilla)")],
            "Mi edad y mi familia": [("Mi edad", 27, "Marrón claro (alpaca)"), ("Personas en casa", 5, "Azul índigo"),
                                     ("Hermanos", 2, "Rojo (cochinilla)")],
            "Como en Huánuco: servicios": [("Cultivar", 800, "Blanco (algodón)"), ("Construir", 700, "Marrón oscuro"),
                                           ("Tejer", 500, "Marrón claro (alpaca)")],
            "Empiezo de cero": [("Cuerda 1", 1, "Blanco (algodón)")],
        }
        izq, der = st.columns([5, 7], gap="large")
        with izq:
            plantilla = st.selectbox("Idea de partida (luego puedes cambiar todo)", list(PLANTILLAS))
            if st.session_state.get("_plantilla") != plantilla:
                st.session_state._plantilla = plantilla
                st.session_state.cuerdas = [dict(etiqueta=e, valor=v, color=c) for e, v, c in PLANTILLAS[plantilla]]
            cuerdas = st.session_state.cuerdas
            st.caption("Cada cuerda guarda un número de 0 a 9.999; el color dice de qué trata.")
            for i, c in enumerate(cuerdas):
                a, b, d, e = st.columns([3, 2, 3, 2], vertical_alignment="bottom")
                vis = "visible" if i == 0 else "collapsed"
                c["etiqueta"] = a.text_input("Qué registra", c["etiqueta"], key=f"et{i}{plantilla}", max_chars=18,
                                             label_visibility=vis)
                c["valor"] = int(b.number_input("Número", 0, 9999, int(c["valor"]), key=f"va{i}{plantilla}",
                                                label_visibility=vis))
                c["color"] = d.selectbox("Color", list(taller.COLORES), list(taller.COLORES).index(c["color"]),
                                         key=f"co{i}{plantilla}", label_visibility=vis)
                if e.button("Quitar", key=f"del{i}{plantilla}", help="Quitar esta cuerda", disabled=len(cuerdas) == 1):
                    cuerdas.pop(i)
                    st.rerun()
            if st.button("Añadir cuerda", disabled=len(cuerdas) >= 8):
                cuerdas.append(dict(etiqueta=f"Cuerda {len(cuerdas) + 1}", valor=1, color="Blanco (algodón)"))
                st.rerun()
            total_on = st.toggle("Añadir una cuerda de total", True,
                                 help="Los contadores inca registraban sumas en cuerdas aparte.")
            tot = sum(c["valor"] for c in cuerdas)
            if total_on and tot > 9999:
                st.warning("El total pasa de 9.999 y no cabe en una cuerda de este taller: no la dibujo.")
            nombre = st.text_input("Nombre de tu quipu", "Mi quipu")
        dib = [dict(etiqueta=c["etiqueta"], valor=c["valor"], color=taller.COLORES[c["color"]]) for c in cuerdas]
        if total_on and tot <= 9999:
            dib.append(dict(etiqueta="Total", valor=tot, color="W", total=True))
        fila_t = viz3d.fila_taller(dib) | {"id": nombre}
        resumen = f"Tu quipu «{nombre}» con {len(dib)} cuerdas: " + "; ".join(f"{c['etiqueta']} = {c['valor']}" for c in dib)
        with der:
            viz3d.mostrar(st, [fila_t], "taller", resumen, alto=880)
        with st.expander("Cómo se convierte cada cifra en nudos"):
            st.markdown("Las cifras se leen de arriba (junto a la cuerda principal) hacia abajo: millares, centenas, "
                        "decenas y unidades.\n"
                        "- **Nudos simples**: en millares, centenas y decenas, tantos nudos como la cifra.\n"
                        "- **Nudo largo**: sólo en las unidades, con tantas vueltas como la cifra (2 a 9).\n"
                        "- **Nudo en ocho**: el 1 de las unidades. El cero es un espacio sin nudos.")
            for c in dib:
                st.markdown(f"- **{c['etiqueta']} = {c['valor']:,}**".replace(",", ".") + f": {taller.explicar(c['valor'])}")
        with st.expander("Vista plana y descargas"):
            fig_t = taller.dibujar(dib, nombre)
            st.plotly_chart(fig_t, width="stretch")
            d1, d2 = st.columns(2)
            d1.download_button("Descargar mi quipu en 3D (página HTML)", viz3d.html([fila_t], "taller", resumen),
                               file_name="mi_quipu.html", mime="text/html")
            d2.download_button("Descargar los datos (mismo formato que el corpus)",
                               taller.tabla(dib).to_csv(index=False).encode("utf-8-sig"),
                               file_name="mi_quipu.csv", mime="text/csv")

    else:
        st.markdown("Mira los nudos de arriba hacia abajo (millares, centenas, decenas y unidades) y escribe el "
                    "número de cada cuerda.")
        a_, b_ = st.columns([3, 1], vertical_alignment="bottom")
        nivel = a_.radio("Dificultad", ["Fácil (hasta 99)", "Medio (hasta 999)", "Difícil (hasta 9.999)"], horizontal=True)
        tope = {"F": 99, "M": 999, "D": 9999}[nivel[0]]
        if st.session_state.get("_nivel") != nivel or "reto" not in st.session_state:
            st.session_state._nivel = nivel
            st.session_state.reto = None
        if b_.button("Otro quipu") or st.session_state.reto is None:
            rng = np.random.default_rng()
            st.session_state.reto = [int(v) for v in rng.integers(1, tope + 1, 3)]
            st.session_state.reto_id = int(rng.integers(1e9))
        reto = st.session_state.reto
        cols_r = ["RM", "AB", "PB"]
        dib = [dict(etiqueta=f"Cuerda {chr(65 + i)}", valor=v, color=cols_r[i]) for i, v in enumerate(reto)]
        izq, der = st.columns([7, 5], gap="large")
        with izq:
            viz3d.mostrar(st, [viz3d.fila_taller(dib)], "reto", "Tres cuerdas con nudos: A, B y C. Lee el número de "
                                                                  "cada una.", alto=760)
        with der:
            with st.form(f"reto{st.session_state.reto_id}"):
                resp = [st.number_input(f"Cuerda {chr(65 + i)}", 0, 9999, 0, key=f"r{i}{st.session_state.reto_id}")
                        for i in range(3)]
                ok = st.form_submit_button("Comprobar")
            if ok:
                aciertos = sum(int(a == b) for a, b in zip(resp, reto))
                if aciertos == 3:
                    st.success("3 de 3. Ya lees quipus como un khipukamayuq.")
                else:
                    st.warning(f"{aciertos} de 3. Revisa la explicación y vuelve a intentarlo, o pide otro quipu.")
                for i, (a, b) in enumerate(zip(resp, reto)):
                    st.markdown(f"{'Correcto' if a == b else 'Incorrecto'}: **Cuerda {chr(65 + i)} = {b:,}**".replace(",", ".")
                                + f" (escribiste {a:,})".replace(",", ".") + f". {taller.explicar(b)}")
