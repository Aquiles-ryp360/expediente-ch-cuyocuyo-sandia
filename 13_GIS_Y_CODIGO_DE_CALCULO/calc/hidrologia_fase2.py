"""
FASE 2 — HIDROLOGÍA en la captación de las alternativas C y D (mismo punto: -14.4156, -69.4931; 2 795 m).

1) Lluvia diaria: PISCOp v2.1 (SENAMHI, 1981-2016) sobre la cuenca, corregida mes a mes a la normal 1991-2020 de las estaciones
   Cuyo Cuyo (3 414 m) y Ananea (4 660 m).
2) Evapotranspiración potencial: Oudin, con temperaturas de las mismas estaciones llevadas a la altitud de la cuenca.
3) Caudal diario: modelo GR4J. NO HAY AFOROS DEL RÍO SANDIA: los parámetros no están calibrados contra caudal medido, sino
   CONDICIONADOS a dos rasgos: a) coeficiente de escorrentía de ríos vecinos aforados; b) proporción de estiaje supuesta.
4) Curva de duración, caudal ecológico (R.J. 267-2019-ANA, 15 % mensual) y avenidas.

Salida: datos/caudales_diarios_fase2.csv (escenario medio; pasa a caudales_diarios.csv al recalcular el diseño), datos/caudales_fase2_escenarios.csv, resultados/fase2_hidrologia.json, figuras/fase2_*.png
"""
import json
import math
from pathlib import Path

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import geometry_mask
from rasterio.windows import from_bounds
from numba import njit
from scipy.io import netcdf_file
from scipy.optimize import differential_evolution

B = Path(__file__).resolve().parent.parent
DIAS = np.array([31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]); MES = list("EFMAMJJASOND")

# ------------------------------ ESTACIONES (normal 1991-2020, mm) ------------------------------
EST = {"Cuyo Cuyo": dict(lon=-69.537, lat=-14.470, z=3414, P=[132.4, 125.9, 95.3, 47.6, 19.9, 9.5, 13.6, 21.4, 32.2, 54.0, 52.8, 90.5],
                         tx=[13.4, 13.9, 14, 14.4, 13.9, 14.1, 13.7, 13.9, 13.7, 13.9, 14.2, 13.5], tn=[5.8, 5.8, 5.3, 4.3, 3.1, 2.4, 2.4, 3, 3.8, 4.7, 5.3, 5.5]),
       "Ananea": dict(lon=-69.534, lat=-14.679, z=4660, P=[126.0, 101.7, 90.2, 43.4, 14.3, 6.9, 6.3, 11.9, 21.9, 45.3, 56.7, 86.5],
                      tx=[9.6, 10, 10.2, 10.5, 10.8, 10.5, 10.3, 10.6, 10.3, 10.6, 10.6, 9.9], tn=[-.9, -.8, -1.2, -1.5, -2.5, -3.7, -4, -3.8, -3.2, -2.1, -1.7, -1])}
P_8110 = {"Cuyo Cuyo": 887.0, "Ananea": 641.0}     # normal 1981-2010 (Atlas climático SENAMHI): escenario alto
# Escorrentía OBSERVADA 1968-1987 en ríos vecinos del Titicaca (Roche, Bourges, Cortés y Mattos; cuadro 1): (km2, P mm, Q m3/s, KE)
VEC = {"Ramis": (15060, 795.4, 78.1, .222), "Coata": (4650, 885.5, 46.6, .357), "Ilave": (7290, 699.6, 42.7, .264), "Huancané": (3580, 714.4, 20.8, .257)}
# Máximos diarios anuales (idem, cuadro 3): (km2, mediana, 100 años)
AVE = {"Ramis": (15060, 350, 660), "Ilave": (7290, 350, 1130), "Coata": (4650, 270, 810), "Huancané": (3580, 130, 320), "Suches": (3170, 60, 220)}
# Escenarios: coeficiente de escorrentía objetivo
R_EST = 0.25          # SUPUESTO: (Q medio ago-set)/(Q medio anual). Referencias: Ramis aforado 0.09 en set; GR2M subcuenca 3363, 0.44
ESC = {"bajo": (0.257, "1991-2020", R_EST), "medio": (0.32, "1991-2020", R_EST), "alto": (0.383, "1981-2010", R_EST),
       "medio_estiaje_alto": (0.32, "1991-2020", 0.40)}      # sensibilidad: cuenca con más flujo base
