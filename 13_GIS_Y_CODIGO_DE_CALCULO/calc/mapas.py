"""
MAPAS — Plano de ubicación y localización, y planta general de obras
PCH Inambari–Limbani (Puno). Curso Centrales Hidroeléctricas — UNA Puno, EPIME.

Lee : gis/base/* (límites INEI, Natural Earth, ANP SERNANP, capitales distritales INEI)
      gis/PCH_Inambari_Limbani.geojson (obras y LT, generado por complementos.py)
      resultados/resultados.json
Salida (figuras/):
  map_ubicacion_A3.pdf    lámina PU-01 (4 paneles: Sudamérica-Perú, Puno, prov. Sandia, área del proyecto)
  map_planta_A3.pdf       lámina PG-01 (planta general con LT 138 kV + perfil longitudinal)
  map_ubicacion_A4.pdf    figura para la memoria descriptiva (Vol. 01)
  map_zoom_A4.pdf         figura del área del proyecto (Vol. 01 / 06)
  *.png                   las mismas en imagen (200 dpi)
"""
import json
import math
from pathlib import Path

import numpy as np
import geopandas as gpd
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.patches import Rectangle, FancyArrow, Polygon as MPoly
from matplotlib.lines import Line2D
from shapely.geometry import box, Point, LineString
from scipy.interpolate import splprep, splev
from pyproj import Transformer

BASE = Path(__file__).resolve().parent.parent
GB, FIG, RES = BASE / "gis" / "base", BASE / "figuras", BASE / "resultados"
R = json.load(open(RES / "resultados.json"))
MM = 1 / 25.4
plt.rcParams.update({"font.family": "serif", "font.size": 7.5, "axes.titlesize": 8.5, "axes.titleweight": "bold"})
AZ, AZ2, AMB, ROJ, VER, GR = "#0B3D91", "#1E88E5", "#FF8F00", "#C62828", "#2E7D32", "#6b7280"
C_TIERRA, C_PUNO, C_SANDIA, C_AGUA = "#f3efe6", "#cfe0f7", "#ffd9a0", "#a9d3f5"
to_utm = Transformer.from_crs("EPSG:4326", "EPSG:32719", always_xy=True)
halo = [pe.withStroke(linewidth=2.2, foreground="white")]

# ----------------------------------------------------------------------------- capas
paises = gpd.read_file(GB / "ne_sudamerica_paises.geojson")
deps = gpd.read_file(GB / "peru_departamentos.geojson")
provs = gpd.read_file(GB / "peru_provincias.geojson")
dists = gpd.read_file(GB / "puno_distritos.geojson")
lago = gpd.read_file(GB / "ne_lagos_titicaca.geojson")
anp = pd.concat([gpd.read_file(GB / f) for f in ["anp_pn_bahuaja_sonene.gpkg", "anp_rn_tambopata.gpkg", "anp_rn_titicaca.gpkg"]])
anp = gpd.GeoDataFrame(anp, crs="EPSG:4326")
caps = pd.read_csv(GB / "capitales_distritales_puno_INEI.csv").drop_duplicates("inei")
obras = gpd.read_file(BASE / "gis" / "PCH_Inambari_Limbani.geojson")
puno = deps[deps.NOMBDEP == "PUNO"]
provs_puno = provs[provs.FIRST_IDPR.astype(str).str.startswith("21")]
sandia_prov = provs_puno[provs_puno.NOMBPROV == "SANDIA"]
dist_sandia = dists[dists.NOMBPROV == "SANDIA"]
caps_sandia = caps[caps.provincia == "SANDIA"]

pts = {r.nombre: r.geometry for r in obras.itertuples() if r.geometry.geom_type == "Point" and isinstance(r.nombre, str)}
estr = obras[obras.codigo.notna()] if "codigo" in obras.columns else obras.iloc[0:0]
lin = {r.nombre: r.geometry for r in obras.itertuples() if r.geometry.geom_type == "LineString"}

# eje del río Inambari y perfil del terreno (DEM): ver geo_comun.py
from geo_comun import eje_rio, perfil_terreno, CFG
rio = eje_rio(400)
vias_v = gpd.read_file(BASE / "datos" / "ingemmet" / "restr_via_vecinal.geojson")
_W = obras[(obras.geometry.geom_type == "Point") & obras.nombre.notna()].to_crs("EPSG:32719").total_bounds
_cx, _cy = (_W[0] + _W[2]) / 2, (_W[1] + _W[3]) / 2
ZB = (_cx - 5500, _cy - 6000, _cx + 5500, _cy + 6000)          # 11 x 12 km alrededor de las obras          # recuadro del área del proyecto (UTM)
_zb = gpd.GeoSeries([box(*ZB)], crs="EPSG:32719").to_crs("EPSG:4326").total_bounds
DIST_P = ["LIMBANI", "COASA"]
rio_up = rio[:2]


def aspect_geo(ax, lat):
    ax.set_aspect(1 / math.cos(math.radians(lat)))


