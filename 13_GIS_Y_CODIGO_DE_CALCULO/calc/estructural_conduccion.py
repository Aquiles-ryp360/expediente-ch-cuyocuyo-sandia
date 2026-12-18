"""
VOL. 05-D (parte 2) — CÁLCULO ESTRUCTURAL DE LAS OBRAS DE CONDUCCIÓN: canal, desarenador y cámara de carga.

Las tres son estructuras de concreto armado que contienen agua (sección en U o cajón abierto). Se verifica:
  1. Geometría: la del Vol. 05 (canal, desarenador) y, para la cámara de carga, el dimensionamiento que cumple a la vez
     la sumergencia de Gordon y el volumen de 60 Qd (antes el metrado usaba 15 x 6 x 4.5 m, que no llegaba al volumen).
  2. Muros en voladizo empotrados en la losa (por metro de muro), en sus casos de carga:
       A) lleno y sin relleno exterior (prueba hidrostática / tramo en terraplén): presión del agua hacia afuera;
       B) vacío con terreno exterior (mantenimiento, purga): empuje activo de Rankine + sobrecarga + incremento
          sísmico de Seed-Whitman (0.375 kh gamma H^2 a 0.6 H);
       C) tabique interior del desarenador: una nave llena y la vecina vacía.
     Combinaciones de la E.060 (1.4 F, 1.7 H; sismo 1.25 H + 1.0 E) multiplicadas por el coeficiente de durabilidad
     sanitaria Sd = 1.3 del ACI 350-06 (9.2.6) para estructuras que retienen agua. Espesor mínimo ACI 350 (14.6):
     300 mm si el muro tiene 3 m o más. Acero por flexión (bloque rectangular), cortante sin estribos (phi Vc).
  3. Estabilidad global: presión en el terreno con la estructura llena y flotación con la estructura vacía
     (nivel freático SUPUESTO, pues no hay EMS: 0.5 m sobre la losa en el canal, con lloraderos, y 1.0 m en el
     desarenador y la cámara, con subdrenaje y válvulas de alivio bajo la losa).
  4. Volúmenes de concreto y acero para los metrados (Vol. 07), que complementos.py lee de este archivo.
Lee : resultados/resultados.json, resultados/estructural.json (parámetros sísmicos y del terreno)
Sale: resultados/valores11.tex (macros \\U...), resultados/tab_u_*.tex, resultados/estructural_conduccion.json
"""
import json
import math
from pathlib import Path

B = Path(__file__).resolve().parent.parent
RES = B / "resultados"
R = json.load(open(RES / "resultados.json", encoding="utf-8"))
V, OUT = {}, {}

gw = 9.81                      # kN/m3
GC = 24.0                      # kN/m3 concreto armado
FC, FY = 28.0, 420.0           # MPa (mismos materiales que el Vol. 05-D)
REC = 0.050                    # m; recubrimiento de muros en contacto con agua (ACI 350: 50 mm)
SD = 1.3                       # coeficiente de durabilidad sanitaria (ACI 350-06, 9.2.6, fy 420 MPa, exposición normal)
Z, S_suelo = 0.25, 1.20        # E.030 (los mismos supuestos del Vol. 05-D)
kh = 0.5 * Z * S_suelo         # muros (Mononobe-Okabe / Seed-Whitman)
SUELO = dict(gam=20.0, phi=34.0, qadm=250.0)     # coluvial denso / terraza (supuesto, sin EMS)
Q_SOBRE = 10.0                 # kPa: camino de mantenimiento junto al canal y a la cámara
BARRAS = [(12.7, 1.29), (15.9, 2.00), (19.1, 2.84), (25.4, 5.10)]   # (diámetro mm, área cm2)
Ka = math.tan(math.radians(45 - SUELO["phi"] / 2)) ** 2


def put(k, v, d=2):
    V[k] = v if isinstance(v, str) else f"{v:,.{d}f}".replace(",", "\\,")


