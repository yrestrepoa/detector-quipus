"""theme.py — Identidad visual: la cuerda y la cuenta.

Cada pantalla junta una cuerda (el quipu o un gráfico con su lógica) y una
cuenta corta de cifras, como la lista que se escribió al leer el registro de
Huánuco. Los nombres de la paleta vienen de tintes y mordientes andinos; los
valores se eligieron por contraste (WCAG) sobre el fondo Algodón.
Tipografía: Piazzolla (Huerta Tipográfica) y Archivo (Omnibus-Type), OFL.
"""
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
[data-testid="stHeader"] * {{ pointer-events: none; }}
[data-testid="stHeader"] :is(button, a) {{ pointer-events: auto; }}
[data-testid="stMainBlockContainer"] {{ padding-top: 0; max-width: 1280px; }}
[data-testid="stIFrame"] {{ display: block; width: 100%; border: 0; }}
#metodo {{ scroll-margin-top: 3.5rem; }}

/* subpestañas del Método */
.stTabs [role="tablist"] {{ gap: 1.4rem; }}
.stTabs [role="tab"] {{ padding: .5rem .1rem; }}
.stTabs [role="tab"] p {{ font-size: 1.02rem; font-weight: 450; color: var(--tinta2); }}
.stTabs [role="tab"][aria-selected="true"] p {{ font-weight: 650; color: var(--hollin); }}

[data-testid="stMetricLabel"] p {{ font-size: .92rem; color: var(--tinta2); }}
[data-testid="stMetricValue"] {{ font-weight: 600; }}

@media (max-width: 640px) {{
  h2 {{ font-size: 1.7rem !important; }}
}}
</style>
"""


def estilos(st):
    st.html(CSS)