def norte(ax, x, y, size=0.06, color="k"):
    ax.annotate("", xy=(x, y + size), xytext=(x, y), xycoords="axes fraction",
                arrowprops=dict(arrowstyle="-|>,head_width=0.45,head_length=0.9", color=color, lw=1.4))
    ax.text(x, y + size + 0.012, "N", transform=ax.transAxes, ha="center", va="bottom", fontsize=9, weight="bold")


def escala_utm(ax, x0, y0, km, alto):
    """Barra de escala gráfica en coordenadas UTM (m)."""
    n = 4
    for i in range(n):
        ax.add_patch(Rectangle((x0 + i * km * 1000 / n, y0), km * 1000 / n, alto,
                               fc="k" if i % 2 == 0 else "white", ec="k", lw=0.6, zorder=20))
    for i in [0, n // 2, n]:
        ax.text(x0 + i * km * 1000 / n, y0 + alto * 1.6, f"{km * i / n:g}", ha="center", va="bottom", fontsize=6.5, zorder=20,
                path_effects=halo)
    ax.text(x0 + km * 1000 + 150, y0 + alto / 2, "km", va="center", fontsize=6.5, zorder=20, path_effects=halo)


def caja(ax, b, color=ROJ, lw=1.2, ls="-"):
    x0, y0, x1, y1 = b
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec=color, lw=lw, ls=ls, zorder=15))


def marco_geo(ax, bb, paso, fmt="{:.1f}°"):
    ax.set_xlim(bb[0], bb[2]); ax.set_ylim(bb[1], bb[3])
    xt = np.arange(math.ceil(bb[0] / paso) * paso, bb[2], paso)
    yt = np.arange(math.ceil(bb[1] / paso) * paso, bb[3], paso)
    ax.set_xticks(xt); ax.set_yticks(yt)
    ax.set_xticklabels([fmt.format(abs(v)) + "O" for v in xt], fontsize=5.5)
    ax.set_yticklabels([fmt.format(abs(v)) + "S" for v in yt], fontsize=5.5)
    ax.tick_params(length=2, pad=1)
    ax.grid(True, lw=0.3, color="#9aa", alpha=0.5, ls=":")
    ax.set_xlabel(""); ax.set_ylabel("")
    for sp in ax.spines.values():
        sp.set_lw(0.8)


# ----------------------------------------------------------------------------- paneles
def panel_peru(ax):
    bb = (-82.5, -19.5, -66.0, 1.0)
    ax.set_facecolor(C_AGUA)
    paises.plot(ax=ax, color="#ebe7de", ec="#999", lw=0.4)
    deps.plot(ax=ax, color=C_TIERRA, ec="#888", lw=0.35)
    puno.plot(ax=ax, color=AZ2, ec=AZ, lw=0.8, alpha=0.85)
    lago.plot(ax=ax, color=C_AGUA, ec="#5c9bd1", lw=0.3)
    for nm, (x, y) in {"COLOMBIA": (-73.5, -0.8), "ECUADOR": (-79.5, -1.0), "BRASIL": (-69.0, -8.5), "BOLIVIA": (-66.8, -16.6),
                       "CHILE": (-69.5, -19.0), "OCÉANO\nPACÍFICO": (-80.3, -13.5)}.items():
        ax.text(x, y, nm, fontsize=5.2, color="#555", ha="center", style="italic")
    ax.text(-74.6, -9.5, "PERÚ", fontsize=9, weight="bold", color="#333", ha="center", path_effects=halo)
    c = puno.geometry.iloc[0].representative_point()
    ax.annotate("PUNO", (c.x, c.y), xytext=(-77.0, -17.6), fontsize=7, weight="bold", color=AZ,
                arrowprops=dict(arrowstyle="-", color=AZ, lw=0.8), path_effects=halo)
    marco_geo(ax, bb, 5, "{:.0f}°"); aspect_geo(ax, -9)
    ax.set_title("UBICACIÓN NACIONAL", pad=3)
    norte(ax, 0.9, 0.82, 0.08)


def panel_puno(ax):
    b = puno.total_bounds
    bb = (b[0] - 0.15, b[1] - 0.15, b[2] + 0.15, b[3] + 0.15)
    ax.set_facecolor("#f7f7f7")
    deps.plot(ax=ax, color="#eeeeee", ec="#aaa", lw=0.3)
    provs_puno.plot(ax=ax, color=C_PUNO, ec="#6b8fbf", lw=0.4)
    sandia_prov.plot(ax=ax, color=C_SANDIA, ec=AMB, lw=1.0)
    anp.plot(ax=ax, color="none", ec=VER, lw=0.6, hatch="////", alpha=0.7)
    lago.plot(ax=ax, color=C_AGUA, ec="#5c9bd1", lw=0.4)
    for r in provs_puno.itertuples():
        p = r.geometry.representative_point()
        if r.NOMBPROV in ("SANDIA",):
            continue
        ax.text(p.x, p.y, r.NOMBPROV.title().replace("De ", "de "), fontsize=4.6, ha="center", va="center", color="#33507a",
                path_effects=halo)
    ps = sandia_prov.geometry.iloc[0].representative_point()
    ax.text(ps.x, ps.y, "SANDIA", fontsize=7, weight="bold", ha="center", color="#8a4b00", path_effects=halo)
    for nm, dist_ in [("Puno", "PUNO"), ("Juliaca", "JULIACA")]:
        c = caps[caps.distrito == dist_].iloc[0]
        ax.plot(c.longitude, c.latitude, "s", ms=3, color="k")
        ax.text(c.longitude + 0.06, c.latitude, nm, fontsize=5.8, va="center", path_effects=halo)
    ax.text(-69.55, -15.95, "Lago\nTiticaca", fontsize=5.5, color="#1f5f95", ha="center", style="italic")
    ax.text(-69.35, -13.25, "PN Bahuaja-\nSonene", fontsize=5, color=VER, ha="center", path_effects=halo)
    _l = np.array(lin["LT 138 kV"].coords); caja(ax, (_l[:, 0].min() - .08, _l[:, 1].min() - .08, _l[:, 0].max() + .08, _l[:, 1].max() + .08), ROJ, 1.2)
    marco_geo(ax, bb, 1, "{:.0f}°"); aspect_geo(ax, -15)
    ax.set_title("UBICACIÓN REGIONAL — PUNO", pad=3)


