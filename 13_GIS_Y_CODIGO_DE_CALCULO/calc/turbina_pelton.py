"""
VOL. 05-B — DISEÑO DE LA TURBINA PELTON Y SELECCIÓN DE TURBOMÁQUINAS
PCH Inambari–Limbani (Puno) — Curso Centrales Hidroeléctricas, UNA Puno – EPIME

Lee  : resultados/resultados.json (de calculos.py) y datos/caudales_diarios.csv
Salida: resultados/valores3.tex (macros), resultados/tab_t_*.tex, resultados/turbina.json, figuras/t_*.pdf

Contenido:
  1. Velocidades específicas (ns, nq, nQE, Ω) y verificación de rangos
  2. Matriz de selección del tipo de turbina y verificación de cavitación de la alternativa Francis
  3. Número de unidades (energía con la serie diaria y costo relativo)
  4. Triángulos de velocidad, Euler, rendimiento hidráulico
  5. Dimensionamiento del rodete y de las cucharas
  6. Inyector (tobera–aguja), ley de apertura y servomotor
  7. Fuerzas, par, eje (ASME), cojinetes y velocidad crítica
  8. Curvas características, diagrama de colina, sobrevelocidad
Los coeficientes empíricos adoptados se declaran en el bloque PARÁMETROS DE DISEÑO.
"""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Arc

BASE = Path(__file__).resolve().parent.parent
RES, FIG = BASE / "resultados", BASE / "figuras"
R = json.load(open(RES / "resultados.json"))
plt.rcParams.update({"font.family": "serif", "font.size": 9.5, "axes.grid": True, "grid.alpha": 0.3,
                     "axes.spines.top": False, "axes.spines.right": False})
AZ, AZ2, AMB, ROJ, VER, GR, MOR = "#0B3D91", "#1E88E5", "#FF8F00", "#C62828", "#2E7D32", "#6b7280", "#6A1B9A"
g, rho = 9.81, 1000.0
V = {}


def put(k, v, d=2):
    V[k] = v if isinstance(v, str) else f"{v:,.{d}f}".replace(",", "\\,")


def tabla(nombre, filas):
    with open(RES / f"tab_t_{nombre}.tex", "w") as fh:
        fh.write("\n".join(filas) + "\n\\bottomrule\n")


# ================================ PARÁMETROS DE DISEÑO ==============================
Qd, Hn, Hb = R["Qd"], R["Hn"], R["Hb"]
N_UNID, Z_JET = 2, int(R["z_iny"])
EJE = "vertical" if Z_JET > 2 else "horizontal"
n = R["n_turb"]                 # rpm (velocidad sincrónica seleccionada en calculos.py)
kc = 0.98                       # coeficiente de velocidad de la tobera
ku = 0.46                       # relación u/c1 de diseño
psi = 0.92                      # coeficiente de pérdida por fricción en la cuchara (w2 = psi·w1)
beta2 = 12.0                    # ángulo de salida del agua en la cuchara (°) -> desviación 168°
eta_mec = 0.985                 # rendimiento mecánico (cojinetes, ventilación)
f_sm = 60.0                     # frecuencia (Hz)
Cc = 0.90                       # coeficiente de contracción del chorro a la salida de la tobera
alfa_aguja = 50.0               # ángulo total de la punta de la aguja (°)
r_dt = 1.25                     # d_tobera / d_chorro
p_aceite = 6.0e6                # presión del sistema oleohidráulico (Pa)
T_cierre = 20.0                 # tiempo de cierre de agujas (s)
t_defl = 2.0                    # tiempo de actuación del deflector (s)
H_ini = Hb - 3.2 - 0.3
kloss = (H_ini - Hn) / Qd ** 2
Qu = Qd / N_UNID
Qj = Qu / Z_JET
omega = 2 * math.pi * n / 60
nrps = n / 60
p_pol = round(120 * f_sm / n)
put("Tn", n, 1); put("Teje", EJE); put("Tzjet", Z_JET, 0); put("Tpolos", p_pol, 0); put("Tomega", omega, 3); put("TQu", Qu, 3); put("TQj", Qj, 3); put("THn", Hn, 2)
put("Tkc", kc); put("Tku", ku); put("Tpsi", psi); put("Tbeta", beta2, 0); put("Tetamec", eta_mec, 3)
put("Tkloss", kloss, 4); put("THini", H_ini, 2)

# ================================ 1. VELOCIDADES ESPECÍFICAS ========================
c1 = kc * math.sqrt(2 * g * Hn)
u = ku * c1
D = 60 * u / (math.pi * n)
eta_h = 2 * kc ** 2 * ku * (1 - ku) * (1 + psi * math.cos(math.radians(beta2)))
eta_t = eta_h * eta_mec
Pt = rho * g * Qu * Hn * eta_t / 1e3              # kW al eje por unidad
Pcv = Pt * 1.36
ns_cv = n * math.sqrt(Pcv) / Hn ** 1.25
ns_kw = n * math.sqrt(Pt) / Hn ** 1.25
nq = n * math.sqrt(Qu) / Hn ** 0.75
E = g * Hn
nQE = nrps * math.sqrt(Qu) / E ** 0.75
nQE_j = nrps * math.sqrt(Qj) / E ** 0.75
Om = omega * math.sqrt(Qu) / E ** 0.75
for k, v, d in [("Tcuno", c1, 2), ("Tu", u, 2), ("TD", D, 3), ("Tetah", eta_h, 4), ("Tetat", eta_t, 4), ("TPt", Pt, 0),
                ("TPcv", Pcv, 0), ("Tnscv", ns_cv, 1), ("Tnscvj", ns_cv / math.sqrt(Z_JET), 1), ("Tnskw", ns_kw, 1),
                ("Tnskwj", ns_kw / math.sqrt(Z_JET), 1), ("Tnq", nq, 2), ("Tnqj", n * math.sqrt(Qj) / Hn ** 0.75, 2),
                ("TnQE", nQE, 4), ("TnQEj", nQE_j, 4), ("TOm", Om, 3), ("TE", E, 1)]:
    put(k, v, d)
