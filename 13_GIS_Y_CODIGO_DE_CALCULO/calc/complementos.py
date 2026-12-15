"""
COMPLEMENTOS DEL EXPEDIENTE — Vols. 06 a 09, 12 y 13
  06 Planilla de estructuras (línea 138 kV y tubería forzada) + cálculo mecánico de conductor
  07 Metrados
  08 Presupuesto y evaluación económica
  09 Cronograma de obra y curva S de desembolsos
  12 Hoja de cálculo de anexos (Excel)
  13 GIS: KML y GeoJSON de obras, línea y estructuras

Lee resultados/resultados.json (generado por calculos.py). Ejecutar DESPUÉS de calculos.py.
Todos los precios unitarios, trazos y parámetros marcados como SUPUESTO son referenciales
(fines académicos) y deben reemplazarse por cotizaciones, APU y topografía.
"""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pyproj import Transformer, Geod
from scipy.optimize import brentq

BASE = Path(__file__).resolve().parent.parent
RES, FIG, GIS = BASE / "resultados", BASE / "figuras", BASE / "gis"
GIS.mkdir(exist_ok=True)
R = json.load(open(RES / "resultados.json"))
# Vol. 05-D: geometría estructural (anclajes, barraje, muros, casa). Ejecutar calc/estructural.py ANTES de este script.
EST = json.load(open(RES / "estructural.json", encoding="utf-8"))
ME = EST["metrado"]
# Vol. 05-D (obras de conducción): espesores y volúmenes de canal, desarenador y cámara. Ejecutar calc/estructural_conduccion.py ANTES.
EC = json.load(open(RES / "estructural_conduccion.json", encoding="utf-8"))
plt.rcParams.update({"font.family": "serif", "font.size": 9.5, "axes.grid": True, "grid.alpha": 0.3,
                     "axes.spines.top": False, "axes.spines.right": False})
AZ, AZ2, AMB, ROJ, VER, GR = "#0B3D91", "#1E88E5", "#FF8F00", "#C62828", "#2E7D32", "#6b7280"
to_utm = Transformer.from_crs("EPSG:4326", "EPSG:32719", always_xy=True)
to_geo = Transformer.from_crs("EPSG:32719", "EPSG:4326", always_xy=True)
geod = Geod(ellps="WGS84")
V = {}


def put(k, v, d=2):
    V[k] = v if isinstance(v, str) else f"{v:,.{d}f}".replace(",", "\\,")


def num(x, d=2):
    return f"{x:,.{d}f}".replace(",", "\\,")



def tx(t):
    t = t.replace("%", "\\%").replace("mm2", "mm$^2$").replace("kg/cm2", "kg/cm$^2$")
    return {"m2": "m$^2$", "m3": "m$^3$"}.get(t, t)

def tabla(nombre, filas):
    with open(RES / f"tab_{nombre}.tex", "w") as fh:
        fh.write("\n".join(filas) + "\n\\bottomrule\n")


# =====================================================================================
# 06-A  LÍNEA DE TRANSMISIÓN 138 kV: trazo, estructuras y planilla
# =====================================================================================
# SUPUESTO: trazo de gabinete siguiendo el valle desde la casa de máquinas hasta una
# SET Ananea 138/60 kV siguiendo la vía de acceso (calc/sitio_config.py -> gis/lt_trazo.geojson).
# Trazo referencial: paralelo al valle por la margen derecha (ver calc/geo_comun.py)
from geo_comun import vertices_lt, cota_lt, obras_lineas, CFG
vert = vertices_lt()
seg = np.hypot(np.diff(vert[:, 0]), np.diff(vert[:, 1]))
L_lt = seg.sum()
cota_v = cota_lt(np.r_[0, np.cumsum(seg)])


def deflex(i):
    a1 = math.atan2(*(vert[i] - vert[i - 1])[::-1]); a2 = math.atan2(*(vert[i + 1] - vert[i])[::-1])
    return abs(math.degrees((a2 - a1 + math.pi) % (2 * math.pi) - math.pi))


VANO = 350.0                     # vano medio de diseño para 138 kV en sierra (SUPUESTO)
estr = []
prog0 = 0.0
for s_i in range(len(seg)):
    n_v = max(1, round(seg[s_i] / VANO))
    for k in range(n_v):
        t = k / n_v
        p = vert[s_i] + t * (vert[s_i + 1] - vert[s_i])
        prog = prog0 + t * seg[s_i]
        if s_i == 0 and k == 0:
            tipo, ang = "TR", 0.0
        elif k == 0:
            ang = deflex(s_i); tipo = "AA" if ang > 5 else "AL"
        else:
            tipo, ang = "S", 0.0
        estr.append([tipo, prog, p[0], p[1], ang])
    prog0 += seg[s_i]
estr.append(["TR", L_lt, vert[-1][0], vert[-1][1], 0.0])
# anclaje de retención cada ~3 km en tramos rectos
ult = 0
for i, e in enumerate(estr):
    if e[0] != "S":
        ult = e[1]
    elif e[1] - ult > 3000:
        e[0] = "AR"; ult = e[1]
desc = {"TR": "Terminal", "AA": "Ángulo-anclaje", "AL": "Ángulo-suspensión", "AR": "Anclaje-retención", "S": "Suspensión"}
arm = {"TR": "TR-138", "AA": "AA-138", "AL": "AL-138", "AR": "AR-138", "S": "S-138"}
ret = {"TR": 2, "AA": 2, "AL": 1, "AR": 2, "S": 0}
plan = []
for i, (tp, prog, E, N, ang) in enumerate(estr):
    z = float(cota_lt(prog))
    vano = (estr[i + 1][1] - prog) if i + 1 < len(estr) else 0.0
    h = 27 if tp in ("TR", "AA", "AR") else 24     # torres de celosía 138 kV
    lo, la = to_geo.transform(E, N)
    plan.append(dict(N=i + 1, cod=f"E-{i+1:03d}", tipo=tp, desc=desc[tp], arm=arm[tp], prog=prog, vano=vano,
                     E=E, Nn=N, z=z, ang=ang, h=h, ret=ret[tp], lon=lo, lat=la))
