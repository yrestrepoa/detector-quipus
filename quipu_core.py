"""
quipu_core.py — Motor del análisis (sin Streamlit), usado por la app y el notebook.

Idea en una frase: para cada quipu buscamos dos bloques seguidos de cuerdas
colgantes que sumen cerca de 2.000 cada uno (modelo de Huánuco, 1549) y luego
medimos si esa coincidencia aparecería igual por casualidad, mezclando las
cuerdas dentro de cada ficha.

Reglas que respetamos siempre:
  * Un valor vacío NO es cero: se suma como 0 sólo para poder sumar, pero se
    cuenta aparte como "dato faltante" y penaliza el puntaje.
  * El orden de las cuerdas dentro de cada ficha (record_index) se conserva.
"""
from __future__ import annotations

import hashlib
import io
import re
import urllib.request
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# 1. Datos
# ---------------------------------------------------------------------------
# Enlaces oficiales de la sección "Recursos" de https://hackatonquipu.com/
# (edición Medium, commit fijo de open-quipu/quipus para que sea reproducible).
COMMIT = "3b88bc3ed15bf18b404a89337156ab82695c0031"
BASE = f"https://raw.githubusercontent.com/open-quipu/quipus/{COMMIT}/medium"
FILES = {
    "cords.csv": (f"{BASE}/cords.csv",
                  "5dca5a1f4eae28996c1b97fb886c9629930f7cf5db3b31f90b4ec00e1c85ec38"),
    "quipus.csv": (f"{BASE}/quipus.csv",
                   "cd4107877d729ee945ddea942f7fec8cc0fc647203158b1687a9af57b6257eb6"),
}
DATA_DIR = Path(__file__).resolve().parent / "data"

# Ficha de referencia QU1001 (reproducción moderna de Huánuco), publicada en
# https://hackatonquipu.com/bases#ficha-huanuco . Son 26 colgantes + 2
# subsidiarias. La copiamos aquí (28 filas) para no depender de ese servidor.
# (cord, valor, color, nivel, padre)
HUANUCO = [
    ("1", 400, "W", 1, None), ("2", 400, "W:KB", 1, None),
    ("3", 150, "KB", 1, None), ("3.1", 10, "BL", 2, "3"),
    ("4", 150, "KB", 1, None), ("4.1", 20, "BL", 2, "4"),
    ("5", 200, "W", 1, None), ("6", 200, "W", 1, None),
    ("7", 120, "AB", 1, None), ("8", 60, "AB", 1, None),
    ("9", 120, "AB", 1, None), ("10", 60, "AB", 1, None),
    ("11", 400, "W", 1, None), ("12", 40, "W", 1, None),
    ("13", 240, "AB", 1, None), ("14", 40, "W", 1, None),
    ("15", 40, "W", 1, None), ("16", 40, "W", 1, None),
    ("17", 60, "W", 1, None), ("18", 40, "AB", 1, None),
    ("19", 40, "W", 1, None), ("20", 40, "W", 1, None),
    ("21", 40, "W", 1, None), ("22", 68, "BL", 1, None),
    ("23", 40, "GG", 1, None), ("24", 40, "GG", 1, None),
    ("25", 500, "W", 1, None), ("26", 500, "W:KB", 1, None),
]
# Según las bases: tramo estatal = cuerdas 1–2, 3–6 y 25 → (800+700)+500 = 2.000
#                  tramo local   = cuerdas 7–12, 13–21 y 26 → (800+580)+500 = 1.880
HUANUCO_ESTATAL = ["1", "2", "3", "4", "5", "6", "25"]
HUANUCO_LOCAL = ["7", "8", "9", "10", "11", "12", "13", "14", "15", "16",
                 "17", "18", "19", "20", "21", "26"]


def _download(name: str) -> Path:
    url, sha = FILES[name]
    DATA_DIR.mkdir(exist_ok=True)
    path = DATA_DIR / name
    if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest() != sha:
        with urllib.request.urlopen(url, timeout=60) as r:
            raw = r.read()
        if hashlib.sha256(raw).hexdigest() != sha:
            raise RuntimeError(f"La suma SHA-256 de {name} no coincide con la oficial")
        path.write_bytes(raw)
    return path