def panel_sandia(ax):
    b = sandia_prov.total_bounds
    bb = (b[0] - 0.12, b[1] - 0.12, b[2] + 0.05, b[3] + 0.05)
    ax.set_facecolor("#f7f7f7")
    dists.plot(ax=ax, color="#eeeeee", ec="#bbb", lw=0.3)
    dist_sandia.plot(ax=ax, color="#fbe8cc", ec="#c58a3a", lw=0.5)
    dists[dists.NOMBDIST.isin(DIST_P)].plot(ax=ax, color=C_SANDIA, ec=AMB, lw=1.0)
    anp.plot(ax=ax, color="none", ec=VER, lw=0.7, hatch="////", alpha=0.8)
    for r in dist_sandia.itertuples():
        p = r.geometry.representative_point()
        ax.text(p.x, p.y - 0.025, r.NOMBDIST.title().replace("De ", "de "), fontsize=4.8, ha="center", color="#7a4a10", path_effects=halo)
    for r in caps_sandia.itertuples():
        ax.plot(r.longitude, r.latitude, "o", ms=2.5, color="k", zorder=5)
    lt = lin.get("LT 138 kV")
    ax.plot(*np.array(lt.coords).T, color=AMB, lw=1.2, zorder=6)
    ax.plot(rio[:, 0], rio[:, 1], color=AZ2, lw=1.0, zorder=5)
    caja(ax, tuple(_zb), ROJ, 1.2)
    ax.text(-69.10, -13.92, "PN Bahuaja-Sonene", fontsize=5, color=VER, ha="center", path_effects=halo)
    marco_geo(ax, bb, 0.25, "{:.2f}°"); aspect_geo(ax, -14.2)
    ax.set_title("UBICACIÓN PROVINCIAL — SANDIA (y LT a Ananea)", pad=3)


def utm(geom_or_xy):
    if isinstance(geom_or_xy, tuple):
        return to_utm.transform(*geom_or_xy)
    return geom_or_xy


