"""Red vial de OpenStreetMap (Overpass) para el estudio de accesibilidad. Salida: datos/vias/osm_vias.json"""
import json, time
from pathlib import Path
import requests
B = Path(__file__).resolve().parent.parent
Q = '[out:json][timeout:300];(way["highway"~"^(motorway|trunk|primary|secondary|tertiary|unclassified|residential|track|road|service)$"]({s},{w},{n},{e}););out tags geom;'
URLS = ["https://overpass-api.de/api/interpreter", "https://maps.mail.ru/osm/tools/overpass/api/interpreter", "https://overpass.private.coffee/api/interpreter"]
els = {}
for s, n in [(-15.55, -14.9), (-14.9, -14.35), (-14.35, -13.8)]:
    for k in range(6):
        u = URLS[k % len(URLS)]
        try:
            r = requests.post(u, data={"data": Q.format(s=s, w=-70.25, n=n, e=-69.1)}, timeout=320, headers={"User-Agent": "estudio-academico-pch/1.0"}); r.raise_for_status()
            for e in r.json()["elements"]: els[e["id"]] = e
            print(s, n, "ok", u, len(els)); break
        except Exception as ex:
            print(s, n, "falla", u, str(ex)[:80]); time.sleep(15)
json.dump({"elements": list(els.values())}, open(B / "datos/vias/osm_vias.json", "w")); print("total", len(els))
