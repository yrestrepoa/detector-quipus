"""viz.py — Dibujos con Plotly y SVG (los usa la app y el notebook)."""
from __future__ import annotations

from html import escape

import numpy as np
import pandas as pd
import plotly.graph_objects as go

import quipu_core as qc

B1 = "rgba(31,59,92,0.12)"     # bloque 1 (añil)
B2 = "rgba(158,42,58,0.11)"    # bloque 2 (cochinilla)
B1_LINE, B2_LINE = "#1F3B5C", "#9E2A3A"
MAIN = "#8a6a48"               # cuerda principal
FONT = dict(family="Archivo, sans-serif", color="#24201C", size=13)
BAR = "#8A8172"     # las mezclas (vellón)
REAL = "#9E2A3A"    # el orden real (cochinilla)
SURF = "#F4F4F0"
GRID = "#DEDCD4"
HUANUCO = "#1F3B5C"


def _seg_traces(segs: dict, width: float):
    out = []
    for col, xy in segs.items():
        xs, ys = [], []
        for (x0, y0, x1, y1) in xy:
            xs += [x0, x1, None]
            ys += [y0, y1, None]
        out.append(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color=col, width=width),
                              hoverinfo="skip", showlegend=False))
    return out


def _add_cord(segs, x0, y0, x1, y1, tokens, nseg=6):
    cols = [qc.rgb(t) for t in tokens] or ["rgb(170,170,170)"]
    for s in range(nseg):
        a, b = s / nseg, (s + 1) / nseg
        segs.setdefault(cols[s % len(cols)], []).append(
            (x0 + (x1 - x0) * a, y0 + (y1 - y0) * a, x0 + (x1 - x0) * b, y0 + (y1 - y0) * b))


def _length(v):
    return 5.0 if (v is None or np.isnan(v)) else 5.0 + 1.6 * np.log10(1 + v)


