"""Análisis 5: hipótesis etnohistóricas de administración decimal inca (plan fijado antes de correr,
2026-11-28 13:40; ver README). Uso: python exploratorio/etnohistoria.py [M]
H1 unidad común por grupo · H2 razones enteras pequeñas · H3 subtotales redondos ·
H4 mitades recto/verso (edición Large) · H5 rango por grupos."""
import hashlib
import sys
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
import pandas as pd

import quipu_core as qc

M = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
LARGE = {"okr_cord.csv": ("okr", "e74468e8164b039b7c8649e4f1dd3dbe36fb1de2f29acde6126035da2720e836"),
         "as1_as9_cord.csv": ("as1_as9", "7b4c9c45a79be237ab30546cb7810ad38815139b36ce2832a6e4bcb5c258de2e")}


def large_table(name):
    """Tabla de cuerdas de la edición Large (mismo commit fijo), verificada con SHA-256."""
    src, sha = LARGE[name]
    path = qc.DATA_DIR / name
    if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest() != sha:
        url = f"https://raw.githubusercontent.com/open-quipu/quipus/{qc.COMMIT}/large/csv/{name}"
        with urllib.request.urlopen(url, timeout=120) as r:
            raw = r.read()
        if hashlib.sha256(raw).hexdigest() != sha:
            raise RuntimeError(f"La suma SHA-256 de {name} no coincide con la oficial")
        path.write_bytes(raw)
    t = pd.read_csv(path, encoding="utf-8-sig", usecols=["CORD_ID", "ATTACHMENT_TYPE"], low_memory=False)
    return pd.Series(t.ATTACHMENT_TYPE.values, index=src + ":cord:" + t.CORD_ID.astype(str))


cords, quipus = qc.load_data()
F = qc.build_fichas(cords)
p = cords[cords.okr_level == 1].sort_values(["quipu_id", "record_index", "recorded_order", "cord_id"])
G = {(q, int(ri)): d.okr_group_id.values.astype(float) for (q, ri), d in p.groupby(["quipu_id", "record_index"], sort=True)}
att_map = pd.concat([large_table(n) for n in LARGE])
ATT = {k: pd.Series(f.cord_ids).map(att_map).map({"R": 1, "V": 2}).fillna(0).astype(int).values for k, f in F.items()}
keys = [k for k in F if k[0] != "QU1001"]
HU = ("QU1001", 1)
print(f"fichas: {len(keys)} | colgantes con R/V: {sum(int((ATT[k] > 0).sum()) for k in keys)}")


def runs(g):
    """(inicio, fin) de cada racha contigua con el mismo okr_group_id conocido."""
    out, s = [], 0
    for i in range(1, len(g) + 1):
        if i == len(g) or g[i] != g[s] or np.isnan(g[i]):
            if not np.isnan(g[s]):
                out.append((s, i))
            s = i
    return out


# ------------------------------------------------------------------ estadísticos por ficha
def h1(v, g, unidades=(10, 20, 40)):
    out = np.zeros(len(unidades))
    for a, b in runs(g):
        x = v[a:b]
        if b - a >= 3 and not np.isnan(x).any():
            out += [np.all(x % u == 0) for u in unidades]
    return out


