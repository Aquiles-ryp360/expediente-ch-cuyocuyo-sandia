"""Datos de la animación: resultados del expediente, GIS y terreno (DEM y textura generada) en coordenadas locales.

Coordenadas locales (m): x = Este − E0, y = Norte − N0, z = cota − Z0 (UTM 19S, EPSG:32719).
El terreno y su textura (generada a partir del relieve, el río y las pendientes) se guardan en datos/animacion/ la primera vez.
"""
import io
import json
import math
import re
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parents[2]          # 13_GIS_Y_CODIGO_DE_CALCULO
REPO = BASE.parent
RES, GIS = BASE / "resultados", BASE / "gis"
CACHE = BASE / "datos" / "animacion"
CACHE.mkdir(parents=True, exist_ok=True)

R = json.load(open(RES / "resultados.json"))
E = json.load(open(RES / "estructural.json"))
EC = json.load(open(RES / "estructural_conduccion.json"))
T = json.load(open(RES / "turbina.json"))
SE = json.load(open(RES / "sistema_electrico.json"))
G4 = {k: float(v.replace("\\,", "")) for k, v in
      re.findall(r"\\newcommand\{\\(G\w+)\}\{([\d.,\\]+)\}", (RES / "valores4.tex").read_text(encoding="utf-8"))}


def valores_tex():
    """Todos los \\newcommand numéricos de resultados/valores*.tex (para los textos del video)."""
    v = {}
    for f in sorted(RES.glob("valores*.tex")):
        for k, x in re.findall(r"\\newcommand\{\\(\w+)\}\{([^{}]*)\}", f.read_text(encoding="utf-8")):
            v[k] = x.replace("\\,", " ").replace("~", " ")
    return v


VT = valores_tex()

# ---- zona: 7 × 7 km centrada entre la bocatoma y la casa de máquinas --------------------------
CX, CY, MED = 424560.0, 8459220.0, 3500.0
E0, N0, Z0 = CX - MED, CY - MED, 1000.0
PASO = 10.0                                      # malla del terreno (m)
NPTS = int(2 * MED / PASO) + 1
L = 2 * MED


def loc(E, N, z=None):
    if z is None:
        return np.array([E - E0, N - N0])
    return np.array([E - E0, N - N0, z - Z0])


def gis():
    import geopandas as gpd
    pts = gpd.read_file(GIS / "PCH_Inambari_Limbani.geojson").to_crs(32719)
    rio = gpd.read_file(GIS / "rio_eje.geojson").to_crs(32719)
    lt = gpd.read_file(GIS / "lt_trazo.geojson").to_crs(32719)
    P = {r["nombre"]: r.geometry for _, r in pts.iterrows() if isinstance(r["nombre"], str)}
    torres = [(r["codigo"], r["tipo"], r.geometry) for _, r in pts.iterrows() if isinstance(r["codigo"], str)]
    lin = lambda g: np.array([loc(x, y) for x, y in g.coords])
    d = dict(
        bocatoma=loc(P["Bocatoma"].x, P["Bocatoma"].y), desarenador=loc(P["Desarenador"].x, P["Desarenador"].y),
        camara=loc(P["Cámara de carga"].x, P["Cámara de carga"].y), casa=loc(P["Casa de máquinas"].x, P["Casa de máquinas"].y),
        rio=lin(rio.geometry[0]), canal=lin(rio.geometry[1]), tuberia=lin(rio.geometry[2]),
        torres=[(c, t, loc(g.x, g.y)) for c, t, g in torres],
        lt_utm=np.array(lt.geometry[0].coords), lt_z=json.load(open(GIS / "lt_trazo.geojson"))["features"][0]["properties"]["z"],
    )
    return d


def terreno():
    """Malla de cotas (NPTS × NPTS, fila 0 = sur) a PASO m, del Copernicus GLO-30 reproyectado (bicúbico)."""
    f = CACHE / f"terreno_{int(PASO)}m.npz"
    if f.exists():
        return np.load(f)["Z"]
    import rasterio
    from rasterio.warp import reproject, Resampling
    from rasterio.transform import from_origin
    Z = np.zeros((NPTS, NPTS), np.float32)
    tr = from_origin(E0 - PASO / 2, N0 + L + PASO / 2, PASO, PASO)     # fila 0 = norte
    with rasterio.open(BASE / "datos/dem/Copernicus_GLO30_S14_W070.tif") as src:
        reproject(rasterio.band(src, 1), Z, dst_transform=tr, dst_crs="EPSG:32719", resampling=Resampling.cubic)
    Z = Z[::-1].copy()                                                  # fila 0 = sur
    np.savez_compressed(f, Z=Z)
    return Z


