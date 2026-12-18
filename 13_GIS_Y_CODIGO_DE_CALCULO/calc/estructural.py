"""
VOL. 05-D — CÁLCULO ESTRUCTURAL (F10): estabilidad y predimensionamiento de las obras civiles.

1. Parámetros sísmicos (RNE E.030): Z, U, S, TP, TL y coeficientes pseudoestáticos.
2. Barraje (azud Creager): volteo, deslizamiento, tercio central, presiones, tubificación (Lane), espesor de la poza.
3. Muros de encauzamiento de la bocatoma (voladizo de C.A.): volteo, deslizamiento, presiones (Rankine y
   Mononobe-Okabe) y acero de la pantalla (E.060).
4. Bloques de anclaje de la tubería forzada: fuerzas (presión con golpe de ariete, peso, fricción, juntas,
   cantidad de movimiento), volumen de concreto, deslizamiento, excentricidad y presión en el terreno.
5. Casa de máquinas (eje vertical): puente grúa, viga carrilera, cortante basal estático (E.030), flotación,
   presión en el terreno, bloque de las unidades (relación de masas y frecuencia natural).

NO HAY ESTUDIO DE MECÁNICA DE SUELOS (RNE E.050): los parámetros geotécnicos del bloque SUPUESTOS GEOTÉCNICOS son
supuestos de gabinete por tipo de material y deben reemplazarse por los del EMS. Todo el volumen es predimensionamiento.

Lee : resultados/resultados.json, resultados/turbina.json, resultados/valores4.tex (masas del generador)
Sale: resultados/valores8.tex (macros \\E...), resultados/tab_e_*.tex, resultados/estructural.json
Solo usa la biblioteca estándar de Python.
"""
import json
import math
import re
from pathlib import Path

B = Path(__file__).resolve().parent.parent
RES = B / "resultados"
R = json.load(open(RES / "resultados.json", encoding="utf-8"))
T = json.load(open(RES / "turbina.json", encoding="utf-8"))
G4 = {k: float(v.replace("\\,", "")) for k, v in
      re.findall(r"\\newcommand\{\\(G\w+)\}\{([\d.,\\]+)\}", (RES / "valores4.tex").read_text(encoding="utf-8"))}

g, gw = 9.81, 9.81                      # m/s², kN/m³ (agua)
V, OUT = {}, {}


def put(k, v, d=2):
    V[k] = v if isinstance(v, str) else f"{v:,.{d}f}".replace(",", "\\,")


def tabla(n, filas):
    (RES / f"tab_e_{n}.tex").write_text("\n".join(filas) + "\n\\bottomrule\n", encoding="utf-8")


def miles(x, d=0):
    return f"{x:,.{d}f}".replace(",", "\\,")



# ================================ SUPUESTOS GEOTÉCNICOS (sin EMS) ================================
GEO = dict(
    bocatoma=dict(mat="Aluvión grueso: grava con bolones, densa", gam=21.0, phi=35, mu=0.55, qadm=300.0, lane=3.0),
    relleno=dict(mat="Relleno granular compactado (material de río seleccionado)", gam=19.0, phi=32, c=0.0),
    ladera=dict(mat="Coluvial denso sobre roca fracturada (ladera de la tubería)", gam=20.0, phi=34, mu=0.50, qadm=300.0),
    casa=dict(mat="Terraza aluvial densa (grava arenosa)", gam=20.0, phi=34, mu=0.55, qadm=250.0, Vs=300.0, nu=0.30),
)
SED = dict(gam_sum=11.0, phi=30)                 # sedimento sumergido aguas arriba del barraje
GC_SIMPLE, GC_ARM = 23.5, 24.0                   # kN/m³ concreto simple / armado
FC, FY = 28.0, 420.0                             # MPa, concreto en contacto con agua / acero ASTM A615 G60
AC_MAX = 0.50                                    # E.060 Tabla 4.2: baja permeabilidad en exposición al agua -> a/mc <= 0.50 y f'c >= 28 MPa
REC = 0.075                                      # m; E.060 art. 7.7.1(a): concreto contra el suelo >= 70 mm
put("Efc", FC, 0); put("Eacmax", AC_MAX, 2); put("Erec", REC * 1000, 0)
GS_ACERO = 77.0                                  # kN/m³

# ================================ 1. PARÁMETROS SÍSMICOS (E.030) ================================
# Limbani (Sandia, Puno): zona 2 en el Anexo de zonificación de la E.030-2018 (ver requisito NOR-CIV-01).
Z, U = 0.25, 1.5                                 # zona 2; categoría A2 (instalaciones de generación de electricidad)
S, TP, TL = 1.20, 0.60, 2.00                     # perfil S2 (supuesto, sin EMS), zona 2
kh_rig = Z * U * S / 2                           # estructuras rígidas cimentadas (barraje, anclajes, subestructura)
kh_muro = 0.5 * Z * S                            # muros que admiten desplazamiento (Mononobe-Okabe)
put("EZ", Z); put("EU", U, 1); put("ES", S); put("ETP", TP); put("ETL", TL)
put("Ekhrig", kh_rig, 3); put("Ekhmuro", kh_muro, 3)
tabla("sismo", [
    f"Factor de zona $Z$ (zona 2, Limbani) & {Z:.2f} & E.030, Anexo de zonificación \\\\",
    f"Factor de uso $U$ (categoría A2) & {U:.1f} & E.030, Tabla de categorías \\\\",
    f"Factor de suelo $S$ (perfil S2, supuesto) & {S:.2f} & E.030, Tabla de factor de suelo \\\\",
    f"Períodos $T_P$ / $T_L$ (s) & {TP:.2f} / {TL:.2f} & E.030, Tabla de períodos \\\\",
    f"$k_h$ estructuras rígidas $=ZUS/2$ & {kh_rig:.3f} & Criterio adoptado (art.~7.3: estructuras hidráulicas) \\\\",
    f"$k_h$ muros (Mononobe-Okabe) $=0.5\\,ZS$ & {kh_muro:.3f} & Criterio adoptado (muros con desplazamiento) \\\\",
])

