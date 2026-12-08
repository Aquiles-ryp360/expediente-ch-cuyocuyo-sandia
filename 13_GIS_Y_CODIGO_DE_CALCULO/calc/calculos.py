"""
CÁLCULOS JUSTIFICATIVOS — Pequeña Central Hidroeléctrica Cuyocuyo–Sandia (Puno)
Curso: Centrales Hidroeléctricas — UNA Puno, EPIME

Entrada : datos/caudales_diarios.csv  (fecha, Q_m3s)
Salida  : resultados/valores.tex (macros LaTeX), resultados/tab_*.tex, figuras/*.pdf

Para actualizar el expediente con información oficial: reemplazar el CSV, ajustar
los DATOS DEL SITIO y SUPUESTOS de este archivo, ejecutar `python calc/calculos.py`
y recompilar los volúmenes LaTeX.
"""
import math
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
from pyproj import Transformer
from scipy.optimize import brentq

BASE = Path(__file__).resolve().parent.parent
FIG = BASE / "figuras"; FIG.mkdir(exist_ok=True)
RES = BASE / "resultados"; RES.mkdir(exist_ok=True)

plt.rcParams.update({"font.family": "serif", "font.size": 10, "axes.grid": True, "grid.alpha": 0.3,
                     "axes.spines.top": False, "axes.spines.right": False})
AZ, AZ2, AMB, ROJ, VER, GR = "#0B3D91", "#1E88E5", "#FF8F00", "#C62828", "#2E7D32", "#6b7280"
g, rho, nu = 9.81, 1000.0, 1.31e-6
MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Set", "Oct", "Nov", "Dic"]

# ================================ DATOS DEL SITIO ===================================
S = dict(
    lat_cap=-14.4478, lon_cap=-69.5265, lat_cm=-14.4114, lon_cm=-69.5090,   # interpolación de cotas entre capitales (INEI)
    Z_cap=3240.0, Z_cm=2940.0, Z_lecho_desc=2932.0,
    B_rio=18.0, S_rio=0.06, n_rio=0.045,           # sección del río (bocatoma y descarga)
    L_canal=3200.0, S_canal=0.001, n_man=0.014,
    h_desar=0.30, L_tub=1150.0, eps=0.06e-3,
    K=dict(entrada=0.50, rejilla=0.20, codos=4 * 0.20, valvula=0.30, bifurcacion=0.50, reduccion=0.10),
    eta_t=0.89, eta_g=0.96, eta_m=0.99, n_unid=2, f=60.0, fp=0.90, V_gen=6.6e3, V_lin=60.0e3,
    L_lt=10.5,                                       # km a la SET (trazo de gabinete, ver geo_comun.py)
)
# ================================ SUPUESTOS ECONÓMICOS ==============================
E_ = dict(precio=56.5, tasa=0.12, vida=30, om=0.02, c_ref=2800.0, P_ref=5000.0, b_esc=0.20,
          c_acero=4.0)  # US$/MWh, -, años, %inv, US$/kW a P_ref kW, exp. escala, US$/kg instalado

V = {}


def put(k, v, dec=2):
    if isinstance(v, str):
        V[k] = v
    else:
        V[k] = f"{v:,.{dec}f}".replace(",", "\\,")


def tabla(nombre, filas):
    with open(RES / f"tab_{nombre}.tex", "w") as fh:
        for f in filas:
            fh.write(f + "\n")
        fh.write("\\bottomrule\n")


def num(x, d=2):
    return f"{x:,.{d}f}".replace(",", "\\,")


Hb = S["Z_cap"] - S["Z_cm"]
crf = E_["tasa"] * (1 + E_["tasa"]) ** E_["vida"] / ((1 + E_["tasa"]) ** E_["vida"] - 1)
put("HbV", Hb, 1); put("ZcapV", S["Z_cap"], 1); put("ZcmV", S["Z_cm"], 1)
put("precioV", E_["precio"], 1); put("tasaV", E_["tasa"] * 100, 0); put("vidaV", E_["vida"], 0)
put("crfV", crf, 4); put("cacero", E_["c_acero"], 1); put("cref", E_["c_ref"], 0)
put("LltV", S["L_lt"], 0)

tr = Transformer.from_crs("EPSG:4326", "EPSG:32719", always_xy=True)
for k, (lo, la) in dict(cap=(S["lon_cap"], S["lat_cap"]), cm=(S["lon_cm"], S["lat_cm"])).items():
    E, N = tr.transform(lo, la)
    put(f"E{k}V", E, 0); put(f"N{k}V", N, 0)
put("latcap", f"{abs(S['lat_cap']):.4f}° S"); put("loncap", f"{abs(S['lon_cap']):.4f}° O")
put("latcm", f"{abs(S['lat_cm']):.4f}° S"); put("loncm", f"{abs(S['lon_cm']):.4f}° O")

# ================================ 1. HIDROLOGÍA =====================================
df = pd.read_csv(BASE / "datos" / "caudales_diarios.csv", parse_dates=["fecha"])
df["anio"], df["mes"] = df.fecha.dt.year, df.fecha.dt.month
n_anios = df.anio.nunique()
put("anioIni", df.anio.min(), 0); put("anioFin", df.anio.max(), 0); put("nAnios", n_anios, 0)
put("nDias", len(df), 0)
Qm = df.Q_m3s.mean(); put("QmedV", Qm)
mens = df.groupby(["anio", "mes"]).Q_m3s.mean().reset_index()
est = mens.groupby("mes").Q_m3s.agg(["mean", "min", "max"])
p10 = df.groupby("mes").Q_m3s.quantile(0.10); p90 = df.groupby("mes").Q_m3s.quantile(0.90)
Qeco_mes = 0.10 * est["mean"]
df["Qeco"] = df.mes.map(Qeco_mes)
df["Qdisp"] = (df.Q_m3s - df.Qeco).clip(lower=0)
put("QecoMin", Qeco_mes.min()); put("QecoMax", Qeco_mes.max())
put("QminDia", df.Q_m3s.min()); put("QmaxDia", df.Q_m3s.max(), 1)


def fdc(s):
    s = np.sort(np.asarray(s))[::-1]
    return np.arange(1, len(s) + 1) / (len(s) + 1) * 100, s


def qp(s, pc):
    p, v = fdc(s)
    return float(np.interp(pc, p, v))


pcts = [5, 10, 20, 30, 40, 50, 60, 70, 80, 90, 95]
tabla("fdc", [("\\rowcolor{AzulFondo}" if False else "") + f"{pc} & {qp(df.Q_m3s, pc):.2f} & {qp(df.Qdisp, pc):.2f} \\\\" for pc in pcts])
put("QcincNat", qp(df.Q_m3s, 50)); put("QnovcNat", qp(df.Q_m3s, 95)); put("QtreintaDisp", qp(df.Qdisp, 30))
put("QcincDisp", qp(df.Qdisp, 50)); put("QveinteDisp", qp(df.Qdisp, 20)); put("QsesDisp", qp(df.Qdisp, 60))
tabla("mensual", [f"{MESES[m-1]} & {est.loc[m,'mean']:.2f} & {est.loc[m,'min']:.2f} & {est.loc[m,'max']:.2f} & "
                  f"{Qeco_mes[m]:.2f} & {max(est.loc[m,'mean']-Qeco_mes[m],0):.2f} \\\\" for m in range(1, 13)]
      + ["\\midrule", f"\\textbf{{Anual}} & \\textbf{{{Qm:.2f}}} & {mens.Q_m3s.min():.2f} & {mens.Q_m3s.max():.2f} & -- & "
                      f"\\textbf{{{df.Qdisp.mean():.2f}}} \\\\"])

