"""Sensibilidad G6: las seis categorías locales de Huánuco delimitadas por grupos registrados
(okr_group_id) en vez de tramos de color. Plan fijado antes de correr, 2026-11-28 noche; ver README.
Ventana = 6 grupos seguidos sin vacíos; D = variación total frente a 360/440/240/180/40/120.
Nulo: mezcla de colgantes dentro de la ficha conservando los tamaños de grupo. Especificidad: perfil plano.
Uso: python exploratorio/g6.py [M]. Las piezas más cercanas sólo se imprimen en pantalla."""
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
DELTAS = [0.10, 0.15, 0.20]
PERFILES = {"huanuco": np.array([360, 440, 240, 180, 40, 120], float) / 1380,
            "plano": np.full(6, 1 / 6)}
t0 = time.time()
cords, _ = qc.load_data()
p = cords[cords.okr_level == 1].sort_values(["quipu_id", "record_index", "recorded_order", "cord_id"])


def d_min(vals, starts, perfil):
    """D mínima entre las ventanas evaluables de cada fila de vals (inf si ninguna)."""
    s = np.add.reduceat(np.nan_to_num(vals), starts, axis=1)
    vacio = np.add.reduceat(np.isnan(vals).astype(int), starts, axis=1) > 0
    W, V = swv(s, 6, axis=1), swv(vacio, 6, axis=1).any(-1)
    tot = W.sum(-1)
    with np.errstate(invalid="ignore", divide="ignore"):
        d = 0.5 * np.abs(W / tot[..., None] - perfil).sum(-1)
    return np.where(V | (W <= 0).any(-1), np.inf, d).min(-1)


fichas = []
for (q, ri), d in p.groupby(["quipu_id", "record_index"], sort=True):
    g = d.okr_group_id.fillna(-1e9).to_numpy()
    starts = np.flatnonzero(np.r_[True, g[1:] != g[:-1]])
    if d.okr_group_id.notna().any() and len(starts) >= 6:
        fichas.append((q, d.total_value.to_numpy(float), starts))
control = next(f for f in fichas if f[0] == "QU1001")
fichas = [f for f in fichas if f[0] != "QU1001"]
piezas = sorted({f[0] for f in fichas})
pidx = {q: i for i, q in enumerate(piezas)}
print(f"fichas con 6 o más grupos: {len(fichas)} ({len(piezas)} piezas)")

filas = []
for nombre, perfil in PERFILES.items():
    rng = np.random.default_rng(0)
    real = np.full(len(piezas), np.inf)
    azar = np.full((M, len(piezas)), np.inf)
    for q, v, st in fichas:
        i = pidx[q]
        real[i] = min(real[i], d_min(v[None, :], st, perfil)[0])
        orden = np.argsort(rng.random((M, len(v))), axis=1)
        azar[:, i] = np.minimum(azar[:, i], d_min(v[orden], st, perfil))
    d_hq = d_min(control[1][None, :], control[2], perfil)[0]
    for delta in DELTAS:
        obs = int((real <= delta).sum())
        nul = (azar <= delta).sum(1)
        filas.append(dict(perfil=nombre, delta=delta, N_real=obs, N_azar=round(nul.mean(), 3),
                          ic95_azar=str(np.quantile(nul, [0.025, 0.975]).tolist()),
                          p=(1 + (nul >= obs).sum()) / (M + 1),
                          piezas_evaluables_real=int(np.isfinite(real).sum()),
                          piezas_evaluables_azar=round(np.isfinite(azar).sum(1).mean(), 1),
                          D_QU1001=round(d_hq, 3)))
    if nombre == "huanuco":
        cerca = sorted((real[i], q) for q, i in pidx.items() if np.isfinite(real[i]))[:5]
        print("piezas más cercanas a Huánuco (D):", ", ".join(f"{q} {d:.3f}" for d, q in cerca))

tab = pd.DataFrame(filas)
tab.to_csv(RAIZ / "resultados" / "exploratorio_g6.csv", index=False)
print(tab.round(3).to_string(index=False))
print(f"tiempo: {time.time() - t0:.0f} s")
