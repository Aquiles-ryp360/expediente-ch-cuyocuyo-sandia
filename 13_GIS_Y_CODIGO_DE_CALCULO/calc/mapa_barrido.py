"""Mapa regional del barrido: 20 mejores esquemas sin solape, restricciones y esquema elegido."""
from pathlib import Path
import geopandas as gpd, matplotlib, numpy as np, pandas as pd
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
B = Path(__file__).resolve().parent.parent; rg = np.load(B / "datos/dem/region60.npz"); z, T = rg["z"], rg["T"]
ext = (T[2], T[2] + z.shape[1] * T[0], T[5] + z.shape[0] * T[4], T[5]); hs = LightSource(315, 40).hillshade(z, vert_exag=1, dx=T[0] * 107800, dy=-T[4] * 110640)
fig, ax = plt.subplots(figsize=(10, 11)); ax.imshow(hs, cmap="gray", extent=ext, alpha=.8)
c = np.load(B / "datos/region_cauces.npz"); m = c["A"] > 150; ax.scatter(c["lon"][m], c["lat"][m], s=.3, color="#4FC3F7")
lee = lambda n: gpd.read_file(B / f"datos/ingemmet/restr_{n}.geojson")
gpd.read_file(B / "gis/base/peru_provincias.geojson").query("NOMBPROV == 'SANDIA'").boundary.plot(ax=ax, color="k", lw=1.2, ls="--")
lee("paisaje_cultural").plot(ax=ax, color="#8E24AA", alpha=.45); lee("amortiguamiento").plot(ax=ax, color="#2E7D32", alpha=.25); lee("area_natural").plot(ax=ax, color="#1B5E20", alpha=.4)
R = gpd.read_file(B / "gis/fase3_ranking.geojson"); R.plot(ax=ax, column="LCOE_cons", cmap="RdYlGn_r", vmin=45, vmax=95, lw=4)
for _, r in R.iterrows():
    x, y = r.geometry.coords[0]; ax.annotate(str(r["rank"]), (x, y), fontsize=8, weight="bold", color="w", bbox=dict(fc="k", alpha=.6, lw=0, pad=1))
D = gpd.read_file(B / "gis/fase3_detalle.geojson"); e = D[(D["rank"] == 1) & (D.tipo.isin(["captacion", "casa_maquinas"]))]; e.plot(ax=ax, color="w", edgecolor="k", markersize=90, marker="*", zorder=6)
for n, lo, la in [("Cuyocuyo", -69.537, -14.470), ("Sandia", -69.466, -14.322), ("Limbani", -69.691, -14.150), ("Patambuco", -69.619, -14.362), ("San Juan del Oro", -69.154, -14.221), ("Ananea (SET 60 kV)", -69.534, -14.679)]:
    ax.plot(lo, la, "o", color="w", mec="k", ms=5); ax.annotate(n, (lo, la), xytext=(5, 4), textcoords="offset points", fontsize=8.5, bbox=dict(fc="w", alpha=.7, lw=0, pad=1))
sm = plt.cm.ScalarMappable(cmap="RdYlGn_r", norm=plt.Normalize(45, 95)); cb = fig.colorbar(sm, ax=ax, shrink=.5, pad=.01); cb.set_label("Costo de la energía, escenario conservador (US$/MWh)")
for col, lab in [("#8E24AA", "Paisaje Cultural Cuyocuyo (veto)"), ("#1B5E20", "PN Bahuaja-Sonene / RN Tambopata"), ("#2E7D32", "Zona de amortiguamiento")]: ax.fill([], [], color=col, alpha=.5, label=lab)
ax.plot([], [], "k--", label="Provincia de Sandia"); ax.plot([], [], "*", color="w", mec="k", ms=12, label="Esquema elegido (n.º 1)")
ax.set_xlim(-69.95, -68.8); ax.set_ylim(-14.75, -13.45); ax.set_aspect(1 / np.cos(np.radians(14.1))); ax.legend(loc="lower right", fontsize=8)
ax.set_title("Barrido de 51 222 esquemas de pasada — los 20 mejores sin solaparse (número = puesto)", fontsize=11)
fig.tight_layout(); fig.savefig(B / "figuras/fase3_mapa_barrido.png", dpi=150)
