"""Análisis exploratorio 2 (plan fijado antes de correr, 2026-11-28 11:57; ver README).
Uso: python exploratorio/secuencia.py [M]
E1 correlación de secuencia (Spearman) con controles C y A; E2 color alineado con grupos; E3 pares vecinos iguales."""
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
OUT = RAIZ / "resultados" / "exploratorio_secuencia.csv"
t0 = time.time()
cords, quipus = qc.load_data()
F = qc.build_fichas(cords)
keys = [k for k in F if k[0] != "QU1001"]
hu = F[("QU1001", 1)]
TEMPL = {"T15": hu.values[6:21].astype(float), "T26": hu.values.astype(float)}
piezas = sorted({q for q, _ in keys})
pidx = {q: i for i, q in enumerate(piezas)}


def avg_ranks(X):
    less = (X[:, None, :] < X[:, :, None]).sum(2)
    eq = (X[:, None, :] == X[:, :, None]).sum(2)
    return less + (eq + 1) / 2


def zrows(R):
    Rc = R - R.mean(1, keepdims=True)
    n = np.sqrt((Rc ** 2).sum(1, keepdims=True))
    with np.errstate(invalid="ignore", divide="ignore"):
        return Rc / n


def windows(vals_by_ficha, L):
    """Ventanas completas de L colgantes; devuelve (Z (n, L), pieza de cada ventana)."""
    Ws, owner = [], []
    for (q, _), v in vals_by_ficha:
        if len(v) < L:
            continue
        W = swv(v, L)
        W = W[~np.isnan(W).any(1)]
        W = W[W.min(1) < W.max(1)]  # ventana constante: ρ indefinido
        if len(W):
            Ws.append(W)
            owner.append(np.full(len(W), pidx[q]))
    W = np.concatenate(Ws)
    return zrows(avg_ranks(W)), np.concatenate(owner)


def piece_max(rho, owner):
    """rho (n, K) → máximo por pieza (piezas con ventana, K)."""
    rho = np.where(np.isnan(rho), -np.inf, rho)
    order = np.argsort(owner, kind="stable")
    o = owner[order]
    starts = np.flatnonzero(np.r_[True, o[1:] != o[:-1]])
    return np.maximum.reduceat(rho[order], starts, axis=0), o[starts]


def tmpl_matrix(T, K, rng):
    cols = [T] + [T[rng.permutation(len(T))] for _ in range(K)]
    R = avg_ranks(np.array(cols))
    return zrows(R).T  # (L, K+1)


def calibrate_r(T, rng, R=5000, ruido=0.30):
    Zt = zrows(avg_ranks(T[None, :]))[0]
    X = np.round(T[None, :] * rng.uniform(1 - ruido, 1 + ruido, (R, len(T))))
    rho = zrows(avg_ranks(X)) @ Zt
    grid = np.round(np.arange(0.05, 1.0001, 0.05), 2)
    cov = np.array([(rho >= g).mean() for g in grid])
    return float(grid[cov >= 0.95].max()), float(np.percentile(rho, 5))


def p_exc(real, null):
    return (1 + (np.asarray(null) >= real).sum()) / (len(null) + 1)


real_vals = [(k, F[k].values) for k in keys]
res = {}
print(f"fichas del corpus: {len(keys)} | piezas: {len(piezas)}")

# ---------------- E1
for name, T in TEMPL.items():
    L = len(T)
    rs, p5 = calibrate_r(T, np.random.default_rng(0))
    Z, owner = windows(real_vals, L)
    Zt = tmpl_matrix(T, M, np.random.default_rng(0))
    pm, who = piece_max(Z @ Zt, owner)
    S = pm.mean(0)
    N = (pm >= rs).sum(0)
    best = pd.DataFrame(dict(quipu_id=[piezas[i] for i in who], rho=pm[:, 0])).sort_values("rho", ascending=False)
    # control A
    rngA = np.random.default_rng(0)
    SA, NA = np.empty(M), np.empty(M)
    zt0 = Zt[:, 0]
    for m in range(M):
        sh = [(k, v[rngA.permutation(len(v))]) for k, v in real_vals]
        Zs, ow = windows(sh, L)
        pms, _ = piece_max((Zs @ zt0)[:, None], ow)
        SA[m], NA[m] = pms.mean(), (pms >= rs).sum()
    # poder por inyección
    rngI = np.random.default_rng(0)
    det = []
    for i in rngI.choice(len(keys), 200, replace=False):
        v = F[keys[i]].values
        p = int(rngI.integers(0, len(v) + 1))
        vi = np.insert(v, p, np.round(T * rngI.uniform(0.7, 1.3, L)))
        Zi, oi = windows([(keys[i], vi)], L)
        det.append(np.nanmax(Zi @ zt0) >= rs)
    res[name] = dict(L=L, r_star=rs, p5_ruido=p5, ventanas=len(Z), piezas_con_ventana=len(who),
                     S_real=S[0], S_C_media=S[1:].mean(), p_C=p_exc(S[0], S[1:]),
                     S_A_media=SA.mean(), p_A=p_exc(S[0], SA),
                     N_real=int(N[0]), N_C_media=N[1:].mean(), pN_C=p_exc(N[0], N[1:]),
                     N_A_media=NA.mean(), pN_A=p_exc(N[0], NA), poder_inyeccion=float(np.mean(det)))
    print(f"\nE1 {name}: {res[name]}")
    print("  mejores piezas:", best.head(8).round(3).to_dict("records"))
    print(f"  ({time.time() - t0:.0f}s)")

