"""
FASE 1 — SITIO REAL A PARTIR DEL DEM (Copernicus GLO-30, 30 m)

Traza el cauce del río Sandia, delimita las cuencas, obtiene el perfil y compara alternativas de emplazamiento.
Entrada : datos/dem/Copernicus_GLO30_S15_W070.tif
Salida  : gis/fase1_*.geojson, resultados/fase1_perfil_rio.csv, resultados/fase1_alternativas.json,
          figuras/fase1_mapa.png, figuras/fase1_perfil.png
Entorno : ~/.venvs/pch/bin/python calc/sitio_dem.py

ALCANCE: prefactibilidad. GLO-30 es un modelo de SUPERFICIE (error vertical típico de varios metros, mayor en valles
encañonados). No reemplaza topografía. Los caudales son ESTIMADOS (lluvia de estación x coef. de escorrentía), no aforados.
"""
import json
import tempfile
from pathlib import Path

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import rasterio
from matplotlib.colors import LightSource
from pysheds.grid import Grid
from rasterio.features import shapes
from rasterio.windows import from_bounds
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from shapely.geometry import LineString, Point, shape
from shapely.ops import unary_union

B = Path(__file__).resolve().parent.parent
FIG, RES, GIS = B / "figuras", B / "resultados", B / "gis"
if not hasattr(np, "in1d"):
    np.in1d = np.isin

# ---------------- SUPUESTOS HIDROLÓGICOS (fase 1) ----------------
P_EST = 695.0                    # mm/año, estación Cuyocuyo 3414 m, normal SENAMHI 1991-2020 (fuente secundaria: Wikipedia)
C_ESC = dict(bajo=0.31, medio=0.39, alto=0.50)   # 0.39 = RU/PR de PISCO_HyM_GR2M (COMID 3363); 0.31 y 0.50 = banda supuesta
RU_MES = np.array([55, 64, 64, 41, 28, 20, 16, 14, 14, 15, 16, 34.])   # régimen mensual GR2M, COMID 3363 (mm)
DIAS = np.array([31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])
K_MES = (RU_MES / DIAS) / (RU_MES.sum() / DIAS.sum())
F_ECO = 0.15                     # R.J. 267-2019-ANA, Anexo I, 4.2 (valor de referencia)
ETA, PERD = 0.846, 0.04          # rendimiento global del Vol. 05; pérdidas hidráulicas = 4 % de Hb
# nombre: (cota de captación, cota de casa de máquinas)
ALT = {"A (diseño actual reubicado)": (3240, 2940), "B (salto largo, antes de la 2.ª confluencia)": (3280, 2825),
       "C (aguas abajo de la 2.ª confluencia)": (2795, 2495), "D (C con salto largo)": (2795, 2320)}

# ---------------- DEM Y DIRECCIONES DE FLUJO ----------------
with rasterio.open(B / "datos/dem/Copernicus_GLO30_S15_W070.tif") as d:
    w = from_bounds(-69.80, -14.75, -69.30, -14.20, d.transform).round_offsets().round_lengths()
    z = d.read(1, window=w).astype("float64"); T = d.window_transform(w)
tmp = Path(tempfile.mkdtemp()) / "dem.tif"
with rasterio.open(tmp, "w", driver="GTiff", height=z.shape[0], width=z.shape[1], count=1, dtype="float64",
                   crs="EPSG:4326", transform=T, nodata=-9999) as o:
    o.write(z, 1)
g = Grid.from_raster(str(tmp)); dem = g.read_raster(str(tmp))
fd_ = g.flowdir(g.resolve_flats(g.fill_depressions(g.fill_pits(dem))))
acc, fd = np.asarray(g.accumulation(fd_)), np.asarray(fd_)
DIR = {64: (-1, 0), 128: (-1, 1), 1: (0, 1), 2: (1, 1), 4: (1, 0), 8: (1, -1), 16: (0, -1), 32: (-1, -1)}
MX, MY = abs(T.a) * 111320 * np.cos(np.radians(14.45)), abs(T.e) * 110640
PX = MX * MY / 1e6
lola = lambda i, j: (T.c + (j + .5) * T.a, T.f + (i + .5) * T.e)

# ---------------- CAUCE Y PERFIL ----------------
i, j = int((-14.4703 - T.f) / T.e), int((-69.5372 - T.c) / T.a); r = 20
k = np.unravel_index(acc[i-r:i+r+1, j-r:j+r+1].argmax(), (2*r+1, 2*r+1)); i, j = i-r+k[0], j-r+k[1]
fil, s = [], 0.0
while s < 24000:
    lo, la = lola(i, j); fil.append((s, lo, la, z[i, j], acc[i, j] * PX, i, j))
    di, dj = DIR[fd[i, j]]; s += np.hypot(di * MY, dj * MX); i += di; j += dj
rio = pd.DataFrame(fil, columns=["s_m", "lon", "lat", "z_dem", "A_km2", "i", "j"])
# perfil monótono: promedio de las envolventes descendentes (elimina saltos de la superficie DSM)
v = rio.z_dem.rolling(9, center=True, min_periods=1).median().values
rio["z"] = (np.minimum.accumulate(v) + np.maximum.accumulate(v[::-1])[::-1]) / 2
rio.drop(columns=["i", "j"]).round(6).to_csv(RES / "fase1_perfil_rio.csv", index=False)
conf = rio[rio.A_km2.diff() > 15]


