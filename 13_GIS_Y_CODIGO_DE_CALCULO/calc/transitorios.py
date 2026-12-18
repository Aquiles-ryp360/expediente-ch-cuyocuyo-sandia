"""
VOL. 05-F (parte 2) — QUÉ PASA CUANDO UNA TURBINA SE DISPARA O SE BLOQUEA: transitorios de la central completa.

Modelo de las DOS unidades sobre la MISMA tubería forzada (la central real), no de una unidad aislada:
  - columna de agua rígida común: Tw dq/dt = 1 - h, con q = (q1 + q2)/2 (p.u. del caudal de la central) y
    q_i = y_i sqrt(h) (p.u. del caudal de una unidad); paso implícito (estable con agujas cerrando);
  - el deflector desvía el chorro pero no corta el caudal (por eso protege a la tubería): P_i = q_i h (1 - xd_i) f(w);
  - par de la Pelton que cae con la velocidad: f(w) = w (w_emb - w)/(w_emb - 1), con embalamiento w_emb = 1.85;
  - rotor de cada unidad: Ta dw/dt = (Pm - Pe - Pfric)/w; en el SEIN la velocidad la impone la red;
  - regulador de cada unidad con los ajustes del Vol. 05-C (PI con estatismo, limitador de cierre de agujas).
Casos:
  1. Disparo de la unidad 1 a plena carga (86E): la U2 sigue conectada al SEIN.
  2. Disparo de la línea de 138 kV (86L / DTT): rechazo total; las dos unidades quedan girando en vacío.
  3. Disparo de la U1 con falla del deflector: solo cierran las agujas; actúan el 12 (125 %) -> 86M.
  4. Control de nivel de la cámara de carga: el caudal del canal baja estando a plena carga; la central sigue al canal.
  5. Nivel de la cámara de carga tras el disparo de una unidad: el exceso sale por el aliviadero.
Lee : resultados/resultados.json, valores7.tex (ajustes del regulador), estructural_conduccion.json (cámara)
Sale: figuras/y_*.pdf, resultados/tab_y_casos.tex, resultados/valores12.tex (macros \\Y...)
"""
import json
import math
import re
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

B = Path(__file__).resolve().parent.parent
RES, FIG = B / "resultados", B / "figuras"
R = json.load(open(RES / "resultados.json", encoding="utf-8"))
EC = json.load(open(RES / "estructural_conduccion.json", encoding="utf-8"))
M7 = {k: float(v.replace("\\,", "")) for k, v in re.findall(r"\\newcommand\{\\(\w+)\}\{([\d.,\\]+)\}", (RES / "valores7.tex").read_text())}
plt.rcParams.update({"font.family": "serif", "font.size": 9, "axes.grid": True, "grid.alpha": .3,
                     "axes.spines.top": False, "axes.spines.right": False})
AZ, ROJ, VER, AMB, GR, MOR = "#0B3D91", "#C62828", "#2E7D32", "#FF8F00", "#6b7280", "#6A1B9A"
V = {}


def put(k, v, d=2):
    V[k] = v if isinstance(v, str) else f"{v:,.{d}f}".replace(",", "\\,")


f0, n0 = 60.0, R["n_turb"]
Tw, Ta, Tg = M7["CTw"], M7["CTa"], M7["CTg"]
Tcierre, Tdefl, bp = M7["CTcierre"], M7["CTdefl"], M7["Cbp"] / 100
Kp, Ki = M7["CKp"], M7["CKi"]
Tapert = 20.0
Y_VACIO, P_FRIC, W_EMB = 0.06, 0.012, 1.85
Hn = R["Hn"]; Qd = R["Qd"]
T_valv = 60.0                 # s, cierre de la válvula esférica por contrapeso (catálogo típico 45 a 90 s)


def par(w):
    return max(0.0, w * (W_EMB - w) / (W_EMB - 1))


