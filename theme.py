"""theme.py — Identidad visual: la cuerda y la cuenta.

Cada pantalla junta una cuerda (el quipu o un gráfico con su lógica) y una
cuenta corta de cifras, como la lista que se escribió al leer el registro de
Huánuco. Los nombres de la paleta vienen de tintes y mordientes andinos; los
valores se eligieron por contraste (WCAG) sobre el fondo Algodón.
Tipografía: Piazzolla (Huerta Tipográfica) y Archivo (Omnibus-Type), OFL.
"""
from html import escape

ALGODON = "#F4F4F0"     # fondo de página
COLLPA = "#E3E2DA"      # fondo de la vitrina 3D
HOLLIN = "#24201C"      # texto y cuerda principal (14,7:1)
COCHINILLA = "#9E2A3A"  # el orden real, pestaña activa, foco (6,7:1)
ANIL = "#1F3B5C"        # Huánuco como referencia (10,4:1)
VELLON = "#8A8172"      # el azar: las mezclas (3,5:1, sólo gráficos)
TINTA2 = "#57514A"      # texto secundario (7,1:1)

FUENTES = ("https://fonts.googleapis.com/css2?family=Archivo:ital,wdth,wght@0,62..125,100..900;"
           "1,62..125,100..900&family=Piazzolla:ital,opsz,wght@0,8..30,100..900;1,8..30,100..900&display=swap")
ICONO = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E"
         "%3Cpath d='M3 7h26' stroke='%2324201C' stroke-width='4' stroke-linecap='round'/%3E"
         "%3Cpath d='M16 7v22' stroke='%239E2A3A' stroke-width='3'/%3E"
         "%3Ccircle cx='16' cy='17' r='4.5' fill='%239E2A3A'/%3E%3C/svg%3E")

