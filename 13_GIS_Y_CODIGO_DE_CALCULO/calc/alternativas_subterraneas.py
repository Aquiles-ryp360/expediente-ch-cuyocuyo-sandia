"""
ALTERNATIVAS SUBTERRÁNEAS Y OPERACIÓN DE LA TOMA — PCH Inambari–Limbani
=======================================================================
Responde a la pregunta del equipo: ¿conviene llevar el agua por túnel, la tubería forzada por un pique y la casa de
máquinas dentro del cerro (como San Gabán II y III), en vez de canal, tubería a la intemperie y casa exterior?

Compara, con los mismos precios unitarios del presupuesto (Vol. 08) y supuestos declarados:
  1. Conducción: canal en ladera (diseño) / canal 100 % cubierto / túnel a pelo libre / túnel a presión.
  2. Tubería forzada: a la intemperie sobre silletas (diseño) / pique inclinado blindado.
  3. Casa de máquinas: exterior (diseño) / caverna.
y calcula además el caudal ecológico mes a mes, el caudal que queda en el tramo derivado, la nivelación de crecidas
en la casa de máquinas, las ventanas de mantenimiento sin pérdida de energía y el dimensionamiento de las compuertas
de admisión. Verifica las distancias a las áreas protegidas con los polígonos oficiales de GEOCATMIN.

Sólo usa numpy (corre en cualquier Python 3). Entrada: resultados/resultados.json, resultados/hidrologia_inambari.json,
resultados/fase3_detalle.csv, resultados/tab_presupuesto_det.tex, datos/ingemmet/*.geojson, gis/*.geojson.
Salida : resultados/alternativas.json, resultados/valores_alt.tex, resultados/tab_alt_*.tex
"""
import csv
import json
import math
import re
from pathlib import Path

import numpy as np

B = Path(__file__).resolve().parent.parent
RES = B / "resultados"
R = json.load(open(RES / "resultados.json"))
H = json.load(open(RES / "hidrologia_inambari.json"))
g = 9.81
TC = 3.70                      # S/ por US$ (el mismo del Vol. 08)
MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Set", "Oct", "Nov", "Dic"]
DIAS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]

# ------------------------------------------------------------------ presupuesto (S/) leído del Vol. 08
PRES = {}
for ln in open(RES / "tab_presupuesto_det.tex", encoding="utf-8"):
    m = re.match(r"(\d\d\.\d\d) & (.+?) & .+? & ([\d\\,.]+) & ([\d\\,.]+) & ([\d\\,.]+) \\\\", ln)
    if m:
        num = lambda s: float(s.replace("\\,", "").replace(",", ""))
        PRES[m.group(1)] = dict(desc=m.group(2), cant=num(m.group(3)), pu=num(m.group(4)), parcial=num(m.group(5)))
grupo = lambda gg: sum(v["parcial"] for k, v in PRES.items() if k.startswith(gg + "."))
CD_total = sum(v["parcial"] for v in PRES.values())
F_INDIRECTOS = 1.18 * 1.18 * 1.06          # GG 10 % + utilidad 8 %, IGV 18 %, supervisión y estudios 6 % (Vol. 08)

# ------------------------------------------------------------------ datos de diseño
Qd, Qcap, Qc, Hb, Hn, D, Lt = R["Qd"], R["Qcap"], R["Qc"], R["Hb"], R["Hn"], R["D"], R["L_tub"]
Lc, bc, Pe, E_an = R["L_canal"], R["b_c"], R["Pe"], R["E_an"]
precio, tasa, vida = R["precio"], R["tasa"], R["vida"]
fva = (1 - (1 + tasa) ** -vida) / tasa                  # valor actual de 1 US$/año durante la vida útil
det = [r for r in csv.DictReader(open(RES / "fase3_detalle.csv", encoding="utf-8"))
       if r["sitio"] == "Inambari bajo" and r["margen"] == "derecha"][0]
L_tunel = float(det["L_tunel"])                          # recta captación - cámara de carga (análisis fino a 30 m)
ladera70 = float(det["ladera70"])                        # fracción del trazo del canal en laderas de más de 70 %
S_canal, n_canal = 0.001, 0.014
hf_canal = S_canal * Lc