def panel_zoom(ax, compacto=False):
    dz = dists.to_crs("EPSG:32719")
    E0, N0, E1, N1 = ZB
    ax.set_facecolor("#f9f7f1")
    dz.plot(ax=ax, color="#f9f7f1", ec="#b58b52", lw=1.0, ls="--")
    for r in dz.itertuples():
        if r.geometry is None: continue
        p = r.geometry.intersection(box(E0, N0, E1, N1))
        if not p.is_empty and p.area > 4e6:
            rp = p.representative_point()
            ax.text(rp.x, rp.y, f"DISTRITO\n{r.NOMBDIST}\n(prov. {r.NOMBPROV.title()})", fontsize=6.5, color="#9a6a2a",
                    ha="center", alpha=0.85, weight="bold")
    vv = vias_v.to_crs("EPSG:32719").clip(box(E0, N0, E1, N1))
    if len(vv): vv.plot(ax=ax, color="#6d4c41", lw=1.3, ls=(0, (5, 2)), zorder=4)
    # río
    rx, ry = to_utm.transform(rio[:, 0], rio[:, 1])
    ux, uy = to_utm.transform(rio_up[:, 0], rio_up[:, 1])
    ax.plot(rx, ry, color=AZ2, lw=2.2, solid_capstyle="round", zorder=3)
    ax.plot(ux, uy, color=AZ2, lw=2.2, zorder=3)
    i = 200
    ang = math.degrees(math.atan2(ry[i + 3] - ry[i], rx[i + 3] - rx[i]))
    ax.text(rx[i] + 300, ry[i], "Río Inambari\n(talweg DEM)", fontsize=6.3, color="#1565c0", rotation=ang, style="italic",
            ha="left", path_effects=halo)
    # LT y estructuras
    lt = np.array(lin["LT 138 kV"].coords); lx, ly = to_utm.transform(lt[:, 0], lt[:, 1])
    ax.plot(lx, ly, color=AMB, lw=1.4, zorder=6, label="Línea de transmisión 138 kV")
    for r in estr.itertuples():
        x, y = to_utm.transform(r.geometry.x, r.geometry.y)
        mk = "^" if r.tipo != "Suspensión" else "o"
        ax.plot(x, y, mk, ms=3.6 if mk == "^" else 2.0, color="#a35400", zorder=7)
        if r.tipo != "Suspensión" and not compacto:
            ax.text(x + 200, y, r.codigo, fontsize=5.2, color="#a35400", va="center", path_effects=halo, zorder=8)
    # obras hidráulicas
    cx = np.array(lin["Canal"].coords); cxx, cyy = to_utm.transform(cx[:, 0], cx[:, 1])
    ax.plot(cxx, cyy, color=AZ, lw=2.6, zorder=8, label="Canal de conducción")
    tb = np.array(lin["Tubería forzada"].coords); tx, ty = to_utm.transform(tb[:, 0], tb[:, 1])
    ax.plot(tx, ty, color=ROJ, lw=3.0, zorder=9, label="Tubería forzada")
    simb = {"Bocatoma": ("D", AZ), "Desarenador": ("s", AZ), "Cámara de carga": ("s", ROJ), "Casa de máquinas": ("p", "k")}
    offs = {"Bocatoma": (-500, -350, "right"), "Desarenador": (400, -150, "left"), "Cámara de carga": (450, 0, "left"),
            "Casa de máquinas": (-450, 120, "right")}
    for nm, (m, c) in simb.items():
        p = pts[nm]; x, y = to_utm.transform(p.x, p.y)
        ax.plot(x, y, m, ms=7 if nm == "Casa de máquinas" else 5.5, color=c, mec="k", mew=0.6, zorder=10)
        if not (compacto and nm == "Desarenador"):
            dx, dy, ha = offs[nm]
            ax.text(x + dx, y + dy, nm, fontsize=6.8, weight="bold", ha=ha, va="center", zorder=11, path_effects=halo)
    # localidades
    for r in caps.itertuples():
        x, y = to_utm.transform(r.longitude, r.latitude)
        if E0 < x < E1 and N0 < y < N1:
            ax.plot(x, y, "o", ms=6, mfc="white", mec="k", mew=1.2, zorder=10)
            ax.plot(x, y, "o", ms=2, color="k", zorder=11)
            izq = False
            ax.text(x + (-350 if izq else 350), y + (250 if izq else -250), f"{r.capital}\n{r.altitude:.0f} m s.n.m.",
                    fontsize=6.5, va="bottom" if izq else "top", ha="right" if izq else "left", zorder=11, path_effects=halo)
    # llegada
    dentro = [(x, y) for x, y in zip(lx, ly) if E0 < x < E1 and N0 < y < N1]
    if dentro:
        ax.text(dentro[-1][0] - 300, dentro[-1][1] + 200, f"LT 138 kV hacia\nSET Ananea ({R['L_lt']:.0f} km)", fontsize=5.8,
                color="#a35400", va="bottom", ha="right", path_effects=halo, zorder=9)
    ax.set_xlim(E0, E1); ax.set_ylim(N0, N1); ax.set_aspect("equal")
    paso = 2000
    xt = np.arange(math.ceil(E0 / paso) * paso, E1, paso); yt = np.arange(math.ceil(N0 / paso) * paso, N1, paso)
    ax.set_xticks(xt); ax.set_yticks(yt)
    ax.set_xticklabels([f"{v/1000:,.0f}".replace(",", " ") + " E" for v in xt], fontsize=5.6)
    ax.set_yticklabels([f"{v/1000:,.0f}".replace(",", " ") + " N" for v in yt], fontsize=5.6, rotation=90, va="center")
    ax.set_xlabel("Coordenadas UTM WGS84, zona 19 Sur (km)", fontsize=6.2); ax.set_ylabel("")
    ax.grid(True, lw=0.35, color="#8899aa", ls=":")
    ax.set_title("ÁREA DEL PROYECTO — PCH INAMBARI–LIMBANI", pad=4)
    leg = [Line2D([], [], color=AZ2, lw=2.2, label="Río Inambari (talweg DEM 30 m)"),
           Line2D([], [], color="#6d4c41", lw=1.3, ls=(0, (5, 2)), label="Vía vecinal PU-503 (MTC)"),
           Line2D([], [], color=AZ, lw=2.6, label="Canal de conducción"),
           Line2D([], [], color=ROJ, lw=3.0, label="Tubería forzada"),
           Line2D([], [], color=AMB, lw=1.4, marker="^", ms=4, mfc="#a35400", mec="#a35400", label="LT 138 kV y estructuras"),
           Line2D([], [], color="#b58b52", lw=1.0, ls="--", label="Límite distrital (INEI)"),
           Line2D([], [], color="k", lw=0, marker="o", mfc="white", mec="k", ms=6, label="Capital distrital (INEI)")]
    ax.legend(handles=leg, loc="lower right", fontsize=5.8, framealpha=0.92, borderpad=0.6, title="LEYENDA", title_fontsize=6.5)
    norte(ax, 0.93, 0.86, 0.07)
    escala_utm(ax, E0 + 900, N0 + 900, 4, 180)