F_ECO = 0.15

# ------------------------------ CUENCA ------------------------------
cu = gpd.read_file(B / "gis/fase1_cuencas.geojson"); g = cu[cu.alt == "C"].geometry.iloc[0]; A = float(cu[cu.alt == "C"].A_km2.iloc[0])
with rasterio.open(B / "datos/dem/Copernicus_GLO30_S15_W070.tif") as d:
    w = from_bounds(*g.bounds, d.transform).round_offsets().round_lengths(); z = d.read(1, window=w); T = d.window_transform(w)
m = geometry_mask([g], z.shape, T, invert=True); ii, jj = np.where(m)
lon, lat, zc = T.c + (jj + .5) * T.a, T.f + (ii + .5) * T.e, z[m]
wt = {n: 1 / (((lon - e["lon"]) * 107.8) ** 2 + ((lat - e["lat"]) * 110.6) ** 2 + 1) for n, e in EST.items()}; s = sum(wt.values())
W = {n: float((v / s).mean()) for n, v in wt.items()}; Zm = float(zc.mean())
Pn = sum(W[n] * np.array(e["P"]) for n, e in EST.items()); f8110 = sum(W[n] * P_8110[n] for n in EST) / Pn.sum()

# ------------------------------ LLUVIA DIARIA Y ETP ------------------------------
nc = netcdf_file(str(B / "datos/senamhi/PISCOp_v2.1_diario_recorte.nc"), mmap=False); X, Y = nc.variables["X"][:], nc.variables["Y"][:]
Pd = nc.variables["Prec"][:].astype(float); t = pd.Timestamp("1960-01-01") + pd.to_timedelta(nc.variables["T"][:].astype(int), "D")
ci, cj = np.abs(lat[:, None] - Y).argmin(1), np.abs(lon[:, None] - X).argmin(1); peso = np.zeros((len(Y), len(X))); np.add.at(peso, (ci, cj), 1); peso /= peso.sum()
p = pd.Series((np.where(Pd < 0, np.nan, Pd) * peso).sum((1, 2)), index=t); p = p[(p.index >= "1981") & (p.index < "2017")].fillna(0)
nan_ = int(p.isna().sum()); bruto = p.groupby([p.index.year, p.index.month]).sum().groupby(level=1).mean().values
p_ref = p[p.index.year >= 1991]; nor = p_ref.groupby([p_ref.index.year, p_ref.index.month]).sum().groupby(level=1).mean().values
fac = Pn / nor; P = p * fac[p.index.month - 1]
Tm = {n: (np.array(e["tx"]) + np.array(e["tn"])) / 2 for n, e in EST.items()}; grad = (Tm["Ananea"] - Tm["Cuyo Cuyo"]) / (4660 - 3414); Tc = Tm["Cuyo Cuyo"] + grad * (Zm - 3414)
J = P.index.day_of_year.values; ph = math.radians(-14.5); dr = 1 + .033 * np.cos(2 * np.pi * J / 365); de = .409 * np.sin(2 * np.pi * J / 365 - 1.39)
ws = np.arccos(-np.tan(ph) * np.tan(de)); Ra = 24 * 60 / np.pi * .082 * dr * (ws * np.sin(ph) * np.sin(de) + np.cos(ph) * np.cos(de) * np.sin(ws))
ETP = np.clip(Ra / 2.45 * (Tc[P.index.month - 1] + 5) / 100, 0, None)


def sh(t, x4, dos):
    if t <= 0: return 0.
    if not dos: return 1. if t >= x4 else (t / x4) ** 2.5
    return .5 * (t / x4) ** 2.5 if t <= x4 else (1 - .5 * (2 - t / x4) ** 2.5 if t < 2 * x4 else 1.)