def cuenca(i, j):
    m = np.zeros(z.shape, bool); m[i, j] = True; st = [(i, j)]; borde = False
    while st:
        a, b = st.pop()
        for c, (di, dj) in DIR.items():
            p, q = a - di, b - dj
            if not (0 <= p < z.shape[0] and 0 <= q < z.shape[1]):
                borde = True
            elif not m[p, q] and fd[p, q] == c:
                m[p, q] = True; st.append((p, q))
    assert not borde, "la cuenca toca el borde del recorte"
    return m


def canal(cap, cm, zc):
    """Canal por la ladera (banda de cota zc-30..zc+30) hasta la celda más próxima a la casa de máquinas: (L_canal, L_horiz tubería)."""
    band = (z > zc - 30) & (z < zc + 30)
    I0, I1 = min(cap[0], cm[0]) - 60, max(cap[0], cm[0]) + 60; J0, J1 = min(cap[1], cm[1]) - 60, max(cap[1], cm[1]) + 60
    b = band[I0:I1, J0:J1]; n = b.size; idx = np.arange(n).reshape(b.shape); R, C, W = [], [], []
    for di, dj in [(0, 1), (1, 0), (1, 1), (1, -1)]:
        a = (slice(0, b.shape[0]-di), slice(max(0, -dj), b.shape[1]-max(0, dj)))
        c = (slice(di, b.shape[0]), slice(max(0, dj), b.shape[1]+min(0, dj)))
        ok = b[a] & b[c]; R.append(idx[a][ok]); C.append(idx[c][ok]); W.append(np.full(ok.sum(), np.hypot(di*MY, dj*MX)))
    G = coo_matrix((np.concatenate(W), (np.concatenate(R), np.concatenate(C))), shape=(n, n)).tocsr()
    ds, pr = dijkstra(G, directed=False, indices=idx[cap[0]-I0, cap[1]-J0], return_predecessors=True); ds = ds.reshape(b.shape)
    ii, jj = np.mgrid[I0:I1, J0:J1]; dh = np.hypot((ii - cm[0]) * MY, (jj - cm[1]) * MX)
    dh = np.where(np.isfinite(ds), dh, np.inf); q = np.unravel_index(dh.argmin(), dh.shape)
    ruta, n_ = [], idx[q]
    while n_ >= 0:
        a, c = np.unravel_index(n_, b.shape); ruta.append(lola(a + I0, c + J0)); n_ = pr[n_]
    return float(ds[q]), float(dh[q]), ruta[::-1]


# ---------------- ALTERNATIVAS ----------------
out, geo, masks = [], [], {}
for nom, (zc, zm) in ALT.items():
    a, m = rio.iloc[(rio.z - zc).abs().argmin()], rio.iloc[(rio.z - zm).abs().argmin()]
    M = cuenca(int(a.i), int(a.j)); masks[nom[0]] = M; A = M.sum() * PX; Hb = zc - zm
    Lc, Lh, ruta = canal((int(a.i), int(a.j)), (int(m.i), int(m.j)), zc)
    row = dict(alternativa=nom, lat_cap=round(a.lat, 5), lon_cap=round(a.lon, 5), Z_cap=zc, lat_cm=round(m.lat, 5),
               lon_cm=round(m.lon, 5), Z_cm=zm, Hb=Hb, A_km2=round(A, 1), z_med_cuenca=round(float(z[M].mean())),
               L_rio=round(m.s_m - a.s_m), L_canal=round(Lc), L_tub=round(np.hypot(Lh, Hb)))
    for c, v_ in C_ESC.items():
        Qm = A * P_EST * v_ / 31536; Qd = Qm                               # Qd indicativo = caudal medio
        q = np.minimum(Qm * K_MES * (1 - F_ECO), Qd)
        P = 9.81 * ETA * Hb * (1 - PERD)
        row[f"Qmed_{c}"] = round(Qm, 2); row[f"MW_{c}"] = round(P * Qd / 1e3, 2); row[f"GWh_{c}"] = round(float((P * q * DIAS * 24).sum() / 1e6), 1)
    out.append(row)
    geo += [dict(alt=nom[0], tipo="captacion", geometry=Point(a.lon, a.lat)), dict(alt=nom[0], tipo="casa_maquinas", geometry=Point(m.lon, m.lat)),
            dict(alt=nom[0], tipo="canal_referencial", geometry=LineString(ruta)), dict(alt=nom[0], tipo="tuberia_referencial", geometry=LineString([ruta[-1], (m.lon, m.lat)]))]
json.dump(dict(supuestos=dict(P_mm=P_EST, C=C_ESC, caudal_ecologico=F_ECO, eta=ETA, perdidas=PERD, Qd="= caudal medio (indicativo)"), alternativas=out),
          open(RES / "fase1_alternativas.json", "w"), indent=1, ensure_ascii=False)