# Avenidas: Gumbel sobre máximos anuales diarios + Fuller (instantáneo)
A_km2 = 410.0
qmax = df.groupby("anio").Q_m3s.max().values
mu, sd = qmax.mean(), qmax.std(ddof=1)
alpha = math.sqrt(6) * sd / math.pi; u_g = mu - 0.5772 * alpha
fuller = 1 + 2.66 / A_km2 ** 0.3
put("fuller", fuller, 3); put("gumMu", mu); put("gumSd", sd); put("gumAlpha", alpha, 3); put("gumU", u_g, 3)
fil = []
Qtr = {}
for T in [10, 25, 50, 100, 500]:
    yT = -math.log(-math.log(1 - 1 / T))
    qd_ = u_g + alpha * yT; qi = qd_ * fuller; Qtr[T] = qi
    fil.append(f"{T} & {yT:.3f} & {qd_:.1f} & {qi:.1f} \\\\")
tabla("avenidas", fil)
Q100 = Qtr[100]; put("QcienV", Q100, 1); put("QquinV", Qtr[500], 1); put("QcincuentaTR", Qtr[50], 1)


# ================================ FUNCIONES HIDRÁULICAS =============================
def friccion(Q, D):
    Vv = Q / (math.pi * D ** 2 / 4); Re = Vv * D / nu
    f = 0.25 / (math.log10(S["eps"] / (3.7 * D) + 5.74 / Re ** 0.9)) ** 2
    hv = Vv ** 2 / (2 * g)
    return Vv, Re, f, f * S["L_tub"] / D * hv, sum(S["K"].values()) * hv, hv


h_canal = S["S_canal"] * S["L_canal"]
H_ini = Hb - h_canal - S["h_desar"]


def eta_turb(x):
    x = np.clip(x, 0, 1)
    return np.where(x < 0.10, 0.0, S["eta_t"] - 0.12 * (1 - x) ** 3)


def energia(Qd, kloss, detalle=False):
    """Energía media anual (MWh) con 2 unidades; kloss = (hf+hm)/Qd^2."""
    qu = Qd / S["n_unid"]
    q = np.minimum(df.Qdisp.values, Qd)
    q = np.where(q < 0.10 * qu, 0.0, q)
    x = np.where(q <= qu, q / qu, q / Qd)
    et = eta_turb(x)
    Hq = H_ini - kloss * q ** 2
    P = rho * g * q * Hq * et * S["eta_g"] * S["eta_m"] / 1e3
    E = P.sum() * 24 / 1e3 / n_anios
    return (E, P) if detalle else E


# ================================ 2. CAUDAL DE DISEÑO (optimización) ===============
eta_g = S["eta_t"] * S["eta_g"] * S["eta_m"]
curva = []
for Qd_ in np.round(np.arange(1.5, 12.01, 0.25), 2):
    D_ = math.sqrt(4 * Qd_ / (math.pi * 3.5))
    _, _, _, hf_, hm_, _ = friccion(Qd_, D_)
    Pn = rho * g * Qd_ * (H_ini - hf_ - hm_) * eta_g / 1e3
    Ea = energia(Qd_, (hf_ + hm_) / Qd_ ** 2)
    ckw = E_["c_ref"] * (Pn / E_["P_ref"]) ** (-E_["b_esc"])
    Inv = ckw * Pn
    VAN = (Ea * E_["precio"] - E_["om"] * Inv) / crf - Inv
    curva.append((Qd_, Pn, Ea, Ea / (Pn / 1e3 * 8760), ckw, Inv, VAN))
curva = pd.DataFrame(curva, columns=["Qd", "P", "E", "FP", "ckw", "Inv", "VAN"])
lo, hi = qp(df.Qdisp, 60), qp(df.Qdisp, 20)
cand = curva[(curva.Qd >= lo) & (curva.Qd <= hi)]
Qd_opt = float(cand.loc[cand.VAN.idxmax(), "Qd"])
Qd = Qd_opt
pexc = float(np.mean(df.Qdisp.values >= Qd) * 100)
put("QdV", Qd); put("QdUnidad", Qd / 2, 3); put("Qdexc", pexc, 0)
put("VANopt", cand.VAN.max() / 1e6, 2); put("QdLo", lo); put("QdHi", hi)
tabla("optim_qd", [("\\rowcolor{AzulFondo}" if abs(r.Qd - Qd) < 1e-6 else "") +
                   f"{r.Qd:.2f} & {r.P:,.0f} & {r.E/1e3:.1f} & {r.FP*100:.1f} & {r.ckw:,.0f} & {r.Inv/1e6:.2f} & {r.VAN/1e6:.2f} \\\\".replace(",", "\\,")
                   for _, r in curva[(curva.Qd >= 2.0) & (curva.Qd <= 9.0) & ((curva.Qd * 4) % 2 == 0)].iterrows()])
Q_cap = 1.10 * Qd; Qc = 1.05 * Qd
put("QcapV", Q_cap, 3); put("QcanalV", Qc, 3)

# ================================ 3. BOCATOMA =======================================
B = S["B_rio"]; C_cr = 2.10
Hd = (Q100 / (C_cr * B)) ** (2 / 3)
h_umbral, h_vent = 0.60, 0.70
C_v, K_rej = 1.84, 0.85
b_vent = Q_cap / (K_rej * C_v * h_vent ** 1.5)
b_vent_c = math.ceil(b_vent / 0.10) * 0.10
P_barr = h_umbral + h_vent + 0.20
put("Bbarr", B, 1); put("Ccreager", C_cr); put("Hd", Hd, 3); put("Pbarr", P_barr); put("humbral", h_umbral)
put("hvent", h_vent); put("bvent", b_vent, 3); put("bventc", b_vent_c)
# poza disipadora (USBR)
q_u = Q100 / B; E0 = P_barr + Hd
y1 = brentq(lambda y: y + (q_u / y) ** 2 / (2 * g) - E0, 0.01, Hd)
v1 = q_u / y1; Fr1 = v1 / math.sqrt(g * y1)
y2 = y1 / 2 * (math.sqrt(1 + 8 * Fr1 ** 2) - 1); Lpoza = 5 * (y2 - y1)
put("qunit", q_u, 3); put("Ecero", E0, 3); put("yuno", y1, 3); put("vuno", v1); put("Fruno", Fr1)
put("ydos", y2, 3); put("Lpoza", Lpoza, 1)
# rejilla gruesa (Kirschmer)
beta, s_b, b_b, v_rg, ang = 2.42, 0.012, 0.050, 0.80, 75
h_rg = beta * (s_b / b_b) ** (4 / 3) * v_rg ** 2 / (2 * g) * math.sin(math.radians(ang))
put("hrg", h_rg * 100, 2); put("vrg", v_rg); put("sbar", s_b * 1000, 0); put("bbar", b_b * 1000, 0)
b_limp = max(2.0, B / 10); put("blimp", b_limp, 1)

