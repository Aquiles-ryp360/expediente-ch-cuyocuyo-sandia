"""
VOL. 05-C — CONTROL, REGULACIÓN Y PROTECCIONES (por unidad generadora)

1. Modelo dinámico no lineal del grupo Pelton: columna de agua rígida (Tw), inyectores con servomotor y límites de
   velocidad de cierre, deflector, rotor (Ta con la inercia real del generador, Vol. 05-B).
2. Regulador de velocidad PID con estatismo permanente (IEC 61362 / IEEE 1207), ajuste por el criterio de Hovey.
3. Simulaciones: escalón de carga en isla, rechazo total de carga con deflector, respuesta de regulación primaria en el SEIN.
4. Ajustes preliminares de protecciones (IEEE C37.102, C37.91, C37.113) con las impedancias del proyecto.
5. Secuencias de arranque y parada (diagrama de estados) y arquitectura SCADA.
Lee: resultados/resultados.json, resultados/turbina.json, resultados/valores4.tex. Salida: figuras/c_*.pdf, resultados/tab_c_*.tex, valores7.tex
"""
import json, math, re
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np

B = Path(__file__).resolve().parent.parent; RES, FIG = B / "resultados", B / "figuras"
R = json.load(open(RES / "resultados.json")); T = json.load(open(RES / "turbina.json"))
G4 = {k: float(v.replace("\\,", "")) for k, v in re.findall(r"\\newcommand\{\\(G\w+)\}\{([\d.,\\]+)\}", (RES / "valores4.tex").read_text())}
plt.rcParams.update({"font.family": "serif", "font.size": 9.5, "axes.grid": True, "grid.alpha": .3, "axes.spines.top": False, "axes.spines.right": False})
AZ, ROJ, VER, AMB, GR = "#0B3D91", "#C62828", "#2E7D32", "#FF8F00", "#6b7280"
V = {}
def put(k, v, d=2): V[k] = v if isinstance(v, str) else f"{v:,.{d}f}".replace(",", "\\,")
def tabla(n, f): (RES / f"tab_c_{n}.tex").write_text("\n".join(f) + "\n\\bottomrule\n", encoding="utf-8")

# ================================ PARÁMETROS ================================
f0 = 60.0; n0 = R["n_turb"]; w0 = 2 * math.pi * n0 / 60
P_u = R["Pe"] / 2 * 1e3                                   # W por unidad (en bornes)
Tw = R["Tw"]                                              # s, columna de agua (Vol. 05)
J = G4["GJdisp"] * 1e3                                    # kg·m² del grupo (generador + rodete, Vol. 05-B)
Ta = J * w0 ** 2 / P_u                                    # tiempo de arranque mecánico
Tg, Tcierre, Tapert, Tdefl = 0.20, R["T_cierre"], 20.0, 2.0   # servo (s); cierre/apertura plena de agujas (s); deflector (s)
bp = 0.04                                                 # estatismo permanente (4 %)
# Hovey (1962): estatismo transitorio y tiempo de amortiguamiento para operación en isla
bt = 2.6 * Tw / Ta; Td = 5.0 * Tw
Kp, Ki = 1 / bt, 1 / (bt * Td); Kd = 0.0
D_load = 1.0                                              # autorregulación de la carga (p.u. potencia / p.u. frecuencia)
Y_VACIO, P_FRIC = 0.06, 0.012                             # apertura de vacío; pérdidas mecánicas a n nominal (p.u.)
put("CTa", Ta, 2); put("CTw", Tw, 3); put("CJ", J / 1e3, 1); put("CTg", Tg, 2); put("Cbp", bp * 100, 0); put("Cbt", bt, 3); put("CTd", Td, 2)
put("CKp", Kp, 2); put("CKi", Ki, 3); put("CTcierre", Tcierre, 0); put("CTdefl", Tdefl, 1); put("CTaTw", Ta / Tw, 1)