plan = pd.DataFrame(plan)
cnt = plan.tipo.value_counts()
put("Lltreal", L_lt / 1000, 2); put("nEstr", len(plan), 0); put("vanoMed", plan.vano[plan.vano > 0].mean(), 0)
for k in ["TR", "AA", "AL", "AR", "S"]:
    put(f"n{k}", int(cnt.get(k, 0)), 0)
put("nRet", int(plan.ret.sum()), 0)
tabla("planilla_lt", [f"{r.cod} & {r.desc} & {r.arm} & {num(r.prog,1)} & {num(r.vano,1)} & {num(r.E,1)} & {num(r.Nn,1)} & "
                      f"{num(r.z,1)} & {r.ang:.1f} & {r.h} & {r.ret} \\\\" for r in plan.itertuples()])

# ---- Cálculo mecánico del conductor AAAC 240 mm2 (ecuación de cambio de estado) ----
# SUPUESTO: características referenciales de catálogo (verificar con fabricante)
A_c, d_c, w_c, Tr, E_c, alfa = 242.5, 20.1e-3, 0.667 * 9.81, 71000.0, 60000.0, 23e-6     # AAAC 240 mm2
EDS = 0.18
p_viento = 0.613 * (70 / 3.6) ** 2 * 1.0  # Pa, viento 70 km/h, Cd=1.0
w_v = p_viento * d_c
hip = [("I -- EDS (sin viento)", 15, 0.0), ("II -- Máx. esfuerzo (viento)", 0, w_v),
       ("III -- Mín. temperatura", -5, 0.0), ("IV -- Flecha máxima", 50, 0.0)]
a = VANO
T1 = EDS * Tr; th1 = 15; wr1 = w_c


def estado(t2, wr2):
    # T2^2 [T2 - T1 + (E A (w1 a)^2)/(24 T1^2) + E A alfa (t2 - t1)] = E A (w2 a)^2 / 24
    EA = E_c * A_c
    K = -T1 + EA * (wr1 * a) ** 2 / (24 * T1 ** 2) + EA * alfa * (t2 - th1)
    M = EA * (wr2 * a) ** 2 / 24
    return brentq(lambda T: T ** 2 * (T + K) - M, 100, Tr * 2)


fil = []
for nom, t2, wv in hip:
    wr2 = math.hypot(w_c, wv)
    T2 = estado(t2, wr2)
    f = wr2 * a ** 2 / (8 * T2)
    fil.append(f"{nom} & {t2} & {wr2:.2f} & {T2/1000:.2f} & {T2/Tr*100:.1f} & {f:.2f} & {Tr/T2:.2f} \\\\")
    if nom.startswith("IV"):
        put("flechaMax", f, 2)
    if nom.startswith("II"):
        put("TmaxCond", T2 / 1000, 2); put("CSmax", Tr / T2, 2)
tabla("cambio_estado", fil)
put("Trot", Tr / 1000, 1); put("EDS", EDS * 100, 0); put("pviento", p_viento, 0); put("vanoRef", a, 0)
put("wcond", w_c, 3)
# ---- Distancia vertical de seguridad: CNE-S 2011, Regla 232.B.1 (Tabla 232-1) + Regla 232.C.1 (NOR-ELEC-04) ----
# Tabla 232-1, columna "conductores de suministro expuestos de 750 V a 23 kV" (valores base, m):
CNE_BASE = {"vias_ferreas": 8.0, "carreteras": 7.0, "caminos": 6.5, "otros_terrenos": 6.5, "agua_no_navegable": 7.0, "peatonal": 5.0}
V_MAX_LT = 145.0                 # kV, máxima tensión de operación del sistema 138 kV (232.C.1.a: >33 kV se usa la máxima)
z_lt_max = float(plan.z.max())   # la altitud más alta de la línea gobierna 232.C.1.b
adic_kv = 0.010 * (V_MAX_LT - 23.0)                                        # 232.C.1.a: 10 mm por kV sobre 23 kV
adic_alt = adic_kv * 0.03 * max(0.0, z_lt_max - 1000.0) / 300.0            # 232.C.1.b: +3 % del adicional por cada 300 m sobre 1000 m
d_cne = {k: v + adic_kv + adic_alt for k, v in CNE_BASE.items()}
# NOTA 1 de la Tabla 232-1a: se usa el mayor entre el cálculo y la tabla (138 kV, válida hasta 3000 m)
T232_1a = {"carreteras": 8.1, "caminos": 8.1, "otros_terrenos": 8.1, "agua_no_navegable": 7.5, "peatonal": 6.6}
for k, v in T232_1a.items():
    d_cne[k] = max(d_cne[k], v)
h_seg = math.ceil(max(d_cne["carreteras"], d_cne["caminos"], d_cne["otros_terrenos"]) * 10) / 10   # el trazo cruza la PU-503
h_min = h_seg + float(V["flechaMax"].replace("\\,", "")) + 1.5
put("hlibre", h_seg, 1); put("hpostemin", h_min, 2)
put("CNEadicKV", adic_kv, 2); put("CNEadicAlt", adic_alt, 2); put("zLTmax", z_lt_max, 0); put("VmaxLT", V_MAX_LT, 0)
put("dCNEcarr", d_cne["carreteras"], 2); put("dCNEterr", d_cne["otros_terrenos"], 2); put("dCNErio", d_cne["agua_no_navegable"], 2)
put("dCNEpeat", d_cne["peatonal"], 2); put("dCNEfer", d_cne["vias_ferreas"], 2)
put("hTorreS", 24, 0); put("hTorreA", 27, 0)
# Distancias a edificaciones: CNE-S Regla 234.C, Tabla 234-1 (750 V a 23 kV: horizontal 2.5 m a paredes; vertical 4.0 m sobre techos)
# más 234.G.1 (10 mm/kV sobre 23 kV, tensión máxima) y 234.G.2 (+3 % por cada 300 m sobre 1000 m)  (NOR-ELEC-05)
put("dCNEedifH", 2.5 + adic_kv + adic_alt, 2); put("dCNEedifV", 4.0 + adic_kv + adic_alt, 2)
FAJA_LT = 20.0                   # CNE-S 2011, Regla 219.B, Tabla 219: 115-145 kV -> 20 m (NOR-ELEC-09)
put("fajaLT", FAJA_LT, 0); put("fajaArea", FAJA_LT * L_lt / 1e4, 1)