# ----------------------------------------------------------------------------- PU-01 (A3)
def lamina_ubicacion():
    fig = plt.figure(figsize=(390 * MM, 220 * MM))
    axz = fig.add_axes([0.035, 0.07, 0.50, 0.88])
    panel_zoom(axz)
    ax1 = fig.add_axes([0.575, 0.53, 0.20, 0.42]); panel_peru(ax1)
    ax2 = fig.add_axes([0.785, 0.53, 0.20, 0.42]); panel_puno(ax2)
    ax3 = fig.add_axes([0.575, 0.07, 0.24, 0.40]); panel_sandia(ax3)
    # cuadro de coordenadas
    axt = fig.add_axes([0.83, 0.07, 0.165, 0.40]); axt.axis("off")
    filas = []
    for nm in ["Bocatoma", "Desarenador", "Cámara de carga", "Casa de máquinas"]:
        p = pts[nm]; x, y = to_utm.transform(p.x, p.y)
        z = obras[obras.nombre == nm].cota.iloc[0]
        filas.append([nm, f"{x:,.0f}".replace(",", " "), f"{y:,.0f}".replace(",", " "), f"{z:.1f}"])
    lt = np.array(lin["LT 138 kV"].coords); x, y = to_utm.transform(lt[-1, 0], lt[-1, 1])
    filas.append(["SET llegada LT 138 kV", f"{x:,.0f}".replace(",", " "), f"{y:,.0f}".replace(",", " "), "—"])
    tb = axt.table(cellText=filas, colLabels=["Punto", "Este (m)", "Norte (m)", "Cota"], loc="upper center",
                   cellLoc="center", colWidths=[0.40, 0.22, 0.25, 0.15])
    tb.auto_set_font_size(False); tb.set_fontsize(5.6); tb.scale(1, 1.55)
    for (r_, c_), cell in tb.get_celld().items():
        cell.set_linewidth(0.4)
        if r_ == 0:
            cell.set_facecolor("#0B3D91"); cell.set_text_props(color="white", weight="bold")
        elif c_ == 0:
            cell.set_text_props(ha="left")
    axt.set_title("CUADRO DE COORDENADAS\nUTM WGS84 – Zona 19 S", fontsize=7.2, weight="bold", pad=2)
    txt = ("Ubicación política\n"
           "Región: Puno · Provincia: Sandia\n"
           "Distrito: Limbani (obras en margen\nderecha; la orilla izquierda es Coasa)\n"
           f"Cuenca: río Inambari ({CFG['A_km2']:.0f} km²)\n\n"
           f"Salto bruto: {R['Hb']:.0f} m  ·  Q diseño: {R['Qd']:.2f} m³/s\n"
           f"Potencia: {R['Pe']/1000:.2f} MW  ·  2 Pelton verticales")
    axt.text(0.0, 0.30, txt, fontsize=6.0, va="top", transform=axt.transAxes, linespacing=1.35,
             bbox=dict(boxstyle="round,pad=0.5", fc="#EAF3FF", ec="#0B3D91", lw=0.6))
    fig.savefig(FIG / "map_ubicacion_A3.pdf"); fig.savefig(FIG / "map_ubicacion_A3.png", dpi=200)
    plt.close(fig)