# ================================ MODELO ================================
def simular(t_fin, dt, carga, conectado=False, rechazo_t=None, f_red=None):
    """Estados p.u.: w (velocidad), q (caudal), y (apertura de agujas), xd (deflector 0 = chorro en rueda, 1 = desviado), integral PI."""
    n = int(t_fin / dt) + 1; t = np.arange(n) * dt
    w, q, y, xd, I = 1.0, 0.8, 0.8, 0.0, 0.0
    y_ref0 = 0.8; Pm0 = 0.8
    out = np.zeros((n, 6))
    for k in range(n):
        tk = t[k]; PL = carga(tk)
        rech = rechazo_t is not None and tk >= rechazo_t
        if rech: y_ref0 = Y_VACIO                                 # el regulador pasa a la consigna de vacío
        if conectado: w = (f_red(tk) / f0)                      # red infinita: la velocidad la impone el SEIN
        # regulador PI con estatismo (referencia de potencia y0 = carga programada)
        err = (1.0 - w) - bp * (y - y_ref0)
        I_n = I + Ki * err * dt; u_raw = y_ref0 + Kp * err + I_n
        if 0.0 <= u_raw <= 1.0: I = I_n                          # antiwindup: integración condicional
        u = np.clip(y_ref0 + Kp * err + I, 0, 1)
        rate = (1 / Tapert) if u > y else (1 / Tcierre)
        y += np.clip((u - y) / Tg, -rate, rate) * dt
        # deflector: entra si hay sobrevelocidad > 3 % o rechazo de carga
        defl_on = w > 1.02 or (rech and y > 2 * Y_VACIO and w > 1.0)
        xd = min(1.0, xd + dt / Tdefl) if defl_on else max(0.0, xd - dt / 8.0)
        # columna de agua (Pelton: q = y sqrt(h))
        # paso implícito de la columna rígida: Tw (q1 - q0)/dt = 1 - (q1/y)^2  -> cuadrática en q1 (estable aun con y -> 0)
        if y > 1e-4:
            a_ = dt / (Tw * y * y); c_ = q + dt / Tw
            q = (-1 + math.sqrt(1 + 4 * a_ * c_)) / (2 * a_)
            h = (q / y) ** 2
        else:
            q, h = 0.0, 1.0
        Pm = q * h * (1 - xd) * Pm0 / 0.8 + (P_FRIC if not rech and False else 0)   # potencia mecánica al rodete (p.u. de P_u)
        Pe = 0.0 if rech else PL * (1 + D_load * (w - 1))
        Pf = P_FRIC * w ** 3                                          # fricción y ventilación
        if not conectado: w += (Pm - Pe - Pf) / (Ta * w) * dt
        out[k] = (w, q, y, xd, Pm, h)
    return t, out

# a) escalón de +10 % de carga en isla
t1, a = simular(60, 0.002, lambda t: 0.8 + (0.08 if t >= 2 else 0.0))
f_a = a[:, 0] * f0; nadir = f_a.min(); f_final = f_a[-1]
ok_band = np.where(np.abs(f_a - f_final) > 0.05)[0]; t_est = t1[ok_band[-1]] - 2 if len(ok_band) else 0.0
put("CfNadir", nadir, 2); put("CdfNadir", f0 - nadir, 2); put("CtEst", t_est, 1); put("CfFin", f_final, 2)
# b) rechazo total de carga a plena potencia
t2, b = simular(90, 0.002, lambda t: 1.0, rechazo_t=1.0)
n_max = b[:, 0].max(); put("CnMaxPct", (n_max - 1) * 100, 1); put("CnMax", n_max * n0, 0); put("Chmax", (b[:, 5].max() - 1) * 100, 1)
# c) regulación primaria conectada: caída de frecuencia de 0.3 Hz en el SEIN
t3, c = simular(60, 0.002, lambda t: 0.8, conectado=True, f_red=lambda t: f0 - (0.3 if t >= 2 else 0.0))
dP = (c[-1, 4] - c[0, 4]) * 100; dP_teo = 0.3 / f0 / bp * 100
i90 = np.where(c[:, 4] - c[0, 4] >= 0.9 * (c[-1, 4] - c[0, 4]))[0]; t90 = t3[i90[0]] - 2 if len(i90) else float("nan")
put("CdP", dP, 1); put("CdPteo", dP_teo, 1); put("CtNoventa", t90, 1)