put("TnQEmin", 0.005 * math.sqrt(Z_JET), 4); put("TnQEmax", 0.025 * math.sqrt(Z_JET), 4)

# ================================ 2. SELECCIÓN DEL TIPO =============================
crit = [("Adecuación al rango $H$--$Q$", 0.25, [5, 3, 4, 1]),
        ("Rendimiento máximo", 0.20, [4, 3, 5, 2]),
        ("Rendimiento a carga parcial (estiaje)", 0.20, [5, 4, 2, 4]),
        ("Tolerancia a sedimentos", 0.15, [4, 4, 2, 4]),
        ("Obra civil (sumergencia, excavación)", 0.10, [5, 5, 3, 5]),
        ("Mantenimiento y costo", 0.10, [4, 4, 3, 5])]
tot = np.zeros(4)
fil = []
for nom, w, sc in crit:
    tot += w * np.array(sc)
    fil.append(f"{nom} & {w:.2f} & " + " & ".join(str(x) for x in sc) + " \\\\")
fil += ["\\midrule", "\\rowcolor{AzulFondo}\\textbf{Puntaje ponderado} & 1.00 & " + " & ".join(f"\\textbf{{{x:.2f}}}" if i == 0 else f"{x:.2f}" for i, x in enumerate(tot)) + " \\\\"]
tabla("matriz", fil)
put("Tptpelton", tot[0]); put("Tptturgo", tot[1]); put("Tptfrancis", tot[2]); put("Tptmb", tot[3])

# Alternativa Francis: velocidad específica y cavitación (ESHA: sigma = 1.2715 nQE^1.41 + V^2/2gH)
z_desc = R["Z_cm"] - 8.0
Patm = 101.325e3 * (1 - 2.25577e-5 * z_desc) ** 5.25588
Hatm = Patm / (rho * g); Hv = 1.23e3 / (rho * g)
fr = []
for nf in [600, 720, 900, 1200]:
    q_e = nf / 60 * math.sqrt(Qu) / E ** 0.75
    sig = 1.2715 * q_e ** 1.41 + 2.0 ** 2 / (2 * g * Hn)
    Hs = Hatm - Hv - 1.3 * sig * Hn
    ok_ = 0.05 <= q_e <= 0.33
    fr.append((nf, q_e, sig, Hs, ok_))
    fil = None
tabla("francis", [f"{nf:.0f} & {q:.4f} & {'Sí' if ok_ else 'No (fuera de rango)'} & {s:.4f} & {h:.2f} \\\\" for nf, q, s, h, ok_ in fr])
put("THatm", Hatm, 2); put("Tzdesc", z_desc, 0)
nf_sel = [x for x in fr if x[4]][0]
put("TnFr", nf_sel[0], 0); put("TnQEfr", nf_sel[1], 4); put("Tsigfr", nf_sel[2], 4); put("THsfr", nf_sel[3], 2)

# ================================ 3. CURVA DE RENDIMIENTO Y NÚMERO DE UNIDADES =======
xj = np.array([0, 0.05, 0.10, 0.15, 0.20, 0.30, 0.40, 0.50, 0.60, 0.70, 0.80, 0.90, 1.00])
ej = np.array([0, 0.60, 0.78, 0.84, 0.865, 0.885, 0.893, 0.898, 0.901, 0.902, 0.901, 0.897, 0.890])
ej = ej * (eta_t / 0.890)       # escala para que a plena apertura coincida con el diseño


def eta_jet(x):
    return np.interp(np.clip(x, 0, 1), xj, ej)


def eta_unidad(X, z):
    """Rendimiento de una unidad de z inyectores a fracción de caudal X, con conmutación óptima de inyectores."""
    X = np.atleast_1d(X).astype(float)
    best = np.zeros_like(X)
    for k in range(1, z + 1):
        xk = X * z / k
        e = np.where(xk <= 1.0 + 1e-9, eta_jet(xk), 0.0)
        best = np.maximum(best, e)
    return best


df = pd.read_csv(BASE / "datos" / "caudales_diarios.csv", parse_dates=["fecha"])
df["mes"] = df.fecha.dt.month
qeco = 0.15 * df.groupby([df.fecha.dt.year, "mes"]).Q_m3s.mean().groupby("mes").mean()
qdisp = (df.Q_m3s - df.mes.map(qeco)).clip(lower=0).values
n_an = df.fecha.dt.year.nunique()


