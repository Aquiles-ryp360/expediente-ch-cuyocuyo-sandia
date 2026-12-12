"""
FASE 3 — BARRIDO DE TODOS LOS ESQUEMAS DE PASADA POSIBLES en la provincia de Sandia.

Esquema = captación en un cauce (A >= 50 km2) + conducción (canal o túnel) + tubería + casa de máquinas aguas abajo en el mismo cauce,
con 15 km de río como máximo y salto bruto >= 40 m. Para cada esquema: caudal (GR2M x K), energía diaria, costo (Vol. 08 reescalado),
LCOE y VAN, además de banderas de restricción (paisaje cultural, ANP y zona de amortiguamiento, zonas arqueológicas y urbanas, peligros INGEMMET).
Entradas: datos/region_cauces.npz, datos/dem/region60.npz, datos/caudales_diarios_fase2.csv, datos/ingemmet/*, resultados/fase2_base_presupuesto.json
Salida: resultados/fase3_esquemas.csv (todos), resultados/fase3_ranking.csv (mejores sin solaparse), gis/fase3_ranking.geojson
"""
import json, math
from pathlib import Path
import geopandas as gpd, numpy as np, pandas as pd
from scipy.ndimage import uniform_filter
from shapely.geometry import LineString, Point
from shapely.prepared import prep
B = Path(__file__).resolve().parent.parent
R0 = json.load(open(B / "resultados/fase2_base_presupuesto.json")); K_C = json.load(open(B / "resultados/fase3_K.json"))["K"]
d = np.load(B / "datos/region_cauces.npz"); rg = np.load(B / "datos/dem/region60.npz"); fd, z, T = rg["fd"], rg["z"], rg["T"]
g, TASA, VIDA, OM, PRECIO = 9.81, .12, 30, .02, 56.5; crf = TASA * (1 + TASA) ** VIDA / ((1 + TASA) ** VIDA - 1)
US_TUNEL, F_LT, KM_LT_COSTO = 2500.0, 1.25, R0["10km"]; SET = {"Ananea 60 kV": (-69.534, -14.679)}     # coordenada aproximada (pueblo)
DIR = {64: (-1, 0), 128: (-1, 1), 1: (0, 1), 2: (1, 1), 4: (1, 0), 8: (1, -1), 16: (0, -1), 32: (-1, -1)}
MX, MY = T[0] * 107800, -T[4] * 110640
# ---------- grafo de cauces ----------
I, J, A, Qm, zz = d["i"], d["j"], d["A"], d["Qmes"].astype(float), d["z"].astype(float)
pos = {(a, b): k for k, (a, b) in enumerate(zip(I, J))}
nxt = np.full(len(I), -1)
for k, (a, b) in enumerate(zip(I, J)):
    di, dj = DIR.get(int(fd[a, b]), (0, 0)); nxt[k] = pos.get((a + di, b + dj), -1)
lon, lat = d["lon"], d["lat"]
# pendiente de ladera (grados, suavizada) para tubería y para tipo de conducción
gy, gx = np.gradient(z.astype(float), MY, MX); pend = np.degrees(np.arctan(np.hypot(gx, gy))); pend7 = uniform_filter(pend, 7)
# ---------- serie diaria adimensional (forma de la fase 2) ----------
q = pd.read_csv(B / "datos/caudales_diarios_fase2.csv", parse_dates=["fecha"]).set_index("fecha").Q_m3s
clim = q.groupby(q.index.month).mean(); ratio = (q / clim.reindex(q.index.month).values).values; MES = q.index.month.values - 1; NA = len(q) / 365.25
eta_t = lambda x: np.where(x < .10, 0, .89 - .12 * (1 - np.clip(x, 0, 1)) ** 3)
FQ = np.array([.4, .6, .8, 1.0, 1.25, 1.5, 2.0])
def energia_rel(Qmes_i):
    """Energía anual por metro de salto neto (MWh/m) para cada Qd = FQ * Qmedio."""
    s = Qmes_i[MES] * ratio; dsp = np.clip(s - .15 * Qmes_i[MES], 0, None); Qmed = Qmes_i.mean(); out = []
    for f in FQ:
        Qd = f * Qmed; qq = np.minimum(dsp, Qd); qu = Qd / 2; qq = np.where(qq < .1 * qu, 0, qq); x = np.where(qq <= qu, qq / qu, qq / Qd)
        out.append((g * qq * eta_t(x) * .96 * .99).sum() * 24 / 1e3 / NA)
    return np.array(out)