fig, ax = plt.subplots(1, 3, figsize=(13, 3.6))
ax[0].plot(t1, f_a, color=AZ); ax[0].axhline(f0, color=GR, lw=.8, ls=":"); ax[0].set_title("a) +10 % de carga en isla"); ax[0].set_ylabel("Frecuencia (Hz)"); ax[0].set_xlabel("t (s)")
ax[1].plot(t2, b[:, 0] * n0, color=ROJ, label="velocidad"); ax1 = ax[1].twinx(); ax1.plot(t2, b[:, 3], color=AMB, ls="--", label="deflector"); ax1.plot(t2, b[:, 2], color=VER, ls=":", label="agujas"); ax1.set_ylim(0, 1.1); ax1.grid(False)
ax[1].set_title("b) Rechazo total de carga"); ax[1].set_ylabel("rpm"); ax[1].set_xlabel("t (s)"); ax1.legend(fontsize=7, frameon=False, loc="center right")
ax[2].plot(t3, (c[:, 4] - c[0, 4]) * 100, color=VER); ax[2].axhline(dP_teo, color=GR, ls=":", lw=.8); ax[2].set_title("c) Regulación primaria: −0.3 Hz en el SEIN"); ax[2].set_ylabel("ΔP (% de P nominal)"); ax[2].set_xlabel("t (s)")
fig.tight_layout(); fig.savefig(FIG / "c_simulaciones.pdf"); plt.close(fig)

# ================================ PROTECCIONES ================================
S_g = R["Sg_nom"] * 1e3; V_g = R["V_gen"]; I_g = S_g / (math.sqrt(3) * V_g); V_l = R["V_lin"]; L_lt = R["L_lt"]
CT_g = next(c for c in (600, 800, 1000, 1200, 1500) if c >= 1.2 * I_g); I_lt = R["S_T"] * 1e6 / (math.sqrt(3) * V_l); CT_l = next(c for c in (100, 150, 200, 300, 400) if c >= 1.2 * I_lt)
VTR_g = V_g / 110; VTR_l = V_l / 110
xd, xd1, xd2 = 1.10, 0.30, 0.18                               # p.u. (salientes, referenciales de catálogo)
Zb_g = V_g ** 2 / S_g
r_lt, x_lt = 0.140, 0.48; Z_lt = complex(r_lt, x_lt) * L_lt; Zl = abs(Z_lt)
k_sec = CT_l / VTR_l
prot = [
 ("87G", "Diferencial de generador", "Pendiente 10 \\% / 25 \\%, umbral 0.10 $I_n$", "Instantáneo"),
 ("51V", "Sobrecorriente con restricción de tensión", f"{1.5 * I_g:.0f} A prim. ({1.5:.1f} $I_n$)", "Curva IEC MI, 0.5 s a 3 $I_n$"),
 ("40", "Pérdida de excitación (2 zonas mho)", f"Offset −$x'_d$/2 = −{xd1 / 2 * Zb_g:.1f} Ω; diámetros 1.0 $Z_b$ = {Zb_g:.1f} Ω y $x_d$ = {xd * Zb_g:.1f} Ω", "0.1 s / 0.5 s"),
 ("32", "Potencia inversa (motorización)", f"{0.02 * S_g * R['fp'] / 1e3:.0f} kW (2 \\% de $P_n$)", "5 s (10 s con alarma)"),
 ("46", "Secuencia negativa", "$I_2$ continuo 8 \\%; $I_2^2 t$ = 20 s", "Curva térmica"),
 ("59 / 27", "Sobretensión / subtensión", "110 \\% y 130 \\% / 85 \\%", "2 s y 0.1 s / 3 s"),
 ("81O / 81U", "Sobre / subfrecuencia", "61.5 Hz y 62.5 Hz / 58.5 Hz y 57.5 Hz", "Según PR COES (verificar)"),
 ("24", "Sobreexcitación (V/Hz)", "1.10 p.u. / 1.18 p.u.", "Curva / 2 s"),
 ("64G", "Falla a tierra del estátor 100 \\%", "59N (95 \\%) + 27TN de 3.$^{er}$ armónico", "1 s"),
 ("12", "Sobrevelocidad mecánica", f"115 \\% = {1.15 * n0:.0f} rpm (deflector); 125 \\% = {1.25 * n0:.0f} rpm (parada de emergencia)", "Instantáneo"),
 ("87T", "Diferencial de transformador", "Pendiente 25 \\%, bloqueo por 2.$^{o}$ armónico 15 \\%", "Instantáneo"),
 ("63 / 49", "Buchholz y temperatura del transformador", "Alarma y disparo de fabricante", "Instantáneo"),
 ("21", "Distancia de línea (2 zonas)", f"Z1 = 80 \\% $Z_L$ = {0.8 * Zl:.1f} Ω prim. ({0.8 * Zl * k_sec:.2f} Ω sec.); Z2 = 120 \\% = {1.2 * Zl:.1f} Ω", "Z1 inst.; Z2 0.4 s"),
 ("67N", "Sobrecorriente direccional de tierra", "0.2 $I_n$ del TC de línea", "Curva IEC NI"),
 ("79", "Reenganche monopolar / tripolar", "1 intento, tiempo muerto 0.8 s", "--"),
 ("25", "Verificación de sincronismo", "Δ$V$ ≤ 5 \\%, Δ$f$ ≤ 0.1 Hz, Δφ ≤ 10°", "--")]
