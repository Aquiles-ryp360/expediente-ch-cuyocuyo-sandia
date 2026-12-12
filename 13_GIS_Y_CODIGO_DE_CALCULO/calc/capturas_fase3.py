"""Capturas satelitales (Esri World Imagery) de los mejores esquemas del barrido, con trazos y peligros."""
import io
from pathlib import Path
import geopandas as gpd, matplotlib, numpy as np, requests
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from PIL import Image
B = Path(__file__).resolve().parent.parent; OUT = B / "figuras/satelite"; OUT.mkdir(exist_ok=True)
G = gpd.read_file(B / "gis/fase3_detalle.geojson").to_crs(3857); P = gpd.read_file(B / "datos/ingemmet/peligros_region.geojson").to_crs(3857)
for rk, nom in [(1, "inambari_bajo"), (9, "patambuco"), (3, "inambari_alto"), (2, "limbani")]:
    s = G[G["rank"] == rk]; x0, y0, x1, y1 = s.total_bounds; c = ((x0 + x1) / 2, (y0 + y1) / 2); m = max(x1 - x0, y1 - y0) / 2 * 1.25 + 400
    bb = (c[0] - m, c[1] - m, c[0] + m, c[1] + m)
    for n in (1400, 1000, 700):
        r = requests.get("https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export", params=dict(bbox=",".join(map(str, bb)), bboxSR=3857, imageSR=3857, size=f"{n},{n}", format="jpg", f="image"), timeout=90)
        if r.ok and r.headers.get("content-type", "").startswith("image"): break
    fig, ax = plt.subplots(figsize=(9, 9.4)); ax.imshow(np.asarray(Image.open(io.BytesIO(r.content)).convert("RGB")), extent=(bb[0], bb[2], bb[1], bb[3]))
    s[s.tipo == "rio"].plot(ax=ax, color="cyan", lw=1.2, ls="--")
    for mar, col in (("izquierda", "#FFB300"), ("derecha", "#FF5252")):
        t = s[(s.margen == mar)]
        if len(t): t[t.tipo == "canal"].plot(ax=ax, color=col, lw=2); t[t.tipo == "tuberia"].plot(ax=ax, color=col, lw=4); ax.plot([], [], color=col, lw=2, label=f"Conducción margen {mar}")
    s[s.tipo == "captacion"].plot(ax=ax, color="w", marker="^", markersize=150, edgecolor="k", zorder=5); s[s.tipo == "casa_maquinas"].plot(ax=ax, color="w", marker="s", markersize=120, edgecolor="k", zorder=5)
    p = P.cx[bb[0]:bb[2], bb[1]:bb[3]]
    if len(p): p.plot(ax=ax, color="#D50000", marker="X", markersize=90, edgecolor="w", zorder=6); ax.plot([], [], "X", color="#D50000", label="Peligro INGEMMET")
    k = np.cos(np.radians(14)); L = round(m * k / 2, -2); ax.plot([bb[0] + m * .1, bb[0] + m * .1 + L / k], [bb[1] + m * .1] * 2, "w", lw=4); ax.text(bb[0] + m * .1, bb[1] + m * .14, f"{L:.0f} m", color="w", weight="bold")
    ax.set_xlim(bb[0], bb[2]); ax.set_ylim(bb[1], bb[3]); ax.set_axis_off(); ax.legend(loc="upper left", fontsize=8.5)
    ax.set_title(f"Esquema #{rk}: {s.sitio.iloc[0]} — trazos referenciales\nImagen: Esri World Imagery · celeste: cauce DEM", fontsize=10); fig.tight_layout(); fig.savefig(OUT / f"fase3_{rk:02d}_{nom}.jpg", dpi=120); plt.close(fig); print(nom, len(r.content) // 1024, "kB")