# ------------------------------------------------------------------ SUPUESTOS DE COSTO SUBTERRÁNEO (declarados)
US_TUN_REF, A_TUN_REF = 2500.0, 4.98     # US$/m en sección baúl 2.2 x 2.5 m (supuesto ya usado en fases 2 y 3)
EXP_TUN = 0.75                           # costo por metro ~ área^0.75 (economía de escala en la excavación)
F_ROCA = {"buena": 0.8, "media": 1.0, "mala": 1.6}     # NVE (2015): roca difícil multiplica 3-4 veces la obra en roca
F_PIQUE = 1.5                            # excavación inclinada (Alimak o raise boring) frente a túnel horizontal
US_CAVERNA = {"buena": 90.0, "media": 120.0, "mala": 180.0}   # US$/m3 excavado y sostenido (NVE: 50 US$/m3 sin sostenimiento)
US_PORTAL = 120_000.0                    # cada portal o ventana con su plataforma


def costo_tunel_m(A, roca="media"):
    return US_TUN_REF * (A / A_TUN_REF) ** EXP_TUN * F_ROCA[roca]


def area_baul(Bt):
    """Sección baúl: hastiales de altura Bt/2... aquí paredes de 0.7 Bt y bóveda semicircular."""
    hw = 0.70 * Bt
    return Bt * hw + math.pi * Bt ** 2 / 8, hw


# ================================================================== 1. CONDUCCIÓN
# 1a canal en ladera (diseño): grupo 04 del presupuesto
C_canal = grupo("04") / TC
# 1b canal 100 % cubierto: losa en el 70 % restante (mismos precios del grupo 04)
losa = PRES["04.03"]
vol_losa_extra = losa["cant"] * 70 / 30
C_cubierto = C_canal + (vol_losa_extra * losa["pu"] + vol_losa_extra * 90 * PRES["04.05"]["pu"]
                        + vol_losa_extra / 0.20 * PRES["04.04"]["pu"]) / TC
# 1c túnel a pelo libre (sección mínima constructiva con jumbo de un brazo: 3.2 m de ancho)
n_tun = 0.020                       # solera de concreto + hastiales en shotcrete
Bt = 3.2
A_exc, hw = area_baul(Bt)
A_exc *= 1.10                       # sobreexcavación 10 %
S_t = hf_canal / L_tunel            # misma pérdida que el canal -> pendiente
# tirante normal en la parte rectangular
y = 1.0
for _ in range(200):
    A_ = Bt * y; P_ = Bt + 2 * y
    Qy = A_ / n_tun * (A_ / P_) ** (2 / 3) * S_t ** 0.5
    y *= (Qc / Qy) ** 0.6
v_tun = Qc / (Bt * y)
llenado = y / (hw + Bt / 2)
S_t_min = None                       # pendiente que deja la misma sección con 75 % de llenado (no se usa)
hf_tunel = S_t * L_tunel
C_tunel = {r: (costo_tunel_m(A_exc, r) * L_tunel + 3 * US_PORTAL) for r in F_ROCA}   # 2 portales + 1 ventana
C_tunel_med = C_tunel["media"]
# volumen de excavación y material excedente
V_exc_canal = PRES["04.01"]["cant"]
V_exc_tunel = A_exc * L_tunel
t_tunel_meses = L_tunel / (2 * 3.5 * 26)            # 2 frentes (portal + ventana) a 3.5 m/día, 26 días/mes
# 1d túnel a presión D = 3.0 m + chimenea de equilibrio
D_tp = 3.0
V_tp = Qc / (math.pi * D_tp ** 2 / 4)
f_tp = 0.25 / math.log10(1.5e-3 / (3.7 * D_tp) + 5.74 / (V_tp * D_tp / 1.31e-6) ** 0.9) ** 2
hf_tp = f_tp * L_tunel / D_tp * V_tp ** 2 / (2 * g)
Vt = R["Vt"]
Tw_actual = R["Tw"]
Tw_tp = (L_tunel * V_tp + Lt * Vt) / (g * Hn)
Tm = R.get("Ta_req", 2.35)
# chimenea de Thoma (Pelton: estabilidad de la regulación con Tw grande)
A_th = 1.5 * V_tp ** 2 * L_tunel * (math.pi * D_tp ** 2 / 4) / (2 * g * hf_tp * (Hb - hf_tp))   # Thoma x 1.5
D_ch = math.sqrt(4 * A_th / math.pi)
C_tp = {r: costo_tunel_m(math.pi / 4 * (D_tp + 0.6) ** 2 * 1.1, r) * L_tunel * 1.25 + 3 * US_PORTAL
        + 60 * costo_tunel_m(math.pi / 4 * (D_ch + 0.6) ** 2, r) * F_PIQUE for r in F_ROCA}  # +25 % revestimiento a presión