tabla("protecciones", [f"{a} & {b} & {c} & {d} \\\\" for a, b, c, d in prot])
put("CTCg", CT_g, 0); put("CTCl", CT_l, 0); put("CVTRg", V_g / 1e3, 1); put("CVTRl", V_l / 1e3, 0); put("CZl", Zl, 1); put("CZlR", Z_lt.real, 2); put("CZlX", Z_lt.imag, 2)
put("CIg", I_g, 0); put("CIlt", I_lt, 0); put("CZbg", Zb_g, 2)

# ================================ SECUENCIAS (diagrama de estados) ================================
est = [("PARADA", 0, 3), ("PREARRANQUE\nSSAA, aceite, refrig.,\nfrenos liberados", 1.6, 3), ("VÁLVULA ESFÉRICA\nbypass → igualar\npresión → abrir", 3.2, 3), ("ARRANQUE\niny. 1 al 10 %\nrampa de velocidad", 4.8, 3),
       ("VELOCIDAD NOMINAL\n95 % n → excitación\nV = 100 %", 6.4, 3), ("SINCRONIZACIÓN\n(25) cierre 52G", 8.0, 3), ("EN CARGA\nPID + AVR\nconmutación iny.", 9.6, 3),
       ("PARADA NORMAL\nbajar carga → abrir 52G\n→ agujas → frenado", 9.6, 1.2), ("PARADA RÁPIDA\n(eléctrica) deflector\n+ cierre agujas 20 s", 6.4, 1.2), ("PARADA EMERGENCIA\n(mecánica/hidráulica)\ndeflector + válvula esf.\n+ contrachorro", 3.2, 1.2)]
fig, ax = plt.subplots(figsize=(13, 4.2)); ax.set_xlim(-.9, 10.6); ax.set_ylim(0.2, 3.9); ax.axis("off")
for nm, x, y in est:
    col = "#FDECEA" if "EMERG" in nm or "RÁPIDA" in nm else ("#E8F5E9" if "CARGA" in nm else "#EAF3FF")
    ax.add_patch(FancyBboxPatch((x - .72, y - .45), 1.44, .9, boxstyle="round,pad=0.03", fc=col, ec=AZ, lw=.9)); ax.text(x, y, nm, ha="center", va="center", fontsize=6.6)
ar = lambda p, q, txt="", c=AZ: (ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=9, color=c, lw=.9, connectionstyle="arc3,rad=0")), ax.text((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 + .08, txt, fontsize=5.6, ha="center", color=c))
for i in range(6): ar((est[i][1] + .72, 3), (est[i + 1][1] - .72, 3))
ar((9.6, 2.55), (9.6, 1.65), "orden de parada"); ar((9.6 - .72, 1.2), (0.35, 2.55), "", GR)
ar((9.0, 2.55), (6.9, 1.65), "disparo eléctrico\n(86E)", ROJ); ar((8.8, 2.6), (3.7, 1.65), "disparo mecánico (86M):\nsobrevelocidad 125 %, cojinetes, aceite", ROJ)
ar((5.7, 1.2), (3.9, 1.2), "", ROJ); ar((2.5, 1.2), (0.0, 2.55), "", ROJ)
ax.set_title("Secuencias automáticas de la unidad (cada transición tiene un tiempo máximo supervisado por el PLC)", fontsize=9)
fig.tight_layout(); fig.savefig(FIG / "c_secuencias.pdf"); plt.close(fig)