# ---------- restricciones ----------
prov = gpd.read_file(B / "gis/base/peru_provincias.geojson"); prov = prep(prov[prov.NOMBPROV == "SANDIA"].geometry.iloc[0])
lee = lambda n: gpd.read_file(B / f"datos/ingemmet/restr_{n}.geojson")
paisaje = prep(lee("paisaje_cultural").union_all()); anp = prep(lee("area_natural").union_all()); za = prep(lee("amortiguamiento").union_all())
arq = lee("zonas_arqueologicas").to_crs(32719).buffer(200).to_crs(4326).union_all(); arq = prep(arq); urb = prep(lee("zonas_urbanas").union_all())
pel = gpd.read_file(B / "datos/ingemmet/peligros_region.geojson").to_crs(32719)
peso = np.where(pel.capa.isin(["zona_critica"]) | (pel.nivel.str.lower() == "alto"), 3, 1)
vias = pd.concat([lee(n) for n in ("via_nacional", "via_departamental", "via_vecinal")]).to_crs(32719).union_all()
from shapely import STRtree
arbol = STRtree(pel.geometry.values)
# ---------- intakes ----------
ok = (A >= 50) & (d["borde"] < .02) & ((I % 8 == 0) | (J % 8 == 0)) & np.array([prov.contains(Point(x, y)) for x, y in zip(lon, lat)])
cand = np.where(ok)[0]; print("captaciones candidatas:", len(cand))
filas = []
for k0 in cand:
    path = [k0]; dist = [0.0]
    while len(path) < 400:
        n_ = nxt[path[-1]]
        if n_ < 0: break
        a, b = I[n_] - I[path[-1]], J[n_] - J[path[-1]]; dist.append(dist[-1] + math.hypot(a * MY, b * MX)); path.append(n_)
        if dist[-1] > 15000: break
    if len(path) < 10: continue
    zp = np.minimum.accumulate(np.array([np.median(zz[path[max(0, m - 2):m + 3]]) for m in range(len(path))]))
    Er = energia_rel(Qm[:, k0]); Qmed = Qm[:, k0].mean()
    for m in range(8, len(path), 8):
        Hb = zp[0] - zp[m]; Lr = dist[m]
        if Hb < 40 or Hb / Lr < .01: continue
        kp = path[m]; th = math.radians(np.clip(np.percentile(pend7[max(0, I[kp] - 4):I[kp] + 5, max(0, J[kp] - 4):J[kp] + 5], 90), 12, 40))
        Lh = Hb / math.tan(th); Lt = Hb / math.sin(th); Lc = max(Lr * 1.05 - Lh, 150); Lrec = math.hypot((lat[k0] - lat[kp]) * 110640, (lon[k0] - lon[kp]) * 107800)
        s_c = float(np.mean([pend7[I[c], J[c]] for c in path[:m:3]])); F_lad = 1.0 if s_c < 25 else (1.25 if s_c < 35 else 1.5)
        dLT = min(math.hypot((lat[kp] - la) * 110640, (lon[kp] - lo) * 107800) for lo, la in SET.values()) / 1e3
        filas.append((k0, kp, m, Hb, Lr, Lh, Lt, Lc, Lrec, F_lad, dLT, Qmed, *Er))
cols = ["k0", "kp", "m", "Hb", "Lr", "Lh", "Lt", "Lc", "Lrec", "F_lad", "dLT", "Qmed"] + [f"E{f}" for f in FQ]
E = pd.DataFrame(filas, columns=cols); print("esquemas hidráulicamente posibles:", len(E))


def costos(e, Qd, Pkw, K):
    H = e.Hb; Hn = .96 * H - .001 * e.Lc
    canal = R0["04"] / 3200 * e.Lc * (Qd / 3) ** .5 * e.F_lad; tunel = (e.Lrec - e.Lh) * US_TUNEL / 1e6; cond = np.minimum(canal, np.maximum(tunel, 0) + .3)
    D = np.sqrt(4 * Qd / np.pi / 3.3); esp = np.maximum(np.maximum((D * 1000 + 508) / 400, 6), 1000 * 1000 * g * H * .6 * 1.15 * D / (2 * 150e6 * .9) + 2) / 1000
    tub = np.pi * D * esp * e.Lt * 7850 * 1.1 * 4 / 1e6 + R0["06"] * e.Lt / 1150
    lt = R0["10fijo"] + KM_LT_COSTO * e.dLT * F_LT * np.where(Pkw > 25000, 1.8, 1.0)
    boc = R0["02"] * (295 * (e.Qmed * K / 2.2) ** .75 / 112.4) ** .5
    eq = (R0["08x"] + R0["09"]) * (Pkw / 7195) ** .7; civ = R0["01"] * 1.2 + (R0["03"] + R0["05"]) * (Qd / 3) ** .7 * 1.3 + R0["07"] * (Pkw / 7195) ** .4 + R0["11"]
    return (boc + cond + tub + eq + lt + civ) * 1.18 * 1.06, np.where(canal <= np.maximum(tunel, 0) + .3, "canal", "túnel"), Hn