gpd.GeoDataFrame(geo, crs=4326).to_file(GIS / "fase1_obras.geojson", driver="GeoJSON")
gpd.GeoDataFrame([dict(nombre="río Sandia (talweg DEM)", geometry=LineString(rio[["lon", "lat"]].values))], crs=4326).to_file(GIS / "fase1_rio.geojson", driver="GeoJSON")
cu = [dict(alt=n, A_km2=round(M.sum() * PX, 1), geometry=unary_union([shape(s_) for s_, v_ in shapes(M.astype("uint8"), mask=M, transform=T)])) for n, M in masks.items() if n in "AC"]
cu = gpd.GeoDataFrame(cu, crs=4326); cu.to_file(GIS / "fase1_cuencas.geojson", driver="GeoJSON")

# ---------------- FIGURAS ----------------
COL = dict(A="#0B3D91", B="#1E88E5", C="#C62828", D="#FF8F00")
fig, ax = plt.subplots(figsize=(9, 10)); ext = (T.c, T.c + z.shape[1] * T.a, T.f + z.shape[0] * T.e, T.f)
ax.imshow(LightSource(315, 40).hillshade(z, vert_exag=1.2, dx=MX, dy=MY), cmap="gray", extent=ext, alpha=.75)
cu[cu.alt == "C"].boundary.plot(ax=ax, color=COL["C"], lw=1.4); cu[cu.alt == "A"].boundary.plot(ax=ax, color=COL["A"], lw=1.8)
ax.plot(rio.lon, rio.lat, color="#00B0FF", lw=2)
for r_ in out:
    c = COL[r_["alternativa"][0]]; dx = 14 if r_["alternativa"][0] in "AC" else -20
    ax.plot(r_["lon_cap"], r_["lat_cap"], "^", color=c, ms=9, mec="w"); ax.plot(r_["lon_cm"], r_["lat_cm"], "s", color=c, ms=8, mec="w")
    ax.annotate(r_["alternativa"][0], (r_["lon_cap"], r_["lat_cap"]), xytext=(dx, 6), textcoords="offset points", color=c, weight="bold", fontsize=13)
ax.plot([-69.5265, -69.5090], [-14.4478, -14.4114], "X", color="k", ms=11, mec="w", label="Puntos del expediente original (ladera)")
for n, lo, la in [("Cuyocuyo", -69.5372, -14.4703), ("Sandia", -69.4664, -14.3222)]:
    ax.plot(lo, la, "o", color="w", mec="k"); ax.annotate(n, (lo, la), xytext=(8, -4), textcoords="offset points", fontsize=10, bbox=dict(fc="w", alpha=.7, lw=0))
ax.plot([], [], "^", color="gray", label="Captación"); ax.plot([], [], "s", color="gray", label="Casa de máquinas")
ax.plot([], [], color=COL["A"], label=f"Cuenca captación A ({out[0]['A_km2']:.0f} km²)"); ax.plot([], [], color=COL["C"], label=f"Cuenca captación C ({out[2]['A_km2']:.0f} km²)")
ax.set_xlim(-69.68, -69.41); ax.set_ylim(-14.63, -14.29); ax.set_aspect(1 / np.cos(np.radians(14.45))); ax.legend(loc="lower left", fontsize=8.5)
ax.set_title("Sitio real según DEM Copernicus GLO-30"); ax.set_xlabel("Longitud"); ax.set_ylabel("Latitud")
fig.tight_layout(); fig.savefig(FIG / "fase1_mapa.png", dpi=170); plt.close(fig)

fig, ax = plt.subplots(figsize=(10, 4.6)); ax.plot(rio.s_m / 1e3, rio.z_dem, color="#bbb", lw=.8, label="DEM (superficie)"); ax.plot(rio.s_m / 1e3, rio.z, color="#00838F", lw=2, label="Talweg suavizado")
for n_, r_ in enumerate(out):
    c = COL[r_["alternativa"][0]]; s0 = rio.s_m[(rio.z - r_["Z_cap"]).abs().idxmin()] / 1e3; s1 = rio.s_m[(rio.z - r_["Z_cm"]).abs().idxmin()] / 1e3
    ax.plot([s0, s1, s1], [r_["Z_cap"], r_["Z_cap"], r_["Z_cm"]], color=c, lw=1.8, label=f"{r_['alternativa'][0]}: Hb = {r_['Hb']} m, {r_['A_km2']:.0f} km²")
for _, c in conf.iterrows():
    ax.axvline(c.s_m / 1e3, color="#999", ls=":", lw=1)
ax.set_xlabel("Distancia por el río desde Cuyocuyo (km); líneas punteadas = afluentes > 15 km²"); ax.set_ylabel("Cota (m s.n.m.)"); ax.grid(alpha=.3); ax.legend(fontsize=8.5, frameon=False)
fig.tight_layout(); fig.savefig(FIG / "fase1_perfil.png", dpi=170); plt.close(fig)

print(pd.DataFrame(out).set_index("alternativa").T.to_string()); print("\nConfluencias (>15 km2):"); print(conf[["s_m", "lat", "lon", "z", "A_km2"]].round(4).to_string(index=False))