# =====================================================================================
# 06-B  TUBERÍA FORZADA: planilla de anclajes y silletas
# =====================================================================================
L, Lh = R["L_tub"], R["Lh_tub"]
Zcc, Zcm = R["Z_cc"], R["Z_cm"]
x_anc = [round(a["s"], 1) for a in EST["anclajes"]]          # bloques del Vol. 05-D (inicio, quiebres y final)
V_blk = {round(a["s"], 1): a["V"] for a in EST["anclajes"]}
p_max = R["tramos"][-1]["p"]
filas_t, tub = [], []
for xa_i, xa in enumerate(x_anc):
    tub.append(("AC", xa_i + 1, xa))
s_pos = []
for j in range(len(x_anc) - 1):
    xs = x_anc[j] + R["sep_sill"]
    while xs < x_anc[j + 1] - 3:
        s_pos.append(xs); xs += R["sep_sill"]
for k, xs in enumerate(s_pos):
    tub.append(("SI", k + 1, xs))
tub = sorted(tub, key=lambda t: t[2])
V_anc_tot = 0
rows_tub = []
for tp, n, x in tub:
    z = Zcc - x / L * (Zcc - Zcm)
    tr = next(t for t in R["tramos"] if t["x0"] <= x <= t["x1"] + 1e-6)
    p = 1000 * 9.81 * (Zcc - z + tr["dHx"] * x / tr["x1"]) / 1e6
    if tp == "AC":
        vol = V_blk[x]
        V_anc_tot += vol
        cod, des = f"AC-{n:02d}", ("Anclaje inicio" if x == 0 else ("Anclaje final" if n == len(x_anc) else "Anclaje intermedio"))
    else:
        vol = 1.2; cod, des = f"SI-{n:03d}", "Silleta"
    rows_tub.append(dict(cod=cod, des=des, x=x, xh=x / L * Lh, z=z, tramo=tr["i"], e=tr["e"], p=p, vol=vol))
tubdf = pd.DataFrame(rows_tub)
put("nAnc", len(x_anc), 0); put("nSil", len(s_pos), 0); put("VancTot", V_anc_tot, 1); put("VsilTot", 1.2 * len(s_pos), 1)
tabla("planilla_tub", [("\\rowcolor{AzulFondo}" if r.cod.startswith("AC") else "") +
                       f"{r.cod} & {r.des} & {r.x:.1f} & {r.xh:.1f} & {r.z:.2f} & {r.tramo} & {r.e} & {r.p:.3f} & {r.vol:.1f} \\\\"
                       for r in tubdf.itertuples()])

# =====================================================================================
# 07  METRADOS
# =====================================================================================
P, Hd, L_b, Lp, y2 = R["P_barr"], R["Hd"], R["B_rio"], R["Lpoza"], R["y2"]
bc, Hc, Lc = R["b_c"], R["H_canal"], R["L_canal"]
Bd, Ld, hd = R["B_d"], R["L_d"], R["h_d"]
Nn_des = int(R.get("N_nave", 2))                 # naves del desarenador
Lt_d = R.get("L_cd", 6.0) + R.get("Lt_out", 2 * 4.7)   # camara de distribucion + transicion de salida adoptadas
M = []  # (código, descripción, unidad, metrado, partida grupo)


def m(cod, des, und, cant, grp):
    M.append(dict(cod=cod, des=des, und=und, cant=cant, grp=grp))


