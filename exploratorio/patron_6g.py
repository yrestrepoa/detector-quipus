"""Análisis 4: patrón «6G» (cuerdas 7–12 de QU1001). Plan fijado antes de correr, 2026-11-28 13:18; ver README.
Uso: python exploratorio/patron_6g.py [M]. Las coincidencias (con sus valores) sólo se imprimen en pantalla."""
import sys
import time

from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as swv

import quipu_core as qc

M = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
t0 = time.time()
cords, quipus = qc.load_data()
meta = quipus.set_index("quipu_id")
F = qc.build_fichas(cords)
p = cords[cords.okr_level == 1].sort_values(["quipu_id", "record_index", "recorded_order", "cord_id"])
G = {(q, int(ri)): d.okr_group_id.values.astype(float) for (q, ri), d in p.groupby(["quipu_id", "record_index"], sort=True)}
H = np.array([120, 60, 120, 60, 400, 40], float)
H /= H.sum()
VARS = ["S", "a_sin_bordes", "b_rep_aprox", "c_con_grupo"]
keys = [k for k in F if k[0] != "QU1001"]
piezas = sorted({q for q, _ in keys})
pidx = {q: i for i, q in enumerate(piezas)}


def scan(v, c, g):
    """Para cada variante: D6 mínima entre las ventanas que cumplen la estructura (inf si ninguna),
    y la posición de esa ventana."""
    out = {k: (np.inf, -1) for k in VARS}
    n = len(v)
    if n < 6:
        return out
    W, C = swv(v, 6), swv(c, 6)
    i = np.arange(len(W))
    ok = ~np.isnan(W).any(1) & (C >= 0).all(1)
    col = (C[:, 0] == C[:, 1]) & (C[:, 1] == C[:, 2]) & (C[:, 2] == C[:, 3]) & (C[:, 4] == C[:, 5]) & (C[:, 4] != C[:, 3])
    rep = (W[:, 0] == W[:, 2]) & (W[:, 1] == W[:, 3]) & (W[:, 0] != W[:, 1])
    with np.errstate(invalid="ignore"):
        rep_ap = ((np.abs(W[:, 0] - W[:, 2]) <= 0.1 * np.maximum(W[:, 0], W[:, 2]))
                  & (np.abs(W[:, 1] - W[:, 3]) <= 0.1 * np.maximum(W[:, 1], W[:, 3])) & (W[:, 0] != W[:, 1]))
    prev = np.where(i > 0, c[np.maximum(i - 1, 0)], -10 ** 9)
    nxt = np.where(i + 6 < n, c[np.minimum(i + 6, n - 1)], -10 ** 9)
    bord = (prev != C[:, 0]) & (nxt != C[:, 5])
    gp = np.where(i > 0, g[np.maximum(i - 1, 0)], np.nan)
    gn = np.where(i + 6 < n, g[np.minimum(i + 6, n - 1)], np.nan)
    with np.errstate(invalid="ignore"):
        gstart = (i == 0) | (~np.isnan(gp) & ~np.isnan(g[i]) & (gp != g[i]))
        gend = (i + 6 >= n) | (~np.isnan(gn) & ~np.isnan(g[i + 5]) & (gn != g[i + 5]))
    tot = np.nansum(W, 1)
    with np.errstate(invalid="ignore", divide="ignore"):
        D = 0.5 * np.abs(W / tot[:, None] - H).sum(1)
    masks = {"S": ok & col & rep & bord, "a_sin_bordes": ok & col & rep, "b_rep_aprox": ok & col & rep_ap & bord,
             "c_con_grupo": ok & col & rep & bord & gstart & gend}
    for k, m in masks.items():
        if m.any():
            j = np.flatnonzero(m)[np.argmin(D[m])]
            out[k] = (float(D[j]), int(j))
    return out


def corpus_pass(datos):
    best = {k: np.full(len(piezas), np.inf) for k in VARS}
    for key in keys:
        v, c = datos(F[key])
        r = scan(v, c, G[key])
        for k in VARS:
            best[k][pidx[key[0]]] = min(best[k][pidx[key[0]]], r[k][0])
    return best


# ---------- calibración de δ6 (sólo Huánuco)
rng = np.random.default_rng(0)
Dcal = []
for _ in range(5000):
    a, b, c, d = np.round(np.array([120, 60, 400, 40]) * rng.uniform(0.7, 1.3, 4))
    w = np.array([a, b, a, b, c, d])
    Dcal.append(0.5 * np.abs(w / w.sum() - H).sum())
