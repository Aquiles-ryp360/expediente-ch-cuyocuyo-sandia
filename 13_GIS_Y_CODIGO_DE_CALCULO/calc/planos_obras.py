"""
PLANOS DE OBRAS Y CASA DE MÁQUINAS + DIMENSIONAMIENTO DEL GENERADOR
PCH Inambari–Limbani — Curso Centrales Hidroeléctricas, UNA Puno – EPIME

Lee : resultados/resultados.json, resultados/turbina.json
Salida:
  figuras/pl_secciones.pdf      lámina PH-01 (secciones típicas de obras hidráulicas)
  resultados/valores4.tex       macros del dimensionamiento del generador (método de Esson)
"""
import importlib.util
import json
import math
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Circle, Rectangle, FancyArrowPatch

BASE = Path(__file__).resolve().parent.parent
RES, FIG = BASE / "resultados", BASE / "figuras"
spec = importlib.util.spec_from_file_location("pt", Path(__file__).resolve().parent / "planos_turbina.py")
pt = importlib.util.module_from_spec(spec); spec.loader.exec_module(pt)
ejes_escala, cota, linea_centro, tabla_texto = pt.ejes_escala, pt.cota, pt.linea_centro, pt.tabla_texto
W_MM, H_MM, MM, CL = pt.W_MM, pt.H_MM, pt.MM, pt.CL
AZ, ROJ, GR, AGUA = pt.AZ, pt.ROJ, pt.GR, pt.AGUA
R = json.load(open(RES / "resultados.json")); T = json.load(open(RES / "turbina.json"))
V = {}


def put(k, v, d=2):
    V[k] = v if isinstance(v, str) else f"{v:,.{d}f}".replace(",", "\\,")


# =====================================================================================
# DIMENSIONAMIENTO PRELIMINAR DEL GENERADOR (ecuación de salida de Esson)
# =====================================================================================
S_kVA = R["Sg_nom"]; n = R["n_turb"]; p = R["polos"]; ns = n / 60
n_emb = T["n_emb"] / 60
Bav, ac, Kw = 0.58, 28000.0, 0.955                 # carga magnética (T), eléctrica (A/m), factor de devanado
C0 = 11 * Kw * Bav * ac * 1e-3                     # kVA·s/m³
D2L = S_kVA / (C0 * ns)
K_LT = 1.5                                         # relación L/tau adoptada (rango usual 1-3 en hidrogeneradores)
Dg = round((D2L * p / (K_LT * math.pi)) ** (1 / 3), 2)   # D^2 L = D2L y L = K_LT * pi D / p
Lg = D2L / Dg ** 2
V_EMB_MAX = 130.0                                  # m/s, velocidad periférica admisible en embalamiento (llanta laminada)
if math.pi * Dg * n_emb > V_EMB_MAX:               # si se excede, se reduce D y se alarga L
    Dg = round(V_EMB_MAX / (math.pi * n_emb), 2); Lg = D2L / Dg ** 2
tau = math.pi * Dg / p
v_nom = math.pi * Dg * ns; v_emb = math.pi * Dg * n_emb
# inercia del rotor (llanta + polos como corona; cubo y eje)
rho_eq = 7850 * 0.75
Di_llanta = max(0.6, Dg - 2 * (0.12 * Dg + 0.15))   # diámetro interior de la llanta (polos + llanta laminada)
m_corona = rho_eq * math.pi / 4 * (Dg ** 2 - Di_llanta ** 2) * Lg
J_corona = m_corona * ((Dg / 2) ** 2 + (Di_llanta / 2) ** 2) / 2
m_cubo = 2500.0; J_cubo = m_cubo * 0.30 ** 2 / 2
J_gen = J_corona + J_cubo
J_rod = 0.5 * 0.0 + 0
J_rod = 354.0 if "J_rod" not in T else T["J_rod"]
J_disp = J_gen + J_rod
J_req = R["J_req"]
falta = max(0.0, J_req - J_disp)
# volante de inercia de acero si hace falta
Dv, ev = 1.80, 0.18
m_vol = 7850 * math.pi / 4 * Dv ** 2 * ev
J_vol = m_vol * (Dv / 2) ** 2 / 2
m_rotor = m_corona + m_cubo
m_gen = 2.2 * m_rotor
D_est = Dg + 0.45; D_carc = D_est + 0.35
L_carc = Lg + 2 * 0.35 + 0.30
for k, v, d in [("GBav", Bav, 2), ("Gac", ac / 1000, 0), ("GKw", Kw, 3), ("GCcero", C0, 1), ("GDdosL", D2L, 3), ("GDg", Dg, 2),
                ("GLg", Lg, 3), ("Gtau", tau, 3), ("GLtau", Lg / tau, 2), ("Gvnom", v_nom, 1), ("Gvemb", v_emb, 1),
                ("Gmcorona", m_corona / 1000, 2), ("GJcorona", J_corona / 1000, 2), ("GJgen", J_gen / 1000, 2),
                ("GJrod", J_rod / 1000, 3), ("GJdisp", J_disp / 1000, 2), ("GJreq", J_req / 1000, 2), ("GJfalta", falta / 1000, 2),
                ("GDv", Dv, 2), ("Gev", ev, 2), ("Gmvol", m_vol / 1000, 2), ("GJvol", J_vol / 1000, 2),
                ("GJtotal", (J_disp + (J_vol if falta > 0 else 0)) / 1000, 2), ("Gmrotor", m_rotor / 1000, 1),
                ("Gmgen", m_gen / 1000, 1), ("GDest", D_est, 2), ("GDcarc", D_carc, 2), ("GLcarc", L_carc, 2),
                ("Gns", ns, 3), ("Gnemb", n_emb, 2)]:
    put(k, v, d)