# ================================ 2. BARRAJE ================================
P, Hd, y1, y2, Lpoza = R["P_barr"], R["Hd"], R["y1"], R["y2"], R["Lpoza"]
Bb = R["B_rio"]; q_u = R["Q100"] / Bb
Gb = GEO["bocatoma"]
Ka_s = math.tan(math.radians(45 - SED["phi"] / 2)) ** 2
Kp = math.tan(math.radians(45 + Gb["phi"] / 2)) ** 2
g_sum = Gb["gam"] - gw                           # peso sumergido del aluvión


def barraje(b, d1, d2, d_f, c_cr):
    """Estabilidad por metro de ancho del cuerpo (sección trapecial, paramento aguas arriba vertical).
    Origen en el talón aguas arriba de la base; momentos respecto del pie (x = b). La poza va separada por junta."""
    H = P + d_f                                   # altura del cuerpo sobre su base (empotrado d_f bajo el lecho)
    Lw = 2 * d1 + 2 * d2 + (b + Lpoza) / 3        # recorrido ponderado de Lane
    W = GC_SIMPLE * (c_cr + b) / 2 * H
    xW = (c_cr ** 2 + c_cr * b + b ** 2) / (3 * (c_cr + b))
    yW = H / 3 * (2 * c_cr + b) / (c_cr + b)
    Ppas = 0.5 * (Kp / 2) * g_sum * (d_f + d2) ** 2   # 50 % del empuje pasivo sobre el dentellón aguas abajo
    casos = {}
    for caso in ("normal", "avenida", "sismo"):
        Fh = [(Ka_s * SED["gam_sum"] * P ** 2 / 2, d_f + P / 3)]   # (fuerza hacia aguas abajo, altura sobre la base)
        Fv, xv = [W], [xW]
        if caso in ("normal", "sismo"):
            h_up, h_dn = H, d_f                   # agua en la cresta; nivel freático en el lecho aguas abajo
            Fh += [(gw * H ** 2 / 2, H / 3)]
            if caso == "sismo":
                Fh += [(7 / 12 * kh_rig * gw * H ** 2, 0.4 * H), (kh_rig * W, yW)]   # Westergaard + inercia
        else:                                     # avenida Q100 (hidrostática simplificada)
            h_t = d_f + y1                        # nivel aguas abajo sobre la base: tirante y1 al pie
            p1, p2 = gw * Hd, gw * (H + Hd)
            Fh += [((p1 + p2) / 2 * H, H / 3 * (2 * p1 + p2) / (p1 + p2))]
            Fdn = gw * (h_t * H - H ** 2 / 2)     # agua de aguas abajo sobre el paramento inclinado (resiste)
            Fh += [(-Fdn, (h_t * H ** 2 / 2 - H ** 3 / 3) / (h_t * H - H ** 2 / 2))]
            s_cr = H + 2 / 3 * Hd                 # superficie libre: 2/3 Hd sobre la cresta, h_t en el pie
            Fv += [gw * c_cr * 2 / 3 * Hd, gw * (b - c_cr) * ((s_cr + h_t) / 2 - H / 2)]
            xv += [c_cr / 2, c_cr + (b - c_cr) * 0.5]
            h_up, h_dn = H + Hd, h_t
        dH = h_up - h_dn
        u_heel = h_dn + dH * (1 - 2 * d1 / Lw)
        u_toe = h_dn + dH * (1 - (2 * d1 + b / 3) / Lw)
        Usub = gw * b * (u_heel + u_toe) / 2
        xU = b / 3 * (u_heel + 2 * u_toe) / (u_heel + u_toe)
        N = sum(Fv) - Usub
        Mr = sum(f * (b - x) for f, x in zip(Fv, xv))
        Mv = sum(f * y for f, y in Fh) + Usub * (b - xU)
        FH = sum(f for f, _ in Fh)
        FSV = Mr / Mv
        FSD = (Gb["mu"] * N + Ppas) / FH
        xR = (Mr - Mv) / N if N > 0 else -1
        e = b / 2 - xR
        if N <= 0 or xR <= 0:
            sig = [9e9, -9e9]
        elif abs(e) <= b / 6:
            sig = [N / b * (1 + 6 * e / b), N / b * (1 - 6 * e / b)]
        else:                                     # sin tracción: distribución triangular
            sig = [2 * N / (3 * min(xR, b - xR)), 0.0]
        casos[caso] = dict(FSV=FSV, FSD=FSD, FSD0=Gb["mu"] * N / FH, e=e, b6=b / 6, smax=max(sig), smin=min(sig), N=N, FH=FH, U=Usub, dH=dH)
    return H, Lw, W, Ppas, casos