def energia_central(N, z):
    qu = Qd / N
    q = np.minimum(qdisp, Qd)
    best_P = np.zeros_like(q)
    for m in range(1, N + 1):
        qq = q / m
        valid = qq <= qu + 1e-9
        eta = eta_unidad(qq / qu, z)
        Hq = H_ini - kloss * q ** 2
        P = np.where(valid, rho * g * q * Hq * eta * 0.96 / 1e3, 0.0)   # 0.96: generador
        best_P = np.maximum(best_P, P)
    return best_P.sum() * 24 / 1e3 / n_an, best_P


cfg = [(1, 6, "1 unidad vertical, 6 iny."), (2, Z_JET, f"2 unidades de eje {EJE}, {Z_JET} iny."),
       (3, 3, "3 unidades de eje vertical, 3 iny.")]
res_u = []
for N, z, txt in cfg:
    Ea, Pd = energia_central(N, z)
    cost_rel = N ** 0.30
    qmin = 0.05 * Qd / N * (1 if z == 1 else 1)
    res_u.append((N, z, txt, Ea, cost_rel, qmin, Pd))
# Pérdida de energía por mantenimiento programado: 15 días por unidad y año, desde el 1 de agosto (estiaje)
doy = df.fecha.dt.dayofyear.values
def perdida_mant(N, z, Pd):
    qu = Qd / N
    lost = 0.0
    for k in range(N):
        d0_, d1_ = 213 + 15 * k, 213 + 15 * (k + 1)
        mask = (doy >= d0_) & (doy < d1_)
        if N == 1:
            lost += Pd[mask].sum()
        else:
            q = np.minimum(qdisp[mask], (N - 1) * qu)
            best = np.zeros_like(q)
            for m in range(1, N):
                qq = q / m
                eta = eta_unidad(np.minimum(qq / qu, 1), z)
                best = np.maximum(best, rho * g * q * (H_ini - kloss * q ** 2) * eta * 0.96 / 1e3)
            lost += (Pd[mask] - best).sum()
    return lost * 24 / 1e3 / n_an
res_u = [r + (perdida_mant(r[0], r[1], r[6]),) for r in res_u]
E2 = res_u[1][3] - res_u[1][7]
fil = []
for N, z, txt, Ea, cr, qmin, _, pm in res_u:
    pre = "\\rowcolor{AzulFondo}" if N == 2 else ""
    pm_s = f"{pm:,.0f}".replace(",", "\\,")
    fil.append(f"{pre}{txt} & {Ea/1e3:.2f} & {pm_s} & {(Ea-pm)/1e3:.2f} & {((Ea-pm)/E2-1)*100:+.1f} & {cr:.2f} \\\\")
tabla("unidades", fil)
put("TPmUno", res_u[0][7], 0); put("TPmDos", res_u[1][7], 0); put("TPmTres", res_u[2][7], 0)
put("TEdos", E2 / 1e3, 2); put("TEuno", (res_u[0][3] - res_u[0][7]) / 1e3, 2); put("TEtres", (res_u[2][3] - res_u[2][7]) / 1e3, 2)
put("TdEuno", ((res_u[0][3] - res_u[0][7]) / E2 - 1) * 100, 1); put("TdEtres", ((res_u[2][3] - res_u[2][7]) / E2 - 1) * 100, 1)
put("TEvol", R["E_an"] / 1e3, 2)

# ================================ 4. TRIÁNGULOS DE VELOCIDAD ========================
w1 = c1 - u
w2 = psi * w1
b2 = math.radians(beta2)
c2u = u - w2 * math.cos(b2)
c2m = w2 * math.sin(b2)
c2 = math.hypot(c2u, c2m)
HE = u * (c1 - c2u) / g
perd_salida = c2 ** 2 / (2 * g)
for k, v, d in [("Twuno", w1, 2), ("Twdos", w2, 2), ("Tcdu", c2u, 2), ("Tcdm", c2m, 2), ("Tcdos", c2, 2), ("THE", HE, 2),
                ("Tperdsal", perd_salida, 2), ("Tperdsalpct", perd_salida / Hn * 100, 2), ("Tdesv", 180 - beta2, 0)]:
    put(k, v, d)
tabla("triang", [f"Velocidad absoluta del chorro & $c_1=k_c\\sqrt{{2gH_n}}$ & {c1:.2f} \\\\",
                 f"Velocidad tangencial del rodete & $u=k_u c_1$ & {u:.2f} \\\\",
                 f"Velocidad relativa de entrada & $w_1=c_1-u$ & {w1:.2f} \\\\",
                 f"Velocidad relativa de salida & $w_2=\\psi\\,w_1$ & {w2:.2f} \\\\",
                 f"Componente tangencial de salida & $c_{{2u}}=u-w_2\\cos\\beta_2$ & {c2u:.2f} \\\\",
                 f"Componente meridiana de salida & $c_{{2m}}=w_2\\sin\\beta_2$ & {c2m:.2f} \\\\",
                 f"Velocidad absoluta de salida & $c_2$ & {c2:.2f} \\\\",
                 f"Altura de Euler & $H_E=u(c_1-c_{{2u}})/g$ & {HE:.2f} m \\\\"])