# ================================ 4. DESARENADOR ====================================
d_mm, w = 0.20, 0.0216
v_h = 0.44 * math.sqrt(d_mm); h_d = 2.0; t_s = h_d / w
L_d = math.ceil(1.25 * v_h * t_s); B_d = Q_cap / (h_d * v_h)
put("dpart", d_mm); put("wsed", w * 100); put("vh", v_h, 3); put("hdes", h_d); put("tsed", t_s, 1)
put("Ldes", L_d, 0); put("Bdes", B_d); put("BdesCam", B_d / 2)

# ================================ 5. CANAL ==========================================
n, Sc = S["n_man"], S["S_canal"]
y0 = (Qc * n / (2 * 0.5 ** (2 / 3) * Sc ** 0.5)) ** (3 / 8)
b_c = math.ceil(2 * y0 / 0.05) * 0.05
yc = brentq(lambda yy: (1 / n) * b_c * yy * (b_c * yy / (b_c + 2 * yy)) ** (2 / 3) * Sc ** 0.5 - Qc, 0.05, 5)
Vc = Qc / (b_c * yc); Fr = Vc / math.sqrt(g * yc); BL = max(0.30, yc / 3)
put("bcanal", b_c); put("ycanal", yc, 3); put("Vcanal", Vc); put("Frcanal", Fr); put("BLcanal", BL)
put("Hcanal", math.ceil((yc + BL) / 0.05) * 0.05); put("hcanal", h_canal); put("Lcanal", S["L_canal"], 0)
put("Scanal", Sc, 3); put("nman", n, 3); put("ycero", y0, 3)
Lt = (B_d / 2 - b_c) / (2 * math.tan(math.radians(12.5)))
put("Ltrans", Lt, 1)

# ================================ 6. TUBERÍA FORZADA ================================
sig_y, sig_adm, k_sold, e_corr = 250e6, 0.60 * 250e6, 0.90, 2.0  # A36
put("sigy", sig_y / 1e6, 0); put("sigadm", sig_adm / 1e6, 0); put("ksold", k_sold); put("ecorr", e_corr, 1)
platinas = [6, 8, 10, 12, 14, 16, 18, 20, 22, 25, 28, 32]
T_cierre = 20.0; K_agua, E_acero = 2.07e9, 2.06e11
N_TRAMOS = 4
Z_cc = S["Z_cap"] - h_canal - S["h_desar"]


def espesores(D, Q):
    """Iteración celeridad-espesor; devuelve lista de tramos y ΔH."""
    e_med = 0.012
    for _ in range(5):
        a = 1425 / math.sqrt(1 + K_agua * D / (E_acero * e_med))
        Vv = Q / (math.pi * D ** 2 / 4)
        dH = 2 * S["L_tub"] * Vv / (g * T_cierre)
        tramos = []
        for i in range(N_TRAMOS):
            x1 = (i + 1) / N_TRAMOS
            z1 = Z_cc - x1 * (Z_cc - S["Z_cm"])
            Hs = Z_cc - z1; Ht = Hs + dH * x1
            p = rho * g * Ht
            e_calc = p * D / (2 * sig_adm * k_sold) * 1000 + e_corr
            e_min = max((D * 1000 + 508) / 400, 6.0)
            e_adop = next(t for t in platinas if t >= max(e_calc, e_min))
            tramos.append(dict(i=i + 1, x0=i * S["L_tub"] / N_TRAMOS, x1=x1 * S["L_tub"], z1=z1, Hs=Hs,
                               dHx=dH * x1, Ht=Ht, p=p / 1e6, ecalc=e_calc, emin=e_min, e=e_adop))
        e_med = np.mean([t["e"] for t in tramos]) / 1000
    return tramos, dH, a, e_med


def peso(D, tramos):
    return sum(math.pi * D * t["e"] / 1000 * (S["L_tub"] / N_TRAMOS) * 7850 for t in tramos) * 1.10  # +10% bridas, anillos


opt_D = []
for D_ in np.round(np.arange(0.90, 1.651, 0.05), 2):
    _, _, _, hf_, hm_, _ = friccion(Qd, D_)
    tr_, _, _, _ = espesores(D_, Qd)
    W = peso(D_, tr_)
    c_tub = W * E_["c_acero"] * crf
    E_sin = energia(Qd, 0.0)
    E_con = energia(Qd, (hf_ + hm_) / Qd ** 2)
    c_perd = (E_sin - E_con) * E_["precio"]
    opt_D.append((D_, hf_ + hm_, W / 1000, c_tub / 1e3, c_perd / 1e3, (c_tub + c_perd) / 1e3))
opt_D = pd.DataFrame(opt_D, columns=["D", "hL", "W", "ctub", "cperd", "ctot"])
D = float(opt_D.loc[opt_D.ctot.idxmin(), "D"])
tabla("optim_d", [("\\rowcolor{AzulFondo}" if abs(r.D - D) < 1e-6 else "") +
                  f"{r.D:.2f} & {r.hL:.2f} & {r.W:.1f} & {r.ctub:.1f} & {r.cperd:.1f} & {r.ctot:.1f} \\\\"
                  for _, r in opt_D.iterrows() if 1.0 <= r.D <= 1.6])
Vt, Re, f_sj, hf, hm, hv = friccion(Qd, D)
Hn = H_ini - hf - hm
D_teo = math.sqrt(4 * Qd / (math.pi * 3.5))
put("DV", D); put("Dteo", D_teo, 3); put("Vt", Vt); put("Atub", math.pi * D ** 2 / 4, 4); put("ReyV", Re, 0)
put("fSJ", f_sj, 4); put("hv", hv, 3); put("hf", hf); put("hm", hm, 3); put("sumK", sum(S["K"].values()))
put("Ltub", S["L_tub"], 0); put("epsmm", S["eps"] * 1000, 3); put("hdesar", S["h_desar"])
put("HnV", Hn); put("Hini", H_ini); put("perdTot", Hb - Hn); put("perdPct", (Hb - Hn) / Hb * 100, 1)
put("Zcc", Z_cc, 1)
nomK = dict(entrada="Entrada abocinada", rejilla="Rejilla fina", codos="Codos 45° (4 u)",
            valvula="Válvula de guardia (abierta)", bifurcacion="Bifurcación en Y", reduccion="Reducción a inyector")
tabla("perdidas_K", [f"{nomK[k]} & {v:.2f} & {v*hv:.3f} \\\\" for k, v in S["K"].items()]
      + ["\\midrule", f"\\textbf{{Total}} & \\textbf{{{sum(S['K'].values()):.2f}}} & \\textbf{{{hm:.3f}}} \\\\"])
