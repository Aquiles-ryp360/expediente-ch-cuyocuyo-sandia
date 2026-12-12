"""Descarga el inventario de peligros geológicos (INGEMMET-GEOCATMIN) en la región, por celdas de 0.2°.
El servidor no envía el certificado intermedio (Sectigo OV R36): se usa datos/ingemmet/bundle_ingemmet.pem = certifi + intermedio oficial."""
import json, time
from pathlib import Path
import geopandas as gpd, requests
from shapely.geometry import shape, Point
B = Path(__file__).resolve().parent.parent; CA = str(B / "datos/ingemmet/bundle_ingemmet.pem"); U = "https://geocatmin.ingemmet.gob.pe/arcgis/rest/services/"
CAPAS = {("SERV_PELIGROS_GEOLOGICOS", 0): "inventario", ("SERV_PELIGROS_GEOLOGICOS", 1): "otros", ("SERV_PELIGROS_GEOLOGICOS", 2): "zona_critica", ("SERV_PELIGROS_GEOLOGICOS", 6): "cartografia"}
filas = []
for (srv, l), nom in CAPAS.items():
    for x in [round(-70 + .2 * k, 2) for k in range(7)]:
        for y in [round(-15 + .2 * k, 2) for k in range(10)]:
            p = dict(where="1=1", geometry=f"{x},{y},{x+.2},{y+.2}", geometryType="esriGeometryEnvelope", inSR=4326, outSR=4326, spatialRel="esriSpatialRelIntersects", outFields="*", returnGeometry="true", geometryPrecision=5, f="geojson")
            for k in range(4):
                r = requests.get(f"{U}{srv}/MapServer/{l}/query", params=p, verify=CA, timeout=90)
                if r.ok and r.text.strip().startswith("{"): break
                time.sleep(3 * (k + 1))
            j = r.json(); assert "features" in j, (srv, l, x, y, r.text[:200])
            for f in j["features"]:
                g = shape(f["geometry"]); a = {k: v for k, v in f["properties"].items() if v not in (None, "", " ")}
                tipo = a.get("NOM_PELIGRO") or a.get("TIP_PELIGRO") or a.get("PELIGROS_G") or a.get("PELIGRO_ES") or ""
                filas.append(dict(capa=nom, tipo=str(tipo)[:60], sector=str(a.get("NM_SECTOR") or a.get("PARAJE") or a.get("SECTOR") or "")[:60], nivel=str(a.get("GPELIGRO") or a.get("INDICADORACTIVO") or ""),
                                  actividad=str(a.get("EAM") or ""), codigo=str(a.get("COD_INV") or a.get("CODIGO") or a.get("NUM") or ""), detalle=str(a.get("OTRA_EVISUAL") or a.get("ELEMENTO") or "")[:200], geometry=g.representative_point() if g.geom_type != "Point" else g))
            time.sleep(.2)
d = gpd.GeoDataFrame(filas, crs=4326); d["wkt"] = d.geometry.round(5).to_wkt() if hasattr(d.geometry, "round") else d.geometry.to_wkt(); d = d.drop_duplicates(["capa", "wkt", "tipo"]).drop(columns="wkt")
d.to_file(B / "datos/ingemmet/peligros_region.geojson", driver="GeoJSON"); print(d.capa.value_counts().to_dict(), len(d))
