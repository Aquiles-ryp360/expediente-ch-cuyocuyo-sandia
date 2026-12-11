"""
COMPARACIÓN C vs D con la hidrología de la fase 2. Para cada alternativa, conducción y escenario busca el Qd de mayor VAN.
Costos: presupuesto del expediente (Vol. 08) reescalado. Son REFERENCIALES: sirven para comparar, no para decidir una inversión.
"""
import json, math, re
from pathlib import Path
import numpy as np, pandas as pd
B = Path(__file__).resolve().parent.parent; R0 = json.load(open(B / "resultados/fase2_base_presupuesto.json"))   # costo directo por grupo del diseño original (MUS$)
Q = pd.read_csv(B / "datos/caudales_fase2_escenarios.csv", parse_dates=["fecha"]).set_index("fecha")
TR = {(t["alt"], t["margen"]): t for t in json.load(open(B / "resultados/fase2_trazos.json"))}; HID = json.load(open(B / "resultados/fase2_hidrologia.json"))
g, TASA, VIDA, OM, PRECIO = 9.81, .12, 30, .02, 56.5
# --- supuestos de esta comparación ---
F_LADERA = 1.5            # canal en ladera > 70 %: muros, cobertura total y estabilización
US_TUNEL = 2500.0         # US$/m, sección mínima ~2.2 x 2.5 m (SUPUESTO, sin cotización)
F_LT = 1.2                # desarrollo de la línea sobre la distancia recta a Ananea
KM_LT = {"C": 33.6, "D": 36.0}; LR = {"C": 4160., "D": 6520.}   # recta a Ananea (pueblo); recta captación-casa de máquinas (túnel)
HB = {"C": 300., "D": 475.}; crf = TASA * (1 + TASA) ** VIDA / ((1 + TASA) ** VIDA - 1)
eta_t = lambda x: np.where(x < .10, 0, .89 - .12 * (1 - np.clip(x, 0, 1)) ** 3)


def caso(a, cond, esc, Qd, precio=PRECIO, lt=True):
    s = Q[esc]; qm = s.groupby(s.index.month).mean().values; d = (s - .15 * qm[s.index.month - 1]).clip(lower=0).values; H = HB[a]
    if cond == "túnel": Lc, Lt = LR[a] - 350, math.hypot(350, H)
    else: t = TR[(a, cond)]; Lc, Lt = t["L_canal"] * 1.10, t["L_tub"]
    D = math.sqrt(4 * Qd / math.pi / 3.3); V = 3.3; hf = .0125 * Lt / D * V * V / 2 / g + 2.4 * V * V / 2 / g; H0 = H - .001 * Lc - .3
    qu = Qd / 2; q = np.minimum(d, Qd); q = np.where(q < .10 * qu, 0, q); x = np.where(q <= qu, q / qu, q / Qd); P = g * q * (H0 - hf * (q / Qd) ** 2) * eta_t(x) * .96 * .99
    E = P.sum() * 24 / 1e3 / (len(s) / 365.25); Pn = g * Qd * (H0 - hf) * .89 * .96 * .99
    e = np.mean([max((D * 1000 + 508) / 400, 6, 1000 * 1000 * g * H * f * 1.15 * D / (2 * 150e6 * .9) + 2) for f in (.25, .5, .75, 1)]) / 1000; W = math.pi * D * e * Lt * 7850 * 1.1
    c = {"obras previas": R0["01"] * 1.2, "bocatoma": R0["02"] * (HID["avenidas"]["adoptado"]["100"] / 112.4) ** .5, "desarenador y cámara": (R0["03"] + R0["05"]) * (Qd / 3) ** .7 * 1.3,
         "conducción": Lc * US_TUNEL / 1e6 if cond == "túnel" else R0["04"] / 3200 * Lc * (Qd / 3) ** .5 * F_LADERA, "tubería": W * 4 / 1e6 + R0["06"] * Lt / 1150,
         "casa de máquinas": R0["07"], "equipos": (R0["08x"] + R0["09"]) * (Pn / 7195) ** .7, "patio y línea": R0["10fijo"] + R0["10km"] * KM_LT[a] * F_LT * lt, "ambiental y social": R0["11"]}
    I = sum(c.values()) * 1.18 * 1.06; van = (E * precio / 1e6 - OM * I) / crf - I
    return dict(Qd=Qd, MW=Pn / 1e3, GWh=E / 1e3, FP=E / (Pn * 8.76), Inv=I, VAN=van, LCOE=(I * crf + OM * I) * 1e6 / E, USkW=I * 1e6 / Pn, Lc=round(Lc), Lt=round(Lt), costos=c)


def mejor(a, cond, esc, **k): return max((caso(a, cond, esc, x, **k) for x in np.arange(.75, 6.01, .25)), key=lambda r: r["VAN"])
if __name__ == "__main__":
    fil = []
    for a in "CD":
        for cond in ("izquierda", "derecha", "túnel"):
            for esc in Q.columns:
                r = mejor(a, cond, esc); fil.append(dict(alt=a, conduccion=cond, escenario=esc, **r))
    d = pd.DataFrame(fil); d.drop(columns="costos").round(3).to_csv(B / "resultados/fase2_comparacion_CD.csv", index=False)
    print(d[["alt", "conduccion", "escenario", "Qd", "MW", "GWh", "FP", "Inv", "VAN", "LCOE", "USkW"]].round(2).to_string())
    for a in "CD": print(a, {k: round(v, 2) for k, v in mejor(a, "túnel", "medio")["costos"].items()})
    print("Con Qd fijo (medio, túnel):"); print(pd.DataFrame([dict(alt=a, **{k: v for k, v in caso(a, "túnel", "medio", x).items() if k != "costos"}) for a in "CD" for x in (1.5, 2, 2.5, 3)]).round(2).to_string())
    print("Sin línea larga:", {a: round(mejor(a, "túnel", "medio", lt=False)["LCOE"], 1) for a in "CD"})