# energía: cada metro de pérdida vale
kWh_por_m = E_an * 1e3 / Hn                              # kWh/año por metro de salto neto
US_por_m = kWh_por_m * precio / 1e3                      # US$/año

# riesgo de corte del canal en ladera de selva: días de parada al año que igualan la diferencia de inversión
US_dia_lluvias = Pe / 1e3 * 24 * precio                   # US$/día a plena carga (época de lluvias)
OM_canal, OM_tunel = 0.015 * C_canal, 0.005 * C_tunel_med  # limpieza, desbroce, reparación de juntas
dInv_tunel = (C_tunel_med - C_canal) * F_INDIRECTOS
ahorro_om = (OM_canal - OM_tunel) * fva
ahorro_perdida = (hf_canal - hf_tunel) * US_por_m * fva
dias_equilibrio = (dInv_tunel - ahorro_om - ahorro_perdida) / (US_dia_lluvias * fva)
dInv_cubierto = (C_cubierto - C_canal) * F_INDIRECTOS
dias_cubierto = dInv_cubierto / (US_dia_lluvias * fva)
# sensibilidad: canal más caro de lo presupuestado (ladera muy empinada) y túnel en roca buena
SENS = {}
for fc in (1.0, 1.5, 2.0):
    for r in ("buena", "media"):
        di = (C_tunel[r] - fc * C_canal) * F_INDIRECTOS
        SENS[f"canal x{fc:g}, roca {r}"] = dict(dInv=di, dias=di / (US_dia_lluvias * fva))

# ================================================================== 2. TUBERÍA FORZADA
C_tub_ext = (grupo("06") + PRES["08.01"]["parcial"]) / TC
Wt = R["Wtub"]
De = D + 0.9                                   # diámetro de excavación del pique
A_pique = math.pi * De ** 2 / 4 * 1.1
V_relleno = math.pi / 4 * (De ** 2 - (D + 0.05) ** 2) * Lt
C_pique = {r: (costo_tunel_m(A_pique, r) * F_PIQUE * Lt                 # excavación inclinada
               + PRES["08.01"]["parcial"] / TC                         # blindaje de acero (mismo peso, conservador)
               + V_relleno * PRES["04.02"]["pu"] / TC + 150 * Lt       # relleno de concreto + inyecciones de contacto
               + 0.25 * grupo("06") / TC + 2 * US_PORTAL) for r in F_ROCA}
hf_tub = R["dH"] if False else None            # la pérdida no cambia: misma longitud y diámetro
area_franja_tub = Lt * 15 / 1e4                # ha de desbosque (franja de 15 m)

# ================================================================== 3. CASA DE MÁQUINAS
Dg = R.get("Dm", 4.0)
L_cav = 2 * (4.21 + 6.5) + 12                   # 2 grupos + nave de montaje
B_cav, H_cav = 15.0, 27.0
V_cav = L_cav * B_cav * H_cav * 0.92
V_nve = 78 * Hb ** 0.5 * Qd ** 0.7 * 2 ** 0.1   # fórmula de volumen de NVE (referencia noruega compacta)
L_acceso, A_acceso = 320.0, 5.5 * 5.5 + math.pi * 5.5 ** 2 / 8
L_descarga, A_descarga = 150.0, A_exc
L_vent = 120.0
ahorro_edif = (PRES["07.07"]["parcial"] + PRES["07.08"]["parcial"] + PRES["07.09"]["parcial"]
               + 0.5 * PRES["07.03"]["parcial"] + PRES["07.01"]["parcial"]) / TC
