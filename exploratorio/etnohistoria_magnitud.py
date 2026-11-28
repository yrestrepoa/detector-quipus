"""Comprobación post hoc de H1 y H3 (agregada DESPUÉS de fijar el plan): ¿el exceso de grupos
«redondos» se debe sólo a que las magnitudes se agrupan? Se mezclan los valores sólo entre
cuerdas de la misma clase de magnitud (1–9, 10–99, 100–999, 1.000+) dentro de la ficha.
Uso: python exploratorio/etnohistoria_magnitud.py [M]"""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
import pandas as pd

import quipu_core as qc

M = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
cords, _ = qc.load_data()
F = qc.build_fichas(cords)
p = cords[cords.okr_level == 1].sort_values(["quipu_id", "record_index", "recorded_order", "cord_id"])
G = {(q, int(ri)): d.okr_group_id.values.astype(float) for (q, ri), d in p.groupby(["quipu_id", "record_index"], sort=True)}
keys = [k for k in F if k[0] != "QU1001"]


def runs(g):
    out, s = [], 0
    for i in range(1, len(g) + 1):
        if i == len(g) or g[i] != g[s] or np.isnan(g[i]):
            if not np.isnan(g[s]):
                out.append((s, i))
            s = i
    return out


RUNS = {k: runs(G[k]) for k in keys}


def stats(v, rr):
    h1 = h3 = h3b = 0
    for a, b in rr:
        x = v[a:b]
        if np.isnan(x).any():
            continue
        if b - a >= 3:
            h1 += np.all(x % 10 == 0)
        if b - a >= 2 and x.sum() >= 100 and x.sum() % 100 == 0:
            h3 += 1
            h3b += bool(np.any(x % 100 != 0))
    return np.array([h1, h3, h3b])


def perm_mag(v, rng):
    out = v.copy()
    cls = np.digitize(np.nan_to_num(v, nan=-1), [0, 10, 100, 1000])  # 0 = vacío
    for c in np.unique(cls):
        idx = np.flatnonzero(cls == c)
        out[idx] = v[idx][rng.permutation(len(idx))]
    return out


real = sum(stats(F[k].values, RUNS[k]) for k in keys)
rng = np.random.default_rng(0)
null = np.array([sum(stats(perm_mag(F[k].values, rng), RUNS[k]) for k in keys) for _ in range(M)])
filas = []
for j, n in enumerate(["H1 múltiplos de 10 (control por magnitud)", "H3 suma múltiplo de 100 (control por magnitud)",
                       "H3 ídem con alguna parte no múltiplo de 100 (control por magnitud)"]):
    filas.append(dict(hipotesis=n, real=real[j], media_azar=null[:, j].mean(),
                      ic95_inf=np.percentile(null[:, j], 2.5), ic95_sup=np.percentile(null[:, j], 97.5),
                      p=(1 + (null[:, j] >= real[j]).sum()) / (M + 1)))
tab = pd.DataFrame(filas)
print(tab.round(4).to_string(index=False))
tab.to_csv(RAIZ / "resultados" / "exploratorio_etnohistoria_magnitud.csv", index=False)