def draw_quipu(qa: qc.QuipuArrays, cords: pd.DataFrame, blocks=None, title="",
               model_sets=None, show_values=None, categories=None) -> go.Figure:
    """Dibuja la cuerda principal, las colgantes (colores Ascher reales, en
    franjas) y las subsidiarias. blocks = (i, j, k) en índices de grupo.
    model_sets = (lista_cord_ids_bloque1, lista_cord_ids_bloque2) para la ficha
    de Huánuco, donde los bloques del modelo no son contiguos.
    categories = [(a, b), ...] posiciones de las 6 categorías de una ventana R6:
    se sombrean y las cuerdas fuera de la ventana se dibujan en gris."""
    info = cords.set_index("cord_id")
    kids = cords[cords.okr_level >= 2].sort_values("recorded_order").groupby("parent_cord_id")
    kids = {p: d for p, d in kids}
    n = len(qa.cord_ids)
    inside = np.zeros(n, bool) if categories else np.ones(n, bool)
    for a, b in categories or []:
        inside[a:b] = True
    gidx = np.searchsorted(qa.group_starts, np.arange(n), side="right") - 1
    xs = np.arange(n) + gidx * 0.9  # un espacio entre grupos
    segs, sub_segs = {}, {}
    hx, hy, ht, lens = [], [], [], []
    missing_x, missing_y = [], []
    for p_i, cid in enumerate(qa.cord_ids):
        r = info.loc[cid]
        v = qa.values[p_i]
        L = _length(v)
        lens.append(L)
        _add_cord(segs, xs[p_i], 0, xs[p_i], -L, qc.color_tokens(r.color_pattern) if inside[p_i] else [])
        nsub = 0

        def branch(parent, x0, y0, depth):
            nonlocal nsub
            if parent not in kids:
                return
            for m, (_, s) in enumerate(kids[parent].iterrows()):
                ya = y0 - 0.9 - 0.9 * m
                if ya < y0 - (L if depth == 1 else 3):
                    break
                x1, y1 = x0 + 0.42 / depth, ya - 2.6 / depth
                _add_cord(sub_segs, x0, ya, x1, y1, qc.color_tokens(s.color_pattern) if inside[p_i] else [], nseg=3)
                nsub += 1
                hx.append(x1); hy.append(y1)
                sv = "sin dato" if np.isnan(s.total_value) else f"{s.total_value:,.0f}".replace(",", ".")
                ht.append(f"<b>Subsidiaria</b> (nivel {s.okr_level})<br>valor: {sv}<br>color: {s.color_pattern}")
                branch(s.cord_id, x1, y1, depth + 1)

        branch(cid, xs[p_i], 0, 1)
        vtxt = "sin dato (vacío ≠ 0)" if np.isnan(v) else f"{v:,.0f}".replace(",", ".")
        if np.isnan(v):
            missing_x.append(xs[p_i]); missing_y.append(-L - 0.8)
        hx.append(xs[p_i]); hy.append(-L)
        ht.append(f"<b>Colgante {p_i + 1}</b> · grupo {gidx[p_i] + 1}<br>valor: {vtxt}<br>"
                  f"color: {r.color_pattern} ({', '.join(qc.color_name(t) for t in qc.color_tokens(r.color_pattern)) or '—'})"
                  f"<br>subsidiarias: {nsub}<br><span style='font-size:10px'>{cid}</span>")
    maxL = max(lens) + 3.5
    fig = go.Figure()
    # bloques
    def rect(x0, x1, fill, line, label, y=2.4, size=14):
        fig.add_shape(type="rect", x0=x0 - 0.45, x1=x1 + 0.45, y0=-maxL, y1=1.6,
                      fillcolor=fill, line=dict(color=line, width=1.5, dash="dot"), layer="below")
        fig.add_annotation(x=(x0 + x1) / 2, y=y, text=label, showarrow=False,
                           font=dict(color=line, size=size))
    if blocks is not None and not np.isnan(blocks[0]):
        i, j, k = (int(b) for b in blocks)
        end = lambda g: (qa.group_starts[g] if g < qa.n_groups else n)
        for (ga, gb, fill, line, name) in ((i, j, B1, B1_LINE, "Bloque 1"), (j, k, B2, B2_LINE, "Bloque 2")):
            a, b = qa.group_starts[ga], end(gb) - 1
            tot = np.nansum(qa.values[a:b + 1])
            rect(xs[a], xs[b], fill, line, f"<b>{name}</b> = {tot:,.0f}".replace(",", "."))
    if model_sets is not None:
        for ids, fill, line, name in ((model_sets[0], B1, B1_LINE, "Estatal"), (model_sets[1], B2, B2_LINE, "Local")):
            pos = [list(qa.cord_ids).index(c) for c in ids]
            tot = np.nansum(qa.values[pos])
            runs, start = [], pos[0]
            for a, b in zip(pos, pos[1:] + [None]):
                if b != a + 1:
                    runs.append((start, a)); start = b
            for m, (a, b) in enumerate(runs):
                rect(xs[a], xs[b], fill, line, f"<b>{name}</b> = {tot:,.0f}".replace(",", ".") if m == 0 else "+")
    for m, (a, b) in enumerate(categories or []):
        fill, line = (B1, B1_LINE) if m % 2 == 0 else (B2, B2_LINE)
        rect(xs[a], xs[b - 1], fill, line, f"<b>{m + 1}</b> {np.nansum(qa.values[a:b]):,.0f}".replace(",", "."),
             y=2.5 if m % 2 == 0 else 2.0, size=12)
    if categories:
        for name, color, symbol in (("coincide", B2_LINE, "square"), ("fuera de la ventana", "rgb(170,170,170)", "line-ns-open"),
                                    ("sin dato (∅)", REAL, "circle-open")):
            fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", name=name,
                                     marker=dict(symbol=symbol, size=11, color=color, line=dict(color=color, width=2))))
    fig.add_trace(go.Scatter(x=[xs[0] - 1.5, xs[-1] + 1.5], y=[0, 0], mode="lines",
                             line=dict(color=MAIN, width=9), hoverinfo="skip", showlegend=False))
    w = 4 if n < 120 else 2.5
    # contorno gris fino para que las cuerdas blancas se vean sobre el fondo claro
    outline = lambda d: {"rgba(90,90,90,0.55)": [s for v in d.values() for s in v]}
    for t in (_seg_traces(outline(sub_segs), 3.4) + _seg_traces(sub_segs, 2.2)
              + _seg_traces(outline(segs), w + 1.6) + _seg_traces(segs, w)):
        fig.add_trace(t)
    fig.add_trace(go.Scatter(x=hx, y=hy, mode="markers", marker=dict(size=7, color="rgba(0,0,0,0)"),
                             hovertext=ht, hoverinfo="text", showlegend=False))
    if missing_x:
        fig.add_trace(go.Scatter(x=missing_x, y=missing_y, mode="text", text=["∅"] * len(missing_x),
                                 textfont=dict(color=REAL, size=13), hoverinfo="skip", showlegend=False))
    if show_values is None:
        show_values = n <= 70
    if show_values:
        fig.add_trace(go.Scatter(x=xs, y=[-l - 0.9 for l in lens], mode="text",
                                 text=["" if np.isnan(v) else f"{v:.0f}" for v in qa.values],
                                 textfont=dict(size=10, color="#57514A"), hoverinfo="skip", showlegend=False))
    fig.update_layout(title=title, height=470, margin=dict(l=10, r=10, t=50, b=10),
                      plot_bgcolor="#E3E2DA", paper_bgcolor="rgba(0,0,0,0)", font=FONT,
                      xaxis=dict(visible=False), yaxis=dict(visible=False, range=[-maxL - 1, 3.2]),
                      hoverlabel=dict(bgcolor="white"), showlegend=bool(categories),
                      legend=dict(orientation="h", x=0, y=0, yanchor="top"))
    if categories:
        lo, hi = max(0, categories[0][0] - 8), min(n - 1, categories[-1][1] + 7)
        fig.update_xaxes(range=[xs[lo] - 1.5, xs[hi] + 1.5])
    return fig


