"""taller.py — Taller interactivo: construir y leer un quipu.

Reglas de lectura (sistema decimal de los khipu, según Locke y Ascher):
  * Cada colgante guarda un número. Las posiciones decimales se leen de arriba
    (cerca de la cuerda principal) hacia abajo: millares, centenas, decenas,
    unidades.
  * Millares, centenas y decenas: tantos NUDOS SIMPLES como indique la cifra.
  * Unidades: un NUDO LARGO con tantas vueltas como la cifra (2 a 9).
    El 1 de las unidades se hace con un NUDO EN FORMA DE OCHO.
  * El cero es un espacio vacío en su posición.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

import quipu_core as qc
import viz

# colores que puede elegir el usuario → código Ascher (para dibujar con la misma tabla)
COLORES = {
    "Blanco (algodón)": "W",
    "Marrón claro (alpaca)": "AB",
    "Marrón medio": "MB",
    "Marrón oscuro": "KB",
    "Rojo (cochinilla)": "RM",
    "Amarillo": "SY",
    "Azul índigo": "PB",
    "Verde": "GG",
    "Gris": "MG",
    "Negro": "LK",
}
POSICIONES = ["millares", "centenas", "decenas", "unidades"]
# altura (y) del centro de cada posición decimal, desde la cuerda principal (y = 0)
Y_POS = {"millares": -2.2, "centenas": -4.6, "decenas": -7.0, "unidades": -9.6}
LARGO = 12.5


def digitos(n: int) -> dict:
    n = int(n)
    return {"millares": n // 1000, "centenas": (n // 100) % 10, "decenas": (n // 10) % 10, "unidades": n % 10}


def nudos(n: int) -> list[tuple[str, str, int]]:
    """[(posición, tipo, cantidad)] — tipo: 'simple', 'largo' u 'ocho'."""
    out = []
    for pos, d in digitos(n).items():
        if d == 0:
            continue
        if pos != "unidades":
            out.append((pos, "simple", d))
        elif d == 1:
            out.append((pos, "ocho", 1))
        else:
            out.append((pos, "largo", d))
    return out


def explicar(n: int) -> str:
    partes, empezo = [], False
    if int(n) == 0:
        return "0 → la cuerda queda sin nudos"
    for pos, d in digitos(n).items():
        empezo = empezo or d > 0
        if not empezo:
            continue  # los ceros a la izquierda no se anudan ni se marcan
        if d == 0:
            partes.append(f"{pos}: 0 → espacio vacío")
        elif pos != "unidades":
            partes.append(f"{pos}: {d} → {d} nudo{'s' if d > 1 else ''} simple{'s' if d > 1 else ''}")
        elif d == 1:
            partes.append("unidades: 1 → un nudo en forma de ocho")
        else:
            partes.append(f"unidades: {d} → un nudo largo de {d} vueltas")
    return " · ".join(partes)


def _knot_shapes(fig, x, pos, tipo, k, ink="#2b1d14"):
    y0 = Y_POS[pos]
    if tipo == "simple":
        ys = y0 + 0.27 * (np.arange(k) - (k - 1) / 2)
        fig.add_trace(go.Scatter(x=[x] * k, y=list(ys), mode="markers",
                                 marker=dict(size=9, color=ink, line=dict(color="#f5ede0" if ink != "#f5ede0" else "#2b1d14", width=1.2)),
                                 hoverinfo="skip", showlegend=False))
    elif tipo == "ocho":
        fig.add_trace(go.Scatter(x=[x, x], y=[y0 + 0.22, y0 - 0.22], mode="markers",
                                 marker=dict(size=10, color="rgba(0,0,0,0)", line=dict(color=ink, width=3)),
                                 hoverinfo="skip", showlegend=False))
    else:  # nudo largo: un cilindro con una línea por vuelta
        h = 0.26 * k
        fig.add_shape(type="rect", x0=x - 0.17, x1=x + 0.17, y0=y0 - h / 2, y1=y0 + h / 2,
                      fillcolor=ink, line=dict(color="#2b1d14" if ink == "#f5ede0" else ink, width=1))
        for t in range(1, k):
            yy = y0 - h / 2 + t * h / k
            fig.add_shape(type="line", x0=x - 0.17, x1=x + 0.17, y0=yy - 0.06, y1=yy + 0.06,
                          line=dict(color="#8a7360" if ink == "#f5ede0" else "#d9c7a8", width=1.2))


def dibujar(cuerdas: list[dict], titulo="", mostrar_numeros=True, guias=True) -> go.Figure:
    """cuerdas: [{'etiqueta', 'valor', 'color' (código Ascher), 'total': bool}]"""
    fig = go.Figure()
    xs = [i * 1.6 for i in range(len(cuerdas))]
    if guias:
        for pos, y in Y_POS.items():
            fig.add_shape(type="line", x0=-1.2, x1=xs[-1] + 1.2, y0=y, y1=y,
                          line=dict(color="rgba(43,29,20,0.13)", width=1, dash="dot"), layer="below")
            fig.add_annotation(x=-1.3, y=y, text=pos, showarrow=False, xanchor="right",
                               font=dict(size=12, color="#8a7360"))
    fig.add_trace(go.Scatter(x=[-1.2, xs[-1] + 1.2], y=[0, 0], mode="lines",
                             line=dict(color=viz.MAIN, width=10), hoverinfo="skip", showlegend=False))
    segs, hov = {}, ([], [], [])
    for x, c in zip(xs, cuerdas):
        viz._add_cord(segs, x, 0, x, -LARGO, [c["color"]], nseg=1)
        hov[0].append(x); hov[1].append(-LARGO / 2)
        hov[2].append(f"<b>{c['etiqueta']}</b><br>{explicar(c['valor'])}")
    out = {"rgba(90,90,90,0.55)": [s for v in segs.values() for s in v]}
    for t in viz._seg_traces(out, 7.5) + viz._seg_traces(segs, 6):
        fig.add_trace(t)
    for x, c in zip(xs, cuerdas):
        ink = "#f5ede0" if c["color"] in ("LK", "KB", "PB") else "#2b1d14"
        for pos, tipo, k in nudos(c["valor"]):
            _knot_shapes(fig, x, pos, tipo, k, ink)
        lab = c["etiqueta"] + (f"<br><b>{c['valor']:,}</b>".replace(",", ".") if mostrar_numeros else "<br>?")
        fig.add_annotation(x=x, y=-LARGO - 1.1, text=lab, showarrow=False, font=dict(size=12))
        if c.get("total"):
            fig.add_annotation(x=x, y=1.2, text="Σ total", showarrow=False, font=dict(color=viz.REAL, size=12))
    fig.add_trace(go.Scatter(x=hov[0], y=hov[1], mode="markers", marker=dict(size=30, color="rgba(0,0,0,0)"),
                             hovertext=hov[2] if mostrar_numeros else None,
                             hoverinfo="text" if mostrar_numeros else "skip", showlegend=False))
    fig.update_layout(title=titulo, height=560, margin=dict(l=80, r=20, t=50, b=10), font=viz.FONT,
                      plot_bgcolor="#fbf6ec", paper_bgcolor="rgba(0,0,0,0)",
                      xaxis=dict(visible=False, range=[-2.6, xs[-1] + 1.6]),
                      yaxis=dict(visible=False, range=[-LARGO - 2.2, 2]))
    return fig


def tabla(cuerdas: list[dict]) -> pd.DataFrame:
    """Mismo formato de columnas que cords.csv del corpus (edición Medium)."""
    rows = []
    for i, c in enumerate(cuerdas, 1):
        rows.append(dict(cord_id=f"mi_quipu:cord:{i}", quipu_id="MIQUIPU", record_index=1, recorded_order=i,
                         total_value=c["valor"], color_pattern=c["color"], value_status="available",
                         color_status="complete", okr_level=1, parent_cord_id="", okr_classification="",
                         okr_group_id=1, group_spacing_cm="", etiqueta=c["etiqueta"],
                         nudos=explicar(c["valor"])))
    return pd.DataFrame(rows)