CSS = f"""
<style>
@import url('{FUENTES}');
:root {{ --algodon:{ALGODON}; --collpa:{COLLPA}; --hollin:{HOLLIN}; --cochinilla:{COCHINILLA};
         --anil:{ANIL}; --vellon:{VELLON}; --tinta2:{TINTA2}; }}
h1, h2, h3, h4 {{ font-optical-sizing: auto; letter-spacing: -0.005em; }}
h2 {{ line-height: 1.15 !important; max-width: 44ch; }}
[data-testid="stHeader"] {{ background: transparent; pointer-events: none; }}
[data-testid="stHeader"] * {{ pointer-events: auto; }}
[data-testid="stMainBlockContainer"] {{ padding-top: 2rem; max-width: 1280px; }}

/* cuerda principal: la barra de pestañas, con torsión en S; las pestañas cuelgan de ella */
.stTabs [role="tablist"] {{
  position: sticky; top: 0; z-index: 990; gap: 2rem; padding-top: 7px; border-bottom: 0;
  background: repeating-linear-gradient(-62deg, var(--hollin) 0 3px, #4b433b 3px 5px) top left / 100% 7px no-repeat,
              var(--algodon);
}}
.stTabs [role="tab"] {{ position: relative; padding: 18px .25rem .6rem; background: transparent; }}
.stTabs [role="tab"]::before {{ content: ""; position: absolute; top: 0; left: .25rem; width: 2px; height: 13px;
                                background: var(--hollin); }}
.stTabs [role="tab"][aria-selected="true"]::before {{ background: var(--cochinilla); width: 3px; height: 17px; }}
.stTabs [role="tab"] p {{ font-size: 1.02rem; font-weight: 450; color: var(--tinta2); }}
.stTabs [role="tab"][aria-selected="true"] p {{ font-weight: 650; color: var(--hollin); }}
.stTabs [role="tab"]:focus-visible {{ outline: none !important; }}
.stTabs [role="tab"][data-focus-visible] p {{ text-decoration: underline 2px var(--cochinilla); text-underline-offset: 5px; }}
.stTabs [role="tablist"]::after, .stTabs [role="tab"] .react-aria-SelectionIndicator {{ display: none; }}
.stTabs .stTabs [role="tablist"] {{ position: static; background: none; padding-top: 0; gap: 1.4rem; }}
.stTabs .stTabs [role="tablist"]::after, .stTabs .stTabs [role="tab"] .react-aria-SelectionIndicator {{ display: block; }}
.stTabs .stTabs [role="tab"] {{ padding: .5rem .1rem; }}
.stTabs .stTabs [role="tab"]::before {{ display: none; }}

.entrada {{ font-size: 1.125rem; line-height: 1.5; color: var(--tinta2); max-width: 62ch; margin: -.3rem 0 1.2rem; }}

/* la cuenta: cifra y concepto, como una transcripción */
.cuenta {{ display: flex; flex-direction: column; gap: 1.15rem; margin: .6rem 0 0; }}
.cuenta .fila {{ display: grid; grid-template-columns: minmax(4.2ch, max-content) 1fr; column-gap: 1rem;
                 align-items: baseline; }}
.cuenta .cifra {{ font-family: Piazzolla, serif; font-size: 3.4rem; line-height: .95; font-weight: 500;
                  font-variant-numeric: lining-nums proportional-nums; color: var(--hollin); }}
.cuenta .concepto {{ font-size: 1rem; line-height: 1.35; color: var(--tinta2); max-width: 30ch; }}
.cuenta .marca {{ display: inline-block; width: .62em; height: .62em; border-radius: 50%; margin-right: .4em;
                  vertical-align: .02em; }}
.marca.real {{ background: var(--cochinilla); }} .marca.azar {{ background: var(--vellon); }}
.marca.huanuco {{ background: var(--anil); }}
.cuenta.en-linea {{ flex-direction: row; flex-wrap: wrap; gap: .8rem 2.4rem; margin: .2rem 0 1.4rem; }}
.cuenta.en-linea .fila {{ grid-template-columns: 1fr; row-gap: .3rem; }}
.cuenta.en-linea .cifra {{ font-size: 2.2rem; }}
.cuenta.en-linea .concepto {{ font-size: .9rem; max-width: 24ch; }}

.limites {{ border-left: 3px solid var(--cochinilla); padding: .15rem 0 .15rem 1rem; margin: 1.4rem 0 1.6rem;
            max-width: 72ch; }}
.limites p {{ margin: 0 0 .3rem; font-size: .97rem; line-height: 1.45; }}

.leyenda {{ font-size: .9rem; color: var(--tinta2); margin: .7rem 0 0; max-width: 68ch; }}
table.cuenta-tabla {{ border-collapse: collapse; font-variant-numeric: tabular-nums; width: 100%; font-size: .95rem; }}
table.cuenta-tabla th {{ text-align: left; font-weight: 600; color: var(--tinta2); padding: .25rem .6rem .35rem 0;
                         border-bottom: 1px solid #D3D1C8; }}
table.cuenta-tabla td {{ padding: .3rem .6rem .3rem 0; border-bottom: 1px solid #E6E4DC; }}
table.cuenta-tabla td.n, table.cuenta-tabla th.n {{ text-align: right; white-space: nowrap; }}

[data-testid="stMetricLabel"] p {{ font-size: .92rem; color: var(--tinta2); }}
[data-testid="stMetricValue"] {{ font-weight: 600; }}

@media (max-width: 640px) {{
  h2 {{ font-size: 1.7rem !important; }}
  .stTabs [role="tablist"] {{ gap: 1.2rem; }}
  .cuenta .cifra {{ font-size: 2.5rem; }}
}}
</style>
"""


def header(st):
    st.markdown(CSS, unsafe_allow_html=True)
    st.title("¿Coincidencia real o casual?", anchor=False)


def cuenta(filas, clase: str = "") -> str:
    """filas: [(cifra, concepto, marca)]; marca ∈ {"real", "azar", "huanuco", None}."""
    out = []
    for cifra, concepto, marca in filas:
        m = f'<span class="marca {marca}" aria-hidden="true"></span>' if marca else ""
        out.append(f'<div class="fila"><span class="cifra">{escape(cifra)}</span>'
                   f'<span class="concepto">{m}{escape(concepto)}</span></div>')
    return f'<div class="cuenta {clase}">' + "".join(out) + "</div>"


def limites(lineas) -> str:
    return '<div class="limites">' + "".join(f"<p>{x}</p>" for x in lineas) + "</div>"
