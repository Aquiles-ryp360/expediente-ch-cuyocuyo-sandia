#!/usr/bin/env python3
"""
maqueta_3d.py  —  Maqueta imprimible en 3D de la PCH Inambari–Limbani

Genera, a partir del modelo de elevación libre Copernicus GLO-30 (30 m) y de los
resultados del expediente, los archivos STL listos para imprimir:

  16_MODELOS_3D/maqueta/terreno/   terreno real en relieve (como la vista 3D de un mapa)
      T-A1 … T-C3   9 piezas de 160 × 160 mm, escala 1:10 000 en planta Y en altura
                    (relieve verdadero, sin exagerar), con el río, el canal, la
                    tubería forzada, las obras y las torres de la LT marcadas;
                    pasadores de unión Ø3 mm y código grabado debajo.
      T-GENERAL     la misma zona en una sola pieza de 192 × 192 mm a 1:25 000.
      PASADOR       pasador de unión (imprimir 12 + repuestos).
  16_MODELOS_3D/maqueta/obras/     cada obra con las medidas del expediente
      O1 bocatoma 1:250 · O2 canal (tramo tipo) 1:100 · O3 desarenador 1:250 (2 piezas)
      O4 cámara de carga + aliviadero + anclaje A1 1:250 · O5 tubería forzada 1:1000 (3 piezas)
      O6 casa de máquinas 1:250 (edificio, techo y puente grúa) · O7 subestación 1:250
  16_MODELOS_3D/maqueta/            plano de armado (PDF/PNG), vistas y resumen JSON

Supuestos declarados (no son datos de campo):
  * Cama de impresión de 220 × 220 mm (impresora común tipo Ender-3); todas las piezas caben.
  * El modelo de elevación de 30 m no ve el canal ni las obras: se marcan a mayor tamaño
    que el real a 1:10 000 para que se vean (anchos mínimos de 1–4 mm).
  * La ubicación de la subestación en el terreno es referencial (entre la casa de máquinas
    y la torre E-001 de la LT); el expediente no la fija con coordenadas.
  * En las obras de detalle, lo que el expediente no dimensiona (altura de las márgenes,
    ventanas de la casa, equipos del patio) se dibuja esquemático y se dice en el LEEME.

Lee : datos/dem/Copernicus_GLO30_S14_W070.tif, gis/rio_eje.geojson, gis/PCH_Inambari_Limbani.geojson,
      resultados/resultados.json, estructural.json, estructural_conduccion.json, valores4.tex
Uso : ~/.venvs/pch/bin/python calc/maqueta_3d.py          (≈ 1–2 min)
"""
import heapq
import json
import math
import re
from pathlib import Path

import numpy as np
import manifold3d as m3
import trimesh
import rasterio
from rasterio.warp import reproject, Resampling
from rasterio.transform import from_origin
import geopandas as gpd
from shapely.geometry import LineString, Point, Polygon as SPoly
from shapely import affinity
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

BASE = Path(__file__).resolve().parents[1]
REPO = BASE.parent
RES, GIS = BASE / "resultados", BASE / "gis"
DEM = BASE / "datos" / "dem" / "Copernicus_GLO30_S14_W070.tif"
OUT = REPO / "16_MODELOS_3D" / "maqueta"
T_DIR, O_DIR, P_DIR = OUT / "terreno", OUT / "obras", OUT / "png"
for d in (T_DIR, O_DIR, P_DIR):
    d.mkdir(parents=True, exist_ok=True)

R = json.load(open(RES / "resultados.json"))
E = json.load(open(RES / "estructural.json"))
EC = json.load(open(RES / "estructural_conduccion.json"))
G4 = {k: float(v.replace("\\,", "")) for k, v in
      re.findall(r"\\newcommand\{\\(G\w+)\}\{([\d.,\\]+)\}", (RES / "valores4.tex").read_text(encoding="utf-8"))}

CAMA = 220.0                     # mm, cama supuesta (cuadrada)
FUENTE = FontProperties(family="DejaVu Sans", weight="bold")
RESUMEN = {"cama_mm": CAMA, "terreno": [], "obras": []}


# =====================================================================================
#  Utilidades de sólidos (manifold3d) y exportación
# =====================================================================================
def caja(x0, y0, z0, x1, y1, z1):
    x0, x1 = min(x0, x1), max(x0, x1); y0, y1 = min(y0, y1), max(y0, y1); z0, z1 = min(z0, z1), max(z0, z1)
    return m3.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def cil_z(x, y, z0, h, r, n=40):
    return m3.Manifold.cylinder(h, r, r, n).translate([x, y, z0])


def prisma(coords, z0, z1):
    """Prisma vertical de planta 'coords' (lista de (x, y)) entre z0 y z1."""
    p = SPoly(coords)
    if not p.exterior.is_ccw:
        p = SPoly(list(p.exterior.coords)[::-1])
    cs = m3.CrossSection([np.asarray(p.exterior.coords[:-1], float)])
    return cs.extrude(z1 - z0).translate([0, 0, z0])


def prisma_shp(poly, z0, z1):
    if poly.geom_type == "MultiPolygon":
        return m3.Manifold.batch_boolean([prisma_shp(g, z0, z1) for g in poly.geoms], m3.OpType.Add)
    anillos = [np.asarray(poly.exterior.coords[:-1], float)] + [np.asarray(i.coords[:-1], float) for i in poly.interiors]
    cs = m3.CrossSection.even_odd(anillos)
    return cs.extrude(z1 - z0).translate([0, 0, z0])


def prisma_xz(coords, y0, y1):
    """Prisma de sección 'coords' en el plano x–z, extruido de y0 a y1."""
    p = SPoly(coords)
    if not p.exterior.is_ccw:
        p = SPoly(list(p.exterior.coords)[::-1])
    cs = m3.CrossSection([np.asarray(p.exterior.coords[:-1], float)])
    return cs.extrude(y1 - y0).rotate([90, 0, 0]).translate([0, y1, 0])


def prisma_yz(coords, x0, x1):
    """Prisma de sección 'coords' en el plano y–z, extruido de x0 a x1."""
    p = SPoly(coords)
    if not p.exterior.is_ccw:
        p = SPoly(list(p.exterior.coords)[::-1])
    cs = m3.CrossSection([np.asarray(p.exterior.coords[:-1], float)])
    return cs.extrude(x1 - x0).rotate([90, 0, 90]).translate([x0, 0, 0])