# 01 obras provisionales
m("01.01", "Movilización y desmovilización de equipos", "glb", 1, "01 OBRAS PROVISIONALES Y PRELIMINARES")
m("01.02", "Campamento y almacenes provisionales", "m2", 600, "01 OBRAS PROVISIONALES Y PRELIMINARES")
m("01.03", "Caminos de acceso a obras (afirmado, ancho 4 m)", "km", 3.5, "01 OBRAS PROVISIONALES Y PRELIMINARES")
m("01.06", "Mejoramiento de trocha vecinal PU-503 a afirmado (Limbani - obras)", "km", CFG["acceso"]["trocha_PU503_km"], "01 OBRAS PROVISIONALES Y PRELIMINARES")
m("01.04", "Trazo, nivelación y replanteo", "km", (Lc + L + 400) / 1000, "01 OBRAS PROVISIONALES Y PRELIMINARES")
m("01.05", "Desvío del río y ataguías", "glb", 1, "01 OBRAS PROVISIONALES Y PRELIMINARES")
# 02 bocatoma
c_barr = ME["A_barraje"] * L_b                     # cuerpo y dentellones (Vol. 05-D)
c_poza = ME["e_poza"] * Lp * L_b                    # losa de la poza (Vol. 05-D)
c_muros = 2 * (Lp + 10) * ME["A_muro"]              # dos muros en voladizo (Vol. 05-D)
c_capt = 45.0
exc_b = (L_b + 6) * (Lp + 8) * 1.8
m("02.01", "Excavación en material suelto y roca fracturada (bocatoma)", "m3", exc_b, "02 BOCATOMA")
m("02.02", "Concreto f'c=280 kg/cm2 barraje Creager", "m3", c_barr, "02 BOCATOMA")
m("02.03", "Concreto f'c=280 kg/cm2 poza disipadora", "m3", c_poza, "02 BOCATOMA")
m("02.04", "Concreto f'c=210 kg/cm2 muros de encauzamiento", "m3", c_muros, "02 BOCATOMA")
m("02.05", "Concreto f'c=210 kg/cm2 captación, limpia y escala de peces", "m3", c_capt, "02 BOCATOMA")
m("02.06", "Encofrado y desencofrado", "m2", (c_muros + c_capt) / 0.35 + 2 * L_b * (P + 1), "02 BOCATOMA")
m("02.07", "Acero de refuerzo fy=4200 kg/cm2", "kg", 30 * c_barr + 80 * (c_poza + c_muros + c_capt), "02 BOCATOMA")
m("02.08", "Enrocado de protección aguas abajo", "m3", L_b * 8 * 1.2, "02 BOCATOMA")
# 03 desarenador
ED = EC["desarenador"]
c_des = ED["c"] * (Ld + Lt_d) / Ld          # muros, tabiques y losa del Vol. 05-D, más la cámara de distribución y la transición
m("03.01", "Excavación (desarenador)", "m3", (Bd + 3) * (Ld + Lt_d + 4) * (hd + 1.5), "03 DESARENADOR")
m("03.02", "Concreto f'c=210 kg/cm2 desarenador y transiciones", "m3", c_des, "03 DESARENADOR")
m("03.03", "Encofrado y desencofrado", "m2", 2 * (Nn_des + 1) * (Ld + Lt_d) * ED["H"], "03 DESARENADOR")
m("03.04", "Acero de refuerzo fy=4200 kg/cm2", "kg", ED["kg_m3"] * c_des, "03 DESARENADOR")
# 04 canal
c_canal_ml = EC["canal"]["c_ml"]             # Vol. 05-D: muros y losa por metro
m("04.01", "Excavación en ladera (canal)", "m3", Lc * (bc + 1.4) * (Hc + 0.5) * 1.5, "04 CANAL DE CONDUCCIÓN")
m("04.02", "Concreto f'c=210 kg/cm2 canal", "m3", Lc * c_canal_ml, "04 CANAL DE CONDUCCIÓN")
m("04.03", "Concreto f'c=210 kg/cm2 losa de cubierta (30 % de la longitud)", "m3", 0.30 * Lc * 0.15 * (bc + 0.4), "04 CANAL DE CONDUCCIÓN")
m("04.04", "Encofrado y desencofrado", "m2", Lc * 2 * 2 * Hc, "04 CANAL DE CONDUCCIÓN")
m("04.05", "Acero de refuerzo fy=4200 kg/cm2", "kg", EC["canal"]["kg_m3"] * Lc * c_canal_ml, "04 CANAL DE CONDUCCIÓN")
m("04.06", "Juntas de dilatación con water-stop (cada 6 m)", "m", (Lc / 6) * (2 * Hc + bc), "04 CANAL DE CONDUCCIÓN")
m("04.07", "Alcantarillas y pases de quebrada", "u", 8, "04 CANAL DE CONDUCCIÓN")
# 05 cámara de carga
CC = EC["camara"]
c_cc = CC["c"]                               # Vol. 05-D: muros, losa, aliviadero y canal de demasías
m("05.01", "Excavación (cámara de carga)", "m3", (CC["B"] + 2 * CC["t"] + 3) * (CC["L"] + 3) * (CC["H"] + CC["e"] + 0.5), "05 CÁMARA DE CARGA")
m("05.02", "Concreto f'c=210 kg/cm2 cámara, aliviadero y canal de demasías", "m3", c_cc, "05 CÁMARA DE CARGA")
m("05.03", "Encofrado y desencofrado", "m2", 2 * 2 * (CC["B"] + CC["L"]) * CC["H"], "05 CÁMARA DE CARGA")
m("05.04", "Acero de refuerzo fy=4200 kg/cm2", "kg", CC["kg_m3"] * c_cc, "05 CÁMARA DE CARGA")
# 06 tubería forzada (obra civil)
m("06.01", "Excavación para anclajes y silletas", "m3", 1.3 * (V_anc_tot + 1.2 * len(s_pos)), "06 TUBERÍA FORZADA -- OBRA CIVIL")
m("06.02", "Concreto ciclópeo f'c=175 kg/cm2 + 30 % PG en bloques de anclaje", "m3", V_anc_tot, "06 TUBERÍA FORZADA -- OBRA CIVIL")
m("06.03", "Concreto f'c=210 kg/cm2 en silletas", "m3", 1.2 * len(s_pos), "06 TUBERÍA FORZADA -- OBRA CIVIL")
m("06.04", "Acero de refuerzo fy=4200 kg/cm2", "kg", 25 * V_anc_tot + 70 * 1.2 * len(s_pos), "06 TUBERÍA FORZADA -- OBRA CIVIL")
# 07 casa de máquinas
A_cm = ME["A_casa"]                                  # nave de eje vertical (Vol. 05-D)
c_casa = A_cm * 0.50 + 220
m("07.01", "Excavación (casa de máquinas y canal de descarga)", "m3", A_cm * 3.5 + 40 * 4 * 3, "07 CASA DE MÁQUINAS Y DESCARGA")
m("07.02", "Concreto f'c=280 kg/cm2 bloques de cimentación de los grupos", "m3", ME["V_bloques_unidad"], "07 CASA DE MÁQUINAS Y DESCARGA")
m("07.03", "Concreto f'c=210 kg/cm2 losas, columnas, vigas y muros", "m3", c_casa, "07 CASA DE MÁQUINAS Y DESCARGA")
m("07.04", "Concreto f'c=210 kg/cm2 canal de descarga", "m3", 40 * (2 * 2.0 * 0.25 + 2.6 * 0.25), "07 CASA DE MÁQUINAS Y DESCARGA")
m("07.05", "Encofrado y desencofrado", "m2", c_casa / 0.25, "07 CASA DE MÁQUINAS Y DESCARGA")
m("07.06", "Acero de refuerzo fy=4200 kg/cm2", "kg", 90 * (c_casa + ME["V_bloques_unidad"]), "07 CASA DE MÁQUINAS Y DESCARGA")
m("07.07", "Estructura metálica de techo y vigas carrileras", "kg", 22000, "07 CASA DE MÁQUINAS Y DESCARGA")
m("07.08", "Cobertura termoacústica", "m2", A_cm * 1.10, "07 CASA DE MÁQUINAS Y DESCARGA")
m("07.09", "Arquitectura, acabados e instalaciones sanitarias", "m2", A_cm, "07 CASA DE MÁQUINAS Y DESCARGA")
# 08 equipamiento hidromecánico
m("08.01", "Tubería forzada de acero ASTM A36 (suministro, montaje, pintura)", "kg", R["Wtub"], "08 EQUIPAMIENTO HIDROMECÁNICO")
m("08.02", "Compuertas (limpia, captación, purgas, cámara)", "u", 6, "08 EQUIPAMIENTO HIDROMECÁNICO")
m("08.03", "Rejillas gruesa y fina, con limpiarrejas automático", "glb", 1, "08 EQUIPAMIENTO HIDROMECÁNICO")
m("08.04", f"Puente grúa {ME['grua_t']} t", "u", 1, "08 EQUIPAMIENTO HIDROMECÁNICO")
# 09 electromecánico
m("09.01", "Grupo turbina Pelton -- generador (incl. válvula, regulador y excitación)", "u", 2, "09 EQUIPAMIENTO ELECTROMECÁNICO")
m("09.02", f"Transformador de potencia {R['S_T']:.0f} MVA, 13.8/138 kV", "u", 1, "09 EQUIPAMIENTO ELECTROMECÁNICO")
m("09.03", "Celdas metal-clad 17.5 kV", "u", 5, "09 EQUIPAMIENTO ELECTROMECÁNICO")
m("09.04", "Servicios auxiliares (trafo, grupo electrógeno, baterías, tableros)", "glb", 1, "09 EQUIPAMIENTO ELECTROMECÁNICO")
m("09.05", "SCADA, protecciones, medición y telecomunicaciones", "glb", 1, "09 EQUIPAMIENTO ELECTROMECÁNICO")
m("09.06", "Cables de potencia y control, bandejas", "glb", 1, "09 EQUIPAMIENTO ELECTROMECÁNICO")
m("09.07", "Montaje electromecánico, pruebas y puesta en servicio", "glb", 1, "09 EQUIPAMIENTO ELECTROMECÁNICO")
# 10 patio y línea
m("10.01", "Patio de llaves 138 kV (equipos, estructuras y obras civiles)", "glb", 1, "10 PATIO DE LLAVES Y LÍNEA 138 kV")
m("10.02", "Malla de puesta a tierra (Cu 70 mm2, varillas, soldadura exotérmica)", "m", R["Lcond"] + R["n_rod"] * R["L_rod"], "10 PATIO DE LLAVES Y LÍNEA 138 kV")
m("10.03", "Estructuras de línea 138 kV (suministro e izado)", "u", len(plan), "10 PATIO DE LLAVES Y LÍNEA 138 kV")
m("10.04", "Conductor AAAC 240 mm2 (3 fases, incl. 2 % flecha y desperdicio)", "km", 3 * L_lt / 1000 * 1.02, "10 PATIO DE LLAVES Y LÍNEA 138 kV")
m("10.05", "Cable OPGW", "km", L_lt / 1000 * 1.02, "10 PATIO DE LLAVES Y LÍNEA 138 kV")
m("10.06", "Cadenas de aisladores poliméricos", "u", 3 * len(plan) + 3 * int((plan.tipo != "S").sum()), "10 PATIO DE LLAVES Y LÍNEA 138 kV")
m("10.07", "Cimentaciones de torre (4 patas, concreto)", "u", len(plan), "10 PATIO DE LLAVES Y LÍNEA 138 kV")
m("10.08", "Puesta a tierra de estructuras", "u", len(plan), "10 PATIO DE LLAVES Y LÍNEA 138 kV")
m("10.09", "Celda de llegada en SET de conexión", "glb", 1, "10 PATIO DE LLAVES Y LÍNEA 138 kV")
# 11 ambiental y social
m("11.01", "Plan de manejo ambiental, monitoreo y revegetación", "glb", 1, "11 GESTIÓN AMBIENTAL, SOCIAL Y SEGURIDAD")
m("11.02", "Plan de monitoreo arqueológico", "glb", 1, "11 GESTIÓN AMBIENTAL, SOCIAL Y SEGURIDAD")
m("11.03", "Seguridad y salud en el trabajo", "glb", 1, "11 GESTIÓN AMBIENTAL, SOCIAL Y SEGURIDAD")
met = pd.DataFrame(M)