def simular(t_fin, dt, eventos):
    """eventos: dict con t_disp (U1 pierde carga), t_linea (las dos pierden carga), deflector_ok, parada_U1 (cierre total)."""
    n = int(t_fin / dt) + 1; t = np.arange(n) * dt
    y = np.array([1.0, 1.0]); w = np.array([1.0, 1.0]); xd = np.zeros(2); I = np.zeros(2); y0 = np.array([1.0, 1.0])
    q = 1.0; valv = np.ones(2)
    defl_st = [False, False]
    red = np.array([True, True]); bloqueo = np.array([False, False]); disp12 = np.array([False, False])
    out = np.zeros((n, 12))
    for k in range(n):
        tk = t[k]
        if eventos.get("t_disp") is not None and tk >= eventos["t_disp"]:
            red[0] = False; bloqueo[0] = True
        if eventos.get("t_linea") is not None and tk >= eventos["t_linea"]:
            red[:] = False
        for i in range(2):
            if not red[i]:
                y0[i] = 0.0 if bloqueo[i] else Y_VACIO
            if bloqueo[i]:
                u = 0.0                                          # 86E/86M: orden de cierre total de agujas
            else:
                err = (1.0 - w[i]) - bp * (y[i] - y0[i]) if not red[i] else -bp * (y[i] - y0[i])
                I_n = I[i] + Ki * err * dt; u_raw = y0[i] + Kp * err + I_n
                if 0.0 <= u_raw <= 1.0:
                    I[i] = I_n
                u = float(np.clip(y0[i] + Kp * err + I[i], 0, 1))
            rate = (1 / Tapert) if u > y[i] else (1 / Tcierre)
            y[i] += np.clip((u - y[i]) / Tg, -rate, rate) * dt
            y[i] = max(0.0, y[i])
            if not red[i] and (w[i] > 1.02 or bloqueo[i]):
                defl_st[i] = True                                # entra con sobrevelocidad > 2 % o con bloqueo
            elif defl_st[i] and not bloqueo[i] and w[i] < 1.003 and y[i] <= Y_VACIO + 0.01:
                defl_st[i] = False                               # sale cuando las agujas ya están en vacío
            defl_on = defl_st[i]
            if i == 0 and not eventos.get("deflector_ok", True):
                defl_on = False
            xd[i] = min(1.0, xd[i] + dt / Tdefl) if defl_on else max(0.0, xd[i] - dt / 8.0)
            if w[i] >= 1.25 and not disp12[i]:                    # 12: sobrevelocidad -> 86M: válvula esférica y contrachorro
                disp12[i] = True; bloqueo[i] = True
            if disp12[i]:
                valv[i] = max(0.0, valv[i] - dt / T_valv)
        Yeff = float(np.sum(y * np.minimum(1.0, valv * 1.0 + 0.0))) / 2
        if Yeff > 1e-5:
            a_ = dt / (Tw * Yeff * Yeff); c_ = q + dt / Tw
            q = (-1 + math.sqrt(1 + 4 * a_ * c_)) / (2 * a_)
            h = (q / Yeff) ** 2
        else:
            q, h = 0.0, 1.0
        Pm = np.zeros(2)
        for i in range(2):
            qi = y[i] * valv[i] * math.sqrt(h)
            Pm[i] = qi * h * (1 - xd[i]) * par(w[i])
            if red[i]:
                w[i] = 1.0
            else:
                freno = 0.15 if disp12[i] and w[i] > 0.01 else 0.0      # contrachorro de frenado (p.u.)
                w[i] += (Pm[i] - P_FRIC * w[i] ** 3 - freno) / (Ta * max(w[i], 0.05)) * dt
                w[i] = max(0.0, w[i])
        out[k] = (w[0], w[1], y[0], y[1], xd[0], xd[1], Pm[0], Pm[1], h, q, valv[0], valv[1])
    return t, out