def tabla(n, filas):
    (RES / f"tab_u_{n}.tex").write_text("\n".join(filas) + "\n\\bottomrule\n", encoding="utf-8")


# =====================================================================================
#  1. GEOMETRÍA
# =====================================================================================
D, h_sum, Qd, Vol_req = R["D"], R["h_sum"], R["Qd"], R["Vol_cc"]
# canal (Vol. 05): seccion rectangular
b_c, H_c = R["b_c"], R["H_canal"]
# desarenador: altura de agua + tolva de sedimentos + borde libre
h_d = R["h_d"]; h_tolva = 0.50; BL_d = 0.40
H_d = h_d + h_tolva + BL_d
B_nave, N_nave, L_d = R["B_d_nave"], int(R["N_nave"]), R["L_d"]
# cámara de carga: tirante normal = solera de entrada (0.30) + D + sumergencia de Gordon + banda de regulación 0.50 m
banda = 0.50
y_cc = 0.30 + D + h_sum + banda
B_cc = 8.0
L_cc = math.ceil(Vol_req / (y_cc * B_cc))
Vol_cc = B_cc * L_cc * y_cc
h_alv = 0.30                                  # carga sobre el aliviadero (Vol. 05)
H_cc = math.ceil((y_cc + h_alv + 0.50) / 0.05) * 0.05      # altura del muro (borde libre 0.50 m)
put("Uycc", y_cc); put("UBcc", B_cc, 1); put("ULcc", L_cc, 0); put("UHcc", H_cc); put("UVolcc", Vol_cc, 0); put("Ubanda", banda)
put("UVolreq", Vol_req, 0); put("UVolband", B_cc * L_cc * banda, 0); put("UHd", H_d); put("Uhtolva", h_tolva); put("UBLd", BL_d)
put("Ukh", kh, 3); put("UKa", Ka, 3); put("USd", SD, 1); put("Uqsobre", Q_SOBRE, 0); put("Urec", REC * 1000, 0)


# =====================================================================================
#  2. MURO EN VOLADIZO (por metro)
# =====================================================================================
def esfuerzos(H, caso):
    """Momento y cortante de servicio en la base del muro (kN·m/m, kN/m) y momento/cortante últimos."""
    if caso in ("A", "C"):                                   # agua hasta el borde (rebose): 1.4 F
        M = gw * H ** 3 / 6; Vv = gw * H ** 2 / 2
        return M, Vv, 1.4 * M, 1.4 * Vv
    Ms = Ka * SUELO["gam"] * H ** 3 / 6 + Q_SOBRE * Ka * H ** 2 / 2
    Vs = Ka * SUELO["gam"] * H ** 2 / 2 + Q_SOBRE * Ka * H
    dP = 0.375 * kh * SUELO["gam"] * H ** 2                   # Seed y Whitman (1970)
    Mu = max(1.7 * Ms, 1.25 * Ms + 1.0 * dP * 0.6 * H)
    Vu = max(1.7 * Vs, 1.25 * Vs + 1.0 * dP)
    return Ms, Vs, Mu, Vu


def disenar(H, casos, t_ini):
    t_min = 0.30 if H >= 3.0 else 0.20                         # ACI 350-06, 14.6
    t = max(t_ini, t_min)
    while True:
        peor = max((esfuerzos(H, c) for c in casos), key=lambda x: x[2])
        Ms, Vs, Mu, Vu = peor
        Mu_d = SD * Mu
        d = t - REC - 0.008
        a = 0.0
        for _ in range(12):
            As = Mu_d * 1e3 / (0.9 * FY * 1e6 * (d - a / 2)) * 1e4      # cm2/m
            a = As * 1e-4 * FY / (0.85 * FC)
        As_min = 0.003 * 100 * t * 100 / 2                         # ACI 350 (7.12.2.1): 0.003 b h, repartida en dos caras
        As_d = max(As, As_min)
        phiVc = 0.85 * 0.17 * math.sqrt(FC) * 1.0 * d * 1e3       # kN/m
        sel = None
        for db, ab in BARRAS:
            s = math.floor(ab / As_d * 100 / 2.5) * 2.5
            if 12.5 <= s <= 30.0:
                sel = (db, s); break
        if sel and SD * Vu <= phiVc:
            return dict(H=H, t=t, Ms=Ms, Mu=Mu_d, Vu=SD * Vu, phiVc=phiVc, As=As_d, As_min=As_min, barra=sel[0], s=sel[1])
        t = round(t + 0.05, 2)