# =====================================================================================
# 08  PRESUPUESTO  (SUPUESTO: precios unitarios referenciales)
# =====================================================================================
TC = 3.70  # S/ por US$
PU = {"01.01": 650000, "01.02": 380, "01.03": 185000, "01.04": 3500, "01.05": 280000, "01.06": CFG["acceso"]["mejora_US_por_km"] * TC,
      "02.01": 48, "02.02": 760, "02.03": 760, "02.04": 690, "02.05": 690, "02.06": 72, "02.07": 6.8, "02.08": 145,
      "03.01": 42, "03.02": 690, "03.03": 72, "03.04": 6.8,
      "04.01": 55, "04.02": 690, "04.03": 690, "04.04": 72, "04.05": 6.8, "04.06": 95, "04.07": 18000,
      "05.01": 42, "05.02": 690, "05.03": 72, "05.04": 6.8,
      "06.01": 68, "06.02": 520, "06.03": 690, "06.04": 6.8,
      "07.01": 40, "07.02": 760, "07.03": 690, "07.04": 690, "07.05": 72, "07.06": 6.8, "07.07": 14.5, "07.08": 120, "07.09": 450,
      "08.01": 4.0 * TC, "08.02": 95000 * TC / 6 * 6 / 6, "08.03": 160000 * TC, "08.04": 180000 * TC * (ME["grua_t"] / 20) ** 0.6,   # SUPUESTO: precio de 20 t escalado por capacidad^0.6
     
      "09.01": 1450000 * TC * (R["Pe"] / 2 / 3598) ** 0.7, "09.02": 320000 * TC * (R["S_T"] / 8) ** 0.6 * 1.4, "09.03": 48000 * TC, "09.04": 210000 * TC, "09.05": 380000 * TC,
      "09.06": 160000 * TC, "09.07": 420000 * TC,
      "10.01": 950000 * TC, "10.02": 95, "10.03": 26000 * TC, "10.04": 10500 * TC, "10.05": 5200 * TC, "10.06": 520 * TC,
      "10.07": 8500 * TC, "10.08": 900, "10.09": 350000 * TC,
      "11.01": 450000, "11.02": 180000, "11.03": 520000}
