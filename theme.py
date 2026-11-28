"""theme.py — Estilo visual inspirado en los textiles andinos.

Paleta: tintes naturales usados en los Andes (cochinilla/terracota, ocre,
índigo, lana de alpaca sin teñir). Las franjas geométricas evocan los
tocapus (cuadros con diseños de los tejidos inca) sin copiar uno concreto.
Tipografía: Alegreya (diseñada por Juan Pablo del Peral, Argentina), una
serif caligráfica de aire antiguo, libre en Google Fonts.
"""
import base64

TERRACOTA = "#a1401f"
OCRE = "#c48a2c"
INDIGO = "#2e3f6e"
ALPACA = "#fdfaf4"
ALPACA_OSCURA = "#f3eadb"
TIERRA = "#2b1d14"
VERDE = "#4f6b4a"


def _tocapu_svg() -> str:
    """Una franja de 8 cuadros (tocapus) de 24×24; se repite en horizontal."""
    T, O, I, A, K = TERRACOTA, OCRE, INDIGO, ALPACA, TIERRA
    cells = [
        # escalonado
        f'<rect width="24" height="24" fill="{T}"/><path d="M4 20h4v-4h4v-4h4V8h4v12z" fill="{A}"/>',
        # damero
        f'<rect width="24" height="24" fill="{I}"/>' + "".join(
            f'<rect x="{x}" y="{y}" width="6" height="6" fill="{A}"/>'
            for x in (3, 15) for y in (3, 15)) + f'<rect x="9" y="9" width="6" height="6" fill="{O}"/>',
        # rombo
        f'<rect width="24" height="24" fill="{O}"/><path d="M12 3l9 9-9 9-9-9z" fill="{K}"/><path d="M12 8l4 4-4 4-4-4z" fill="{A}"/>',
        # bandas
        f'<rect width="24" height="24" fill="{A}"/><rect y="4" width="24" height="4" fill="{T}"/><rect y="10" width="24" height="4" fill="{I}"/><rect y="16" width="24" height="4" fill="{T}"/>',
        # cuadro concéntrico
        f'<rect width="24" height="24" fill="{K}"/><rect x="4" y="4" width="16" height="16" fill="{T}"/><rect x="8" y="8" width="8" height="8" fill="{O}"/>',
        # escalonado invertido
        f'<rect width="24" height="24" fill="{I}"/><path d="M4 4h16v4h-4v4h-4v4H8v4H4z" fill="{O}"/>',
        # diagonal
        f'<rect width="24" height="24" fill="{T}"/><path d="M0 24L24 0v8L8 24z" fill="{A}"/>',
        # cruz de puntos
        f'<rect width="24" height="24" fill="{A}"/><rect x="10" y="2" width="4" height="20" fill="{I}"/><rect x="2" y="10" width="20" height="4" fill="{I}"/><rect x="9" y="9" width="6" height="6" fill="{T}"/>',
    ]
    body = "".join(f'<g transform="translate({i*24},0)">{c}</g>' for i, c in enumerate(cells))
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="192" height="24" shape-rendering="crispEdges">{body}</svg>'
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


TOCAPU = _tocapu_svg()

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Alegreya:ital,wght@0,500;0,700;0,800;1,500&family=Alegreya+Sans:wght@400;500;700&display=swap');

html, body, .stMarkdown, p, li, label, input, textarea, td, th {{
  font-family: 'Alegreya Sans', 'Segoe UI', sans-serif;
  font-variant-numeric: lining-nums tabular-nums;
}}
h1, h2, h3, [data-testid="stMetricValue"] {{ font-variant-numeric: lining-nums; }}
h1, h2, h3, h4, [data-testid="stMetricValue"], .stTabs [role="tab"] p {{
  font-family: 'Alegreya', Georgia, serif !important;
  color: {TIERRA};
  letter-spacing: .01em;
}}
h1 {{ font-weight: 800 !important; font-size: 3rem !important; }}
h2, h3 {{ font-weight: 700 !important; }}
.stApp {{ background: {ALPACA}; }}
[data-testid="stHeader"] {{ background: transparent; }}

/* franja de tocapus arriba de la página y en la barra lateral */
.stApp::before {{
  content: ""; position: fixed; top: 0; left: 0; right: 0; height: 12px; z-index: 1000;
  background: url("{TOCAPU}") repeat-x; background-size: 96px 12px;
}}
[data-testid="stSidebar"] {{
  background: {ALPACA_OSCURA};
}}
[data-testid="stSidebar"]::after {{
  content: ""; position: absolute; top: 0; right: 0; bottom: 0; width: 8px;
  background: linear-gradient({TERRACOTA} 0 25%, {OCRE} 25% 50%, {INDIGO} 50% 75%, {TIERRA} 75%);
  background-size: 8px 64px;
}}
.tocapu {{ height: 18px; margin: .3rem 0 .6rem; background: url("{TOCAPU}") repeat-x;
          background-size: 144px 18px; border-radius: 2px; }}
.kicker {{ font-family: 'Alegreya', serif; font-style: italic; color: {TERRACOTA};
          font-size: 1.15rem; letter-spacing: .04em; margin-bottom: -.6rem; }}
.nota {{ border-left: 4px solid {OCRE}; padding: .2rem 0 .2rem .9rem; color: #5a4636; font-size: .98rem; }}

[data-testid="stMetric"] {{
  background: #fffaf2; border: 1px solid {ALPACA_OSCURA}; border-top: 4px solid {TERRACOTA};
  padding: .7rem 1rem; border-radius: 4px;
}}
[data-testid="stMetric"]:nth-of-type(2n) {{ border-top-color: {INDIGO}; }}
[data-testid="stMetricLabel"] p {{ color: #6b5644; text-transform: uppercase; font-size: .78rem; letter-spacing: .08em; }}
[data-testid="stMetricValue"] {{ color: {TIERRA}; }}

.stTabs [role="tablist"] {{ gap: .3rem; border-bottom: 2px solid #e6d8c0;
  position: sticky; top: 12px; z-index: 990; background: {ALPACA}; padding-top: .3rem; }}
.block-container {{ padding-top: 2.2rem !important; }}
h1 {{ margin-bottom: 0 !important; }}
.stTabs [role="tab"] {{ padding: .4rem .9rem; border-radius: 4px 4px 0 0; }}
.stTabs [role="tab"] p {{ font-size: 1.12rem !important; }}
.stTabs [role="tab"][aria-selected="true"] {{ background: #fffaf2; }}
.stTabs [data-baseweb="tab-highlight"] {{ background: {TERRACOTA}; height: 3px; }}
</style>
"""


def header(st):
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown('<div class="kicker">Huánuco · 1549 · registro de los chupaychos</div>', unsafe_allow_html=True)
    st.title("¿Coincidencia real o casual?")
    st.markdown('<div class="tocapu"></div>', unsafe_allow_html=True)


def divider(st):
    st.markdown('<div class="tocapu" style="height:10px;background-size:80px 10px;opacity:.85"></div>',
                unsafe_allow_html=True)
