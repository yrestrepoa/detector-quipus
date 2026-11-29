"""k-NN frente a R6: ¿un clasificador entrenado cambia la respuesta? Exploratorio y posterior al resultado
de R6; plan fijado antes de correr, 2026-11-28 21:40–21:55 (ver README).
Ventanas = las evaluables de R6, como 6 proporciones. Positivos: 5.000 copias de una huella con ±30 % de ruido
por cuerda (Huánuco: cuerdas 7–21 de QU1001; las demás reparten 1.380 en partes iguales entre las cuerdas de
cada categoría). Negativos: Dirichlet(1,…,1), sin usar el corpus, o ventanas de 20 mezclas A del corpus.
k = 15; voto de mayoría (≥ 8) o calibrado como δ (el más estricto que reconoce ≥ 95 % de copias nuevas).
Nulo: control A, M mezclas, semilla 0. Poder: inyección como qc.r6_injection.
Uso: python exploratorio/knn.py [M]. Las piezas marcadas sólo se imprimen en pantalla."""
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
K = 15
t0 = time.time()
cords, _ = qc.load_data()
corpus = {k: f for k, f in qc.build_fichas(cords).items() if k[0] != "QU1001"}
h = qc.build_fichas(qc.huanuco_cords())[("QU1001", 1)]
CATS = [(a - 7, b - 6) for _, a, b, _, _ in qc.R6_CATEGORIAS]
NCU = np.array([b - a for a, b in CATS])


def base(perfil):
    p = np.asarray(perfil, float)
    return np.repeat(p / p.sum() * 1380 / NCU, NCU)


HUELLAS = {"huanuco": h.values[6:21], "plana": base([1] * 6), "decreciente": base([6, 5, 4, 3, 2, 1]),
           "invertida": base(qc.R6_PERFILES["invertido"]), "creciente": base(qc.R6_PERFILES["creciente"])}


def ventanas(values, codes):
    """Proporciones de las ventanas evaluables de R6 (mismos criterios que qc.r6_eval)."""
    starts = np.flatnonzero(np.r_[True, codes[1:] != codes[:-1]])
    if len(starts) < 6:
        return np.empty((0, 6))
    sums = np.add.reduceat(np.nan_to_num(values), starts)
    bad = np.add.reduceat((np.isnan(values) | (codes < 0)).astype(int), starts) > 0
    W, C = swv(sums, 6), swv(codes[starts], 6)
    tot = W.sum(1)
    ok = (~swv(bad, 6).any(1) & (tot > 0) & (C[:, 0] == C[:, 2]) & (C[:, 2] == C[:, 4])
          & (C[:, 1] == C[:, 3]) & (C[:, 3] == C[:, 5]))
    return W[ok] / tot[ok, None]


def proporciones(v):
    S = np.stack([v[..., a:b].sum(-1) for a, b in CATS], -1)
    return S / S.sum(-1, keepdims=True)


def copias(b, R, seed):
    rng = np.random.default_rng(seed)
    return proporciones(np.round(b[None, :] * rng.uniform(0.7, 1.3, (R, len(b)))))


def votos(Q, X, y):
    x2 = (X ** 2).sum(1)
    out = np.empty(len(Q))
    for i in range(0, len(Q), 500):
        q = Q[i:i + 500]
        d = (q ** 2).sum(1)[:, None] + x2[None] - 2 * q @ X.T
        out[i:i + len(q)] = y[np.argpartition(d, K - 1, axis=1)[:, :K]].sum(1)
    return out


def del_corpus(datos):
    qs, Ws = [], []
    for (q, _), f in corpus.items():
        w = ventanas(*datos(f))
        qs += [q] * len(w)
        Ws.append(w)
    return np.array(qs), np.concatenate(Ws)


H = proporciones(h.values[6:21])
assert np.allclose(H, qc._profiles(qc.R6_PERFILES["Huánuco"])[0])
neg = []
for s in range(1000, 1020):
    rng = np.random.default_rng(s)
    neg += [ventanas(*qc.r6_shuffle(f, "A", rng)) for f in corpus.values()]
neg = np.concatenate(neg)
NEG = {"dirichlet": np.random.default_rng(7).dirichlet(np.ones(6), 5000),
       "mezclas": neg[np.random.default_rng(7).choice(len(neg), 5000, replace=False)]}