def perm_histogram(perm: np.ndarray, real: float, p: float, title="") -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Histogram(x=perm, nbinsx=40, marker_color=BAR, name="Mezclas al azar"))
    fig.add_vline(x=real, line=dict(color=REAL, width=3),
                  annotation=dict(text=f"<b>Orden real</b><br>error {real:,.0f}".replace(",", "."),
                                  font=dict(color=REAL)))
    fig.update_layout(title=title or f"Valor p = {p:.3f}", height=360, bargap=0.05,
                      xaxis_title="Error del mejor corte (menor = más parecido a 2.000 | 2.000)",
                      yaxis_title="Nº de mezclas", margin=dict(l=10, r=10, t=50, b=10),
                      plot_bgcolor=SURF, paper_bgcolor="rgba(0,0,0,0)", font=FONT, showlegend=False)
    return estilo(fig)


def global_hist(null_col: np.ndarray, real: int, tol: float, p: float, title=None,
                xlabel="Quipus compatibles") -> go.Figure:
    lo, hi = int(null_col.min()), int(max(null_col.max(), real))
    fig = go.Figure(go.Histogram(x=null_col, xbins=dict(start=lo - 0.5, end=hi + 0.5, size=1),
                                 marker_color=BAR))
    fig.add_vline(x=real, line=dict(color=REAL, width=3),
                  annotation=dict(text=f"<b>Real: {real}</b>", font=dict(color=REAL)))
    fig.update_layout(title=title or f"±{tol:.0%} · valor p = {p:.2f}", height=280, margin=dict(l=10, r=10, t=45, b=10),
                      xaxis_title=xlabel, yaxis_title="Mezclas", plot_bgcolor=SURF, paper_bgcolor="rgba(0,0,0,0)", font=FONT, showlegend=False)
    return estilo(fig)