def nombre_barra(db):
    return {12.7: '1/2"', 15.9: '5/8"', 19.1: '3/4"', 25.4: '1"'}[db].replace('"', "''")


muros = {
    "canal": (disenar(H_c, ["A", "B"], 0.20), "Canal (muro lateral)", "A lleno / B vacío con talud"),
    "des_ext": (disenar(H_d, ["A", "B"], 0.25), "Desarenador (muro exterior)", "A lleno / B vacío enterrado"),
    "des_int": (disenar(H_d, ["C"], 0.25), "Desarenador (tabique entre naves)", "C una nave llena y la vecina vacía"),
    "cc": (disenar(H_cc, ["A", "B"], 0.30), "Cámara de carga (muro)", "A lleno / B vacía enterrada"),
}
filas = []
for k, (m, nom, casos) in muros.items():
    filas.append(f"{nom} & {m['H']:.2f} & {casos} & {m['Mu']:.1f} & {m['Vu']:.1f} / {m['phiVc']:.0f} & {m['t'] * 100:.0f} & "
                 f"{m['As']:.2f} & Ø{nombre_barra(m['barra'])} @ {m['s']:.1f} cm \\\\")
    put("Ut" + k.replace("_", ""), m["t"] * 100, 0); put("UAs" + k.replace("_", ""), m["As"], 2)
    put("Us" + k.replace("_", ""), m["s"], 1); put("UMu" + k.replace("_", ""), m["Mu"], 1)
tabla("muros", filas)
mc, mde, mdi, mcc = (muros[k][0] for k in ("canal", "des_ext", "des_int", "cc"))
put("Ucanalantes", 20, 0)


# =====================================================================================
#  3. ESTABILIDAD GLOBAL: presión en el terreno (lleno) y flotación (vacío, freático a media altura)
# =====================================================================================
def global_(nombre, B_int, L, H, t_m, e_losa, n_tab=0, t_tab=0.0, y_agua=None, h_frea=1.0):
    B_ext = B_int + 2 * t_m + n_tab * t_tab
    W_conc = GC * (2 * (B_ext + L) * H * t_m + B_ext * L * e_losa + n_tab * t_tab * H * L)
    y_agua = H if y_agua is None else y_agua
    W_agua = gw * (B_int * L) * y_agua
    q = (W_conc + W_agua) / (B_ext * L)
    h_f = e_losa + h_frea                                        # freático supuesto sobre la cara inferior de la losa
    U = gw * h_f * B_ext * L
    FSf = W_conc / U
    return dict(nombre=nombre, B=B_ext, L=L, W=W_conc, q=q, U=U, FSf=FSf, e=e_losa, Vc=W_conc / GC)


e_canal, e_des, e_cc = 0.20, 0.30, 0.40
H_FREA_CANAL = 0.50     # m sobre la losa: ladera drenada (lloraderos cada 2 m)
H_FREA_SUB = 1.00       # m sobre la losa: subdrenaje bajo la losa con válvulas de alivio hacia el canal de purga
put("Uhfcanal", H_FREA_CANAL); put("Uhfsub", H_FREA_SUB)
while True:
    gc_ = global_("Canal (por tramo de 10 m)", b_c, 10.0, H_c, mc["t"], e_canal, h_frea=H_FREA_CANAL)
    if gc_["FSf"] >= 1.10:
        break
    e_canal = round(e_canal + 0.05, 2)