# ================================ 5. RODETE Y CUCHARAS ==============================
d0 = math.sqrt(4 * Qj / (math.pi * c1))
m_rel = D / d0
zb = math.ceil(0.5 * m_rel + 15)
cuch = [("Ancho de la cuchara $B$", "2.8--3.4", 3.2), ("Longitud radial $L$", "2.5--3.0", 2.8),
        ("Profundidad $T$", "0.85--1.0", 0.95), ("Ancho de escotadura $a$", "1.1--1.25", 1.2),
        ("Distancia del filo a la escotadura $e$", "0.3--0.4", 0.35)]
dims = {}
fil = []
for nom, rng, k in cuch:
    val = k * d0 * 1000
    dims[nom.split("$")[1]] = val
    fil.append(f"{nom} & {rng} & {k:.2f} & {val:.0f} \\\\")
fil.append(f"Ángulo de la arista central $\\beta_1$ & 5--10° & -- & 8° \\\\")
fil.append(f"Ángulo de salida $\\beta_2$ & 10--15° & -- & {beta2:.0f}° \\\\")
tabla("cuchara", fil)
B, L, T = 3.2 * d0, 2.8 * d0, 0.95 * d0
r_ext = D / 2 + 0.6 * L
r_root = D / 2 - 0.4 * L
D_ext = 2 * r_ext
D_disc = 2 * r_root
paso = 360 / zb
t_arc = math.pi * D / zb
e_disc = 0.5 * B
m_disc = 7.7e3 * math.pi * r_root ** 2 * e_disc                 # disco macizo (espesor 0.5 B)
v_cuch = B * L * T * 0.30                                        # volumen de acero por cuchara (casco)
m_cuch = 7.7e3 * v_cuch
m_rod = m_disc + zb * m_cuch
J_rod = 0.5 * m_disc * r_root ** 2 * 0.8 + zb * m_cuch * (D / 2) ** 2
for k, v, dd in [("Tdcero", d0 * 1000, 1), ("Tm", m_rel, 2), ("Tzb", zb, 0), ("TB", B * 1000, 0), ("TL", L * 1000, 0),
                 ("TT", T * 1000, 0), ("TDext", D_ext, 3), ("TDdisc", D_disc, 3), ("Tpaso", paso, 2), ("Tparc", t_arc * 1000, 0),
                 ("Tedisc", e_disc * 1000, 0), ("Tmdisc", m_disc, 0), ("Tmcuch", m_cuch, 1), ("Tmrod", m_rod, 0),
                 ("TJrod", J_rod, 1), ("TJrodt", J_rod / 1e3, 3)]:
    put(k, v, dd)

# ================================ 6. INYECTOR =======================================
dt = r_dt * d0
A0 = math.pi * d0 ** 2 / 4
A_req = A0 / Cc
sa, ca = math.sin(math.radians(alfa_aguja / 2)), math.cos(math.radians(alfa_aguja / 2))


def A_s(s):
    return math.pi * s * sa * (dt - s * sa * ca)


a_, b_, c_ = math.pi * sa * sa * ca, -math.pi * sa * dt, A_req
s_max = (-b_ - math.sqrt(b_ ** 2 - 4 * a_ * c_)) / (2 * a_)
d_aguja = 1.35 * dt
D_iny = math.sqrt(4 * Qj / (math.pi * 5.0))
D_iny_c = math.ceil(D_iny * 1000 / 50) * 50 / 1000
pmax = rho * g * (R["Z_cc"] - R["Z_cm"] + R["tramos"][-1]["dHx"])
F_agua = pmax * math.pi * dt ** 2 / 4
F_serv = 1.3 * F_agua
A_pist = F_serv / p_aceite
D_pist = math.sqrt(4 * A_pist / math.pi)
D_pist_c = math.ceil(D_pist * 1000 / 5) * 5
v_aguja = s_max / T_cierre
for k, v, dd in [("Tdt", dt * 1000, 1), ("TAcero", A0 * 1e4, 2), ("TAreq", A_req * 1e4, 2), ("Tsmax", s_max * 1000, 1),
                 ("Tsmaxdt", s_max / dt, 2), ("Tdaguja", d_aguja * 1000, 0), ("TDiny", D_iny * 1000, 0), ("TDinyc", D_iny_c * 1000, 0),
                 ("Tpmax", pmax / 1e6, 3), ("TFagua", F_agua / 1e3, 1), ("TFserv", F_serv / 1e3, 1), ("TApist", A_pist * 1e4, 1),
                 ("TDpist", D_pist * 1000, 1), ("TDpistc", D_pist_c, 0), ("Tvaguja", v_aguja * 1000, 2), ("Tpaceite", p_aceite / 1e5, 0),
                 ("Tcc", Cc, 2), ("Talfa", alfa_aguja, 0), ("Trdt", r_dt, 2), ("Ttcierre", T_cierre, 0), ("Ttdefl", t_defl, 1)]:
    put(k, v, dd)
D_dist = math.ceil(math.sqrt(4 * Qu / (math.pi * 5.5)) * 1000 / 50) * 50
put("TDdist", D_dist, 0); put("TVdist", Qu / (math.pi * (D_dist / 1000) ** 2 / 4), 2)