# FSV, FSD, factor de q_adm, excentricidad máxima (fracción de b)
CRIT_B = dict(normal=(1.5, 1.5, 1.0, 1 / 6), avenida=(1.2, 1.3, 4 / 3, 1 / 4), sismo=(1.1, 1.1, 4 / 3, 1 / 4))
dH_max = max(P, P + Hd - y1)
sol = None
for d_f in (1.0, 1.5, 2.0, 2.5, 3.0):
    for b10 in range(30, 201, 5):
        b = b10 / 10
        for kc in (0.2, 0.4, 0.6):                # ancho equivalente de la cresta Creager (fracción de la base)
            c_ = round(max(1.0, kc * b) * 2) / 2
            for d in [x / 10 for x in range(10, 41, 5)]:
                if 2 * d + 2 * d + (b + Lpoza) / 3 < Gb["lane"] * dH_max:
                    continue
                H, Lw, W, Ppas, cs = barraje(b, d, d, d_f, c_)
                if all(cs[c]["FSV"] >= CRIT_B[c][0] and cs[c]["FSD"] >= CRIT_B[c][1] and cs[c]["smax"] <= Gb["qadm"] * CRIT_B[c][2]
                       and abs(cs[c]["e"]) <= CRIT_B[c][3] * b for c in cs):
                    sol = (b, d, d, d_f, c_)
                    break
            if sol:
                break
        if sol:
            break
    if sol:
        break
assert sol, "No se encontró una sección de barraje que cumpla: revisar supuestos"
b, d1, d2, d_f, c_cr = sol
H, Lw, Wb, Ppas, cs = barraje(b, d1, d2, d_f, c_cr)
# espesor de la poza disipadora (Bligh/Khosla): subpresión residual al inicio de la poza, FS 4/3
h_res = cs["avenida"]["dH"] * (1 - (2 * d1 + b / 3) / Lw)              # carga de subpresión sobre el tirante y1
h_res_n = cs["normal"]["dH"] * (1 - (2 * d1 + b / 3) / Lw)             # caso normal: poza sin agua
SG = GC_SIMPLE / gw
e_poza = max(0.60, 4 / 3 * max(h_res, h_res_n) / (SG - 1))   # h' medido sobre el nivel de aguas abajo (Bligh)
e_poza = math.ceil(e_poza * 10) / 10
put("Ebbase", b); put("Ecres", c_cr); put("Edf", d_f); put("EHcuerpo", H); put("Edu", d1); put("Edd", d2)
put("ELw", Lw); put("ELane", Gb["lane"], 1); put("EdHmax", dH_max); put("ELwreq", Gb["lane"] * dH_max)
put("Eepoza", e_poza); put("EPpas", Ppas, 1); put("EKp", Kp, 2); put("EWbarr", Wb, 1); put("EKas", Ka_s, 3); put("Eqadmb", Gb["qadm"], 0); put("Emub", Gb["mu"])
NOMC = dict(normal="Normal (agua en cresta, sedimento)", avenida="Avenida $Q_{100}$", sismo="Normal + sismo")
filas = []
for c, v in cs.items():
    fsv, fsd, fq, _ = CRIT_B[c]
    filas.append(f"{NOMC[c]} & {v['N']:.1f} & {v['FH']:.1f} & {v['U']:.1f} & {v['FSV']:.2f} ($\\geq${fsv}) & {v['FSD']:.2f} ({v['FSD0']:.2f}) ($\\geq${fsd}) & "
                 f"{abs(v['e']):.2f} / {CRIT_B[c][3]*b:.2f} & {v['smax']:.0f} / {Gb['qadm']*fq:.0f} \\\\")
    put("EbFSV" + c, v["FSV"]); put("EbFSD" + c, v["FSD"]); put("Ebsmax" + c, v["smax"], 0)
    put("Ebe" + c, abs(v["e"])); put("Ebelim" + c, CRIT_B[c][3] * b)
tabla("barraje", filas)
OUT["barraje"] = dict(b=b, c=c_cr, H=H, d1=d1, d2=d2, Lw=Lw, e_poza=e_poza, casos=cs)

# ================================ 3. MUROS DE ENCAUZAMIENTO ================================
BLm = 1.0                                         # borde libre sobre la avenida (m)
Df_m = 1.5                                        # profundidad de cimentación bajo el lecho (m)
Hm = P + Hd + BLm + Df_m                          # altura total de la pantalla + zapata
Gr = GEO["relleno"]; phi = math.radians(Gr["phi"])
Ka = math.tan(math.pi / 4 - phi / 2) ** 2
th = math.atan(kh_muro)                           # Mononobe-Okabe, kv = 0, paramento vertical, relleno horizontal
Kae = math.cos(phi - th) ** 2 / (math.cos(th) * (1 + math.sqrt(math.sin(phi) * math.sin(phi - th) / math.cos(th))) ** 2)
t_cor, t_base = 0.30, max(0.40, round(0.10 * Hm + 0.05, 1))      # pantalla de espesor variable
hz = max(0.60, round(0.10 * Hm, 1))               # espesor de zapata


def muro(Bz, punta):
    talon = Bz - punta - t_base
    hp = Hm - hz
    Ws = [(GC_ARM * t_cor * hp, punta + t_base - t_cor / 2),
          (GC_ARM * (t_base - t_cor) * hp / 2, punta + (t_base - t_cor) * 2 / 3),
          (GC_ARM * Bz * hz, Bz / 2),
          (Gr["gam"] * talon * hp, Bz - talon / 2)]
    W = sum(w for w, _ in Ws); Mr = sum(w * x for w, x in Ws)        # momentos respecto de la punta (x = 0)
    res = {}
    for caso in ("estatico", "sismo", "desembalse"):
        Ea = 0.5 * Ka * Gr["gam"] * Hm ** 2; ME = Ea * Hm / 3
        if caso == "sismo":
            dE = 0.5 * (Kae - Ka) * Gr["gam"] * Hm ** 2
            Ea += dE + kh_muro * sum(w for w, _ in Ws[:3]); ME += dE * 0.6 * Hm + kh_muro * sum(w for w, _ in Ws[:3]) * Hm * 0.4
        Wd, Mrd = W, Mr
        if caso == "desembalse":                   # agua dentro del relleno a media altura, río seco
            hwl = Hm / 2
            Ew = gw * hwl ** 2 / 2
            Ea = 0.5 * Ka * Gr["gam"] * (Hm - hwl) ** 2 + Ka * Gr["gam"] * (Hm - hwl) * hwl + 0.5 * Ka * (Gr["gam"] - gw) * hwl ** 2 + Ew
            ME = Ea * Hm / 3 * 0.92
            Us = gw * hwl * Bz / 2; Wd = W - Us; Mrd = Mr - Us * Bz / 3 * 2
        FSV = Mrd / ME
        FSD = math.tan(math.radians(GEO["bocatoma"]["phi"]) * 2 / 3) * Wd / Ea
        xR = (Mrd - ME) / Wd; e = Bz / 2 - xR
        smax = Wd / Bz * (1 + 6 * e / Bz) if e <= Bz / 6 else 2 * Wd / (3 * xR)
        res[caso] = dict(FSV=FSV, FSD=FSD, e=e, smax=smax, Ea=Ea)
    return res


