"""Capas de restricción de GEOCATMIN (INGEMMET) para la región (-70,-15)-(-68,-13). Salida: datos/ingemmet/restr_<nombre>.geojson"""
import time
from pathlib import Path
import geopandas as gpd, pandas as pd, requests
B = Path(__file__).resolve().parent.parent; CA = str(B / "datos/ingemmet/bundle_ingemmet.pem"); U = "https://geocatmin.ingemmet.gob.pe/arcgis/rest/services/"
CAPAS = {"paisaje_cultural": ("SERV_AREA_RESERVADA", 17), "zonas_arqueologicas": ("SERV_AREA_RESERVADA", 1), "area_natural": ("SERV_AREA_RESERVADA", 10),
         "amortiguamiento": ("SERV_AREA_RESERVADA", 11), "ecosistemas_fragiles": ("SERV_AREA_RESERVADA", 16), "zonas_urbanas": ("SERV_AREA_RESERVADA", 6),
         "riesgo_no_mitigable": ("SERV_AREA_RESERVADA", 12), "otras_restringidas": ("SERV_AREA_RESERVADA", 8), "via_nacional": ("SERV_CARTOGRAFIA_BASE_WGS84", 1), "via_departamental": ("SERV_CARTOGRAFIA_BASE_WGS84", 2), "via_vecinal": ("SERV_CARTOGRAFIA_BASE_WGS84", 3), "centros_poblados": ("SERV_CARTOGRAFIA_BASE_WGS84", 12)}
def get(srv, l, bb):
    p = dict(where="1=1", geometry=",".join(map(str, bb)), geometryType="esriGeometryEnvelope", inSR=4326, outSR=4326, spatialRel="esriSpatialRelIntersects", outFields="*", returnGeometry="true", geometryPrecision=5, f="geojson")
    for k in range(4):
        r = requests.get(f"{U}{srv}/MapServer/{l}/query", params=p, verify=CA, timeout=120)
        if r.ok and r.text.strip().startswith("{"): return r.json()
        time.sleep(3 * (k + 1))
    raise RuntimeError(r.text[:200])
for nom, (srv, l) in [(k, v) for k, v in CAPAS.items() if k in __import__("sys").argv[1:] or len(__import__("sys").argv) == 1]:
    fs = []; paso = .5 if nom.startswith("via") or nom == "centros_poblados" else 1.0
    for x in [-70 + paso * k for k in range(int(2 / paso))]:
        for y in [-15 + paso * k for k in range(int(2 / paso))]:
            j = get(srv, l, (x, y, x + paso, y + paso)); fs += j.get("features", [])
            if "error" in j: print("  error", nom, x, y, str(j["error"])[:120])
            if j.get("exceededTransferLimit") or j.get("properties", {}).get("exceededTransferLimit"): print("  límite excedido", nom, x, y)
    if not fs: print(nom, 0); continue
    g = gpd.GeoDataFrame.from_features(fs, crs=4326); idc = [c for c in g.columns if c.upper() in ("OBJECTID", "FID")]
    g = g.drop_duplicates(idc[0]) if idc else g; g.to_file(B / f"datos/ingemmet/restr_{nom}.geojson", driver="GeoJSON")
    cols = [c for c in g.columns if c != "geometry"][:8]; print(nom, len(g), "|", g[cols].head(3).to_dict("records") if len(g) < 40 else cols)
