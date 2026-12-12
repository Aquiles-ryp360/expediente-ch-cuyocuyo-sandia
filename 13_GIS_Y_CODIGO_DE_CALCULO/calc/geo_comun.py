"""
Geometría común usada por complementos.py, mapas.py y planos:
  - eje del río Inambari tomado del DEM Copernicus GLO-30 (60 m), desde ~6 km aguas arriba de la captación
    hasta ~4 km aguas abajo de la casa de máquinas;
  - trazo de la LT 138 kV por la vía de acceso (PU-503, PU-106, ...) hasta la SET Ananea, con cotas del DEM
    (generado por calc/sitio_config.py en gis/lt_trazo.geojson);
  - canal y tubería trazados sobre el DEM de 30 m (gis/rio_eje.geojson).
Los trazos son de PREFACTIBILIDAD: se reemplazan por topografía en el estudio definitivo.
"""
import json
import math
from pathlib import Path

import geopandas as gpd
import numpy as np
from pyproj import Transformer

BASE = Path(__file__).resolve().parent.parent
CFG = json.load(open(BASE / "datos" / "sitio.json"))
to_utm = Transformer.from_crs("EPSG:4326", "EPSG:32719", always_xy=True)
to_geo = Transformer.from_crs("EPSG:32719", "EPSG:4326", always_xy=True)
DIR = {64: (-1, 0), 128: (-1, 1), 1: (0, 1), 2: (1, 1), 4: (1, 0), 8: (1, -1), 16: (0, -1), 32: (-1, -1)}


def _dem60():
    d = np.load(BASE / "datos" / "dem" / "region60.npz")
    return d["z"], d["fd"], d["acc"], d["T"]


def eje_rio(n=400, km_arriba=6.0, km_abajo=4.0):
    """Eje del río (lon, lat) del DEM: sube por el cauce de mayor área y baja por las direcciones de flujo."""
    z, fd, acc, T = _dem60()
    rc = lambda lo, la: (int((la - T[5]) / T[4]), int((lo - T[2]) / T[0]))
    def snap(p, r=3):
        i, j = rc(*p); w = acc[i - r:i + r + 1, j - r:j + r + 1]; k = np.unravel_index(w.argmax(), w.shape); return i - r + k[0], j - r + k[1]
    paso = lambda a, b: math.hypot((a[0] - b[0]) * 110640 * T[4], (a[1] - b[1]) * 107800 * T[0])
    arriba, c, L = [], snap((CFG["lon_cap"], CFG["lat_cap"])), 0.0
    while L < km_arriba * 1e3:
        cand = [(c[0] - di, c[1] - dj) for code, (di, dj) in DIR.items() if fd[c[0] - di, c[1] - dj] == code]
        if not cand: break
        nx_ = max(cand, key=lambda q: acc[q]); L += paso(c, nx_); c = nx_; arriba.append(c)
    abajo, c, L = [snap((CFG["lon_cap"], CFG["lat_cap"]))], snap((CFG["lon_cap"], CFG["lat_cap"])), 0.0
    fin = snap((CFG["lon_cm"], CFG["lat_cm"])); pasado = None
    while True:
        di, dj = DIR[int(fd[c])]; nx_ = (c[0] + di, c[1] + dj); L_ = paso(c, nx_); c = nx_; abajo.append(c)
        if pasado is None and math.hypot((c[0] - fin[0]) * 110640 * T[4], (c[1] - fin[1]) * 107800 * T[0]) < 90: pasado = 0.0
        if pasado is not None:
            pasado += L_
            if pasado > km_abajo * 1e3: break
        if len(abajo) > 5000: break
    cel = arriba[::-1] + abajo
    xy = np.array([(T[2] + (j + .5) * T[0], T[5] + (i + .5) * T[4]) for i, j in cel])
    s = np.r_[0, np.cumsum(np.hypot(np.diff(xy[:, 0]) * 107800, np.diff(xy[:, 1]) * 110640))]
    t = np.linspace(0, s[-1], n)
    return np.c_[np.interp(t, s, xy[:, 0]), np.interp(t, s, xy[:, 1])]


def _lt():
    g = gpd.read_file(BASE / "gis" / "lt_trazo.geojson").iloc[0]
    zz = json.loads(g.z) if isinstance(g.z, str) else list(g.z)
    return np.array(g.geometry.coords), np.array(zz, float)


def vertices_lt():
    """Vértices UTM (m) del trazo de la LT 138 kV, desde el pórtico de la central hasta la SET Ananea."""
    c, _ = _lt()
    x, y = to_utm.transform(c[:, 0], c[:, 1])
    return np.c_[x, y]


def cota_lt(prog):
    """Cota del terreno (m s.n.m.) en una progresiva de la LT, interpolada entre los vértices (DEM 60 m)."""
    v = vertices_lt(); _, zz = _lt()
    s = np.r_[0, np.cumsum(np.hypot(np.diff(v[:, 0]), np.diff(v[:, 1])))]
    return np.interp(prog, s, zz)


def obras_lineas():
    """Canal y tubería forzada (lon, lat) sobre el DEM de 30 m."""
    g = gpd.read_file(BASE / "gis" / "rio_eje.geojson")
    return np.array(g.geometry.iloc[1].coords), np.array(g.geometry.iloc[2].coords)


def perfil_terreno(n=400):
    """Terreno (DEM 30 m) a lo largo de canal + tubería: devuelve distancia (m) sobre el trazo y cota (m s.n.m.)."""
    import rasterio
    from rasterio.merge import merge
    can, tub = obras_lineas(); ln = np.vstack([can, tub[1:]])
    tif = [rasterio.open(f) for f in sorted((BASE / "datos" / "dem").glob("Copernicus_GLO30_S1*_W0*.tif"))]
    z, T = merge(tif, bounds=(ln[:, 0].min() - .01, ln[:, 1].min() - .01, ln[:, 0].max() + .01, ln[:, 1].max() + .01))
    d = np.r_[0, np.cumsum(np.hypot(np.diff(ln[:, 0]) * 107800, np.diff(ln[:, 1]) * 110640))]
    s = np.linspace(0, d[-1], n); px, py = np.interp(s, d, ln[:, 0]), np.interp(s, d, ln[:, 1])
    return s, np.array([z[0][int((y - T.f) / T.e), int((x - T.c) / T.a)] for x, y in zip(px, py)])