CRIT_M = dict(estatico=(2.0, 1.5, 1.0), sismo=(1.5, 1.25, 4 / 3), desembalse=(1.5, 1.25, 4 / 3))
solm = None
for Bz10 in range(20, 120, 2):
    Bz = Bz10 / 10
    punta = round(Bz / 3, 1)
    r_ = muro(Bz, punta)
    if all(r_[c]["FSV"] >= CRIT_M[c][0] and r_[c]["FSD"] >= CRIT_M[c][1] and r_[c]["smax"] <= GEO["bocatoma"]["qadm"] * CRIT_M[c][2]
           for c in r_):
        solm = (Bz, punta, r_)
        break
assert solm, "Muro sin solución"
Bz, punta, rm = solm
# acero de la pantalla en su base (E.060: U = 1.7 empuje de tierra; con sismo U = 1.25 E_est + 1.0 dE; flexión phi = 0.9)
hp = Hm - hz
Ea_s = 0.5 * Ka * Gr["gam"] * hp ** 2
dE_s = 0.5 * (Kae - Ka) * Gr["gam"] * hp ** 2
Mu = max(1.7 * Ea_s * hp / 3, 1.25 * Ea_s * hp / 3 + 1.0 * dE_s * 0.6 * hp)
while True:
    d_ef = t_base - REC - 0.0127
    a = 0.0
    for _ in range(10):
        As = Mu * 1e3 / (0.9 * FY * 1e6 * (d_ef - a / 2)) * 1e4    # cm²/m
        a = As * 1e-4 * FY / (0.85 * FC * 1.0)
    As_min = 0.0018 * 100 * t_base * 100
    As_d = max(As, As_min)
    if 5.10 / As_d * 100 >= 12.5:
        break
    t_base = round(t_base + 0.1, 1)
s_1 = math.floor(5.10 / As_d * 100 / 2.5) * 2.5            # Ø 1" (5.10 cm²)
rm = muro(Bz, punta)                                        # estabilidad con el espesor final de la pantalla
put("EHm", Hm); put("EBLm", BLm, 1); put("EDfm", Df_m, 1); put("EKa", Ka, 3); put("EKae", Kae, 3)
put("Etcor", t_cor); put("Etbase", t_base); put("Ehz", hz); put("EBz", Bz, 1); put("Epunta", punta, 1)
put("EMu", Mu, 1); put("EAs", As_d, 1); put("EAsmin", As_min, 1); put("Esuno", s_1, 1); put("Ephir", Gr["phi"], 0)
NOMM = dict(estatico="Estático (empuje activo)", sismo="Sismo (Mononobe-Okabe)", desembalse="Desembalse rápido")
tabla("muro", [f"{NOMM[c]} & {v['Ea']:.1f} & {v['FSV']:.2f} ($\\geq${CRIT_M[c][0]}) & {v['FSD']:.2f} ($\\geq${CRIT_M[c][1]}) & "
               f"{v['smax']:.0f} / {GEO['bocatoma']['qadm']*CRIT_M[c][2]:.0f} \\\\" for c, v in rm.items()])
for c, v in rm.items():
    put("EmFSV" + c, v["FSV"]); put("EmFSD" + c, v["FSD"])
OUT["muro"] = dict(H=Hm, Bz=Bz, punta=punta, t_base=t_base, hz=hz, As=As_d, casos=rm)

# ================================ 4. BLOQUES DE ANCLAJE ================================
D = R["D"]; A = math.pi * D ** 2 / 4; Qd = R["Qd"]; Vt = Qd / A
L_tub, Lh = R["L_tub"], R["Lh_tub"]
alfa = math.acos(Lh / L_tub)                      # perfil recto cámara de carga - casa de máquinas
Zcc, Zcm, dHg = R["Z_cc"], R["Z_cm"], R["dH"]
h_sum = R["h_sum"]
tr = R["tramos"]


def esp(s):                                       # espesor (m) en la abscisa s (m) de la tubería
    for t in tr:
        if t["x0"] <= s <= t["x1"] + 1e-6:
            return t["e"] / 1000
    return tr[-1]["e"] / 1000


def p_en(s):                                      # presión (kPa) estática + golpe de ariete lineal
    Hs = (Zcc - Zcm) * s / L_tub + h_sum
    return gw * (Hs + dHg * s / L_tub)


mu_ap, f_junta = 0.25, 15.0                       # fricción en apoyos (placa deslizante), junta de dilatación (kN/m de perímetro)
w_agua = gw * A


def w_tubo(s):
    return GS_ACERO * math.pi * D * esp(s) * 1.10    # kN/m (+10 % anillos)