C_cav_extra = {r: V_cav * US_CAVERNA[r] + costo_tunel_m(A_acceso, r) * L_acceso + costo_tunel_m(A_descarga, r) * L_descarga
               + 3000 * L_vent + 2 * US_PORTAL + 250_000 - ahorro_edif for r in F_ROCA}   # 250 k: ventilación, bombeo, contra incendio
OM_cav = 40_000.0                                # US$/año extra: ventilación, bombeo de drenaje, iluminación
# crecidas en la descarga: tirante normal en el cauce ancho (Manning)
def tirante(Q, Bc=R["B_rio"], S=0.081, n=0.045):
    q = Q / Bc
    return (q * n / S ** 0.5) ** 0.6
z_Q100 = R["Z_lecho"] + tirante(R["Q100"])
z_Q500 = R["Z_lecho"] + tirante(1380)
z_piso = R["Z_cm"]

# ================================================================== 4. CAUDAL ECOLÓGICO Y TRAMO DERIVADO
esc = H["escenarios"]["medio"]
filas_eco = []
for i, m in enumerate(MESES):
    Qr, Qe = esc["Qmes"][i], esc["Qeco"][i]
    Qt = min(Qcap, max(Qr - Qe, 0))
    filas_eco.append(dict(mes=m, Qrio=Qr, Qeco=Qe, Qcapt=Qt, Qtramo=Qr - Qt, pct=(Qr - Qt) / Qr * 100,
                          vierte=max(Qr - Qe - Qcap, 0)))
meses_sin_perdida_nave = [f["mes"] for f in filas_eco if f["Qcapt"] <= 0.75 * Qcap + 1e-9]
mes_paro = min(filas_eco, key=lambda f: f["Qcapt"])
E_dia_paro = mes_paro["Qcapt"] * 0.85 * Hn * g * 0.85 * 24 / 1e3          # MWh/día aprox. (sin descontar Qcap del grupo)
E_dia_paro = min(Pe / 1e3, g * mes_paro["Qcapt"] * Hn * 0.89 * 0.97 * 0.99 / 1e3) * 24
# compuertas de admisión: 2 vanos, cada uno capaz del 60 % de Qcap a 1.5 m/s
A_comp = 0.6 * Qcap / 1.5
b_comp = 2.0
h_comp = math.ceil(A_comp / b_comp * 10) / 10
# vertedero de caudal ecológico: orificio de fondo regulable dimensionado para el Qeco máximo con 1.0 m de carga
Qeco_max = max(esc["Qeco"]); Qeco_min = min(esc["Qeco"])
A_orif = Qeco_max / (0.62 * math.sqrt(2 * g * 1.0))

# ================================================================== 5. DISTANCIAS A ÁREAS RESTRINGIDAS (GEOCATMIN)
def anillos(geom):
    if geom["type"] == "Polygon":
        return [np.array(r) for r in geom["coordinates"]]
    return [np.array(r) for p in geom["coordinates"] for r in p]


def dist_km(lon, lat, geom):
    kx, ky = 111.32 * math.cos(math.radians(lat)), 110.57
    best = 1e9
    dentro = False
    for ring in anillos(geom):
        x = (ring[:, 0] - lon) * kx; y_ = (ring[:, 1] - lat) * ky
        x0, y0, x1, y1 = x[:-1], y_[:-1], x[1:], y_[1:]
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(-(x0 * dx + y0 * dy) / np.maximum(dx * dx + dy * dy, 1e-12), 0, 1)
        best = min(best, float(np.min(np.hypot(x0 + t * dx, y0 + t * dy))))
        cruza = ((y0 > 0) != (y1 > 0)) & (0 < x0 + (0 - y0) * dx / np.where(dy == 0, 1e-12, dy))
        dentro ^= bool(np.sum(cruza) % 2)
    return 0.0 if dentro else best


ING = B / "datos" / "ingemmet"
def capa(nombre, filtro):
    gj = json.load(open(ING / f"{nombre}.geojson", encoding="utf-8"))
    return [f["geometry"] for f in gj["features"] if filtro(f["properties"])]