def tubo(p0, p1, r, n=36):
    """Cilindro entre dos puntos 3D."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    v = p1 - p0; L = float(np.linalg.norm(v))
    c = m3.Manifold.cylinder(L, r, r, n)
    th = math.degrees(math.acos(max(-1.0, min(1.0, v[2] / L))))
    ph = math.degrees(math.atan2(v[1], v[0]))
    return c.rotate([0, th, 0]).rotate([0, 0, ph]).translate(list(p0))


def casco(puntos):
    return m3.Manifold.hull_points(np.asarray(puntos, float))


def union(lista):
    lista = [m for m in lista if m is not None and not m.is_empty()]
    return m3.Manifold.batch_boolean(lista, m3.OpType.Add) if lista else m3.Manifold()


def texto_cs(txt, alto, espejo=False):
    """Texto como CrossSection (mm), centrado en el origen."""
    tp = TextPath((0, 0), txt, size=alto, prop=FUENTE)
    polys = [p for p in tp.to_polygons() if len(p) >= 3]
    cs = m3.CrossSection.even_odd([np.asarray(p, float) for p in polys])
    (x0, y0), (x1, y1) = cs.bounds()[:2], cs.bounds()[2:]
    cs = cs.translate([-(x0 + x1) / 2, -(y0 + y1) / 2])
    return cs.mirror([1, 0]) if espejo else cs


def grabar_abajo(sol, txt, cx, cy, alto, prof=0.7):
    """Graba 'txt' en la cara inferior (z = 0), legible al voltear la pieza."""
    t = texto_cs(txt, alto, espejo=True).extrude(prof + 0.2).translate([cx, cy, -0.2])
    return sol - t


def a_mm(man, esc_mm_por_m):
    return man.scale([esc_mm_por_m] * 3)


def guardar(man, ruta, grupo, nombre, escala, nota=""):
    man = man.as_original()
    if man.status() != m3.Error.NoError:
        raise RuntimeError(f"{ruta.name}: {man.status()}")
    bb = man.bounding_box()
    man = man.translate([-bb[0], -bb[1], -bb[2]])            # apoyo en z = 0 y en el primer cuadrante
    mg = man.to_mesh()
    tm = trimesh.Trimesh(np.asarray(mg.vert_properties)[:, :3], np.asarray(mg.tri_verts), process=False)
    partes = man.decompose()
    ok = bool(tm.is_watertight and tm.is_winding_consistent and len(partes) == 1)
    tm.export(ruta)
    dx, dy, dz = (float(v) for v in tm.extents)
    info = dict(archivo=str(ruta.relative_to(REPO)), nombre=nombre, escala=escala, x_mm=round(dx, 1), y_mm=round(dy, 1),
                z_mm=round(dz, 1), volumen_cm3=round(float(tm.volume) / 1000, 1), triangulos=int(len(tm.faces)),
                cerrado=ok, cabe_en_cama=bool(max(dx, dy) <= CAMA and min(dx, dy) <= CAMA), nota=nota)
    RESUMEN[grupo].append(info)
    estado = "OK" if ok else "REVISAR"
    print(f"  {ruta.name:<34s} {dx:6.1f} × {dy:6.1f} × {dz:6.1f} mm  {info['volumen_cm3']:7.1f} cm³  {estado}")
    if not ok:
        raise RuntimeError(f"{ruta.name}: sólido no cerrado o en {len(partes)} cuerpos")
    return tm


# =====================================================================================
#  1. TERRENO REAL EN PIEZAS (1:10 000) Y PIEZA GENERAL (1:25 000)
# =====================================================================================
CX, CY, MED = 424560.0, 8459220.0, 2400.0          # centro y semiancho de la zona (UTM 19S, m)
E0, N0 = CX - MED, CY - MED                        # esquina SO
NP, PIEZA = 3, 160.0                               # 3 × 3 piezas de 160 mm
ESC_T = 10000.0                                    # 1:10 000
BASE_T = 8.0                                       # zócalo mínimo (mm) bajo el punto más bajo
PIN_D, AGUJ_D, PIN_L, AGUJ_P, PIN_Z = 3.0, 3.4, 14.0, 7.5, 4.0


def leer_dem(res_m):
    """Remuestrea el Copernicus GLO-30 a una malla UTM 32719 cuadrada (filas de sur a norte)."""
    n = int(round(2 * MED / res_m)) + 1
    tr = from_origin(E0 - res_m / 2, N0 + 2 * MED + res_m / 2, res_m, res_m)
    dst = np.zeros((n, n), np.float32)
    with rasterio.open(DEM) as src:
        reproject(rasterio.band(src, 1), dst, dst_transform=tr, dst_crs="EPSG:32719", resampling=Resampling.cubic)
    return dst[::-1].astype(float)                 # fila 0 = sur


def drenaje(Z, res_m):
    """Relleno de depresiones (priority-flood), dirección D8 y área acumulada (celdas)."""
    ny, nx = Z.shape
    F = Z.copy(); hecho = np.zeros(Z.shape, bool); h = []
    for i in range(ny):
        for j in (0, nx - 1):
            heapq.heappush(h, (Z[i, j], i, j)); hecho[i, j] = True
    for j in range(1, nx - 1):
        for i in (0, ny - 1):
            heapq.heappush(h, (Z[i, j], i, j)); hecho[i, j] = True
    vec = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
    while h:
        z, i, j = heapq.heappop(h)
        for di, dj in vec:
            a, b = i + di, j + dj
            if 0 <= a < ny and 0 <= b < nx and not hecho[a, b]:
                hecho[a, b] = True
                F[a, b] = max(Z[a, b], z + 1e-3)
                heapq.heappush(h, (F[a, b], a, b))
    # D8 sobre el terreno relleno
    P = np.pad(F, 1, mode="edge"); best = np.zeros_like(F); dirn = -np.ones(F.shape, int)
    for k, (di, dj) in enumerate(vec):
        s = (F - P[1 + di:1 + di + ny, 1 + dj:1 + dj + nx]) / math.hypot(di, dj)
        m = s > best; best[m] = s[m]; dirn[m] = k
    acc = np.ones(F.size)
    orden = np.argsort(-F, axis=None)
    di_a = np.array([v[0] for v in vec]); dj_a = np.array([v[1] for v in vec])
    for idx in orden:
        k = dirn.flat[idx]
        if k < 0:
            continue
        i, j = divmod(int(idx), nx)
        a, b = i + di_a[k], j + dj_a[k]
        if 0 <= a < ny and 0 <= b < nx:
            acc[a * nx + b] += acc[idx]
    return acc.reshape(F.shape), dirn


def campo_altura(Zmm, dx):
    """Sólido cerrado a partir de una malla de alturas (mm). Fila 0 = sur, columna 0 = oeste."""
    ny, nx = Zmm.shape
    X, Y = np.meshgrid(np.arange(nx) * dx, np.arange(ny) * dx)
    top = np.column_stack([X.ravel(), Y.ravel(), Zmm.ravel()])
    idx = np.arange(ny * nx).reshape(ny, nx)
    a, b, c, d = idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]
    t_sup = np.concatenate([np.stack([a, b, c], -1).reshape(-1, 3), np.stack([a, c, d], -1).reshape(-1, 3)])
    anillo = np.concatenate([idx[0, :-1], idx[:-1, -1], idx[-1, :0:-1], idx[:0:-1, 0]])
    nt, nb = len(top), len(anillo)
    bot = top[anillo].copy(); bot[:, 2] = 0.0
    centro = np.array([[X[0, -1] / 2, Y[-1, 0] / 2, 0.0]])
    V = np.vstack([top, bot, centro])
    i = np.arange(nb); j = (i + 1) % nb
    ti, tj, bi, bj = anillo[i], anillo[j], nt + i, nt + j
    t_mur = np.concatenate([np.stack([ti, bi, bj], -1), np.stack([ti, bj, tj], -1)])
    t_inf = np.stack([np.full(nb, nt + nb), bj, bi], -1)
    T = np.vstack([t_sup, t_mur, t_inf])
    return m3.Manifold(m3.Mesh(vert_properties=V.astype(np.float32), tri_verts=T.astype(np.uint32)))


class Terreno:
    """Terreno a una escala dada, con el río, las obras y la LT; coordenadas en mm."""

    def __init__(self, esc, res_m, base, ancho_min):
        self.esc, self.res, self.base, self.k = esc, res_m, base, 1000.0 / esc   # mm por m
        self.Z = leer_dem(res_m)
        self.zref = math.floor(self.Z.min() / 10) * 10
        acc, dirn = drenaje(self.Z, res_m)
        self.acc = acc
        Zmm = base + (self.Z - self.zref) * self.k
        # río principal (cuenca del Inambari) y quebradas, rebajados para pintarlos de azul
        cel_km2 = (res_m / 1000) ** 2
        # cauce del Inambari: desde la bocatoma, aguas arriba por el tributario de mayor área y aguas abajo por D8
        vec = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
        ny, nx = self.Z.shape
        rg = gpd.read_file(GIS / "rio_eje.geojson").to_crs(32719).geometry[0]
        e_, n_ = rg.coords[0][:2]
        i0, j0 = int(round((n_ - N0) / res_m)), int(round((e_ - E0) / res_m))
        w = 3; sub = acc[i0 - w:i0 + w + 1, j0 - w:j0 + w + 1]
        di, dj = np.unravel_index(int(np.argmax(sub)), sub.shape); i0, j0 = i0 - w + di, j0 - w + dj
        ruta = [(i0, j0)]; i, j = i0, j0
        while 0 < i < ny - 1 and 0 < j < nx - 1:                 # aguas arriba
            cand = [(acc[i - a, j - b], i - a, j - b) for k, (a, b) in enumerate(vec) if dirn[i - a, j - b] == k]
            if not cand:
                break
            _, i, j = max(cand); ruta.insert(0, (i, j))
        i, j = i0, j0
        while 0 <= i < ny and 0 <= j < nx and dirn[i, j] >= 0:   # aguas abajo
            a, b = vec[dirn[i, j]]; i, j = i + a, j + b
            if not (0 <= i < ny and 0 <= j < nx):
                break
            ruta.append((i, j))
        rio = np.zeros(self.Z.shape, bool)
        for a, b in ruta:
            rio[a, b] = True
        self.ruta = np.array(ruta)
        queb = (acc * cel_km2 >= 0.25) & ~rio
        rio_anc = rio.copy()
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                rio_anc |= np.roll(np.roll(rio, di, 0), dj, 1)
        Zmm = np.where(rio, Zmm - ancho_min["rio_prof"], Zmm)
        Zmm = np.where(rio_anc & ~rio, Zmm - 0.5 * ancho_min["rio_prof"], Zmm)
        Zmm = np.where(queb, Zmm - ancho_min["queb_prof"], Zmm)
        self.rio, self.queb = rio, queb
        self.Zmm = np.maximum(Zmm, base * 0.6)
        self.dx = res_m * self.k
        self.L = (self.Zmm.shape[0] - 1) * self.dx
        self.am = ancho_min

    # --- conversiones
    def xy(self, E, N):
        return ((E - E0) * self.k, (N - N0) * self.k)

    def zmm(self, z_m):
        return self.base + (z_m - self.zref) * self.k

    def h(self, x, y):
        """Altura del modelo (mm) interpolada en (x, y) mm."""
        fx, fy = np.clip(x / self.dx, 0, self.Zmm.shape[1] - 1.001), np.clip(y / self.dx, 0, self.Zmm.shape[0] - 1.001)
        j, i = int(fx), int(fy); u, v = fx - j, fy - i
        Z = self.Zmm
        return (Z[i, j] * (1 - u) * (1 - v) + Z[i, j + 1] * u * (1 - v) + Z[i + 1, j] * (1 - u) * v + Z[i + 1, j + 1] * u * v)

    def hmax(self, poly):
        xs, ys = poly.exterior.xy
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        pts = [(x, y) for x in np.linspace(x0, x1, 7) for y in np.linspace(y0, y1, 7) if poly.buffer(1e-6).contains(Point(x, y))]
        pts += list(zip(xs, ys))
        return max(self.h(x, y) for x, y in pts)

    def linea_mm(self, geom):
        c = np.asarray(geom.coords)
        return LineString([self.xy(e, n) for e, n in c[:, :2]])

    # --- obras sobre el terreno
    def obras(self):
        am = self.am
        rio_g = gpd.read_file(GIS / "rio_eje.geojson").to_crs(32719)
        pts = gpd.read_file(GIS / "PCH_Inambari_Limbani.geojson").to_crs(32719)
        P = {r["nombre"]: r.geometry for _, r in pts.iterrows() if isinstance(r["nombre"], str)}
        canal = self.linea_mm(rio_g.geometry[1]); tub = self.linea_mm(rio_g.geometry[2]); talweg = self.linea_mm(rio_g.geometry[0])
        sumas, restas = [], []
        # canal: banqueta a la cota de diseño con la ranura del canal
        zc0, zc1 = self.zmm(R["Z_cap"]), self.zmm(R["Z_cc"])
        n = max(2, int(canal.length / 3.0))
        for k in range(n):
            s0, s1 = canal.length * k / n, canal.length * (k + 1) / n
            seg = LineString([canal.interpolate(s0).coords[0], canal.interpolate(s1).coords[0]])
            zc = zc0 + (zc1 - zc0) * (s0 + s1) / 2 / canal.length
            sumas.append(prisma_shp(seg.buffer(am["canal_banq"] / 2, cap_style=1), 0, zc))
            restas.append(prisma_shp(seg.buffer(am["canal_banq"] / 2, cap_style=1), zc, 999))
            restas.append(prisma_shp(seg.buffer(am["canal_anc"] / 2, cap_style=1), zc - am["canal_prof"], 999))
        # tubería forzada: lomo sobre el terreno
        n = max(2, int(tub.length / 1.0))
        for k in range(n):
            seg = LineString([tub.interpolate(tub.length * k / n).coords[0], tub.interpolate(tub.length * (k + 1) / n).coords[0]])
            pol = seg.buffer(am["tub_anc"] / 2, cap_style=1)
            sumas.append(prisma_shp(pol, 0, self.hmax(pol) + am["tub_alto"]))

        def bloque(nombre, centro, dir_xy, largo, ancho, alto):
            ang = math.degrees(math.atan2(dir_xy[1], dir_xy[0]))
            pol = affinity.rotate(SPoly([(-largo / 2, -ancho / 2), (largo / 2, -ancho / 2), (largo / 2, ancho / 2),
                                         (-largo / 2, ancho / 2)]), ang, origin=(0, 0))
            pol = affinity.translate(pol, *centro)
            sumas.append(prisma_shp(pol, 0, self.hmax(pol) + alto))
            return pol

        def direc(linea, s):
            a = np.asarray(linea.interpolate(max(0, s - 0.5)).coords[0]); b = np.asarray(linea.interpolate(min(linea.length, s + 0.5)).coords[0])
            return b - a

        k = self.k; mn = am["obra_min"]
        bq = self.xy(P["Bocatoma"].x, P["Bocatoma"].y)
        d_rio = direc(talweg, talweg.project(Point(bq)))
        self.huellas = {}
        self.huellas["Bocatoma"] = bloque("Bocatoma", bq, (-d_rio[1], d_rio[0]), max(R["B_rio"] * k, 2.2 * mn), max(6 * k, mn * 0.6), am["obra_alto"])
        de = self.xy(P["Desarenador"].x, P["Desarenador"].y)
        L_des = R["L_cd"] + R["L_d"] + R["Lt_out"]
        self.huellas["Desarenador"] = bloque("Desarenador", de, direc(canal, canal.project(Point(de))),
                                             max(L_des * k, 2 * mn), max(EC["desarenador"]["B"] * k, mn), am["obra_alto"])
        cc = self.xy(P["Cámara de carga"].x, P["Cámara de carga"].y)
        self.huellas["Cámara de carga"] = bloque("Cámara", cc, direc(tub, 0.5), max(EC["camara"]["L"] * k, mn), max(EC["camara"]["B"] * k, mn), am["obra_alto"])
        cm = self.xy(P["Casa de máquinas"].x, P["Casa de máquinas"].y)
        self.huellas["Casa de máquinas"] = bloque("Casa", cm, direc(tub, tub.length - 0.5), max(E["casa"]["L"] * k, 1.4 * mn),
                                                  max(E["casa"]["B"] * k, mn), 1.4 * am["obra_alto"])
        # subestación: referencial, entre la casa de máquinas y la torre E-001 de la LT
        e1 = P.get("LT 138 kV")
        torres = [(r["codigo"], r.geometry) for _, r in pts.iterrows() if isinstance(r["codigo"], str)]
        t1 = dict(torres)["E-001"]
        sx, sy = self.xy((P["Casa de máquinas"].x + t1.x) / 2, (P["Casa de máquinas"].y + t1.y) / 2)
        self.huellas["Subestación"] = bloque("SET", (sx, sy), (1, 0), max(44 * k, 1.4 * mn), max(28 * k, mn), 0.7 * am["obra_alto"])
        # torres de la LT dentro de la zona
        self.torres = []
        for cod, g in torres:
            x, y = self.xy(g.x, g.y)
            if 1.5 < x < self.L - 1.5 and 1.5 < y < self.L - 1.5:
                sumas.append(cil_z(x, y, 0, self.h(x, y) + am["torre_alto"], am["torre_d"] / 2, 16))
                self.torres.append((cod, x, y))
        self.canal, self.tub, self.talweg, self.lt = canal, tub, talweg, self.linea_mm(e1) if e1 is not None else None
        return sumas, restas

    def solido(self):
        T = campo_altura(self.Zmm, self.dx)
        sumas, restas = self.obras()
        T = T + union(sumas)
        T = T - union(restas)
        return T


def pasador():
    """Pasador de unión con chaflanes (se imprime acostado)."""
    r = PIN_D / 2
    c = m3.Manifold.cylinder(PIN_L - 1.0, r, r, 32).translate([0, 0, 0.5])
    c = c + m3.Manifold.cylinder(0.5, r - 0.4, r, 32) + m3.Manifold.cylinder(0.5, r, r - 0.4, 32).translate([0, 0, PIN_L - 0.5])
    return c.rotate([0, 90, 0]).translate([0, 0, r])        # tendido sobre la cama


def terreno():
    print("Terreno 1:10 000 (9 piezas)…")
    am = dict(rio_prof=1.0, queb_prof=0.45, canal_banq=2.4, canal_anc=1.2, canal_prof=0.8, tub_anc=1.6, tub_alto=1.0,
              obra_min=2.0, obra_alto=1.5, torre_alto=3.0, torre_d=1.4)
    T = Terreno(ESC_T, 10.0, BASE_T, am)
    S = T.solido()
    piezas = {}
    for i in range(NP):            # columna (oeste → este)
        for j in range(NP):        # fila desde el sur
            cod = "ABC"[NP - 1 - j] + str(i + 1)
            x0, y0 = i * PIEZA, j * PIEZA
            p = (S ^ caja(x0, y0, -1, x0 + PIEZA, y0 + PIEZA, 999)).translate([-x0, -y0, 0])
            # agujeros de los pasadores en los bordes compartidos
            agu = []
            for (lado, vec) in (("E", i < NP - 1), ("O", i > 0), ("N", j < NP - 1), ("S", j > 0)):
                if not vec:
                    continue
                for f in (1 / 3, 2 / 3):
                    if lado in ("E", "O"):
                        xx = PIEZA - AGUJ_P if lado == "E" else -0.1
                        agu.append(m3.Manifold.cylinder(AGUJ_P + 0.1, AGUJ_D / 2, AGUJ_D / 2, 28).rotate([0, 90, 0])
                                   .translate([xx, PIEZA * f, PIN_Z]))
                    else:
                        yy = PIEZA - AGUJ_P if lado == "N" else -0.1
                        agu.append(m3.Manifold.cylinder(AGUJ_P + 0.1, AGUJ_D / 2, AGUJ_D / 2, 28).rotate([-90, 0, 0])
                                   .translate([PIEZA * f, yy, PIN_Z]))
            p = p - union(agu)
            p = grabar_abajo(p, cod, PIEZA / 2, PIEZA / 2 + 8, 22)
            p = grabar_abajo(p, "N ^", PIEZA / 2, PIEZA / 2 - 22, 10)
            p = grabar_abajo(p, "PCH Inambari-Limbani  1:10 000", PIEZA / 2, 14, 6, prof=0.5)
            piezas[cod] = p
            guardar(p, T_DIR / f"T-{cod}_terreno_1-10000.stl", "terreno", f"Terreno pieza {cod}", "1:10 000",
                    f"fila {cod[0]} (A = norte), columna {cod[1]} (1 = oeste)")
    guardar(pasador(), T_DIR / "PASADOR_3x14mm.stl", "terreno", "Pasador de unión Ø3 × 14 mm", "—",
            f"12 pasadores para las 9 piezas; agujeros Ø{AGUJ_D} mm a {PIN_Z:.0f} mm de altura")
    print("Terreno 1:25 000 (pieza general)…")
    am2 = dict(rio_prof=0.6, queb_prof=0.3, canal_banq=1.6, canal_anc=1.0, canal_prof=0.5, tub_anc=1.2, tub_alto=0.8,
               obra_min=1.6, obra_alto=1.0, torre_alto=2.0, torre_d=1.0)
    T2 = Terreno(25000.0, 25.0, 5.0, am2)
    g = T2.solido()
    g = grabar_abajo(g, "PCH Inambari-Limbani", T2.L / 2, T2.L / 2 + 14, 12)
    g = grabar_abajo(g, "Terreno 1:25 000 - N ^", T2.L / 2, T2.L / 2 - 8, 9)
    guardar(g, T_DIR / "T-GENERAL_terreno_1-25000.stl", "terreno", "Terreno general (una pieza)", "1:25 000",
            "misma zona que las 9 piezas, en una sola impresión")
    return T, T2



# =====================================================================================
#  2. OBRAS CON LAS MEDIDAS DEL EXPEDIENTE (geometría en metros, luego a mm)
# =====================================================================================
def mm_min(esc, mm):
    """Espesor en metros que da al menos 'mm' milímetros impresos a la escala 1:esc."""
    return mm * esc / 1000.0


def bocatoma():
    """O1 — Bocatoma: barraje, poza, muros de encauzamiento, canal de limpia y ventana de captación. 1:250."""
    esc = 250.0; k = 1000 / esc
    B, M = E["barraje"], E["muro"]
    P, Bw, Lp = R["P_barr"], R["B_rio"], R["Lpoza"]
    b, c, H = B["b"], B["c"], B["H"]; df = H - P
    bl, bv, bc = R["b_limp"], R["b_vent"], R["b_c"]
    tb, Hm = M["t_base"], M["H"]
    x0, x1 = -15.0, 29.0                             # tramo de río representado (flujo hacia +x)
    yR = Bw + tb                                     # cara exterior del muro derecho (captación)
    yA, yB = -tb - 6.0, yR + 9.5                     # márgenes representadas
    zb = -2.5                                        # fondo de la base
    s = caja(x0, yA, zb, x1, yB, 0)                                         # lecho del río (cota 0)
    s += caja(x0, yA, 0, x1, -tb, Hm)                                       # margen izquierda (relleno hasta el muro)
    s += caja(x0, yR, 0, x1, yB, Hm)                                        # margen derecha
    s += caja(x0, -tb, 0, x1, 0, Hm + 0.3)                                  # muro izquierdo (sobresale 0.30 m)
    s += caja(x0, Bw, 0, x1, yR, Hm + 0.3)                                  # muro derecho
    # barraje fijo (perfil del Vol. 05-D, parte vista sobre el lecho) y canal de limpia en la margen derecha
    xz = c + (b - c) * P / (P + df)
    s += prisma_xz([(0, 0), (0, P), (c, P), (xz, 0)], 0, Bw - bl)
    s += caja(b + Lp - 0.6, 0, 0, b + Lp, Bw, 0.5)                          # umbral al final de la poza
    s += caja(-2.0, Bw - bl - 0.8, 0, b + 1.0, Bw - bl, Hm + 0.3)           # pilar entre barraje y canal de limpia
    s += caja(0.6, Bw - bl, 0, 1.0, Bw, P + 0.4)                            # compuerta de limpia (cerrada)
    s += caja(-0.5, Bw - bl - 0.8, Hm - 0.3, 2.5, Bw, Hm + 0.3)             # puente de maniobra
    s -= caja(-2.0, Bw - bl, -0.5, x1 + 1, Bw, 0.0001)                      # canal de limpia 0.5 m más bajo
    # ventana de captación (b_vent) en el muro derecho, aguas arriba del barraje, con pilares de rejilla
    xv1 = -2.5; xv0 = xv1 - bv
    s -= caja(xv0, Bw - 0.1, 0.6, xv1, yR + 0.1, P + 0.5)
    for xp in np.linspace(xv0, xv1, 5)[1:-1]:
        s += caja(xp - 0.2, Bw, 0.6, xp + 0.2, yR, P + 0.5)
    # cámara desripiadora tras la ventana y arranque del canal de conducción hacia aguas abajo
    yc0 = yR; yc1 = yR + 3.6
    s -= caja(xv0, yc0, 0.3, xv1, yc1, Hm + 1)
    yk0 = yc0 + 0.15; yk1 = yk0 + bc
    s -= caja(xv1 - 0.01, yk0, 0.5, x1 + 1, yk1, Hm + 1)
    s += caja(xv1, yc0, 0.3, xv1 + 0.3, yk0, Hm)                            # muro de cierre de la cámara
    s += caja(xv1 + 0.6, yk0, 0.5, xv1 + 0.9, yk1, R["H_canal"] + 0.5)      # compuerta de admisión al canal
    s = s ^ caja(x0, yA, zb, x1, yB, 99)
    s = a_mm(s, k)
    s = grabar_abajo(s.translate([-x0 * k, -yA * k, -zb * k]), "O1 BOCATOMA 1:250", (x1 - x0) * k / 2, (yB - yA) * k / 2, 9)
    guardar(s, O_DIR / "O1_bocatoma_1-250.stl", "obras", "Bocatoma (barraje, poza, muros, limpia, ventana)", "1:250",
            f"barraje P = {P:.2f} m en B = {Bw:.0f} m; poza {Lp:.2f} m; muros H = {Hm:.2f} m; ventana {bv:.1f} m; "
            "altura de las márgenes = altura de los muros (supuesto)")


def canal():
    """O2 — Canal rectangular, tramo tipo de 15 m, con losa de cubierta en 5 m. 1:100."""
    esc = 100.0; k = 1000 / esc
    K = EC["canal"]; b, H, t, e = K["b"], K["H"], K["t"], K["e"]
    t = max(t, mm_min(esc, 1.6)); e = max(e, mm_min(esc, 1.6))
    L = 15.0; zb = -e - 0.8
    ya, yb = -3.0, b + t + 5.0
    suelo = prisma_yz([(ya, zb), (ya, H - 1.2), (-1.2, H - 0.15), (b + t + 0.3, H - 0.15), (b + t + 1.3, H + 2.0),
                       (yb, H + 3.0), (yb, zb)], 0, L)
    s = suelo - caja(-1, -t, -e, L + 1, b + t, 99)
    s += caja(0, -t, -e, L, b + t, 0)                                       # losa de fondo
    s += caja(0, -t, 0, L, 0, H)                                            # muros
    s += caja(0, b, 0, L, b + t, H)
    s += caja(10.0, -t, H, L, b + t, H + max(0.15, mm_min(esc, 1.5)))        # losa de cubierta (caída de rocas)
    s = s ^ caja(0, ya, zb, L, yb, 99)
    s = a_mm(s, k).translate([0, -ya * k, -zb * k])
    s = grabar_abajo(s, "O2 CANAL 1:100", L * k / 2, (yb - ya) * k / 2, 9)
    guardar(s, O_DIR / "O2_canal_tramo_tipo_1-100.stl", "obras", "Canal de conducción, tramo tipo de 15 m", "1:100",
            f"sección {b:.2f} × {H:.2f} m, muros {K['t']:.2f} m (impresos a 1.6 mm); talud de corte 1:0.5")


def desarenador():
    """O3 — Cámara de distribución + desarenador de N naves + transición de salida. 1:250, 2 piezas."""
    esc = 250.0; k = 1000 / esc
    D = EC["desarenador"]
    N = int(R["N_nave"]); Bn, Ld, Lcd, Lout = R["B_d_nave"], R["L_d"], R["L_cd"], R["Lt_out"]
    tw, Hd, eL, b = D["t_int"], D["H"], D["e"], R["b_c"]
    Bt = N * Bn + (N + 1) * tw
    xe, xs = Lcd, Lcd + Ld; xf = xs + Lout
    xa, xz = -6.0, xf + 4.0
    zt = 0.3                                                 # corona de muros (0.30 m sobre el terreno)
    zf = zt - Hd                                             # fondo de las naves
    zcan = zt - R["H_canal"]                                 # fondo del canal
    tol = 0.5                                                # tolva de lodos
    zb = zf - tol - eL - 0.6
    yM = Bt / 2 + 3.0
    env = SPoly([(xa, -b / 2), (0, -b / 2), (xe, -Bt / 2), (xs, -Bt / 2), (xf, -b / 2), (xz, -b / 2),
                 (xz, b / 2), (xf, b / 2), (xs, Bt / 2), (xe, Bt / 2), (0, b / 2), (xa, b / 2)])
    s = caja(xa, -yM, zb, xz, yM, 0)
    s += prisma_shp(env.buffer(D["t_ext"], join_style=2), zb, zt)
    hueco = [caja(xa - 1, -b / 2, zcan, 0, b / 2, 5),
             casco([(0, -b / 2, zcan), (0, b / 2, zcan), (0, -b / 2, 5), (0, b / 2, 5),
                    (xe, -Bt / 2, zf), (xe, Bt / 2, zf), (xe, -Bt / 2, 5), (xe, Bt / 2, 5)]),
             casco([(xs, -Bt / 2, zf), (xs, Bt / 2, zf), (xs, -Bt / 2, 5), (xs, Bt / 2, 5),
                    (xf, -b / 2, zcan), (xf, b / 2, zcan), (xf, -b / 2, 5), (xf, b / 2, 5)]),
             caja(xf, -b / 2, zcan, xz + 1, b / 2, 5)]
    for n in range(N):
        y0 = -Bt / 2 + tw + n * (Bn + tw); y1 = y0 + Bn; ym = (y0 + y1) / 2
        hueco.append(caja(xe - 0.01, y0, zf, xs + 0.01, y1, 5))
        hueco.append(casco([(xe, y0, zf), (xe, y1, zf), (xe, ym, zf - tol), (xs, y0, zf), (xs, y1, zf), (xs, ym, zf - tol)]))
    s -= union(hueco)
    # pantalla difusora con ranuras, pasarela y volantes de las compuertas de purga
    xp = Lcd * 0.6; yp = b / 2 + (Bt / 2 - b / 2) * 0.6
    pant = caja(xp, -yp, zf + 0.2, xp + 0.3, yp, zt - 0.2)
    for yy in np.linspace(-yp + 0.8, yp - 0.8, 9):
        pant -= caja(xp - 0.1, yy - 0.35, zf + 0.6, xp + 0.4, yy + 0.35, zt - 0.6)
    s += pant
    s += caja(xs - 0.6, -Bt / 2, zt, xs + 0.6, Bt / 2, zt + 0.25)
    for n in range(N):
        ym = -Bt / 2 + tw + n * (Bn + tw) + Bn / 2
        s += caja(xs - 0.4, ym - 0.4, zt + 0.25, xs + 0.4, ym + 0.4, zt + 1.2)
    s = s ^ caja(xa, -yM, zb, xz, yM, 99)
    corte = xs + 0.8
    piezas = [("a", xa, corte), ("b", corte, xz)]
    yp_ = Bt / 2 + D["t_ext"] + (yM - Bt / 2 - D["t_ext"]) / 2
    zp_ = (zb + 0) / 2
    for suf, u0, u1 in piezas:
        p = s ^ caja(u0, -yM, zb, u1, yM, 99)
        agu = []
        for yy in (-yp_, yp_):
            for xx, sg in ((corte, 1),):
                agu.append(tubo((xx - AGUJ_P / k, yy, zp_), (xx + AGUJ_P / k, yy, zp_), AGUJ_D / 2 / k, 28))
        p -= union(agu)
        p = a_mm(p, k).translate([-u0 * k, yM * k, -zb * k])
        p = grabar_abajo(p, f"O3{suf} DESARENADOR 1:250", (u1 - u0) * k / 2, yM * k, 8)
        guardar(p, O_DIR / f"O3{suf}_desarenador_1-250.stl", "obras",
                "Desarenador: cámara de distribución y naves" if suf == "a" else "Desarenador: transición de salida",
                "1:250", f"{N} naves de {Bn:.1f} × {Ld:.0f} m, H = {Hd:.1f} m, tolva {tol} m; une O3a con O3b con 2 pasadores")


def camara_carga():
    """O4 — Transición, cámara de carga, aliviadero lateral, rejilla, anclaje A1 e inicio de la tubería. 1:250."""
    esc = 250.0; k = 1000 / esc
    K = EC["camara"]; Bc, Lc, Hc, tc, ec_, y = K["B"], K["L"], K["H"], K["t"], K["e"], K["y"]
    D = R["D"]; b = R["b_c"]; Lalv = R["L_alv"]; halv = K["h_alv"]
    ang = math.atan2(R["Z_cc"] - R["Z_cm"], R["Lh_tub"])
    zt = 0.3; zf = zt - Hc; zw = zf + y; zcan = zt - R["H_canal"]
    xt0, xt1 = -20.0, 0.0                     # transición dibujada en 20 m (la real mide Lt_trans, ver Vol. 05)
    xa, xz = -25.0, 24.0
    yb_ = Bc / 2                              # muro del lado del aliviadero recto en y = +B/2
    ya_, yz_ = -Bc / 2 - tc - 2.5, Bc / 2 + tc + 1.5 + 0.3 + 2.5
    zb = -12.0
    s = caja(xa, ya_, zb, Lc + tc, yz_, 0)
    env = SPoly([(xa, yb_ - b), (xt0, yb_ - b), (xt1, -Bc / 2), (Lc, -Bc / 2), (Lc, Bc / 2), (xa, Bc / 2)])
    s += prisma_shp(env.buffer(tc, join_style=2), zb, zt) ^ caja(xa, ya_, zb, Lc + tc, yz_, 99)
    hueco = [caja(xa - 1, yb_ - b, zcan, xt0, yb_, 9),
             casco([(xt0, yb_ - b, zcan), (xt0, yb_, zcan), (xt0, yb_ - b, 9), (xt0, yb_, 9),
                    (xt1, -Bc / 2, zf), (xt1, Bc / 2, zf), (xt1, -Bc / 2, 9), (xt1, Bc / 2, 9)]),
             caja(xt1 - 0.01, -Bc / 2, zf, Lc, Bc / 2, 9)]
    s -= union(hueco)
    # aliviadero lateral: cresta del muro a nivel de aguas + h_alv sobre L_alv, y canal de demasías
    xal1 = Lc - 0.5; xal0 = xal1 - Lalv
    s -= caja(xal0, Bc / 2 - 0.1, zw + halv, xal1, Bc / 2 + tc + 0.1, 9)
    yd0 = Bc / 2 + tc; yd1 = yd0 + 1.5
    s += caja(xa, yd1, zb, Lc + tc, yd1 + 0.3, zt)
    dem = casco([(xal0, yd0, zw - 0.6), (xal0, yd1, zw - 0.6), (xal0, yd0, 9), (xal0, yd1, 9),
                 (Lc + tc + 0.01, yd0, zw - 2.2), (Lc + tc + 0.01, yd1, zw - 2.2), (Lc + tc + 0.01, yd0, 9), (Lc + tc + 0.01, yd1, 9)])
    s -= dem
    # rejilla fina inclinada 75° (barras de 0.30 m)
    h_rej = zt - zf; dx_r = h_rej / math.tan(math.radians(75))
    xr = Lc - 3.5
    for yy in np.arange(-Bc / 2 + 0.5, Bc / 2 - 0.3, 1.2):
        s += casco([(xr, yy, zf), (xr + 0.3, yy, zf), (xr, yy + 0.3, zf), (xr + 0.3, yy + 0.3, zf),
                    (xr + dx_r, yy, zt), (xr + dx_r + 0.3, yy, zt), (xr + dx_r, yy + 0.3, zt), (xr + dx_r + 0.3, yy + 0.3, zt)])
    s += caja(xr + dx_r - 0.3, -Bc / 2, zt, xr + dx_r + 0.9, Bc / 2, zt + 0.25)          # pasarela de limpieza
    # terreno aguas abajo: ladera con la pendiente de la tubería; anclaje A1, silleta y tubería
    zp0 = zf + 0.3 + D / 2                      # eje de la tubería a la salida
    xw = Lc + tc
    xA = xw + 3.0; aA = E["anclajes"][0]["a"]
    xq = xA + aA
    zl = lambda x: zp0 - D / 2 - 0.8 - max(0.0, x - xq) * math.tan(ang)
    lad = prisma_xz([(xw, zb), (xw, zl(xw)), (xq, zl(xq)), (xz, zl(xz)), (xz, zb)], ya_, yz_)
    s += lad
    s += caja(xA, -aA / 2, zl(xA), xA + aA, aA / 2, zp0 + aA / 2)                         # anclaje A1
    p_fin = (xz, 0, zp0 - (xz - xq) * math.tan(ang))
    s += tubo((Lc - 0.3, 0, zp0), (xq, 0, zp0), D / 2) + tubo((xq - 0.2, 0, zp0 + 0.2 * math.tan(ang)), p_fin, D / 2)
    s += casco([(xA + aA * 0.5, 0, zp0), (xq, 0, zp0), (xq + 0.8 * math.cos(ang), 0, zp0 - 0.8 * math.sin(ang))]).hull()
    xs_ = xq + R["sep_sill"] * math.cos(ang)
    s += caja(xs_ - 0.5, -D / 2 - 0.2, zl(xs_) - 0.5, xs_ + 0.5, D / 2 + 0.2, zp0 - (xs_ - xq) * math.tan(ang))   # silleta
    s += cil_z(xw + 1.2, 0, zp0, zt + 1.4 - zp0, max(0.2, mm_min(esc, 0.9)), 20)          # tubo de aireación
    s = s ^ caja(xa, ya_, zb, xz, yz_, 99)
    s = a_mm(s, k).translate([-xa * k, -ya_ * k, -zb * k])
    s = grabar_abajo(s, "O4 CAMARA DE CARGA 1:250", (xz - xa) * k / 2, (yz_ - ya_) * k / 2, 6)
    guardar(s, O_DIR / "O4_camara_de_carga_1-250.stl", "obras", "Cámara de carga, aliviadero lateral, rejilla y anclaje A1",
            "1:250", f"cámara {Bc:.0f} × {Lc:.0f} × {Hc:.2f} m; aliviadero {Lalv:.0f} m; tubería Ø{D:.2f} m; "
            f"transición dibujada en 20 m (real {R['Lt_trans']:.0f} m)")


def tuberia():
    """O5 — Tubería forzada completa sobre la ladera, con anclajes y silletas. 1:1000, 3 piezas."""
    esc = 1000.0; k = 1000 / esc                 # 1 mm = 1 m
    D, L, Lh = R["D"], R["L_tub"], R["Lh_tub"]; dz = R["Z_cc"] - R["Z_cm"]
    ang = math.atan2(dz, Lh); W = 40.0; base = 6.0
    zt = lambda x: base + (Lh - x) * dz / Lh           # ladera (x = 0 en la cámara de carga)
    dpipe = max(D, 2.0)
    ze = lambda x: zt(x) + 1.4                          # eje de la tubería (sobre silletas)
    xa, xz = -20.0, Lh + 42.0
    s = prisma_xz([(xa, 0), (xa, zt(0)), (0, zt(0)), (Lh, base), (xz, base), (xz, 0)], -W / 2, W / 2)
    s += tubo((-2.0, 0, ze(0)), (Lh + 2.0, 0, ze(Lh)), dpipe / 2, 32)
    s_sill = [i * R["sep_sill"] for i in range(1, int(L / R["sep_sill"]) + 1)]
    s_anc = [a["s"] for a in E["anclajes"]]
    for si in s_sill:
        if min(abs(si - sa) for sa in s_anc) < 3 or si > L - 3:
            continue
        x = si * Lh / L
        s += caja(x - 0.5, -1.2, zt(x) - 1, x + 0.5, 1.2, ze(x))
    for a in E["anclajes"]:
        x = a["s"] * Lh / L; aa = max(a["a"], 3.0)
        s += caja(x - aa / 2, -aa / 2, zt(x + aa / 2) - 1, x + aa / 2, aa / 2, ze(x) + aa / 2)
    # cámara de carga arriba y casa de máquinas abajo (volúmenes)
    Kc = EC["camara"]; Cc = E["casa"]
    s += caja(-Kc["L"] - 2, -Kc["B"] / 2 - 0.6, zt(0) - 1, -2, Kc["B"] / 2 + 0.6, zt(0) + 1.2)
    s -= caja(-Kc["L"] - 1.4, -Kc["B"] / 2, zt(0) - 0.6, -2.6, Kc["B"] / 2, zt(0) + 2)
    xc = Lh + 2
    s += caja(xc, -Cc["B"] / 2, base, xc + Cc["L"], Cc["B"] / 2, base + 14.0)
    s += prisma_yz([(-Cc["B"] / 2 - 1, base + 14), (0, base + 16.2), (Cc["B"] / 2 + 1, base + 14)], xc - 1, xc + Cc["L"] + 1)
    s = s ^ caja(xa, -W / 2, 0, xz, W / 2, 999)
    # cortes: T1 (parte alta), T2 (bloque bajo T1) y T3 (parte baja)
    xm = Lh / 2; zm = zt(xm)
    cortes = [("a", caja(xa - 1, -W, zm, xm, W, 999), "parte alta (cámara de carga, A1, A2)"),
              ("b", caja(xa - 1, -W, -1, xm, W, zm), "bloque de apoyo bajo la parte alta"),
              ("c", caja(xm, -W, -1, xz + 1, W, 999), "parte baja (casa de máquinas)")]
    pin = lambda p0, p1: tubo(p0, p1, AGUJ_D / 2, 28)
    pins_ab = [pin((xx, yy, zm - AGUJ_P), (xx, yy, zm + AGUJ_P)) for xx in (xm * 0.35, xm * 0.75) for yy in (-W / 4, W / 4)]
    pins_bc = [pin((xm - AGUJ_P, yy, zz), (xm + AGUJ_P, yy, zz)) for yy in (-W / 4, W / 4) for zz in (zm * 0.3,)]
    for suf, cj, nota in cortes:
        p = (s ^ cj) - union(pins_ab + pins_bc)
        bb = p.bounding_box()
        p = p.translate([-bb[0], -bb[1], -bb[2]])
        p = grabar_abajo(p, f"O5{suf} TUBERIA 1:1000", (bb[3] - bb[0]) / 2, W / 2, 6)
        guardar(p, O_DIR / f"O5{suf}_tuberia_forzada_1-1000.stl", "obras", f"Tubería forzada: {nota}", "1:1000",
                f"L = {L:.0f} m, Ø{D:.2f} m (impresa Ø{dpipe:.1f} mm), {len(s_sill)} posiciones de silleta cada {R['sep_sill']:.0f} m; "
                "O5a va encima de O5b y ambas junto a O5c (pasadores)")


def casa_maquinas():
    """O6 — Casa de máquinas con 2 grupos Pelton de eje vertical: edificio, techo desmontable y puente grúa. 1:250."""
    esc = 250.0; k = 1000 / esc
    C = E["casa"]; Lc, Bc, sep = C["L"], C["B"], C["sep_u"]
    mur = max(0.30, mm_min(esc, 1.2)); hn = 14.0; z_riel = 10.5
    Dg, Lg, Dr = G4["GDcarc"], G4["GLcarc"], G4["GDg"]
    xs = [9.0 + sep / 2, 9.0 + 3 * sep / 2]
    xa, xz, ya, yz, zb = -7.0, Lc + 6.0, -7.0, Bc + 5.0, -2.0
    s = caja(xa, ya, zb, xz, yz, 0)                                             # plataforma
    s += caja(-mur, -mur, 0, Lc + mur, Bc + mur, hn) - caja(0, 0, 0.01, Lc, Bc, hn + 1)
    s += caja(0, 0, 0, Lc, Bc, 0.2)                                             # piso de la sala
    s -= caja(0.8, Bc - 0.1, 0.2, 6.8, Bc + mur + 0.1, 6.2)                     # portón de montaje
    for xw_ in np.arange(3.0, Lc - 1.0, 4.25):                                   # ventanas altas
        for y0 in (-mur - 0.1, Bc - 0.1):
            if xw_ < 8 and y0 > 0:
                continue
            s -= caja(xw_, y0, 7.5, xw_ + 1.6, y0 + mur + 0.2, 9.5)
    for xc in [Lc * i / 4 for i in range(5)]:                                    # columnas de los pórticos
        for yc in (0.0, Bc - 0.5):
            s += caja(min(max(xc - 0.25, 0), Lc - 0.5), yc, 0, min(max(xc - 0.25, 0), Lc - 0.5) + 0.5, yc + 0.5, hn)
    s += caja(0, 0.0, z_riel - 0.6, Lc, 0.9, z_riel)                             # ménsulas del puente grúa
    s += caja(0, Bc - 0.9, z_riel - 0.6, Lc, Bc, z_riel)
    for x in xs:                                                                 # grupos generador-turbina
        s += cil_z(x, Bc / 2, 0.2, 0.6, Dg / 2 + 0.6, 48)                        # brocal del pozo
        s += cil_z(x, Bc / 2, 0.8, Lg, Dg / 2, 48)                               # carcasa del generador
        s += cil_z(x, Bc / 2, 0.8 + Lg, 0.4, Dg / 2 - 0.5, 48)                   # cruceta superior
        s += cil_z(x, Bc / 2, 1.2 + Lg, 1.0, 0.9, 32)                            # excitatriz
    s += caja(Lc - 7.0, 0, 0, Lc - 7.0 + mur, Bc, 4.0)                           # sala de control y celdas
    s += caja(Lc - 7.0, Bc / 2 - mur / 2, 0, Lc, Bc / 2 + mur / 2, 4.0)
    for i in range(3):                                                           # celdas 13.8 kV
        s += caja(Lc - 6.2 + i * 2.0, Bc - 2.2, 0.2, Lc - 4.8 + i * 2.0, Bc - 1.0, 2.6)
    s += caja(Lc - 5.5, 2.0, 0.2, Lc - 2.0, 3.2, 1.2)                            # pupitre de control
    # tubería: colector y derivaciones a cada unidad (entran por la fachada aguas arriba)
    D = R["D"]; zp = 0.2 + D / 2
    s += tubo((xa, -4.0, zp), (xs[1], -4.0, zp), D / 2) + tubo((xs[1], -4.0, zp), (xs[1], -mur, zp), 0.75 * D / 2)
    s += tubo((xs[0], -4.0, zp), (xs[0], -mur, zp), 0.75 * D / 2)
    s += cil_z(xs[1], -4.0, 0, zp, D / 2 * 1.02)                                 # codo (apoyo)
    s -= caja(xs[0] - 4, Bc + mur, -1.2, xs[1] + 4, yz + 1, 0.01)                 # canal de descarga
    s = s ^ caja(xa, ya, zb, xz, yz, 99)
    s = a_mm(s, k).translate([-xa * k, -ya * k, -zb * k])
    s = grabar_abajo(s, "O6 CASA DE MAQUINAS 1:250", (xz - xa) * k / 2, (yz - ya) * k / 2, 8)
    guardar(s, O_DIR / "O6a_casa_de_maquinas_1-250.stl", "obras", "Casa de máquinas: edificio con los 2 grupos", "1:250",
            f"{Lc:.0f} × {Bc:.0f} × {hn:.0f} m; generadores Ø{Dg:.2f} m; ventanas y portón esquemáticos")
    # techo a dos aguas desmontable, con reborde que encaja dentro de los muros
    hol = 0.25 / k
    t = prisma_yz([(-mur - 1.0, 0), (Bc / 2, 2.2), (Bc + mur + 1.0, 0)], -mur - 1.0, Lc + mur + 1.0)
    t += caja(hol, hol, -0.8, Lc - hol, Bc - hol, 0.01) - caja(0.6, 0.6, -1.0, Lc - 0.6, Bc - 0.6, 0.02)
    t = a_mm(t, k)
    guardar(t, O_DIR / "O6b_casa_techo_1-250.stl", "obras", "Casa de máquinas: techo desmontable", "1:250",
            "se imprime con el reborde hacia arriba (voltear en el laminador)")
    g = caja(0, 0, 0, 1.0, Bc - 0.2, 1.0) + caja(0.2, -0.2, 1.0, 0.8, Bc, 1.4) + caja(0.3, Bc / 2 - 0.6, 1.0, 0.7, Bc / 2 + 0.6, 1.9)
    guardar(a_mm(g, k), O_DIR / "O6c_puente_grua_1-250.stl", "obras", f"Casa de máquinas: puente grúa {C['grua_t']} t", "1:250",
            "va apoyado en las ménsulas de los muros")


def subestacion():
    """O7 — Subestación elevadora 13.8/138 kV, disposición del Vol. 05-F (patio 44 × 28 m). 1:250."""
    esc = 250.0; k = 1000 / esc
    SE = json.load(open(RES / "sistema_electrico.json"))
    a138, vano = 3.0, 10.0                     # separación entre fases y vano entre soportes (sistema_electrico.py)
    xa, xz, ya, yz, zb = -1.5, 45.5, -1.5, 29.5, -1.5
    s = caja(xa, ya, zb, xz, yz, 0) + caja(0, 0, 0, 44, 28, 0.15)               # plataforma y grava del patio
    cer = max(0.15, mm_min(esc, 1.2))
    s += caja(0, 0, 0, 44, cer, 2.4) + caja(0, 28 - cer, 0, 44, 28, 2.4) + caja(0, 0, 0, cer, 28, 2.4) + caja(44 - cer, 0, 0, 44, 28, 2.4)
    s -= caja(14.0, -0.5, 0.15, 19.0, cer + 0.5, 3)                             # portón
    col = mm_min(esc, 2.0)
    yb = 22.0
    for xp in np.arange(4, 41, vano):                                           # pórticos de barra
        for yy in (yb - a138 * 1.3, yb + a138 * 1.3):
            s += caja(xp - col / 2, yy - col / 2, 0, xp + col / 2, yy + col / 2, 10.0)
        s += caja(xp - col / 2, yb - a138 * 1.3, 9.4, xp + col / 2, yb + a138 * 1.3, 10.0)
    for f in (-1, 0, 1):                                                        # barras 138 kV (3 fases) sobre las vigas
        s += caja(4 - col / 2, yb + f * a138 - col / 2, 10.0, 40 + col / 2, yb + f * a138 + col / 2, 10.0 + col)

    def polo(x, y, h, d=0.5):
        return cil_z(x, y, 0, h, max(d, col) / 2, 20)

    for xb, linea in ((12.0, False), (30.0, True)):                             # bahías de transformador y de línea
        for f in (-1, 0, 1):
            xx = xb + f * a138 * 0.7
            for yy, h in ((18.0, 5.0), (15.5, 4.5), (13.0, 4.0)):              # seccionador, interruptor, TC
                s += polo(xx, yy, h)
            s += caja(xx - col / 2, 12.0, 0, xx + col / 2, 18.5, 0.6)           # viga de soporte
            if linea:
                s += polo(xx, 10.8, 4.0)                                        # transformador de tensión
    # transformador elevador con foso, muro cortafuego, radiadores, aisladores y tanque conservador
    s -= caja(8.5, 3.5, -0.3, 15.5, 9.5, 0.2)
    s += caja(9.5, 4.8, -0.3, 14.5, 8.2, 3.4)
    s += caja(14.5, 5.0, -0.3, 15.3, 8.0, 3.0)
    for i in range(3):
        s += cil_z(10.5 + i * 1.5, 6.5, 3.4, 2.0, max(0.25, col / 2), 16)
    s += tubo((9.6, 4.6, 4.4), (14.4, 4.6, 4.4), 0.5) + caja(10.0, 4.4, 3.4, 10.6, 4.9, 4.0) + caja(13.4, 4.4, 3.4, 14.0, 4.9, 4.0)
    s += caja(7.6, 3.0, 0, 7.6 + max(0.3, cer), 10.0, 6.0)
    # pórtico de salida de la LT 138 kV
    for xx in (26.5, 33.5):
        s += caja(xx - col, 5.4, 0, xx + col, 6.6, 14.0)
    s += caja(26.5 - col, 5.4, 13.0, 33.5 + col, 6.6, 14.0)
    s += caja(1.5, 1.5, 0, 8.5, 5.0, 0.5)                                       # ducto de barras / cables 13.8 kV
    s = s ^ caja(xa, ya, zb, xz, yz, 99)
    s = a_mm(s, k).translate([-xa * k, -ya * k, -zb * k])
    s = grabar_abajo(s, "O7 SUBESTACION 13.8/138 kV 1:250", (xz - xa) * k / 2, (yz - ya) * k / 2, 7)
    guardar(s, O_DIR / "O7_subestacion_1-250.stl", "obras", "Subestación elevadora 13.8/138 kV", "1:250",
            f"patio 44 × 28 m (Vol. 05-F); transformador {R['S_T']:.0f} MVA; pórticos y equipos esquemáticos")


# =====================================================================================
#  3. VISTAS, PLANO DE ARMADO Y RESUMEN
# =====================================================================================
def vista_malla(ax, tm, color="#b9b2a5", titulo="", elev=35, azim=-60):
    ext = float(tm.extents.max())
    v, f = trimesh.remesh.subdivide_to_size(tm.vertices, tm.faces, max_edge=ext / 30, max_iter=12)
    tm = trimesh.Trimesh(v, f, process=False)
    n = tm.face_normals
    luz = np.array([-0.4, -0.6, 0.7]); luz /= np.linalg.norm(luz)
    sh = np.clip(n @ luz, 0, 1) * 0.65 + 0.35
    base = np.array(matplotlib.colors.to_rgb(color))
    pc = Poly3DCollection(v[f], facecolors=np.clip(base[None, :] * sh[:, None], 0, 1), edgecolors="none", linewidths=0)
    ax.add_collection3d(pc)
    mn, mx = v.min(0), v.max(0)
    ax.set_xlim(mn[0], mx[0]); ax.set_ylim(mn[1], mx[1]); ax.set_zlim(mn[2], mx[2])
    ax.set_box_aspect(tuple(np.maximum(mx - mn, 1e-3)), zoom=1.15); ax.view_init(elev, azim); ax.set_axis_off()
    ax.set_title(titulo, fontsize=8)


def vistas_obras():
    archivos = sorted(O_DIR.glob("O*.stl"))
    nf = math.ceil(len(archivos) / 4)
    fig = plt.figure(figsize=(16, 4.0 * nf))
    nombres = {i["archivo"].split("/")[-1]: i for i in RESUMEN["obras"]}
    for i, a in enumerate(archivos):
        tm = trimesh.load(a)
        ax = fig.add_subplot(nf, 4, i + 1, projection="3d")
        inf = nombres.get(a.name, {})
        vista_malla(ax, tm, "#c9c1b3", elev=40, azim=60 if a.name.startswith("O1") else -50, titulo=f"{a.stem.split('_')[0]}  {inf.get('nombre', '')}\n{inf.get('escala', '')}  "
                                       f"{inf.get('x_mm', 0):.0f} × {inf.get('y_mm', 0):.0f} × {inf.get('z_mm', 0):.0f} mm")
    fig.suptitle("PCH Inambari–Limbani — obras para imprimir en 3D (medidas del expediente)", fontsize=12, weight="bold")
    fig.tight_layout(); fig.savefig(P_DIR / "vistas_obras.png", dpi=110); plt.close(fig)


def vista_terreno(T):
    st = 3
    Z = T.Zmm[::st, ::st]
    X, Y = np.meshgrid(np.arange(Z.shape[1]) * T.dx * st, np.arange(Z.shape[0]) * T.dx * st)
    ls = LightSource(azdeg=315, altdeg=40)
    rgb = ls.shade(Z, cmap=plt.cm.gist_earth, vert_exag=1, blend_mode="soft", vmin=Z.min() - 20, vmax=Z.max() + 10)
    fig = plt.figure(figsize=(11, 8.5)); ax = fig.add_subplot(projection="3d")
    ax.plot_surface(X, Y, Z, facecolors=rgb, rstride=1, cstride=1, linewidth=0, antialiased=False, shade=False)
    for ln, c, lw in ((T.canal, "#1565c0", 2.2), (T.tub, "#b71c1c", 2.6)):
        xs, ys = np.asarray(ln.coords).T
        ax.plot(xs, ys, [T.h(x, y) + 2 for x, y in zip(xs, ys)], color=c, lw=lw, zorder=10)
    rr = T.ruta * T.dx
    ax.plot(rr[:, 1], rr[:, 0], T.Zmm[T.ruta[:, 0], T.ruta[:, 1]] + 1, color="#29b6f6", lw=1.6)
    for nom in ("Bocatoma", "Casa de máquinas"):
        pol = T.huellas[nom]; x, y = pol.centroid.x, pol.centroid.y
        ax.text(x, y, T.h(x, y) + 25, nom, fontsize=8, ha="center", color="k", zorder=20,
                bbox=dict(fc="w", ec="none", alpha=0.7))
    for i in range(1, NP):
        ax.plot([i * PIEZA] * 2, [0, T.L], [T.Zmm.max() + 5] * 2, color="w", lw=0.6, ls="--")
        ax.plot([0, T.L], [i * PIEZA] * 2, [T.Zmm.max() + 5] * 2, color="w", lw=0.6, ls="--")
    ax.set_box_aspect((1, 1, T.Zmm.max() / T.L), zoom=1.45); ax.view_init(38, -115); ax.set_axis_off()
    ax.set_title("Terreno real 1:10 000 (relieve verdadero) — 9 piezas de 160 mm, armado 480 × 480 mm", fontsize=10, weight="bold")
    fig.tight_layout(); fig.savefig(P_DIR / "vista_terreno_armado.png", dpi=120); plt.close(fig)


def plano_armado(T):
    fig = plt.figure(figsize=(16.54, 11.69))                                    # A3 horizontal
    ax = fig.add_axes([0.03, 0.06, 0.55, 0.86])
    ls = LightSource(azdeg=315, altdeg=45)
    ext = [0, T.L, 0, T.L]
    ax.imshow(ls.hillshade(T.Z, vert_exag=1.5, dx=T.res, dy=T.res), cmap="gray", origin="lower", extent=ext, alpha=0.9)
    cs = ax.contour(np.arange(T.Z.shape[1]) * T.dx, np.arange(T.Z.shape[0]) * T.dx, T.Z, levels=np.arange(1000, 2700, 100),
                    colors="#6d4c41", linewidths=0.35)
    ax.clabel(cs, fmt="%d", fontsize=5)
    qi, qj = np.where(T.queb); ax.plot(qj * T.dx, qi * T.dx, ",", color="#4fc3f7", alpha=0.6)
    rr = T.ruta * T.dx; ax.plot(rr[:, 1], rr[:, 0], color="#0288d1", lw=1.8, label="Río (rebajado 1 mm)")
    ax.plot(*T.canal.xy, color="#1565c0", lw=2.0, label=f"Canal ({R['L_canal']:.0f} m) — banqueta con ranura")
    ax.plot(*T.tub.xy, color="#c62828", lw=2.5, label="Tubería forzada — lomo de 1 mm")
    if T.lt is not None:
        ax.plot(*T.lt.xy, color="#6a1b9a", lw=0.8, ls="--", label="LT 138 kV (torres = postes Ø1.4 mm)")
    for cod, x, y in T.torres:
        ax.plot(x, y, "^", color="#6a1b9a", ms=4)
    for nom, pol in T.huellas.items():
        ax.fill(*pol.exterior.xy, color="#ff8f00", ec="k", lw=0.5)
        off = {"Bocatoma": (14, -14), "Desarenador": (14, 6), "Cámara de carga": (14, -8), "Casa de máquinas": (-95, 10),
               "Subestación": (16, 12)}.get(nom, (12, 6))
        ax.annotate(nom, (pol.centroid.x, pol.centroid.y), xytext=off, textcoords="offset points", fontsize=7,
                    bbox=dict(fc="w", ec="none", alpha=0.8), arrowprops=dict(arrowstyle="-", lw=0.5))
    for i in range(NP):
        for j in range(NP):
            cod = "ABC"[NP - 1 - j] + str(i + 1)
            ax.add_patch(plt.Rectangle((i * PIEZA, j * PIEZA), PIEZA, PIEZA, fill=False, ec="#d50000", lw=1.4))
            ax.text(i * PIEZA + 8, j * PIEZA + PIEZA - 8, f"T-{cod}", fontsize=13, weight="bold", color="#d50000", va="top",
                    bbox=dict(fc="w", ec="none", alpha=0.75))
            for f in (1 / 3, 2 / 3):
                if i < NP - 1:
                    ax.plot((i + 1) * PIEZA, j * PIEZA + f * PIEZA, "o", mfc="w", mec="#d50000", ms=5)
                if j < NP - 1:
                    ax.plot(i * PIEZA + f * PIEZA, (j + 1) * PIEZA, "o", mfc="w", mec="#d50000", ms=5)
    ax.annotate("N", (T.L - 15, T.L - 12), xytext=(T.L - 15, T.L - 45), ha="center", fontsize=12, weight="bold",
                arrowprops=dict(arrowstyle="-|>", lw=1.5))
    ax.plot([10, 110], [12, 12], color="k", lw=3); ax.text(60, 16, "1 km (100 mm)", ha="center", fontsize=8)
    ax.set_xlim(0, T.L); ax.set_ylim(0, T.L); ax.set_xticks(np.arange(0, T.L + 1, 80)); ax.set_yticks(np.arange(0, T.L + 1, 80))
    ax.tick_params(labelsize=6); ax.set_xlabel("mm en la maqueta (oeste → este)", fontsize=7); ax.set_ylabel("mm (sur → norte)", fontsize=7)
    ax.legend(loc="lower right", fontsize=7, framealpha=0.9)
    ax.set_title(f"PLANO DE ARMADO DEL TERRENO — 9 piezas de 160 × 160 mm, escala 1:10 000 (H = V)\n"
                 f"Zona {2 * MED / 1000:.1f} × {2 * MED / 1000:.1f} km, UTM 19S, centro E {CX:.0f} / N {CY:.0f}; "
                 f"modelo Copernicus GLO-30; cotas {T.Z.min():.0f}–{T.Z.max():.0f} m", fontsize=10, weight="bold")
    # tabla de piezas
    ax2 = fig.add_axes([0.60, 0.06, 0.38, 0.86]); ax2.axis("off")
    filas = [["Pieza", "Escala", "Tamaño (mm)", "Vol. cm³"]]
    for i in RESUMEN["terreno"] + RESUMEN["obras"]:
        filas.append([Path(i["archivo"]).stem.split("_")[0], i["escala"], f"{i['x_mm']:.0f}×{i['y_mm']:.0f}×{i['z_mm']:.0f}",
                      f"{i['volumen_cm3']:.0f}"])
    tb = ax2.table(cellText=filas, loc="upper center", cellLoc="center", colWidths=[0.22, 0.18, 0.34, 0.16])
    tb.auto_set_font_size(False); tb.set_fontsize(7.5); tb.scale(1, 1.25)
    for c in range(4):
        tb[0, c].set_facecolor("#eeeeee"); tb[0, c].set_text_props(weight="bold")
    notas = (
        "CÓMO ARMAR\n"
        "1. Imprimir T-A1 … T-C3 y 12 pasadores (PASADOR_3x14mm, + 4 de repuesto).\n"
        "2. Colocar las piezas según la cuadrícula: fila A al norte, columna 1 al oeste.\n"
        "   El código está grabado debajo de cada pieza, con una flecha al norte.\n"
        f"3. Unir con los pasadores (agujeros Ø{AGUJ_D} mm, {AGUJ_P} mm de fondo, a {PIN_Z:.0f} mm de altura) y una gota de pegamento.\n"
        "4. Pintar: río y quebradas (surcos) de azul, canal y tubería de gris, obras de naranja.\n\n"
        "IMPRESIÓN SUGERIDA (PLA, boquilla 0.4 mm)\n"
        "Capa 0.2 mm · 2–3 perímetros · relleno 8–10 % (giroide) · sin soportes, salvo el techo O6b\n"
        "(imprimir volteado) y la ventana de O1 si el puente de la impresora es débil.\n"
        f"Cama supuesta {CAMA:.0f} × {CAMA:.0f} mm: todas las piezas caben. Las piezas del terreno son altas\n"
        "(hasta 15 cm): conviene imprimirlas de a una, con borde (brim) de 5 mm.\n\n"
        "OBRAS (medidas del expediente)\n"
        "O1 bocatoma, O3 desarenador, O4 cámara de carga, O6 casa de máquinas y O7 subestación a 1:250;\n"
        "O2 canal a 1:100; O5 tubería forzada completa a 1:1000 (O5a sobre O5b, junto a O5c).\n"
        "En el terreno las obras y el canal están agrandados para que se vean (el modelo de 30 m no los ve).\n"
        "La subestación en el terreno es referencial (entre la casa de máquinas y la torre E-001).")
    ax2.text(0.0, 0.0, notas, fontsize=7.6, va="bottom", ha="left", family="DejaVu Sans")
    fig.text(0.99, 0.01, "Generado por calc/maqueta_3d.py — PCH Inambari–Limbani", ha="right", fontsize=6, color="#666")
    fig.savefig(OUT / "plano_de_armado.pdf"); fig.savefig(P_DIR / "plano_de_armado.png", dpi=110); plt.close(fig)


if __name__ == "__main__":
    for d in (T_DIR, O_DIR):
        for f in d.glob("*.stl"):
            f.unlink()
    T, T2 = terreno()
    print("Obras…")
    bocatoma(); canal(); desarenador(); camara_carga(); tuberia(); casa_maquinas(); subestacion()
    print("Vistas y plano de armado…")
    vista_terreno(T); vistas_obras(); plano_armado(T)
    RESUMEN["zona"] = dict(centro_utm19s=[CX, CY], lado_m=2 * MED, cota_min=float(T.Z.min()), cota_max=float(T.Z.max()),
                           dem="Copernicus GLO-30 (30 m)")
    json.dump(RESUMEN, open(OUT / "resumen_maqueta.json", "w"), indent=1, ensure_ascii=False)
    malas = [i["archivo"] for g in ("terreno", "obras") for i in RESUMEN[g] if not (i["cerrado"] and i["cabe_en_cama"])]
    print(f"{len(RESUMEN['terreno']) + len(RESUMEN['obras'])} archivos STL; con problemas: {malas or 'ninguno'}")