tabla("salto", [f"Salto bruto $H_b$ & {Hb:.2f} \\\\", f"Pérdida en canal ($S\\cdot L$) & {-h_canal:.2f} \\\\",
                f"Desarenador y transiciones & {-S['h_desar']:.2f} \\\\", f"Fricción en tubería $h_f$ & {-hf:.2f} \\\\",
                f"Pérdidas locales $h_m$ & {-hm:.2f} \\\\", "\\midrule",
                f"\\rowcolor{{AzulFondo}}\\textbf{{Salto neto $H_n$}} & \\textbf{{{Hn:.2f}}} \\\\"])
tramos, dH, a_cel, e_med = espesores(D, Qd)
Wtub = peso(D, tramos)
put("espLista", " / ".join(str(t["e"]) for t in tramos))
put("acel", a_cel, 0); put("Tcierre", T_cierre, 0); put("dHmich", dH, 1); put("dHpct", dH / Hn * 100, 1)
put("Tc", 2 * S["L_tub"] / a_cel); put("emed", e_med * 1000, 1); put("Wtub", Wtub / 1000, 1)
Hs_max = Z_cc - S["Z_cm"]
put("Hsmax", Hs_max, 1); put("Hmax", Hs_max + dH, 1); put("pmax", rho * g * (Hs_max + dH) / 1e6, 3)
put("eminf", max((D * 1000 + 508) / 400, 6.0), 1)
put("eUlt", tramos[-1]["e"], 0); put("ecalcUlt", tramos[-1]["ecalc"], 2)
tabla("espesores", [f"{t['i']} & {t['x0']:.0f}--{t['x1']:.0f} & {t['z1']:.1f} & {t['Hs']:.1f} & {t['dHx']:.1f} & {t['Ht']:.1f} & "
                    f"{t['p']:.3f} & {t['ecalc']:.2f} & \\textbf{{{t['e']}}} \\\\" for t in tramos])
# Allievi
rho_al = a_cel * Vt / (2 * g * Hn); theta = a_cel * T_cierre / (2 * S["L_tub"])
put("rhoAl", rho_al, 3); put("thetaAl", theta, 2)
# apoyos y anclajes
sep_sill = 9.0; n_sill = math.floor(S["L_tub"] / sep_sill)
put("sepsill", sep_sill, 0); put("nsill", n_sill, 0)
dth = math.radians(15)
p_anc = rho * g * (Hs_max + dH)
F_anc = 2 * p_anc * (math.pi * D ** 2 / 4) * math.sin(dth / 2)
mu_f, gam_c = 0.50, 23.5e3
V_anc = F_anc / (mu_f * gam_c) * 1.5
put("Fanc", F_anc / 1e3, 0); put("Vanc", V_anc, 1); put("dth", 15, 0)


# ================================ 6b. CÁMARA DE CARGA ===============================
h_sum = 0.543 * Vt * math.sqrt(D)
Vol_cc = 60 * Qd
C_al, h_al = 2.0, 0.30
L_al = Qc / (C_al * h_al ** 1.5)
s_f, b_f, v_rf = 0.010, 0.025, 0.60
h_rf = beta * (s_f / b_f) ** (4 / 3) * v_rf ** 2 / (2 * g) * math.sin(math.radians(ang))
A_rf = Q_cap / (v_rf * b_f / (b_f + s_f))
put("hsum", h_sum); put("Volcc", Vol_cc, 0); put("Calv", C_al); put("halv", h_al); put("Lalv", L_al, 2)
put("Lalvc", math.ceil(L_al), 0); put("sfino", s_f * 1000, 0); put("bfino", b_f * 1000, 0); put("vrf", v_rf)
put("hrf", h_rf * 100, 2); put("Arf", A_rf, 2)

# ================================ 7. POTENCIA Y ENERGÍA =============================
Ph = rho * g * Qd * Hn / 1e3; Pe = Ph * eta_g
put("etaT", S["eta_t"]); put("etaG", S["eta_g"]); put("etaM", S["eta_m"]); put("etaGlob", eta_g, 3)
put("PhV", Ph, 0); put("PeV", Pe, 0); put("PeMW", Pe / 1e3, 2); put("PeUnid", Pe / 2, 0)
E_an, Pdia = energia(Qd, (hf + hm) / Qd ** 2, detalle=True)
FP = E_an / (Pe / 1e3 * 8760)
put("EanualV", E_an, 0); put("EanualGWh", E_an / 1e3, 2); put("FPV", FP * 100, 1); put("HorasEq", E_an / (Pe / 1e3), 0)
df["P"] = Pdia; df["E"] = Pdia * 24 / 1e3
df["Qt"] = np.minimum(df.Qdisp, Qd)
Em = df.groupby(["anio", "mes"]).agg(Qt=("Qt", "mean"), P=("P", "mean"), E=("E", "sum")).groupby("mes").mean()
tabla("energia", [f"{MESES[m-1]} & {Em.loc[m,'Qt']:.2f} & {num(Em.loc[m,'P'],0)} & {num(Em.loc[m,'E'],0)} \\\\" for m in range(1, 13)]
      + ["\\midrule", f"\\textbf{{Total anual}} & -- & -- & \\textbf{{{num(E_an,0)}}} \\\\"])
E_firme = qp(Pdia, 90)
put("Pfirme", E_firme, 0)
Ingreso = E_an * E_["precio"]
put("IngresoV", Ingreso / 1e6, 2)

# ================================ 8. TURBINA ========================================
Pt_u = rho * g * (Qd / 2) * Hn * S["eta_t"] / 1e3; P_cv = Pt_u * 1.36
c1 = 0.98 * math.sqrt(2 * g * Hn); u = 0.46 * c1
cand = []
for polos in [6, 8, 10, 12, 14, 16, 18]:
    nn = 120 * S["f"] / polos; ns = nn * math.sqrt(P_cv) / Hn ** 1.25
    for z in [1, 2, 4, 6]:
        dj = math.sqrt(4 * (Qd / 2 / z) / (math.pi * c1)); Dp = 60 * u / (math.pi * nn)
        cand.append(dict(polos=polos, n=nn, z=z, ns=ns, nsj=ns / math.sqrt(z), dj=dj, Dp=Dp, m=Dp / dj))
cand = pd.DataFrame(cand)
ok = cand[(cand.z <= 2) & (cand.nsj.between(12, 28)) & (cand.m.between(10, 30))]   # eje horizontal: máx. 2 inyectores
sel = ok.sort_values(["n", "z"], ascending=[False, False]).iloc[0]                     # mayor velocidad; a igual n, más inyectores
tabla("turbina", [("\\rowcolor{AzulFondo}" if (r.polos == sel.polos and r.z == sel.z) else "") +
                  f"{int(r.polos)} & {r.n:.0f} & {int(r.z)} & {r.ns:.1f} & {r.nsj:.1f} & {r.dj*1000:.0f} & {r.Dp:.3f} & {r.m:.1f} & "
                  + ("\\textbf{Elegida}" if (r.polos == sel.polos and r.z == sel.z) else ("Cumple" if (12 <= r.nsj <= 28 and 10 <= r.m <= 30) else "No")) + " \\\\"
                  for _, r in cand[cand.polos.isin([10, 12, 14, 16, 18]) & cand.z.isin([1, 2, 4])].iterrows()])
