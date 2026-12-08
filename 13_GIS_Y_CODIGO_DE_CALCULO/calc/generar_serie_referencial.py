"""
SERIE REFERENCIAL DE CAUDALES MEDIOS DIARIOS — río Sandia en la captación.

Método: regionalización lluvia–escorrentía  Q = C·P·A / 31.536e6  [m3/s]
  + régimen mensual típico de vertiente oriental (lluvias dic–mar, estiaje jun–set)
  + variabilidad interanual (lognormal)
  + fluctuación diaria autocorrelacionada AR(1) en escala logarítmica
  + crecidas de corta duración en época de lluvias.

Es una serie de TRABAJO (no observada). Reemplazar por la serie oficial
ANA-SNIRH / SENAMHI con el mismo formato: fecha,Q_m3s
"""
import numpy as np
import pandas as pd
from pathlib import Path

A_KM2, P_MM, C_ESC = 410.0, 950.0, 0.50
COEF = [1.95, 2.15, 1.85, 1.22, 0.65, 0.45, 0.38, 0.36, 0.40, 0.55, 0.80, 1.24]
SIG_ANUAL, SIG_DIA, PHI = 0.18, 0.30, 0.90
SEMILLA = 2026


def main():
    q_med = C_ESC * (P_MM / 1000) * (A_KM2 * 1e6) / 31.536e6
    rng = np.random.default_rng(SEMILLA)
    fechas = pd.date_range("2005-01-01", "2024-12-31", freq="D")
    # régimen suavizado día a día (interpolación de coeficientes mensuales a mitad de mes)
    doy = fechas.dayofyear.values
    mid = np.array([15, 46, 74, 105, 135, 166, 196, 227, 258, 288, 319, 349])
    reg = np.interp(doy, np.r_[mid - 365, mid, mid + 365], np.tile(COEF, 3))
    f_an = {a: rng.lognormal(-SIG_ANUAL**2 / 2, SIG_ANUAL) for a in fechas.year.unique()}
    fa = np.array([f_an[a] for a in fechas.year])
    # AR(1) en log, varianza estacionaria SIG_DIA^2 (mayor en lluvias)
    e = np.zeros(len(fechas))
    for i in range(1, len(e)):
        e[i] = PHI * e[i - 1] + rng.normal(0, SIG_DIA * np.sqrt(1 - PHI**2))
    humedo = np.isin(fechas.month, [12, 1, 2, 3])
    escala = np.where(humedo, 1.0, 0.45)
    q = q_med * reg * fa * np.exp(escala * e - (escala * SIG_DIA) ** 2 / 2)
    # crecidas (pulsos con recesión exponencial), sólo dic–mar
    n_ev = rng.poisson(6 * 20)
    for _ in range(n_ev):
        i0 = rng.choice(np.where(humedo)[0])
        pico = q_med * rng.gamma(2.0, 1.1)
        k = np.arange(0, 12)
        idx = i0 + k
        idx = idx[idx < len(q)]
        q[idx] += pico * np.exp(-k[: len(idx)] / 2.0)
    # recalibrar a la media regionalizada
    q *= q_med / q.mean()
    out = Path(__file__).resolve().parent.parent / "datos" / "caudales_diarios.csv"
    pd.DataFrame({"fecha": fechas.strftime("%Y-%m-%d"), "Q_m3s": q.round(3)}).to_csv(out, index=False)
    print(f"Q medio = {q.mean():.3f} m3/s  máx = {q.max():.1f}  mín = {q.min():.2f} -> {out}")


if __name__ == "__main__":
    main()