put("Gvolante", "SÍ" if falta > 0 else "NO")
with open(RES / "valores4.tex", "w") as fh:
    fh.write("% Generado por calc/planos_obras.py\n")
    for k, v in V.items():
        fh.write(f"\\newcommand{{\\{k}}}{{{v}}}\n")


def nivel(ax, x, z, txt, esc, lado=1, color="k"):
    """Símbolo de cota de nivel (triángulo) con texto."""
    h = 2.2 * esc
    ax.add_patch(Polygon([(x, z), (x - 0.7 * h, z + h), (x + 0.7 * h, z + h)], fc="white", ec=color, lw=0.6, zorder=9))
    ax.plot([x - 2.2 * h * (lado < 0), x + 2.2 * h * (lado > 0)], [z, z], color=color, lw=0.5, zorder=9)
    ax.text(x + lado * 1.0 * h, z + 1.25 * h, txt, fontsize=5.8, ha="left" if lado > 0 else "right", va="bottom", color=color, zorder=10)


def hatch_rect(ax, x, y, w, h, hatch="////", fc="white", lw=0.7, z=2):
    ax.add_patch(Rectangle((x, y), w, h, fc=fc, ec="k", lw=lw, hatch=hatch, zorder=z))


# =====================================================================================
# PM-01  CASA DE MÁQUINAS
# =====================================================================================
def lamina_casa():
    fig = plt.figure(figsize=(W_MM * MM, H_MM * MM))
    esc_m = 0.200                                  # 1:200 -> 1 mm de papel = 0.200 m
    # ---------------- PLANTA
    ax = ejes_escala(fig, 4, 68, 174, 142, -2.4, -8.6, esc_m)
    Lx, Ly, e = 30.0, 14.0, 0.30
    for (x, y, w, h) in [(-e, -e, Lx + 2 * e, e), (-e, Ly, Lx + 2 * e, e), (-e, 0, e, Ly), (Lx, 0, e, Ly)]:
        hatch_rect(ax, x, y, w, h, hatch="....", fc="#e9e5dc", lw=0.6)
    ax.add_patch(Rectangle((-e - 0.01, 5.0), e + 0.02, 4.0, fc="white", ec="none", zorder=3))
    ax.plot([-e, -e], [5.0, 9.0], color="k", lw=0.4, ls="--", zorder=3)
    ax.text(-0.55, 7.0, "Portón 4.0 m", fontsize=5.2, rotation=90, ha="right", va="center")
    for xc in np.arange(0, Lx + 0.01, 5.0):
        for yc in (0.0, Ly):
            ax.add_patch(Rectangle((xc - 0.25, yc - 0.25), 0.5, 0.5, fc="#9aa3ad", ec="k", lw=0.5, zorder=4))
    for yr_ in (0.6, Ly - 0.6):
        ax.plot([0, Lx], [yr_, yr_], color="#7a5a00", lw=0.7, ls=(0, (8, 3)))
    ax.add_patch(Rectangle((0, 0), 7.0, Ly, fc="#f3f6f9", ec=GR, lw=0.4, ls="--", zorder=0))
    ax.text(3.5, 2.0, "ÁREA DE\nMONTAJE", fontsize=5.8, ha="center", weight="bold", color="#455")
    for (x0, y0, w, h, t) in [(23.5, 0, 6.5, 4.4, "SALA DE\nCONTROL"), (23.5, 4.4, 3.2, 2.8, "CELDAS\n13.8 kV"),
                              (26.7, 4.4, 3.3, 2.8, "SS.AA.\nBATERÍAS")]:
        ax.add_patch(Rectangle((x0, y0), w, h, fc="#eef4fb", ec="k", lw=0.6, zorder=1))
        ax.text(x0 + w / 2, y0 + h / 2, t, fontsize=5.2, ha="center", va="center", weight="bold", color=AZ)
    # canal de descarga (bajo piso) hacia el río
    ax.add_patch(Polygon([(8.6, 8.1), (Lx + 2.4, 8.1), (Lx + 2.4, -8.0), (Lx + 0.6, -8.0), (Lx + 0.6, 9.9), (8.6, 9.9)],
                         fc="#d8ecfb", ec="#1e6fb0", lw=0.6, ls="--", zorder=0))
    ax.text(Lx + 1.5, -4.0, "Canal de descarga\nal río Inambari", fontsize=5.0, rotation=90, ha="center", va="center", color="#1e6fb0")
    xs_u = [11.0, 19.0]
    yr = 9.0
    Dc, Bc = T["D_ext"] + 0.85, 1.6
    for k_, xu in enumerate(xs_u):
        ax.add_patch(Rectangle((xu - Dc / 2, yr - Bc / 2), Dc, Bc, fc="#c9d3dd", ec="k", lw=0.8, zorder=5))
        ax.add_patch(Rectangle((xu - T["D_ext"] / 2, yr - T["B"] / 2), T["D_ext"], T["B"], fc="#aab6c2", ec="k", lw=0.5, zorder=6))
        ax.add_patch(Rectangle((xu - D_carc / 2, 3.4), D_carc, L_carc, fc="#e2e7ec", ec="k", lw=0.8, zorder=5))
        ax.text(xu, 3.4 + L_carc / 2, f"G{k_+1}", fontsize=6.4, ha="center", va="center", weight="bold", zorder=7)
        if falta > 0:
            ax.add_patch(Rectangle((xu - Dv / 2, 2.25), Dv, ev, fc="#b0bac4", ec="k", lw=0.5, zorder=5))
        for yb in (2.75, 7.6):
            ax.add_patch(Rectangle((xu - 0.45, yb - 0.25), 0.9, 0.5, fc="#8d99a6", ec="k", lw=0.5, zorder=6))
        ax.plot([xu, xu], [2.0, 9.8], color="k", lw=1.2, zorder=6)
        linea_centro(ax, (xu, 1.4), (xu, 13.6))
        ax.add_patch(Rectangle((xu - Dc / 2 - 1.15, yr - 0.22), 1.15, 0.44, fc="#9ec7ea", ec="k", lw=0.5, zorder=6))
        ax.add_patch(Circle((xu - T["D"] / 2, yr), 0.26, fc="#9ec7ea", ec="k", lw=0.5, zorder=7))
        ax.plot([xu - Dc / 2 - 1.15, xu - Dc / 2 - 1.15, xu], [yr, 11.3, 11.3], color="#1e6fb0", lw=1.8, zorder=4)
        ax.plot([xu - T["D"] / 2, xu - T["D"] / 2], [yr + 0.26, 11.3], color="#1e6fb0", lw=1.6, zorder=4)
        ax.add_patch(Circle((xu, 12.2), 0.55, fc="#d9b44a", ec="k", lw=0.7, zorder=6))
        ax.plot([xu, xu], [11.3, 11.65], color="#1e6fb0", lw=2.6, zorder=5)
        ax.plot([xu, xu], [12.75, Ly + 1.6], color="#1e6fb0", lw=2.8, zorder=3)
        for (tx, ty, num) in [(xu + Dc / 2 + 0.3, yr, "1"), (xu + D_carc / 2 + 0.3, 3.4 + L_carc / 2, "2"),
                              (xu + 0.7, 12.2, "3"), (xu - Dc / 2 - 1.5, yr + 0.6, "4")]:
            ax.add_patch(Circle((tx + 0.35, ty), 0.42, fc="white", ec="k", lw=0.5, zorder=8))
            ax.text(tx + 0.35, ty, num, fontsize=5.4, ha="center", va="center", zorder=9)
    ax.plot([xs_u[0], xs_u[0], 14.0, 15.0, 16.0, xs_u[1], xs_u[1]], [Ly + 1.6, Ly + 2.3, Ly + 2.3, Ly + 3.0, Ly + 2.3, Ly + 2.3, Ly + 1.6],
            color="#1e6fb0", lw=2.8, zorder=3)
    ax.plot([15.0, 15.0], [Ly + 3.0, Ly + 5.4], color=ROJ, lw=3.8, zorder=3)
    ax.text(15.4, Ly + 4.4, f"Tubería forzada Ø{R['D']*1000:.0f} mm — bifurcación en Y", fontsize=5.4, va="center")
    # transformador (exterior, lado del río)
    ax.add_patch(Rectangle((24.6, -6.2), 3.8, 3.8, fc="#fff3c4", ec="k", lw=0.8, zorder=3))
    ax.add_patch(Rectangle((24.2, -6.6), 4.6, 4.6, fc="none", ec="k", lw=0.5, ls="--", zorder=3))
    ax.text(26.5, -4.3, f"{R['S_T']:.0f} MVA\n6.6/60 kV", fontsize=5.4, ha="center", va="center", weight="bold")
    ax.plot([22.0, 22.0], [-6.8, -1.6], color="k", lw=2.0)
    ax.text(21.7, -4.2, "Muro\ncortafuego", fontsize=5.0, ha="right", va="center")
    ax.annotate("Al patio de llaves 60 kV", xy=(23.0, -7.6), xytext=(14.5, -7.6), fontsize=5.4, va="center",
                arrowprops=dict(arrowstyle="<|-", lw=0.6))
    cota(ax, (0, -e), (Lx, -e), -4, "30.00", esc_m)
    cota(ax, (-e, 0), (-e, Ly), 6, "14.00", esc_m)
    cota(ax, (xs_u[0], 0.9), (xs_u[1], 0.9), 0, "8.00", esc_m)
    for yy in (-1.9, Ly + 0.55):
        ax.text(xs_u[0] + 0.55, yy, "A", fontsize=8.5, weight="bold", color=ROJ, va="bottom")
    ax.plot([xs_u[0] + 0.35, xs_u[0] + 0.35], [-1.8, Ly + 0.5], color=ROJ, lw=0.8, ls=CL)
    ax.text(14.0, -8.5, "PLANTA — ESC. 1:200", fontsize=8.5, weight="bold", ha="center", va="bottom")
    ax.annotate("", xy=(-1.6, 11.6), xytext=(-1.6, 13.8), arrowprops=dict(arrowstyle="-|>", color="#1e6fb0", lw=1.0))
    ax.text(-1.85, 12.7, "Flujo", fontsize=5.0, rotation=90, ha="right", va="center", color="#1e6fb0")

    # ---------------- CORTE A-A
    zf = R["Z_cm"] - 0.90
    ax2 = ejes_escala(fig, 180, 46, 102, 164, -2.6, zf - 8.8, esc_m)
    z_canal = R["Z_lecho"] + 0.5
    hatch_rect(ax2, -0.3, zf - 0.5, 7.8 + 0.3, 0.5, hatch="....", fc="#e9e5dc")
    hatch_rect(ax2, 10.5, zf - 0.5, Ly + 0.3 - 10.5, 0.5, hatch="....", fc="#e9e5dc")
    hatch_rect(ax2, 7.5, z_canal - 0.6, 3.0, 0.6, hatch="....", fc="#e9e5dc")
    hatch_rect(ax2, 7.5, z_canal, 0.3, zf - z_canal, hatch="....", fc="#e9e5dc")
    hatch_rect(ax2, 10.2, z_canal, 0.3, zf - z_canal, hatch="....", fc="#e9e5dc")
    ax2.add_patch(Rectangle((7.8, z_canal), 2.4, R["NAME_desc"] - z_canal, fc=AGUA, ec="none", alpha=0.7, zorder=1))
    hatch_rect(ax2, -0.3, zf, 0.3, 10.5, hatch="....", fc="#e9e5dc")
    hatch_rect(ax2, Ly, zf, 0.3, 10.5, hatch="....", fc="#e9e5dc")
    ax2.plot([-0.8, Ly / 2, Ly + 0.8], [zf + 10.5, zf + 12.3, zf + 10.5], color="k", lw=1.0)
    ax2.plot([-0.3, Ly + 0.3], [zf + 10.5, zf + 10.5], color="k", lw=0.6)
    for xx in np.linspace(1.0, Ly - 1.0, 7):
        ax2.plot([xx, xx], [zf + 10.5, zf + 10.5 + 1.8 * (1 - abs(xx - Ly / 2) / (Ly / 2 + 0.8))], color="k", lw=0.4)
    zr = zf + 7.4
    ax2.add_patch(Rectangle((0.2, zr), Ly - 0.4, 0.9, fc="#f2c94c", ec="k", lw=0.6, zorder=4))
    ax2.add_patch(Rectangle((3.0, zr - 0.6), 1.4, 0.6, fc="#d9a400", ec="k", lw=0.5, zorder=4))
    ax2.plot([3.7, 3.7], [zr - 0.6, zr - 2.6], color="k", lw=0.6); ax2.plot([3.5, 3.9], [zr - 2.6, zr - 2.6], color="k", lw=1.0)
    ax2.text(Ly / 2, zr + 1.1, "Puente grúa 20 t — luz 13.0 m", fontsize=5.4, ha="center", va="bottom", zorder=5)
    zc = R["Z_cm"]
    ax2.add_patch(Rectangle((3.4, zc - D_carc / 2), L_carc, D_carc, fc="#e2e7ec", ec="k", lw=0.8, zorder=5))
    ax2.text(3.4 + L_carc / 2, zc + D_carc / 2 + 0.15, "Generador", fontsize=5.6, ha="center", va="bottom", weight="bold", zorder=6)
    if falta > 0:
        ax2.add_patch(Rectangle((2.25, zc - Dv / 2), ev, Dv, fc="#b0bac4", ec="k", lw=0.5, zorder=5))
        ax2.text(2.35, zc + Dv / 2 + 0.12, "Volante", fontsize=5.0, ha="center", va="bottom")
    for yb in (2.75, 7.6):
        ax2.add_patch(Rectangle((yb - 0.25, zf), 0.5, zc - zf + 0.25, fc="#8d99a6", ec="k", lw=0.5, zorder=5))
    ax2.plot([2.0, 9.8], [zc, zc], color="k", lw=1.4, zorder=6)
    linea_centro(ax2, (1.0, zc), (Ly - 0.6, zc))
    Rc_ = T["D_ext"] / 2 + 0.43
    ax2.add_patch(Rectangle((yr - 0.8, zc - Rc_), 1.6, 2 * Rc_, fc="#c9d3dd", ec="k", lw=0.8, zorder=5))
    ax2.add_patch(Rectangle((yr - T["B"] / 2, zc - T["D_ext"] / 2), T["B"], T["D_ext"], fc="#aab6c2", ec="k", lw=0.5, zorder=6))
    ax2.text(yr, zc + Rc_ + 0.15, "Turbina", fontsize=5.6, ha="center", va="bottom", weight="bold", zorder=6)
    ax2.add_patch(Circle((12.2, zc), 0.55, fc="#d9b44a", ec="k", lw=0.7, zorder=6))
    ax2.plot([10.6, Ly + 2.4], [zc, zc], color="#1e6fb0", lw=3.0, zorder=3)
    nivel(ax2, 0.9, zc + 0.05, f"Eje {zc:.2f}", esc_m)
    nivel(ax2, 0.9, zf, f"NPT {zf:.2f}", esc_m)
    nivel(ax2, 11.6, R["NAME_desc"], f"NAME {R['NAME_desc']:.2f}", esc_m, color="#1e6fb0")
    nivel(ax2, 11.6, z_canal, f"Fondo {z_canal:.2f}", esc_m)
    nivel(ax2, 0.9, zr, f"Riel {zr:.2f}", esc_m)
    nivel(ax2, 0.9, zf + 10.5, f"{zf + 10.5:.2f}", esc_m)
    ax2.annotate("", xy=(yr + 1.25, R["NAME_desc"]), xytext=(yr + 1.25, zc - T["D_ext"] / 2),
                 arrowprops=dict(arrowstyle="<|-|>", lw=0.6, mutation_scale=6))
    ax2.text(yr + 1.4, (R["NAME_desc"] + zc - T["D_ext"] / 2) / 2, f"{zc - T['D_ext']/2 - R['NAME_desc']:.2f} m\nlibres", fontsize=5.4,
             va="center")
    cota(ax2, (-0.3, zf - 0.5), (Ly + 0.3, zf - 0.5), -14, f"{Ly + 0.6:.2f}", esc_m)
    ax2.text(Ly / 2, zf - 8.7, "CORTE A-A — ESC. 1:200", fontsize=8.5, weight="bold", ha="center", va="bottom")

    filas = [["Dimensiones interiores", "30.0 × 14.0 m"], ["Unidades", f"2 Pelton + 2 gen. {R['Sg_nom']:.0f} kVA"],
             ["Separación entre ejes", "8.0 m"], ["Puente grúa", "20 t, luz 13.0 m"],
             ["Pieza más pesada (rotor)", f"≈ {m_rotor/1000:.1f} t"], ["Eje de inyectores", f"{zc:.2f} m s.n.m."],
             ["NAME (Q100) descarga", f"{R['NAME_desc']:.2f} m s.n.m."],
             ["Volante de inercia", f"Ø{Dv:.2f}×{ev:.2f} m ({m_vol/1000:.1f} t)" if falta > 0 else "No requerido"]]
    tabla_texto(fig, 286, 138, 100, filas, "DATOS DE LA CASA DE MÁQUINAS", col1=0.52)
    axn = fig.add_axes([286 / W_MM, 8 / H_MM, 100 / W_MM, 122 / H_MM]); axn.axis("off")
    axn.text(0, 1, "LEYENDA DE EQUIPOS\n"
             f"(1) Turbina Pelton {R['z_iny']} inyectores, eje {'vertical' if R['z_iny'] > 2 else 'horizontal'}\n"
             f"(2) Generador síncrono {R['Sg_nom']:.0f} kVA, {R['V_gen']/1000:.1f} kV\n"
             "(3) Válvula esférica DN 750 con bypass\n"
             "(4) Inyectores Ø450 con servomotor y deflector\n\n"
             "NOTAS\n"
             "1. Cotas en metros; niveles en m s.n.m.\n"
             "2. Turbina hacia aguas arriba y generador hacia\n   el río; ejes perpendiculares a la nave.\n"
             "3. El rodete queda sobre el NAME de Q100: la\n   descarga es libre a presión atmosférica.\n"
             "4. Volante de inercia para GD² ≥ requerido\n   (Vol. 05-B, dimensionamiento del generador).\n"
             "5. Estructura según RNE E.030/E.060; diseño\n   estructural en etapa de ingeniería de detalle.",
             fontsize=5.9, va="top", transform=axn.transAxes, linespacing=1.38,
             bbox=dict(boxstyle="round,pad=0.5", fc="#EAF3FF", ec=AZ, lw=0.6))
    fig.savefig(FIG / "pl_casa_maquinas.pdf"); fig.savefig(FIG / "pl_casa_maquinas.png", dpi=170)
    plt.close(fig)