MODELOS = {}
for nh, b in HUELLAS.items():
    Xp, Pn = copias(b, 5000, 1), copias(b, 5000, 2)
    for nn, Xn in NEG.items():
        X, y = np.r_[Xp, Xn], np.r_[np.ones(len(Xp)), np.zeros(len(Xn))]
        vp = votos(Pn, X, y)
        t = max(t for t in range(8, K + 1) if (vp >= t).mean() >= 0.95)
        MODELOS[(nh, nn)] = (X, y, proporciones(b), {"mayoría": (8, (vp >= 8).mean()), "calibrado": (t, (vp >= t).mean())})
assert all((votos(ventanas(h.values, h.codes), *MODELOS[("huanuco", nn)][:2]) >= K).any() for nn in NEG)

qs, Q = del_corpus(lambda f: (f.values, f.codes))
real, dmax = {}, {}
for (nh, nn), (X, y, prop, reglas) in MODELOS.items():
    v = votos(Q, X, y)
    for voto, (u, _) in reglas.items():
        m = v >= u
        real[(nh, nn, voto)] = len(set(qs[m]))
        dmax[(nh, nn, voto)] = 0.5 * np.abs(Q[m] - prop).sum(1).max() if m.any() else np.nan
        if nh == "huanuco":
            marc = sorted({(round(0.5 * np.abs(w - H).sum(), 3), q) for w, q in zip(Q[m], qs[m])})
            print(f"Huánuco, {nn}, voto {voto} ({u}/{K}): {len({q for _, q in marc})} piezas;",
                  ", ".join(f"{q} {d:.3f}" for d, q in marc))

rng, rng_c = np.random.default_rng(0), np.random.default_rng(1)
nulos = {k: [] for k in real}
ctrl = dict.fromkeys(real, 0)
for _ in range(M):
    qs, Q = del_corpus(lambda f: qc.r6_shuffle(f, "A", rng))
    wc = ventanas(*qc.r6_shuffle(h, "A", rng_c))
    for (nh, nn), (X, y, _, reglas) in MODELOS.items():
        v = votos(Q, X, y)
        vc = votos(wc, X, y) if len(wc) else np.zeros(0)
        for voto, (u, _) in reglas.items():
            nulos[(nh, nn, voto)].append(len(set(qs[v >= u])))
            ctrl[(nh, nn, voto)] += bool((vc >= u).any())

hv, hc = h.values[6:21], h.colors[6:21]
keys = list(corpus)
rng = np.random.default_rng(0)
iny = {k: [0, 0] for k in real if k[0] == "huanuco"}
for i in rng.choice(len(keys), 200, replace=False):
    f = corpus[keys[i]]
    p = int(rng.integers(0, len(f.values) + 1))
    v = np.insert(f.values, p, np.round(hv * rng.uniform(0.8, 1.2, len(hv))))
    c = qc.color_codes(np.insert(f.colors.astype(object), p, hc))
    for j, w in enumerate([ventanas(f.values, f.codes), ventanas(v, c)]):
        for nn in NEG:
            X, y, _, reglas = MODELOS[("huanuco", nn)]
            vt = votos(w, X, y) if len(w) else np.zeros(0)
            for voto, (u, _) in reglas.items():
                iny[("huanuco", nn, voto)][j] += bool((vt >= u).any())

filas = []
for k, obs in real.items():
    nh, nn, voto = k
    a = np.array(nulos[k])
    u, rec = MODELOS[(nh, nn)][3][voto]
    filas.append(dict(huella=nh, negativos=nn, voto=voto, votos_minimos=u, recall_copias=round(rec, 3),
                      N_real=obs, N_azar=round(a.mean(), 3), ic95_azar=str(np.quantile(a, [0.025, 0.975]).tolist()),
                      p=(1 + (a >= obs).sum()) / (M + 1), D_max_marcadas=round(dmax[k], 3),
                      control_positivo_p=(1 + ctrl[k]) / (M + 1) if nh == "huanuco" else np.nan,
                      inyeccion_sin_pct=iny[k][0] / 2 if k in iny else np.nan,
                      inyeccion_con_pct=iny[k][1] / 2 if k in iny else np.nan))

tab = pd.DataFrame(filas)
tab.to_csv(RAIZ / "resultados" / "exploratorio_knn.csv", index=False)
print(tab.round(3).to_string(index=False))
print(f"tiempo: {time.time() - t0:.0f} s")