Dcal = np.array(Dcal)
grid = np.round(np.arange(0.05, 0.2501, 0.05), 2)
cov = {g: (Dcal <= g).mean() for g in grid}
d6 = float(min(g for g in grid if cov[g] >= 0.95))
print("calibración δ6: cobertura", {g: round(x, 3) for g, x in cov.items()}, "→ δ6 =", d6)

# ---------- control positivo QU1001
hu = F[("QU1001", 1)]
rh = scan(hu.values, hu.codes, G[("QU1001", 1)])
print("QU1001 real:", {k: (round(v[0], 3), int(hu.orders[v[1]]) if v[1] >= 0 else None) for k, v in rh.items()})
rngh = np.random.default_rng(0)
hits = 0
for _ in range(M):
    v, c = qc.r6_shuffle(hu, "A", rngh)
    hits += scan(v, c, G[("QU1001", 1)])["S"][0] <= d6
print(f"QU1001 control positivo: p = {(1 + hits) / (M + 1):.4f} ({hits} de {M} mezclas cumplen S y D6 ≤ δ6)")

# ---------- orden real
real = corpus_pass(lambda f: (f.values, f.codes))
res = []
for k in VARS:
    res.append(dict(variante=k, N_S=int(np.isfinite(real[k]).sum()), N_SP=int((real[k] <= d6).sum())))
print("\norden real:", res)

# ---------- controles A y B
for control in ("A", "B"):
    rngc = np.random.default_rng(0)
    nulls = {k: [] for k in VARS}
    for m in range(M):
        b = corpus_pass(lambda f: qc.r6_shuffle(f, control, rngc))
        for k in VARS:
            nulls[k].append((np.isfinite(b[k]).sum(), (b[k] <= d6).sum()))
    for row in res:
        arr = np.array(nulls[row["variante"]])
        for j, s in enumerate(("N_S", "N_SP")):
            row[f"{s}_azar_{control}"] = arr[:, j].mean()
            row[f"{s}_ic95_{control}"] = np.percentile(arr[:, j], [2.5, 97.5]).tolist()
            row[f"p_{s}_{control}"] = (1 + (arr[:, j] >= row[s]).sum()) / (M + 1)
    print(f"control {control} listo ({time.time() - t0:.0f}s)")

tab = pd.DataFrame(res)
pA = {"N_S": tab.loc[0, "p_N_S_A"], "N_SP": tab.loc[0, "p_N_SP_A"]}
o = sorted(pA, key=pA.get)
holm = {o[0]: min(1, 2 * pA[o[0]])}
holm[o[1]] = max(holm[o[0]], min(1, pA[o[1]]))
print("\nHolm (primarios, control A):", {k: (round(pA[k], 4), round(holm[k], 4)) for k in pA})
pd.set_option("display.width", 250)
print(tab.round(3).to_string(index=False))
tab.to_csv(RAIZ / "resultados" / "exploratorio_6g.csv", index=False)

# ---------- poder por inyección
rngi = np.random.default_rng(0)
det = []
for i in rngi.choice(len(keys), 200, replace=False):
    f = F[keys[i]]
    a, b, c, d = np.round(np.array([120, 60, 400, 40]) * rngi.uniform(0.7, 1.3, 4))
    pos = int(rngi.integers(0, len(f.values) + 1))
    x, y = f.codes.max() + 1, f.codes.max() + 2
    v = np.insert(f.values, pos, [a, b, a, b, c, d])
    cc = np.insert(f.codes, pos, [x, x, x, x, y, y])
    g = np.insert(G[keys[i]], pos, [np.nan] * 6)
    det.append(scan(v, cc, g)["S"][0] <= d6)
print(f"\npoder por inyección (S y D6 ≤ {d6}): {np.mean(det):.3f}")

# ---------- mejores coincidencias (estructura S)
for var in ("S", "a_sin_bordes"):
    rows = []
    for key in keys:
        f = F[key]
        D, j = scan(f.values, f.codes, G[key])[var]
        if np.isfinite(D):
            rows.append(dict(quipu_id=key[0], ficha=key[1], procedencia=meta.provenance.get(key[0]), D6=round(D, 3),
                             cuerdas=f"{f.orders[j]:.0f}–{f.orders[j + 5]:.0f}",
                             valores=f.values[j:j + 6].astype(int).tolist(), colores=list(f.colors[j:j + 6])))
    top = pd.DataFrame(rows).sort_values("D6")
    print(f"\nfichas con estructura {var}: {len(top)}")
    print(top.head(12).to_string(index=False))
print(f"total {time.time() - t0:.0f}s")