def ruido(n, octavas=6, semilla=1, base=8):
    """Ruido de valor multi-octava en [0, 1] (n × n), para dar textura natural al terreno."""
    from scipy.ndimage import zoom
    rng = np.random.default_rng(semilla)
    acc = np.zeros((n, n), np.float32); amp = 1.0; tot = 0.0; f = base
    for _ in range(octavas):
        g = rng.random((f + 3, f + 3)).astype(np.float32)
        z = zoom(g, n / f, order=3)[:n, :n]
        acc += amp * z; tot += amp; amp *= 0.55; f *= 2
        if f > n:
            break
    acc /= tot
    return (acc - acc.min()) / (np.ptp(acc) + 1e-9)


def textura_relieve(Z, mascaras, n=4096):
    """Textura del terreno coloreada a partir del relieve (la imagen satelital no se puede descargar desde aquí).

    Bosque de yunga (verde, más oscuro en las quebradas y más claro en las lomas), roca en las laderas
    muy empinadas, pajonal en las partes altas, grava en el cauce y tierra en los cortes de las obras.
    Devuelve RGB uint8, fila 0 = sur (igual que Z). Es una representación, no una foto.
    """
    from scipy.ndimage import zoom, gaussian_filter
    k = n / Z.shape[0]
    Zh = zoom(Z, k, order=1)[:n, :n]
    gy, gx = np.gradient(Zh, PASO / k)
    pend = np.degrees(np.arctan(np.hypot(gx, gy)))
    # sombreado (sol del noroeste, 45°) y concavidad
    az, alt = math.radians(315), math.radians(45)
    nx, ny, nz = -gx, -gy, np.ones_like(gx)
    nn = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2)
    hs = (nx * math.cos(alt) * math.sin(az) + ny * math.cos(alt) * math.cos(az) + nz * math.sin(alt)) / nn
    curv = Zh - gaussian_filter(Zh, 25)
    r1, r2, r3 = ruido(n, semilla=3), ruido(n, semilla=7, base=64), ruido(n, semilla=11, base=256)
    copas = (r3 * 0.6 + r2 * 0.4)
    verde_osc = np.array([34, 62, 30], np.float32); verde = np.array([62, 98, 44], np.float32)
    verde_cl = np.array([104, 128, 62], np.float32); roca = np.array([128, 120, 106], np.float32)
    pajonal = np.array([150, 144, 92], np.float32); grava = np.array([168, 160, 142], np.float32)
    tierra = np.array([150, 118, 84], np.float32)
    t = np.clip(0.5 + curv / 30 + (r1 - 0.5) * 0.6, 0, 1)[..., None]
    col = verde_osc * (1 - t) + verde * t
    col = col * (0.82 + 0.36 * copas[..., None])
    alto = np.clip((Zh - 2150) / 250, 0, 1)[..., None] * np.clip(1.2 - pend / 40, 0, 1)[..., None]
    col = col * (1 - alto) + (verde_cl * 0.6 + pajonal * 0.4) * alto
    wr = np.clip((pend - 38) / 14, 0, 1) * (0.55 + 0.45 * r2)
    col = col * (1 - wr[..., None]) + roca[None, None, :] * (0.85 + 0.3 * r3[..., None]) * wr[..., None]
    for nombre, color in (("cauce", grava), ("corte", tierra)):
        if nombre in mascaras:
            m = zoom(mascaras[nombre].astype(np.float32), k, order=1)[:n, :n]
            m = np.clip(m, 0, 1)[..., None]
            col = col * (1 - m) + color * (0.85 + 0.3 * r3[..., None]) * m
    col = col * (0.55 + 0.6 * np.clip(hs, 0, 1)[..., None])
    return np.clip(col, 0, 255).astype(np.uint8)


if __name__ == "__main__":
    Z = terreno(); print("terreno", Z.shape, Z.min(), Z.max())
    g = gis(); print({k: (v if not hasattr(v, "shape") else v.shape) for k, v in g.items() if k not in ("torres",)})
