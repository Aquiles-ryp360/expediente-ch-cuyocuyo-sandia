"""Mosaico regional a 60 m (4 hojas GLO-30), direcciones de flujo y traza del río Sandia aguas abajo. Salida: datos/dem/region60.npz"""
from pathlib import Path
import numpy as np, rasterio, tempfile
from rasterio.merge import merge
from rasterio.enums import Resampling
from pysheds.grid import Grid
if not hasattr(np, "in1d"): np.in1d = np.isin
B = Path(__file__).resolve().parent.parent; D = B / "datos/dem"
BB = (-70.0, -15.0, -68.0, -13.0)
srcs = [rasterio.open(p) for p in sorted(D.glob("Copernicus_GLO30_S1*_W0*.tif"))]
z, T = merge(srcs, bounds=BB, res=(1 / 1800, 1 / 1800), resampling=Resampling.average); z = z[0].astype("float32")
tmp = Path(tempfile.mkdtemp()) / "r.tif"
with rasterio.open(tmp, "w", driver="GTiff", height=z.shape[0], width=z.shape[1], count=1, dtype="float32", crs="EPSG:4326", transform=T, nodata=-9999) as o: o.write(z, 1)
g = Grid.from_raster(str(tmp)); dem = g.read_raster(str(tmp)); f = g.resolve_flats(g.fill_depressions(g.fill_pits(dem))); fd = g.flowdir(f); acc = g.accumulation(fd)
np.savez_compressed(D / "region60.npz", z=z, fd=np.asarray(fd).astype("int16"), acc=np.asarray(acc).astype("float32"), T=np.array(T)[:6])
DIR = {64: (-1, 0), 128: (-1, 1), 1: (0, 1), 2: (1, 1), 4: (1, 0), 8: (1, -1), 16: (0, -1), 32: (-1, -1)}; fd = np.asarray(fd); acc = np.asarray(acc)
PX = (T.a * 107800) * (-T.e * 110640) / 1e6; i, j = int((-14.4703 - T.f) / T.e), int((-69.5372 - T.c) / T.a); r = 10
k = np.unravel_index(acc[i-r:i+r+1, j-r:j+r+1].argmax(), (2*r+1, 2*r+1)); i, j = i-r+k[0], j-r+k[1]; s = 0; last = -9e9; pa = acc[i, j]
while False and 0 < i < z.shape[0]-1 and 0 < j < z.shape[1]-1:
    a = acc[i, j]
    if s - last > 2500 or (a - pa) * PX > 40: print(f"s={s/1e3:6.1f} {T.f+(i+.5)*T.e:.4f} {T.c+(j+.5)*T.a:.4f} z={z[i,j]:5.0f} A={a*PX:7.0f}" + ("  <- afluente %.0f km2" % ((a-pa)*PX) if (a-pa)*PX > 40 else "")); last = s
    pa = a; di, dj = DIR[int(fd[i, j])]; s += np.hypot(di * 110640 * T.e, dj * 107800 * T.a); i += di; j += dj