n_anc = 4
s_anc = [L_tub * i / (n_anc - 1) for i in range(n_anc)]   # A1 arriba ... A4 abajo
u_slope = (math.cos(alfa), -math.sin(alfa)); u_hor = (1.0, 0.0)
GL = GEO["ladera"]
anc = []
for i, s in enumerate(s_anc):
    p = p_en(s)
    Fx = Fy = 0.0
    # cambio de dirección (codos en A1 y A4)
    if i == 0:
        uin, uout = u_hor, u_slope
    elif i == n_anc - 1:
        uin, uout = u_slope, u_hor
    else:
        uin = uout = u_slope
    k = p * A + 1000 * Qd * Vt / 1000                  # presión + cantidad de movimiento (kN)
    Fx += k * (uin[0] - uout[0]); Fy += k * (uin[1] - uout[1])
    # tramo aguas arriba (entre la junta anterior y el anclaje): peso axial + fricción en apoyos + junta
    if i > 0:
        Lu = s - s_anc[i - 1]
        wl = w_tubo(s - Lu / 2) + w_agua
        # el peso del agua a lo largo del eje lo equilibra la presión (va a los codos); al tubo solo llega el del acero
        Fax = w_tubo(s - Lu / 2) * Lu * math.sin(alfa) + mu_ap * wl * Lu * math.cos(alfa) + f_junta * math.pi * D \
            + p_en(s - Lu) * math.pi * D * esp(s - Lu)
        Fx += Fax * u_slope[0]; Fy += Fax * u_slope[1]
    # peso propio del tubo y del agua sobre el bloque (longitud embebida 4 m)
    Fy -= (w_tubo(s) + w_agua) * 4.0
    # bloque: peso necesario para deslizamiento FS >= 1.5 (estático) y 1.2 (sismo)
    # mu*(Wb - Fy) >= FS*|Fx|  y  mu*(Wb - Fy) >= 1.2*(|Fx| + kh*Wb)
    Wreq1 = 1.5 * abs(Fx) / GL["mu"] + Fy
    Wreq2 = (1.2 * abs(Fx) / GL["mu"] + Fy) / (1 - 1.2 * kh_rig / GL["mu"])
    Wreq = max(Wreq1, Wreq2, 0)
    Vb = max(Wreq / GC_SIMPLE, 8.0)
    a_lado = math.ceil(Vb ** (1 / 3) * 2) / 2
    h_b = a_lado                                        # bloque cúbico; si la presión manda, se ensancha la base
    while True:
        Vb = a_lado ** 2 * h_b; Wbk = GC_SIMPLE * Vb
        N = Wbk - Fy
        FSD = GL["mu"] * N / abs(Fx) if abs(Fx) > 0 else 99
        FSDs = GL["mu"] * N / (abs(Fx) + kh_rig * Wbk)
        e = abs(Fx) * (h_b / 2) / N                     # resultante: eje del tubo a media altura del bloque
        smax = N / a_lado ** 2 * (1 + 6 * e / a_lado)
        if smax <= GL["qadm"] and e <= a_lado / 6 and FSD >= 1.5 and FSDs >= 1.2:
            break
        a_lado += 0.5
    anc.append(dict(id=f"A{i+1}", s=s, z=Zcc - (Zcc - Zcm) * s / L_tub, p=p, Fx=Fx, Fy=Fy, a=a_lado, h=h_b, V=Vb, FSD=FSD,
                    FSDs=FSDs, e=e, smax=smax))
put("Ealfa", math.degrees(alfa), 1); put("Emuap", mu_ap); put("Efjunta", f_junta, 0); put("Equlad", GL["qadm"], 0)
put("Emulad", GL["mu"]); put("Esanc", L_tub / (n_anc - 1), 0); put("EVancTot", sum(x["V"] for x in anc), 0)
put("EVancAnt", R["V_anc"], 0)
tabla("anclajes", [f"{x['id']} & {x['s']:.0f} & {x['z']:.1f} & {x['p']/1000:.2f} & {x['Fx']:.0f} & {x['Fy']:.0f} & "
                   f"{x['a']:.1f}$\\times${x['a']:.1f}$\\times${x['h']:.1f} & {x['V']:.0f} & {x['FSD']:.2f} / {x['FSDs']:.2f} & {x['e']:.2f} / {x['a']/6:.2f} & "
                   f"{x['smax']:.0f} \\\\" for x in anc])
put("EancFSDmin", min(x["FSD"] for x in anc)); put("EancFSDsmin", min(x["FSDs"] for x in anc))
put("Eancsmax", max(x["smax"] for x in anc), 0)
put("EanceOK", "SI" if all(x["e"] <= x["a"] / 6 for x in anc) else "NO")
OUT["anclajes"] = anc

# ================================ 4b. SILLETAS (APOYOS DESLIZANTES) ================================
# Entre bloques de anclaje la tuberia descansa sobre silletas que toman el peso (tubo + agua), permiten
# el desplazamiento axial (placa deslizante) y se verifican como apoyos de una viga continua (el tubo).
sep_s = R["sep_sill"]; n_s = int(R["n_sill"])
e_prom = sum(t["e"] for t in tr) / len(tr) / 1000                    # espesor medio (m)
q_lin = w_tubo(L_tub / 2) + w_agua                                   # kN/m (acero +10% anillos y agua llena)
R_sill = q_lin * sep_s                                               # reaccion vertical por silleta (kN)
R_norm = R_sill * math.cos(alfa)                                     # componente normal al eje del tubo
I_tubo = math.pi * (D / 2) ** 3 * e_prom                             # m4 (seccion de pared delgada)
S_tubo = math.pi * (D / 2) ** 2 * e_prom                             # m3
M_sill = q_lin * math.cos(alfa) * sep_s ** 2 / 10                    # momento (viga continua), kN·m
sig_long = M_sill / S_tubo / 1e3                                     # MPa
sig_adm_s = 0.60 * 250                                               # MPa (A36)
vm = []                                                              # von Mises por tramo: aro (presion) + flexion
for t in tr:
    s_aro = t["p"] * D / (2 * t["e"] / 1000)                         # MPa (t["p"] en MPa, incluye golpe de ariete)
    vm.append(math.sqrt(s_aro ** 2 - s_aro * sig_long + sig_long ** 2))
