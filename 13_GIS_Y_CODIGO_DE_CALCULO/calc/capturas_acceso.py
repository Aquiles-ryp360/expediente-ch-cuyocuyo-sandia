"""Verificación visual de la trocha vecinal PU-503 (MTC) en imagen satelital Esri, por tramos, desde Limbani hasta las obras."""
import io
from pathlib import Path
import geopandas as gpd, matplotlib, numpy as np, pandas as pd, requests
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from PIL import Image
from shapely.geometry import Point
B = Path(__file__).resolve().parent.parent; OUT = B / "figuras/satelite"
v = gpd.read_file(B / "datos/ingemmet/restr_via_vecinal.geojson"); v = v[v.RUTA == "PU-503"].to_crs(3857)
o = gpd.read_file(B / "gis/fase3_detalle.geojson"); o = o[(o["rank"] == 1) & (o.margen.isin(["derecha", ""]))].to_crs(3857)
PTS = {"a_obras": (-69.697, -13.934), "b_km5": (-69.708, -13.965), "c_km12": (-69.722, -14.010), "d_km22": (-69.700, -14.060), "e_limbani": (-69.687, -14.120)}
fig, axs = plt.subplots(1, 5, figsize=(26, 5.8))
for ax, (n, (lo, la)) in zip(axs, PTS.items()):
    c = gpd.GeoSeries([Point(lo, la)], crs=4326).to_crs(3857).iloc[0]; m = 1300; bb = (c.x - m, c.y - m, c.x + m, c.y + m)
    for s in (1000, 700, 500):
        r = requests.get("https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export", params=dict(bbox=",".join(map(str, bb)), bboxSR=3857, imageSR=3857, size=f"{s},{s}", format="jpg", f="image"), timeout=90)
        if r.ok and r.headers.get("content-type", "").startswith("image"): break
    ax.imshow(np.asarray(Image.open(io.BytesIO(r.content)).convert("RGB")), extent=(bb[0], bb[2], bb[1], bb[3]))
    v.plot(ax=ax, color="yellow", lw=1.2, ls=(0, (4, 3)), alpha=.9)
    if n == "a_obras": o[o.tipo.isin(["canal", "tuberia"])].plot(ax=ax, color="#FF5252", lw=2); o[o.tipo.isin(["captacion", "casa_maquinas"])].plot(ax=ax, color="w", edgecolor="k", markersize=80)
    ax.set_xlim(bb[0], bb[2]); ax.set_ylim(bb[1], bb[3]); ax.set_axis_off(); ax.set_title(f"{n[2:]}  ({la:.3f}, {lo:.3f})", fontsize=10)
fig.suptitle("Trocha vecinal PU-503 (amarillo, registro MTC vía GEOCATMIN) sobre imagen Esri World Imagery — cada recuadro: 2.6 km de lado", fontsize=12)
fig.tight_layout(); fig.savefig(OUT / "acceso_PU503.jpg", dpi=95); print("ok")