bs_parque = capa("restr_area_natural", lambda p: p["NOMBRE"] == "BAHUAJA SONENE")[0]
bs_amort = capa("restr_amortiguamiento", lambda p: p["NOMBRE"] == "BAHUAJA SONENE")[0]
pc_cuyo = capa("restr_paisaje_cultural", lambda p: p["NOMBRE"] == "CUYOCUYO")[0]
cuyo = {f["properties"].get("nombre"): f["geometry"]["coordinates"]
        for f in json.load(open(B / "gis" / "PCH_Cuyocuyo_Sandia.geojson", encoding="utf-8"))["features"]
        if f["geometry"]["type"] == "Point" and "nombre" in f["properties"]}
puntos = {"Captación Inambari": (R["lon_cap"], R["lat_cap"]), "Casa de máquinas Inambari": (R["lon_cm"], R["lat_cm"]),
          "Captación Cuyocuyo (descartada)": tuple(cuyo["Bocatoma"])}
DIST = {k: dict(parque_BS=dist_km(*p, bs_parque), amort_BS=dist_km(*p, bs_amort), paisaje_cuyocuyo=dist_km(*p, pc_cuyo))
        for k, p in puntos.items()}

# esquema todo subterráneo (túnel a presión + pique + caverna) frente al diseño
dInv_todo = (C_tp["media"] - C_canal + C_pique["media"] - C_tub_ext + C_cav_extra["media"]) * F_INDIRECTOS
Inv_total = CD_total / TC * F_INDIRECTOS
gan_E = (hf_canal - hf_tp) * kWh_por_m / 1e3                 # MWh/año por menor pérdida del túnel a presión
gan_VA = (hf_canal - hf_tp) * US_por_m * fva

# ================================================================== SALIDAS
fmt = lambda x, d=2: f"{x:,.{d}f}".replace(",", "\\,")
OUT = dict(
    conduccion=dict(L_canal=Lc, ladera70=ladera70, L_tunel=L_tunel, hf_canal=hf_canal, hf_tunel=hf_tunel, B_tunel=Bt,
                    A_exc_tunel=A_exc, y_tunel=y, v_tunel=v_tun, llenado=llenado, S_tunel=S_t,
                    C_canal=C_canal, C_cubierto=C_cubierto, C_tunel=C_tunel, C_tunel_presion=C_tp,
                    hf_tunel_presion=hf_tp, Tw_actual=Tw_actual, Tw_tunel_presion=Tw_tp, D_chimenea=D_ch,
                    V_exc_canal=V_exc_canal, V_exc_tunel=V_exc_tunel, meses_tunel=t_tunel_meses,
                    US_dia=US_dia_lluvias, dias_equilibrio=dias_equilibrio, dInv_tunel=dInv_tunel, dInv_cubierto=dInv_cubierto, dias_cubierto=dias_cubierto, sensibilidad=SENS,
                    US_por_m=US_por_m, dInv_todo=dInv_todo, Inv_total=Inv_total, gan_E=gan_E, gan_VA=gan_VA),
    tuberia=dict(C_exterior=C_tub_ext, C_pique=C_pique, area_franja_ha=area_franja_tub),
    casa=dict(L=L_cav, B=B_cav, H=H_cav, V=V_cav, V_nve=V_nve, C_extra=C_cav_extra, OM_extra=OM_cav,
              z_Q100=z_Q100, z_Q500=z_Q500, z_piso=z_piso),
    eco=dict(filas=filas_eco, meses_mant_naves=meses_sin_perdida_nave, mes_paro=mes_paro["mes"], E_dia_paro=E_dia_paro,
             A_orif=A_orif, b_comp=b_comp, h_comp=h_comp),
    distancias=DIST, CD_total_US=CD_total / TC, F_indirectos=F_INDIRECTOS,
)
json.dump(OUT, open(RES / "alternativas.json", "w"), ensure_ascii=False, indent=1, default=float)