def h2(v):
    a, b = v[:-1], v[1:]
    ok = ~np.isnan(a) & ~np.isnan(b) & (a != b)
    mx, mn = np.maximum(a[ok], b[ok]), np.minimum(a[ok], b[ok])
    return int(((mx % mn == 0) & np.isin(mx // mn, [2, 3, 4, 5, 10])).sum())


def h3(v, g):
    n = n2 = 0
    for a, b in runs(g):
        x = v[a:b]
        if b - a >= 2 and not np.isnan(x).any() and x.sum() >= 100 and x.sum() % 100 == 0:
            n += 1
            n2 += bool(np.any(x % 100 != 0))
    return np.array([n, n2])


def h4(v, g, att):
    k = np.flatnonzero(att > 0)
    s = att[k]
    sw = s[1:] != s[:-1]
    gi, gj = g[k[:-1]], g[k[1:]]
    at_bnd = sw & ~np.isnan(gi) & ~np.isnan(gj) & (gi != gj)
    val = ~np.isnan(v[k])
    sr, sv = v[k][val & (s == 1)].sum(), v[k][val & (s == 2)].sum()
    imb = abs(sr - sv) / (sr + sv) if sr + sv > 0 else np.nan
    return int(sw.sum()), imb, int(at_bnd.sum())


def group_totals(v, g):
    return [v[a:b].sum() for a, b in runs(g) if not np.isnan(v[a:b]).any()]


def spearman_idx(t):
    t = np.asarray(t, float)
    if len(t) < 3 or t.min() == t.max():
        return np.nan
    r = pd.Series(t).rank().values
    return float(np.corrcoef(np.arange(len(t)), r)[0, 1])


# ------------------------------------------------------------------ mezclas
def perm_A(v, rng):
    return v[rng.permutation(len(v))]


def perm_L(v, rng, w=4):
    out = v.copy()
    for s in range(0, len(v), w):
        out[s:s + w] = v[s:s + w][rng.permutation(len(v[s:s + w]))]
    return out


def p_one(real, null, mayor=True):
    null = np.asarray(null)
    return (1 + ((null >= real) if mayor else (null <= real)).sum()) / (len(null) + 1)


def summarize(name, real, null, mayor, nota=""):
    null = np.asarray(null, float)
    return dict(hipotesis=name, real=real, media_azar=null.mean(), ic95_inf=np.percentile(null, 2.5),
                ic95_sup=np.percentile(null, 97.5), prediccion="más" if mayor else "menos",
                p=p_one(real, null, mayor), nota=nota)


filas = []
# H1 y H3: control A (mismas mezclas)
rng = np.random.default_rng(0)
r1 = sum(h1(F[k].values, G[k]) for k in keys)
r3 = sum(h3(F[k].values, G[k]) for k in keys)
n1, n3 = [], []
for _ in range(M):
    sh = {k: perm_A(F[k].values, rng) for k in keys}
    n1.append(sum(h1(sh[k], G[k]) for k in keys))
    n3.append(sum(h3(sh[k], G[k]) for k in keys))
n1, n3 = np.array(n1), np.array(n3)
for j, u in enumerate((10, 20, 40)):
    filas.append(summarize(f"H1 grupos con todos sus valores múltiplos de {u}", r1[j], n1[:, j], True,
                           "primaria" if u == 10 else "secundaria"))
filas.append(summarize("H3 grupos que suman un múltiplo de 100", r3[0], n3[:, 0], True, "primaria"))
filas.append(summarize("H3 ídem, con alguna parte no múltiplo de 100", r3[1], n3[:, 1], True, "secundaria"))
print("H1/H3 listo")

# H2: control L (primario) y A (secundario)
r2 = sum(h2(F[k].values) for k in keys)
for ctrl, fn, nota in (("L", perm_L, "primaria"), ("A", perm_A, "secundaria")):
    rng = np.random.default_rng(0)
    n2 = [sum(h2(fn(F[k].values, rng)) for k in keys) for _ in range(M)]
    filas.append(summarize(f"H2 pares vecinos en razón 2, 3, 4, 5 o 10 (control {ctrl})", r2, n2, True, nota))
print("H2 listo")

# H4: fichas con >= 3 R y >= 3 V; se permutan las etiquetas R/V
k4 = [k for k in keys if (ATT[k] == 1).sum() >= 3 and (ATT[k] == 2).sum() >= 3]
real4 = [h4(F[k].values, G[k], ATT[k]) for k in k4]
rng = np.random.default_rng(0)
null4 = []
for _ in range(M):
    res = []
    for k in k4:
        a = ATT[k].copy()
        kk = np.flatnonzero(a > 0)
        a[kk] = a[kk][rng.permutation(len(kk))]
        res.append(h4(F[k].values, G[k], a))
    null4.append(res)
sw_r = sum(r[0] for r in real4)
imb_r = np.nanmean([r[1] for r in real4])
bnd_r = sum(r[2] for r in real4) / max(sw_r, 1)
sw_n = [sum(r[0] for r in x) for x in null4]
imb_n = [np.nanmean([r[1] for r in x]) for x in null4]
bnd_n = [sum(r[2] for r in x) / max(sum(r[0] for r in x), 1) for x in null4]
filas.append(summarize(f"H4a cambios recto↔verso ({len(k4)} fichas)", sw_r, sw_n, False, "primaria"))
filas.append(summarize("H4b desequilibrio |ΣR − ΣV|/(ΣR + ΣV)", imb_r, imb_n, False, "primaria"))
filas.append(summarize("H4c cambios R↔V en límite de grupo (fracción)", bnd_r, bnd_n, True, "secundaria"))
print("H4 listo")

# H5: totales de grupo decrecientes; se permuta el orden de los totales
tot = {k: group_totals(F[k].values, G[k]) for k in keys}
k5 = [k for k in keys if not np.isnan(spearman_idx(tot[k]))]
r5 = np.mean([spearman_idx(tot[k]) for k in k5])
rng = np.random.default_rng(0)
n5 = [np.mean([spearman_idx(np.asarray(tot[k])[rng.permutation(len(tot[k]))]) for k in k5]) for _ in range(M)]
filas.append(summarize(f"H5 ρ posición-total de grupo ({len(k5)} fichas)", r5, n5, False, "primaria"))
print("H5 listo")

tab = pd.DataFrame(filas)
prim = tab[tab.nota == "primaria"].sort_values("p")
run, holm = 0.0, {}
for i, ix in enumerate(prim.index):
    run = max(run, min(1.0, prim.loc[ix, "p"] * (len(prim) - i)))
    holm[ix] = run
tab["holm"] = pd.Series(holm)

# control positivo con QU1001 donde aplica
v, g = F[HU].values, G[HU]
rng = np.random.default_rng(0)
hu = [("H2 (control L)", h2(v), [h2(perm_L(v, rng)) for _ in range(M)], True),
      ("H3", h3(v, g)[0], [h3(perm_A(v, rng), g)[0] for _ in range(M)], True)]
th = group_totals(v, g)
hu.append(("H5", spearman_idx(th), [spearman_idx(np.asarray(th)[rng.permutation(len(th))]) for _ in range(M)], False))
hu.append(("H1 (múltiplos de 10)", h1(v, g)[0], [h1(perm_A(v, rng), g)[0] for _ in range(M)], True))
hut = pd.DataFrame([dict(hipotesis=n, QU1001=r, media_azar=np.nanmean(x), p=p_one(r, np.nan_to_num(x, nan=0.0), m))
                    for n, r, x, m in hu])

pd.set_option("display.width", 220)
print("\n", tab.round(4).to_string(index=False))
print("\nQU1001 (control positivo)\n", hut.round(4).to_string(index=False))
pd.concat([tab.assign(fuente="corpus"), hut.assign(fuente="QU1001")]).to_csv(
    RAIZ / "resultados" / "exploratorio_etnohistoria.csv", index=False)
