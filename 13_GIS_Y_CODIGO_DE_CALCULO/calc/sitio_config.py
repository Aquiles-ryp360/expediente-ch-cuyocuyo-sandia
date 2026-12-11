"""
CONFIGURACIÓN ÚNICA DEL SITIO (fuente de verdad para todos los scripts).
Genera datos/sitio.json, gis/lt_trazo.geojson (línea 138 kV con cotas del DEM) y gis/rio_eje.geojson.
Origen de cada dato: fase 3 (detalle_sitios.py, DEM 30 m), acceso (accesibilidad.py), hidrología (hidrologia_inambari.py).
"""
import json
from pathlib import Path
import geopandas as gpd, numpy as np, pandas as pd
from shapely.geometry import LineString
B = Path(__file__).resolve().parent.parent
D = pd.read_csv(B / "resultados/fase3_detalle.csv"); s = D[(D.sitio == "Inambari bajo") & (D.margen == "derecha") & (D.conduccion == "canal")].iloc[0]
H = json.load(open(B / "resultados/hidrologia_inambari.json")); AC = json.load(open(B / "resultados/acceso.json"))
G = gpd.read_file(B / "gis/fase3_detalle.geojson"); G = G[G["rank"] == 1]
rio = G[G.tipo == "rio"].geometry.iloc[0]; canal = G[(G.tipo == "canal") & (G.margen == "derecha")].geometry.iloc[0]; tub = G[(G.tipo == "tuberia") & (G.margen == "derecha")].geometry.iloc[0]
rg = np.load(B / "datos/dem/region60.npz"); z, T = rg["z"], rg["T"]; zf = lambda lo, la: float(z[int((la - T[5]) / T[4]), int((lo - T[2]) / T[0])])
# línea: ruta vial Ananea -> casa de máquinas, simplificada (tolerancia ~300 m), con cotas del DEM 60 m
R = gpd.read_file(B / "gis/acceso_rutas.geojson"); r = R[(R.origen.str.startswith("Ananea")) & (R.destino == "casa de máquinas")].geometry.iloc[0]
lt = LineString(list(r.coords)[::-1]).simplify(0.0027)                       # desde la central hacia Ananea
lt = LineString([(s.lon_cm + .0012, s.lat_cm + .0004)] + list(lt.coords)[1:])
zz = [zf(x, y) for x, y in lt.coords]
gpd.GeoDataFrame(dict(nombre=["LT 138 kV CH Inambari - SET Ananea (trazo referencial por vía)"], z=[json.dumps([round(v) for v in zz])]), geometry=[lt], crs=4326).to_file(B / "gis/lt_trazo.geojson", driver="GeoJSON")
gpd.GeoDataFrame(dict(nombre=["Río Inambari (talweg DEM 30 m)", "Canal (margen derecha)", "Tubería forzada"]), geometry=[rio, canal, tub], crs=4326).to_file(B / "gis/rio_eje.geojson", driver="GeoJSON")
Lt_utm = gpd.GeoSeries([lt], crs=4326).to_crs(32719).length.iloc[0]
cfg = dict(
    nombre="PCH Inambari–Limbani", nombre_largo="PEQUEÑA CENTRAL HIDROELÉCTRICA INAMBARI–LIMBANI", rio="Inambari", cuenca_mayor="Inambari – Madre de Dios (vertiente del Atlántico)",
    region="Puno", provincias="Sandia (captación y obras en margen derecha) / Carabaya (margen izquierda, Coasa)", distritos="Limbani (Sandia) — el río es límite con Coasa (Carabaya)",
    lat_cap=round(s.lat_cap, 5), lon_cap=round(s.lon_cap, 5), lat_cm=round(s.lat_cm, 5), lon_cm=round(s.lon_cm, 5),
    Z_lecho_cap=float(s.Zc), Z_lecho_cm=float(s.Zm), L_rio=float(s.L_rio), L_canal=float(round(s.L_canal, -1)), L_tub_dem=float(round(s.L_tub, -1)),
    A_km2=H["A_km2"], Q100=H["avenida_adoptada"]["100"], Q500=H["avenida_adoptada"]["500"], P_media_mm=H["P_media_PISCO_mm"], z_media_cuenca=H["z_media"],
    B_rio=25.0, S_rio=round((s.Zc - s.Zm) / s.L_rio, 3), n_rio=0.045,
    V_lin_kV=138.0, L_lt_km=round(Lt_utm / 1e3, 1), SET="SET Ananea 138/60 kV (Electro Puno; barra de 138 kV del enlace San Rafael–Ananea, ITC previsto 2026)",
    Scc_red_MVA=500.0, acceso=dict(desde_Juliaca_km=AC["Juliaca -> casa de máquinas"]["km"], desde_Limbani_km=AC["Limbani -> casa de máquinas"]["km"], trocha_PU503_km=28.0, mejora_US_por_km=100000.0),
    P_max_RER_kW=20000.0, nota="Coordenadas WGS84. Cotas de lecho del DEM GLO-30 (modelo de superficie): validar con topografía.")
json.dump(cfg, open(B / "datos/sitio.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(cfg, indent=1, ensure_ascii=False)); print("vértices LT", len(lt.coords), "cota máx", max(zz), "mín", min(zz))