def evaluar(E, K):
    mejores = None
    for f in FQ:
        Qd = f * E.Qmed * K; Hn = .96 * E.Hb - .001 * E.Lc; P = g * Qd * Hn * .89 * .96 * .99; En = E[f"E{f}"] * K * Hn
        I_, cond, _ = costos(E, Qd, P, K); lcoe = (I_ * crf + OM * I_) * 1e6 / En; van = (En * PRECIO / 1e6 - OM * I_) / crf - I_
        r = pd.DataFrame(dict(Qd=Qd, MW=P / 1e3, GWh=En / 1e3, FP=En / (P * 8.76), Inv=I_, LCOE=lcoe, VAN=van, cond=cond))
        mejores = r if mejores is None else r.where(r.LCOE < mejores.LCOE, mejores)
    return mejores


res = {}
for nom, K in (("cons", K_C), ("gr2m", 1.0)):
    r = evaluar(E, K); res[nom] = r; E[[f"{c}_{nom}" for c in r.columns]] = r.values
E["lon0"], E["lat0"], E["lonP"], E["latP"], E["A"] = lon[E.k0], lat[E.k0], lon[E.kp], lat[E.kp], A[E.k0]
E["Z0"] = [zz[k] for k in E.k0]
# banderas (sobre la recta captación-casa y los extremos)
geoms = [LineString([(a, b), (c, e)]) for a, b, c, e in zip(E.lon0, E.lat0, E.lonP, E.latP)]
E["paisaje"] = [paisaje.intersects(x) for x in geoms]; E["anp"] = [anp.intersects(x) for x in geoms]; E["za"] = [za.intersects(x) for x in geoms]
E["arq"] = [arq.intersects(x) for x in geoms]; E["urbana"] = [urb.intersects(x) for x in geoms]
gm = gpd.GeoSeries(geoms, crs=4326).to_crs(32719)
E["peligro"] = [int(peso[arbol.query(x.buffer(400), predicate="intersects")].sum()) for x in gm]
E["dist_via_km"] = [round(x.distance(vias) / 1e3, 1) for x in gpd.GeoSeries([Point(a, b) for a, b in zip(E.lonP, E.latP)], crs=4326).to_crs(32719)]
E["veto"] = E.paisaje | E.anp
E["LCOE_aj"] = E.LCOE_cons * (1 + .03 * np.minimum(E.peligro, 15)) * (1 + .10 * E.za) * (1 + .05 * E.arq) * (1 + .05 * E.urbana) + 2.0 * np.maximum(E.dist_via_km - 1, 0)
E.round(4).to_csv(B / "resultados/fase3_esquemas.csv", index=False)
# selección sin solapes
usados, sel = set(), []
def tramo(r):
    p = [int(r.k0)]
    for _ in range(int(r.m)): p.append(nxt[p[-1]])
    return set(p)
for _, r in E[~E.veto].sort_values("LCOE_aj").iterrows():
    t = tramo(r)
    if t & usados: continue
    usados |= t; sel.append(r)
    if len(sel) >= 20: break
S = pd.DataFrame(sel).reset_index(drop=True); S.index += 1; S.round(3).to_csv(B / "resultados/fase3_ranking.csv", index_label="rank")
gpd.GeoDataFrame(S.assign(rank=S.index)[["rank", "Hb", "A", "Qmed", "MW_cons", "GWh_cons", "LCOE_cons", "LCOE_aj", "peligro"]], geometry=[LineString([(a, b), (c, e)]) for a, b, c, e in zip(S.lon0, S.lat0, S.lonP, S.latP)], crs=4326).to_file(B / "gis/fase3_ranking.geojson", driver="GeoJSON")
pd.set_option("display.width", 250)
print(S[["lat0", "lon0", "Z0", "latP", "lonP", "Hb", "Lr", "A", "Qmed", "Qd_cons", "MW_cons", "GWh_cons", "FP_cons", "Inv_cons", "LCOE_cons", "LCOE_gr2m", "cond_cons", "peligro", "za", "arq", "urbana", "dist_via_km", "LCOE_aj"]].round(2).to_string())
v = E[E.veto]; print(f"\nVetados por paisaje cultural/ANP: {len(v)}; mejor LCOE vetado {v.LCOE_cons.min():.1f}") if len(v) else None
