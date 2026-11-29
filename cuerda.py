"""cuerda.py — Ensambla la página continua «Una sola cuerda».

`html(datos)` devuelve un documento completo: tokens de color, estilos del motor,
los datos en JSON y los módulos de la página, cada uno en su propio
`<script type="module">`. Los .js se leen en cada llamada; si alguno falta, se omite.
"""
import json
import re
from pathlib import Path

RAIZ = Path(__file__).parent
MODULOS = ("quipu3d.js", "recorrido.js", "candidatos.js", "taller3d.js", "cuerda.js")
FUENTES = ("https://fonts.googleapis.com/css2?family=Archivo:ital,wdth,wght@0,62..125,100..900;"
           "1,62..125,100..900&family=Piazzolla:ital,opsz,wght@0,8..30,100..900;1,8..30,100..900&display=swap")

CSS = """
:root{--algodon:#F4F4F0;--collpa:#E3E2DA;--hollin:#24201C;--tinta2:#57514A;--linea:#D3D1C8;--cochinilla:#9E2A3A;
  --anil:#1F3B5C;--vellon:#8A8172;--principal:#8A6A48}
*{box-sizing:border-box}[hidden]{display:none!important}
html,body{margin:0;background:var(--algodon);color:var(--hollin);font:16px/1.55 Archivo,system-ui,sans-serif}
:where(#cuerda) :where(h2){font:500 36px/1.15 Piazzolla,Georgia,serif;letter-spacing:-.005em;margin:0 0 .5em;max-width:24ch}
:where(#cuerda) :where(h3){font:600 21px/1.25 Archivo,system-ui,sans-serif;margin:1.2em 0 .4em}
:where(#cuerda) :where(p){margin:0 0 .8em;max-width:60ch}
:where(#cuerda) :where(a){color:var(--anil)}
:where(#cuerda) :where(button,input,select,textarea){font:inherit}
:where(#cuerda) :where(a,button,input,select,textarea,summary,[tabindex]):focus-visible{
  outline:2px solid var(--cochinilla);outline-offset:2px}

.cu-pagina{--cu-margen:16px;display:grid;grid-template-columns:150px minmax(0,1fr);column-gap:28px;padding:0 4px 0 0}
.cu-pagina.cu-propio{padding:0 16px}
.cu-indice{position:relative;overflow-y:clip}
.cu-indice::before{content:"";position:absolute;top:0;bottom:0;left:14px;width:8px;border-radius:4px;
  background:repeating-linear-gradient(30deg,var(--hollin) 0 3px,#4b433b 3px 5px)}
.cu-fijo{position:relative;padding:var(--cu-margen) 0;will-change:transform}
.cu-propio .cu-fijo{position:sticky;top:0}
.cu-nudos{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:6px}
.cu-nudo{display:flex;align-items:center;gap:12px;min-height:36px;padding:2px 6px 2px 8px;color:var(--hollin);
  text-decoration:none;border-radius:3px}
.cu-nudo svg{flex:none;width:20px;height:30px;overflow:visible}
.cu-nudo svg .cu-n{fill:currentColor;stroke:var(--algodon);stroke-width:1.6}
.cu-nudo svg .cu-v{fill:none;stroke:var(--algodon);stroke-width:1.4;stroke-linecap:round}
.cu-nudo svg .cu-s{fill:none;stroke:#4b433b;stroke-width:3;stroke-linecap:round}
.cu-rotulo{font-size:14px;line-height:1.25;color:var(--tinta2)}
.cu-nudo:hover .cu-rotulo{color:var(--hollin);text-decoration:underline;text-underline-offset:3px}
.cu-nudo[aria-current=step]{color:var(--cochinilla)}
.cu-nudo[aria-current=step] .cu-rotulo{color:var(--hollin);font-weight:650}
.cu-nudo:focus-visible{outline:2px solid var(--cochinilla);outline-offset:-2px}
.cu-sub{margin-top:14px}

.cu-cuerpo{min-width:0}
.cu-tramo{display:grid;grid-template-columns:minmax(0,4fr) minmax(0,6fr);column-gap:40px}
.cu-textos{min-width:0}
.cu-seccion{min-width:0;padding:var(--cu-margen) 0 48px}
.cu-tramo .cu-seccion{min-height:calc(var(--cu-vis,640px) * .72)}
.cu-tramo .cu-seccion:last-child{min-height:calc(var(--cu-vis,640px) - 2 * var(--cu-margen))}
.cu-tramo .cu-linea{display:none}
.cu-ancho{border-top:1px solid var(--linea);padding-top:32px}
.cu-ancho .cu-texto{max-width:72ch}
.cu-linea{min-width:0;max-width:100%}
.cu-linea>.cu-caja{margin-top:20px}
.cu-col-esc{position:relative;min-width:0;overflow-y:clip;padding-top:var(--cu-margen)}
.cu-escenario{position:relative;height:calc(var(--cu-vis,640px) - 2 * var(--cu-margen));min-height:320px;
  overflow-y:auto;will-change:transform}
.cu-propio .cu-escenario{position:sticky;top:var(--cu-margen)}
.cu-escenario>.cu-caja{min-height:100%;display:flex;flex-direction:column;justify-content:center}
.cu-oculto{visibility:hidden}
.cu-caja{min-width:0;max-width:100%}

@media (max-width:899.98px){
  .cu-pagina{grid-template-columns:32px minmax(0,1fr);column-gap:12px;padding:0}
  .cu-indice::before{left:13px;width:6px}
  .cu-nudos{gap:2px}
  .cu-nudo{justify-content:center;min-height:32px;padding:1px 0}
  .cu-nudo svg{width:18px;height:28px}
  .cu-rotulo{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
  .cu-sub{margin-top:8px}
  .cu-tramo{display:block}
  .cu-col-esc{display:none}
  .cu-tramo .cu-seccion,.cu-tramo .cu-seccion:last-child{min-height:0}
  .cu-tramo .cu-linea{display:block}
  .cu-seccion{padding:12px 0 36px}
  :where(#cuerda) :where(h2){font-size:24px}
}
"""


def _modulo(nombre: str) -> str:
    ruta = RAIZ / nombre
    if not ruta.exists():
        return ""
    js = re.sub(r"</(script)", r"<\\/\1", ruta.read_text(encoding="utf-8"), flags=re.I)
    return f'<script type="module">{js}</script>\n'


def html(datos: dict, modulos=MODULOS) -> str:
    """Documento completo de la página continua, listo para `st.iframe(..., height="content")`."""
    js_datos = json.dumps(datos, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return f"""<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{FUENTES}">
<style id="estilos-cu">{CSS}</style></head>
<body><div id="cuerda"></div>
<script type="application/json" id="datos">{js_datos}</script>
{"".join(_modulo(m) for m in modulos)}</body></html>"""