# ----------------------------------------------------------------------------- PG-01 (A3)
def lamina_planta():
    fig = plt.figure(figsize=(390 * MM, 220 * MM))
    ax = fig.add_axes([0.035, 0.36, 0.30, 0.60])
    # planta detallada de obras hidráulicas
    E = lambda p: to_utm.transform(p.x, p.y)
    xs, ys = zip(*[E(pts[k]) for k in pts])
    cx = np.array(lin["Canal"].coords); cxx, cyy = to_utm.transform(cx[:, 0], cx[:, 1])
    tb = np.array(lin["Tubería forzada"].coords); tx, ty = to_utm.transform(tb[:, 0], tb[:, 1])
    lt = np.array(lin["LT 138 kV"].coords); lx, ly = to_utm.transform(lt[:, 0], lt[:, 1])
    rx, ry = to_utm.transform(rio[:, 0], rio[:, 1])
    ux, uy = to_utm.transform(rio_up[:, 0], rio_up[:, 1])
    x0, x1 = min(xs) - 900, max(xs) + 900; y0, y1 = min(ys) - 600, max(ys) + 900
    ax.set_facecolor("#f9f7f1")
    dz = dists.to_crs("EPSG:32719"); dz.boundary.plot(ax=ax, color="#b58b52", lw=1.0, ls="--")
    ax.plot(rx, ry, color=AZ2, lw=4, alpha=0.8, solid_capstyle="round"); ax.plot(ux, uy, color=AZ2, lw=4, alpha=0.8)
    ax.plot(cxx, cyy, color=AZ, lw=3.2, zorder=5)
    ax.plot(tx, ty, color=ROJ, lw=3.6, zorder=6)
    ax.plot(lx, ly, color=AMB, lw=1.6, zorder=4)
    for r in estr.itertuples():
        x, y = to_utm.transform(r.geometry.x, r.geometry.y)
        if x0 < x < x1 and y0 < y < y1:
            ax.plot(x, y, "^" if r.tipo != "Suspensión" else "o", ms=4, color="#a35400", zorder=6)
            ax.text(x + 60, y + 40, r.codigo, fontsize=5.2, color="#a35400", path_effects=halo)
    # progresivas del canal cada 500 m
    seg = np.r_[0, np.cumsum(np.hypot(np.diff(cxx), np.diff(cyy)))]
    Lc = R["L_canal"]
    for pk in range(0, int(Lc) + 1, 500):
        t = pk / Lc * seg[-1]
        px, py = np.interp(t, seg, cxx), np.interp(t, seg, cyy)
        ax.plot(px, py, "|", color="k", ms=8, mew=1.0, zorder=7)
        ax.text(px - 80, py + 40, f"0+{pk:03d}" if pk < 1000 else f"{pk//1000}+{pk%1000:03d}", fontsize=5.6,
                rotation=60, ha="right", path_effects=halo, zorder=7)
    lab = {"Bocatoma": (-150, 90, "right", "BOCATOMA\nBarraje Creager"), "Desarenador": (150, -110, "left", "DESARENADOR\n2 naves"),
           "Cámara de carga": (160, 0, "left", "CÁMARA DE CARGA"), "Casa de máquinas": (-160, 60, "right", "CASA DE MÁQUINAS\n2 grupos Pelton verticales")}
    for nm, (dx, dy, ha, t) in lab.items():
        x, y = E(pts[nm])
        ax.plot(x, y, "s", ms=7, color="white", mec="k", mew=1.2, zorder=9)
        ax.text(x + dx, y + dy, t, fontsize=6.8, weight="bold", ha=ha, va="center", zorder=10, path_effects=halo)
    mid = len(cxx) // 2
    ax.text(np.mean(cxx[1:]) + 120, np.mean(cyy[1:]) - 60, f"Canal rectangular {R['b_c']:.2f}×{R['H_canal']:.2f} m\nL = {Lc:,.0f} m, S = 0.001".replace(",", " "),
            fontsize=6.2, color=AZ, rotation=62, ha="left", path_effects=halo)
    ax.text(np.mean(tx) + 110, np.mean(ty) - 80, f"Tubería forzada Ø{R['D']*1000:.0f} mm\nL = {R['L_tub']:,.0f} m".replace(",", " "),
            fontsize=6.2, color=ROJ, rotation=72, ha="left", path_effects=halo)
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect("equal")
    paso = 500
    xt = np.arange(math.ceil(x0 / paso) * paso, x1, paso); yt = np.arange(math.ceil(y0 / paso) * paso, y1, paso)
    ax.set_xticks(xt); ax.set_yticks(yt)
    ax.set_xticklabels([f"{v:,.0f}".replace(",", " ") for v in xt], fontsize=5.2)
    ax.set_yticklabels([f"{v:,.0f}".replace(",", " ") for v in yt], fontsize=5.2, rotation=90, va="center")
    ax.grid(True, lw=0.35, color="#8899aa", ls=":")
    ax.set_xlabel("Este (m)", fontsize=6.2); ax.set_ylabel("Norte (m)", fontsize=6.2)
    ax.set_title("PLANTA GENERAL DE OBRAS HIDRÁULICAS (UTM WGS84 – 19 S)", pad=4)
    norte(ax, 0.05, 0.85, 0.08)
    ax.add_patch(Rectangle((x1 - 1300, y0 + 150), 1000, 45, fc="k", ec="k", zorder=12))
    ax.add_patch(Rectangle((x1 - 1300 + 250, y0 + 150), 250, 45, fc="white", ec="k", zorder=13))
    ax.add_patch(Rectangle((x1 - 1300 + 750, y0 + 150), 250, 45, fc="white", ec="k", zorder=13))
    for i, v in enumerate([0, 250, 500, 750, 1000]):
        ax.text(x1 - 1300 + v, y0 + 230, f"{v}", ha="center", fontsize=5.5, zorder=13, path_effects=halo)
    ax.text(x1 - 250, y0 + 172, "m", fontsize=5.5, va="center", zorder=13)
    # planta de la LT completa (derecha)
    ax2 = fig.add_axes([0.355, 0.36, 0.30, 0.60])
    ax2.set_facecolor("#f9f7f1")
    dz.boundary.plot(ax=ax2, color="#b58b52", lw=0.8, ls="--")
    ax2.plot(rx, ry, color=AZ2, lw=2.2); ax2.plot(cxx, cyy, color=AZ, lw=2.2); ax2.plot(tx, ty, color=ROJ, lw=2.4)
    ax2.plot(lx, ly, color=AMB, lw=1.6)
    for r in estr.itertuples():
        x, y = to_utm.transform(r.geometry.x, r.geometry.y)
        es_esp = r.tipo != "Suspensión"
        ax2.plot(x, y, "^" if es_esp else "o", ms=4 if es_esp else 1.8, color="#a35400")
        if es_esp and r.tipo == "Terminal":
            ax2.text(x + 900, y, f"{r.codigo} ({r.armado})", fontsize=5.4, color="#a35400", va="center", path_effects=halo)
    for r in caps[caps.distrito.isin(["LIMBANI", "ANANEA", "COASA"])].itertuples():
        x, y = to_utm.transform(r.longitude, r.latitude)
        ax2.plot(x, y, "o", ms=6, mfc="white", mec="k", mew=1.1); ax2.text(x + 300, y - 300, r.capital, fontsize=6.4, weight="bold",
                                                                            path_effects=halo)
    bx0, bx1 = min(lx.min(), cxx.min()) - 1500, max(lx.max(), cxx.max()) + 2500
    by0, by1 = min(ly.min(), cyy.min()) - 2500, max(ly.max(), cyy.max()) + 1200
    ax2.set_xlim(bx0, bx1); ax2.set_ylim(by0, by1); ax2.set_aspect("equal")
    paso = 2000
    xt = np.arange(math.ceil(bx0 / paso) * paso, bx1, paso); yt = np.arange(math.ceil(by0 / paso) * paso, by1, paso)
    ax2.set_xticks(xt); ax2.set_yticks(yt)
    ax2.set_xticklabels([f"{v/1000:,.0f}".replace(",", " ") for v in xt], fontsize=5.2)
    ax2.set_yticklabels([f"{v/1000:,.0f}".replace(",", " ") for v in yt], fontsize=5.2, rotation=90, va="center")
    ax2.grid(True, lw=0.35, color="#8899aa", ls=":")
    ax2.set_xlabel("Este (km)", fontsize=6.2); ax2.set_ylabel("Norte (km)", fontsize=6.2)
    ax2.set_title(f"TRAZO DE LA LT 138 kV ({len(estr)} estructuras, km UTM)", pad=4)
    norte(ax2, 0.08, 0.83, 0.08)
    # cuadro de elementos y estructuras especiales
    axt = fig.add_axes([0.68, 0.36, 0.31, 0.60]); axt.axis("off")
    filas = []
    def fila(nm, p, z, obs):
        x, y = to_utm.transform(p.x, p.y)
        filas.append([nm, f"{x:,.0f}".replace(",", " "), f"{y:,.0f}".replace(",", " "), z, obs])
    fila("Bocatoma (eje barraje)", pts["Bocatoma"], f"{R['Z_cap']:.1f}", f"Creager P={R['P_barr']:.1f} m")
    fila("Desarenador", pts["Desarenador"], f"{R['Z_cap']-0.15:.1f}", f"2 naves {R['B_d']/2:.2f}×{R['L_d']:.0f} m")
    fila("Cámara de carga", pts["Cámara de carga"], f"{R['Z_cc']:.1f}", f"V ≥ {R['Vol_cc']:.0f} m³")
    fila("Casa de máquinas (eje)", pts["Casa de máquinas"], f"{R['Z_cm']:.1f}", "2 Pelton vert.")
    esp_ = [r for r in estr.itertuples() if r.tipo != "Suspensión"]
    for r in esp_[:10] + esp_[-2:]:
        fila(f"{r.codigo} ({r.armado})", r.geometry, "—", f"prog. {r.progresiva/1000:.2f} km")
    filas.append([f"(... {len(esp_) - 12} estructuras especiales más: ver Vol. 06)", "", "", "", ""])
    tb = axt.table(cellText=filas, colLabels=["Elemento", "Este (m)", "Norte (m)", "Cota", "Observación"], loc="upper center",
                   cellLoc="center", colWidths=[0.30, 0.15, 0.17, 0.11, 0.27])
    tb.auto_set_font_size(False); tb.set_fontsize(5.4); tb.scale(1, 1.6)
    for (r_, c_), cell in tb.get_celld().items():
        cell.set_linewidth(0.4)
        if r_ == 0:
            cell.set_facecolor("#0B3D91"); cell.set_text_props(color="white", weight="bold")
        elif c_ == 0:
            cell.set_text_props(ha="left")
    axt.set_title("CUADRO DE ELEMENTOS Y ESTRUCTURAS ESPECIALES\n(UTM WGS84 – Zona 19 S)", fontsize=7.2, weight="bold", pad=2)
    resumen = (f"Canal: L = {R['L_canal']:,.0f} m, sección {R['b_c']:.2f}×{R['H_canal']:.2f} m, S = 0.001\n"
               f"Tubería forzada: Ø{R['D']*1000:.0f} mm, L = {R['L_tub']:,.0f} m, e = {R['tramos'][0]['e']}–{R['tramos'][-1]['e']} mm (A36)\n"
               f"LT 138 kV: {len(estr)} estructuras, {R['L_lt']:.1f} km, AAAC 240 mm², vano medio ≈ 350 m\n"
               f"Salto bruto {R['Hb']:.0f} m · neto {R['Hn']:.1f} m · Qd {R['Qd']:.2f} m³/s · {R['Pe']/1000:.2f} MW").replace(",", " ")
    axt.text(0.0, 0.02, resumen, fontsize=5.9, va="bottom", transform=axt.transAxes, linespacing=1.45,
             bbox=dict(boxstyle="round,pad=0.5", fc="#EAF3FF", ec="#0B3D91", lw=0.6))
    # perfil longitudinal
    ax3 = fig.add_axes([0.06, 0.06, 0.92, 0.24])
    Zcap, Zcc, Zcm = R["Z_cap"], R["Z_cc"], R["Z_cm"]
    xcc, xcm = R["x_cc"], R["x_cm"]
    xs_ = [0, 120, xcc, xcm, xcm + 80]; zs_ = [Zcap, Zcap - 0.15, Zcc, Zcm, Zcm - 3]
    xt_ = np.linspace(-80, xcm + 200, 400)
    _s, _zt = perfil_terreno(); _sc = _s * xcm / _s[-1]
    ax3.fill_between(_sc, Zcm - 60, _zt, color="#e6d9b8", alpha=0.7, label="Terreno sobre el trazo (DEM 30 m)")
    ax3.plot(xs_[:3], zs_[:3], color=AZ, lw=2.4, label="Canal (S = 0.001)")
    ax3.plot(xs_[2:4], zs_[2:4], color=ROJ, lw=3, label=f"Tubería forzada Ø{R['D']*1000:.0f} mm")
    # anclajes
    for t in R["tramos"]:
        xa = xcc + t["x1"] / R["L_tub"] * (xcm - xcc)
        za = Zcc - t["x1"] / R["L_tub"] * (Zcc - Zcm)
        ax3.plot(xa, za, "s", ms=5, color="#555")
        ax3.text(xa - 30, za - 12, f"Fin tramo {t['i']} (e = {t['e']} mm)", fontsize=5.6, color="#333", ha="right", va="top",
                 path_effects=halo)
    for xx, zz, tt in [(0, Zcap, "Bocatoma"), (xcc, Zcc, "Cámara de carga"), (xcm, Zcm, "Casa de máquinas")]:
        ax3.annotate(f"{tt}\n{zz:.1f} m s.n.m.", (xx, zz), xytext=(xx + (60 if xx < xcm else 70), zz + (28 if xx < xcm else 70)),
                     fontsize=6.2, weight="bold", arrowprops=dict(arrowstyle="-", lw=0.6), path_effects=halo)
        ax3.plot(xx, zz, "o", ms=4.5, color="k")
    ax3.annotate("", xy=(xcm + 140, Zcm), xytext=(xcm + 140, Zcap), arrowprops=dict(arrowstyle="<->", lw=0.9))
    ax3.text(xcm + 160, (Zcm + Zcap) / 2, f"Hb = {R['Hb']:.1f} m\nHn = {R['Hn']:.1f} m", fontsize=6.5, va="center", weight="bold")
    ax3.set_xlim(-80, xcm + 420); ax3.set_ylim(Zcm - 60, max(_zt.max(), Zcap) + 60)
    ax3.set_xlabel("Progresiva (m)", fontsize=6.5); ax3.set_ylabel("Cota (m s.n.m.)", fontsize=6.5)
    ax3.tick_params(labelsize=6); ax3.grid(True, lw=0.3, ls=":")
    ax3.legend(fontsize=5.8, ncol=5, loc="lower left", framealpha=0.9)
    ax3.set_title("PERFIL LONGITUDINAL DEL APROVECHAMIENTO — Esc. H 1/20 000, V 1/4 000 (aprox.)", pad=3)
    fig.savefig(FIG / "map_planta_A3.pdf"); fig.savefig(FIG / "map_planta_A3.png", dpi=200)
    plt.close(fig)