met["pu"] = met.cod.map(PU)
met["parcial"] = met.cant * met.pu
CD = met.parcial.sum()
GG, UT = 0.10 * CD, 0.08 * CD
SUB = CD + GG + UT
IGV = 0.18 * SUB
TOT_OBRA = SUB + IGV
SUP = 0.04 * SUB
EXP = 0.02 * SUB
TOT = TOT_OBRA + SUP * 1.18 + EXP * 1.18
grp = met.groupby("grp", sort=False).parcial.sum()
for k, v in [("CD", CD), ("GG", GG), ("UT", UT), ("SUB", SUB), ("IGV", IGV), ("TOTobra", TOT_OBRA), ("SUP", SUP * 1.18),
             ("EXP", EXP * 1.18), ("TOT", TOT)]:
    put(f"pres{k}", v / 1e6, 2)
put("TC", TC, 2); put("presTOTusd", TOT / TC / 1e6, 2)
inv_sin_igv = (SUB + SUP + EXP) / TC
put("invSinIGV", inv_sin_igv / 1e6, 2); put("usdkW", inv_sin_igv / R["Pe"], 0)
tabla("presupuesto_res", [f"{i+1:02d} & {g[3:]} & {num(v,2)} & {v/CD*100:.1f} \\\\" for i, (g, v) in enumerate(grp.items())]
      + ["\\midrule", f" & \\textbf{{COSTO DIRECTO}} & \\textbf{{{num(CD,2)}}} & 100.0 \\\\",
         f" & Gastos generales (10 \\% CD) & {num(GG,2)} & \\\\", f" & Utilidad (8 \\% CD) & {num(UT,2)} & \\\\",
         f" & \\textbf{{SUBTOTAL}} & \\textbf{{{num(SUB,2)}}} & \\\\", f" & IGV (18 \\%) & {num(IGV,2)} & \\\\",
         f" & \\textbf{{VALOR REFERENCIAL DE OBRA}} & \\textbf{{{num(TOT_OBRA,2)}}} & \\\\",
         f" & Supervisión (4 \\% + IGV) & {num(SUP*1.18,2)} & \\\\", f" & Expediente y estudios definitivos (2 \\% + IGV) & {num(EXP*1.18,2)} & \\\\",
         "\\midrule", f"\\rowcolor{{AzulFondo}} & \\textbf{{INVERSIÓN TOTAL}} & \\textbf{{{num(TOT,2)}}} & \\\\"])
filas = []
gprev = None
for r in met.itertuples():
    if r.grp != gprev:
        filas.append(f"\\rowcolor{{AzulFondo}}\\multicolumn{{6}}{{@{{}}l}}{{\\textbf{{{r.grp}}}}} \\\\"); gprev = r.grp
    filas.append(f"{r.cod} & {tx(r.des)} & {tx(r.und)} & {num(r.cant,2)} & {num(r.pu,2)} & {num(r.parcial,2)} \\\\")
tabla("presupuesto_det", filas)
filas = []
gprev = None
for r in met.itertuples():
    if r.grp != gprev:
        filas.append(f"\\rowcolor{{AzulFondo}}\\multicolumn{{4}}{{@{{}}l}}{{\\textbf{{{r.grp}}}}} \\\\"); gprev = r.grp
    filas.append(f"{r.cod} & {tx(r.des)} & {tx(r.und)} & {num(r.cant,2)} \\\\")
tabla("metrados", filas)

# Evaluación económica (sin IGV, US$)
E, p, n, i_r = R["E_an"], R["precio"], int(R["vida"]), R["tasa"]
Ing, OM = E * p, R["om"] * inv_sin_igv
flujo = [-inv_sin_igv * 0.4, -inv_sin_igv * 0.6] + [Ing - OM] * n
anios = np.arange(len(flujo))
VAN = sum(f / (1 + i_r) ** t for t, f in zip(anios, flujo))
TIR = brentq(lambda r: sum(f / (1 + r) ** t for t, f in zip(anios, flujo)), -0.5, 1.0)
crf = i_r * (1 + i_r) ** n / ((1 + i_r) ** n - 1)
LCOE = (inv_sin_igv * crf + OM) / E
B_C = sum((Ing) / (1 + i_r) ** t for t in range(2, n + 2)) / (inv_sin_igv * 0.4 + inv_sin_igv * 0.6 / (1 + i_r) + sum(OM / (1 + i_r) ** t for t in range(2, n + 2)))
acum = np.cumsum(flujo); pr = next(t for t, a_ in enumerate(acum) if a_ >= 0)
put("VANeco", VAN / 1e6, 2); put("TIReco", TIR * 100, 1); put("LCOE", LCOE, 1); put("BC", B_C, 2); put("PRI", pr - 1, 0)
put("IngAnual", Ing / 1e6, 2); put("OManual", OM / 1e6, 2)
sens = []
for lab, fI, fP in [("Base", 1, 1), ("Inversión +20 \\%", 1.2, 1), ("Inversión $-$20 \\%", 0.8, 1), ("Precio $-$20 \\%", 1, 0.8),
                    ("Precio +20 \\%", 1, 1.2), ("Energía $-$15 \\% (hidrología seca)", 1, 0.85)]:
    fl = [-inv_sin_igv * fI * 0.4, -inv_sin_igv * fI * 0.6] + [Ing * fP - OM * fI] * n
    van = sum(f / (1 + i_r) ** t for t, f in enumerate(fl))
    try:
        tir = brentq(lambda r: sum(f / (1 + r) ** t for t, f in enumerate(fl)), -0.5, 1.0) * 100
    except ValueError:
        tir = float("nan")
    sens.append(f"{lab} & {van/1e6:.2f} & {tir:.1f} \\\\")
tabla("sensibilidad", sens)

