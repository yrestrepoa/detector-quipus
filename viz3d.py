"""viz3d.py — Vitrina 3D de quipus: three.js (cdnjs, versión fija) dentro de st.iframe.

Los valores y colores de las cuerdas se leen de data/ en tiempo de ejecución y viajan
como JSON dentro de la página; no se escriben en archivos del repo. Los nudos se
dibujan a partir del valor registrado (el corpus no guarda la posición de cada nudo).
"""
from __future__ import annotations

import json
from html import escape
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


def _hex(code: str) -> str | None:
    c = qc.ASCHER_RGB.get(code)
    return None if c is None else "#%02x%02x%02x" % tuple(int(round(x * 255)) for x in c[:3])


def nombre_color(code: str) -> str:
    return f"{NOMBRES.get(code, qc.color_name(code))} ({code})"


def _cuerda(r, kids, flag) -> dict:
    toks = qc.color_tokens(r.color_pattern)
    d = dict(n=f"{r.recorded_order:.0f}", v=None if pd.isna(r.total_value) else float(r.total_value),
             c=[h for h in map(_hex, toks) if h], cn=" y ".join(map(nombre_color, toks)) or "sin color registrado")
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
    return dict(id="", marcas=[], cuerdas=[dict(n=str(i + 1), v=float(c["valor"]), c=[_hex(c["color"])],
                                                cn=nombre_color(c["color"]), e=c["etiqueta"], t=bool(c.get("total")), g=0)
                                           for i, c in enumerate(cuerdas)])


GLIFOS = {
    "simple": '<svg viewBox="0 0 14 18" aria-hidden="true"><path d="M7 0v18"/><circle cx="7" cy="9" r="3.4"/></svg>',
    "largo": '<svg viewBox="0 0 14 18" aria-hidden="true"><path d="M7 0v18M3 4l8 2M3 8l8 2M3 12l8 2"/></svg>',
    "ocho": '<svg viewBox="0 0 14 18" aria-hidden="true"><path d="M7 0v18"/><circle cx="7" cy="6" r="2.6"/>'
            '<circle cx="7" cy="12" r="2.6"/></svg>',
    "vacio": '<svg viewBox="0 0 14 18" aria-hidden="true"><circle cx="7" cy="9" r="4"/><path d="M3 13l8-8"/></svg>',
}

CSS = """
:root{--algodon:#F4F4F0;--collpa:#E3E2DA;--hollin:#24201C;--cochinilla:#9E2A3A;--tinta2:#57514A}
*{box-sizing:border-box}[hidden]{display:none!important}
html,body{margin:0;height:100%;background:var(--algodon);color:var(--hollin);font:15px/1.45 Archivo,sans-serif}
.v{display:flex;flex-direction:column;height:100%;gap:.45rem;padding:1px}
.escena{position:relative;flex:1;min-height:220px;background:var(--collpa);border-radius:3px;overflow:hidden}
canvas{display:block;width:100%;height:100%;touch-action:pan-y;outline:none;cursor:grab}
canvas:focus-visible{box-shadow:inset 0 0 0 2px var(--cochinilla)}
.aviso{position:absolute;inset:0;display:grid;place-items:center;padding:1rem;text-align:center;color:var(--tinta2)}
.barra{display:flex;flex-wrap:wrap;gap:.35rem;align-items:center}
button{font:inherit;font-size:.9rem;min-height:36px;min-width:36px;padding:.2rem .65rem;border:1px solid #C9C6BC;
  background:var(--algodon);color:var(--hollin);border-radius:3px;cursor:pointer}
button:hover{border-color:var(--hollin)}button:disabled{opacity:.45;cursor:default}
button:focus-visible{outline:2px solid var(--cochinilla);outline-offset:2px}
.pista{font-size:.82rem;color:var(--tinta2);margin-left:auto;max-width:44ch}
@media (pointer:coarse){.fino{display:none}}@media (pointer:fine){.grueso{display:none}}
#lectura{margin:0;min-height:2.9em;font-size:.93rem}
mark{background:#EFD6DA;color:inherit;padding:0 .15em;border-radius:2px}
.nota{margin:0;font-size:.8rem;color:var(--tinta2);display:flex;flex-wrap:wrap;gap:.2rem .9rem}
.nota svg{width:11px;height:15px;vertical-align:-3px;margin-right:.25rem;fill:none;stroke:var(--hollin);stroke-width:1.6}
.paso{border-top:1px solid #D3D1C8;padding-top:.45rem}
.num{margin:0;font:600 1.45rem/1.2 Piazzolla,serif;font-variant-numeric:lining-nums}
.num span{color:var(--tinta2)}.num span.hecha{color:var(--hollin)}
.num span.activa{color:var(--cochinilla);text-decoration:underline 3px;text-underline-offset:5px}
#pasoTxt{margin:.2rem 0 .4rem;min-height:1.4em}
@media (max-width:520px){.pista{margin-left:0}}
"""