# ----------------------------------------------------------------------------- figuras A4
def figuras_a4():
    fig = plt.figure(figsize=(170 * MM, 150 * MM))
    a1 = fig.add_axes([0.03, 0.50, 0.30, 0.46]); panel_peru(a1)
    a2 = fig.add_axes([0.36, 0.50, 0.30, 0.46]); panel_puno(a2)
    a3 = fig.add_axes([0.69, 0.50, 0.30, 0.46]); panel_sandia(a3)
    a4 = fig.add_axes([0.10, 0.03, 0.80, 0.44]); panel_zoom(a4, compacto=True)
    fig.savefig(FIG / "map_ubicacion_A4.pdf"); fig.savefig(FIG / "map_ubicacion_A4.png", dpi=220)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(165 * MM, 150 * MM))
    panel_zoom(ax)
    fig.tight_layout(); fig.savefig(FIG / "map_zoom_A4.pdf"); fig.savefig(FIG / "map_zoom_A4.png", dpi=220)
    plt.close(fig)


if __name__ == "__main__":
    lamina_ubicacion()
    lamina_planta()
    figuras_a4()
    # distancia a ANP (para la memoria)
    a_utm = anp.to_crs("EPSG:32719")
    pc = Point(*to_utm.transform(pts["Casa de máquinas"].x, pts["Casa de máquinas"].y))
    d = {r.anp_nombre: r.geometry.distance(pc) / 1000 for r in a_utm.itertuples()}
    with open(RES / "valores_mapa.tex", "w") as fh:
        fh.write("% Generado por calc/mapas.py\n")
        fh.write(f"\\newcommand{{\\dANPbs}}{{{min(v for k, v in d.items() if 'Bahuaja' in k):.0f}}}\n")
        fh.write(f"\\newcommand{{\\dANPtamb}}{{{min(v for k, v in d.items() if 'Tambopata' in k):.0f}}}\n")
        fh.write(f"\\newcommand{{\\dANPtiti}}{{{min(v for k, v in d.items() if 'Titicaca' in k):.0f}}}\n")
    print({k: round(v, 1) for k, v in d.items()})
