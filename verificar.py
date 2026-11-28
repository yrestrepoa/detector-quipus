"""verificar.py — Comprobaciones del motor:  python verificar.py
Cada bloque imprime lo que mide y lo comprueba con assert."""
import sys

import numpy as np
import pandas as pd

import quipu_core as qc

sys.stdout.reconfigure(encoding="utf-8")
T, TOLS = 2000, (0.05, 0.10, 0.20)

print("1. Caso sintético: una pieza con dos fichas, cada una con grupos [1000, 1000]")
syn = pd.DataFrame(dict(cord_id=["s1", "s2", "s3", "s4"], quipu_id="QS", record_index=[1, 1, 2, 2],
                        recorded_order=[1, 2, 1, 2], total_value=1000.0, okr_level=1, okr_group_id=[1, 2, 1, 2]))
fichas = qc.build_arrays(syn)
junta = qc.QuipuArrays("QS", np.full(4, 1000.0), np.array([1, 1, 2, 2]), np.arange(4), np.arange(4), syn.cord_id.values)
antes = bool(qc.ranking({("QS", 0): junta}).compatible.iloc[0])
ahora = bool(qc.ranking(fichas).compatible.iloc[0])
print(f"   fichas: {sorted(fichas)} | antes (pieza entera): compatible={antes} | ahora (por ficha): compatible={ahora}")
assert len(fichas) == 2 and antes and not ahora

cords, quipus = qc.load_data()
A = qc.build_arrays(cords)
inv = quipus.quipu_id

print("2. Corpus con «vacío = 0» (completo, 500 mezclas, semilla 0)")
g, _, piezas = qc.global_test(A, T, TOLS, "completo", 500, 0, vacios="cero", inventario=inv)
rank = qc.ranking(A, T, 0.10, "completo", vacios="cero")
comp = sorted(rank[rank.compatible & (rank.quipu_id != "QU1001")].quipu_id)
print(g.round(3).to_string(index=False))
print(f"   piezas evaluadas {piezas.evaluada.sum()} de {len(piezas)} | compatibles ±10%: {comp}")
print("   no evaluadas por motivo:", piezas[~piezas.evaluada].motivo.value_counts().to_dict())
assert piezas.evaluada.sum() == 520 and g.compatibles_reales[1] == 3 and abs(g.promedio_azar[1] - 5.57) <= 0.3
assert comp == ["QU0152", "QU0168", "QU0534"]

print("3. Modo estricto (un bloque con vacíos queda incompleto)")
g, _, piezas = qc.global_test(A, T, TOLS, "completo", 500, 0, vacios="estricto", inventario=inv)
rank = qc.ranking(A, T, 0.10, "completo", vacios="estricto")
comp = sorted(rank[rank.compatible & (rank.quipu_id != "QU1001")].quipu_id)
varias = {q for q, ri in A if ri > 1}
ev = set(piezas[piezas.evaluada].quipu_id)
print(g.round(3).to_string(index=False))
print(f"   piezas evaluables {len(ev)} = {len(ev - varias)} de una sola ficha + {len(ev & varias)} con varias fichas "
      f"{sorted(ev & varias)} | compatibles ±10%: {comp}")
print("   no evaluadas por motivo:", piezas[~piezas.evaluada].motivo.value_counts().to_dict())
assert len(ev - varias) == 76 and len(ev) == 79 and g.compatibles_reales[1] == 1 and comp == ["QU0152"]

print("4. Control positivo: QU1001 con los 7 grupos de la ficha (completo, 1.000 mezclas)")
qa = A[("QU1001", 1)]
sums = qc.group_sums(qa, qa.values[None, :])[0].tolist()
real, _, p = qc.permutation_test(qa, T, "completo", 1000, 0)
print(f"   grupos {qa.n_groups}: {sums} | error real {real:.0f} | p = {p:.3f}")
assert qa.n_groups == 7 and sums == [800, 700, 800, 580, 148, 500, 500] and abs(p - 0.50) <= 0.05

print("5. Regla de seis categorías (R6): estructura")
t = qc.r6_table(qc.build_fichas(cords))
h = t[t.quipu_id == "QU1001"].iloc[0]
c = t[t.quipu_id != "QU1001"]
n = c.estado.value_counts().reindex(qc.R6_ESTADOS).tolist()
print(f"   QU1001: D = {h.D:.3f} en las cuerdas {h.orden_ini:.0f}–{h.orden_fin:.0f}")
print(f"   {len(c)} fichas del corpus: {dict(zip(qc.R6_ESTADOS, n))}")
assert h.D == 0 and (h.orden_ini, h.orden_fin) == (7, 21)
assert len(c) == 587 and n[0] == 154 and n[1] == 156 and n[2] + n[3] == 277 and n[3] == 61

print("6. Calibración de δ sólo con Huánuco (ruido ±30 %, 5.000 copias, semilla 0)")
delta, tabla, d = qc.calibrate_delta()
print(tabla.to_string(index=False), f"\n   δ = {delta} | percentil 95 de D = {np.percentile(d, 95):.3f}")
assert delta == qc.R6_DELTA == 0.10

print("7. resultados/*.csv (python quipu_core.py) coincide con el motor en el orden real")
res = pd.read_csv(qc.RESULTADOS / "r6_resumen.csv")
fichas_csv = pd.read_csv(qc.RESULTADOS / "r6_fichas.csv")
H = qc._profiles(list(qc.R6_PERFILES.values()))
Dr, ev, _ = qc.r6_pass(qc.build_fichas(cords), H, lambda f: (f.values, f.codes))
for _, r in res[res.control == "A"].iterrows():
    assert r.real == (Dr[:, list(qc.R6_PERFILES).index(r.perfil)] <= r.delta).sum(), (r.perfil, r.delta)
assert np.allclose(fichas_csv.D, t.D, rtol=1e-5) and ev == 61
main = res[(res.control == "A") & (res.perfil == "Huánuco") & (res.delta == qc.R6_DELTA)].iloc[0]
print(f"   piezas con D ≤ {qc.R6_DELTA}: real {main.real:.0f} | mezclas {main.media_azar:.2f} "
      f"(IC 95 % {main.ic95_inf:.0f}–{main.ic95_sup:.0f}) | p = {main.p_exceso:.3f}")

print("\nTodo OK")