def html(filas: list[dict], modo: str = "vitrina", resumen: str = "") -> str:
    datos = json.dumps(dict(three=THREE, modo=modo, filas=filas), ensure_ascii=False,
                       separators=(",", ":")).replace("</", "<\\/")
    nota = ([f'<span>{GLIFOS["simple"]}nudo simple</span>', f'<span>{GLIFOS["largo"]}nudo largo</span>',
             f'<span>{GLIFOS["ocho"]}nudo en ocho</span>']
            + ([f'<span>{GLIFOS["vacio"]}sin dato</span>', "<span>En color, lo que coincide; en gris, el resto.</span>",
                "<span>Nudos dibujados a partir del valor registrado; colores Ascher aproximados.</span>"]
               if modo == "vitrina" else []))
    paso = ("""<div id="paso" class="paso" hidden><p id="pasoNum" class="num" aria-live="polite"></p>
<p id="pasoTxt"></p><div class="barra"><button id="p-cero">Empezar de cero</button>
<button id="p-ant">Cifra anterior</button><button id="p-sig">Siguiente cifra</button>
<button id="p-todo">Ver todos los nudos</button></div></div>""" if modo == "taller" else "")
    inicio = ("Toca o haz clic en una cuerda para ver sus nudos." if modo != "vitrina"
              else "Pasa el cursor sobre una cuerda, o tócala, para leer su valor y sus nudos.")
    return f"""<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><link rel="stylesheet" href="{FUENTES}">
<style>{CSS}</style></head><body><div class="v">
<div class="escena"><canvas id="lienzo" tabindex="0" role="application" aria-roledescription="vitrina 3D"
 aria-label="{escape(resumen)}" aria-describedby="ayuda"></canvas><div id="aviso" class="aviso" hidden></div></div>
<div class="barra"><button id="b-izq" aria-label="Girar a la izquierda" title="Girar a la izquierda">↺</button>
<button id="b-der" aria-label="Girar a la derecha" title="Girar a la derecha">↻</button>
<button id="b-mas" aria-label="Acercar" title="Acercar">+</button><button id="b-menos" aria-label="Alejar" title="Alejar">−</button>
<button id="b-reset">Restablecer</button><button id="b-prev">‹ Cuerda</button><button id="b-next">Cuerda ›</button>
<span id="ayuda" class="pista"><span class="fino">Arrastra para girar; con Mayús o clic derecho, desplazas. Las flechas
recorren las cuerdas; tras un clic, la rueda acerca.</span><span class="grueso">Desliza de lado para girar; con dos
dedos, acercas.</span></span></div>
<p id="lectura" aria-live="polite">{inicio}</p>{paso}<p class="nota">{"".join(nota)}</p></div>
<script type="application/json" id="datos">{datos}</script>
<script type="module">{JS}</script></body></html>"""


def mostrar(st, filas: list[dict], modo: str = "vitrina", resumen: str = "", alto: int = 600):
    st.iframe(html(filas, modo, resumen), height=alto)