def target_curve_fig(df: pd.DataFrame, target: float) -> go.Figure:
    fig = go.Figure(go.Scatter(x=df.objetivo, y=df.compatibles, mode="lines", line=dict(color="#2e3f6e", width=2.5)))
    fig.add_vline(x=target, line=dict(color=REAL, dash="dash"),
                  annotation=dict(text=f"objetivo {target:,.0f}".replace(",", "."), font=dict(color=REAL)))
    fig.update_layout(height=320, margin=dict(l=10, r=10, t=30, b=10), plot_bgcolor=SURF, paper_bgcolor="rgba(0,0,0,0)", font=FONT,
                      xaxis_title="Objetivo por bloque", yaxis_title="Quipus compatibles")
    return estilo(fig)


def delta_curve_fig(df: pd.DataFrame, delta: float) -> go.Figure:
    """Piezas con D ≤ δ en el orden real frente a las mezclas (media e IC 95 %)."""
    x = list(df.delta)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=x + x[::-1], y=list(df.ic95_sup) + list(df.ic95_inf)[::-1], fill="toself",
                             fillcolor="rgba(138,129,114,0.25)", line=dict(width=0), hoverinfo="skip",
                             name="Mezclas (IC 95 %)"))
    fig.add_trace(go.Scatter(x=x, y=df.media_azar, mode="lines", line=dict(color=BAR, width=2), name="Mezclas (media)"))
    fig.add_trace(go.Scatter(x=x, y=df.real, mode="lines+markers", line=dict(color=REAL, width=2.5), name="Orden real"))
    fig.add_vline(x=delta, line=dict(color=B1_LINE, dash="dash"),
                  annotation=dict(text=f"δ calibrado = {delta:.2f}".replace(".", ","), font=dict(color=B1_LINE)))
    fig.update_layout(height=320, margin=dict(l=10, r=10, t=40, b=10), plot_bgcolor=SURF,
                      paper_bgcolor="rgba(0,0,0,0)", font=FONT, xaxis_title="δ (distancia máxima al perfil)",
                      yaxis_title="Piezas con D ≤ δ", legend=dict(orientation="h", y=1.15))
    return estilo(fig)


HOLLIN, TINTA2 = "#24201C", "#57514A"


def estilo(fig: go.Figure) -> go.Figure:
    """Ejes y rejilla en líneas finas sólidas, un tono sobre el fondo."""
    fig.update_xaxes(gridcolor=GRID, zerolinecolor=GRID, linecolor=GRID)
    fig.update_yaxes(gridcolor=GRID, zerolinecolor=GRID, linecolor=GRID)
    return fig