# =====================================================================================
# PH-01  SECCIONES TÍPICAS DE OBRAS HIDRÁULICAS
# =====================================================================================
def lamina_secciones():
    fig = plt.figure(figsize=(W_MM * MM, H_MM * MM))
    # ---------------- (1) Barraje Creager y poza (1:100)
    e1 = 0.100
    zc = R["Z_cap"]; P = R["P_barr"]; Hd = R["Hd"]; Lp = R["Lpoza"]; y2 = R["y2"]
    zb = zc - P; zp = zb - 0.6
    ax = ejes_escala(fig, 8, 118, 190, 96, -4.0, zp - 2.4, e1)
    x = np.linspace(0, 2.6 * Hd, 80)
    yw = -0.5 * x ** 1.85 / Hd ** 0.85                      # perfil WES/Creager
    xd = x[(zc + yw) >= zp]; yd = yw[(zc + yw) >= zp]
    perfil = np.vstack([[[-1.2, zb - 1.2], [-1.2, zc - 0.25]], [[-0.6, zc - 0.05], [0, zc]], np.c_[xd, zc + yd],
                        [[xd[-1] + 0.8, zp], [xd[-1] + 0.8 + Lp, zp], [xd[-1] + 0.8 + Lp, zp + 0.6], [xd[-1] + 1.2 + Lp, zp + 0.6],
                         [xd[-1] + 1.2 + Lp, zp - 0.8], [-1.2, zp - 0.8]]])
    ax.add_patch(Polygon(perfil, fc="#e9e5dc", ec="k", lw=0.8, hatch="....", zorder=2))
    # agua para Q100
    zw = zc + Hd
    agua_up = [(-4.0, zb), (-4.0, zw), (0, zw), (0, zc), (-1.2, zc - 0.25), (-1.2, zb)]
    ax.add_patch(Polygon(agua_up, fc=AGUA, ec="none", alpha=0.6, zorder=1))
    xs_n = np.linspace(0, xd[-1], 40)
    lam = zc + np.interp(xs_n, x, yw) + np.linspace(Hd * 0.75, R["y1"], 40)
    ax.add_patch(Polygon(np.vstack([np.c_[xs_n, lam], [[xd[-1] + 0.8 + Lp, zp + y2], [xd[-1] + 0.8 + Lp, zp]],
                                    np.c_[xs_n[::-1], zc + np.interp(xs_n[::-1], x, yw)]]), fc=AGUA, ec="none", alpha=0.6, zorder=1))
    ax.plot([xd[-1] + 1.2 + Lp, xd[-1] + 6 + Lp], [zp + 0.6, zb - 0.1], color="k", lw=0.6)
    for k_ in range(9):
        ax.add_patch(Circle((xd[-1] + 1.7 + Lp + k_ * 0.5, zp + 0.35 - 0.05 * k_), 0.22, fc="#bdb6a6", ec="k", lw=0.4, zorder=3))
    ax.text(xd[-1] + 2.6 + Lp, zp - 0.45, "Enrocado", fontsize=5.6, va="top")
    pt_nivel = lambda xx, zz, t, c="k": nivel(ax, xx, zz, t, e1, color=c)
    pt_nivel(-3.85, zw, f"NAME Q100 {zw:.2f}", "#1e6fb0")
    pt_nivel(-3.85, zc, f"Cresta {zc:.2f}")
    pt_nivel(-3.85, zb - 0.02, f"Lecho {zb:.2f}")
    pt_nivel(xd[-1] + 2.2, zp, f"Poza {zp:.2f}")
    cota(ax, (0.1, zc), (0.1, zw), -14, f"Hd = {Hd:.2f}", e1)
    cota(ax, (-1.35, zb), (-1.35, zc), 0, f"P = {P:.2f}", e1)
    cota(ax, (xd[-1] + 0.8, zp - 0.8), (xd[-1] + 0.8 + Lp, zp - 0.8), -6, f"L poza = {Lp:.2f}", e1)
    cota(ax, (xd[-1] + 0.8 + Lp - 0.6, zp), (xd[-1] + 0.8 + Lp - 0.6, zp + y2), 6, f"y2 = {y2:.2f}", e1)
    ax.text(3.5, zp - 2.3, "1. BARRAJE CREAGER Y POZA DISIPADORA — ESC. 1:100", fontsize=7.5, weight="bold", ha="center", va="bottom")
    ax.text(0.4, zc + 0.15, "Perfil WES:\nx^1.85 = 2 Hd^0.85 y", fontsize=5.4, va="bottom")

    # ---------------- (2) Canal (1:25)
    e2 = 0.050
    b, H, t = R["b_c"], R["H_canal"], 0.20
    yc, BL = R["yc"], R["BL"]
    ax2 = ejes_escala(fig, 205, 128, 96, 86, -1.5, -0.95, e2)
    hatch_rect(ax2, -t, -t, b + 2 * t, t, hatch="////")
    hatch_rect(ax2, -t, 0, t, H, hatch="////"); hatch_rect(ax2, b, 0, t, H, hatch="////")
    ax2.add_patch(Rectangle((0, 0), b, yc, fc=AGUA, ec="none", alpha=0.75))
    ax2.add_patch(Rectangle((-t - 0.05, H), b + 2 * t + 0.1, 0.15, fc="none", ec="k", lw=0.6, ls="--"))
    ax2.text(b / 2, H + 0.22, "Losa de cubierta e = 0.15\n(tramos con caída de rocas)", fontsize=5.4, ha="center", va="bottom")
    ax2.plot([-1.4, -t], [H + 0.9, H], color="#7a5a2a", lw=0.8)                    # talud de corte
    ax2.plot([b + t, b + 1.6], [H, H], color="#7a5a2a", lw=0.8)
    ax2.plot([b + t, b + t + 0.4], [-t, -t - 0.4], color="#7a5a2a", lw=0.5, ls="--")
    cota(ax2, (0, -t), (b, -t), -7, f"b = {b:.2f}", e2)
    cota(ax2, (b + t, 0), (b + t, H), -9, f"H = {H:.2f}", e2)
    cota(ax2, (b * 0.3, 0), (b * 0.3, yc), 0, f"y = {yc:.2f}", e2)
    cota(ax2, (-t, H + 0.02), (0, H + 0.02), 4, f"{t:.2f}", e2)
    ax2.text(b / 2, -0.93, "2. CANAL DE CONDUCCIÓN — ESC. 1:50", fontsize=7.5, weight="bold", ha="center", va="bottom")
    ax2.text(-1.35, H + 0.95, "Talud de corte 1:0.5", fontsize=5.4, va="bottom")

    # ---------------- (3) Desarenador en planta (1:250)
    e3 = 0.25
    N = int(R.get("N_nave", 2)); Bn, Ld = R["B_d_nave"], R["L_d"]
    Lcd, Lout = R.get("L_cd", 8.0), R.get("Lt_out", 10.0)
    tw_ = 0.3
    Btot = N * Bn + (N + 1) * tw_
    x_ext = 6 + Lcd + Ld + Lout + 4                      # extensión horizontal total (m)
    PW, PH = 190.0, 100.0                                # panel (mm)
    e3 = max(x_ext / (PW - 8), (Btot + 4) / (PH - 8))    # m por mm de papel (hace caber ancho y alto)
    xmin3 = -6 - (PW * e3 - x_ext) / 2; ymin3 = -(PH * e3) / 2
    ax3 = ejes_escala(fig, 8, 10, PW, PH, xmin3, ymin3, e3)
    x0 = 0.0; xe = x0 + Lcd; xs = xe + Ld; xf = xs + Lout
    env = [(-6.0, -b / 2), (x0, -b / 2), (xe, -Btot / 2), (xs, -Btot / 2), (xf, -b / 2), (xf + 4.0, -b / 2),
           (xf + 4.0, b / 2), (xf, b / 2), (xs, Btot / 2), (xe, Btot / 2), (x0, b / 2), (-6.0, b / 2)]
    ax3.add_patch(Polygon(env, fc=AGUA, ec="k", lw=0.9, alpha=0.55))
    for k in range(N + 1):                                   # N+1 tabiques longitudinales
        yw = -Btot / 2 + k * (Bn + tw_)
        ax3.add_patch(Rectangle((xe, yw), Ld, tw_, fc="#9aa3ad", ec="k", lw=0.5))
    for k in range(N):                                       # naves y compuertas de purga
        yc_ = -Btot / 2 + tw_ + k * (Bn + tw_) + Bn / 2
        ax3.text(xe + Ld / 2, yc_, f"Nave {k+1}", fontsize=5.4, ha="center", va="center")
        ax3.add_patch(Rectangle((xs - 0.2, yc_ - 0.3), 0.4, 0.6, fc="#d9b44a", ec="k", lw=0.4))
    ax3.plot([x0 + Lcd * 0.6] * 2, [-Btot / 2 + 0.3, Btot / 2 - 0.3], color="#1e6fb0", lw=0.8, ls=":")
    ax3.text(x0 + Lcd * 0.55, Btot / 2 + 0.1, "Pantalla difusora", fontsize=5.0, ha="center", va="bottom")
    ax3.annotate("", xy=(xe + Ld / 2 + 3, 0), xytext=(xe + Ld / 2 - 3, 0), arrowprops=dict(arrowstyle="-|>", color="#1e6fb0"))
    ax3.text(xs + 0.3, -Btot / 2 - 1.0, "Compuertas de purga de fondo", fontsize=5.4)
    cota(ax3, (xe, -Btot / 2), (xs, -Btot / 2), -5, f"L = {Ld:.0f}", e3)
    cota(ax3, (x0, -Btot / 2), (xe, -Btot / 2), -5, f"Lcd = {Lcd:.0f}", e3)
    cota(ax3, (xs, -Btot / 2), (xf, -Btot / 2), -5, f"Lsal = {Lout:.0f}", e3)
    cota(ax3, (xe + 2.0, tw_ / 2), (xe + 2.0, tw_ / 2 + Bn), 0, f"B nave = {Bn:.2f}", e3)
    cota(ax3, (-3.5, -b / 2), (-3.5, b / 2), 0, f"{b:.2f}", e3)
    ax3.text(-5.8, b / 2 + 0.4, "Canal desde bocatoma", fontsize=5.6)
    ax3.text(xf + 0.6, b / 2 + 0.4, "Al canal de\nconducción", fontsize=5.6)
    ax3.text(xmin3 + PW * e3 / 2, ymin3 + 0.8, f"3. DESARENADOR DE {N} NAVES (PLANTA) — ESC. 1:{e3*1000:.0f}",
             fontsize=7.5, weight="bold", ha="center", va="bottom")

    # ---------------- (4) Cámara de carga (1:100)
    e4 = 0.100
    zw = R["Z_cc"]; D = R["D"]; hs = R["h_sum"]
    fe = RES / "estructural_conduccion.json"
    K = json.load(open(fe))["camara"] if fe.exists() else dict(L=15, t=0.30, e=0.40, banda=0.0)
    zfondo = zw - (0.30 + D + hs + K["banda"])                 # banda de regulación del control de nivel (Vol. 05-F)
    ax4 = ejes_escala(fig, 205, 12, 96, 108, -2.0, zfondo - 1.9, e4)
    Lcc = 6.0                                       # largo dibujado (tramo interrumpido); el real sale del Vol. 05-D
    tk, ek = K["t"], K["e"]
    hatch_rect(ax4, -tk, zfondo - ek, Lcc + 2 * tk, ek, hatch="////")
    hatch_rect(ax4, -tk, zfondo, tk, zw + 0.6 - zfondo, hatch="////")
    hatch_rect(ax4, Lcc, zfondo + 0.3 + D, tk, zw + 0.6 - (zfondo + 0.3 + D), hatch="////")
    hatch_rect(ax4, Lcc, zfondo - ek, tk, 0.3 + ek, hatch="////")
    for xb in (1.0, 1.3):                                               # símbolo de tramo interrumpido
        ax4.plot([xb, xb + 0.15, xb - 0.15, xb], [zfondo - ek - 0.1, zfondo + 1.0, zfondo + 2.0, zw + 0.7], color="k", lw=0.5)
    ax4.add_patch(Rectangle((0, zfondo), Lcc, zw - zfondo, fc=AGUA, ec="none", alpha=0.6))
    ax4.add_patch(Rectangle((Lcc + tk, zfondo + 0.3), 2.5, D, fc=AGUA, ec="k", lw=0.8))
    ax4.plot([Lcc + 0.3, Lcc + 2.8], [zfondo + 0.3 + D / 2] * 2, ls=CL, lw=0.4, color="#444")
    ax4.plot([3.6, 3.6 + (zw + 0.4 - zfondo) / math.tan(math.radians(75))], [zfondo, zw + 0.4], color="k", lw=1.2)
    ax4.text(3.0, zw + 0.5, "Rejilla fina 75°", fontsize=5.6, ha="right")
    ax4.add_patch(Rectangle((-2.0, zw - R["yc"] - 0.2), 1.7, 0.2, fc="#e9e5dc", ec="k", lw=0.5, hatch="////"))
    ax4.add_patch(Rectangle((-2.0, zw - R["yc"]), 2.0, R["yc"], fc=AGUA, ec="none", alpha=0.6))
    ax4.text(-1.9, zw - R["yc"] - 0.35, "Canal", fontsize=5.6, va="top")
    ax4.plot([Lcc + 0.6, Lcc + 0.6], [zfondo + 0.3 + D, zw + 1.6], color="k", lw=0.6)          # tubo de aireación
    ax4.text(Lcc + 0.7, zw + 1.0, "Tubo de\naireación", fontsize=5.4)
    nivel(ax4, -1.5, zw, f"N. agua {zw:.2f}", e4, color="#1e6fb0")
    nivel(ax4, 1.0, zfondo, f"Fondo {zfondo:.2f}", e4)
    cota(ax4, (Lcc - 0.4, zfondo + 0.3 + D), (Lcc - 0.4, zw), 8, f"hs + banda = {zw - zfondo - 0.3 - D:.2f}", e4)
    cota(ax4, (Lcc + 1.6, zfondo + 0.3), (Lcc + 1.6, zfondo + 0.3 + D), 0, f"Ø {D:.2f}", e4)
    cota(ax4, (0, zfondo - ek), (Lcc, zfondo - ek), -6, f"L = {K['L']:.2f} (ver PC-03)", e4)
    ax4.text(2.6, zfondo - 1.85, "4. CÁMARA DE CARGA (CORTE) — ESC. 1:100", fontsize=7.5, weight="bold", ha="center", va="bottom")
    ax4.text(1.2, zw + 1.25, f"Aliviadero lateral L = {R['L_alv']:.0f} m\nVolumen útil ≥ {R['Vol_cc']:.0f} m³", fontsize=5.6)

    filas = [["Q diseño / captación", f"{R['Qd']:.2f} / {R['Qcap']:.2f} m³/s"], ["Q100 (diseño bocatoma)", f"{R['Q100']:.1f} m³/s"],
             ["Barraje: P / Hd / L", f"{P:.2f} / {Hd:.2f} / {R['B_rio']:.1f} m"], ["Ventana / limpia", f"{R['b_vent']:.1f} / {R['b_limp']:.1f} m"],
             ["Desarenador", f"{N} × {Bn:.2f} × {Ld:.0f} m, h = {R['h_d']:.1f} m"], ["Canal", f"{b:.2f} × {H:.2f} m, S = 0.001"],
             ["Sumergencia (Gordon)", f"{hs:.2f} m"], ["Concreto", "f'c 210–280 kg/cm²"]]
    tabla_texto(fig, 306, 132, 80, filas, "DATOS DE DISEÑO", col1=0.48)
    axn = fig.add_axes([306 / W_MM, 12 / H_MM, 80 / W_MM, 112 / H_MM]); axn.axis("off")
    axn.text(0, 1, "NOTAS\n1. Cotas en m; niveles en m s.n.m.\n2. Secciones típicas de predimensionamiento\n"
             "   (Vol. 05); el diseño estructural\n   y los planos de detalle se elaborarán\n   con topografía y geotecnia.\n"
             "3. Concreto f'c 280 kg/cm² en barraje y\n   poza; f'c 210 kg/cm² en canal y\n   cámara; acero fy 4200 kg/cm².\n"
             "4. Recubrimientos según RNE E.060.",
             fontsize=6.0, va="top", transform=axn.transAxes, linespacing=1.35,
             bbox=dict(boxstyle="round,pad=0.5", fc="#EAF3FF", ec=AZ, lw=0.6))
    fig.savefig(FIG / "pl_secciones.pdf"); fig.savefig(FIG / "pl_secciones.png", dpi=170)
    plt.close(fig)


if __name__ == "__main__":
    # PM-01 (casa de máquinas de eje vertical) se dibuja en calc/planos_cad.py con las medidas del Vol. 05-D
    lamina_secciones()
    print(f"Generador: D={Dg} L={Lg:.3f} tau={tau:.3f} v={v_nom:.1f}/{v_emb:.1f} m/s  Jgen={J_gen/1e3:.2f} Jdisp={J_disp/1e3:.2f} "
          f"Jreq={J_req/1e3:.2f} falta={falta/1e3:.2f}  rotor={m_rotor/1e3:.1f} t  volante J={J_vol/1e3:.2f} m={m_vol/1e3:.2f} t")