while True:
    gd = global_("Desarenador", N_nave * B_nave, L_d, H_d, mde["t"], e_des, n_tab=N_nave - 1, t_tab=mdi["t"], h_frea=H_FREA_SUB)
    if gd["FSf"] >= 1.10:
        break
    e_des = round(e_des + 0.05, 2)
while True:
    gcc = global_("Cámara de carga", B_cc, L_cc, H_cc, mcc["t"], e_cc, y_agua=y_cc + h_alv, h_frea=H_FREA_SUB)
    if gcc["FSf"] >= 1.10:
        break
    e_cc = round(e_cc + 0.05, 2)
tabla("global", [f"{g['nombre']} & {g['B']:.2f} $\\times$ {g['L']:.1f} & {g['e'] * 100:.0f} & {g['q']:.0f} / {SUELO['qadm']:.0f} & "
                 f"{g['FSf']:.2f} ($\\geq$ 1.10) & {'Cumple' if g['q'] <= SUELO['qadm'] and g['FSf'] >= 1.1 else 'Revisar'} \\\\"
                 for g in (gc_, gd, gcc)])
put("Uecanal", e_canal * 100, 0); put("Uedes", e_des * 100, 0); put("Uecc", e_cc * 100, 0); put("Uqadm", SUELO["qadm"], 0)
put("UFScc", gcc["FSf"]); put("UFSdes", gd["FSf"]); put("UFScanal", gc_["FSf"])

# =====================================================================================
#  4. METRADOS (para complementos.py)
# =====================================================================================
c_canal_ml = 2 * H_c * mc["t"] + (b_c + 2 * mc["t"]) * e_canal
c_des = gd["Vc"]
c_cc = gcc["Vc"] + 0.6 * R["L_alv"] * 1.0 + 20.0                # + aliviadero lateral (cresta y canal de demasías)
kg_m3 = lambda m: max(60.0, 2 * m["As"] * 1e-4 * 7850 / m["t"] * 1.6)    # 2 caras + horizontal y traslapes (aprox.)
OUT.update(canal=dict(t=mc["t"], e=e_canal, c_ml=c_canal_ml, kg_m3=kg_m3(mc), H=H_c, b=b_c),
           desarenador=dict(t_ext=mde["t"], t_int=mdi["t"], e=e_des, H=H_d, c=c_des, kg_m3=kg_m3(mde), B=gd["B"], L=L_d),
           camara=dict(B=B_cc, L=L_cc, H=H_cc, y=y_cc, t=mcc["t"], e=e_cc, c=c_cc, kg_m3=kg_m3(mcc), Vol=Vol_cc, banda=banda,
                       area=B_cc * L_cc, h_alv=h_alv),
           muros={k: m for k, (m, _, _) in muros.items()}, Ka=Ka, kh=kh)
put("Uccanalml", c_canal_ml, 3); put("Ucdes", c_des, 0); put("Uccc", c_cc, 0); put("UAcc", B_cc * L_cc, 0)
(RES / "estructural_conduccion.json").write_text(json.dumps(OUT, indent=1, ensure_ascii=False), encoding="utf-8")
(RES / "valores11.tex").write_text("% Generado por calc/estructural_conduccion.py (Vol. 05-D, obras de conducción)\n" +
                                   "".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in V.items()), encoding="utf-8")
print(f"[EC] canal t={mc['t']:.2f} As={mc['As']:.2f} | des ext t={mde['t']:.2f} int t={mdi['t']:.2f} losa {e_des:.2f} | "
      f"cámara {B_cc:.0f}x{L_cc}x{H_cc:.2f} y={y_cc:.2f} V={Vol_cc:.0f} t={mcc['t']:.2f} losa {e_cc:.2f} FSf={gcc['FSf']:.2f} q={gcc['q']:.0f}")