# ================================ 7. FUERZAS, EJE, COJINETES ========================
k_desv = 1 + psi * math.cos(b2)
F_j = rho * Qj * (c1 - u) * k_desv
F_0 = rho * Qj * c1 * k_desv
T_jet = F_j * D / 2
T_tot = T_jet * Z_JET
P_euler = T_tot * omega / 1e3
T_nom = Pt * 1e3 / omega
lever = 0.4 * L
M_root = F_0 * lever
b_r, h_r = 0.5 * B, 0.35 * L
W_root = b_r * h_r ** 2 / 6
sig_root = M_root / W_root
put("TFj", F_j / 1e3, 1); put("TFcero", F_0 / 1e3, 1); put("TTjet", T_jet / 1e3, 2); put("TTtot", T_tot / 1e3, 2)
put("TPeuler", P_euler, 0); put("TTnom", T_nom / 1e3, 2); put("Tkdesv", k_desv, 4)
put("TMroot", M_root / 1e3, 2); put("Tbr", b_r * 1000, 0); put("Thr", h_r * 1000, 0); put("TWroot", W_root * 1e6, 1)
put("Tsigroot", sig_root / 1e6, 1)
# Eje (ASME): AISI 4140 templado y revenido
Sy, Su = 655e6, 1020e6
tau_adm = 0.75 * min(0.30 * Sy, 0.18 * Su)
W_rod = m_rod * g
F_rad = math.sqrt(2) * F_j * 1.25 + W_rod
a_v, L_b = 0.45, 1.20
M_e = F_rad * a_v
Km, Kt = 1.5, 1.0
d_eje = (16 / (math.pi * tau_adm) * math.sqrt((Km * M_e) ** 2 + (Kt * T_nom) ** 2)) ** (1 / 3)
d_eje_c = math.ceil(d_eje * 1000 / 10) * 10 + 30
d_coj = d_eje_c + 20
I_e = math.pi * (d_coj / 1000) ** 4 / 64
E_ac = 2.06e11
delta = W_rod * a_v ** 2 * (L_b + a_v) / (3 * E_ac * I_e)
n_crit = 30 / math.pi * math.sqrt(g / delta)
R_B = F_rad * (L_b + a_v) / L_b
R_A = F_rad * a_v / L_b
l_coj = 1.5 * d_coj / 1000
p_coj = R_B / (l_coj * d_coj / 1000)
n_emb = 1.8 * n
for k, v, dd in [("Tsy", Sy / 1e6, 0), ("Tsu", Su / 1e6, 0), ("Ttauadm", tau_adm / 1e6, 1), ("TWrod", W_rod / 1e3, 2),
                 ("TFrad", F_rad / 1e3, 1), ("Tav", a_v, 2), ("TLb", L_b, 2), ("TMe", M_e / 1e3, 2), ("Tdeje", d_eje * 1000, 1),
                 ("Tdejec", d_eje_c, 0), ("Tdcoj", d_coj, 0), ("Tdelta", delta * 1e6, 1), ("Tncrit", n_crit, 0),
                 ("Tnemb", n_emb, 0), ("Tncritrel", n_crit / n_emb, 2), ("TRB", R_B / 1e3, 1), ("TRA", R_A / 1e3, 1),
                 ("Tlcoj", l_coj * 1000, 0), ("Tpcoj", p_coj / 1e6, 2)]:
    put(k, v, dd)

# ================================ 8. SOBREVELOCIDAD =================================
J_req = R.get("J_req", None)
Tw = R["L_tub"] * (Qd / (math.pi * R["D"] ** 2 / 4)) / (g * Hn)
J_tot = max(4 * Tw * Pt * 0.96 * 1e3 / omega ** 2, J_rod * 1.0) + J_rod
E_k = 0.5 * J_tot * omega ** 2
dt_s = 0.01
tt = np.arange(0, 6, dt_s)


def sim(t_act):
    w = omega; out = []
    for t in tt:
        P = Pt * 1e3 * max(0.0, 1 - t / t_act)
        w = w + P / (J_tot * w) * dt_s
        out.append(w)
    return np.array(out)


w_defl = sim(t_defl)
w_ag = sim(T_cierre)
dn_defl = (w_defl.max() / omega - 1) * 100
dn_ag = (min(w_ag.max(), omega * 1.8) / omega - 1) * 100
put("TJtot", J_tot / 1e3, 2); put("TEk", E_k / 1e6, 2); put("Tdndefl", dn_defl, 1); put("TTw", Tw, 2)
put("TGDtot", 4 * J_tot / 1e3, 1)

# ================================ RESUMEN / JSON ====================================
TJ = dict(n=n, z=Z_JET, D=D, d0=d0, dt=dt, B=B, L=L, T=T, zb=zb, D_ext=D_ext, D_disc=D_disc, e_disc=e_disc,
         s_max=s_max, d_aguja=d_aguja, D_iny=D_iny_c, D_pist=D_pist_c / 1000, d_eje=d_eje_c / 1000, d_coj=d_coj / 1000,
         l_coj=l_coj, a_v=a_v, L_b=L_b, alfa=alfa_aguja, beta2=beta2, c1=c1, u=u, w1=w1, w2=w2, c2u=c2u, c2m=c2m,
         D_dist=D_dist / 1000, m_rod=m_rod, Qu=Qu, Qj=Qj, Pt=Pt, polos=p_pol, n_emb=n_emb)
