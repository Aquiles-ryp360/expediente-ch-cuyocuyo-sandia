"""
Caudal medio mensual en cada tramo de río de la región (grilla 60 m), a partir de la escorrentía por subcuenca de
PISCO_HyM_GR2M v1.1 (SENAMHI, 1981-2016) acumulada sobre las direcciones de flujo del DEM.
Factor K: GR2M vs la hidrología de la fase 2 en la captación C (K<1: GR2M da más agua que nuestro escenario medio).
Salida: datos/region_cauces.npz (celdas con A >= 30 km2: i, j, lon, lat, z, A, Qmes[12], borde)
"""
import json, tempfile
from pathlib import Path
import geopandas as gpd, numpy as np, pandas as pd, rasterio
from rasterio.features import rasterize
from pysheds.grid import Grid
if not hasattr(np, "in1d"): np.in1d = np.isin
B = Path(__file__).resolve().parent.parent; d = np.load(B / "datos/dem/region60.npz"); z, fd, acc, T = d["z"], d["fd"], d["acc"], d["T"]
tr = rasterio.Affine(*T); PX = (T[0] * 107800) * (-T[4] * 110640) / 1e6; DIAS = np.array([31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])
sb = gpd.read_file(B / "datos/senamhi/gr2m/subcuencas_bbox.geojson"); RU = pd.read_csv(B / "datos/senamhi/gr2m/RU_bbox_1981_2016.csv", index_col=0)
RU.index = RU.index.astype(str); clim = RU.groupby(RU.index.str[-2:]).mean()            # mm/mes, 12 x COMID
com = rasterize(((g, int(c)) for g, c in zip(sb.geometry, sb.COMID)), out_shape=z.shape, transform=tr, fill=0, dtype="int32")
tmp = Path(tempfile.mkdtemp()); 
def ras(a, n):
    with rasterio.open(tmp / n, "w", driver="GTiff", height=z.shape[0], width=z.shape[1], count=1, dtype=a.dtype, crs="EPSG:4326", transform=tr) as o: o.write(a, 1)
    return str(tmp / n)
g = Grid.from_raster(ras(z, "z.tif")); FD = g.read_raster(ras(fd.astype("int32"), "fd.tif"))
borde = np.zeros(z.shape, "float32"); borde[[0, -1], :] = 1; borde[:, [0, -1]] = 1; borde[com == 0] = 1          # fuera de subcuencas o borde: contamina
cau = acc * PX >= 30; ii, jj = np.where(cau)
def acum(w): return np.asarray(g.accumulation(FD, weights=g.read_raster(ras(w.astype("float32"), "w.tif"))))[ii, jj]
Qm = np.zeros((12, len(ii)), "float32")
for m in range(12):
    lut = np.zeros(com.max() + 1, "float32"); lut[clim.columns.astype(int)] = clim.iloc[m].values
    Qm[m] = acum(lut[com] * PX * 1e6 / 1000 / (DIAS[m] * 86400))            # m3/s
bd = acum(borde) / acc[ii, jj]          # fracción del área sin datos GR2M o fuera del recorte
np.savez_compressed(B / "datos/region_cauces.npz", i=ii, j=jj, lon=T[2] + (jj + .5) * T[0], lat=T[5] + (ii + .5) * T[4], z=z[ii, jj], A=acc[ii, jj] * PX, Qmes=Qm, borde=bd, T=T)
k = np.argmin((T[5] + (ii + .5) * T[4] + 14.4156) ** 2 + (T[2] + (jj + .5) * T[0] + 69.4931) ** 2 + (acc[ii, jj] * PX < 250) * 9)
print(f"celdas de cauce: {len(ii)}  en captación C: A={acc[ii[k],jj[k]]*PX:.0f} km2, Q GR2M={Qm[:,k].mean():.2f} m3/s -> K={2.20/Qm[:,k].mean():.3f}")
json.dump(dict(K=round(float(2.20 / Qm[:, k].mean()), 3), Q_GR2M_C=round(float(Qm[:, k].mean()), 2)), open(B / "resultados/fase3_K.json", "w"))
for la, lo, n in [(-14.3239, -69.4636, "Sandia"), (-14.1731, -69.3025, "tras afluente 900"), (-13.9025, -69.4836, "tras afluente 850"), (-13.8747, -69.6736, "tras afluente 911")]:
    k = np.argmin(((T[5] + (ii + .5) * T[4]) - la) ** 2 + ((T[2] + (jj + .5) * T[0]) - lo) ** 2 - 1e-9 * acc[ii, jj]); print(n, round(acc[ii[k], jj[k]] * PX), "km2 Q=", round(Qm[:, k].mean(), 1), "fraccion sin dato", round(float(bd[k]), 3))