@njit(cache=False)
def _gr4j(P, E, x1, x2, x3, u1, u2):
    h1, h2 = np.zeros(len(u1) + 1), np.zeros(len(u2) + 1); S, R = .5 * x1, .4 * x3; Q = np.empty(len(P))
    for k in range(len(P)):
        pn, en = max(P[k] - E[k], 0.), max(E[k] - P[k], 0.); a = S / x1; ps = es = 0.
        if pn > 0:
            th = math.tanh(min(pn / x1, 13.)); ps = x1 * (1 - a * a) * th / (1 + a * th)
        else:
            th = math.tanh(min(en / x1, 13.)); es = S * (2 - a) * th / (1 + (1 - a) * th)
        S += ps - es; pe = S * (1 - (1 + (4 / 9 * S / x1) ** 4) ** -.25); S -= pe; pr = pe + pn - ps
        h1[:-1] = h1[1:].copy(); h1[-1] = 0.; h1[:-1] += u1 * .9 * pr; h2[:-1] = h2[1:].copy(); h2[-1] = 0.; h2[:-1] += u2 * .1 * pr
        F = x2 * (R / x3) ** 3.5; R = max(0., R + h1[0] + F); qr = R * (1 - (1 + (R / x3) ** 4) ** -.25); R -= qr
        Q[k] = qr + max(0., h2[0] + F)
    return Q


def gr4j(P, E, x1, x2, x3, x4):
    """GR4J (Perrin et al., 2003). Devuelve escorrentía (mm/d)."""
    f = lambda n, dos: np.array([sh(k + 1, x4, dos) - sh(k, x4, dos) for k in range(n)])
    return _gr4j(np.asarray(P, float), np.asarray(E, float), float(x1), float(x2), float(x3), f(int(math.ceil(x4)), False), f(int(math.ceil(2 * x4)) + 1, True))


def mensual(q):
    return q.groupby(q.index.month).mean().values


def simular(Pe, v):
    """Toda la serie con 3 años de calentamiento (repite los 3 primeros)."""
    return gr4j(np.r_[Pe.values[:1096], Pe.values], np.r_[ETP[:1096], ETP] * v[2], v[0], 0., v[1], 1.5)[1096:]


def ajustar(Pe, ke, r):
    def obj(v):
        q = pd.Series(simular(Pe, v), index=Pe.index)
        return ((q.sum() / Pe.sum() - ke) / .003) ** 2 + ((mensual(q)[7:9].mean() / q.mean() - r) / .01) ** 2 + ((v[2] - 1) / .3) ** 2
    return differential_evolution(obj, [(50, 1500), (10, 800), (.6, 1.6)], seed=1, maxiter=60, popsize=12, tol=1e-4).x


Qs, res = {}, {}
for n, (ke, ref, r_) in ESC.items():
    Pe = P * (f8110 if ref == "1981-2010" else 1.0); v = ajustar(Pe, ke, r_); cal = simular(Pe, v)
    q = pd.Series(cal * A / 86.4, index=Pe.index); Qs[n] = q; qm = mensual(q); eco = F_ECO * qm; disp = (q - eco[q.index.month - 1]).clip(lower=0)
    res[n] = dict(P_mm=round(float(Pe.groupby(Pe.index.year).sum().mean())), KE=round(float(q.sum() * 86.4 / A / Pe.sum()), 3), x1=round(v[0]), x3=round(v[1]), f_ETP=round(v[2], 2), Qmed=round(float(q.mean()), 2),
                  l_s_km2=round(float(q.mean() * 1e3 / A), 1), Qmes=qm.round(2).tolist(), Qeco=eco.round(2).tolist(), Q_persistencia={str(k): round(float(q.quantile(1 - k / 100)), 2) for k in (5, 10, 20, 30, 40, 50, 60, 70, 80, 90, 95)},
                  Qdisp_persistencia={str(k): round(float(disp.quantile(1 - k / 100)), 2) for k in (10, 20, 30, 40, 50, 60, 70, 80, 90, 95)})
df = pd.DataFrame(Qs).round(3); df.index.name = "fecha"; df.to_csv(B / "datos/caudales_fase2_escenarios.csv"); df["medio"].rename("Q_m3s").to_csv(B / "datos/caudales_diarios_fase2.csv")

# ------------------------------ AVENIDAS ------------------------------
yT = lambda T_: -math.log(-math.log(1 - 1 / T_)); TR = [2, 10, 25, 50, 100, 500]; fuller = 1 + 2.66 / A ** .3; EXPO = 0.65   # exponente de área SUPUESTO (0.6-0.7 usual)
reg = {}
for n, (Ar, q2, q100) in AVE.items():
    al = (q100 - q2) / (yT(100) - yT(2)); reg[n] = {T_: (q2 + al * (yT(T_) - yT(2))) * (A / Ar) ** EXPO * fuller for T_ in TR}
