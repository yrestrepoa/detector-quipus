"""
quipu_core.py — Motor del análisis (sin Streamlit), usado por la app y el notebook.

Idea en una frase: para cada quipu buscamos dos bloques seguidos de cuerdas
colgantes que sumen cerca de 2.000 cada uno (modelo de Huánuco, 1549) y luego
medimos si esa coincidencia aparecería igual por casualidad, mezclando las
cuerdas dentro de cada ficha.

Reglas que respetamos siempre:
  * Un valor vacío NO es cero: un bloque con vacíos queda "incompleto" y no
    puede ser compatible (modo estricto). "Vacío = 0" queda sólo como análisis
    de sensibilidad.
  * La unidad de búsqueda es la ficha (quipu_id, record_index): los bloques
    nunca cruzan de una ficha a otra. Una pieza es compatible si alguna de sus
    fichas lo es.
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
from numpy.lib.stride_tricks import sliding_window_view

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
# Grupos del modelo según la ficha QU1001 (tabla model_group_spacing de
# https://hackatonquipu.com/bases#ficha-huanuco): primera y última colgante.
HUANUCO_GRUPOS = [(1, 2), (3, 6), (7, 12), (13, 21), (22, 24), (25, 25), (26, 26)]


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
        n = int(cid.split(".")[0])
        grupo = next(g for g, (a, b) in enumerate(HUANUCO_GRUPOS, 1) if a <= n <= b)
        rows.append(dict(
            cord_id=f"huanuco:cord:{cid}", quipu_id="QU1001", record_index=1,
            recorded_order=int(cid.split(".")[-1]) if lvl == 2 else int(cid),
            total_value=float(v), color_pattern=col, value_status="available",
            color_status="complete", okr_level=lvl,
            parent_cord_id=f"huanuco:cord:{parent}" if parent else np.nan,
            okr_classification=np.nan, okr_group_id=-grupo,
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


def build_arrays(cords: pd.DataFrame, include_subsidiaries: bool = False) -> dict[tuple[str, int], QuipuArrays]:
    """Una entrada por ficha, con clave (quipu_id, record_index). Ordena sus
    colgantes (posición del grupo → orden registrado) y arma los grupos
    contiguos (okr_group_id)."""
    p = pendant_values(cords, include_subsidiaries)
    gfirst = p.groupby(["quipu_id", "record_index", "okr_group_id"]).recorded_order.transform("min")
    p = p.assign(_g=gfirst).sort_values(["quipu_id", "record_index", "_g", "recorded_order", "cord_id"])
    out = {}
    for (q, ri), d in p.groupby(["quipu_id", "record_index"], sort=True):
        key = d.okr_group_id.astype(str).values
        starts = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
        out[(q, int(ri))] = QuipuArrays(q, d.val.values.astype(float), d.record_index.values, starts,
                                        d.okr_group_id.values[starts], d.cord_id.values)
    return out


# ---------------------------------------------------------------------------
# 3. Búsqueda de los dos bloques
# ---------------------------------------------------------------------------
def _prefix(gs: np.ndarray) -> np.ndarray:
    return np.concatenate([np.zeros((gs.shape[0], 1)), np.cumsum(gs, axis=1)], axis=1)


def best_blocks(gs: np.ndarray, target: float, mode: str, gm: np.ndarray | None = None):
    """gs: matriz (N, G) de sumas por grupo (N = original o mezclas) de UNA ficha.

    mode="completo": un solo corte divide TODA la ficha en izquierda | derecha
                      (método original de Yuli).
    mode="ventana":  dos bloques seguidos [i, j) [j, k) en cualquier lugar de la
                      ficha; las cuerdas fuera de los bloques no cuentan
                      (como las cuerdas 22–24 en la ficha de Huánuco).
    gm: matriz (N, G) de vacíos por grupo. Si se da (modo estricto), sólo valen
        los cortes con los dos bloques completos; si no hay ninguno, err = inf
        y L = R = NaN.
    Devuelve err, L, R, i, j, k (arrays de largo N).  err = |L−T| + |R−T|."""
    N, G = gs.shape
    P = _prefix(gs)
    if G < 2:
        nan = np.full(N, np.nan)
        return nan, nan, nan, nan, nan, nan
    Pm = None if gm is None else _prefix(gm)
    if mode == "completo":
        L = P[:, 1:G]
        R = P[:, G:G + 1] - L
        e = np.abs(L - target) + np.abs(R - target)
        if Pm is not None:
            e = np.where((Pm[:, 1:G] > 0) | (Pm[:, G:G + 1] - Pm[:, 1:G] > 0), np.inf, e)
        j = np.argmin(e, axis=1)
        r = np.arange(N)
        ok = np.isfinite(e[r, j])
        return (e[r, j], np.where(ok, L[r, j], np.nan), np.where(ok, R[r, j], np.nan),
                np.zeros(N, int), j + 1, np.full(N, G))
    # ventana: para cada corte j el mejor bloque izquierdo y derecho son independientes
    out = [np.empty(N) for _ in range(6)]
    chunk = max(1, int(4e6 // ((G + 1) ** 2)))
    idx = np.arange(G + 1)
    lower = idx[:, None] < idx[None, :]  # a < b
    for s in range(0, N, chunk):
        Pc = P[s:s + chunk]
        D = Pc[:, None, :] - Pc[:, :, None]          # D[n, a, b] = suma de grupos a..b-1
        A = np.where(lower, np.abs(D - target), np.inf)
        if Pm is not None:
            Mc = Pm[s:s + chunk]
            A = np.where(Mc[:, None, :] - Mc[:, :, None] > 0, np.inf, A)
        li = np.argmin(A, axis=1)                      # mejor inicio a para cada fin b(=j)
        le = np.take_along_axis(A, li[:, None, :], 1)[:, 0, :]
        rk = np.argmin(A, axis=2)                      # mejor fin b para cada inicio a(=j)
        re_ = np.take_along_axis(A, rk[:, :, None], 2)[:, :, 0]
        tot = le[:, 1:G] + re_[:, 1:G]                 # j = 1..G-1
        jj = np.argmin(tot, axis=1) + 1
        r = np.arange(Pc.shape[0])
        i, k = li[r, jj], rk[r, jj]
        ok = np.isfinite(tot[r, jj - 1])
        L = np.where(ok, Pc[r, jj] - Pc[r, i], np.nan)
        R = np.where(ok, Pc[r, k] - Pc[r, jj], np.nan)
        for arr, v in zip(out, (tot[r, jj - 1], L, R, i, jj, k)):
            arr[s:s + chunk] = v
    return tuple(out)


def group_sums(qa: QuipuArrays, vals: np.ndarray) -> np.ndarray:
    """vals: (N, n) valores ya ordenados (NaN → se suma como 0; los vacíos se
    cuentan aparte con group_missing)."""
    return np.add.reduceat(np.nan_to_num(vals), qa.group_starts, axis=1)


def group_missing(qa: QuipuArrays, vals: np.ndarray) -> np.ndarray:
    """vals: (N, n) → número de vacíos de cada grupo, (N, G)."""
    return np.add.reduceat(np.isnan(vals).astype(int), qa.group_starts, axis=1)


def _missing(qa: QuipuArrays, vals: np.ndarray, vacios: str):
    return group_missing(qa, vals) if vacios == "estricto" else None


def block_state(total: float, n_missing: int, target: float, tol: float) -> str:
    """completo: sin vacíos. incompleto: tiene vacíos (no se puede decidir).
    descartado: tiene vacíos, pero aun contándolos como 0 ya supera T·(1+tol)."""
    if n_missing == 0:
        return "completo"
    return "descartado" if total > target * (1 + tol) else "incompleto"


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


def ranking(arrays: dict[tuple[str, int], QuipuArrays], target=2000.0, tol=0.10, mode="completo",
            vacios="estricto") -> pd.DataFrame:
    """Una fila por pieza: su mejor ficha (primero las compatibles, luego por puntaje).
    vacios="estricto": sólo valen cortes con los dos bloques completos; si la
    ficha no tiene ninguno, se muestra su mejor corte con vacíos = 0 y no es
    compatible. vacios="cero": vacío = 0 (análisis de sensibilidad)."""
    rows = []
    for (q, ri), qa in arrays.items():
        if qa.n_groups < 2:
            continue
        v = qa.values[None, :]
        gs = group_sums(qa, v)
        e, L, R, i, j, k = (x[0] for x in best_blocks(gs, target, mode, _missing(qa, v, vacios)))
        evaluable = bool(np.isfinite(e))
        if not evaluable:
            e, L, R, i, j, k = (x[0] for x in best_blocks(gs, target, mode))
        a, b, c = (qa.group_starts[int(g)] if int(g) < qa.n_groups else len(qa.values) for g in (i, j, k))
        miss = missing_frac(qa, mode, i, k)
        rows.append(dict(quipu_id=q, ficha=ri, grupos=qa.n_groups, colgantes=len(qa.values),
                         bloque_1=L, bloque_2=R, error=e,
                         estado_1=block_state(L, np.isnan(qa.values[a:b]).sum(), target, tol),
                         estado_2=block_state(R, np.isnan(qa.values[b:c]).sum(), target, tol),
                         pct_vacios=miss, puntaje=score(e, target, miss),
                         compatible=evaluable and bool(abs(L - target) <= tol * target and abs(R - target) <= tol * target),
                         g_ini=int(i), g_corte=int(j), g_fin=int(k)))
    df = (pd.DataFrame(rows).sort_values(["compatible", "puntaje"], ascending=False).drop_duplicates("quipu_id")
          .sort_values("puntaje", ascending=False).reset_index(drop=True))
    df.index += 1
    return df


# ---------------------------------------------------------------------------
# 4. Detector de casualidad
# ---------------------------------------------------------------------------
def permutation_test(qa: QuipuArrays, target=2000.0, mode="completo", n_perm=1000, seed=0, vacios="estricto"):
    """Valor p de una ficha: ¿con qué frecuencia una mezcla de sus propias cuerdas
    logra un error igual o menor que el orden real? (Si el orden real no tiene
    ningún corte evaluable, error = inf y p = 1.)"""
    rng = np.random.default_rng(seed)
    v = qa.values[None, :]
    real = best_blocks(group_sums(qa, v), target, mode, _missing(qa, v, vacios))[0][0]
    sv = shuffled_values(qa, n_perm, rng)
    perm = best_blocks(group_sums(qa, sv), target, mode, _missing(qa, sv, vacios))[0]
    p = (1 + np.sum(perm <= real)) / (n_perm + 1)
    return real, perm, p


def global_test(arrays: dict[tuple[str, int], QuipuArrays], target=2000.0, tols=(0.05, 0.10, 0.20),
                mode="completo", n_perm=200, seed=0, exclude=("QU1001",), vacios="estricto", inventario=None):
    """Prueba global: cuenta cuántas piezas del corpus son compatibles (alguna de
    sus fichas lo es) en el orden real y en cada una de n_perm mezclas.
      valor_p          = (1 + #mezclas con ≥ compatibles que el real) / (n_perm + 1)  (exceso)
      valor_p_inferior = (1 + #mezclas con ≤ compatibles que el real) / (n_perm + 1)  (déficit)
    Devuelve (resumen, nulos, piezas). piezas dice qué piezas se evaluaron y,
    si no, por qué. inventario: todos los quipu_id, para listar también las
    piezas sin colgantes."""
    rng = np.random.default_rng(seed)
    tols = np.asarray(tols)
    real, null, motivo = {}, {}, {}
    for (q, _), qa in arrays.items():
        if q in exclude:
            continue
        motivo.setdefault(q, "ninguna ficha con 2 o más grupos de colgantes")
        if qa.n_groups < 2:
            continue
        v = qa.values[None, :]
        e, L, R, *_ = best_blocks(group_sums(qa, v), target, mode, _missing(qa, v, vacios))
        if np.isfinite(e[0]):
            motivo[q] = ""
        elif motivo[q]:
            motivo[q] = "vacíos: ningún corte deja los dos bloques completos"
        ok = np.maximum(abs(L - target), abs(R - target))[0] <= tols * target
        sv = shuffled_values(qa, n_perm, rng)
        _, L, R, *_ = best_blocks(group_sums(qa, sv), target, mode, _missing(qa, sv, vacios))
        okn = np.maximum(abs(L - target), abs(R - target))[:, None] <= (tols * target)[None, :]
        real[q] = real.get(q, False) | ok
        null[q] = null.get(q, False) | okn
    for q in inventario if inventario is not None else []:
        if q not in exclude:
            motivo.setdefault(q, "sin colgantes registradas")
    real = np.sum(list(real.values()), axis=0)
    null = np.sum(list(null.values()), axis=0)
    piezas = pd.DataFrame(dict(quipu_id=list(motivo), motivo=list(motivo.values()))).sort_values("quipu_id")
    piezas.insert(1, "evaluada", piezas.motivo == "")
    resumen = pd.DataFrame(dict(
        tolerancia=tols, compatibles_reales=real, promedio_azar=null.mean(0),
        ic95_inf=np.percentile(null, 2.5, axis=0), ic95_sup=np.percentile(null, 97.5, axis=0),
        p95_azar=np.percentile(null, 95, axis=0),
        valor_p=(1 + (null >= real[None, :]).sum(0)) / (n_perm + 1),
        valor_p_inferior=(1 + (null <= real[None, :]).sum(0)) / (n_perm + 1),
        piezas_evaluadas=int(piezas.evaluada.sum())))
    return resumen, null, piezas.reset_index(drop=True)


def target_curve(arrays, targets, tol=0.10, mode="completo", exclude=("QU1001",), vacios="estricto"):
    """Cuántas piezas serían 'compatibles' si el objetivo fuera otro número.
    Si 2.000 no destaca frente a sus vecinos, el número 2.000 no es especial."""
    res = []
    items = [(q, group_sums(qa, qa.values[None, :]), _missing(qa, qa.values[None, :], vacios))
             for (q, _), qa in arrays.items() if q not in exclude and qa.n_groups >= 2]
    for t in targets:
        ok = set()
        for q, gs, gm in items:
            _, L, R, *_ = best_blocks(gs, t, mode, gm)
            if np.maximum(abs(L[0] - t), abs(R[0] - t)) <= tol * t:
                ok.add(q)
        res.append(len(ok))
    return pd.DataFrame(dict(objetivo=targets, compatibles=res))


# ---------------------------------------------------------------------------
# 5. Regla de seis categorías (R6)
# ---------------------------------------------------------------------------
# Cuerdas 7–21 de la ficha QU1001 = las seis categorías del tramo local
# (Alejo Rojas, diapositivas 5–7): categoría, primera y última cuerda,
# subtotal y color en la ficha. Total 1.380 = 800 + 580.
R6_CATEGORIAS = [
    ("1 · Extractores", 7, 10, 360, "AB"),
    ("2 · Tejedores", 11, 12, 440, "W"),
    ("3 · Pastores", 13, 13, 240, "AB"),
    ("4 · Productores", 14, 17, 180, "W"),
    ("5 · Cazadores", 18, 18, 40, "AB"),
    ("6 · Artesanos", 19, 21, 120, "W"),
]
# Perfiles de proporciones. "Huánuco" es el de la regla; los demás sirven
# para probar si lo que se detecta es propio de Huánuco (especificidad).
R6_PERFILES = {
    "Huánuco": [c[3] for c in R6_CATEGORIAS],
    "invertido": [c[3] for c in R6_CATEGORIAS][::-1],
    "plano": [1] * 6,
    "creciente": [1, 2, 3, 4, 5, 6],
}
R6_DELTA = 0.10          # calibrado sólo con Huánuco (calibrate_delta)
R6_ESTADOS = ["menos de 6 tramos de color", "6+ tramos, ninguna ventana completa",
              "ventana completa, ninguna alterna", "evaluable"]


@dataclass
class Ficha:
    quipu_id: str
    record_index: int
    values: np.ndarray    # valor de cada colgante, en recorded_order (NaN = vacío)
    colors: np.ndarray    # primer color de color_pattern (antes de «|»); None = ausente
    codes: np.ndarray     # código entero del color; < 0 = ausente (distinto en cada cuerda)
    cord_ids: np.ndarray
    orders: np.ndarray    # recorded_order


def color_codes(colors) -> np.ndarray:
    """Un entero por color; cada color ausente recibe su propio código negativo
    para que nunca se una a otro tramo."""
    codes = pd.factorize(pd.Series(list(colors), dtype=object))[0]
    unk = codes < 0
    codes[unk] = -1 - np.arange(unk.sum())
    return codes


def build_fichas(cords: pd.DataFrame) -> dict[tuple[str, int], Ficha]:
    """Colgantes de cada ficha en recorded_order (desempate por cord_id)."""
    p = cords[cords.okr_level == 1].sort_values(["quipu_id", "record_index", "recorded_order", "cord_id"])
    first = [c.split("|")[0].strip() or None if isinstance(c, str) else None for c in p.color_pattern]
    p = p.assign(_col=first)
    out = {}
    for (q, ri), d in p.groupby(["quipu_id", "record_index"], sort=True):
        cols = d._col.values
        out[(q, int(ri))] = Ficha(q, int(ri), d.total_value.values.astype(float), cols, color_codes(cols),
                                  d.cord_id.values, d.recorded_order.values)
    return out


def _profiles(perfiles) -> np.ndarray:
    H = np.atleast_2d(np.asarray(perfiles, float))
    return H / H.sum(1, keepdims=True)


def r6_eval(values: np.ndarray, codes: np.ndarray, H: np.ndarray):
    """La misma evaluación para el orden real y para cada mezcla.
    1. Tramos = rachas máximas de cuerdas seguidas con el mismo color.
    2. Ventana = 6 tramos seguidos; completa si no tiene vacíos ni colores
       ausentes y suma > 0; evaluable si además alterna A-B-A-B-A-B.
    3. D = ½·Σ|p_i − h_i| con p_i = subtotal del tramo / total de la ventana.
    H: (P, 6) perfiles normalizados. Devuelve (estado, D, ventana, starts):
    estado = índice en R6_ESTADOS, D = (P,) mínima por perfil (inf si no hay
    ventana evaluable), ventana = (P,) primer tramo de la mejor ventana."""
    P = H.shape[0]
    starts = np.flatnonzero(np.r_[True, codes[1:] != codes[:-1]])
    none = np.full(P, np.inf), np.full(P, -1)
    if len(starts) < 6:
        return 0, *none, starts
    sums = np.add.reduceat(np.nan_to_num(values), starts)
    bad = np.add.reduceat((np.isnan(values) | (codes < 0)).astype(int), starts) > 0
    W = sliding_window_view(sums, 6)
    tot = W.sum(1)
    complete = ~sliding_window_view(bad, 6).any(1) & (tot > 0)
    if not complete.any():
        return 1, *none, starts
    C = sliding_window_view(codes[starts], 6)
    ok = complete & (C[:, 0] == C[:, 2]) & (C[:, 2] == C[:, 4]) & (C[:, 1] == C[:, 3]) & (C[:, 3] == C[:, 5])
    if not ok.any():
        return 2, *none, starts
    idx = np.flatnonzero(ok)
    D = 0.5 * np.abs(W[idx] / tot[idx, None] - H[:, None, :]).sum(2)
    best = D.argmin(1)
    return 3, D[np.arange(P), best], idx[best], starts


def r6_window(f: Ficha, w: int, starts: np.ndarray) -> tuple[int, int]:
    """Posiciones [a, b) de las cuerdas de la ventana que empieza en el tramo w."""
    return int(starts[w]), int(starts[w + 6]) if w + 6 < len(starts) else len(f.values)


def r6_table(fichas: dict[tuple[str, int], Ficha], perfil="Huánuco") -> pd.DataFrame:
    """Una fila por ficha: estado, D mínima y su ventana (en recorded_order)."""
    H = _profiles(R6_PERFILES[perfil])
    rows = []
    for (q, ri), f in fichas.items():
        est, D, w, starts = r6_eval(f.values, f.codes, H)
        a, b = r6_window(f, int(w[0]), starts) if est == 3 else (0, 0)
        rows.append(dict(quipu_id=q, ficha=ri, colgantes=len(f.values), tramos=len(starts),
                         estado=R6_ESTADOS[est], D=D[0],
                         orden_ini=f.orders[a] if b else np.nan, orden_fin=f.orders[b - 1] if b else np.nan,
                         cuerdas_ventana=b - a))
    return pd.DataFrame(rows)


def calibrate_delta(ruido=0.30, cobertura=0.95, rejilla=(0.05, 0.10, 0.15, 0.20, 0.25), R=5000, seed=0):
    """Calibra δ SÓLO con Huánuco: R copias de la ficha QU1001 con cada valor
    multiplicado por U(1−ruido, 1+ruido) y redondeado. δ = el menor valor de
    la rejilla que reconoce a Huánuco (D ≤ δ) en al menos `cobertura` de ellas.
    Devuelve (δ, tabla de cobertura por δ, D de cada copia)."""
    f, H = build_fichas(huanuco_cords())[("QU1001", 1)], _profiles(R6_PERFILES["Huánuco"])
    rng = np.random.default_rng(seed)
    d = np.array([r6_eval(np.round(f.values * rng.uniform(1 - ruido, 1 + ruido, len(f.values))), f.codes, H)[1][0]
                  for _ in range(R)])
    tabla = pd.DataFrame(dict(delta=rejilla, cobertura=[(d <= x).mean() for x in rejilla]))
    return float(tabla[tabla.cobertura >= cobertura].delta.min()), tabla, d


# ---------------------------------------------------------------------------
# 6. Colores Ascher (tabla okr_ascher_color_dc de Open Quipu, edición Large)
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
