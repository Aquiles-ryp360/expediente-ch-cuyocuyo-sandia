"""
FASE 3b — ANÁLISIS FINO de los mejores esquemas del barrido (DEM 30 m): perfil, canal por ambas márgenes, tubería, peligros,
concesiones mineras, restricciones, energía y costos con dos escenarios de caudal (K conservador y GR2M). Salida: resultados/fase3_detalle.csv, gis/fase3_detalle.geojson
"""
import io, json, math, tempfile, time
from pathlib import Path
import geopandas as gpd, matplotlib, numpy as np, pandas as pd, rasterio, requests
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from PIL import Image
from pysheds.grid import Grid
from rasterio.merge import merge
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.optimize import brentq
from shapely.geometry import LineString, Point
if not hasattr(np, "in1d"): np.in1d = np.isin
B = Path(__file__).resolve().parent.parent; CA = str(B / "datos/ingemmet/bundle_ingemmet.pem")
R0 = json.load(open(B / "resultados/fase2_base_presupuesto.json")); K_C = json.load(open(B / "resultados/fase3_K.json"))["K"]
S = pd.read_csv(B / "resultados/fase3_ranking.csv").set_index("rank"); C = np.load(B / "datos/region_cauces.npz")
SITIOS = {1: "Inambari bajo", 2: "Limbani (salto alto)", 3: "Inambari alto", 4: "Huari Huari (Vilauma)", 9: "Patambuco", 8: "Sandia (C/D)"}
g, TASA, VIDA, OM, PRECIO, US_TUNEL = 9.81, .12, 30, .02, 56.5, 2500.0; crf = TASA * (1 + TASA) ** VIDA / ((1 + TASA) ** VIDA - 1)
DIR = {64: (-1, 0), 128: (-1, 1), 1: (0, 1), 2: (1, 1), 4: (1, 0), 8: (1, -1), 16: (0, -1), 32: (-1, -1)}
q = pd.read_csv(B / "datos/caudales_diarios_fase2.csv", parse_dates=["fecha"]).set_index("fecha").Q_m3s; clim = q.groupby(q.index.month).mean()
ratio = (q / clim.reindex(q.index.month).values).values; MES = q.index.month.values - 1; NA = len(q) / 365.25
eta_t = lambda x: np.where(x < .10, 0, .89 - .12 * (1 - np.clip(x, 0, 1)) ** 3)
lee = lambda n: gpd.read_file(B / f"datos/ingemmet/restr_{n}.geojson").to_crs(32719)
REST = {n: lee(n) for n in ("paisaje_cultural", "area_natural", "amortiguamiento", "zonas_arqueologicas", "zonas_urbanas")}
PEL = gpd.read_file(B / "datos/ingemmet/peligros_region.geojson").to_crs(32719); PEL["w"] = np.where(PEL.capa.eq("zona_critica") | PEL.nivel.str.lower().eq("alto"), 3, 1)
VIAS = pd.concat([lee(n) for n in ("via_nacional", "via_departamental", "via_vecinal")]).union_all()
TILES = sorted((B / "datos/dem").glob("Copernicus_GLO30_S1*_W0*.tif"))


def mineria(bb):
    p = dict(where="1=1", geometry=",".join(map(str, bb)), geometryType="esriGeometryEnvelope", inSR=4326, outSR=4326, spatialRel="esriSpatialRelIntersects", outFields="CONCESION,TIT_CONCES,D_ESTADO,SUSTANCIA,LEYENDA", returnGeometry="true", f="geojson")
    for k in range(4):
        r = requests.get("https://geocatmin.ingemmet.gob.pe/arcgis/rest/services/SERV_CATASTRO_MINERO_WGS84/MapServer/0/query", params=p, verify=CA, timeout=120)
        if r.ok and r.text.startswith("{"): break
        time.sleep(3)
    f = r.json().get("features", [])
    return gpd.GeoDataFrame.from_features(f, crs=4326).to_crs(32719) if f else gpd.GeoDataFrame(geometry=[], crs=32719)