# ---------------- E2 y E3
p = cords[cords.okr_level == 1].sort_values(["quipu_id", "record_index", "recorded_order", "cord_id"])
gid = {k: d.okr_group_id.astype(str).where(d.okr_group_id.notna(), None).values
       for k, d in ((((q, int(ri)), d) for (q, ri), d in p.groupby(["quipu_id", "record_index"], sort=True)))}
assert all((F[k].cord_ids == p[(p.quipu_id == k[0]) & (p.record_index == k[1])].cord_id.values).all() for k in [keys[0], keys[-1]])


def e2_counts(codes, g):
    known = (codes[:-1] >= 0) & (codes[1:] >= 0) & pd.notna(g[:-1]) & pd.notna(g[1:])
    cc = known & (codes[:-1] != codes[1:])
    gb = g[:-1] != g[1:]
    return int((cc & gb).sum()), int(cc.sum()), int((known & gb).sum())


def e3_count(v):
    return int(((v[:-1] == v[1:]) & ~np.isnan(v[:-1])).sum())


def e2_stat(items):
    a = np.array([e2_counts(c, g) for c, g in items])
    return a[:, 0].sum() / a[:, 1].sum(), a.sum(0)


items_real = [(F[k].codes, gid[k]) for k in keys]
e2_real, e2_tot = e2_stat(items_real)
e3_real = sum(e3_count(F[k].values) for k in keys)
rng2, rng3 = np.random.default_rng(0), np.random.default_rng(0)
e2_null, e3_null = np.empty(M), np.empty(M)
for m in range(M):
    e2_null[m] = e2_stat([(F[k].codes[rng2.permutation(len(F[k].codes))], gid[k]) for k in keys])[0]
    e3_null[m] = sum(e3_count(F[k].values[rng3.permutation(len(F[k].values))]) for k in keys)
res["E2"] = dict(frac_real=e2_real, cambios_en_limite=int(e2_tot[0]), cambios_color=int(e2_tot[1]),
                 limites_grupo=int(e2_tot[2]), frac_A_media=e2_null.mean(), p_A=p_exc(e2_real, e2_null))
res["E3"] = dict(pares_real=e3_real, pares_A_media=e3_null.mean(), p_A=p_exc(e3_real, e3_null))
# QU1001
hg = gid[("QU1001", 1)]
rngh = np.random.default_rng(0)
h2 = e2_counts(hu.codes, hg)
h2n = np.array([a / b for a, b, _ in (e2_counts(hu.codes[rngh.permutation(26)], hg) for _ in range(M))])
h3 = e3_count(hu.values)
h3n = np.array([e3_count(hu.values[rngh.permutation(26)]) for _ in range(M)])
res["E2"].update(QU1001_frac=h2[0] / h2[1], QU1001_p=p_exc(h2[0] / h2[1], h2n))
res["E3"].update(QU1001_pares=h3, QU1001_media_azar=h3n.mean(), QU1001_p=p_exc(h3, h3n))
print("\nE2:", res["E2"])
print("E3:", res["E3"])

# ---------------- Holm
prim = {"E1-T15-C": res["T15"]["p_C"], "E1-T26-C": res["T26"]["p_C"], "E1-T15-A": res["T15"]["p_A"],
        "E1-T26-A": res["T26"]["p_A"], "E2": res["E2"]["p_A"], "E3": res["E3"]["p_A"]}
order = sorted(prim, key=prim.get)
holm, run = {}, 0.0
for i, k in enumerate(order):
    run = max(run, min(1.0, prim[k] * (len(order) - i)))
    holm[k] = run
print("\nHolm:", {k: (round(prim[k], 4), round(holm[k], 4), holm[k] < 0.05) for k in prim})
print(f"total {time.time() - t0:.0f}s")
if OUT:
    pd.DataFrame([dict(prueba=k, **{kk: vv for kk, vv in v.items()}) for k, v in res.items()]).to_csv(OUT, index=False)