dt = 0.002
t1, c1 = simular(120, dt, dict(t_disp=1.0))
t2, c2 = simular(120, dt, dict(t_linea=1.0))
t3, c3 = simular(240, dt, dict(t_disp=1.0, deflector_ok=False))
casos = []
for nom, t_, c in (("1. Disparo de la U1 (86E); U2 en el SEIN", t1, c1), ("2. Disparo de la LT 138 kV (rechazo total)", t2, c2),
                   ("3. Disparo de la U1 con falla del deflector", t3, c3)):
    nmax = c[:, 0].max(); hmax = c[:, 8].max(); hmin = c[:, 8].min()
    dP2 = (c[:, 7].max() - c[0, 7]) * 100
    casos.append((nom, nmax, hmax, hmin, dP2, c))
put("Ynmaxuno", (casos[0][1] - 1) * 100, 1); put("Ynmaxdos", (casos[1][1] - 1) * 100, 1); put("Ynmaxtres", (casos[2][1] - 1) * 100, 1)
put("Yrpmuno", casos[0][1] * n0, 0); put("Yrpmdos", casos[1][1] * n0, 0); put("Yrpmtres", casos[2][1] * n0, 0)
put("Yhuno", (casos[0][2] - 1) * 100, 1); put("Yhdos", (casos[1][2] - 1) * 100, 1); put("Yhtres", (casos[2][2] - 1) * 100, 1)
put("YdPdos", casos[0][4], 1); put("YdPMW", casos[0][4] / 100 * R["Pe"] / 2e3, 2)
put("Ywemb", W_EMB, 2); put("YTvalv", T_valv, 0); put("Yrpmemb", W_EMB * n0, 0)
put("YhuncomaMca", (casos[1][2] - 1) * Hn, 1)
put("YPdispMW", R["Pe"] / 2e3, 2)
t12 = t3[np.argmax(c3[:, 0] >= 1.25)] - 1.0 if (c3[:, 0] >= 1.25).any() else float("nan")
put("Ytdoce", t12, 1)
filas = [f"{n} & {nm * n0:.0f} (+{(nm - 1) * 100:.1f}~\\%) & +{(hx - 1) * 100:.1f} & {(hn - 1) * 100:+.1f} \\\\"
         for n, nm, hx, hn, dp, c in casos]
(RES / "tab_y_casos.tex").write_text("\n".join(filas) + "\n\\bottomrule\n", encoding="utf-8")

fig, ax = plt.subplots(3, 3, figsize=(13, 8.2), sharex="col")
for j, (nom, nm, hx, hn, dp, c) in enumerate(casos):
    t_ = (t1, t2, t3)[j]
    ax[0, j].plot(t_, c[:, 0] * n0, color=ROJ, label="U1"); ax[0, j].plot(t_, c[:, 1] * n0, color=AZ, ls="--", label="U2")
    ax[0, j].axhline(1.25 * n0, color=GR, ls=":", lw=.8); ax[0, j].text(t_[-1], 1.25 * n0, "12 (125 %)", fontsize=6.5, ha="right", va="bottom")
    ax[0, j].set_title(nom, fontsize=8.5); ax[0, j].legend(fontsize=7, frameon=False)
    ax[1, j].plot(t_, c[:, 2], color=ROJ, label="agujas U1"); ax[1, j].plot(t_, c[:, 4], color=AMB, label="deflector U1")
    ax[1, j].plot(t_, c[:, 3], color=AZ, ls="--", label="agujas U2"); ax[1, j].plot(t_, c[:, 5], color=MOR, ls=":", label="deflector U2")
    if j == 2:
        ax[1, j].plot(t_, c[:, 10], color=VER, label="válv. esférica U1")
    ax[1, j].legend(fontsize=6, frameon=False, ncol=2); ax[1, j].set_ylim(-0.05, 1.1)
    ax[2, j].plot(t_, (c[:, 8] - 1) * 100, color=AZ, label="presión en el inyector (Δh %)")
    ax2 = ax[2, j].twinx(); ax2.plot(t_, c[:, 7] * R["Pe"] / 2e3, color=VER, ls="--", label="P mecánica U2 (MW)"); ax2.grid(False)
    ax[2, j].set_xlabel("t (s)"); ax[2, j].legend(fontsize=6.5, frameon=False, loc="upper right"); ax2.legend(fontsize=6.5, frameon=False, loc="lower right")