dj = sel.dj; Dp = sel.Dp
Bc, Lc, Tc_, ncuch = 3.2 * dj, 2.8 * dj, 0.95 * dj, math.ceil(0.5 * Dp / dj + 15)
Da = Dp + 2 * (0.6 * Lc)
put("PtUnid", Pt_u, 0); put("PcvUnid", P_cv, 0); put("cuno", c1); put("uper", u); put("nsel", sel.n, 0)
put("polos", sel.polos, 0); put("zsel", sel.z, 0); put("nssel", sel.ns, 1); put("nsjsel", sel.nsj, 1)
put("djsel", dj * 1000, 0); put("Dpsel", Dp, 3); put("msel", sel.m, 1); put("nemb", sel.n * 1.8, 0)
put("Bcuch", Bc * 1000, 0); put("Lcuch", Lc * 1000, 0); put("Tcuch", Tc_ * 1000, 0); put("ncuch", ncuch, 0)
put("Dext", Da, 3); put("Qjet", Qd / 2 / sel.z, 3)
# nivel de descarga a Q100 y cota de eje
y_desc = brentq(lambda yy: (1 / S["n_rio"]) * S["B_rio"] * yy * (S["B_rio"] * yy / (S["B_rio"] + 2 * yy)) ** (2 / 3)
                * S["S_rio"] ** 0.5 - Q100, 0.05, 10)
NAME_desc = S["Z_lecho_desc"] + y_desc
put("ydesc", y_desc, 2); put("NAMEdesc", NAME_desc, 2); put("Zlecho", S["Z_lecho_desc"], 1)
put("revancha", S["Z_cm"] - NAME_desc, 2)

# ================================ 9. GENERADOR ======================================
Pe_u = Pe / 2; Sg = Pe_u / S["fp"]; Sg_nom = math.ceil(Sg / 250) * 250
Ig = Sg_nom * 1e3 / (math.sqrt(3) * S["V_gen"])
Tw = S["L_tub"] * Vt / (g * Hn)
omega = 2 * math.pi * sel.n / 60
Ta_req = 4 * Tw
J_req = Ta_req * Pe_u * 1e3 / omega ** 2
GD2 = 4 * J_req
put("Sgen", Sg, 0); put("SgenNom", Sg_nom, 0); put("Igen", Ig, 0); put("fpV", S["fp"]); put("Vgen", S["V_gen"] / 1e3, 1)
put("Tw", Tw, 2); put("Tareq", Ta_req, 2); put("omegaV", omega, 2); put("Jreq", J_req / 1e3, 2); put("GDdos", GD2 / 1e3, 1)
put("Stot", 2 * Sg_nom, 0)

# ================================ 10. TRANSFORMADOR =================================
std = [2500, 3150, 4000, 5000, 6300, 7500, 8000, 10000, 12500, 16000]
S_T = next(s for s in std if s >= 2 * Sg_nom)
I_T1 = S_T * 1e3 / (math.sqrt(3) * S["V_gen"]); I_T2 = S_T * 1e3 / (math.sqrt(3) * S["V_lin"])
put("STrafo", S_T / 1e3, 1); put("ITbt", I_T1, 0); put("ITat", I_T2, 0); put("Vlin", S["V_lin"] / 1e3, 1)
put("Ilin", I_T2, 0)

# ================================ 11. CORTOCIRCUITO =================================
Sb = 100e6; Scc_red = 300e6
xd2, ut, x_lt, r_lt = 0.18, 0.08, 0.45, 0.276
Zb60 = S["V_lin"] ** 2 / Sb
x_red = Sb / Scc_red; x_l = x_lt * S["L_lt"] / Zb60; x_t = ut * Sb / S_T / 1e3
x_g = xd2 * Sb / (Sg_nom * 1e3)
x_gp = x_g / 2
xr_bus = x_red + x_l + x_t
x_eq66 = 1 / (1 / x_gp + 1 / xr_bus)
Ib66 = Sb / (math.sqrt(3) * S["V_gen"])
Icc66 = Ib66 / x_eq66
x_eq60 = 1 / (1 / (x_red) + 1 / (x_l + x_t + x_gp))
x_eq60_set = 1 / (1 / x_red + 1 / (x_l + x_t + x_gp))
# falla en barra 60 kV de la central (salida de línea)
x_eq60c = 1 / (1 / (x_red + x_l) + 1 / (x_t + x_gp))
Ib60 = Sb / (math.sqrt(3) * S["V_lin"]); Icc60 = Ib60 / x_eq60c
ip66 = math.sqrt(2) * 1.8 * Icc66
put("Sccred", Scc_red / 1e6, 0); put("xred", x_red, 4); put("xlt", x_l, 4); put("xtr", x_t, 4); put("xgen", x_g, 4)
put("xgp", x_gp, 4); put("xeqsseis", x_eq66, 4); put("Ibsseis", Ib66 / 1e3, 3); put("Iccsseis", Icc66 / 1e3, 2)
put("Sccsseis", Sb / x_eq66 / 1e6, 1); put("ipsseis", ip66 / 1e3, 1); put("xeqsesenta", x_eq60c, 4)
put("Ibsesenta", Ib60 / 1e3, 3); put("Iccsesenta", Icc60 / 1e3, 2); put("Zbsesenta", Zb60, 1)
put("xdpp", xd2); put("ucc", ut * 100, 0); put("xlkm", x_lt); put("rlkm", r_lt, 3)

# ================================ 12. CONDUCTORES ===================================
I_dis = 1.25 * Ig; amp_400, fc_cab = 715.0, 0.90
put("Idiscab", I_dis, 0); put("ampcab", amp_400, 0); put("fccab", fc_cab); put("ampcorr", amp_400 * fc_cab, 0)
L_cab = 0.060; r_cab, x_cab = 0.0601, 0.10
dv_cab = math.sqrt(3) * Ig * L_cab * (r_cab * S["fp"] + x_cab * math.sin(math.acos(S["fp"]))) / S["V_gen"] * 100
put("dvcab", dv_cab, 3)
I_lt = Pe * 1e3 / (math.sqrt(3) * S["V_lin"] * S["fp"])
sinp = math.sin(math.acos(S["fp"]))
dv_lt = math.sqrt(3) * I_lt * S["L_lt"] * (r_lt * S["fp"] + x_lt * sinp) / S["V_lin"] * 100
Perd_lt = 3 * I_lt ** 2 * r_lt * S["L_lt"] / 1e3
put("Ilt", I_lt, 1); put("dvlt", dv_lt, 2); put("Perdlt", Perd_lt, 1); put("Perdltpct", Perd_lt / Pe * 100, 2)
put("ampAAAC", 340, 0)