def sitio(rk):
    s = S.loc[rk]; bb = (min(s.lon0, s.lonP) - .05, min(s.lat0, s.latP) - .05, max(s.lon0, s.lonP) + .05, max(s.lat0, s.latP) + .05)
    z, T = merge([rasterio.open(t) for t in TILES], bounds=bb); z = z[0].astype("float64"); T = rasterio.Affine(*T[:6]) if not isinstance(T, rasterio.Affine) else T
    tmp = Path(tempfile.mkdtemp()) / "z.tif"
    with rasterio.open(tmp, "w", driver="GTiff", height=z.shape[0], width=z.shape[1], count=1, dtype="float64", crs="EPSG:4326", transform=T, nodata=-9999) as o: o.write(z, 1)
    gr = Grid.from_raster(str(tmp)); fd = gr.flowdir(gr.resolve_flats(gr.fill_depressions(gr.fill_pits(gr.read_raster(str(tmp)))))); acc = np.asarray(gr.accumulation(fd)); fd = np.asarray(fd)
    MX, MY = T.a * 107800, -T.e * 110640; rc = lambda la, lo: (int((la - T.f) / T.e), int((lo - T.c) / T.a))
    def snap(la, lo, r=2):
        i, j = rc(la, lo); w = acc[i - r:i + r + 1, j - r:j + r + 1]; k = np.unravel_index(w.argmax(), w.shape); return i - r + k[0], j - r + k[1]
    cap, cm = snap(s.lat0, s.lon0), snap(s.latP, s.lonP)
    print(f'   acc captación={acc[cap]*.00092:.0f} km2 (barrido {s.A:.0f})', flush=True)
    path = [cap]
    while path[-1] != cm and len(path) < 2000:
        c = int(fd[path[-1]])
        if c not in DIR: print("   aviso: dirección de flujo indefinida en", path[-1]); break
        di, dj = DIR[c]; path.append((path[-1][0] + di, path[-1][1] + dj))
        if not (2 < path[-1][0] < z.shape[0] - 3 and 2 < path[-1][1] < z.shape[1] - 3): break
        if math.hypot((path[-1][0] - cm[0]) * MY, (path[-1][1] - cm[1]) * MX) < 45: break
    zp = np.minimum.accumulate([np.median(z[max(0, a - 2):a + 3, max(0, b - 2):b + 3]) for a, b in path]); Zc, Zm = zp[0], zp[-1]; Hb = Zc - Zm
    Lr = sum(math.hypot((a2 - a1) * MY, (b2 - b1) * MX) for (a1, b1), (a2, b2) in zip(path, path[1:]))
    gy, gx = np.gradient(z, MY, MX); pend = np.hypot(gx, gy); n = z.size; idx = np.arange(n).reshape(z.shape); I, J = np.indices(z.shape)
    pa = np.array(path); sel = pa[::max(1, len(pa) // 60)]
    kk = np.argmin(((I[..., None] - sel[:, 0]) * MY) ** 2 + ((J[..., None] - sel[:, 1]) * MX) ** 2, axis=-1); kk = np.clip(kk, 1, len(sel) - 2)
    cr = (sel[kk + 1, 1] - sel[kk - 1, 1]) * (I - sel[kk, 0]) - (sel[kk + 1, 0] - sel[kk - 1, 0]) * (J - sel[kk, 1]); lados = {"izquierda": cr < 0, "derecha": cr > 0}
    out = []
    for mar, lado in lados.items():
        cerca = np.hypot((I - cap[0]) * MY, (J - cap[1]) * MX) < 150; b = ((z > Zc - 30) & (z < Zc + 30) & lado) | (cerca & (z < Zc + 60)); R, Cc, W = [], [], []
        for di, dj in [(0, 1), (1, 0), (1, 1), (1, -1)]:
            p = (slice(0, z.shape[0] - di), slice(max(0, -dj), z.shape[1] - max(0, dj))); qq = (slice(di, z.shape[0]), slice(max(0, dj), z.shape[1] + min(0, dj))); ok = b[p] & b[qq]
            R.append(idx[p][ok]); Cc.append(idx[qq][ok]); W.append(np.full(ok.sum(), math.hypot(di * MY, dj * MX)))
        G = coo_matrix((np.concatenate(W), (np.concatenate(R), np.concatenate(Cc))), shape=(n, n)).tocsr()
        ds, pr = dijkstra(G, directed=False, indices=idx[cap], return_predecessors=True); ds = ds.reshape(z.shape)
        dh = np.where(np.isfinite(ds) & (z > Zc - 30), np.hypot((I - cm[0]) * MY, (J - cm[1]) * MX), np.inf); qn = np.unravel_index(dh.argmin(), dh.shape)
        if not np.isfinite(dh[qn]) or dh[qn] > 2500: out.append(dict(margen=mar, ok=False)); continue
        ruta, m_ = [], idx[qn]
        while m_ >= 0: ruta.append(np.unravel_index(m_, z.shape)); m_ = pr[m_]
        ruta = ruta[::-1]; xy = [(T.c + (c[1] + .5) * T.a, T.f + (c[0] + .5) * T.e) for c in ruta]
        out.append(dict(margen=mar, ok=True, Lc=float(ds[qn]), Lh=float(dh[qn]), Lt=math.hypot(dh[qn], Hb), lad70=float(np.mean([pend[c] > .7 for c in ruta])),
                        canal=LineString(xy), tub=LineString([xy[-1], (T.c + (cm[1] + .5) * T.a, T.f + (cm[0] + .5) * T.e)])))
    P0 = (T.c + (cap[1] + .5) * T.a, T.f + (cap[0] + .5) * T.e); P1 = (T.c + (cm[1] + .5) * T.a, T.f + (cm[0] + .5) * T.e)
    return dict(Zc=Zc, Zm=Zm, Hb=Hb, Lr=Lr, cap=P0, cm=P1, Lrec=math.hypot((P0[0] - P1[0]) * 107800, (P0[1] - P1[1]) * 110640), op=out, bb=bb, rio=LineString([(T.c + (b + .5) * T.a, T.f + (a + .5) * T.e) for a, b in path]))


def economia(Qmes, Hb, Lc, Lt, cond_tunel, dLT, F_lad, Lrec, Lh):
    best = None
    for f in (.4, .6, .8, 1.0, 1.25, 1.5, 2.0):
        Qd = f * Qmes.mean(); s_ = Qmes[MES] * ratio; dsp = np.clip(s_ - .15 * Qmes[MES], 0, None); qq = np.minimum(dsp, Qd); qu = Qd / 2; qq = np.where(qq < .1 * qu, 0, qq); x = np.where(qq <= qu, qq / qu, qq / Qd)
        Hn = .96 * Hb - .001 * Lc; E = (g * qq * eta_t(x) * .96 * .99).sum() * 24 / 1e3 / NA * Hn; P = g * Qd * Hn * .89 * .96 * .99
        canal = R0["04"] / 3200 * Lc * (Qd / 3) ** .5 * F_lad; tunel = max(Lrec - Lh, 0) * US_TUNEL / 1e6 + .3; cond = tunel if cond_tunel else canal
        D = math.sqrt(4 * Qd / math.pi / 3.3); esp = max((D * 1000 + 508) / 400, 6, 1000 * 1000 * g * Hb * .6 * 1.15 * D / (2 * 150e6 * .9) + 2) / 1000
        tub = math.pi * D * esp * Lt * 7850 * 1.1 * 4 / 1e6 + R0["06"] * Lt / 1150; lt = R0["10fijo"] + R0["10km"] * dLT * 1.25 * (1.8 if P > 25000 else 1)
        boc = R0["02"] * (295 * (Qmes.mean() / 2.2) ** .75 / 112.4) ** .5; eq = (R0["08x"] + R0["09"]) * (P / 7195) ** .7
        civ = R0["01"] * 1.2 + (R0["03"] + R0["05"]) * (Qd / 3) ** .7 * 1.3 + R0["07"] * (P / 7195) ** .4 + R0["11"]
        Inv = (boc + cond + tub + eq + lt + civ) * 1.18 * 1.06; lcoe = (Inv * crf + OM * Inv) * 1e6 / E; van = (E * PRECIO / 1e6 - OM * Inv) / crf - Inv
        fl = [-Inv * .4, -Inv * .6] + [E * PRECIO / 1e6 - OM * Inv] * VIDA
        try: tir = brentq(lambda r: sum(v / (1 + r) ** t for t, v in enumerate(fl)), -.9, 2)
        except ValueError: tir = float("nan")
        r = dict(Qd=Qd, MW=P / 1e3, GWh=E / 1e3, FP=E / (P * 8.76), Inv=Inv, LCOE=lcoe, VAN=van, TIR=tir, conduccion=cond, tuberia=tub, linea=lt, equipos=eq)
        if best is None or lcoe < best["LCOE"]: best = r
    return best


filas, geo = [], []
for rk, nom in SITIOS.items():
    s = S.loc[rk]; k0 = int(np.argmin((C["lat"] - s.lat0) ** 2 + (C["lon"] - s.lon0) ** 2 + (np.abs(C["A"] - s.A) > 5) * 9)); Qg = C["Qmes"][:, k0].astype(float)
    d = sitio(rk); mins = mineria(d["bb"]); cm_utm = gpd.GeoSeries([Point(d["cm"])], crs=4326).to_crs(32719).iloc[0]
    dLT = math.hypot((d["cm"][1] + 14.679) * 110640, (d["cm"][0] + 69.534) * 107800) / 1e3
    for o in d["op"]:
        if not o["ok"]: print(nom, o["margen"], "sin trazo"); continue
        tr = gpd.GeoSeries([o["canal"], o["tub"]], crs=4326).to_crs(32719); traza = tr.union_all(); buf = traza.buffer(300)
        pel = PEL[PEL.intersects(buf)]; mn = mins[mins.intersects(traza.buffer(50))] if len(mins) else mins
        fl = {n: bool(R.intersects(traza.buffer(50 if n != "zonas_arqueologicas" else 200)).any()) for n, R in REST.items()}
        F_lad = 1.5 if o["lad70"] > .6 else (1.25 if o["lad70"] > .3 else 1.0)
        for tun in (False, True):
            row = dict(rank=rk, sitio=nom, margen=o["margen"], conduccion="túnel" if tun else "canal", A=round(float(C["A"][k0])), Zc=round(d["Zc"]), Zm=round(d["Zm"]), Hb=round(d["Hb"]), L_rio=round(d["Lr"]), L_canal=round(o["Lc"]), L_tunel=round(max(d["Lrec"] - o["Lh"], 0)),
                       L_tub=round(o["Lt"]), ladera70=round(o["lad70"], 2), dLT_km=round(dLT, 1), dist_via_km=round(cm_utm.distance(VIAS) / 1e3, 1), peligros=int(pel.w.sum()),
                       peligros_txt="; ".join(sorted(set((pel.sector.str[:22] + " (" + pel.capa + ")").tolist())))[:250], concesiones=len(mn), concesiones_txt="; ".join(mn.get("CONCESION", pd.Series(dtype=str)).astype(str).str[:25].tolist())[:250],
                       **{f"r_{k}": v for k, v in fl.items()}, lat_cap=round(d["cap"][1], 5), lon_cap=round(d["cap"][0], 5), lat_cm=round(d["cm"][1], 5), lon_cm=round(d["cm"][0], 5))
            for esc, K in (("cons", K_C), ("gr2m", 1.0)):
                e = economia(Qg * K, d["Hb"], o["Lc"], o["Lt"], tun, dLT, F_lad, d["Lrec"], o["Lh"]); row.update({f"{k}_{esc}": (round(v, 3) if isinstance(v, float) else v) for k, v in e.items()}); row[f"Qmed_{esc}"] = round(float(Qg.mean() * K), 2)
            filas.append(row)
        geo += [dict(rank=rk, sitio=nom, margen=o["margen"], tipo="canal", geometry=o["canal"]), dict(rank=rk, sitio=nom, margen=o["margen"], tipo="tuberia", geometry=o["tub"])]
    geo += [dict(rank=rk, sitio=nom, margen="", tipo="rio", geometry=d["rio"]), dict(rank=rk, sitio=nom, margen="", tipo="captacion", geometry=Point(d["cap"])), dict(rank=rk, sitio=nom, margen="", tipo="casa_maquinas", geometry=Point(d["cm"]))]
    print(f"{nom}: Hb={d['Hb']:.0f} (barrido {s.Hb:.0f}), L_rio={d['Lr']:.0f}, concesiones en zona={len(mins)}", flush=True)
D = pd.DataFrame(filas); D.to_csv(B / "resultados/fase3_detalle.csv", index=False); gpd.GeoDataFrame(geo, crs=4326).to_file(B / "gis/fase3_detalle.geojson", driver="GeoJSON")
pd.set_option("display.width", 260); pd.set_option("display.max_colwidth", 60)
print(D[["sitio", "margen", "conduccion", "A", "Hb", "L_canal", "L_tunel", "L_tub", "ladera70", "dLT_km", "Qmed_cons", "MW_cons", "GWh_cons", "Inv_cons", "LCOE_cons", "TIR_cons", "LCOE_gr2m", "TIR_gr2m", "peligros", "concesiones"]].round(2).to_string())
print(D[["sitio", "margen", "r_paisaje_cultural", "r_area_natural", "r_amortiguamiento", "r_zonas_arqueologicas", "r_zonas_urbanas", "dist_via_km", "peligros_txt", "concesiones_txt"]].drop_duplicates(["sitio", "margen"]).to_string())