mx = P.groupby(P.index.year).max(); al = mx.std() * math.sqrt(6) / math.pi; P24 = {T_: float(mx.mean() - .5772 * al + al * yT(T_)) for T_ in TR}
Lr, dz = 32.0, 5578 - 2795; tc = (.87 * Lr ** 3 / dz) ** .385                                                        # L cauce ≈ 32 km (SUPUESTO), California
def scs(pt, CN=78):                                                                                                  # CN SUPUESTO (pastos, suelo C)
    s_ = 25400 / CN - 254; pe = (pt - .2 * s_) ** 2 / (pt + .8 * s_) if pt > .2 * s_ else 0; D = 6.0; return .208 * A * pe / (D / 2 + .6 * tc)
pun = {T_: scs(P24[T_] * 1.13) for T_ in TR}            # 1.13: día fijo -> 24 h (la lluvia ya está corregida a estación)
adop = {T_: max(np.median([reg[n][T_] for n in reg]), reg["Coata"][T_], pun[T_]) for T_ in TR}
out = dict(punto="captación C/D (-14.4156, -69.4931, 2 795 m)", A_km2=A, z_media=round(Zm), pesos_estaciones={k: round(v, 2) for k, v in W.items()}, P_normal_mes=Pn.round(1).tolist(), P_normal=round(Pn.sum()), P_1981_2010=round(Pn.sum() * f8110),
           PISCO_bruto=round(bruto.sum()), factores_mes=fac.round(2).tolist(), ETP_Oudin=round(float(ETP.mean() * 365.25)), T_media=round(float(Tc.mean()), 1), r_estiaje=R_EST, periodo=[int(P.index.year.min()), int(P.index.year.max())], escenarios=res,
           avenidas=dict(fuller=round(fuller, 2), tc_h=round(tc, 2), P24={str(k): round(v, 1) for k, v in P24.items()}, regional={n: {str(k): round(v) for k, v in r.items()} for n, r in reg.items()}, HU_triangular={str(k): round(v) for k, v in pun.items()}, adoptado={str(k): int(math.ceil(v / 5) * 5) for k, v in adop.items()}))
json.dump(out, open(B / "resultados/fase2_hidrologia.json", "w"), indent=1, ensure_ascii=False)

C = dict(bajo="#B45F06", medio="#0B3D91", alto="#2E7D32", medio_estiaje_alto="#7B1FA2")
fig, ax = plt.subplots(1, 2, figsize=(11, 4.2)); x = np.arange(12)
ax[0].fill_between(x, res["bajo"]["Qmes"], res["alto"]["Qmes"], color=C["medio"], alpha=.15, label="Rango bajo–alto"); ax[0].plot(x, res["medio"]["Qmes"], "-o", color=C["medio"], label="Escenario medio"); ax[0].plot(x, res["medio"]["Qeco"], "--", color=C["alto"], label="Caudal ecológico (15 %)")
ax[0].set_xticks(x, MES); ax[0].set_ylabel("Caudal medio mensual (m³/s)"); ax[0].legend(frameon=False, fontsize=8)
for n, q in Qs.items():
    v = np.sort(q.values)[::-1]; ax[1].plot(np.arange(1, len(v) + 1) / len(v) * 100, v, color=C[n], lw=2 if n == "medio" else 1.2, label=f"{n.replace('_', ' ')}: {res[n]['Qmed']:.2f} m³/s")
ax[1].set_ylim(0, 12); ax[1].set_xlabel("% del tiempo igualado o excedido"); ax[1].set_ylabel("Caudal diario (m³/s)"); ax[1].legend(frameon=False, fontsize=8)
for a in ax: a.grid(alpha=.3); a.spines[["top", "right"]].set_visible(False)
fig.suptitle("Río Sandia en la captación C/D — caudal MODELADO, sin aforos", fontsize=11); fig.tight_layout(); fig.savefig(B / "figuras/fase2_hidrologia.png", dpi=170)
for n, r in res.items(): print(f"{n:19s} P={r['P_mm']} KE={r['KE']} x1={r['x1']} x3={r['x3']} fETP={r['f_ETP']} Qmed={r['Qmed']} ({r['l_s_km2']} l/s/km2) Q50={r['Q_persistencia']['50']} Q95={r['Q_persistencia']['95']} mes={r['Qmes']}")
print("avenidas", {k: v for k, v in out["avenidas"].items() if k != "regional"})
