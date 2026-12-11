"""
ESTUDIO DE ACCESIBILIDAD al sitio Inambari bajo (Limbani). Ruta más corta por la red vial de OpenStreetMap; cruce con la clasificación
oficial MTC (GEOCATMIN: red nacional, departamental y vecinal). Salida: gis/acceso_rutas.geojson, resultados/acceso.json, figuras/acceso_mapa.png
"""
import json, math
from collections import defaultdict
from pathlib import Path
import geopandas as gpd, matplotlib, networkx as nx, numpy as np, pandas as pd
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from shapely.geometry import LineString, Point
B = Path(__file__).resolve().parent.parent
J = json.load(open(B / "datos/vias/osm_vias.json"))["elements"]
D = pd.read_csv(B / "resultados/fase3_detalle.csv"); s = D[(D.sitio == "Inambari bajo") & (D.margen == "derecha")].iloc[0]
DEST = {"casa de máquinas": (s.lon_cm, s.lat_cm), "captación": (s.lon_cap, s.lat_cap)}
ORIG = {"Juliaca": (-70.1333, -15.4994), "Ananea (SET 60 kV)": (-69.534, -14.679), "Limbani": (-69.691, -14.150)}
dist = lambda a, b: math.hypot((a[0] - b[0]) * 107800 * math.cos(math.radians(14)) / math.cos(math.radians(14)), (a[1] - b[1]) * 110640)
G = nx.Graph(); key = lambda p: (round(p["lon"], 6), round(p["lat"], 6))
for e in J:
    t = e.get("tags", {}); pts = [key(p) for p in e.get("geometry", [])]
    for a, b in zip(pts, pts[1:]):
        L = dist(a, b); G.add_edge(a, b, L=L, hw=t.get("highway"), sf=t.get("surface", "?"), nm=t.get("name", t.get("ref", "")), id=e["id"])
# red oficial MTC (GEOCATMIN): se agrega y se enlaza a la red OSM donde se acercan a menos de 150 m
MTC = pd.concat([gpd.read_file(B / f"datos/ingemmet/restr_{n}.geojson").assign(clase=n.replace("via_", "")) for n in ("via_nacional", "via_departamental", "via_vecinal")]).explode(index_parts=False)
MTC = MTC[~MTC.get("SUPERFICIE", pd.Series("", index=MTC.index)).fillna("").str.upper().eq("PROYECTO") & ~MTC.get("SUP_VIA", pd.Series("", index=MTC.index)).fillna("").str.upper().eq("PROYECTO")]
for _, r in MTC.iterrows():
    sup = r.get("SUP_VIA") if isinstance(r.get("SUP_VIA"), str) else (r.get("SUPERFICIE") if isinstance(r.get("SUPERFICIE"), str) else "?")
    pts = [(round(x, 6), round(y, 6)) for x, y in r.geometry.coords]
    for a_, b_ in zip(pts, pts[1:]): G.add_edge(a_, b_, L=dist(a_, b_), hw="MTC " + r.clase, sf=sup, nm=str(r.get("RUTA") or ""), id=-1)
osm = np.array([n for n in G.nodes if any(G[n][m]["id"] != -1 for m in G[n])]); mtc = [n for n in G.nodes if all(G[n][m]["id"] == -1 for m in G[n])]
for n in mtc:
    d2 = ((osm[:, 0] - n[0]) * 107800) ** 2 + ((osm[:, 1] - n[1]) * 110640) ** 2; k = d2.argmin()
    if d2[k] < 150 ** 2: G.add_edge(n, tuple(osm[k]), L=float(np.sqrt(d2[k])), hw="enlace", sf="?", nm="", id=-2)
comp = max(nx.connected_components(G), key=len); H = G.subgraph(comp)
nodos = np.array(list(H.nodes)); near = lambda p: tuple(nodos[np.argmin(((nodos[:, 0] - p[0]) * 107800) ** 2 + ((nodos[:, 1] - p[1]) * 110640) ** 2)])
out, geo = {}, []
for od, po in ORIG.items():
    for dd, pd_ in DEST.items():
        a, b = near(po), near(pd_)
        try: ruta = nx.shortest_path(H, a, b, weight="L")
        except nx.NetworkXNoPath: out[f"{od} -> {dd}"] = "sin ruta"; continue
        tr = defaultdict(float); sf = defaultdict(float); nombres = []
        for u, v in zip(ruta, ruta[1:]):
            e = H[u][v]; tr[e["hw"]] += e["L"] / 1e3; sf[e["sf"]] += e["L"] / 1e3
            if e["nm"] and e["nm"] not in nombres and (e["nm"].startswith(("PE", "PU")) ): nombres.append(e["nm"])
        fin = dist(b, pd_)
        out[f"{od} -> {dd}"] = dict(km=round(sum(tr.values()), 1), por_tipo={k: round(v, 1) for k, v in sorted(tr.items(), key=lambda x: -x[1])}, por_superficie={k: round(v, 1) for k, v in sorted(sf.items(), key=lambda x: -x[1])},
                                   fin_de_via_a_obra_m=round(fin), tramos_nombrados=nombres[:25])
        geo.append(dict(origen=od, destino=dd, km=round(sum(tr.values()), 1), geometry=LineString(ruta)))
json.dump(out, open(B / "resultados/acceso.json", "w"), indent=1, ensure_ascii=False); R = gpd.GeoDataFrame(geo, crs=4326); R.to_file(B / "gis/acceso_rutas.geojson", driver="GeoJSON")
print(json.dumps(out, indent=1, ensure_ascii=False))
# vías OSM cercanas a las obras (radio 3 km): tipo, superficie y nombre
P = gpd.GeoSeries([Point(*v) for v in DEST.values()], crs=4326).to_crs(32719)
loc = [dict(hw=e["tags"].get("highway"), sf=e["tags"].get("surface", "?"), nm=e["tags"].get("name", e["tags"].get("ref", "")), geometry=LineString([(p["lon"], p["lat"]) for p in e["geometry"]])) for e in J if len(e.get("geometry", [])) > 1]
L = gpd.GeoDataFrame(loc, crs=4326).to_crs(32719); L["d"] = L.distance(P.union_all()); c = L[L.d < 3000].copy(); c["km"] = c.length / 1e3
print(c.groupby(["hw", "sf", "nm"]).agg(km=("km", "sum"), d_min=("d", "min")).round(2).sort_values("d_min").to_string())
