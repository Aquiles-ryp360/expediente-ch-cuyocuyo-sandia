"""Mapa C vs D con peligros geológicos inventariados por INGEMMET (GEOCATMIN, consulta 2026-12-11)."""
import io
from pathlib import Path
import geopandas as gpd, matplotlib, numpy as np, requests
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from PIL import Image
from shapely.geometry import Point
B = Path(__file__).resolve().parent.parent
PEL = [("Deslizamiento activo Ayo", -69.4762, -14.3697, "alto", "INGEMMET A7805 (set-2026): deslizamiento rotacional y derrumbe, activo, peligro alto"),
       ("Deslizamiento Tucosenco", -69.49298, -14.39049, "medio", "SAN-05: antiguo deslizamiento que represó el río; se reactiva por sectores"),
       ("Zona crítica km 13.7-17.5", -69.47591, -14.38826, "medio", "Boletín C 77, n.° 1911: flujo de detritos y erosión de ladera; activo"),
       ("Derrumbe Llajtapata", -69.47815, -14.40198, "bajo", "SAN-04"), ("Derrumbe Iguapa", -69.47792, -14.3781, "bajo", "SAN-06"), ("Derrumbe Chiguisia", -69.47981, -14.3599, "bajo", "SAN-08")]
p = gpd.GeoDataFrame([dict(nombre=n, nivel=k, fuente=f, geometry=Point(x, y)) for n, x, y, k, f in PEL], crs=4326); p.to_file(B / "gis/fase2_peligros_ingemmet.geojson", driver="GeoJSON")
t = gpd.read_file(B / "gis/fase2_trazos.geojson"); o = gpd.read_file(B / "gis/fase1_obras.geojson"); pu, tu = p.to_crs(32719), t[t.tipo == "canal"].to_crs(32719)
for _, r in tu.iterrows(): print(r.alt, r.margen, {n: round(g.distance(r.geometry)) for n, g in zip(pu.nombre, pu.geometry)})
c = gpd.GeoSeries([Point(-69.4835, -14.386)], crs=4326).to_crs(3857).iloc[0]; m = 4100; w = 2700; bb = (c.x - w, c.y - m, c.x + w, c.y + m)
r = requests.get("https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export", params=dict(bbox=",".join(map(str, bb)), bboxSR=3857, imageSR=3857, size="1080,1640", format="jpg", f="image"), timeout=90); r.raise_for_status()
fig, ax = plt.subplots(figsize=(8.2, 12)); ax.imshow(np.asarray(Image.open(io.BytesIO(r.content)).convert("RGB")), extent=(bb[0], bb[2], bb[1], bb[3]))
gpd.read_file(B / "gis/fase1_rio.geojson").to_crs(3857).plot(ax=ax, color="cyan", lw=1.3, ls="--"); T = t.to_crs(3857); O = o.to_crs(3857); COL = dict(C="#FF5252", D="#FFB300")
for a in "DC":
    for mar, ls in (("izquierda", "-"), ("derecha", (0, (5, 2)))):
        s = T[(T.alt == a) & (T.margen == mar)]; s.plot(ax=ax, color=COL[a], lw=2.2, ls=ls); ax.plot([], [], color=COL[a], ls=ls, lw=2.2, label=f"Canal {a}, margen {mar}")
    O[(O.alt == a) & (O.tipo == "casa_maquinas")].plot(ax=ax, color=COL[a], marker="s", markersize=110, edgecolor="w", zorder=6)
O[(O.alt == "C") & (O.tipo == "captacion")].plot(ax=ax, color="w", marker="^", markersize=160, edgecolor="k", zorder=6)
for _, q in p.to_crs(3857).iterrows():
    ax.plot(q.geometry.x, q.geometry.y, "X", color={"alto": "#D50000", "medio": "#FF6D00", "bajo": "#FFD600"}[q.nivel], ms=17 if q.nivel == "alto" else 13, mec="w", zorder=7)
    ax.annotate(q.nombre, (q.geometry.x, q.geometry.y), xytext=(13, -4) if q.geometry.x > c.x else (-8, 13), textcoords="offset points", color="w", fontsize=9, weight="bold", ha="left", bbox=dict(fc="k", alpha=.55, lw=0, pad=2), zorder=8)
ax.plot([], [], "w^", mec="k", ms=10, label="Captación común"); ax.plot([], [], "s", color="gray", ms=9, label="Casa de máquinas"); ax.plot([], [], "X", color="#FF6D00", ms=10, label="Peligro geológico (INGEMMET)")
k = np.cos(np.radians(14.4)); x0, y0 = bb[0] + 250, bb[1] + 250; ax.plot([x0, x0 + 1000 / k], [y0, y0], "w", lw=4); ax.text(x0, y0 + 90, "1 km", color="w", weight="bold")
ax.set_xlim(bb[0], bb[2]); ax.set_ylim(bb[1], bb[3]); ax.set_axis_off(); ax.legend(loc="upper left", fontsize=8.5); ax.set_title("Alternativas C y D: trazos referenciales y peligros geológicos\nImagen: Esri World Imagery", fontsize=11)
fig.tight_layout(); fig.savefig(B / "figuras/fase2_mapa_CD.jpg", dpi=140)