# ================================ ARQUITECTURA SCADA ================================
fig, ax = plt.subplots(figsize=(12, 4.6)); ax.set_xlim(0, 12); ax.set_ylim(0, 5); ax.axis("off")
def caja(x, y, w, h, t, fc="#EAF3FF"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02", fc=fc, ec=AZ, lw=.9)); ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=6.8)
caja(.3, 4.0, 2.6, .7, "Centro de control COES\nICCP / IEC 60870-5-104", "#FFF3E0"); caja(3.4, 4.0, 2.6, .7, "Centro de control del titular\n(remoto, VPN)", "#FFF3E0")
caja(4.0, 2.9, 4.0, .7, "SCADA: 2 servidores redundantes, HMI, historiador,\nGPS (IRIG-B/PTP), firewall"); ax.plot([1.6, 4.7, 6.0], [4.0, 3.6, 3.6], color=AMB, lw=1.2); ax.plot([4.7, 5.0], [4.0, 3.6], color=AMB, lw=1.2)
ax.plot([.5, 11.5], [2.5, 2.5], color=AZ, lw=2.2); ax.text(11.5, 2.6, "Bus de estación IEC 61850 (anillo de fibra, PRP)", ha="right", fontsize=6.8, color=AZ); ax.plot([6.0, 6.0], [2.9, 2.5], color=AZ, lw=1.2)
for i, (t_, fc) in enumerate([("PLC unidad 1\n(secuencias)", "#E8F5E9"), ("Regulador vel. 1\nPID digital", "#E8F5E9"), ("AVR / excitación 1", "#E8F5E9"), ("PLC unidad 2", "#E8F5E9"), ("Regulador vel. 2", "#E8F5E9"),
                               ("AVR / excitación 2", "#E8F5E9"), ("IED protec. gen.\n87G-40-32-46-64G", "#FDECEA"), ("IED protec. trafo\n87T-50/51-63", "#FDECEA"), ("IED línea\n21-67N-79-25", "#FDECEA"),
                               ("PLC obras de toma\ncompuertas, Qeco,\nnivel cámara", "#EAF3FF"), ("Medición comercial\n0.2S (COES)", "#EAF3FF")]):
    x = .3 + i * 1.05; caja(x, 1.2, .98, .9, t_, fc); ax.plot([x + .49, x + .49], [2.1, 2.5], color=AZ, lw=.8)
ax.text(6, .55, "Nivel de proceso: transductores de velocidad (2 de 3), posición de agujas y deflectores, presión, RTD de cojinetes y devanados, vibraciones, niveles,\n"
               "caudal ecológico (estación limnimétrica aguas abajo de la toma, R.J. 267-2019-ANA) y caudal turbinado. Obras de toma enlazadas por fibra óptica (OPGW / canal).", ha="center", fontsize=6.5)
fig.tight_layout(); fig.savefig(FIG / "c_scada.pdf"); plt.close(fig)

(RES / "valores7.tex").write_text("% Generado por calc/control.py\n" + "".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in V.items()), encoding="utf-8")
print(f"Ta={Ta:.2f}s Tw={Tw:.3f}s Ta/Tw={Ta/Tw:.1f} bt={bt:.3f} Td={Td:.2f} | isla: nadir {nadir:.2f} Hz, est {t_est:.1f}s, f_fin {f_final:.2f} | rechazo: n_max +{(n_max-1)*100:.1f}% | primaria dP {dP:.1f}% (teo {dP_teo:.1f}%) t90 {t90:.1f}s")
print(f"CT gen {CT_g}/1, CT línea {CT_l}/1, Zl={Zl:.1f} ohm")
