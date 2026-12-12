import numpy as np, requests, json, time
lats=np.round(np.arange(-14.53,-14.289,0.006),4); lons=np.round(np.arange(-69.575,-69.435,0.004),4)
pts=[(la,lo) for la in lats for lo in lons]
el=[]
for i in range(0,len(pts),100):
    ch=pts[i:i+100]
    for k in range(5):
        r=requests.get("https://api.open-meteo.com/v1/elevation",params=dict(latitude=",".join(str(p[0]) for p in ch),longitude=",".join(str(p[1]) for p in ch)),timeout=30)
        if r.ok: break
        time.sleep(65)
    el+=r.json()["elevation"]; time.sleep(11)
json.dump(dict(lats=lats.tolist(),lons=lons.tolist(),el=el),open("grid.json","w"))
print(len(pts),len(el))
