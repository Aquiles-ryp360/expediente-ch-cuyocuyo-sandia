"""
Geometría común (gabinete) usada por complementos.py y mapas.py:
  - eje referencial del río Sandia, que pasa por las capitales distritales de Cuyocuyo y Sandia (INEI),
    por la bocatoma y por la descarga de la casa de máquinas;
  - trazo de la LT 60 kV: paralelo al valle por la margen derecha (≈300 m del eje del río),
    desde la casa de máquinas hasta la SET de llegada al sur de la ciudad de Sandia.
Todo es REFERENCIAL: debe reemplazarse por el eje levantado en campo / DEM.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.interpolate import splprep, splev
from shapely.geometry import LineString
from pyproj import Transformer

BASE = Path(__file__).resolve().parent.parent
R = json.load(open(BASE / "resultados" / "resultados.json"))
CAPS = pd.read_csv(BASE / "gis" / "base" / "capitales_distritales_puno_INEI.csv").drop_duplicates("inei")
to_utm = Transformer.from_crs("EPSG:4326", "EPSG:32719", always_xy=True)
to_geo = Transformer.from_crs("EPSG:32719", "EPSG:4326", always_xy=True)
CUY = CAPS[(CAPS.provincia == "SANDIA") & (CAPS.distrito == "CUYOCUYO")].iloc[0]
SAN = CAPS[(CAPS.provincia == "SANDIA") & (CAPS.distrito == "SANDIA")].iloc[0]


def eje_rio(n=400):
    """Eje referencial del río (lon, lat) desde aguas arriba de Cuyocuyo hasta aguas abajo de Sandia."""
    lc, ac = R["lon_cap"], R["lat_cap"]
    lm, am = R["lon_cm"], R["lat_cm"]
    p = [(-69.5520, -14.5150), (CUY.longitude, CUY.latitude), (lc - 0.0002, ac),
         ((lc + lm) / 2 - 0.0042, (ac + am) / 2), (lm - 0.0006, am + 0.0002),
         (lm + 0.35 * (SAN.longitude - lm) + 0.0030, am + 0.35 * (SAN.latitude - am)),
         (lm + 0.70 * (SAN.longitude - lm) - 0.0030, am + 0.70 * (SAN.latitude - am)),
         (SAN.longitude - 0.0004, SAN.latitude), (-69.4560, -14.2950)]
    tck, _ = splprep(np.array(p).T, s=0.0, k=3)
    return np.array(splev(np.linspace(0, 1, n), tck)).T


def vertices_lt():
    """Vértices UTM (m) del trazo de la LT 60 kV (paralelo al río, margen derecha)."""
    rio = eje_rio(800)
    x, y = to_utm.transform(rio[:, 0], rio[:, 1])
    pts = np.c_[x, y]
    e_cm = np.array(to_utm.transform(R["lon_cm"], R["lat_cm"]))
    e_sa = np.array(to_utm.transform(SAN.longitude, SAN.latitude))
    i0 = int(np.argmin(np.hypot(*(pts - e_cm).T)))
    i1 = int(np.argmin(np.hypot(*(pts - (e_sa + np.array([0, -900]))).T)))
    tramo = LineString(pts[i0:i1 + 1])
    off = tramo.offset_curve(-300.0, quad_segs=8, join_style="round")   # margen derecha (este)
    simp = off.simplify(110.0, preserve_topology=False)
    v = np.array(simp.coords)
    if np.hypot(*(v[0] - e_cm)) > np.hypot(*(v[-1] - e_cm)):
        v = v[::-1]
    inicio = e_cm + np.array([90.0, 45.0])                                   # pórtico de salida
    fin = e_sa + np.array([420.0, -700.0])                                  # SET de llegada (referencial)
    return np.vstack([inicio, v[1:-1], fin])