# =====================================================================================
# 09  CRONOGRAMA
# =====================================================================================
act = [("Estudios definitivos, permisos y financiamiento", 1, 6, "Gestión", None),
       ("Movilización e instalaciones provisionales", 4, 5, "Civil", "01"),
       ("Mejoramiento de vía PU-503 y caminos de acceso", 2, 8, "Civil", "01"),
       ("Desvío del río (época seca)", 6, 8, "Civil", None),
       ("Bocatoma (época seca)", 6, 11, "Civil", "02"),
       ("Desarenador", 7, 12, "Civil", "03"),
       ("Canal de conducción", 7, 17, "Civil", "04"),
       ("Cámara de carga", 12, 16, "Civil", "05"),
       ("Anclajes y silletas de tubería", 9, 14, "Civil", "06"),
       ("Casa de máquinas y descarga", 8, 16, "Civil", "07"),
       ("Fabricación de tubería e hidromecánicos", 7, 13, "Suministro", None),
       ("Fabricación de grupos y equipos eléctricos", 6, 16, "Suministro", None),
       ("Montaje de tubería forzada", 13, 19, "Montaje", "08"),
       ("Montaje electromecánico de grupos", 17, 21, "Montaje", "09"),
       ("Patio de llaves y línea 138 kV", 12, 20, "Montaje", "10"),
       ("Gestión ambiental, social y SST", 4, 24, "Gestión", "11"),
       ("Pruebas, puesta en servicio y operación comercial", 22, 24, "Montaje", None)]
col = {"Gestión": GR, "Civil": AMB, "Suministro": AZ2, "Montaje": AZ}
fig, ax = plt.subplots(figsize=(7.4, 5.0))
for k, (n_, a_, b_, t_, _) in enumerate(act):
    ax.barh(len(act) - k, b_ - a_ + 1, left=a_ - 0.5, color=col[t_], alpha=0.85, height=0.6)
ax.set_yticks(range(len(act), 0, -1), [x[0] for x in act], fontsize=7.5)
ax.set_xticks(range(1, 25)); ax.set_xlim(0.5, 24.5); ax.set_xlabel("Mes de ejecución")
ax.axvspan(0.5, 3.5, color="#9fd3ff", alpha=0.15); ax.axvspan(12.5, 15.5, color="#9fd3ff", alpha=0.15)
ax.axvspan(23.5, 24.5, color="#9fd3ff", alpha=0.15)
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=c, label=l) for l, c in col.items()] + [Patch(color="#9fd3ff", alpha=0.3, label="Época de lluvias (si inicia en enero)")],
          fontsize=7, ncol=3, loc="lower left", frameon=False, bbox_to_anchor=(0, -0.22))
fig.tight_layout(); fig.savefig(FIG / "gantt.pdf"); plt.close(fig)
tabla("cronograma", [f"{k+1} & {n_} & {t_} & {a_} & {b_} & {b_-a_+1} \\\\" for k, (n_, a_, b_, t_, _) in enumerate(act)])
# curva S: costo de cada grupo repartido en su actividad
mes = np.zeros(25)
asig = {a[4]: (a[1], a[2]) for a in act if a[4]}
for g_, v_ in grp.items():
    code = g_[:2]
    a_, b_ = asig.get(code, (4, 22))
    mes[a_:b_ + 1] += v_ / (b_ - a_ + 1)
mes = mes * (TOT_OBRA / CD)
acum = np.cumsum(mes)
fig, ax = plt.subplots(figsize=(7, 3.3))
ax.bar(range(1, 25), mes[1:] / 1e6, color=AZ2, alpha=0.7, label="Desembolso mensual")
ax2 = ax.twinx(); ax2.plot(range(1, 25), acum[1:] / acum[-1] * 100, color=ROJ, lw=2, label="Avance acumulado (%)")
ax2.set_ylim(0, 105); ax2.grid(False); ax2.spines["right"].set_visible(True); ax2.set_ylabel("Acumulado (%)", color=ROJ)
ax.set_xlabel("Mes"); ax.set_ylabel("Millones de S/"); ax.set_xticks(range(1, 25))
fig.tight_layout(); fig.savefig(FIG / "curva_s.pdf"); plt.close(fig)
tabla("desembolsos", [f"{t} & {mes[t]/1e6:.2f} & {acum[t]/1e6:.2f} & {acum[t]/acum[-1]*100:.1f} \\\\" for t in range(1, 25)])

# =====================================================================================
# 13  GIS: KML y GeoJSON
# =====================================================================================
pts = {"Bocatoma": (R["lon_cap"], R["lat_cap"], R["Z_cap"]), "Casa de máquinas": (R["lon_cm"], R["lat_cm"], R["Z_cm"])}
_can, _tub = obras_lineas()                                     # trazos sobre DEM 30 m (detalle_sitios.py)
lo_cc, la_cc = _tub[0]; pts["Cámara de carga"] = (lo_cc, la_cc, R["Z_cc"])
_k = max(1, int(0.03 * len(_can))); lo_d, la_d = _can[_k]; pts["Desarenador"] = (lo_d, la_d, R["Z_cap"] - 0.15)
canal = [tuple(c) for c in _can]
tuberia = [tuple(c) for c in _tub]
linea = [(r.lon, r.lat) for r in plan.itertuples()]


def kml_coords(c, z=None):
    return " ".join(f"{x:.6f},{y:.6f},0" for x, y in c)


k = ['<?xml version="1.0" encoding="UTF-8"?>', '<kml xmlns="http://www.opengis.net/kml/2.2"><Document>',
     "<name>PCH Inambari-Limbani (trazos de prefactibilidad sobre DEM)</name>",
     '<Style id="canal"><LineStyle><color>ffcc6600</color><width>4</width></LineStyle></Style>',
     '<Style id="tub"><LineStyle><color>ff2828c6</color><width>5</width></LineStyle></Style>',
     '<Style id="lt"><LineStyle><color>ff00a5ff</color><width>2</width></LineStyle></Style>',
     "<Folder><name>Obras</name>"]
for nm, (x, y, z) in pts.items():
    k.append(f"<Placemark><name>{nm}</name><description>Cota {z:.1f} m s.n.m.</description><Point><coordinates>{x:.6f},{y:.6f},0</coordinates></Point></Placemark>")