# ================================ 13. PUESTA A TIERRA (IEEE 80) =====================
rho_s, rho_g, h_s = 3000.0, 200.0, 0.10
Lx, Ly, Dm, h_m, d_c = 32.0, 24.0, 4.0, 0.60, 0.0105  # 70 mm2 Cu
nx, ny = int(Lx / Dm) + 1, int(Ly / Dm) + 1
Lc_ = nx * Ly + ny * Lx; n_rod, L_rod = 8, 2.4; LR = n_rod * L_rod
A_m = Lx * Ly; Lp = 2 * (Lx + Ly)
Rg = rho_g * (1 / (Lc_ + LR) + 1 / math.sqrt(20 * A_m) * (1 + 1 / (1 + h_m * math.sqrt(20 / A_m))))
t_f = 0.5
Cs = 1 - 0.09 * (1 - rho_g / rho_s) / (2 * h_s + 0.09)
E_toque = (1000 + 1.5 * Cs * rho_s) * 0.116 / math.sqrt(t_f)
E_paso = (1000 + 6 * Cs * rho_s) * 0.116 / math.sqrt(t_f)
I_f1 = 0.9 * Icc60; Sf, Df = 0.6, 1.0
Ig_ = I_f1 * Sf * Df
GPR = Ig_ * Rg
na = 2 * Lc_ / Lp; nb = math.sqrt(Lp / (4 * math.sqrt(A_m))); n_ef = na * nb
Kh = math.sqrt(1 + h_m / 1.0); Kii = 1.0
Km = 1 / (2 * math.pi) * (math.log(Dm ** 2 / (16 * h_m * d_c) + (Dm + 2 * h_m) ** 2 / (8 * Dm * d_c) - h_m / (4 * d_c))
                          + Kii / Kh * math.log(8 / (math.pi * (2 * n_ef - 1))))
Ki = 0.644 + 0.148 * n_ef
LM = Lc_ + (1.55 + 1.22 * L_rod / math.sqrt(Lx ** 2 + Ly ** 2)) * LR
Em_ = rho_g * Ig_ * Km * Ki / LM
Ks = 1 / math.pi * (1 / (2 * h_m) + 1 / (Dm + h_m) + 1 / Dm * (1 - 0.5 ** (n_ef - 2)))
LS = 0.75 * Lc_ + 0.85 * LR
Es_ = rho_g * Ig_ * Ks * Ki / LS
for k, v, d in [("rhog", rho_g, 0), ("rhos", rho_s, 0), ("hs", h_s, 2), ("Lx", Lx, 0), ("Ly", Ly, 0), ("Dmalla", Dm, 0),
                ("hmalla", h_m, 2), ("Lcond", Lc_, 0), ("nrod", n_rod, 0), ("Lrod", L_rod, 1), ("Amalla", A_m, 0),
                ("Rg", Rg, 2), ("Cs", Cs, 3), ("Etoque", E_toque, 0), ("Epaso", E_paso, 0), ("Iuno", I_f1 / 1e3, 2),
                ("Igmalla", Ig_ / 1e3, 3), ("GPR", GPR, 0), ("nef", n_ef, 2), ("Km", Km, 3), ("Ki", Ki, 3),
                ("LM", LM, 0), ("Emalla", Em_, 0), ("Ks", Ks, 3), ("LS", LS, 0), ("Espaso", Es_, 0), ("tf", t_f, 1)]:
    put(k, v, d)
put("okToque", "CUMPLE" if Em_ < E_toque else "NO CUMPLE"); put("okPaso", "CUMPLE" if Es_ < E_paso else "NO CUMPLE")

# ================================ 14. SERVICIOS AUXILIARES ==========================
cargas = [("Bombas de lubricación y refrigeración (2 grupos)", 2, 7.5, 0.8), ("Unidad hidráulica de regulación (2)", 2, 5.5, 0.6),
          ("Puente grúa 20 t", 1, 15.0, 0.3), ("Compuertas y válvulas motorizadas", 1, 11.0, 0.3),
          ("Iluminación y tomacorrientes", 1, 12.0, 0.8), ("Ventilación y calefacción", 1, 10.0, 0.7),
          ("Cargador–rectificador de baterías", 1, 8.0, 1.0), ("Bocatoma y desarenador (compuertas, iluminación)", 1, 10.0, 0.4),
          ("Talleres y oficinas", 1, 8.0, 0.6)]
P_ss = sum(q * p * fd for _, q, p, fd in cargas)
S_ss = P_ss / 0.85 * 1.25
S_ss_std = next(s for s in [50, 75, 100, 160, 250] if s >= S_ss)
tabla("ssaa", [f"{d} & {q} & {p:.1f} & {fd:.1f} & {q*p*fd:.1f} \\\\" for d, q, p, fd in cargas]
      + ["\\midrule", f"\\textbf{{Demanda máxima}} & & & & \\textbf{{{P_ss:.1f}}} \\\\"])
put("Pss", P_ss, 1); put("Sss", S_ss, 1); put("Sssstd", S_ss_std, 0)
# baterías 110 Vdc, 4 h de respaldo
cargas_dc = 1.8 + 1.2 + 0.8  # kW: protecciones/SCADA, disparos, iluminación de emergencia
Ah = cargas_dc * 1e3 / 110 * 4 * 1.25 / 0.8
put("Pdc", cargas_dc, 1); put("Ahbat", Ah, 0); put("Ahstd", next(a for a in [100, 150, 200, 250, 300] if a >= Ah), 0)

# ================================ 15. MERCADO ELÉCTRICO =============================
pob17, tc = 56720, -0.009
hog_pp, coef_el, cons_m, fc = 3.5, 0.85, 40.0, 0.40
anios_p = list(range(2027, 2047, 2))
filas = []
dem_rows = []
for a in range(2027, 2047):
    pob = pob17 * (1 + tc) ** (a - 2017)
    hog = pob / hog_pp
    cl = hog * min(0.98, coef_el + 0.005 * (a - 2027))
    cons_u = cons_m * (1.03) ** (a - 2027)
    Eres = cl * cons_u * 12 / 1e6
    Eot = Eres * 0.45
    Et = Eres + Eot
    MD = Et * 1e3 / (8760 * fc)
    dem_rows.append((a, pob, cl, Et, MD))
    if a in anios_p:
        filas.append(f"{a} & {num(pob,0)} & {num(cl,0)} & {cons_u:.1f} & {Et:.2f} & {MD:.2f} & {E_an/1e3/Et:.0f} \\\\")
tabla("demanda", filas)
dem = pd.DataFrame(dem_rows, columns=["a", "pob", "cl", "E", "MD"])
put("demEini", dem.E.iloc[0], 2); put("demEfin", dem.E.iloc[-1], 2); put("demMDfin", dem.MD.iloc[-1], 2)
put("demMDini", dem.MD.iloc[0], 2); put("excedente", (E_an / 1e3 - dem.E.iloc[-1]), 1)
put("pobSandia", pob17, 0)


# ================================ 15b. INGRESOS (sensibilidad) =======================
fil = []
for pr in [40.0, 45.0, 50.0, 56.5, 60.0, 65.0]:
    ing = E_an * pr
    fil.append(("\\rowcolor{AzulFondo}" if pr == E_["precio"] else "") + f"{pr:.1f} & {ing/1e6:.2f} & {ing/1e6*E_['vida']:.1f} \\\\")
