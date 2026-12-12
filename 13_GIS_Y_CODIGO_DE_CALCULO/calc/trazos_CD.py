"""Trazos referenciales de canal y tubería de C y D por cada margen, sobre el DEM GLO-30. Salida: gis/fase2_trazos.geojson, resultados/fase2_trazos.json"""
import json
from pathlib import Path
import geopandas as gpd, numpy as np, pandas as pd, rasterio
from rasterio.windows import from_bounds
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from shapely.geometry import LineString
B = Path(__file__).resolve().parent.parent
with rasterio.open(B / "datos/dem/Copernicus_GLO30_S15_W070.tif") as d:
    w = from_bounds(-69.54, -14.44, -69.44, -14.33, d.transform).round_offsets().round_lengths(); z = d.read(1, window=w).astype(float); T = d.window_transform(w)
MX, MY = abs(T.a) * 107800, abs(T.e) * 110640; gy, gx = np.gradient(z, MY, MX); pend = np.hypot(gx, gy)
rio = pd.read_csv(B / "resultados/fase1_perfil_rio.csv"); alt = {a["alternativa"][0]: a for a in json.load(open(B / "resultados/fase1_alternativas.json"))["alternativas"]}
rc = lambda la, lo: (int((la - T.f) / T.e), int((lo - T.c) / T.a)); n = z.size; idx = np.arange(n).reshape(z.shape)
# margen: lado del río según el punto más cercano del talweg y el sentido del flujo
I, J = np.indices(z.shape); la, lo = T.f + (I + .5) * T.e, T.c + (J + .5) * T.a; rl, rL = rio.lat.values[::4], rio.lon.values[::4]
k = np.array([((la[i, :, None] - rl) ** 2 + (lo[i, :, None] - rL) ** 2).argmin(1) for i in range(z.shape[0])]); k = np.clip(k, 3, len(rl) - 4)
cr = (rL[k + 3] - rL[k - 3]) * (la - rl[k]) - (rl[k + 3] - rl[k - 3]) * (lo - rL[k]); izq = cr > 0
geo, out = [], []
for a in "CD":
    A = alt[a]; zc = A["Z_cap"]; cap, cm = rc(A["lat_cap"], A["lon_cap"]), rc(A["lat_cm"], A["lon_cm"])
    for mar in ("izquierda", "derecha"):
        lado = izq if mar == "izquierda" else ~izq; cerca = np.hypot((I - cap[0]) * MY, (J - cap[1]) * MX) < 150
        b = ((z > zc - 30) & (z < zc + 30) & lado) | (cerca & (z < zc + 60)); R, C, W = [], [], []
        for di, dj in [(0, 1), (1, 0), (1, 1), (1, -1)]:
            p = (slice(0, z.shape[0] - di), slice(max(0, -dj), z.shape[1] - max(0, dj))); q = (slice(di, z.shape[0]), slice(max(0, dj), z.shape[1] + min(0, dj))); ok = b[p] & b[q]
            R.append(idx[p][ok]); C.append(idx[q][ok]); W.append(np.full(ok.sum(), np.hypot(di * MY, dj * MX)))
        G = coo_matrix((np.concatenate(W), (np.concatenate(R), np.concatenate(C))), shape=(n, n)).tocsr()
        ds, pr = dijkstra(G, directed=False, indices=idx[cap], return_predecessors=True); dh = np.hypot((I - cm[0]) * MY, (J - cm[1]) * MX); dh = np.where(np.isfinite(ds.reshape(z.shape)) & (z > zc - 30), dh, np.inf)
        q = np.unravel_index(dh.argmin(), dh.shape)
        if dh[q] > 1500: print(a, mar, "sin trazo continuo (tubería > 1.5 km):", round(dh[q])); continue
        ruta, m_ = [], idx[q]
        while m_ >= 0: ruta.append(np.unravel_index(m_, z.shape)); m_ = pr[m_]
        ruta = ruta[::-1]; pe = np.array([pend[c] for c in ruta]); Lt = float(np.hypot(dh[q], A["Hb"]))
        xy = [(lo[c], la[c]) for c in ruta]; g = LineString(xy)
        out.append(dict(alt=a, margen=mar, L_canal=round(float(ds[idx[q]])), L_tub=round(Lt), pend_media_pct=round(100 * pe.mean()), pct_mayor_70=round(100 * (pe > .7).mean()), pct_mayor_100=round(100 * (pe > 1.).mean())))
        geo += [dict(alt=a, margen=mar, tipo="canal", geometry=g), dict(alt=a, margen=mar, tipo="tuberia", geometry=LineString([xy[-1], (A["lon_cm"], A["lat_cm"])]))]
json.dump(out, open(B / "resultados/fase2_trazos.json", "w"), indent=1); g = gpd.GeoDataFrame(geo, crs=4326); g.to_file(B / "gis/fase2_trazos.geojson", driver="GeoJSON"); print(pd.DataFrame(out).to_string())
pts = {f"{r.alt}_{r.margen[:3]}": [[round(c, 5) for c in r.geometry.interpolate(f, normalized=True).coords[0]] for f in np.linspace(0, 1, 40)] for r in g[g.tipo == "canal"].itertuples()}; print(json.dumps(pts))