sig_vm_max = max(vm)
defl = q_lin * 1e3 * sep_s ** 4 / (185 * 200e9 * I_tubo)             # deflexion entre apoyos (m), viga continua
defl_lim = sep_s / 360
A_base_s = R_norm / GL["qadm"]                                       # area de la base por capacidad portante (m2)
a_base_s = math.ceil(math.sqrt(A_base_s) / 0.1) * 0.1
F_fric_s = mu_ap * R_norm                                            # friccion por dilatacion termica (placa deslizante)
ang_apoyo = 120                                                      # angulo de contacto de la montura (grados)
sill_ok = sig_vm_max < sig_adm_s and defl < defl_lim
put("Esep", sep_s, 1); put("Ensill", n_s, 0); put("Eqlin", q_lin, 1); put("ERsill", R_norm, 0)
put("Esiglong", sig_long, 1); put("Esigvm", sig_vm_max, 1); put("Esigadms", sig_adm_s, 0); put("Eeprom", e_prom * 1000, 1)
put("Edefl", defl * 1000, 1); put("Edefllim", defl_lim * 1000, 1); put("Eabasesill", a_base_s, 1)
put("Effric", F_fric_s, 0); put("Eangapoyo", ang_apoyo, 0); put("EsillOK", "CUMPLE" if sill_ok else "REVISAR")
tabla("silletas", [
    f"Carga lineal (acero + agua) & {q_lin:.1f} kN/m \\\\",
    f"Separación entre silletas & {sep_s:.1f} m ({n_s} apoyos) \\\\",
    f"Reacción normal por silleta & {R_norm:.0f} kN \\\\",
    f"Flexión longitudinal del tubo (viga continua) & $\\sigma_L$ = {sig_long:.1f} MPa \\\\",
    f"Esfuerzo combinado von Mises (máx.) & {sig_vm_max:.1f} / {sig_adm_s:.0f} MPa \\\\",
    f"Deflexión entre apoyos & {defl*1000:.1f} / {defl_lim*1000:.1f} mm ($L/360$) \\\\",
    f"Base de la silleta ($q_{{adm}}$={GL['qadm']:.0f} kPa) & {a_base_s:.1f}$\\times${a_base_s:.1f} m \\\\",
    f"Fuerza de fricción (placa deslizante, $\\mu$={mu_ap}) & {F_fric_s:.0f} kN \\\\",
    f"Ángulo de apoyo de la montura & {ang_apoyo}$^\\circ$ \\\\",
])
OUT["silletas"] = dict(sep=sep_s, n=n_s, q=q_lin, R=R_norm, sig_vm=sig_vm_max, defl=defl,
                       a_base=a_base_s, F_fric=F_fric_s, ang=ang_apoyo, V=n_s * a_base_s ** 2 * 0.6)

# ================================ 5. CASA DE MÁQUINAS (EJE VERTICAL) ================================
m_rotor, m_gen = G4["Gmrotor"], G4["Gmgen"]          # t
D_carc = G4["GDcarc"]
sep_u = math.ceil(D_carc + 3.0)                      # separación entre ejes (m)
B_cm, L_cm = 15.0, 2 * sep_u + 9.0 + 7.0             # nave: 2 unidades + área de montaje + sala de control
L_cm = math.ceil(L_cm / 2) * 2
luz_g = B_cm - 1.0
cap_std = [20, 25, 32, 40, 50, 63, 80]
cap_g = next(c for c in cap_std if c >= 1.15 * m_rotor)
# puente grúa (supuestos de catálogo): peso del puente y del carro
W_puente, W_carro = 0.55 * cap_g + 5, 0.20 * cap_g
a_min = 1.2
Rmax = ((cap_g + W_carro) * g * (luz_g - a_min) / luz_g + W_puente * g / 2)    # kN por lado (2 ruedas)
P_rueda = Rmax / 2
imp_v, lat, lon = 0.25, 0.20, 0.10
Pr_d = P_rueda * (1 + imp_v)
sep_marcos = L_cm / 4
Lv, s_r = sep_marcos, 4.0                            # luz de viga carrilera, distancia entre ruedas
# momento máximo de 2 cargas móviles iguales en viga simplemente apoyada (posición de Barré)
if s_r < 0.586 * Lv:
    Mmax = Pr_d * (Lv - s_r / 2) ** 2 / (2 * Lv)
else:
    Mmax = Pr_d * Lv / 4