json.dump(TJ, open(RES / "turbina.json", "w"), indent=1)
tabla("resumen", [f"Tipo & Pelton, eje {EJE}, {Z_JET} inyectores \\\\", f"Número de unidades & {N_UNID} \\\\",
                  f"Caudal por unidad / por inyector & {Qu:.2f} / {Qj:.3f} m$^3$/s \\\\", f"Salto neto & {Hn:.2f} m \\\\",
                  f"Potencia al eje por unidad & {Pt:,.0f} kW \\\\".replace(",", "\\,"),
                  f"Velocidad / embalamiento & {n:.1f} / {n_emb:.0f} rpm \\\\",
                  f"Diámetro Pelton / exterior & {D:.3f} / {D_ext:.3f} m \\\\", f"Diámetro del chorro / de la tobera & {d0*1000:.0f} / {dt*1000:.0f} mm \\\\",
                  f"Cucharas & {zb} u, $B\\times L\\times T$ = {B*1000:.0f}$\\times${L*1000:.0f}$\\times${T*1000:.0f} mm \\\\",
                  f"Rendimiento hidráulico / turbina & {eta_h*100:.1f} / {eta_t*100:.1f} \\% \\\\",
                  f"Masa estimada del rodete & {m_rod:,.0f} kg \\\\".replace(",", "\\,"),
                  f"Eje (AISI 4140) / cojinetes & {d_eje_c:.0f} / {d_coj:.0f} mm \\\\",
                  f"Servomotor de aguja & $\\varnothing$ {D_pist_c:.0f} mm a {p_aceite/1e5:.0f} bar \\\\",
                  f"Sobrevelocidad con deflector & {dn_defl:.1f} \\% \\\\"])

# ================================ FIGURAS ===========================================
# (a) Triángulos de velocidad
fig, ax = plt.subplots(1, 2, figsize=(7.4, 3.3))
s = 1 / c1 * 6
a0 = ax[0]
a0.annotate("", xy=(c1 * s, 0), xytext=(0, 0), arrowprops=dict(arrowstyle="-|>", color=AZ, lw=2.2))
a0.annotate("", xy=(u * s, -0.35), xytext=(0, -0.35), arrowprops=dict(arrowstyle="-|>", color=VER, lw=2))
a0.annotate("", xy=(c1 * s, -0.7), xytext=(u * s, -0.7), arrowprops=dict(arrowstyle="-|>", color=ROJ, lw=2))
a0.text(c1 * s / 2, 0.15, f"$c_1$ = {c1:.1f} m/s", color=AZ, ha="center")
a0.text(u * s / 2, -0.2, f"$u$ = {u:.1f} m/s", color=VER, ha="center")
a0.text((u + c1) / 2 * s, -0.55, f"$w_1$ = {w1:.1f} m/s", color=ROJ, ha="center")
a0.set_title("Entrada (vectores colineales)", fontsize=9); a0.set_xlim(-0.3, 6.6); a0.set_ylim(-1.2, 0.6); a0.axis("off")
a1 = ax[1]
o = np.array([0.0, 0.0])
U = np.array([u * s, 0])
W2 = np.array([-w2 * math.cos(b2) * s, w2 * math.sin(b2) * s])
a1.annotate("", xy=U, xytext=o, arrowprops=dict(arrowstyle="-|>", color=VER, lw=2))
a1.annotate("", xy=U + W2, xytext=U, arrowprops=dict(arrowstyle="-|>", color=ROJ, lw=2))
a1.annotate("", xy=U + W2, xytext=o, arrowprops=dict(arrowstyle="-|>", color=AZ, lw=2.2))
a1.text(U[0] / 2, -0.12, f"$u$ = {u:.1f}", color=VER, ha="center")
a1.text((U + W2 / 2)[0] + 0.1, (U + W2 / 2)[1] + 0.12, f"$w_2$ = {w2:.1f}", color=ROJ)
a1.text((U + W2)[0] - 0.05, (U + W2)[1] + 0.12, f"$c_2$ = {c2:.1f}", color=AZ, ha="right")
a1.add_patch(Arc(U, 1.2, 1.2, theta1=180 - beta2, theta2=180, color="k"))
a1.text(U[0] - 0.85, U[1] + 0.03, f"$\\beta_2$={beta2:.0f}°", fontsize=8)
a1.set_title(f"Salida (desviación {180-beta2:.0f}°)", fontsize=9); a1.set_xlim(-0.5, 3.4); a1.set_ylim(-0.5, 1.2); a1.axis("off")
a1.set_aspect("equal")
fig.tight_layout(); fig.savefig(FIG / "t_triangulos.pdf"); plt.close(fig)

# (b) rendimiento hidráulico vs ku
kus = np.linspace(0, 1, 201)
eh = 2 * kc ** 2 * kus * (1 - kus) * (1 + psi * math.cos(b2))
fig, ax = plt.subplots(figsize=(6.6, 3.2))
ax.plot(kus, eh * 100, color=AZ, lw=2, label="$\\eta_h=2k_c^2k_u(1-k_u)(1+\\psi\\cos\\beta_2)$")
ax.plot(kus, 2 * kus * (1 - kus) * 2 * 100, color=GR, ls="--", lw=1.2, label="Ideal ($k_c=1$, $\\psi=1$, $\\beta_2=0$)")
ax.axvline(ku, color=ROJ, lw=1.2); ax.plot(ku, eta_h * 100, "o", color=ROJ)
ax.annotate(f"Diseño: $k_u$={ku}, $\\eta_h$={eta_h*100:.1f} %", (ku, eta_h * 100), xytext=(0.55, 60), arrowprops=dict(arrowstyle="->"), fontsize=8.5)
ax.axvline(0.85, color=GR, lw=0.8, ls=":"); ax.text(0.86, 10, "embalamiento\nreal ≈ 0.85", fontsize=7.5, color=GR)
ax.set_xlabel("$k_u = u/c_1$"); ax.set_ylabel("Rendimiento hidráulico (%)"); ax.set_ylim(0, 105); ax.legend(fontsize=7.5, frameon=False, loc="lower center")
fig.tight_layout(); fig.savefig(FIG / "t_eta_ku.pdf"); plt.close(fig)

