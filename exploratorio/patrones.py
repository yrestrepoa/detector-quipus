"""Análisis exploratorio 3 (plan fijado antes de correr, 2026-11-28 12:50; ver README).
Uso: python exploratorio/patrones.py
Descubrimiento en la mitad D, confirmación en la mitad C con Holm."""
import sys
import time

from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
import pandas as pd

import quipu_core as qc

t0 = time.time()
cords, _ = qc.load_data()
F = qc.build_fichas(cords)
p = cords[cords.okr_level == 1].sort_values(["quipu_id", "record_index", "recorded_order", "cord_id"])
G = {(q, int(ri)): d.okr_group_id.values.astype(float) for (q, ri), d in p.groupby(["quipu_id", "record_index"], sort=True)}
DATA = {k: (F[k].values.astype(float), F[k].codes.astype(np.int64), G[k]) for k in F}

piezas = sorted({q for q, _ in F if q != "QU1001"})
perm = np.random.default_rng(0).permutation(len(piezas))
mitad_D = {piezas[i] for i in perm[: len(piezas) // 2]}
KD = [k for k in F if k[0] in mitad_D]
KC = [k for k in F if k[0] != "QU1001" and k[0] not in mitad_D]
print(f"piezas: D {len(mitad_D)} / C {len(piezas) - len(mitad_D)} | fichas: D {len(KD)} / C {len(KC)}")


# ------------------------------------------------------------ utilidades
def avg_rank(x):
    return pd.Series(x).rank(method="average").values


def sum_cords(v):
    """Índices de cuerdas que valen la suma de 2–12 colgantes contiguas (antes o después)."""
    n = len(v)
    vv = np.nan_to_num(v)
    cs = np.r_[0.0, np.cumsum(vv)]
    cn = np.r_[0, np.cumsum(np.isnan(v))]
    before, after = np.zeros(n, bool), np.zeros(n, bool)
    idx = np.arange(n)
    for k in range(2, 13):
        # sumandos después de i: i+1 .. i+k
        ok = idx + k < n
        i = idx[ok]
        s = cs[i + k + 1] - cs[i + 1]
        m = (cn[i + k + 1] - cn[i + 1] == 0) & ~np.isnan(v[i]) & (s == v[i])
        before[i[m]] = True
        # sumandos antes de i: i-k .. i-1
        ok = idx - k >= 0
        i = idx[ok]
        s = cs[i] - cs[i - k]
        m = (cn[i] - cn[i - k] == 0) & ~np.isnan(v[i]) & (s == v[i])
        after[i[m]] = True
    return before, after


def label_cohesion(v, labels):
    """(media |Δlog| entre pares de distinta etiqueta) − (media entre pares de igual etiqueta)."""
    ok = ~np.isnan(v) & (labels >= 0) if labels.dtype.kind == "i" else ~np.isnan(v) & ~np.isnan(labels)
    return v[ok], labels[ok]


# ------------------------------------------------------------ estadísticos (por ficha → (num, den))
def c1(v, c, g):
    b, a = sum_cords(v)
    keep = ~np.isnan(v) & ~b & ~a
    if keep.sum() < 6:
        return None
    pos, val = np.flatnonzero(keep), v[keep]
    rp, rv = avg_rank(pos), avg_rank(val)
    if rv.std() == 0:
        return None
    return (np.corrcoef(rp, rv)[0, 1], 1)


def c2(v, c, g):
    b, a = sum_cords(v)
    return (b.sum() - a.sum(), b.sum() + a.sum())


def c5(v, c, g):
    if len(v) < 8:
        return None
    first = (v[0] == v[1]) and not np.isnan(v[0])
    last = (v[-1] == v[-2]) and not np.isnan(v[-1])
    return (int(first) + int(last), 1)


def c6(v, c, g):
    r = ~np.isnan(v) & (np.nan_to_num(v) % 10 == 0)
    return (int((r[:-1] & r[1:]).sum()), 1)


def c7(v, c, g):
    st = np.flatnonzero(np.r_[True, c[1:] != c[:-1]])
    rc = c[st]
    if len(rc) < 4:
        return (0, 1)
    m = (rc[:-3] == rc[2:-1]) & (rc[1:-2] == rc[3:]) & (rc[:-3] >= 0) & (rc[1:-2] >= 0)
    return (int(m.sum()), 1)


def c8(v, c, g):
    if np.isnan(v).any() or len(v) < 2:
        return None
    bnd = np.flatnonzero(g[1:] != g[:-1]) + 1
    if len(bnd) == 0:
        return None
    tot = v.sum()
    if tot <= 0:
        return None
    L = np.cumsum(v)[bnd - 1]
    return (np.min(np.abs(2 * L - tot)) / tot, 1)


def shuffle_A(v, c, g, rng):
    pp = rng.permutation(len(v))
    return v[pp], c[pp], g


def aggregate(results, kind):
    r = [x for x in results if x is not None]
    if kind == "sum":
        return sum(x[0] for x in r)
    if kind == "ratio":
        den = sum(x[1] for x in r)
        return sum(x[0] for x in r) / den if den else np.nan
    return float(np.mean([x[0] for x in r]))  # "mean"


SIMPLE = {"C1 tendencia sin sumas": (c1, "mean"), "C2 suma antes/después": (c2, "ratio"),
          "C5 pares iguales inicio/fin": (c5, "sum"), "C6 redondos vecinos": (c6, "sum"),
          "C7 alternancia A-B-A-B": (c7, "sum"), "C8 mitades equilibradas": (c8, "mean")}


def run_simple(keys, fn, kind, M, seed):
    real = aggregate([fn(*DATA[k]) for k in keys], kind)
    rng = np.random.default_rng(seed)
    null = np.array([aggregate([fn(*shuffle_A(*DATA[k], rng)) for k in keys], kind) for _ in range(M)])
    return real, null


# cohesión por etiqueta (C3 color, C4 grupo): Δ fijo, se permutan las etiquetas
def prep_cohesion(keys, which):
    out = []
    for k in keys:
        v, c, g = DATA[k]
        lab = c if which == "color" else g
        ok = ~np.isnan(v) & ((lab >= 0) if which == "color" else ~np.isnan(lab))
        if ok.sum() < 4:
            continue
        lv = np.log(v[ok])
        D = np.abs(lv[:, None] - lv[None, :])
        codes = pd.factorize(lab[ok])[0]
        if codes.max() == 0 or codes.max() == ok.sum() - 1:
            continue
        out.append((D, codes, D.sum() / 2, ok.sum()))
    return out


def cohesion_stat(items, rng=None):
    vals = []
    for D, codes, tot, n in items:
        cd = codes if rng is None else codes[rng.permutation(n)]
        O = np.eye(cd.max() + 1)[cd]
        same = ((D @ O) * O).sum() / 2
        cnt = np.bincount(cd)
        ns = (cnt * (cnt - 1) / 2).sum()
        nd = n * (n - 1) / 2 - ns
        if ns > 0 and nd > 0:
            vals.append((tot - same) / nd - same / ns)
    return float(np.mean(vals))


def run_cohesion(keys, which, M, seed):
    items = prep_cohesion(keys, which)
    rng = np.random.default_rng(seed)
    return cohesion_stat(items), np.array([cohesion_stat(items, rng) for _ in range(M)])


def p_two(real, null):
    c = null.mean()
    return (1 + (np.abs(null - c) >= abs(real - c) - 1e-12).sum()) / (len(null) + 1)


def run_all(keys, M, seed, names=None):
    rows = []
    tests = list(SIMPLE) + ["C3 color-magnitud", "C4 grupo-magnitud"]
    for name in tests:
        if names is not None and name not in names:
            continue
        if name.startswith("C3"):
            real, null = run_cohesion(keys, "color", M, seed)
        elif name.startswith("C4"):
            real, null = run_cohesion(keys, "grupo", M, seed)
        else:
            fn, kind = SIMPLE[name]
            real, null = run_simple(keys, fn, kind, M, seed)
        rows.append(dict(candidato=name, real=real, media_azar=null.mean(), ic95_inf=np.percentile(null, 2.5),
                         ic95_sup=np.percentile(null, 97.5), direccion="↑" if real > null.mean() else "↓",
                         p=p_two(real, null)))
        print(f"   {name}: real {real:.4f} | azar {null.mean():.4f} | p {rows[-1]['p']:.3f} ({time.time() - t0:.0f}s)")
    return pd.DataFrame(rows)


pd.set_option("display.width", 200)
print("\n== DESCUBRIMIENTO (mitad D, M = 200)")
dD = run_all(KD, 200, 0)
sel = list(dD[dD.p < 0.05].candidato)
print("seleccionados:", sel)

print("\n== CONFIRMACIÓN (mitad C, M = 1.000)")
dC = run_all(KC, 1000, 1, set(sel))
dC = dC.merge(dD[["candidato", "direccion"]].rename(columns={"direccion": "dir_D"}), on="candidato")
order = dC.sort_values("p").index
run, holm = 0.0, {}
for i, ix in enumerate(order):
    run = max(run, min(1.0, dC.loc[ix, "p"] * (len(order) - i)))
    holm[ix] = run
dC["holm"] = pd.Series(holm)
dC["confirmado"] = (dC.holm < 0.05) & (dC.direccion == dC.dir_D)

print("\n== QU1001 (M = 1.000): ¿Huánuco tiene el patrón?")
dH = run_all([("QU1001", 1)], 1000, 2, set(sel))

print("\nDESCUBRIMIENTO\n", dD.round(4).to_string(index=False))
print("\nCONFIRMACIÓN\n", dC.round(4).to_string(index=False))
print("\nQU1001\n", dH.round(4).to_string(index=False))
pd.concat([dD.assign(fase="descubrimiento"), dC.assign(fase="confirmación"), dH.assign(fase="QU1001")]).to_csv(
    RAIZ / "resultados" / "exploratorio_patrones.csv", index=False)
print(f"total {time.time() - t0:.0f}s")
