"""
HIDROLOGÍA DEL SITIO ELEGIDO — río Inambari en la captación (Limbani, -13.946, -69.703).

Caudal mensual 1981-2016: escorrentía PISCO_HyM_GR2M (SENAMHI) de cada subcuenca, ponderada por su área aguas arriba de la captación.
Escenarios: K = 0.587 (conservador, ver fase 2), 0.79 (medio, DISEÑO) y 1.00 (GR2M tal cual).
Forma diaria: proporción día/mes de la serie modelada de la fase 2 (conserva el volumen mensual).
Avenidas: hidrograma unitario SCS con lluvia diaria PISCO areal (sin sesgo apreciable frente a la estación Limbani) y transposición regional.
Salida: datos/caudales_diarios.csv (escenario medio, reemplaza la serie sintética), datos/inambari_escenarios.csv, resultados/hidrologia_inambari.json, figuras/inambari_hidrologia.png
"""
import json, math
from pathlib import Path
import geopandas as gpd, matplotlib, numpy as np, pandas as pd, rasterio
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from rasterio.features import rasterize, shapes
from scipy.io import netcdf_file
from shapely.geometry import shape
from shapely.ops import unary_union
B = Path(__file__).resolve().parent.parent
CAP = (-69.703, -13.946); K = {"conservador": 0.587, "medio": 0.79, "gr2m": 1.0}; F_ECO = 0.15
rg = np.load(B / "datos/dem/region60.npz"); fd, z, T = rg["fd"], rg["z"], rg["T"]; acc = rg["acc"]; tr = rasterio.Affine(*T)
PX = (T[0] * 107800) * (-T[4] * 110640) / 1e6; DIR = {64: (-1, 0), 128: (-1, 1), 1: (0, 1), 2: (1, 1), 4: (1, 0), 8: (1, -1), 16: (0, -1), 32: (-1, -1)}
i0, j0 = int((CAP[1] - T[5]) / T[4]), int((CAP[0] - T[2]) / T[0]); w = acc[i0 - 3:i0 + 4, j0 - 3:j0 + 4]; k = np.unravel_index(w.argmax(), w.shape); i0, j0 = i0 - 3 + k[0], j0 - 3 + k[1]
M = np.zeros(z.shape, bool); M[i0, j0] = True; st = [(i0, j0)]
while st:
    a, b = st.pop()
    for c, (di, dj) in DIR.items():
        p, q = a - di, b - dj
        if 0 <= p < z.shape[0] and 0 <= q < z.shape[1] and not M[p, q] and fd[p, q] == c: M[p, q] = True; st.append((p, q))
A = M.sum() * PX; ii, jj = np.where(M); lat, lon = T[5] + (ii + .5) * T[4], T[2] + (jj + .5) * T[0]
cu = unary_union([shape(s) for s, v in shapes(M.astype("uint8"), mask=M, transform=tr)]); gpd.GeoDataFrame(dict(nombre=["Cuenca Inambari en captación"], A_km2=[round(A, 1)]), geometry=[cu], crs=4326).to_file(B / "gis/cuenca_inambari.geojson", driver="GeoJSON")
# --- caudal mensual por ponderación de subcuencas GR2M ---
sb = gpd.read_file(B / "datos/senamhi/gr2m/subcuencas_bbox.geojson"); com = rasterize(((g, int(c)) for g, c in zip(sb.geometry, sb.COMID)), out_shape=z.shape, transform=tr, fill=0, dtype="int32")
ids, n = np.unique(com[M], return_counts=True); areas = dict(zip(ids, n * PX)); RU = pd.read_csv(B / "datos/senamhi/gr2m/RU_bbox_1981_2016.csv", index_col=0); RU.index = RU.index.astype(str)
PR = pd.read_csv(B / "datos/senamhi/gr2m/PR_bbox_1981_2016.csv", index_col=0); PR.index = PR.index.astype(str)
mm = sum(RU[str(c)] * a for c, a in areas.items() if c) / A; pm = sum(PR[str(c)] * a for c, a in areas.items() if c) / A
fechas = pd.to_datetime(mm.index, format="%Y%m"); dm = fechas.days_in_month.values; Qm = pd.Series(mm.values * A * 1e3 / (dm * 86400), index=fechas)   # m3/s (K=1)
# --- forma diaria ---
q2 = pd.read_csv(B / "datos/caudales_diarios_fase2.csv", parse_dates=["fecha"]).set_index("fecha").Q_m3s; r = q2 / q2.groupby([q2.index.year, q2.index.month]).transform("mean")
dia = pd.Series(Qm.reindex(q2.index.to_period("M").to_timestamp()).values * r.values, index=q2.index)
E = pd.DataFrame({n_: (dia * k_).round(3) for n_, k_ in K.items()}); E.index.name = "fecha"; E.to_csv(B / "datos/inambari_escenarios.csv")
E["medio"].rename("Q_m3s").to_csv(B / "datos/caudales_diarios.csv")
res = {}
for n_ in K:
    s = E[n_]; qm = s.groupby(s.index.month).mean()
    res[n_] = dict(Qmed=round(float(s.mean()), 2), l_s_km2=round(float(s.mean() * 1e3 / A), 1), Qmes=qm.round(2).tolist(), Qeco=(F_ECO * qm).round(2).tolist(), Q95=round(float(s.quantile(.05)), 2), Q50=round(float(s.median()), 2))
