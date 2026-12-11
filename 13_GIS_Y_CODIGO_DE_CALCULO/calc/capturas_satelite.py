"""Capturas satelitales (Esri World Imagery) de los puntos de la fase 1, con el río del DEM y las obras superpuestas."""
import io
from pathlib import Path
import geopandas as gpd, matplotlib, numpy as np, requests
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image
B = Path(__file__).resolve().parent.parent; OUT = B / "figuras" / "satelite"; OUT.mkdir(exist_ok=True)
rio = gpd.read_file(B / "gis/fase1_rio.geojson").to_crs(3857); ob = gpd.read_file(B / "gis/fase1_obras.geojson").to_crs(3857)
COL = dict(A="#4FC3F7", B="#1E88E5", C="#FF5252", D="#FFB300")
U = "https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export"
def cap(nombre, geom, media, titulo, alts):
    c = geom; bb = (c.x - media, c.y - media, c.x + media, c.y + media)
    for n in (1600, 1000, 700, 450):                                  # el servicio falla (500) donde no hay detalle suficiente
        r = requests.get(U, params=dict(bbox=",".join(map(str, bb)), bboxSR=3857, imageSR=3857, size=f"{n},{n}", format="jpg", f="image"), timeout=90)
        if r.ok and r.headers.get("content-type", "").startswith("image"): break
    r.raise_for_status()
    im = np.asarray(Image.open(io.BytesIO(r.content)).convert("RGB"))
    fig, ax = plt.subplots(figsize=(9, 9.4)); ax.imshow(im, extent=(bb[0], bb[2], bb[1], bb[3]))
    rio.plot(ax=ax, color="cyan", lw=1.2, ls="--", alpha=.8)
    for a in alts:
        s = ob[ob.alt == a]
        s[s.tipo == "canal_referencial"].plot(ax=ax, color=COL[a], lw=1.6); s[s.tipo == "tuberia_referencial"].plot(ax=ax, color=COL[a], lw=3)
        s[s.tipo == "captacion"].plot(ax=ax, color=COL[a], marker="^", markersize=110, edgecolor="w", zorder=5); s[s.tipo == "casa_maquinas"].plot(ax=ax, color=COL[a], marker="s", markersize=90, edgecolor="w", zorder=5)
    k = np.cos(np.radians(14.42)); L = round(media * k / 2 / 50) * 50 or 50; x0, y0 = bb[0] + media * .08, bb[1] + media * .08
    ax.plot([x0, x0 + L / k], [y0, y0], color="w", lw=4); ax.text(x0, y0 + media * .03, f"{L:.0f} m", color="w", fontsize=11, weight="bold")
    ax.set_xlim(bb[0], bb[2]); ax.set_ylim(bb[1], bb[3]); ax.set_axis_off(); ax.set_title(titulo + "\nImagen: Esri World Imagery · celeste punteado: cauce según DEM", fontsize=10)
    fig.tight_layout(); fig.savefig(OUT / f"{nombre}.jpg", dpi=130); plt.close(fig); print(nombre, len(r.content) // 1024, "kB")
p = lambda a, t: ob[(ob.alt == a) & (ob.tipo == t)].geometry.iloc[0]
from shapely.geometry import MultiPoint
cap("01_general_AB", MultiPoint([p("A", "captacion"), p("B", "casa_maquinas")]).centroid, 2300, "Alternativas A y B", "AB")
cap("02_general_CD", MultiPoint([p("C", "captacion"), p("D", "casa_maquinas")]).centroid, 4300, "Alternativas C y D", "CD")
cap("03_captacion_A", p("A", "captacion"), 400, "Captación A (3 240 m)", "A")
cap("04_casa_maquinas_A", p("A", "casa_maquinas"), 400, "Casa de máquinas A (2 940 m)", "A")
cap("05_captacion_C", p("C", "captacion"), 500, "Captación C (2 795 m), tras la 2.ª confluencia", "C")
cap("06_casa_maquinas_C", p("C", "casa_maquinas"), 400, "Casa de máquinas C (2 495 m)", "C")