# (c) rendimiento vs carga
X = np.linspace(0.02, 1, 300)
fig, ax = plt.subplots(figsize=(6.8, 3.4))
ax.plot(X * 100, eta_jet(X) * 100, color=GR, ls=":", lw=1.4, label="1 inyector")
ax.plot(X * 100, eta_unidad(X, 2) * 100, color=AZ, lw=2, label="Unidad de 2 inyectores (conmutación)")
qq = X * Qd
best = np.zeros_like(qq)
for mm in (1, 2):
    e = np.where(qq / mm <= Qu + 1e-9, eta_unidad(qq / mm / Qu, 2), 0)
    best = np.maximum(best, e)
ax.plot(X * 100, best * 100, color=ROJ, lw=1.6, ls="--", label="Central: 2 unidades (despacho óptimo)")
ax.set_xlabel("Caudal turbinado (% del nominal)"); ax.set_ylabel("Rendimiento de turbina (%)"); ax.set_ylim(50, 95)
ax.legend(fontsize=8, frameon=False, loc="lower right"); fig.tight_layout(); fig.savefig(FIG / "t_eficiencia_carga.pdf"); plt.close(fig)

# (d) curvas a salto constante vs velocidad (varias aperturas)
nn = np.linspace(0, 1.05 * n / ku * 0.85 / 0.85, 300)
fig, ax = plt.subplots(1, 2, figsize=(7.4, 3.2))
for op, colr in [(0.25, GR), (0.50, AZ2), (0.75, AMB), (1.0, AZ)]:
    Qo = Qu * op
    uu = math.pi * D * nn / 60
    Pn = rho * Qo * uu * (c1 - uu) * k_desv * eta_mec / 1e3
    Pn = Pn - 0.012 * Pt * (nn / n) ** 3
    Tn = np.where(nn > 0, Pn * 1e3 / (2 * math.pi * nn / 60 + 1e-9) / 1e3, rho * Qo * c1 * k_desv * D / 2 / 1e3)
    ax[0].plot(nn, np.clip(Pn, 0, None), color=colr, lw=1.6, label=f"{op*100:.0f} %")
    ax[1].plot(nn, np.clip(Tn, 0, None), color=colr, lw=1.6)
for a in ax:
    a.axvline(n, color=ROJ, lw=1, ls="--")
    a.axvline(n_emb, color=GR, lw=1, ls=":")
ax[0].text(n + 15, 150, "nominal", color=ROJ, fontsize=7, rotation=90)
ax[0].text(n_emb + 15, 150, "embalamiento real ≈ 1.8 n", color=GR, fontsize=7, rotation=90)
ax[0].set_xlabel("Velocidad (rpm)"); ax[0].set_ylabel("Potencia al eje (kW) -- teórica (Euler)"); ax[0].legend(fontsize=7.5, title="Apertura", title_fontsize=7.5, frameon=False)
ax[1].set_xlabel("Velocidad (rpm)"); ax[1].set_ylabel("Par (kN·m)")
fig.tight_layout(); fig.savefig(FIG / "t_curvas_n.pdf"); plt.close(fig)

# (e) diagrama de colina (modelo semiempírico)
n11d = n * D / math.sqrt(Hn)
Q11d = Qu / (D ** 2 * math.sqrt(Hn))
N11 = np.linspace(0.55 * n11d, 1.45 * n11d, 160)
Q11 = np.linspace(0.04 * Q11d, 1.15 * Q11d, 160)
NN, QQ = np.meshgrid(N11, Q11)
KU = NN * math.pi / (60 * kc * math.sqrt(2 * g))
EH = 2 * kc ** 2 * KU * (1 - KU) * (1 + psi * math.cos(b2))
fN = EH / eta_h
ETA = eta_unidad(np.clip(QQ / Q11d, 0, 1).ravel(), 2).reshape(QQ.shape) * fN
ETA = np.where(QQ / Q11d > 1.0, np.nan, ETA)
fig, ax = plt.subplots(figsize=(6.6, 4.2))
cs = ax.contourf(NN, QQ * 1000, ETA * 100, levels=[60, 70, 75, 80, 83, 85, 87, 88, 89, 89.5, 90, 90.5, 91], cmap="Blues", extend="both")
cl = ax.contour(NN, QQ * 1000, ETA * 100, levels=[75, 80, 85, 87, 89, 90], colors="k", linewidths=0.6)
ax.clabel(cl, fmt="%d %%", fontsize=7)
ax.plot([n11d, n11d], [0.1 * Q11d * 1000, Q11d * 1000], color=ROJ, lw=2.5, label="Rango de operación ($H_n$ constante)")
ax.plot(n11d, Q11d * 1000, "*", color=ROJ, ms=14, mec="k", label="Punto de diseño")
ax.set_xlabel("$n_{11}=nD/\\sqrt{H}$ (rpm)"); ax.set_ylabel("$Q_{11}=Q/(D^2\\sqrt{H})$ (L/s)")
fig.colorbar(cs, ax=ax, label="Rendimiento (%)"); ax.legend(fontsize=7.5, frameon=False, loc="upper left")
fig.tight_layout(); fig.savefig(FIG / "t_colina.pdf"); plt.close(fig)
put("Tnonce", n11d, 2); put("TQonce", Q11d * 1000, 2)