# --- avenidas ---
nc = netcdf_file(str(B / "datos/senamhi/PISCOp_v2.1_diario_inambari.nc"), mmap=False); X, Y = nc.variables["X"][:], nc.variables["Y"][:]; P = nc.variables["Prec"][:].astype(float); P[P < 0] = np.nan
t = pd.Timestamp("1960-01-01") + pd.to_timedelta(nc.variables["T"][:].astype(int), "D"); ci, cj = np.abs(lat[:, None] - Y).argmin(1), np.abs(lon[:, None] - X).argmin(1)
pw = np.zeros((len(Y), len(X))); np.add.at(pw, (ci, cj), 1); pw /= pw.sum(); pa = pd.Series(np.nansum(P * pw, (1, 2)), index=t)
Pan = float(pa.groupby(pa.index.year).sum().mean()); mx = pa.groupby(pa.index.year).max(); al = mx.std() * math.sqrt(6) / math.pi; yT = lambda T_: -math.log(-math.log(1 - 1 / T_))
P24 = {T_: float((mx.mean() - .5772 * al + al * yT(T_)) * 1.13) for T_ in (2, 10, 25, 50, 100, 500)}
zr = z[M]; Lc = 0.0; a, b = i0, j0
# longitud del cauce principal: recorrer aguas arriba siguiendo el mayor caudal acumulado
while True:
    best = None
    for c, (di, dj) in DIR.items():
        p, q = a - di, b - dj
        if 0 <= p < z.shape[0] and 0 <= q < z.shape[1] and M[p, q] and fd[p, q] == c and (best is None or acc[p, q] > acc[best]): best = (p, q)
    if best is None or acc[best] * PX < 1: break
    Lc += math.hypot((best[0] - a) * 110640 * T[4], (best[1] - b) * 107800 * T[0]); a, b = best
dz = float(z[a, b] - z[i0, j0]); tc = (.87 * (Lc / 1e3) ** 3 / dz) ** .385; CN = 75   # bosque montano y pastos, suelo B/C (SUPUESTO)
# tormenta de 24 h con distribución SCS tipo II, exceso por número de curva e hidrograma unitario triangular (dt = 0.5 h)
T2 = np.array([[0, 0], [2, .022], [4, .048], [6, .080], [8, .120], [9, .147], [10, .181], [11, .235], [11.5, .283], [11.75, .357], [12, .663], [12.5, .735], [13, .772], [14, .820], [16, .880], [20, .952], [24, 1.0]])
def scs(pt, dt=.5):
    s_ = 25400 / CN - 254; tt = np.arange(0, 24 + dt, dt); Pc = pt * np.interp(tt, T2[:, 0], T2[:, 1])
    Qc = np.where(Pc > .2 * s_, (Pc - .2 * s_) ** 2 / (Pc + .8 * s_), 0); dq = np.diff(Qc)
    tp = dt / 2 + .6 * tc; tb = 2.67 * tp; th = np.arange(dt, tb + dt, dt); qp = .208 * A / tp
    u = np.where(th <= tp, qp * th / tp, np.clip(qp * (tb - th) / (tb - tp), 0, None)) * dt / (np.sum(np.where(th <= tp, th / tp, np.clip((tb - th) / (tb - tp), 0, None))) * dt) * (A * 1e3 / 3600) / (A * 1e3 / 3600)
    u = u / u.sum() * A * 1e3 / 3600 / dt          # m3/s por mm de exceso en cada intervalo (área bajo el HU = volumen de 1 mm)
    return float(np.convolve(dq, u).max())