tabla("ingresos", fil)
fe_co2 = 0.40
put("feco", fe_co2, 2); put("COdos", E_an * fe_co2, 0)

# ================================ FIGURAS ===========================================
x = np.arange(12)
fig, ax = plt.subplots(figsize=(7, 3.3))
ax.fill_between(x, p10.values, p90.values, color=AZ2, alpha=0.18, label="Rango diario p10–p90")
ax.plot(x, est["mean"].values, "-o", color=AZ, lw=2, ms=4, label="Caudal medio mensual")
ax.plot(x, Qeco_mes.values, "--", color=VER, lw=1.5, label="Caudal ecológico (10 %)")
ax.axhline(Qd, color=ROJ, lw=1.5, label=f"$Q_d$ = {Qd:.2f} m³/s")
ax.set_xticks(x, MESES); ax.set_ylabel("Caudal (m³/s)"); ax.legend(fontsize=8, ncol=2, frameon=False)
fig.tight_layout(); fig.savefig(FIG / "hidrograma.pdf"); plt.close(fig)

fig, ax = plt.subplots(figsize=(7, 3.6))
p1, s1 = fdc(df.Q_m3s); p2, s2 = fdc(df.Qdisp)
ax.plot(p1, s1, color=AZ, lw=2, label="Caudal natural (diario)")
ax.plot(p2, s2, color=AZ2, lw=1.4, ls="--", label="Caudal disponible (natural − ecológico)")
ax.fill_between(p2, 0, np.minimum(s2, Qd), color=AMB, alpha=0.25, label="Volumen turbinable")
ax.axhline(Qd, color=ROJ, lw=1.3)
ax.annotate(f"$Q_d$ = {Qd:.2f} m³/s ({pexc:.0f} % de excedencia)", (pexc, Qd), xytext=(pexc + 12, Qd * 2.3),
            arrowprops=dict(arrowstyle="->", color=ROJ), color=ROJ, fontsize=9)
ax.set_xlabel("Porcentaje del tiempo igualado o excedido (%)"); ax.set_ylabel("Caudal (m³/s)")
ax.set_xlim(0, 100); ax.set_ylim(0, 30); ax.legend(fontsize=8, frameon=False)
fig.tight_layout(); fig.savefig(FIG / "curva_duracion.pdf"); plt.close(fig)

fig, ax = plt.subplots(figsize=(7, 3.4))
ax.plot(curva.Qd, curva.VAN / 1e6, color=AZ, lw=2, label="VAN (MUS$)")
ax.axvspan(lo, hi, color=GR, alpha=0.12, label="Rango admisible Q$_{60}$–Q$_{20}$")
ax.axvline(Qd, color=ROJ, lw=1.2); ax.set_xlabel("Caudal de diseño $Q_d$ (m³/s)"); ax.set_ylabel("VAN (millones US$)", color=AZ)
ax2 = ax.twinx(); ax2.plot(curva.Qd, curva.FP * 100, color=AMB, lw=1.5, ls="--"); ax2.set_ylabel("Factor de planta (%)", color=AMB)
ax2.grid(False); ax2.spines["right"].set_visible(True); ax.legend(fontsize=8, frameon=False, loc="lower center")
fig.tight_layout(); fig.savefig(FIG / "optim_qd.pdf"); plt.close(fig)

fig, ax = plt.subplots(figsize=(7, 3.3))
ax.plot(opt_D.D, opt_D.ctub, "-o", ms=3, color=AZ, label="Costo anual de la tubería")
ax.plot(opt_D.D, opt_D.cperd, "-s", ms=3, color=AMB, label="Costo anual de energía perdida")
ax.plot(opt_D.D, opt_D.ctot, "-", lw=2.2, color=ROJ, label="Costo total")
ax.axvline(D, color=ROJ, ls=":"); ax.set_xlabel("Diámetro (m)"); ax.set_ylabel("Miles de US$/año")
ax.legend(fontsize=8, frameon=False); fig.tight_layout(); fig.savefig(FIG / "optim_d.pdf"); plt.close(fig)

Lh = math.sqrt(S["L_tub"] ** 2 - (Z_cc - S["Z_cm"]) ** 2)
x_cc = S["L_canal"] + 120; x_cm = x_cc + Lh
fig, ax = plt.subplots(figsize=(7.2, 3.6))
xs = [0, 120, x_cc, x_cm, x_cm + 80]; zs = [S["Z_cap"], S["Z_cap"] - 0.15, Z_cc, S["Z_cm"], S["Z_cm"] - 3]
xt = np.linspace(-50, x_cm + 150, 200)
ter = np.interp(xt, [-50, 0, 1500, x_cc, x_cc + Lh * 0.5, x_cm, x_cm + 150], [3255, 3248, 3252, 3246, 3090, 2945, 2935]) + 4 * np.sin(xt / 180)
ax.fill_between(xt, 2900, ter, color="#d6c7a1", alpha=0.45, label="Terreno (esquemático)")
ax.plot(xt, np.interp(xt, [-50, x_cm + 150], [3241, 2930]), color=AZ2, lw=1, ls=":", label="Cauce río Sandia")
ax.plot(xs[:3], zs[:3], color=AZ, lw=2.2, label="Canal"); ax.plot(xs[2:4], zs[2:4], color=ROJ, lw=2.6, label="Tubería forzada")
ax.plot(xs[3:], zs[3:], color=VER, lw=2, label="Descarga")
for xx, zz, t in [(0, S["Z_cap"], "Captación"), (x_cc, Z_cc, "Cámara de carga"), (x_cm, S["Z_cm"], "Casa de máquinas")]:
    ax.plot(xx, zz, "s", color="k", ms=5)
    ax.annotate(f"{t}\n{zz:.1f}", (xx, zz), xytext=(xx - 380 if t.startswith("Casa") else xx + 40, zz + 20), fontsize=7.5)
ax.set_xlabel("Progresiva (m)"); ax.set_ylabel("Cota (m s.n.m.)"); ax.set_ylim(2900, 3300); ax.legend(fontsize=7, frameon=False, loc="lower left")
fig.tight_layout(); fig.savefig(FIG / "perfil_longitudinal.pdf"); plt.close(fig)
put("Lhtub", Lh, 0); put("Lconduccion", x_cm, 0)

fig, ax = plt.subplots(figsize=(7, 3.4))
xx = np.linspace(0, S["L_tub"], 100); Hs_x = (Z_cc - S["Z_cm"]) * xx / S["L_tub"]
ax.plot(xx, Hs_x, color=AZ, lw=2, label="Presión estática (m)")
ax.plot(xx, Hs_x + dH * xx / S["L_tub"], color=ROJ, lw=2, label="Estática + sobrepresión (m)")
ax.set_xlabel("Longitud de tubería desde la cámara de carga (m)"); ax.set_ylabel("Carga de presión (m)")
ax2 = ax.twinx()
for t in tramos:
    ax2.hlines(t["e"], t["x0"], t["x1"], color=VER, lw=3)
