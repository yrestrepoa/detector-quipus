"""Poder por inyección según el ruido: sensibilidad posterior al resultado principal (2026-11-29).
Inserta las cuerdas 7–21 de Huánuco en 200 fichas del corpus (qc.r6_injection, semilla 0) con ruido de
0 a ±30 % y cuenta las detectadas (D ≤ δ = 0,10), separando las copias que se funden por color con sus
vecinas de las que no. Uso: python exploratorio/poder.py"""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.stdout.reconfigure(encoding="utf-8")
import pandas as pd

import quipu_core as qc

cords, _ = qc.load_data()
fichas = qc.build_fichas(cords)

filas = []
for ruido in (0.0, 0.10, 0.20, 0.30):
    iny = qc.r6_injection(fichas, n=200, ruido=ruido, seed=0)
    det = iny.D_con <= qc.R6_DELTA
    une = iny.se_une_a_vecinas
    filas.append(dict(ruido=ruido, detectadas_pct=round(100 * det.mean(), 1),
                      sin_fundirse_pct=round(100 * det[~une].mean(), 1), n_sin_fundirse=int((~une).sum()),
                      fundidas_pct=round(100 * det[une].mean(), 1), n_fundidas=int(une.sum()),
                      sin_inyeccion_pct=round(100 * (iny.D_sin <= qc.R6_DELTA).mean(), 1)))

tab = pd.DataFrame(filas)
tab.to_csv(RAIZ / "resultados" / "exploratorio_poder.csv", index=False)
print(tab.to_string(index=False))