def huanuco_cords() -> pd.DataFrame:
    rows = []
    for cid, v, col, lvl, parent in HUANUCO:
        rows.append(dict(
            cord_id=f"huanuco:cord:{cid}", quipu_id="QU1001", record_index=1,
            recorded_order=int(cid.split(".")[-1]) if lvl == 2 else int(cid),
            total_value=float(v), color_pattern=col, value_status="available",
            color_status="complete", okr_level=lvl,
            parent_cord_id=f"huanuco:cord:{parent}" if parent else np.nan,
            okr_classification=np.nan,
            # La ficha no tiene grupos: cada colgante es su propio "grupo".
            okr_group_id=-int(cid) if lvl == 1 else -int(cid.split(".")[0]),
            group_spacing_cm=np.nan))
    return pd.DataFrame(rows)


def load_data(include_huanuco: bool = True) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Devuelve (cuerdas, quipus). Descarga y verifica los CSV oficiales."""
    cords = pd.read_csv(_download("cords.csv"), encoding="utf-8-sig")
    quipus = pd.read_csv(_download("quipus.csv"), encoding="utf-8-sig")
    if include_huanuco:
        cords = pd.concat([cords, huanuco_cords()], ignore_index=True)
        quipus = pd.concat([quipus, pd.DataFrame([dict(
            quipu_id="QU1001", alias="Huánuco 1549 (reconstrucción moderna)",
            museum="Ficha de referencia del hackatón", provenance="Huánuco (modelo)",
            okr_ids="[]", image_url=np.nan)])], ignore_index=True)
    return cords, quipus


# ---------------------------------------------------------------------------
# 2. Estructura de cada quipu
# ---------------------------------------------------------------------------
@dataclass
class QuipuArrays:
    quipu_id: str
    values: np.ndarray        # valor de cada colgante (NaN = sin dato)
    ficha: np.ndarray         # índice de ficha (record_index) de cada colgante
    group_starts: np.ndarray  # posición donde empieza cada grupo
    group_ids: np.ndarray     # okr_group_id de cada grupo
    cord_ids: np.ndarray      # cord_id de cada colgante, en orden

    @property
    def n_groups(self) -> int:
        return len(self.group_starts)


def pendant_values(cords: pd.DataFrame, include_subsidiaries: bool) -> pd.DataFrame:
    """Colgantes (okr_level == 1) con su valor.

    Si include_subsidiaries=True, al valor de cada colgante se le suman los de
    todas sus subsidiarias (hijas, nietas...). Si la colgante está vacía pero
    tiene subsidiarias, se deja vacía (sin dato)."""
    p = cords[cords.okr_level == 1].copy()
    p["val"] = p.total_value
    if include_subsidiaries:
        sub = cords[cords.okr_level >= 2][["cord_id", "parent_cord_id", "okr_level", "total_value"]]
        acc = dict(zip(cords.cord_id, np.zeros(len(cords))))
        # De lo más profundo hacia arriba: cada cuerda pasa su suma a su padre.
        for lvl in sorted(sub.okr_level.unique(), reverse=True):
            s = sub[sub.okr_level == lvl]
            for cid, par, v in zip(s.cord_id, s.parent_cord_id, s.total_value):
                if isinstance(par, str) and par in acc:
                    acc[par] += (0 if np.isnan(v) else v) + acc[cid]
        extra = p.cord_id.map(acc).fillna(0).values
        # Si la colgante está vacía la dejamos vacía (conservador): no
        # inventamos su valor a partir de las hijas.
        p["val"] = p.total_value + extra
    return p


def build_arrays(cords: pd.DataFrame, include_subsidiaries: bool = False) -> dict[str, QuipuArrays]:
    """Ordena las colgantes de cada quipu (ficha → posición del grupo → orden
    registrado) y arma los grupos contiguos (okr_group_id)."""
    p = pendant_values(cords, include_subsidiaries)
    gfirst = p.groupby(["quipu_id", "record_index", "okr_group_id"]).recorded_order.transform("min")
    p = p.assign(_g=gfirst).sort_values(["quipu_id", "record_index", "_g", "recorded_order", "cord_id"])
    out = {}
    for q, d in p.groupby("quipu_id", sort=True):
        key = d.record_index.astype(str) + "_" + d.okr_group_id.astype(str)
        change = np.r_[True, key.values[1:] != key.values[:-1]]
        starts = np.flatnonzero(change)
        vals = d.val.values.astype(float)
        out[q] = QuipuArrays(q, vals, d.record_index.values, starts,
                             d.okr_group_id.values[starts], d.cord_id.values)
    return out


# ---------------------------------------------------------------------------
# 3. Búsqueda de los dos bloques
# ---------------------------------------------------------------------------
def _prefix(gs: np.ndarray) -> np.ndarray:
    return np.concatenate([np.zeros((gs.shape[0], 1)), np.cumsum(gs, axis=1)], axis=1)


def best_blocks(gs: np.ndarray, target: float, mode: str):
    """gs: matriz (N, G) de sumas por grupo (N = original o mezclas).

    mode="completo": un solo corte divide TODO el quipu en izquierda | derecha
                      (método original de Yuli).
    mode="ventana":  dos bloques seguidos [i, j) [j, k) en cualquier lugar del
                      quipu; las cuerdas fuera de los bloques no cuentan
                      (como las cuerdas 22–24 en la ficha de Huánuco).
    Devuelve err, L, R, i, j, k (arrays de largo N).  err = |L−T| + |R−T|."""
    N, G = gs.shape
    P = _prefix(gs)
    if G < 2:
        nan = np.full(N, np.nan)
        return nan, nan, nan, nan, nan, nan
    if mode == "completo":
        L = P[:, 1:G]
        R = P[:, G:G + 1] - L
        e = np.abs(L - target) + np.abs(R - target)
        j = np.argmin(e, axis=1)
        r = np.arange(N)
        return e[r, j], L[r, j], R[r, j], np.zeros(N, int), j + 1, np.full(N, G)
    # ventana: para cada corte j el mejor bloque izquierdo y derecho son independientes
    out = [np.empty(N) for _ in range(6)]
    chunk = max(1, int(4e6 // ((G + 1) ** 2)))
    idx = np.arange(G + 1)
    lower = idx[:, None] < idx[None, :]  # a < b
    for s in range(0, N, chunk):
        Pc = P[s:s + chunk]
        D = Pc[:, None, :] - Pc[:, :, None]          # D[n, a, b] = suma de grupos a..b-1
        A = np.where(lower, np.abs(D - target), np.inf)
        li = np.argmin(A, axis=1)                      # mejor inicio a para cada fin b(=j)
        le = np.take_along_axis(A, li[:, None, :], 1)[:, 0, :]
        rk = np.argmin(A, axis=2)                      # mejor fin b para cada inicio a(=j)
        re_ = np.take_along_axis(A, rk[:, :, None], 2)[:, :, 0]
        tot = le[:, 1:G] + re_[:, 1:G]                 # j = 1..G-1
        jj = np.argmin(tot, axis=1) + 1
        r = np.arange(Pc.shape[0])
        i, k = li[r, jj], rk[r, jj]
        L = Pc[r, jj] - Pc[r, i]
        R = Pc[r, k] - Pc[r, jj]
        for arr, v in zip(out, (tot[r, jj - 1], L, R, i, jj, k)):
            arr[s:s + chunk] = v
    return tuple(out)


def group_sums(qa: QuipuArrays, vals: np.ndarray) -> np.ndarray:
    """vals: (N, n) valores ya ordenados (NaN → se suma como 0)."""
    return np.add.reduceat(np.nan_to_num(vals), qa.group_starts, axis=1)


def shuffled_values(qa: QuipuArrays, n_perm: int, rng: np.random.Generator) -> np.ndarray:
    """Mezcla las colgantes DENTRO de cada ficha. Cada cuerda se mueve con su
    valor (y su vacío); las posiciones y tamaños de los grupos quedan fijos."""
    keys = qa.ficha[None, :] * 10.0 + rng.random((n_perm, len(qa.values)))
    perm = np.argsort(keys, axis=1)
    return qa.values[perm]


def missing_frac(qa: QuipuArrays, mode: str, i, k) -> float:
    if mode == "completo" or np.isnan(i):
        return float(np.isnan(qa.values).mean())
    a = qa.group_starts[int(i)]
    b = qa.group_starts[int(k)] if int(k) < qa.n_groups else len(qa.values)
    return float(np.isnan(qa.values[a:b]).mean())


def score(err, target, miss):
    """Puntaje de Yuli generalizado: 1 − error/(2·objetivo) − 0,5·%vacíos.
    (Con objetivo 2.000 es exactamente 1 − error/4000 − 0,5·%vacíos.)"""
    return 1 - err / (2 * target) - 0.5 * miss


def ranking(arrays: dict[str, QuipuArrays], target=2000.0, tol=0.10, mode="completo") -> pd.DataFrame:
    rows = []
    for q, qa in arrays.items():
        if qa.n_groups < 2:
            continue
        gs = group_sums(qa, qa.values[None, :])
        e, L, R, i, j, k = (x[0] for x in best_blocks(gs, target, mode))
        miss = missing_frac(qa, mode, i, k)
        rows.append(dict(quipu_id=q, grupos=qa.n_groups, colgantes=len(qa.values),
                         bloque_1=L, bloque_2=R, error=e,
                         pct_vacios=miss, puntaje=score(e, target, miss),
                         compatible=bool(abs(L - target) <= tol * target and abs(R - target) <= tol * target),
                         g_ini=int(i), g_corte=int(j), g_fin=int(k)))
    df = pd.DataFrame(rows).sort_values("puntaje", ascending=False).reset_index(drop=True)
    df.index += 1
    return df


# ---------------------------------------------------------------------------
# 4. Detector de casualidad
# ---------------------------------------------------------------------------
def permutation_test(qa: QuipuArrays, target=2000.0, mode="completo", n_perm=1000, seed=0):
    """Valor p de un quipu: ¿con qué frecuencia una mezcla de sus propias cuerdas
    logra un error igual o menor que el orden real?"""
    rng = np.random.default_rng(seed)
    real = best_blocks(group_sums(qa, qa.values[None, :]), target, mode)[0][0]
    perm = best_blocks(group_sums(qa, shuffled_values(qa, n_perm, rng)), target, mode)[0]
    p = (1 + np.sum(perm <= real)) / (n_perm + 1)
    return real, perm, p


def global_test(arrays: dict[str, QuipuArrays], target=2000.0, tols=(0.05, 0.10, 0.20),
                mode="completo", n_perm=200, seed=0, exclude=("QU1001",)):
    """Prueba global: cuenta cuántos quipus del corpus son compatibles con el
    orden real y cuántos en cada una de n_perm mezclas del corpus completo.
    valor p = (1 + #mezclas con ≥ compatibles que el real) / (n_perm + 1)."""
    rng = np.random.default_rng(seed)
    tols = np.asarray(tols)
    real = np.zeros(len(tols), int)
    null = np.zeros((n_perm, len(tols)), int)
    for q, qa in arrays.items():
        if q in exclude or qa.n_groups < 2:
            continue
        _, L, R, *_ = best_blocks(group_sums(qa, qa.values[None, :]), target, mode)
        dev = np.maximum(abs(L - target), abs(R - target))[0]
        real += dev <= tols * target
        _, L, R, *_ = best_blocks(group_sums(qa, shuffled_values(qa, n_perm, rng)), target, mode)
        dev = np.maximum(abs(L - target), abs(R - target))
        null += dev[:, None] <= (tols * target)[None, :]
    pvals = (1 + (null >= real[None, :]).sum(0)) / (n_perm + 1)
    return pd.DataFrame(dict(tolerancia=tols, compatibles_reales=real,
                             promedio_azar=null.mean(0), p95_azar=np.percentile(null, 95, axis=0),
                             valor_p=pvals)), null


def target_curve(arrays, targets, tol=0.10, mode="completo", exclude=("QU1001",)):
    """Cuántos quipus serían 'compatibles' si el objetivo fuera otro número.
    Si 2.000 no destaca frente a sus vecinos, el número 2.000 no es especial."""
    res = []
    items = [(q, qa) for q, qa in arrays.items() if q not in exclude and qa.n_groups >= 2]
    gs_list = [group_sums(qa, qa.values[None, :]) for _, qa in items]
    for t in targets:
        n = 0
        for gs in gs_list:
            _, L, R, *_ = best_blocks(gs, t, mode)
            n += int(max(abs(L[0] - t), abs(R[0] - t)) <= tol * t)
        res.append(n)
    return pd.DataFrame(dict(objetivo=targets, compatibles=res))


# ---------------------------------------------------------------------------
# 5. Colores Ascher (tabla okr_ascher_color_dc de Open Quipu, edición Large)
# ---------------------------------------------------------------------------
ASCHER_RGB = {
    "0B": (0.392, 0.251, 0.059, "moderate olive brown"),
    "0D": (0.153, 0.149, 0.102, "dark grayish olive green"),
    "0G": (0.545, 0.451, 0.294, "light grayish olive"),
    "0K": (0.071, 0.098, 0.063, "olive black"),
    "0L": (0.169, 0.145, 0.090, "dark grayish olive"),
    "0R": (0.765, 0.302, 0.039, "deep orange"),
    "0Y": (0.765, 0.463, 0.161, "dark orange yellow"),
    "AB": (0.659, 0.396, 0.251, "light brown"),
    "B": (0.490, 0.318, 0.176, "moderate yellowish brown"),
    "BB": (0.247, 0.145, 0.071, "dark yellowish brown"),
    "BD": (0.239, 0.169, 0.122, "dark grayish yellowish brown"),
    "BG": (0.290, 0.329, 0.361, "grayish blue"),
    "BL": (0.569, 0.569, 0.573, "pale blue"),
    "BS": (0.459, 0.200, 0.074, "strong brown"),
    "BY": (0.706, 0.529, 0.392, "light grayish yellowish brown"),
    "CB": (0.196, 0.133, 0.102, "dark grayish brown"),
    "D0": (0.212, 0.173, 0.071, "dark olive"),
    "DB": (0.302, 0.133, 0.055, "deep brown"),
    "DG": (0.137, 0.173, 0.086, "dark olive green"),
    "EB": (0.471, 0.345, 0.251, "grayish yellowish brown"),
    "FB": (0.078, 0.059, 0.043, "brownish black"),
    "FR": (0.498, 0.094, 0.051, "strong reddish brown"),
    "G": (0.282, 0.267, 0.176, "grayish olive green"),
    "G0": (0.322, 0.267, 0.173, "grayish olive"),
    "GA": (0.314, 0.239, 0.200, "brownish gray"),
    "GB": (0.588, 0.416, 0.341, "light grayish reddish brown"),
    "GG": (0.341, 0.369, 0.306, "grayish green"),
    "GL": (0.188, 0.384, 0.420, "moderate greenish blue"),
    "GR": (0.286, 0.259, 0.239, "dark green"),
    "GY": (0.302, 0.259, 0.204, "olive gray"),
    "HB": (0.353, 0.239, 0.188, "grayish brown"),
    "KB": (0.218, 0.090, 0.047, "dark brown"),
    "KG": (0.271, 0.263, 0.231, "dark greenish gray"),
    "LA": (0.490, 0.455, 0.427, "bluish gray"),
    "LB": (0.349, 0.200, 0.082, "deep yellowish brown"),
    "LC": (0.173, 0.200, 0.216, "dark grayish blue"),
    "LD": (0.275, 0.271, 0.267, "dark bluish gray"),
    "LG": (0.729, 0.686, 0.588, "light greenish gray"),
    "LK": (0.074, 0.074, 0.074, "black"),
    "MB": (0.404, 0.224, 0.137, "moderate brown"),
    "MG": (0.506, 0.439, 0.400, "medium gray"),
    "NB": (0.584, 0.314, 0.047, "strong yellowish brown"),
    "PB": (0.000, 0.184, 0.333, "deep blue"),
    "PG": (0.553, 0.569, 0.478, "pale green"),
    "PK": (0.933, 0.565, 0.525, "unknown Urton color"),
    "PR": (0.286, 0.000, 0.020, "deep reddish brown"),
    "R": (0.608, 0.184, 0.122, "dark reddish orange"),
    "R0": (0.722, 0.365, 0.263, "gray reddish orange"),
    "RB": (0.443, 0.184, 0.149, "moderate reddish brown"),
    "RD": (0.369, 0.220, 0.188, "grayish reddish brown"),
    "RG": (0.478, 0.463, 0.400, "greenish gray"),
    "RL": (0.667, 0.400, 0.318, "light reddish brown"),
    "RM": (0.671, 0.204, 0.228, "moderate red"),
    "SB": (0.694, 0.318, 0.141, "brownish orange"),
    "SR": (0.749, 0.133, 0.200, "strong red"),
    "SY": (0.898, 0.620, 0.122, "strong yellow"),
    "TG": (0.004, 0.228, 0.200, "dark bluish green"),
    "VB": (0.008, 0.126, 0.153, "vivid dark greenish blue"),
    "VG": (0.086, 0.145, 0.110, "vivid dark green"),
    "VR": (0.310, 0.000, 0.078, "vivid deep red"),
    "W": (0.957, 0.957, 0.957, "white"),
    "YB": (0.733, 0.545, 0.329, "light yellowish brown"),
    "YG": (0.192, 0.220, 0.188, "dark grayish green"),
    "YY": (1.000, 0.859, 0.545, "pale yellow"),
}

COLOR_SPLIT = re.compile(r"[:\-%/ ]+")


def color_tokens(pattern) -> list[str]:
    """'MB:W | W' → ['MB', 'W']  (usa la primera expresión; ':' = rayado,
    '-' = jaspeado, '%' = moteado; aquí todos se dibujan como franjas)."""
    if not isinstance(pattern, str) or not pattern.strip():
        return []
    first = pattern.split("|")[0]
    return [t for t in COLOR_SPLIT.split(first.strip()) if t]


def rgb(code: str) -> str:
    c = ASCHER_RGB.get(code)
    if c is None:
        return "rgb(150,150,150)"
    return f"rgb({int(c[0]*255)},{int(c[1]*255)},{int(c[2]*255)})"


def color_name(code: str) -> str:
    c = ASCHER_RGB.get(code)
    return c[3] if c else "desconocido"