# (f) ley de apertura del inyector
ss = np.linspace(0, s_max * 1.15, 200)
AA = np.array([A_s(x) for x in ss])
Qs = Cc * AA * c1
fig, ax = plt.subplots(figsize=(6.4, 3.1))
ax.plot(ss * 1000, Qs * 1000, color=AZ, lw=2, label="$Q(s)=C_c\\,A(s)\\,c_1$")
ax.axhline(Qj * 1000, color=ROJ, lw=1, ls="--"); ax.axvline(s_max * 1000, color=ROJ, lw=1, ls="--")
ax.text(s_max * 1000 + 1, Qj * 1000 * 0.55, f"$s_{{máx}}$ = {s_max*1000:.0f} mm", color=ROJ, fontsize=8.5)
ax.set_xlabel("Carrera de la aguja $s$ (mm)"); ax.set_ylabel("Caudal del inyector (L/s)")
ax.legend(fontsize=8, frameon=False, loc="upper left"); fig.tight_layout(); fig.savefig(FIG / "t_inyector_curva.pdf"); plt.close(fig)

# (g) número de unidades
fig, ax = plt.subplots(figsize=(6.4, 3.0))
labs = ["1 unidad\n(4 iny.)", "2 unidades\n(2 iny.)", "3 unidades\n(2 iny.)"]
vals = [(r[3] - r[7]) / 1e3 for r in res_u]
bars = ax.bar(labs, vals, color=[GR, AZ, AZ2], alpha=0.9)
for b_, v_, r in zip(bars, vals, res_u):
    ax.text(b_.get_x() + b_.get_width() / 2, v_ + 0.3, f"{v_:.2f} GWh\ncosto rel. {r[4]:.2f}", ha="center", fontsize=8)
ax.set_ylim(min(vals) * 0.9, max(vals) * 1.06); ax.set_ylabel("Energía neta anual (GWh)\n(descontado mantenimiento)")
fig.tight_layout(); fig.savefig(FIG / "t_unidades.pdf"); plt.close(fig)

# (h) sobrevelocidad
fig, ax = plt.subplots(figsize=(6.4, 3.0))
ax.plot(tt, w_defl / omega * n, color=AZ, lw=2, label=f"Con deflector ({t_defl:.0f} s): +{dn_defl:.1f} %")
ax.plot(tt, np.minimum(w_ag, omega * 1.8) / omega * n, color=ROJ, lw=1.6, ls="--", label=f"Solo cierre de agujas ({T_cierre:.0f} s)")
ax.axhline(n_emb, color=GR, ls=":", lw=1); ax.text(0.1, n_emb + 10, "embalamiento", fontsize=7.5, color=GR)
ax.set_xlabel("Tiempo tras el rechazo total de carga (s)"); ax.set_ylabel("Velocidad (rpm)")
ax.legend(fontsize=8, frameon=False, loc="center right"); fig.tight_layout(); fig.savefig(FIG / "t_sobrevelocidad.pdf"); plt.close(fig)

with open(RES / "valores3.tex", "w") as fh:
    fh.write("% Generado por calc/turbina_pelton.py\n")
    for k, v in V.items():
        fh.write(f"\\newcommand{{\\{k}}}{{{v}}}\n")
print(f"c1={c1:.2f} u={u:.2f} D={D:.3f} d0={d0*1000:.1f} m={m_rel:.2f} zb={zb} eta_h={eta_h:.4f} eta_t={eta_t:.4f}")
print(f"ns={ns_cv:.1f} nq={nq:.2f} nQE={nQE:.4f} Om={Om:.3f}; matriz {tot.round(2)}")
print(f"Francis: {[(f[0], round(f[1],4), round(f[3],2)) for f in fr]}")
print(f"unidades: {[(r[0], round(r[3]/1e3,2), round(r[4],2), round(r[7],0)) for r in res_u]}")
print(f"inyector dt={dt*1000:.1f} smax={s_max*1000:.1f} F={F_agua/1e3:.1f}kN Dpist={D_pist_c} ; eje d={d_eje*1000:.1f}->{d_eje_c} ncrit={n_crit:.0f} pcoj={p_coj/1e6:.2f}")
print(f"rodete m={m_rod:.0f} kg J={J_rod:.0f} ; Jtot={J_tot:.0f} dn_defl={dn_defl:.1f}% ; sig_root={sig_root/1e6:.1f} MPa; Fj={F_j/1e3:.1f} T={T_tot/1e3:.1f}kNm P_euler={P_euler:.0f} vs Pt={Pt:.0f}")
