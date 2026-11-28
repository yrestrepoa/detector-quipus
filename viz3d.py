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


RECORRIDO_JS = Path(__file__).with_name("recorrido.js").read_text(encoding="utf-8")
CSS_RECORRIDO = """
:root{--algodon:#F4F4F0;--hollin:#24201C;--cochinilla:#9E2A3A;--anil:#1F3B5C;--vellon:#8A8172;--tinta2:#57514A}
*{box-sizing:border-box}[hidden]{display:none!important}
html,body{margin:0;background:var(--algodon);color:var(--hollin);font:15px/1.5 Archivo,sans-serif}
.r{display:flex;flex-direction:column;gap:.9rem;padding:2px}
button{font:inherit;font-size:.9rem;min-height:38px;padding:.3rem .85rem;border:1px solid #C9C6BC;background:var(--algodon);
  color:var(--hollin);border-radius:3px;cursor:pointer}
button:hover{border-color:var(--hollin)}button:disabled{opacity:.4;cursor:default}
button:focus-visible{outline:2px solid var(--cochinilla);outline-offset:2px}
button.primario{background:var(--cochinilla);border-color:var(--cochinilla);color:#fff}
.pasos{display:flex;flex-wrap:wrap;gap:.35rem}
.pasos button{border-radius:999px;color:var(--tinta2);min-height:34px;padding:.2rem .8rem}
.pasos button[aria-current=step]{background:var(--hollin);border-color:var(--hollin);color:var(--algodon)}
.cuerpo{display:grid;grid-template-columns:minmax(250px,4fr) 7fr;gap:1.8rem;align-items:start}
@media (max-width:720px){.cuerpo{grid-template-columns:1fr;gap:.6rem}}
.n{margin:0;font-size:.85rem;color:var(--tinta2)}
h2{font:600 1.6rem/1.2 Piazzolla,serif;margin:.15rem 0 .6rem}
#texto p{margin:0 0 .7rem;max-width:48ch}
.prueba{margin:.3rem 0 .6rem;border-left:3px solid var(--cochinilla);padding:.15rem 0 .15rem .7rem;font-weight:600}
.acciones{display:flex;flex-wrap:wrap;gap:.4rem}
.tipos{display:flex;flex-wrap:wrap;gap:.3rem;width:100%;margin-top:.3rem}
.tipos button{font-size:.85rem;min-height:34px}
.tipos button[aria-pressed=true]{background:var(--hollin);border-color:var(--hollin);color:var(--algodon)}
.visual svg{display:block;max-width:100%;height:auto;font-family:Archivo,sans-serif}
.tip{min-height:3em;margin:.5rem 0 0;font-size:.95rem}
.nav{display:flex;align-items:center;gap:.6rem;border-top:1px solid #D3D1C8;padding-top:.7rem}
#sig{margin-left:auto}
svg .cuerda,svg .grupo,svg .punto{cursor:pointer;outline:none}
svg.atenuar .cuerda:not(.activa){opacity:.25}
svg .cuerda:focus-visible rect,svg .grupo:focus-visible rect{stroke:var(--cochinilla);stroke-width:2}
svg .punto:focus-visible,svg .punto.activa{stroke:var(--hollin);stroke-width:2.5}
.mini{transition:transform .45s ease}
.punto{animation:caer .45s ease-out both}
@keyframes caer{from{opacity:0;transform:translateY(-14px)}}
@media (prefers-reduced-motion:reduce){.mini{transition:none}.punto{animation:none}}
.cuenta{display:flex;flex-direction:column;gap:1.1rem;padding:.4rem 0}
.cuenta .fila{display:grid;grid-template-columns:minmax(4.2ch,max-content) 1fr;column-gap:1rem;align-items:baseline}
.cuenta .cifra{font:500 3.2rem/.95 Piazzolla,serif;font-variant-numeric:lining-nums proportional-nums}
.cuenta .concepto{color:var(--tinta2);max-width:32ch}
.marca{display:inline-block;width:.62em;height:.62em;border-radius:50%;margin-right:.4em}
.marca.real{background:var(--cochinilla)}.marca.azar{background:var(--vellon)}.marca.huanuco{background:var(--anil)}
@media (max-width:720px){.cuenta .cifra{font-size:2.4rem}h2{font-size:1.35rem}}
"""


def recorrido_html(datos: dict) -> str:
    js_datos = json.dumps(datos, ensure_ascii=False, separators=(",", ":")).replace("</", "<\/")
    botones = "".join(f'<button type="button">{k + 1}. {escape(p["corto"])}</button>'
                      for k, p in enumerate(datos["pasos"]))
    return f"""<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><link rel="stylesheet" href="{FUENTES}">
<style>{CSS_RECORRIDO}</style></head><body><div class="r">
<nav class="pasos" aria-label="Pasos del recorrido">{botones}</nav>
<div class="cuerpo"><div><p class="n" id="n"></p><h2 id="titulo"></h2><div id="texto"></div>
<p class="prueba" id="prueba"></p><div class="acciones" id="acciones"></div></div>
<div><div class="visual" id="visual"></div><p class="tip" id="tip" aria-live="polite"></p></div></div>
<div class="nav"><button type="button" id="ant">Anterior</button><button type="button" id="sig" class="primario">Siguiente</button></div>
</div><script type="application/json" id="datos">{js_datos}</script>
<script type="module">{RECORRIDO_JS}</script></body></html>"""