hu = {T_: scs(v) for T_, v in P24.items()}
# transposición regional (máximos diarios observados, Roche et al.): Coata (4 650 km2) y Huancané (3 580 km2), exponente de área 0.65, Fuller
fu = 1 + 2.66 / A ** .3; reg = {T_: max(810 * (A / 4650) ** .65, 320 * (A / 3580) ** .65) * fu * (1 + .25 * math.log10(T_ / 100)) for T_ in P24}
adop = {T_: int(math.ceil(max(hu[T_], reg[T_]) / 10) * 10) for T_ in P24}
out = dict(captacion=CAP, A_km2=round(A, 1), z_media=round(float(zr.mean())), z_max=round(float(zr.max())), L_cauce_km=round(Lc / 1e3, 1), desnivel_m=round(dz), tc_h=round(tc, 2), P_media_PISCO_mm=round(Pan), P_GR2M_mm=round(float(pm.groupby(pm.index.str[:4]).sum().mean())),
           RU_GR2M_mm=round(float(mm.groupby(mm.index.str[:4]).sum().mean())), escenarios=res, P24_mm={str(k_): round(v, 1) for k_, v in P24.items()}, avenida_HU={str(k_): round(v) for k_, v in hu.items()}, avenida_regional={str(k_): round(v) for k_, v in reg.items()},
           avenida_adoptada={str(k_): v for k_, v in adop.items()}, CN=CN, subcuencas={str(k_): round(v, 1) for k_, v in areas.items()},
           sedimentos=dict(rendimiento_t_km2_anio=1500, nota="SUPUESTO sin mediciones: rango típico de cuencas andino-amazónicas 500-5000 t/km2/año; la minería aurífera aguas arriba lo eleva. Medir en campo."))
out["sedimentos"]["carga_t_anio"] = round(1500 * A)
json.dump(out, open(B / "resultados/hidrologia_inambari.json", "w"), indent=1, ensure_ascii=False)
fig, ax = plt.subplots(1, 3, figsize=(15, 4)); x = np.arange(12); C = dict(conservador="#B45F06", medio="#0B3D91", gr2m="#2E7D32")
for n_ in K: ax[0].plot(x, res[n_]["Qmes"], "-o", ms=3, color=C[n_], label=f"{n_}: {res[n_]['Qmed']} m³/s"); v = np.sort(E[n_].values)[::-1]; ax[1].plot(np.arange(1, len(v) + 1) / len(v) * 100, v, color=C[n_])
ax[0].plot(x, res["medio"]["Qeco"], "--", color="k", label="Q ecológico 15 % (medio)"); ax[0].set_xticks(x, list("EFMAMJJASOND")); ax[0].set_ylabel("m³/s"); ax[0].legend(fontsize=8, frameon=False); ax[0].set_title("Caudal medio mensual")
ax[1].set_ylim(0, 60); ax[1].set_xlabel("% del tiempo excedido"); ax[1].set_title("Curva de duración diaria")
an = E["medio"].groupby(E.index.year).mean(); ax[2].bar(an.index, an.values, color=C["medio"]); ax[2].axhline(an.mean(), color="k", lw=1); ax[2].set_title("Caudal medio anual (escenario medio)")
for a_ in ax: a_.grid(alpha=.3)
fig.suptitle(f"Río Inambari en la captación ({A:.0f} km²) — caudales MODELADOS (GR2M SENAMHI), sin aforos", fontsize=11); fig.tight_layout(); fig.savefig(B / "figuras/inambari_hidrologia.png", dpi=150)
print(json.dumps({k_: v for k_, v in out.items() if k_ != "subcuencas"}, indent=1, ensure_ascii=False))
