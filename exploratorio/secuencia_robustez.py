"""Comprobaciones post hoc de la correlación de secuencia (agregadas DESPUÉS de ver E1).
1. Robustez: la plantilla de Huánuco frente a plantillas que conservan su estructura interna
   (invertida, desplazamientos circulares, permutaciones de bloques: 6 categorías en T15, 7 grupos en T26).
2. Tendencia: plantillas de tendencia pura y residuo de Huánuco tras quitar la tendencia.
3. Asimetría decreciente − creciente frente a 1.000 mezclas dentro de la ficha.
Uso: python exploratorio/secuencia_robustez.py. Las ventanas más parecidas sólo se imprimen en pantalla."""
import itertools
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as swv

import quipu_core as qc

cords, _ = qc.load_data()
F = qc.build_fichas(cords)
keys = [k for k in F if k[0] != "QU1001"]
hu = F[("QU1001", 1)]
piezas = sorted({q for q, _ in keys})
pidx = {q: i for i, q in enumerate(piezas)}


def avg_ranks(X):
    return (X[:, None, :] < X[:, :, None]).sum(2) + ((X[:, None, :] == X[:, :, None]).sum(2) + 1) / 2


def zrows(R):
    Rc = R - R.mean(1, keepdims=True)
    with np.errstate(invalid="ignore", divide="ignore"):
        return Rc / np.sqrt((Rc ** 2).sum(1, keepdims=True))


def windows(vals, L):
    Ws, owner, where = [], [], []
    for k, v in vals:
        if len(v) < L:
            continue
        W = swv(v, L)
        idx = np.arange(len(W))
        ok = ~np.isnan(W).any(1)
        W, idx = W[ok], idx[ok]
        ok = W.min(1) < W.max(1)
        W, idx = W[ok], idx[ok]
        if len(W):
            Ws.append(W)
            owner.append(np.full(len(W), pidx[k[0]]))
            where += [(k, i) for i in idx]
    return zrows(avg_ranks(np.concatenate(Ws))), np.concatenate(owner), np.concatenate(Ws), where


def piece_stats(Z, owner, templates, r_star):
    rho = Z @ zrows(avg_ranks(np.asarray(templates, float))).T
    rho = np.where(np.isnan(rho), -np.inf, rho)
    o = np.argsort(owner, kind="stable")
    st = np.flatnonzero(np.r_[True, owner[o][1:] != owner[o][:-1]])
    pm = np.maximum.reduceat(rho[o], st, axis=0)
    return pm.mean(0), (pm >= r_star).sum(0), rho


def block_perms(T, cuts, rng):
    B = [T[a:b] for a, b in zip(cuts[:-1], cuts[1:])]
    perms = list(itertools.permutations(range(len(B))))
    if len(perms) > 1001:
        perms = [tuple(range(len(B)))] + [tuple(rng.permutation(len(B))) for _ in range(1000)]
    return perms, [np.concatenate([B[i] for i in pr]) for pr in perms]


real_vals = [(k, F[k].values) for k in keys]
T15, T26 = hu.values[6:21].astype(float), hu.values.astype(float)
cfg = {"T15": (T15, [0, 4, 6, 7, 11, 12, 15], 0.8), "T26": (T26, [0, 2, 6, 12, 21, 24, 25, 26], 0.9)}
filas = []
for name, (T, cuts, rs) in cfg.items():
    L = len(T)
    Z, owner, W, where = windows(real_vals, L)
    rng = np.random.default_rng(0)
    perms, bp = block_perms(T, cuts, rng)
    i0 = [i for i, pr in enumerate(perms) if list(pr) == sorted(pr)][0]
    alt = {"real": T, "invertida": T[::-1]}
    alt.update({f"circular+{s}": np.roll(T, s) for s in range(1, L)})
    S_alt, N_alt, _ = piece_stats(Z, owner, list(alt.values()), rs)
    S_bp, N_bp, _ = piece_stats(Z, owner, bp, rs)
    others, others_N = np.delete(S_bp, i0), np.delete(N_bp, i0)
    # tendencia
    pos = np.arange(L, dtype=float)
    temps = {"decreciente lineal": -pos, "Huánuco de mayor a menor": np.sort(T)[::-1], "creciente lineal": pos}
    S_t, N_t, _ = piece_stats(Z, owner, list(temps.values()), rs)
    trend = np.array([np.corrcoef(avg_ranks(t[None, :].astype(float))[0], -pos)[0, 1] for t in bp])
    A = np.c_[np.ones(len(bp)), trend]
    coef, *_ = np.linalg.lstsq(A, S_bp, rcond=None)
    resid = S_bp - A @ coef
    r_others = np.delete(resid, i0)
    fila = dict(plantilla=name, S_real=S_alt[0], N_real=int(N_alt[0]), S_invertida=S_alt[1],
                puesto_entre_circulares=int(1 + (S_alt[2:] > S_alt[0]).sum()), n_circulares=L,
                S_bloques_media=others.mean(), p_bloques=(1 + (others >= S_alt[0]).sum()) / (len(others) + 1),
                p_bloques_N=(1 + (others_N >= N_alt[0]).sum()) / (len(others_N) + 1),
                **{f"S_{k}": s for k, s in zip(temps, S_t)}, **{f"N_{k}": int(n) for k, n in zip(temps, N_t)},
                residuo_tras_tendencia=resid[i0], p_residuo=(1 + (r_others >= resid[i0]).sum()) / (len(r_others) + 1))
    filas.append(fila)
    print(f"\n{name}: " + ", ".join(f"{k} = {v:.4f}" if isinstance(v, float) else f"{k} = {v}" for k, v in fila.items()))
    _, _, rho = piece_stats(Z, owner, [T], rs)
    print("  ventanas más parecidas (sólo en pantalla):")
    for i in np.argsort(-rho[:, 0])[:6]:
        (q, ri), j = where[i]
        print(f"   {q} f{ri} cuerdas {F[(q, ri)].orders[j]:.0f}–{F[(q, ri)].orders[j + L - 1]:.0f} ρ={rho[i, 0]:.3f}: {W[i].astype(int).tolist()}")


# asimetría decreciente − creciente frente a mezclas
def gap(vals, L):
    Z, ow, _, _ = windows(vals, L)
    t = zrows(np.arange(L, 0, -1, dtype=float)[None, :])[0]
    r = Z @ t
    o = np.argsort(ow, kind="stable")
    st = np.flatnonzero(np.r_[True, ow[o][1:] != ow[o][:-1]])
    return np.maximum.reduceat(r[o], st).mean() - np.maximum.reduceat(-r[o], st).mean()


rng = np.random.default_rng(0)
for fila, L in zip(filas, (15, 26)):
    g = gap(real_vals, L)
    null = np.array([gap([(k, v[rng.permutation(len(v))]) for k, v in real_vals], L) for _ in range(1000)])
    fila.update(asimetria=g, asimetria_azar=null.mean(), p_asimetria=(1 + (np.abs(null) >= abs(g)).sum()) / 1001)
    print(f"L={L}: asimetría decreciente − creciente {g:+.4f} | azar {null.mean():+.4f} | p {fila['p_asimetria']:.3f}")
pd.DataFrame(filas).to_csv(RAIZ / "resultados" / "exploratorio_secuencia_robustez.csv", index=False)