M = lambda v: v / 1e6
V = {
    "altLtunel": fmt(L_tunel, 0), "altLad": fmt(ladera70 * 100, 0), "altBt": fmt(Bt, 1), "altAexc": fmt(A_exc, 1),
    "altYt": fmt(y, 2), "altVt": fmt(v_tun, 2), "altLlen": fmt(llenado * 100, 0), "altSt": fmt(S_t * 1000, 2),
    "altCcanal": fmt(M(C_canal)), "altCcub": fmt(M(C_cubierto)), "altCtunB": fmt(M(C_tunel["buena"])),
    "altCtunM": fmt(M(C_tunel["media"])), "altCtunR": fmt(M(C_tunel["mala"])), "altCtpM": fmt(M(C_tp["media"])),
    "altHfc": fmt(hf_canal), "altHft": fmt(hf_tunel), "altHftp": fmt(hf_tp), "altTw": fmt(Tw_actual), "altTwtp": fmt(Tw_tp),
    "altDch": fmt(D_ch, 1), "altVexcC": fmt(V_exc_canal, 0), "altVexcT": fmt(V_exc_tunel, 0), "altMesT": fmt(t_tunel_meses, 0),
    "altUSdia": fmt(US_dia_lluvias / 1e3, 1), "altDias": fmt(dias_equilibrio, 0), "altdInv": fmt(M(dInv_tunel)),
    "altdInvCub": fmt(M(dInv_cubierto)), "altDiasCub": fmt(dias_cubierto, 1),
    "altDiasMin": fmt(min(v["dias"] for v in SENS.values()), 0), "altUSm": fmt(US_por_m / 1e3, 1), "altdTodo": fmt(M(dInv_todo), 1), "altInvTot": fmt(M(Inv_total), 1),
    "altdTodoPct": fmt(dInv_todo / Inv_total * 100, 0), "altGanE": fmt(gan_E, 0), "altGanEpct": fmt(gan_E / E_an * 100, 1), "altGanVA": fmt(M(gan_VA)),
    "altCtubE": fmt(M(C_tub_ext)), "altCpiqB": fmt(M(C_pique["buena"])), "altCpiqM": fmt(M(C_pique["media"])),
    "altCpiqR": fmt(M(C_pique["mala"])), "altFranja": fmt(area_franja_tub, 1),
    "altLcav": fmt(L_cav, 0), "altBcav": fmt(B_cav, 0), "altHcav": fmt(H_cav, 0), "altVcav": fmt(V_cav, 0), "altVnve": fmt(V_nve, 0),
    "altCcavB": fmt(M(C_cav_extra["buena"])), "altCcavM": fmt(M(C_cav_extra["media"])), "altCcavR": fmt(M(C_cav_extra["mala"])),
    "altZcien": fmt(z_Q100, 1), "altZqui": fmt(z_Q500, 1), "altZpiso": fmt(z_piso, 1),
    "altMesesNave": ", ".join(meses_sin_perdida_nave), "altMesParo": mes_paro["mes"], "altEparo": fmt(E_dia_paro, 0),
    "altAorif": fmt(A_orif, 2), "altBcomp": fmt(b_comp, 1), "altHcomp": fmt(h_comp, 1),
    "altDistPq": fmt(DIST["Captación Inambari"]["parque_BS"], 1), "altDistAm": fmt(DIST["Captación Inambari"]["amort_BS"], 1),
    "altDistPC": fmt(DIST["Captación Inambari"]["paisaje_cuyocuyo"], 1),
    "altDistCuyPC": fmt(DIST["Captación Cuyocuyo (descartada)"]["paisaje_cuyocuyo"], 1),
}
with open(RES / "valores_alt.tex", "w", encoding="utf-8") as f:
    f.write("% Generado por calc/alternativas_subterraneas.py — no editar a mano\n")
    for k, v in V.items():
        f.write(f"\\newcommand{{\\{k}}}{{{v}}}\n")

with open(RES / "tab_alt_sens.tex", "w", encoding="utf-8") as f:
    for k, v in SENS.items():
        f.write(f"{k.replace('x', '$\\times$', 1)} & {fmt(M(v['dInv']))} & {fmt(v['dias'], 0)} \\\\\n")
with open(RES / "tab_alt_eco.tex", "w", encoding="utf-8") as f:
    for r in filas_eco:
        f.write(f"{r['mes']} & {fmt(r['Qrio'])} & {fmt(r['Qeco'])} & {fmt(r['Qcapt'])} & {fmt(r['vierte'])} & "
                f"{fmt(r['Qtramo'])} & {fmt(r['pct'], 0)} \\\\\n")