k.append(f"<Placemark><name>Canal de conducción</name><styleUrl>#canal</styleUrl><LineString><coordinates>{kml_coords(canal)}</coordinates></LineString></Placemark>")
k.append(f"<Placemark><name>Tubería forzada</name><styleUrl>#tub</styleUrl><LineString><coordinates>{kml_coords(tuberia)}</coordinates></LineString></Placemark>")
k.append("</Folder><Folder><name>Línea 138 kV</name>")
k.append(f"<Placemark><name>LT 138 kV</name><styleUrl>#lt</styleUrl><LineString><coordinates>{kml_coords(linea)}</coordinates></LineString></Placemark>")
for r in plan.itertuples():
    k.append(f"<Placemark><name>{r.cod}</name><description>{r.desc} - {r.arm} - prog {r.prog:.0f} m</description><Point><coordinates>{r.lon:.6f},{r.lat:.6f},0</coordinates></Point></Placemark>")
k.append("</Folder></Document></kml>")
(GIS / "PCH_Inambari_Limbani.kml").write_text("\n".join(k), encoding="utf-8")
feats = [{"type": "Feature", "properties": {"nombre": nm, "cota": z}, "geometry": {"type": "Point", "coordinates": [x, y]}} for nm, (x, y, z) in pts.items()]
feats += [{"type": "Feature", "properties": {"nombre": "Canal"}, "geometry": {"type": "LineString", "coordinates": canal}},
          {"type": "Feature", "properties": {"nombre": "Tubería forzada"}, "geometry": {"type": "LineString", "coordinates": tuberia}},
          {"type": "Feature", "properties": {"nombre": "LT 138 kV"}, "geometry": {"type": "LineString", "coordinates": linea}}]
feats += [{"type": "Feature", "properties": {"codigo": r.cod, "tipo": r.desc, "armado": r.arm, "progresiva": round(r.prog, 1)},
           "geometry": {"type": "Point", "coordinates": [r.lon, r.lat]}} for r in plan.itertuples()]
json.dump({"type": "FeatureCollection", "features": feats}, open(GIS / "PCH_Inambari_Limbani.geojson", "w"), ensure_ascii=False, indent=1)
# mapa esquemático
fig, ax = plt.subplots(figsize=(6.2, 6.2))
L_ = np.array(linea)
ax.plot(L_[:, 0], L_[:, 1], "-", color=AMB, lw=1.5, label="Línea 138 kV")
ax.plot(L_[:, 0], L_[:, 1], ".", color=AMB, ms=4)
C_ = np.array(canal); ax.plot(C_[:, 0], C_[:, 1], "-", color=AZ, lw=2.5, label="Canal")
T_ = np.array(tuberia); ax.plot(T_[:, 0], T_[:, 1], "-", color=ROJ, lw=3, label="Tubería forzada")
for nm, (x, y, z) in pts.items():
    ax.plot(x, y, "s", color="k", ms=5); ax.annotate(nm, (x, y), xytext=(5, 5), textcoords="offset points", fontsize=7.5)
ax.annotate("Hacia SET Ananea\n138/60 kV", (L_[-1, 0], L_[-1, 1]), xytext=(-110, 5), textcoords="offset points", fontsize=7.5)
ax.set_xlabel("Longitud (°)"); ax.set_ylabel("Latitud (°)"); ax.set_aspect("equal"); ax.legend(fontsize=8, frameon=False, loc="lower right")
ax.set_title("Ubicación esquemática de obras (trazo de gabinete, WGS84)", fontsize=9)
fig.tight_layout(); fig.savefig(FIG / "mapa_obras.pdf"); plt.close(fig)

# =====================================================================================
# 12  EXCEL DE ANEXOS
# =====================================================================================
df_q = pd.read_csv(BASE / "datos" / "caudales_diarios.csv")
with pd.ExcelWriter(RES / "Anexo_Hojas_de_Calculo.xlsx", engine="openpyxl") as xw:
    pd.DataFrame([{"Parámetro": k_, "Valor": v_} for k_, v_ in R.items() if not isinstance(v_, list)]).to_excel(xw, sheet_name="Resultados", index=False)
    pd.DataFrame(R["tramos"]).to_excel(xw, sheet_name="Espesores_tuberia", index=False)
    df_q.to_excel(xw, sheet_name="Caudales_diarios", index=False)
    met.rename(columns={"cod": "Código", "des": "Descripción", "und": "Und", "cant": "Metrado", "pu": "P.U. (S/)", "parcial": "Parcial (S/)", "grp": "Grupo"}).to_excel(xw, sheet_name="Metrados_Presupuesto", index=False)
    plan.drop(columns=["N"]).to_excel(xw, sheet_name="Planilla_LT138kV", index=False)
    tubdf.to_excel(xw, sheet_name="Planilla_Tuberia", index=False)
    pd.DataFrame(act, columns=["Actividad", "Mes inicio", "Mes fin", "Tipo", "Partida"]).to_excel(xw, sheet_name="Cronograma", index=False)
    pd.DataFrame({"Mes": range(1, 25), "Desembolso (S/)": mes[1:], "Acumulado (S/)": acum[1:]}).to_excel(xw, sheet_name="Desembolsos", index=False)

with open(RES / "valores2.tex", "w") as fh:
    fh.write("% Generado por calc/complementos.py\n")
    for k_, v_ in V.items():
        fh.write(f"\\newcommand{{\\{k_}}}{{{v_}}}\n")
print(f"LT {L_lt/1000:.2f} km, {len(plan)} estr; {cnt.to_dict()}; anclajes {V_anc_tot:.0f} m3, silletas {len(s_pos)}")
print(f"CD={CD/1e6:.2f} M S/  TOTAL={TOT/1e6:.2f} M S/ = {TOT/TC/1e6:.2f} MUS$; sin IGV {inv_sin_igv/1e6:.2f} MUS$ -> {inv_sin_igv/R['Pe']:.0f} US$/kW")
print(f"VAN={VAN/1e6:.2f} TIR={TIR*100:.1f}% LCOE={LCOE:.1f} B/C={B_C:.2f}")
print(grp.apply(lambda v: round(v / 1e6, 2)).to_dict())