ax[0, 0].set_ylabel("Velocidad (rpm)"); ax[1, 0].set_ylabel("Apertura (p.u.)"); ax[2, 0].set_ylabel("Δh en la tubería (%)")
fig.suptitle("Transitorios de la central con las dos unidades en la misma tubería forzada", fontsize=10.5, weight="bold")
fig.tight_layout(); fig.savefig(FIG / "y_disparos.pdf"); plt.close(fig)

# =====================================================================================
#  4-5. CÁMARA DE CARGA: control de nivel y aliviadero
# =====================================================================================
CC = EC["camara"]
A_cc = CC["area"]; L_alv = R["L_alv"]; C_alv = 2.0
y_min = CC["y"] - CC["banda"]                   # nivel mínimo de operación (sumergencia de Gordon)
c_canal = R["Qd"] / (R["b_c"] * 1.644) + math.sqrt(9.81 * 1.644)   # celeridad de la onda en el canal (v + sqrt(g y))
T_canal = R["L_canal"] / c_canal                # retardo de la onda del canal (s)
put("YAcc", A_cc, 0); put("YTcanal", T_canal, 0); put("Yccanal", c_canal, 2); put("Ymin", y_min, 2)


def camara(t_fin, dt, Q_in, P_cons, Kp_n, Ki_n, unidades, control=True):
    """Nivel de la cámara (m sobre la solera), caudal turbinado y vertido. Q_in(t): llegada por el canal."""
    n = int(t_fin / dt) + 1; t = np.arange(n) * dt
    z = CC["y"]; I = 0.0; Qt = Q_in(0.0); Q0 = Qt; out = np.zeros((n, 5))
    for k in range(n):
        tk = t[k]
        q_max = Qd * (1.0 if unidades(tk) == 2 else 0.5)
        e = z - CC["y"]                                    # error de nivel (+ = sobra agua)
        I += Ki_n * e * dt
        Q_nivel = Q0 + Kp_n * e + I                        # PI de nivel (no mide el caudal del canal: solo el nivel)
        Q_ref = min(P_cons(tk) * Qd, max(0.0, Q_nivel), q_max) if control else min(P_cons(tk) * Qd, q_max)
        if control and Q_ref < Q_nivel:                    # anti-windup cuando manda el despacho
            I -= Ki_n * e * dt
        dQ = np.clip(Q_ref - Qt, -Qd / Tcierre * dt, Qd / Tapert * dt)
        Qt = min(Qt + dQ, q_max)
        h_v = max(0.0, z - CC["y"])
        Q_v = C_alv * L_alv * h_v ** 1.5
        z += (Q_in(tk) - Qt - Q_v) / A_cc * dt
        out[k] = (z, Qt, Q_v, Q_in(tk), Q_ref)
    return t, out


