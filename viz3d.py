"""viz3d.py — Vitrina 3D de quipus: three.js (cdnjs, versión fija) dentro de st.iframe.

Los valores y colores de las cuerdas se leen de data/ en tiempo de ejecución y viajan
como JSON dentro de la página; no se escriben en archivos del repo. Los nudos se
dibujan a partir del valor registrado (el corpus no guarda la posición de cada nudo).
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

import quipu_core as qc

THREE = "https://cdnjs.cloudflare.com/ajax/libs/three.js/0.186.1/three.module.min.js"
JS = Path(__file__).with_name("quipu3d.js").read_text(encoding="utf-8")
FUENTES = "https://fonts.googleapis.com/css2?family=Archivo:wght@400;500;600&family=Piazzolla:wght@500;600&display=swap"
NOMBRES = {"W": "blanco", "AB": "café claro", "MB": "café medio", "KB": "café oscuro", "B": "café amarillento",
           "YB": "café amarillento claro", "LB": "café amarillento intenso", "DB": "café intenso",
           "NB": "café amarillento fuerte", "HB": "café grisáceo", "BS": "café fuerte", "BG": "azul grisáceo",
           "GG": "verde grisáceo", "RM": "rojo moderado", "SY": "amarillo fuerte", "PB": "azul intenso",
           "LK": "negro", "MG": "gris medio", "BL": "azul pálido"}


def hex_ascher(code: str) -> str | None:
    c = qc.ASCHER_RGB.get(code)
    return None if c is None else "#%02x%02x%02x" % tuple(int(round(x * 255)) for x in c[:3])


def nombre_color(code: str) -> str:
    return f"{NOMBRES.get(code, qc.color_name(code))} ({code})"


def _cuerda(r, kids, flag) -> dict:
    toks = qc.color_tokens(r.color_pattern)
    d = dict(n=f"{r.recorded_order:.0f}", v=None if pd.isna(r.total_value) else float(r.total_value),
             c=[h for h in map(hex_ascher, toks) if h], cn=" y ".join(map(nombre_color, toks)) or "sin color registrado")
    if flag is not None:
        d["on"] = flag
    if r.cord_id in kids:
        d["s"] = [_cuerda(h, kids, flag) for h in kids[r.cord_id].itertuples()]
    return d


def fila(cords: pd.DataFrame, quipu_id: str, ficha: int = 1, id_: str = "", on=None, marcas=()) -> dict:
    """Una fila de la vitrina: las colgantes en recorded_order (igual que quipu_core.build_fichas),
    con sus subsidiarias. on = cord_id resaltados (None = todos); marcas = [(a, b, texto)] con
    posiciones de colgante (las de r6_view)."""
    d = cords[(cords.quipu_id == quipu_id) & (cords.record_index == ficha)]
    kids = {p: g.sort_values(["recorded_order", "cord_id"]) for p, g in d[d.okr_level >= 2].groupby("parent_cord_id")}
    pend = d[d.okr_level == 1].sort_values(["recorded_order", "cord_id"])
    clave = pend.okr_group_id.astype(str)
    grupos = (clave != clave.shift()).cumsum().values
    cs = []
    for r, g in zip(pend.itertuples(), grupos):
        c = _cuerda(r, kids, None if on is None else r.cord_id in on)
        c["g"] = int(g)
        cs.append(c)
    return dict(id=id_ or quipu_id, cuerdas=cs, marcas=[dict(a=int(a), b=int(b), t=t) for a, b, t in marcas])


def tramos(posiciones, texto: str) -> list[tuple[int, int, str]]:
    """Agrupa posiciones de colgante en tramos seguidos; el primero lleva el texto."""
    out = []
    for p in sorted(posiciones):
        if out and p == out[-1][1] + 1:
            out[-1][1] = p
        else:
            out.append([p, p])
    return [(a, b, texto if k == 0 else "+") for k, (a, b) in enumerate(out)]


def fila_taller(cuerdas: list[dict]) -> dict:
    """cuerdas del taller: [{'etiqueta', 'valor', 'color' (código Ascher), 'total'}]."""
    return dict(id="", marcas=[], cuerdas=[dict(n=str(i + 1), v=float(c["valor"]), c=[hex_ascher(c["color"])],
                                                cn=nombre_color(c["color"]), e=c["etiqueta"], t=bool(c.get("total")), g=0)
                                           for i, c in enumerate(cuerdas)])


CSS = """
:root{--algodon:#F4F4F0;--collpa:#E3E2DA;--hollin:#24201C;--tinta2:#57514A;--linea:#D3D1C8;--cochinilla:#9E2A3A;
  --vellon:#8A8172}
html,body{margin:0;height:100%;background:var(--algodon);color:var(--hollin)}
#v{height:100%;padding:4px}
"""


def html(filas: list[dict], modo: str = "vitrina", resumen: str = "") -> str:
    datos = json.dumps(dict(three=THREE, modo=modo, filas=filas, resumen=resumen, alto="100%"), ensure_ascii=False,
                       separators=(",", ":")).replace("</", "<\\/")
    return f"""<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><link rel="stylesheet" href="{FUENTES}">
<style>{CSS}</style></head><body><div id="v"></div>
<script type="application/json" id="datos">{datos}</script>
<script type="module">{JS}</script>
<script type="module">globalThis.montarVitrina(document.getElementById('v'),
  JSON.parse(document.getElementById('datos').textContent));</script></body></html>"""


def mostrar(st, filas: list[dict], modo: str = "vitrina", resumen: str = "", alto: int = 600):
    st.iframe(html(filas, modo, resumen), height=alto)