ax2.set_ylabel("Espesor adoptado (mm)", color=VER); ax2.set_ylim(0, 30); ax2.grid(False); ax2.spines["right"].set_visible(True)
ax.legend(fontsize=8, frameon=False, loc="upper left"); fig.tight_layout(); fig.savefig(FIG / "presiones.pdf"); plt.close(fig)

fig, ax = plt.subplots(figsize=(6.4, 4.6))
zonas = {"Pelton": ([0.05, 0.05, 2, 20, 20, 3], [70, 1000, 1500, 1500, 300, 70], AZ),
         "Francis": ([0.3, 0.3, 4, 100, 100, 20], [10, 200, 700, 400, 30, 10], AMB),
         "Kaplan / Hélice": ([1, 1, 15, 100, 100, 20], [2, 20, 70, 50, 2, 2], VER),
         "Michell–Banki": ([0.03, 0.03, 0.6, 9, 9], [2, 200, 200, 30, 2], GR)}
for nom, (qq, hh, c) in zonas.items():
    ax.add_patch(Polygon(list(zip(qq, hh)), closed=True, fc=c, alpha=0.18, ec=c, lw=1.2))
    ax.text(np.exp(np.mean(np.log(qq))), np.exp(np.mean(np.log(hh))), nom, color=c, ha="center", va="center", fontsize=9, weight="bold")
ax.plot(Qd / 2, Hn, "*", color=ROJ, ms=16, mec="k")
ax.annotate(f"Proyecto: {Qd/2:.2f} m³/s por unidad\n$H_n$ = {Hn:.0f} m", (Qd / 2, Hn), xytext=(Qd, Hn * 2.0), arrowprops=dict(arrowstyle="->"), fontsize=8.5)
ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlim(0.02, 200); ax.set_ylim(1.5, 2000)
ax.set_xlabel("Caudal por unidad (m³/s)"); ax.set_ylabel("Salto neto (m)")
fig.tight_layout(); fig.savefig(FIG / "abaco_turbinas.pdf"); plt.close(fig)

fig, ax = plt.subplots(figsize=(7, 3.0))
ax.bar(x, [Em.loc[m, "E"] for m in range(1, 13)], color=AZ, alpha=0.85)
ax.set_xticks(x, MESES); ax.set_ylabel("Energía media (MWh/mes)")
fig.tight_layout(); fig.savefig(FIG / "energia_mensual.pdf"); plt.close(fig)

fig, ax = plt.subplots(figsize=(7, 3.2))
ax.bar(dem.a, dem.E, color=AZ2, alpha=0.8, label="Demanda estimada prov. Sandia (GWh)")
ax.axhline(E_an / 1e3, color=ROJ, lw=2, label=f"Producción de la central ({E_an/1e3:.1f} GWh)")
ax.set_yscale("log"); ax.set_ylabel("GWh/año (escala log)"); ax.legend(fontsize=8, frameon=False)
fig.tight_layout(); fig.savefig(FIG / "mercado.pdf"); plt.close(fig)

with open(RES / "valores.tex", "w") as fh:
    fh.write("% Generado por calc/calculos.py — no editar a mano\n")
    for k, v in V.items():
        fh.write(f"\\newcommand{{\\{k}}}{{{v}}}\n")

print(f"Qd={Qd} ({pexc:.0f}%)  D={D}  Hn={Hn:.2f}  Pe={Pe:.0f} kW  E={E_an:.0f} MWh  FP={FP*100:.1f}%")
print(f"turbina n={sel.n} z={sel.z} m={sel.m:.1f}; Q100={Q100:.1f}; Hd={Hd:.2f}; bvent={b_vent_c}")
print(f"esp={[t['e'] for t in tramos]} dH={dH:.1f} W={Wtub/1000:.1f} t; Icc6.6={Icc66/1e3:.2f} kA Icc60={Icc60/1e3:.2f}")
print(f"Rg={Rg:.2f} Em={Em_:.0f}/{E_toque:.0f} Es={Es_:.0f}/{E_paso:.0f}; SSAA {P_ss:.0f} kW -> {S_ss_std} kVA; dvLT={dv_lt:.2f}%")
print(f"demanda {dem.E.iloc[0]:.2f}->{dem.E.iloc[-1]:.2f} GWh; MD {dem.MD.iloc[-1]:.2f} MW; Ta req {Ta_req:.2f}s J={J_req/1e3:.1f} t m2")

# ================================ EXPORTAR RESULTADOS (JSON) =========================
import json
R = dict(Qd=Qd, Qcap=Q_cap, Qc=Qc, Q100=Q100, D=D, L_tub=S["L_tub"], Lh_tub=Lh, Z_cap=S["Z_cap"], Z_cc=Z_cc,
         Z_cm=S["Z_cm"], tramos=tramos, n_sill=n_sill, sep_sill=sep_sill, B_rio=S["B_rio"], P_barr=P_barr, Hd=Hd,
         Lpoza=Lpoza, y2=y2, b_vent=b_vent_c, b_limp=b_limp, B_d=B_d, L_d=L_d, h_d=h_d, b_c=b_c, H_canal=math.ceil((yc + BL) / 0.05) * 0.05,
         L_canal=S["L_canal"], L_alv=math.ceil(L_al), Vol_cc=Vol_cc, Pe=Pe, Hn=Hn, Hb=Hb, Sg_nom=Sg_nom, S_T=S_T / 1e3,
         E_an=E_an, FP=FP, L_lt=S["L_lt"], Lx=Lx, Ly=Ly, Dm=Dm, n_rod=n_rod, L_rod=L_rod, Lcond=Lc_, Wtub=Wtub,
         V_anc=V_anc, S_ss=S_ss_std, Ah=next(a for a in [100, 150, 200, 250, 300] if a >= Ah), crf=crf, precio=E_["precio"],
         tasa=E_["tasa"], vida=E_["vida"], om=E_["om"], n_turb=sel.n, Dp=Dp, x_cc=x_cc, x_cm=x_cm,
         lat_cap=S["lat_cap"], lon_cap=S["lon_cap"], lat_cm=S["lat_cm"], lon_cm=S["lon_cm"], V_gen=S["V_gen"], V_lin=S["V_lin"],
         z_iny=int(sel.z), polos=int(sel.polos), dj=dj, c1=c1, u=u, Pt_u=Pt_u, ns=sel.ns, eta_t=S["eta_t"], eta_g=S["eta_g"],
         eta_m=S["eta_m"], Vt=Vt, Tw=Tw, Ta_req=Ta_req, J_req=J_req, GD2=GD2, NAME_desc=NAME_desc, Z_lecho=S["Z_lecho_desc"],
         y_desc=y_desc, Ig=Ig, fp=S["fp"], dH=dH, T_cierre=T_cierre, Q_jet=Qd / 2 / sel.z, h_canal=h_canal, Lt_trans=Lt,
         h_sum=h_sum, y1=y1, Fr1=Fr1, yc=yc, BL=BL, B_d_nave=B_d / 2, Hsmax=Hs_max, emin=max((D * 1000 + 508) / 400, 6.0))
with open(RES / "resultados.json", "w") as fh:
    json.dump(R, fh, indent=1, default=float)