Zx_req = Mmax * 1e3 / (0.9 * 250e6) * 1e6           # cm³ (acero A36)
Ix_req = (2 * P_rueda * 1e3) * Lv ** 3 / (48 * 200e9 * (Lv / 600)) * 1e8   # cm⁴, dos ruedas juntas al centro (aprox.)
put("Esepu", sep_u, 1); put("EBcm", B_cm, 1); put("ELcm", L_cm, 1); put("Eluzg", luz_g, 1); put("Ecapg", cap_g, 0)
put("Emrotor", m_rotor, 1); put("Ecapreq", 1.15 * m_rotor, 1); put("EPrueda", P_rueda, 0); put("EMviga", Mmax, 0)
put("EZx", Zx_req, 0); put("EIx", Ix_req, 0); put("ELv", Lv, 1); put("Ewpuente", W_puente, 0); put("Ewcarro", W_carro, 0)
# cortante basal estático (E.030): pórticos de C.A., regular -> R = 8
hn = 14.0                                            # altura a la cumbrera sobre el piso de generadores (m)
CT, R0 = 35, 8.0
Tper = hn / CT
C = 2.5 if Tper <= TP else 2.5 * TP / Tper
Rsis = R0
P_techo = 1.0 * B_cm * L_cm                          # cubierta metálica, correas y tijerales (1.0 kPa)
P_col = 10 * GC_ARM * 0.5 * 0.8 * hn
P_vig = 2 * L_cm * (GC_ARM * 0.4 * 0.8 + 3.0)        # vigas carrileras de apoyo + rieles
P_mur = 2.5 * 2 * (B_cm + L_cm) * hn * 0.5           # cerramiento de bloques (2.5 kPa), mitad superior
P_grua = (W_puente + W_carro) * g
P_cv = 0.5 * 0.3 * B_cm * L_cm                       # 50 % de la CV de techo (categoría A)
Psis = P_techo + P_col + P_vig + P_mur + P_grua + P_cv
Vbas = Z * U * C * S / Rsis * Psis
put("Ehn", hn, 1); put("ECT", CT, 0); put("ETper", Tper, 2); put("EC", C, 2); put("ER", Rsis, 0); put("EP", Psis, 0)
put("EVbas", Vbas, 0); put("ECR", C / Rsis, 3); put("EVcoef", Z * U * C * S / Rsis, 4)
# subestructura: losa de fondo, muros, bloques; flotación con el NAME de la descarga
Z_fondo = R["Z_lecho"] + 0.5 - 0.6                  # fondo de la losa de cimentación del foso de descarga
h_sub = R["NAME_desc"] - Z_fondo
A_cm = B_cm * L_cm
e_losa, e_mur = 1.0, 0.6
V_sub = A_cm * e_losa + 2 * (B_cm + L_cm) * e_mur * (R["Z_cm"] - 1.0 - Z_fondo)
W_sub = GC_ARM * V_sub
U_sub = gw * h_sub * A_cm
FS_flot = None   # se calcula después del bloque de las unidades (cargas permanentes)
# bloque de cada unidad: masa >= 3 veces la máquina (criterio práctico para máquinas rotativas de baja velocidad)
m_maq = m_gen + T["m_rod"] / 1000 * 1.0 + 25.0        # generador + rodete + carcasa, inyectores y válvula (supuesto 25 t)
a_blk, b_blk = D_carc + 2.0, D_carc + 2.0
h_blk = 3.0
m_blk = GC_ARM / g * a_blk * b_blk * h_blk           # t
ratio = m_blk / m_maq
Gc = GEO["casa"]; rho_s = Gc["gam"] / g             # t/m³
Gsh = rho_s * Gc["Vs"] ** 2 / 1000                   # MPa
r0 = math.sqrt(a_blk * b_blk / math.pi)
kz = 4 * Gsh * 1e3 * r0 / (1 - Gc["nu"])             # kN/m (Lysmer)
fz = 1 / (2 * math.pi) * math.sqrt(kz / (m_blk + m_maq))
f_op, f_emb = R["n_turb"] / 60, T["n_emb"] / 60
sep_op = abs(fz - f_op) / f_op; sep_emb = abs(fz - f_emb) / f_emb
P_muerta = Psis - P_cv - (W_puente + W_carro) * g
FS_flot = (W_sub + 2 * (m_blk + m_maq) * g + P_muerta) / U_sub
# presión en el terreno de la casa de máquinas (carga total / área)
W_tot = W_sub + Psis + 2 * (m_blk + m_maq) * g
q_cm = W_tot / A_cm
put("EZfondo", Z_fondo, 2); put("EhSub", h_sub, 2); put("EFSflot", FS_flot); put("Emmaq", m_maq, 1); put("Emblk", m_blk, 1)
put("Eratio", ratio, 1); put("Eablk", a_blk, 2); put("Ehblk", h_blk, 1); put("EGsh", Gsh, 0); put("Ekz", kz / 1e3, 0)
put("Efz", fz, 2); put("Efop", f_op, 2); put("Efemb", f_emb, 2); put("Esepop", sep_op * 100, 0); put("Esepemb", sep_emb * 100, 0)
put("Eqcm", q_cm, 0); put("Eqadmcm", Gc["qadm"], 0); put("EVsuelo", Gc["Vs"], 0)
tabla("casa", [
    f"Separación entre ejes de unidades & {sep_u:.1f} m & $D_{{carcasa}}+3.0$ m \\\\",
    f"Nave (largo $\\times$ ancho interior) & {L_cm:.0f} $\\times$ {B_cm:.0f} m & 2 unidades, montaje y control \\\\",
    f"Puente grúa & {cap_g:.0f} t, luz {luz_g:.1f} m & $\\geq 1.15\\times$ rotor ({1.15*m_rotor:.1f} t) \\\\",
    f"Carga por rueda (sin impacto) & {P_rueda:.0f} kN & 2 ruedas por testero \\\\",
    f"Viga carrilera (luz {Lv:.1f} m): $M_{{max}}$ & {Mmax:.0f} kN$\\cdot$m & impacto vertical 25 \\% \\\\",
    f"Módulo plástico requerido $Z_x$ & {miles(Zx_req)} cm$^3$ & A36; $\\phi=0.9$ \\\\",
    f"Inercia requerida $I_x$ (flecha $L/600$) & {miles(Ix_req)} cm$^4$ & dos ruedas al centro \\\\",
    f"Cortante basal estático $V$ & {miles(Vbas)} kN & $V={Z*U*C*S/Rsis:.4f}\\,P$ \\\\",
    f"Flotación de la subestructura & FS = {FS_flot:.2f} & $\\geq 1.30$ \\\\",
    f"Bloque de unidad: relación de masas & {ratio:.1f} & $\\geq 3$ \\\\",
    f"Frecuencia vertical del bloque & {fz:.2f} Hz & operación {f_op:.2f} Hz, embalamiento {f_emb:.2f} Hz \\\\",
    f"Presión media en el terreno & {q_cm:.0f} kPa & $q_{{adm}}$ = {Gc['qadm']:.0f} kPa (supuesto) \\\\",
])
OUT["casa"] = dict(sep_u=sep_u, B=B_cm, L=L_cm, grua_t=cap_g, Zx_cm3=Zx_req, Ix_cm4=Ix_req, Vbas=Vbas, P=Psis,
                   FS_flot=FS_flot, ratio=ratio, fz=fz, f_op=f_op, f_emb=f_emb, q=q_cm, m_blk=m_blk, m_maq=m_maq)