Q_seco = 0.60 * Qd                                       # época seca: el canal trae el 60 % de Qd
Kp_n, Ki_n = 4.0 * A_cc / 120.0, 0.08 * A_cc / 120.0     # m3/s por m, m3/s por m·s (escalados al área)
Q_baja = lambda t: Qd if t < 60 else max(Q_seco, Qd - (Qd - Q_seco) * (t - 60) / 120.0)   # el canal pasa de Qd a 0.6 Qd en 2 min
t4, d4 = camara(900, 0.05, Q_baja, lambda t: 1.0, Kp_n, Ki_n, lambda t: 2)
# comparación sin control de nivel: la central sigue en plena carga y vacía la cámara
t4b, d4b = camara(900, 0.05, Q_baja, lambda t: 1.0, 0.0, 0.0, lambda t: 2, control=False)
# disparo de una unidad a plena carga: el canal sigue trayendo Qd hasta que la bocatoma lo reduce (onda de T_canal)
t5, d5 = camara(900, 0.05, lambda t: Qd, lambda t: 1.0, Kp_n, Ki_n, lambda t: 2 if t < 60 else 1)
z_min4 = d4[:, 0].min(); i_vac = np.where(d4b[:, 0] <= y_min)[0]
t_vac = t4b[i_vac[0]] - 60 if len(i_vac) else float("nan")
z_max5 = d5[:, 0].max(); Qv5 = d5[:, 2].max(); h_v5 = (Qv5 / (C_alv * L_alv)) ** (2 / 3)
put("Ydzmin", (CC["y"] - z_min4) * 100, 0); put("Ytvac", t_vac, 0); put("Yzmaxcinco", (z_max5 - CC["y"]) * 100, 0)
put("YQvcinco", Qv5, 2); put("Yhvcinco", h_v5 * 100, 0); put("YQseco", Q_seco, 2); put("YKpn", Kp_n, 1); put("YKin", Ki_n, 3)
put("Yhalv", CC["h_alv"] * 100, 0)
fig, ax = plt.subplots(1, 2, figsize=(12.5, 3.8))
ax[0].plot(t4, d4[:, 0], color=AZ, label="con control de nivel"); ax[0].plot(t4b, d4b[:, 0], color=ROJ, ls="--", label="sin control de nivel")
ax[0].axhline(y_min, color=ROJ, lw=.8, ls=":"); ax[0].text(5, y_min - 0.12, "nivel mínimo (sumergencia)", fontsize=7, color=ROJ)
ax[0].axhline(CC["y"], color=GR, lw=.8, ls=":"); ax[0].set_ylim(max(0, y_min - 1.5), CC["y"] + 0.6)
ax0 = ax[0].twinx(); ax0.plot(t4, d4[:, 1], color=VER, lw=.9, label="Q turbinado (control)"); ax0.set_ylabel("Q (m³/s)"); ax0.grid(False); ax0.set_ylim(0, Qd * 1.1)
ax[0].set_title(f"A plena carga, el caudal del canal baja de {Qd:.2f} a {Q_seco:.2f} m³/s (t = 60 a 180 s)", fontsize=8.5)
ax[0].set_xlabel("t (s)"); ax[0].set_ylabel("Nivel en la cámara (m sobre la solera)"); ax[0].legend(fontsize=7, frameon=False, loc="lower left")
ax0.legend(fontsize=7, frameon=False, loc="lower right")
ax[1].plot(t5, d5[:, 0], color=AZ, label="nivel"); ax[1].axhline(CC["y"], color=GR, lw=.8, ls=":")
ax1 = ax[1].twinx(); ax1.plot(t5, d5[:, 1], color=VER, ls="--", label="Q turbinado"); ax1.plot(t5, d5[:, 2], color=AMB, label="Q por el aliviadero")
ax1.set_ylabel("Q (m³/s)"); ax1.grid(False); ax1.legend(fontsize=7, frameon=False, loc="center right")
ax[1].set_title("Disparo de una unidad a plena carga (t = 60 s): el exceso se vierte", fontsize=8.5)
ax[1].set_xlabel("t (s)"); ax[1].set_ylabel("Nivel (m sobre la solera)"); ax[1].legend(fontsize=7, frameon=False, loc="upper left")
fig.tight_layout(); fig.savefig(FIG / "y_camara.pdf"); plt.close(fig)

(RES / "valores12.tex").write_text("% Generado por calc/transitorios.py (Vol. 05-F)\n" +
                                   "".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in V.items()), encoding="utf-8")
print("[Y] " + " | ".join(f"{n[:2]} nmax={nm * n0:.0f} rpm h+={(hx - 1) * 100:.1f}% dP2={dp:.1f}%" for n, nm, hx, hn, dp, c in casos)
      + f" | t12={t12:.1f}s | cámara: dz={(CC['y'] - z_min4) * 100:.0f} cm, sin control vacía en {t_vac:.0f} s; disparo: +{(z_max5 - CC['y']) * 100:.0f} cm, Qv={Qv5:.2f}")