def _svg_colgante(cols, counts, real, M, por_fila, d, r, clase, unidad):
    ancho_col = por_fila * d
    sep = max(26, 4 * d)
    izq, y_cuerda, y_lab, y0 = 6, 30, 52, 64
    filas = [int(np.ceil(c / por_fila)) for c in counts]
    H = y0 + max(max(filas), 1) * d + 26
    W = 2 * izq + len(cols) * ancho_col + (len(cols) - 1) * sep
    nom = lambda v: f"{v} {unidad[0] if v == 1 else unidad[1]}"
    resumen = "; ".join(f"{nom(v)}: {c} de {M} mezclas" for v, c in zip(cols, counts))
    out = [f'<svg class="{clase}" viewBox="0 0 {W} {H}" role="img" aria-label="Orden real: {escape(nom(real))}. '
           f'Mezclas al azar: {escape(resumen)}." font-family="Archivo, sans-serif">',
           f'<line x1="{izq}" y1="{y_cuerda}" x2="{W - izq}" y2="{y_cuerda}" stroke="{HOLLIN}" stroke-width="5" '
           'stroke-linecap="round"/>']
    for j, (v, c, nf) in enumerate(zip(cols, counts, filas)):
        x0 = izq + j * (ancho_col + sep)
        g = [f'<g><title>{escape(nom(v))}: {c} de {M} mezclas</title>',
             f'<rect x="{x0 - 3}" y="{y_cuerda}" width="{ancho_col + 6}" height="{H - y_cuerda}" fill="transparent"/>',
             f'<text x="{x0}" y="{y_lab}" font-size="15" fill="{TINTA2}">{escape(nom(v))}</text>']
        for t in range(min(por_fila, c)):
            k = (c - t + por_fila - 1) // por_fila
            xt = x0 + t * d + d / 2
            g.append(f'<line x1="{xt:.1f}" y1="{y_cuerda + 3}" x2="{xt:.1f}" y2="{y0 + (k - 0.5) * d:.1f}" '
                     f'stroke="{BAR}" stroke-width="0.7" stroke-opacity="0.55"/>')
        g += [f'<circle cx="{x0 + (i % por_fila) * d + d / 2:.1f}" cy="{y0 + (i // por_fila) * d + d / 2:.1f}" '
              f'r="{r}" fill="{BAR}"/>' for i in range(c)]
        g.append(f'<text x="{x0}" y="{y0 + nf * d + 17}" font-size="15" font-weight="600" fill="{HOLLIN}">{c}</text>')
        if v == real:
            g.append(f'<circle cx="{x0 + 4}" cy="{y_cuerda}" r="6.5" fill="{REAL}" stroke="{SURF}" stroke-width="2"/>')
            g.append(f'<text x="{x0 + 15}" y="{y_cuerda - 10}" font-size="15" font-weight="600" fill="{HOLLIN}">'
                     f'orden real: {escape(nom(v))}</text>')
        out.append("".join(g) + "</g>")
    return "".join(out) + "</svg>"


def khipu_hist(null: np.ndarray, real: int, unidad=("pieza", "piezas")) -> str:
    """Histograma colgante: de una cuerda principal cuelga una colgante por cada
    resultado posible; cada nudo es una mezcla. El orden real se marca sobre la
    cuerda principal. Devuelve HTML con una versión ancha y otra angosta (móvil)."""
    null = np.asarray(null).astype(int)
    cols = list(range(min(null.min(), real), max(null.max(), real) + 1))
    counts = [int((null == v).sum()) for v in cols]
    M = len(null)
    return ('<div class="kh">' + _svg_colgante(cols, counts, real, M, 20, 8, 2.7, "ancho", unidad)
            + _svg_colgante(cols, counts, real, M, 15, 5, 1.8, "angosto", unidad) + "</div>")


def proporciones_fig(nombres, h, p, nombre_c="candidato") -> go.Figure:
    """Proporción (%) de cada tramo en Huánuco y en el candidato; la línea entre
    los dos puntos es la diferencia que suma la distancia D."""
    y = list(range(len(nombres)))[::-1]
    fig = go.Figure()
    for yi, a, b in zip(y, h, p):
        fig.add_shape(type="line", x0=a, x1=b, y0=yi, y1=yi, line=dict(color=TINTA2, width=2), opacity=0.45)
    for vals, nom, col in ((h, "Huánuco", HUANUCO), (p, nombre_c, REAL)):
        fig.add_trace(go.Scatter(x=vals, y=y, mode="markers", name=nom, text=nombres,
                                 marker=dict(size=12, color=col, line=dict(color=SURF, width=2)),
                                 hovertemplate="%{text}: %{x:.1f} %<extra>" + nom + "</extra>"))
    top = max(max(h), max(p))
    fig.update_layout(height=70 + 38 * len(nombres), margin=dict(l=10, r=10, t=36, b=10), font=FONT,
                      plot_bgcolor=SURF, paper_bgcolor="rgba(0,0,0,0)",
                      legend=dict(orientation="h", x=0, y=1.02, yanchor="bottom"),
                      xaxis=dict(range=[0, top * 1.12 + 2], ticksuffix=" %", title=None),
                      yaxis=dict(tickvals=y, ticktext=nombres, showgrid=False))
    return estilo(fig)