with open(RES / "tab_alt_costos.tex", "w", encoding="utf-8") as f:
    filas = [
        ("Canal en ladera, 30 \\% cubierto (diseño)", C_canal, C_canal, C_canal, hf_canal),
        ("Canal 100 \\% cubierto", C_cubierto, C_cubierto, C_cubierto, hf_canal),
        (f"Túnel a pelo libre {Bt:.1f} m", C_tunel["buena"], C_tunel["media"], C_tunel["mala"], hf_tunel),
        (f"Túnel a presión D = {D_tp:.1f} m + chimenea", C_tp["buena"], C_tp["media"], C_tp["mala"], hf_tp),
        ("Tubería a la intemperie (diseño)", C_tub_ext, C_tub_ext, C_tub_ext, None),
        ("Pique inclinado blindado", C_pique["buena"], C_pique["media"], C_pique["mala"], None),
        ("Casa exterior (diseño), costo adicional", 0, 0, 0, None),
        ("Casa en caverna, costo adicional", C_cav_extra["buena"], C_cav_extra["media"], C_cav_extra["mala"], None),
    ]
    for nom, a, b_, c, h in filas:
        hs = fmt(h) if h is not None else "igual"
        f.write(f"{nom} & {fmt(M(a))} & {fmt(M(b_))} & {fmt(M(c))} & {hs} \\\\\n")

if __name__ == "__main__":
    print(f"Canal {M(C_canal):.2f} MUS$ | cubierto {M(C_cubierto):.2f} | túnel {[round(M(v), 2) for v in C_tunel.values()]} "
          f"| túnel presión {[round(M(v), 2) for v in C_tp.values()]}")
    print(f"Túnel B={Bt} A={A_exc:.1f} m2 y={y:.2f} v={v_tun:.2f} llenado={llenado*100:.0f}% S={S_t*1000:.2f}‰  hf={hf_tunel:.2f} m")
    print(f"Túnel presión hf={hf_tp:.2f} m  Tw={Tw_tp:.2f} s (actual {Tw_actual:.2f})  chimenea D={D_ch:.1f} m")
    print(f"dInv túnel (con indirectos) {M(dInv_tunel):.2f} MUS$; ahorro O&M VA {M(ahorro_om):.2f}; ahorro pérdida VA {M(ahorro_perdida):.2f}; "
          f"US$/día {US_dia_lluvias:,.0f}; días/año equilibrio {dias_equilibrio:.1f}")
    print(f"Canal cubierto dInv {M(dInv_cubierto):.2f} MUS$ -> {dias_cubierto:.1f} días/año")
    for k, v in SENS.items(): print("  ", k, round(M(v["dInv"]), 2), round(v["dias"], 1))
    print(f"Tubería ext {M(C_tub_ext):.2f} | pique {[round(M(v), 2) for v in C_pique.values()]}")
    print(f"Caverna {L_cav:.0f}x{B_cav:.0f}x{H_cav:.0f} V={V_cav:.0f} m3 (NVE {V_nve:.0f}) extra {[round(M(v), 2) for v in C_cav_extra.values()]}")
    print(f"Crecidas: Q100 {z_Q100:.1f}  Q500 {z_Q500:.1f}  piso {z_piso:.1f}")
    print("Meses sin pérdida al cerrar una nave:", meses_sin_perdida_nave, "| mes de paro:", mes_paro["mes"], f"{E_dia_paro:.0f} MWh/día")
    print(f"Compuertas admisión 2 x {b_comp} x {h_comp} m; orificio eco {A_orif:.2f} m2")
    for k, d in DIST.items():
        print(k, {a: round(b_, 1) for a, b_ in d.items()})
    for r in filas_eco:
        print(r["mes"], round(r["Qrio"], 2), round(r["Qeco"], 2), round(r["Qcapt"], 2), round(r["Qtramo"], 2), f"{r['pct']:.0f}%")
    print(f"Todo subterráneo +{M(dInv_todo):.1f} MUS$ sobre {M(Inv_total):.1f} ({dInv_todo/Inv_total*100:.0f} %); ganancia {gan_E:.0f} MWh/año ({gan_E/E_an*100:.1f} %), VA {M(gan_VA):.2f} MUS$")
    print("CD total US$", round(CD_total / TC / 1e6, 2), "M")