# ================================ SUPUESTOS (tabla) ================================
tabla("supuestos", [
    f"Cimentación del barraje y muros & {GEO['bocatoma']['mat']} & $\\gamma$={GEO['bocatoma']['gam']:.0f} kN/m$^3$, $\\phi$={GEO['bocatoma']['phi']}°, "
    f"$\\mu$={GEO['bocatoma']['mu']}, $q_{{adm}}$={GEO['bocatoma']['qadm']:.0f} kPa, Lane $C_w$={GEO['bocatoma']['lane']} \\\\",
    f"Relleno de muros & {GEO['relleno']['mat']} & $\\gamma$={GEO['relleno']['gam']:.0f} kN/m$^3$, $\\phi$={GEO['relleno']['phi']}°, $c$=0 \\\\",
    f"Sedimento aguas arriba & Limo arenoso sumergido & $\\gamma'$={SED['gam_sum']:.0f} kN/m$^3$, $\\phi$={SED['phi']}° \\\\",
    f"Bloques de anclaje & {GEO['ladera']['mat']} & $\\mu$={GEO['ladera']['mu']}, $q_{{adm}}$={GEO['ladera']['qadm']:.0f} kPa \\\\",
    f"Casa de máquinas & {GEO['casa']['mat']} & $q_{{adm}}$={GEO['casa']['qadm']:.0f} kPa, $V_s$={GEO['casa']['Vs']:.0f} m/s, $\\nu$={GEO['casa']['nu']} \\\\",
    f"Concreto & Simple (barraje, anclajes) / armado & {GC_SIMPLE} / {GC_ARM} kN/m$^3$; $f'_c$={FC:.0f} MPa; $f_y$={FY:.0f} MPa \\\\",
])

# ================================ METRADO (lo usa complementos.py) ================================
E_DENT = 0.60                                       # espesor de los dentellones (supuesto de metrado)
OUT["metrado"] = dict(
    A_barraje=(c_cr + b) / 2 * H + E_DENT * (d1 + d2),   # m2 por metro de ancho del río
    e_poza=e_poza,                                       # m (losa de la poza)
    A_muro=(t_cor + t_base) / 2 * (Hm - hz) + Bz * hz,   # m2 por metro de muro
    V_anclajes=sum(x["V"] for x in anc),
    V_silletas=n_s * a_base_s ** 2 * 0.6,                # m3, zapatas de las silletas
    V_bloques_unidad=2 * a_blk * b_blk * h_blk,          # m3, las dos unidades
    A_casa=L_cm * B_cm, grua_t=cap_g, e_dent=E_DENT)
put("Edent", E_DENT)

(RES / "valores8.tex").write_text("% Generado por calc/estructural.py (Vol. 05-D)\n" +
                                  "".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in V.items()), encoding="utf-8")
(RES / "estructural.json").write_text(json.dumps(OUT, indent=1, ensure_ascii=False), encoding="utf-8")
print(f"Barraje df={d_f} c={c_cr} H={H} b={b} m d1={d1} d2={d2} Lw={Lw:.1f} (req {Gb['lane']*dH_max:.1f}) poza e={e_poza}")
for c, v in cs.items():
    print(f"  {c:8s} FSV={v['FSV']:.2f} FSD={v['FSD']:.2f} e={v['e']:.2f}/{v['b6']:.2f} smax={v['smax']:.0f} kPa")
print(f"Muro H={Hm:.2f} B={Bz} punta={punta} t={t_base} hz={hz} As={As_d:.1f} cm2/m (1\" @ {s_1} cm)")
for c, v in rm.items():
    print(f"  {c:10s} FSV={v['FSV']:.2f} FSD={v['FSD']:.2f} smax={v['smax']:.0f}")
for x in anc:
    print(f"  {x['id']} s={x['s']:.0f} p={x['p']:.0f} kPa Fx={x['Fx']:.0f} Fy={x['Fy']:.0f} a={x['a']} V={x['V']:.0f} "
          f"FSD={x['FSD']:.2f}/{x['FSDs']:.2f} e={x['e']:.2f}/{x['a']/6:.2f} s={x['smax']:.0f}")
print(f"Casa {L_cm}x{B_cm} grúa {cap_g} t Pr={P_rueda:.0f} kN M={Mmax:.0f} Zx={Zx_req:.0f} cm3 Ix={Ix_req:.0f} cm4 "
      f"V={Vbas:.0f} kN (P={Psis:.0f}) flot={FS_flot:.2f} ratio={ratio:.1f} fz={fz:.2f} Hz q={q_cm:.0f} kPa")
