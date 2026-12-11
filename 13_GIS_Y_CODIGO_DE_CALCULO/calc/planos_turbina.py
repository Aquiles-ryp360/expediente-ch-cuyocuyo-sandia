"""
PLANOS DE DISEÑO DE LA TURBINA PELTON (dibujos a escala para láminas A3)
PCH Inambari–Limbani — Curso Centrales Hidroeléctricas, UNA Puno – EPIME

Lee : resultados/turbina.json (generado por turbina_pelton.py), resultados/resultados.json
Salida (figuras/):
  t_rodete_3d.png        render 3D del rodete Pelton (imagen)
  pl_rodete.pdf          lámina PT-01: rodete, vista frontal y corte (Esc. 1:10)
  pl_cuchara.pdf         lámina PT-02: cuchara, vista y cortes (Esc. 1:3)
  pl_inyector.pdf        lámina PT-03: inyector tobera–aguja–servomotor (Esc. 1:5)
Las cotas se dibujan en mm. Las láminas se insertan en LaTeX a 390 mm de ancho, por lo que la escala
indicada se conserva al imprimir en A3.
"""
import json
import math
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Circle, Rectangle, Arc, FancyArrowPatch
from matplotlib.colors import LightSource

BASE = Path(__file__).resolve().parent.parent
RES, FIG = BASE / "resultados", BASE / "figuras"
T = json.load(open(RES / "turbina.json"))
R = json.load(open(RES / "resultados.json"))
MM = 1 / 25.4
W_MM, H_MM = 390.0, 220.0               # área de dibujo de la lámina
plt.rcParams.update({"font.family": "serif", "font.size": 7, "hatch.linewidth": 0.4})
AZ, ROJ, VER, GR, AGUA = "#0B3D91", "#C62828", "#2E7D32", "#6b7280", "#9fd0f5"
CL = (0, (14, 3, 2, 3))                 # línea de centro (trazo y punto)

# ---------------------------------------------------------------- geometría (mm)
Dp = T["D"] * 1000; Rp = Dp / 2
d0 = T["d0"] * 1000; dt = T["dt"] * 1000
B, L, Tc = T["B"] * 1000, T["L"] * 1000, T["T"] * 1000
zb = int(T["zb"]); Dext = T["D_ext"] * 1000; Ddisc = T["D_disc"] * 1000; edisc = T["e_disc"] * 1000
smax = T["s_max"] * 1000; dag = T["d_aguja"] * 1000; Diny = T["D_iny"] * 1000; Dpist = T["D_pist"] * 1000
deje = T["d_eje"] * 1000; dcoj = T["d_coj"] * 1000; av = T["a_v"] * 1000
alfa = T["alfa"]; beta2 = T["beta2"]
a_esc, e_esc, tw = 1.2 * d0, 0.35 * d0, max(12.0, 0.12 * d0)
r0, r1 = Ddisc / 2, Dext / 2
D_hub = 1.8 * deje


# ---------------------------------------------------------------- utilidades de dibujo
# factores de escala de las láminas (referencia: rodete de Dp = 1 261 mm dibujado a 1:10 y cuchara a 1:4)
_r = Dp / 1261.0
KR = 1.0 if _r <= 1.05 else (1.5 if _r <= 1.55 else 2.0)        # 1:10, 1:15 o 1:20
KC = 1.0 if _r <= 1.05 else (1.25 if _r <= 1.3 else (1.5 if _r <= 1.55 else 2.0))   # 1:4, 1:5, 1:6 o 1:8


def ejes_escala(fig, x_mm, y_mm, w_mm, h_mm, xmin, ymin, esc):
    """Ejes cuyo contenido queda a escala 1:esc en el papel (unidades de datos = mm reales)."""
    ax = fig.add_axes([x_mm / W_MM, y_mm / H_MM, w_mm / W_MM, h_mm / H_MM])
    ax.set_xlim(xmin, xmin + w_mm * esc); ax.set_ylim(ymin, ymin + h_mm * esc)
    ax.set_aspect("equal"); ax.axis("off")
    return ax


def cota(ax, p1, p2, off, txt, esc, fs=6.2, lado=1):
    """Cota lineal entre p1 y p2, desplazada 'off' mm de papel (perpendicular)."""
    p1, p2 = np.array(p1, float), np.array(p2, float)
    d = p2 - p1; Ld = np.hypot(*d); u = d / Ld; n = np.array([-u[1], u[0]])
    o = off * esc
    a, b = p1 + n * o, p2 + n * o
    s = np.sign(o) if o != 0 else 1
    for p, q in [(p1, a), (p2, b)]:
        ax.plot(*zip(p + n * s * 1.0 * esc, q + n * s * 1.5 * esc), color="k", lw=0.3, zorder=9)
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="<|-|>", mutation_scale=5, lw=0.45, color="k", shrinkA=0, shrinkB=0, zorder=9))
    ang = math.degrees(math.atan2(u[1], u[0]))
    if ang > 90.1: ang -= 180
    if ang < -89.9: ang += 180
    m = (a + b) / 2 + n * s * 1.9 * esc * lado
    if txt:
        ax.text(*m, txt, rotation=ang, ha="center", va="center", fontsize=fs, bbox=dict(fc="white", ec="none", pad=0.2), zorder=10)


def diam(ax, c, r, ang_deg, txt, esc, fs=6.2, ext=14):
    """Cota de diámetro tipo radio: flecha desde el centro hasta la circunferencia y texto exterior."""
    c = np.array(c, float); u = np.array([math.cos(math.radians(ang_deg)), math.sin(math.radians(ang_deg))])
    b = c + u * r
    ax.add_patch(FancyArrowPatch(c + u * 0.25 * r, b, arrowstyle="-|>", mutation_scale=6, lw=0.45, color="k", shrinkA=0, shrinkB=0, zorder=9))
    t = b + u * ext * esc
    ax.plot(*zip(b, t), color="k", lw=0.45)
    h = np.array([1.0 if u[0] >= 0 else -1.0, 0.0])
    ax.plot(*zip(t, t + h * 4 * esc), color="k", lw=0.45)
    ax.text(*(t + h * 4.6 * esc), txt, fontsize=fs, ha="left" if u[0] >= 0 else "right", va="center",
            bbox=dict(fc="white", ec="none", pad=0.2), zorder=10)


def rot(p, ang, c=(0, 0)):
    c = np.asarray(c); p = np.asarray(p) - c
    ca, sa = math.cos(ang), math.sin(ang)
    return np.c_[ca * p[:, 0] - sa * p[:, 1], sa * p[:, 0] + ca * p[:, 1]] + c


def titulo(ax, x, y, txt, sub=None):
    ax.text(x, y, txt, fontsize=8.5, weight="bold", ha="center", va="bottom")
    if sub:
        ax.text(x, y, sub, fontsize=6.5, ha="center", va="top", style="italic")


def linea_centro(ax, p1, p2, lw=0.35, color="#444"):
    ax.plot(*zip(p1, p2), ls=CL, lw=lw, color=color)


def tabla_texto(fig, x_mm, y_mm, w_mm, filas, titulo_tab, fs=6.0, col1=0.58):
    ax = fig.add_axes([x_mm / W_MM, y_mm / H_MM, w_mm / W_MM, (len(filas) + 1.6) * 4.1 / H_MM]); ax.axis("off")
    tb = ax.table(cellText=filas, colLabels=["Parámetro", "Valor"], loc="upper center", cellLoc="left",
                  colWidths=[col1, 1 - col1], bbox=[0, 0, 1, 1])
    tb.auto_set_font_size(False); tb.set_fontsize(fs)
    for (r_, c_), cell in tb.get_celld().items():
        cell.set_linewidth(0.35)
        if r_ == 0:
            cell.set_facecolor(AZ); cell.set_text_props(color="white", weight="bold", ha="center")
    ax.set_title(titulo_tab, fontsize=7, weight="bold", pad=2)
    return ax


# ---------------------------------------------------------------- silueta de la cuchara (vista axial)
from shapely.geometry import Polygon as SPoly, box as sbox
from shapely import affinity


def silueta_cuchara():
    """Silueta (r, t) de la cuchara vista según el eje; +t = sentido de giro (dorso adelante)."""
    rc, ar = r0 + 0.56 * L, 0.48 * L
    at, tcen = 0.62 * Tc + tw, -0.12 * Tc
    ph = np.linspace(0, 2 * np.pi, 120)
    cuerpo = SPoly(np.c_[rc + ar * np.cos(ph), tcen + at * np.sin(ph)])
    cuello = SPoly([(r0 - 12, tcen - 0.42 * at), (rc - 0.3 * ar, tcen - 0.62 * at), (rc - 0.3 * ar, tcen + 0.70 * at),
                    (r0 - 12, tcen + 0.48 * at)])
    sil = cuerpo.union(cuello)
    # escotadura: corte en V en la punta, del lado de ataque del chorro (atrás, -t)
    v = SPoly([(rc + ar + 30, tcen - at - 20), (rc + ar + 30, tcen + 0.15 * at), (rc + ar - e_esc, tcen - 0.30 * at)])
    sil = sil.difference(v)
    sil = affinity.rotate(sil, -12, origin=(r0, 0))
    labio = np.c_[rc + (ar - tw) * np.cos(ph[30:92]), tcen + (at - tw) * np.sin(ph[30:92])]   # borde de la cazoleta
    labio = rot(labio, math.radians(-12), c=(r0, 0))
    return np.array(sil.exterior.coords), labio


def cuchara_global(theta):
    sil, labio = silueta_cuchara()
    er = np.array([math.cos(theta), math.sin(theta)]); et = np.array([-math.sin(theta), math.cos(theta)])
    f = lambda P: np.outer(P[:, 0], er) + np.outer(P[:, 1], et)
    return f(sil), f(labio)


# ================================================================= 3D
def _quads(P):
    """P: malla (n, m, 3) -> lista de cuadriláteros."""
    return np.stack([P[:-1, :-1], P[1:, :-1], P[1:, 1:], P[:-1, 1:]], axis=2).reshape(-1, 4, 3)


def render_3d(fname="t_rodete_3d.png", elev=22, azim=-40, chorros=True):
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    caras, colores = [], []

    def add(P, base):
        Q = _quads(P)
        caras.append(Q); colores.append(np.tile(np.array(base, float), (len(Q), 1)))

    th = np.linspace(0, 2 * np.pi, 97)
    acero, oscuro, agua = (0.70, 0.73, 0.77), (0.48, 0.51, 0.55), (0.30, 0.62, 0.88)
    # disco: caras laterales y llanta
    for x_ in (-edisc / 2, edisc / 2):
        rr = np.linspace(D_hub / 2, r0, 6); TH, RR = np.meshgrid(th, rr)
        add(np.stack([np.full_like(TH, x_), RR * np.cos(TH), RR * np.sin(TH)], -1), acero)
    X_, TH = np.meshgrid(np.linspace(-edisc / 2, edisc / 2, 3), th)
    add(np.stack([X_, r0 * np.cos(TH), r0 * np.sin(TH)], -1), oscuro)
    # cubo y eje
    for (xa, xb, rad, col) in [(-1.2 * edisc, 1.2 * edisc, D_hub / 2, oscuro), (-3.0 * edisc, 1.5 * edisc, deje / 2, (0.40, 0.42, 0.46))]:
        X_, TH = np.meshgrid(np.linspace(xa, xb, 4), th)
        add(np.stack([X_, rad * np.cos(TH), rad * np.sin(TH)], -1), col)
        for x_ in (xa, xb):
            rr = np.linspace(0, rad, 3); TH2, RR = np.meshgrid(th, rr)
            add(np.stack([np.full_like(TH2, x_), RR * np.cos(TH2), RR * np.sin(TH2)], -1), col)
    # cucharas: dos cazoletas semielipsoidales abiertas hacia atrás (-t) + arista central
    phi = np.linspace(0, np.pi, 22); psi = np.linspace(0, np.pi, 12)
    PH, PS = np.meshgrid(phi, psi)
    ar, ax_, at = L / 2, B / 4, Tc
    for k in range(zb):
        thb = 2 * np.pi * k / zb
        er = np.array([0, math.cos(thb), math.sin(thb)]); et = np.array([0, -math.sin(thb), math.cos(thb)])
        ez = np.array([1.0, 0, 0])
        rc = r0 + 0.52 * L
        for sgn in (-1, 1):
            u = ar * np.cos(PH); v = ax_ * np.sin(PH) * np.cos(PS); w = at * np.sin(PH) * np.sin(PS)
            P = (rc + u)[..., None] * er + (sgn * B / 4 + v)[..., None] * ez + (w - 0.2 * at)[..., None] * et
            add(P, acero)
        # raíz (cuello) entre disco y cuchara
        uu = np.linspace(r0 - 10, r0 + 0.15 * L, 2); vv = np.linspace(-0.28 * B, 0.28 * B, 2)
        U, Vv = np.meshgrid(uu, vv)
        for tt in (-0.2 * at, 0.35 * at):
            P = U[..., None] * er + Vv[..., None] * ez + np.full_like(U, tt)[..., None] * et
            add(P, oscuro)
    if chorros:
        ang = np.linspace(0, 2 * np.pi, 25)
        for (p0, dvec) in [(np.array([0, -1080.0, -Rp]), np.array([0, 1.0, 0])), (np.array([0, -Rp, 1040.0]), np.array([0, 0, -1.0]))]:
            tt = np.linspace(0, 760, 3); TT, AA = np.meshgrid(tt, ang)
            n1 = np.array([1.0, 0, 0]); n2 = np.cross(dvec, n1)
            P = p0 + TT[..., None] * dvec + (d0 / 2) * (np.cos(AA)[..., None] * n1 + np.sin(AA)[..., None] * n2)
            add(P, agua)
    F = np.concatenate(caras); C = np.concatenate(colores)
    # sombreado de Lambert (dos caras) + especular suave
    nrm = np.cross(F[:, 2] - F[:, 0], F[:, 3] - F[:, 1]); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
    luz = np.array([0.55, -0.45, 0.70]); luz /= np.linalg.norm(luz)
    dif = np.abs(nrm @ luz)
    sh = 0.38 + 0.62 * dif
    C = np.clip(C * sh[:, None] + 0.10 * dif[:, None] ** 12, 0, 1)
    fig = plt.figure(figsize=(6.0, 6.0))
    ax = fig.add_subplot(111, projection="3d")
    pc = Poly3DCollection(F, facecolors=C, edgecolors=C, linewidths=0.15)
    ax.add_collection3d(pc)
    lim = 930
    ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim); ax.set_zlim(-lim, lim)
    ax.set_box_aspect((1, 1, 1)); ax.view_init(elev=elev, azim=azim); ax.axis("off")
    fig.subplots_adjust(0, 0, 1, 1)
    fig.savefig(FIG / fname, dpi=300, facecolor="white", bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)
    from PIL import Image, ImageChops                       # recorte de bordes blancos
    im = Image.open(FIG / fname).convert("RGB")
    bb = ImageChops.difference(im, Image.new("RGB", im.size, (255, 255, 255))).getbbox()
    if bb:
        pad = 20
        im.crop((max(bb[0] - pad, 0), max(bb[1] - pad, 0), min(bb[2] + pad, im.width), min(bb[3] + pad, im.height))).save(FIG / fname)


# ================================================================= PT-01 RODETE
def lamina_rodete():
    esc = 10.0 * KR; k = KR                     # escala normalizada según el tamaño del rodete
    fig = plt.figure(figsize=(W_MM * MM, H_MM * MM))
    ax = ejes_escala(fig, 6, 8, 206, 206, -1180 * k, -1060 * k, esc)
    th = np.linspace(0, 2 * np.pi, 400)
    Rc = r1 + 330
    ax.plot(Rc * np.cos(th), Rc * np.sin(th), color=GR, lw=0.6, ls="--")
    ax.text(Rc * 0.60, Rc * 0.62, "Carcasa (contorno interior)", fontsize=6, color=GR, ha="left", rotation=-45)
    ax.add_patch(Circle((0, 0), r0, fc="#e9edf1", ec="k", lw=0.8, zorder=2))
    ax.add_patch(Circle((0, 0), D_hub / 2, fc="#d5dbe1", ec="k", lw=0.7, zorder=2))
    ax.add_patch(Circle((0, 0), deje / 2, fc="white", ec="k", lw=0.7, hatch="////", zorder=2))
    for k in range(8):
        a = 2 * np.pi * k / 8 + np.pi / 8
        ax.add_patch(Circle((0.80 * D_hub / 2 * math.cos(a), 0.80 * D_hub / 2 * math.sin(a)), 9, fc="white", ec="k", lw=0.4, zorder=3))
    for i in range(zb):
        thb = 2 * np.pi * i / zb + np.pi / zb
        P, lab = cuchara_global(thb)
        ax.add_patch(Polygon(P, closed=True, fc="#c9d3dd", ec="k", lw=0.6, zorder=3))
        ax.plot(lab[:, 0], lab[:, 1], color="#55606b", lw=0.4, zorder=4)
    ax.plot(Rp * np.cos(th), Rp * np.sin(th), ls=CL, lw=0.5, color=ROJ, zorder=5)
    linea_centro(ax, (-1150 * KR, 0), (870 * KR, 0)); linea_centro(ax, (0, -1040 * KR), (0, 990 * KR))
    # chorros e inyectores
    zj = int(T["z"]); Lch = 1.30 * Rp
    for kj in range(zj):                                    # chorros tangentes al círculo Pelton, repartidos uniformemente
        a = -math.pi / 2 + 2 * math.pi * kj / zj; tp_ = np.array([Rp * math.cos(a), Rp * math.sin(a)]); tg = np.array([math.sin(a), -math.cos(a)])
        p1_ = tp_ + tg * 60; p0 = tp_ - tg * Lch; nom = str(kj + 1)
        u = (p1_ - p0) / np.hypot(*(p1_ - p0)); n = np.array([-u[1], u[0]])
        ax.add_patch(Polygon([p0 + n * d0 / 2, p1_ + n * d0 / 2, p1_ - n * d0 / 2, p0 - n * d0 / 2], fc=AGUA, ec="#1e6fb0",
                             lw=0.5, alpha=0.85, zorder=6))
        base = p0 - u * 120
        ax.add_patch(Polygon([base + n * 150, p0 + n * dt / 2, p0 - n * dt / 2, base - n * 150], fc="#8d99a6", ec="k", lw=0.6, zorder=7))
        ax.text(*(p0 + u * 160 + n * (-130)), f"Chorro {nom}", fontsize=6.2, color="#1e6fb0",
                ha="center", rotation=0, zorder=8)
        ax.text(*(base + n * 185), f"Inyector {nom}", fontsize=6.2, ha="center", zorder=8)
    # sentido de giro (cuadrante inferior derecho)
    rg = r1 + 115
    ax.add_patch(Arc((0, 0), 2 * rg, 2 * rg, theta1=-70, theta2=-22, lw=0.9, color=AZ))
    a_end = math.radians(-22)
    ax.annotate("", xy=(rg * math.cos(a_end + 0.06), rg * math.sin(a_end + 0.06)), xytext=(rg * math.cos(a_end), rg * math.sin(a_end)),
                arrowprops=dict(arrowstyle="-|>", color=AZ, lw=0.9, mutation_scale=9))
    ax.text((rg + 70) * math.cos(math.radians(-46)), (rg + 70) * math.sin(math.radians(-46)), f"n = {T['n']:.1f} rpm",
            color=AZ, fontsize=6.6, rotation=44, ha="center", va="center")
    diam(ax, (0, 0), Rp, 58, f"Ø{Dp:.0f} (Dp, círculo Pelton)", esc)
    diam(ax, (0, 0), r1, 76, f"Ø{Dext:.0f} (exterior)", esc, ext=10)
    diam(ax, (0, 0), r0, 32, f"Ø{Ddisc:.0f} (disco)", esc, ext=30)
    cota(ax, (-1000 * k, -Rp + d0 / 2), (-1000 * k, -Rp - d0 / 2), -6, f"Ø{d0:.0f}", esc)
    ax.text(-80 * k, -1050 * k, f"VISTA FRONTAL (axial) — ESC. 1:{esc:g}", fontsize=8.5, weight="bold", ha="center", va="bottom")
    ax.text(-1160 * k, 520 * k, f"{zb} cucharas a {360/zb:.2f}°\nGiro antihorario\nvisto desde el\nlado del generador", fontsize=6.4, ha="left", va="top")
    for yy, va in ((975 * k, "top"), (-985 * k, "bottom")):
        ax.text(840 * k, yy, "A", fontsize=10, weight="bold", ha="center", va=va, color=ROJ)
    linea_centro(ax, (840 * k, -930 * k), (840 * k, 920 * k), lw=0.9, color=ROJ)

    # --- corte A-A (meridional)
    ax2 = ejes_escala(fig, 214, 16, 92, 198, -560 * k, -990 * k, esc)
    xh = 1.2 * edisc
    ax2.add_patch(Polygon([(-560 * k, -deje / 2), (xh + 60, -deje / 2), (xh + 60, deje / 2), (-560 * k, deje / 2)], fc="#dfe4ea", ec="k", lw=0.6))
    linea_centro(ax2, (-560 * k, 0), (xh + 170, 0))
    ax2.add_patch(Rectangle((xh, -0.62 * deje), 70, 1.24 * deje, fc="#c8ced6", ec="k", lw=0.6))
    for sg in (1, -1):
        hub = [(-xh, sg * deje / 2), (xh, sg * deje / 2), (xh, sg * D_hub / 2), (edisc / 2, sg * D_hub / 2),
               (edisc / 2, sg * r0), (-edisc / 2, sg * r0), (-edisc / 2, sg * D_hub / 2), (-xh, sg * D_hub / 2)]
        ax2.add_patch(Polygon(hub, fc="white", ec="k", lw=0.7, hatch="////"))
        # cuchara en vista: dos cazoletas, escotadura central, raíz
        yb0 = r0 - 20; ytop = r1; ynot = r1 - e_esc
        xs = np.linspace(-B / 2, B / 2, 121)
        cup = ytop - 0.10 * L * ((np.abs(xs) - B / 4) / (B / 4)) ** 2
        cup = np.where(np.abs(xs) < a_esc / 2, np.minimum(cup, ynot + (ytop - ynot) * (np.abs(xs) / (a_esc / 2)) ** 2.2), cup)
        perfil = np.c_[xs, cup]
        poly = np.vstack([[[-0.28 * B, yb0], [-B / 2, r0 + 0.30 * L]], perfil, [[B / 2, r0 + 0.30 * L], [0.28 * B, yb0]]])
        poly[:, 1] *= sg
        ax2.add_patch(Polygon(poly, fc="#c9d3dd", ec="k", lw=0.6))
        ax2.plot([0, 0], [sg * yb0, sg * ynot], color="k", lw=0.4)
        for cx in (-B / 4, B / 4):                        # cazoletas (aristas ocultas)
            e_ = np.linspace(0, 2 * np.pi, 60)
            ax2.plot(cx + 0.21 * B * np.cos(e_), sg * (r0 + 0.62 * L) + sg * 0.33 * L * np.sin(e_), ls="--", color=GR, lw=0.4)
        ax2.add_patch(Rectangle((-d0 / 2, sg * Rp - d0 / 2), d0, d0, fc=AGUA, ec="#1e6fb0", lw=0.4, alpha=0.8))
    linea_centro(ax2, (-B / 2 - 60, Rp), (B / 2 + 60, Rp), color=ROJ)
    cota(ax2, (-B / 2, r1), (B / 2, r1), 7, f"B = {B:.0f}", esc)
    cota(ax2, (-edisc / 2, -D_hub / 2 - 60), (edisc / 2, -D_hub / 2 - 60), 0, f"{edisc:.0f}", esc)
    cota(ax2, (B / 2 + 10, 0), (B / 2 + 10, Rp), 12, f"Dp/2 = {Rp:.0f}", esc)
    cota(ax2, (-540 * k, -deje / 2), (-540 * k, deje / 2), -4, f"Ø{deje:.0f}", esc)
    ax2.text(-80 * k, -970 * k, f"CORTE A-A — ESC. 1:{esc:g}", fontsize=8.5, weight="bold", ha="center", va="bottom")
    ax2.text(-520 * k, deje / 2 + 20, "Eje AISI 4140", fontsize=5.8)
    ax2.text(xh + 10, -0.62 * deje - 30, "Tuerca\nde fijación", fontsize=5.6, va="top")
    ax2.text(-B / 2 - 20, r0 + 0.45 * L, "Cuchara", fontsize=5.8, ha="right")
    ax2.text(-edisc / 2 - 20, 0.5 * (D_hub / 2 + r0), "Disco", fontsize=5.8, ha="right")

    img = plt.imread(FIG / "t_rodete_3d.png")
    axi = fig.add_axes([306 / W_MM, 100 / H_MM, 82 / W_MM, 112 / H_MM]); axi.imshow(img); axi.axis("off")
    axi.set_title("VISTA ISOMÉTRICA (modelo 3D)", fontsize=7, weight="bold", pad=1)
    filas = [["Tipo", f"Pelton eje {'vertical' if int(T['z']) > 2 else 'horizontal'}"], ["Nº de chorros / cucharas", f"{T['z']} / {zb}"],
             ["Diámetro Pelton Dp", f"{Dp:.0f} mm"], ["Diámetro exterior", f"{Dext:.0f} mm"],
             ["Diámetro del chorro d0", f"{d0:.1f} mm"], ["Relación Dp/d0", f"{Dp/d0:.2f}"],
             ["Velocidad nominal", f"{T['n']:.1f} rpm"], ["Embalamiento", f"{T['n_emb']:.0f} rpm"],
             ["Caudal / unidad", f"{T['Qu']:.2f} m³/s"], ["Potencia al eje", f"{T['Pt']:.0f} kW"],
             ["Material", "ASTM A743 CA6NM"], ["Masa estimada", f"{T['m_rod']:.0f} kg"]]
    tabla_texto(fig, 310, 8, 76, filas, "CARACTERÍSTICAS DEL RODETE")
    fig.savefig(FIG / "pl_rodete.pdf"); fig.savefig(FIG / "pl_rodete.png", dpi=170)
    plt.close(fig)


# ================================================================= PT-02 CUCHARA
def perfil_ancho(y):
    """semiancho exterior de la cuchara en función de y (0 = raíz, L = punta)."""
    s = np.clip(y / L, 0, 1)
    return B / 2 * (0.56 + 0.44 * np.sin(np.pi * np.clip(s * 0.95 + 0.05, 0, 1)) ** 0.55)


def lamina_cuchara():
    esc = 4.0 * KC; k = KC
    fig = plt.figure(figsize=(W_MM * MM, H_MM * MM))
    # ---------------- vista frontal (desde el chorro)
    ax = ejes_escala(fig, 8, 26, 140, 186, -280 * k, -250 * k, esc)
    y = np.linspace(0, L, 120)
    w = perfil_ancho(y)
    # escotadura en la punta
    yb = L - e_esc
    cont_r = np.c_[w, y]
    cont_l = np.c_[-w[::-1], y[::-1]]
    xs = np.linspace(-a_esc / 2, a_esc / 2, 40)
    notch = np.c_[xs[::-1], yb + (L - yb) * (np.abs(xs[::-1]) / (a_esc / 2)) ** 2.2]
    cont = np.vstack([np.c_[[-0.56 * B / 2, 0.56 * B / 2], [0, 0]], cont_r[(cont_r[:, 0] < 1e9) & (y < L - 0.5)],
                      [[a_esc / 2, L]], notch, [[-a_esc / 2, L]], cont_l[y[::-1] < L - 0.5]])
    ax.add_patch(Polygon(cont, fc="#dbe2e9", ec="k", lw=0.9))
    # cazoletas (borde interior)
    for sg in (1, -1):
        ph = np.linspace(0, 2 * np.pi, 160)
        cx_, cy_ = B / 4, 0.50 * L
        xr = cx_ + (B / 4 - tw * 0.6) * np.cos(ph)
        yr = cy_ + (0.43 * L) * np.sin(ph)
        xr = np.maximum(xr, 5.0)
        yr = np.minimum(yr, yb - 4)
        xr = np.minimum(xr, perfil_ancho(yr) - tw)
        ax.add_patch(Polygon(np.c_[sg * xr, yr], fc="#b9c6d3", ec="k", lw=0.5))
    ax.plot([0, 0], [0.07 * L, yb], color="k", lw=0.9)                      # arista
    # raíz (unión al disco)
    ax.add_patch(Rectangle((-0.30 * B, -0.22 * L), 0.60 * B, 0.22 * L, fc="white", ec="k", lw=0.6, hatch="\\\\\\\\"))
    ax.text(0, -0.24 * L, "Unión al disco (fundición integral)", fontsize=5.6, ha="center", va="top")
    linea_centro(ax, (0, -0.28 * L), (0, L + 25))
    # líneas de corte
    ya = 0.55 * L
    ax.plot([-0.70 * B, 0.70 * B], [ya, ya], color=ROJ, lw=0.8, ls=CL)
    ax.text(-0.72 * B, ya, "A", fontsize=9, weight="bold", ha="right", va="center", color=ROJ)
    ax.text(0.72 * B, ya, "A", fontsize=9, weight="bold", ha="left", va="center", color=ROJ)
    xb = B / 4
    ax.plot([xb, xb], [-0.28 * L, L + 30], color=ROJ, lw=0.8, ls=CL)
    ax.text(xb, L + 36, "B", fontsize=9, weight="bold", ha="center", va="bottom", color=ROJ)
    ax.text(xb, -0.30 * L, "B", fontsize=9, weight="bold", ha="center", va="top", color=ROJ)
    # cotas
    wmax = perfil_ancho(np.array([0.5 * L]))[0]
    cota(ax, (-B / 2, L), (B / 2, L), 10, f"B = {B:.0f}", esc)
    cota(ax, (-B / 2 - 5, 0), (-B / 2 - 5, L), -9, f"L = {L:.0f}", esc)
    cota(ax, (-a_esc / 2, L), (a_esc / 2, L), 4, f"a = {a_esc:.0f}", esc)
    cota(ax, (B / 2 + 5, yb), (B / 2 + 5, L), 8, f"e = {e_esc:.0f}", esc)
    ax.text(0, -0.46 * L, f"VISTA FRONTAL (desde el chorro) — ESC. 1:{esc:g}", fontsize=8, weight="bold", ha="center")
    ax.annotate("Arista central\n(divisor)", xy=(0, 0.35 * L), xytext=(-0.62 * B, 0.20 * L), fontsize=5.8,
                arrowprops=dict(arrowstyle="-", lw=0.5))
    ax.annotate("Escotadura", xy=(0, yb + 6), xytext=(0.30 * B, L + 18), fontsize=5.8, arrowprops=dict(arrowstyle="-", lw=0.5))

    # ---------------- corte A-A (transversal): perfil de las cazoletas y trayectoria del agua
    ax2 = ejes_escala(fig, 155, 118, 145, 94, -290, -1.75 * Tc, esc)
    x = np.linspace(-B / 2, B / 2, 400)
    xc = B / 4
    def z_in(xv):
        q = np.clip(1 - ((np.abs(xv) - xc) / xc) ** 2, 0, 1)
        return -Tc * np.sqrt(q)
    zi = z_in(x)
    # superficie exterior (espesor tw)
    def z_out(xv):
        q = np.clip(1 - ((np.abs(xv) - xc) / (xc + tw)) ** 2, 0, 1)
        return -(Tc + tw) * np.sqrt(q)
    xo = np.linspace(-B / 2 - tw, B / 2 + tw, 400)
    zo = z_out(xo)
    poly = np.vstack([np.c_[x, zi], np.c_[xo[::-1], zo[::-1]]])
    ax2.add_patch(Polygon(poly, fc="white", ec="k", lw=0.8, hatch="////"))
    ax2.plot(x, zi, color="k", lw=0.9)
    # chorro y trayectoria del agua
    ax2.add_patch(Rectangle((-d0 / 2, 6), d0, 1.1 * Tc, fc=AGUA, ec="#1e6fb0", lw=0.5, alpha=0.9))
    ax2.text(0, 1.18 * Tc, f"Chorro Ø{d0:.0f}", fontsize=6.2, ha="center", va="bottom")
    for sg in (1, -1):
        xx = np.linspace(sg * 8, sg * (B / 2 - 6), 60)
        zz = z_in(xx) + 0.20 * Tc * np.sin(np.pi * np.abs(xx) / (B / 2)) + 6
        ax2.plot(xx, zz, color="#1e6fb0", lw=0.9)
        b2 = math.radians(beta2)
        p_end = np.array([sg * (B / 2 - 2), 4]); d_ = np.array([sg * math.sin(b2), math.cos(b2)])
        ax2.annotate("", xy=p_end + d_ * 70, xytext=p_end, arrowprops=dict(arrowstyle="-|>", color="#1e6fb0", lw=0.9))
        ax2.plot(*zip(p_end, p_end + np.array([0, 85])), color="k", lw=0.3, ls="--")
        ax2.add_patch(Arc(p_end, 120, 120, theta1=90 if sg > 0 else 90 - beta2, theta2=90 + beta2 if sg < 0 else 90,
                          lw=0.5) if False else Arc(p_end, 110, 110, theta1=(90 - beta2) if sg > 0 else 90,
                                                   theta2=90 if sg > 0 else (90 + beta2), lw=0.5))
        ax2.text(*(p_end + np.array([sg * 18, 62])), f"β₂ = {beta2:.0f}°", fontsize=5.8, ha="center")
    ax2.text(0, -0.30 * Tc, "β₁ = 8°", fontsize=5.8, ha="center")
    cota(ax2, (-B / 2, 0), (B / 2, 0), 18, f"B = {B:.0f}", esc)
    cota(ax2, (B / 2 + tw, 0), (B / 2 + tw, -Tc), -9, f"T = {Tc:.0f}", esc)
    cota(ax2, (-B / 2 - tw, -0.2 * Tc), (-B / 2, -0.2 * Tc), -6, f"{tw:.0f}", esc)
    ax2.text(0, -1.70 * Tc, "CORTE A-A — ESC. 1:4", fontsize=8, weight="bold", ha="center")

    # ---------------- corte B-B (longitudinal por el centro de una cazoleta)
    ax3 = ejes_escala(fig, 155, 22, 145, 86, -0.40 * L, -1.80 * Tc, esc)
    yy = np.linspace(0.04 * L, yb, 200)
    zin = -Tc * np.sqrt(np.clip(1 - ((yy - 0.52 * L) / (0.50 * L)) ** 2, 0, 1)) * (1 - 0.15 * (yy / L) ** 3)
    yo = np.linspace(-0.0 * L, L, 200)
    zout = -(Tc + tw) * np.sqrt(np.clip(1 - ((yo - 0.52 * L) / (0.52 * L + tw)) ** 2, 0, 1))
    poly = np.vstack([np.c_[yy, zin], np.c_[yo[::-1], zout[::-1]]])
    ax3.add_patch(Polygon(poly, fc="white", ec="k", lw=0.8, hatch="////"))
    ax3.add_patch(Rectangle((-0.22 * L, -0.55 * Tc), 0.24 * L, 0.55 * Tc, fc="white", ec="k", lw=0.6, hatch="\\\\\\\\"))
    ax3.plot(yy, zin, color="k", lw=0.9)
    ax3.annotate("", xy=(0.50 * L, -0.85 * Tc), xytext=(0.50 * L, 0.55 * Tc),
                 arrowprops=dict(arrowstyle="-|>", color="#1e6fb0", lw=1.0))
    ax3.text(0.53 * L, -0.30 * Tc, "Chorro", fontsize=5.8, color="#1e6fb0")
    cota(ax3, (0, 0.05 * Tc), (L, 0.05 * Tc), 9, f"L = {L:.0f}", esc)
    cota(ax3, (yb, -0.2 * Tc), (L, -0.2 * Tc), -6, f"e = {e_esc:.0f}", esc)
    ax3.text(-0.22 * L, -0.62 * Tc, "Raíz", fontsize=5.6, ha="left", va="top")
    ax3.text(0.40 * L, -1.75 * Tc, "CORTE B-B — ESC. 1:4", fontsize=8, weight="bold", ha="center")

    filas = [["Diámetro del chorro d0", f"{d0:.1f} mm"], ["Ancho B = 3.20 d0", f"{B:.0f} mm"],
             ["Longitud L = 2.80 d0", f"{L:.0f} mm"], ["Profundidad T = 0.95 d0", f"{Tc:.0f} mm"],
             ["Escotadura a = 1.20 d0", f"{a_esc:.0f} mm"], ["Filo–escotadura e = 0.35 d0", f"{e_esc:.0f} mm"],
             ["Espesor de pared", f"{tw:.0f} mm"], ["Ángulo de arista β1", "8°"],
             ["Ángulo de salida β2", f"{beta2:.0f}°"], ["Número de cucharas", f"{zb}"],
             ["Paso angular", f"{360/zb:.2f}°"], ["Material", "CA6NM (13Cr-4Ni)"],
             ["Acabado interior", "Ra ≤ 1.6 µm, pulido"], ["Recubrimiento", "WC-CoCr (HVOF), opcional"]]
    tabla_texto(fig, 306, 70, 80, filas, "DIMENSIONES DE LA CUCHARA")
    axn = fig.add_axes([306 / W_MM, 10 / H_MM, 80 / W_MM, 52 / H_MM]); axn.axis("off")
    axn.text(0, 1, "Proporciones según Mataix (1975), Zhang (2016)\ny Thake (2000). La geometría final del\n"
             "perfil la define el fabricante mediante\nCFD y ensayo de modelo (IEC 60193).\n\n"
             "Inspección: líquidos penetrantes y\nultrasonido en el 100 % de las cucharas.",
             fontsize=6, va="top", transform=axn.transAxes, linespacing=1.35,
             bbox=dict(boxstyle="round,pad=0.5", fc="#EAF3FF", ec=AZ, lw=0.6))
    fig.savefig(FIG / "pl_cuchara.pdf"); fig.savefig(FIG / "pl_cuchara.png", dpi=170)
    plt.close(fig)


# ================================================================= PT-03 INYECTOR
def _dibujar_inyector(ax, esc, detalle=False):
    """Dibuja el inyector (corte longitudinal) en coordenadas mm con el eje en y = 0 y la boca en x = 0."""
    Ri, e_w = Diny / 2, 22.0
    half = math.radians(40)
    Lcon = (Ri - dt / 2) / math.tan(half)
    x_mouth, x_con0, x_body0 = 0.0, -(Ri - dt / 2) / math.tan(half), -860.0
    sa = math.radians(alfa / 2)
    Lcono = (dag / 2) / math.tan(sa)
    x_tip_c = (dt / 2) / math.tan(sa)
    x_tip = x_tip_c - smax
    x_base = x_tip - Lcono
    agua = Polygon([(x_body0, -Ri), (x_con0, -Ri), (x_mouth, -dt / 2), (x_mouth, dt / 2), (x_con0, Ri), (x_body0, Ri)],
                   fc="#e6f2fc", ec="none", zorder=0)
    ax.add_patch(agua)
    for sg in (1, -1):
        wall = [(x_body0, sg * Ri), (x_con0, sg * Ri), (x_mouth, sg * dt / 2), (x_mouth + 30, sg * dt / 2),
                (x_mouth + 30, sg * (dt / 2 + 35)), (x_con0 + 15, sg * (Ri + e_w)), (x_body0, sg * (Ri + e_w))]
        ax.add_patch(Polygon(wall, fc="white", ec="k", lw=0.8, hatch="////", zorder=2))
        ax.add_patch(Rectangle((x_con0 - 40, sg * (Ri + e_w)), 40, sg * 45, fc="#cfd6de", ec="k", lw=0.5, zorder=2))
    # aguja abierta
    x_cil0 = x_base - 170
    needle = [(x_cil0, -dag / 2), (x_base, -dag / 2), (x_tip, 0), (x_base, dag / 2), (x_cil0, dag / 2),
              (x_cil0 - 55, 32), (x_cil0 - 55, -32)]
    ax.add_patch(Polygon(needle, fc="#c9d3dd", ec="k", lw=0.8, zorder=4))
    # aguja cerrada (trazos)
    xcb = x_tip_c - Lcono
    ax.plot([xcb, x_tip_c, xcb], [dag / 2, 0, -dag / 2], ls="--", color=GR, lw=0.6, zorder=5)
    # chorro
    xj1 = 420 if not detalle else 260
    jet = [(x_mouth, -dt / 2 + 4), (x_mouth + 0.6 * d0, -d0 / 2), (xj1, -d0 / 2), (xj1, d0 / 2), (x_mouth + 0.6 * d0, d0 / 2),
           (x_mouth, dt / 2 - 4)]
    ax.add_patch(Polygon(jet, fc=AGUA, ec="#1e6fb0", lw=0.6, alpha=0.95, zorder=1))
    geo = dict(Ri=Ri, e_w=e_w, Lcon=Lcon, x_con0=x_con0, x_body0=x_body0, x_tip=x_tip, x_tip_c=x_tip_c, x_base=x_base,
               x_cil0=x_cil0, xj1=xj1)
    if detalle:
        return geo
    # tapa posterior, prensaestopas, vástago
    ax.add_patch(Rectangle((x_body0 - 40, -(Ri + e_w)), 40, 2 * (Ri + e_w), fc="white", ec="k", lw=0.8, hatch="////", zorder=2))
    ax.add_patch(Rectangle((x_body0 - 90, -45), 50, 90, fc="#cfd6de", ec="k", lw=0.6, zorder=2))
    xs0, xs1 = x_body0 - 470, x_body0 - 110
    ax.add_patch(Rectangle((xs0 + 100, -30), (x_cil0 - 55) - (xs0 + 100), 60, fc="#dfe4ea", ec="k", lw=0.6, zorder=3))
    # ramal de entrada
    xb0, xb1 = -700, -700 + Diny
    for xw, d_ in ((xb0, -e_w), (xb1, e_w)):
        ax.add_patch(Rectangle((xw, Ri + e_w), d_, 520 - Ri, fc="white", ec="k", lw=0.8, hatch="////", zorder=2))
    ax.add_patch(Rectangle((xb0, Ri), xb1 - xb0, 540 - Ri, fc="#e6f2fc", ec="none", zorder=0))
    ax.annotate("", xy=((xb0 + xb1) / 2, Ri + 20), xytext=((xb0 + xb1) / 2, 500),
                arrowprops=dict(arrowstyle="-|>", color="#1e6fb0", lw=1.2))
    ax.text(xb1 + 40, 470, "Agua desde el\ndistribuidor", fontsize=6, color="#1e6fb0", va="top")
    # cruceta guía
    for sg in (1, -1):
        ax.add_patch(Rectangle((-560, sg * 30), 140, sg * (Ri - 30), fc="#e9edf1", ec="k", lw=0.5, zorder=3))
    ax.text(-490, -Ri - 80, "Cruceta guía", fontsize=5.8, ha="center", va="top")
    ax.plot([-490, -490], [-Ri - 70, -Ri + 30], color="k", lw=0.4)
    # servomotor
    Rs = Dpist / 2
    ax.add_patch(Rectangle((xs0, -(Rs + 40)), xs1 - xs0, 2 * (Rs + 40), fc="white", ec="k", lw=0.8, hatch="////", zorder=2))
    ax.add_patch(Rectangle((xs0 + 30, -Rs), xs1 - xs0 - 60, 2 * Rs, fc="#fff3c4", ec="k", lw=0.5, zorder=3))
    ax.add_patch(Rectangle((xs0 + 120, -Rs), 40, 2 * Rs, fc="#c9d3dd", ec="k", lw=0.6, zorder=4))
    for xp, lab in [(xs0 + 60, "A"), (xs1 - 60, "B")]:
        ax.add_patch(Rectangle((xp - 12, Rs + 40), 24, 45, fc="#cfd6de", ec="k", lw=0.5))
        ax.text(xp, Rs + 95, f"Aceite {lab}", fontsize=5.6, ha="center")
    ax.text((xs0 + xs1) / 2, -(Rs + 70), f"Servomotor Ø{Dpist:.0f} mm\n(aceite 60 bar)", fontsize=6.0, ha="center", va="top")
    # deflector
    piv = np.array([170, dt / 2 + 150])
    defl = np.array([[0, 0], [230, -100], [245, -85], [12, 18]])
    ax.add_patch(Polygon(defl + piv, fc="#b8c2cc", ec="k", lw=0.7, zorder=5))
    ax.add_patch(Polygon(rot(defl, math.radians(-16)) + piv, fc="none", ec=ROJ, lw=0.6, ls="--", zorder=5))
    ax.add_patch(Circle(piv, 14, fc="white", ec="k", lw=0.7, zorder=6))
    ax.text(piv[0] - 20, piv[1] + 40, "Deflector\n(rojo: actuado)", fontsize=5.8, zorder=6, ha="center")
    ax.annotate("", xy=(xj1 + 60, 0), xytext=(xj1 - 30, 0), arrowprops=dict(arrowstyle="-|>", color="#1e6fb0", lw=1.2))
    ax.text(xj1 - 20, -d0 / 2 - 25, "Chorro", fontsize=6.2, color="#1e6fb0", va="top")
    linea_centro(ax, (xs0 - 40, 0), (xj1 + 90, 0))
    cota(ax, (x_body0 + 80, -Ri), (x_body0 + 80, Ri), -6, f"Ø{Diny:.0f}", esc)
    cota(ax, (xs0, -(Rs + 40)), (xb1 + 0, -(Rs + 40)), 0, "", esc) if False else None
    cota(ax, (x_body0 - 40, -(Ri + e_w)), (x_mouth + 30, -(Ri + e_w)), -15, f"{x_mouth + 30 - x_body0 + 40:.0f}", esc)
    # círculo de detalle
    ax.add_patch(Circle((-60, 0), 300, fc="none", ec=ROJ, lw=0.8, ls="--", zorder=7))
    ax.text(-60 - 250, 230, "C", fontsize=10, weight="bold", color=ROJ, zorder=7)
    return geo


def lamina_inyector():
    fig = plt.figure(figsize=(W_MM * MM, H_MM * MM))
    esc = 10.0 * KR; k = KR
    ax = ejes_escala(fig, 6, 30, 206, 182, -1400 * k, -660 * k, esc)
    g_ = _dibujar_inyector(ax, esc)
    ax.text(-480 * k, -650 * k, f"CORTE LONGITUDINAL DEL INYECTOR — ESC. 1:{esc:g}", fontsize=8.5, weight="bold", ha="center", va="bottom")
    # detalle C (1:4)
    e2 = 4.0 * KC
    axd = ejes_escala(fig, 214, 108, 172, 104, -470 * KC, -200 * KC, e2)
    g = _dibujar_inyector(axd, e2, detalle=True)
    linea_centro(axd, (-470 * KC, 0), (g["xj1"] + 20, 0))
    cota(axd, (0, -dt / 2), (0, dt / 2), 10, f"Ø{dt:.1f} (boca)", e2)
    cota(axd, (200, -d0 / 2), (200, d0 / 2), 6, f"Ø{d0:.1f} (chorro)", e2)
    cota(axd, (g["x_base"], -dag / 2), (g["x_base"], dag / 2), -7, f"Ø{dag:.0f}", e2)
    cota(axd, (g["x_tip"], 0), (g["x_tip_c"], 0), -13, f"s máx = {smax:.1f}", e2)
    cota(axd, (g["x_con0"], g["Ri"] + g["e_w"]), (0, g["Ri"] + g["e_w"]), 5, f"{g['Lcon']:.0f}", e2)
    axd.text(-75, dt / 2 + 32, "80°", fontsize=6.4)
    axd.text(g["x_tip"] - 85, 14, f"{alfa:.0f}°", fontsize=6.4, zorder=8)
    axd.text(g["x_tip_c"] - 30, -dt / 2 - 45, "Posición cerrada\nde la aguja (trazos)", fontsize=5.8, color=GR, ha="center", va="top", zorder=10)
    axd.text(-470 + 10, 175, "DETALLE C: TOBERA Y AGUJA — ESC. 1:4", fontsize=8, weight="bold", ha="left", va="top", color=ROJ)
    from matplotlib.patches import FancyBboxPatch
    fig.patches.append(FancyBboxPatch((214 / W_MM, 108 / H_MM), 172 / W_MM, 104 / H_MM, boxstyle="round,pad=0.002",
                                      transform=fig.transFigure, fc="none", ec=ROJ, lw=0.8, ls="--"))
    # ley de apertura
    axc = fig.add_axes([226 / W_MM, 34 / H_MM, 72 / W_MM, 58 / H_MM])
    sa_ = math.radians(alfa / 2)
    s_ = np.linspace(0, 1.15 * smax, 200)
    A = np.pi * s_ * math.sin(sa_) * (dt - s_ * math.sin(sa_) * math.cos(sa_))
    q = np.minimum(A / (np.pi * d0 ** 2 / 4 / 0.9), 1.08)
    axc.plot(s_, q * 100, color=AZ, lw=1.4)
    axc.axvline(smax, color=ROJ, lw=0.8, ls="--"); axc.axhline(100, color=GR, lw=0.6, ls=":")
    axc.text(smax - 2, 20, f"s = {smax:.1f} mm", rotation=90, fontsize=5.6, color=ROJ, ha="right")
    axc.set_xlabel("Carrera de la aguja s (mm)", fontsize=6); axc.set_ylabel("Q / Q nominal (%)", fontsize=6)
    axc.tick_params(labelsize=5.5); axc.grid(True, lw=0.3, alpha=0.5)
    axc.set_title("LEY DE APERTURA DEL INYECTOR", fontsize=7, weight="bold", pad=2)
    filas = [["Caudal por inyector", f"{T['Qj']:.3f} m³/s"], ["Diámetro del chorro d0", f"{d0:.1f} mm"],
             ["Diámetro de boca dt", f"{dt:.1f} mm"], ["Diámetro máx. aguja", f"{dag:.0f} mm"],
             ["Ángulo de la aguja", f"{alfa:.0f}°"], ["Ángulo de la tobera", "80°"],
             ["Carrera máxima", f"{smax:.1f} mm"], ["Diámetro del cuerpo", f"{Diny:.0f} mm"],
             ["Servomotor (aceite 60 bar)", f"Ø{Dpist:.0f} mm"], ["Tiempo de cierre aguja", f"{R['T_cierre']:.0f} s"],
             ["Material aguja / boca", "13Cr-4Ni + WC-CoCr"]]
    tabla_texto(fig, 306, 12, 80, filas, "DATOS DEL INYECTOR", col1=0.55)
    fig.savefig(FIG / "pl_inyector.pdf"); fig.savefig(FIG / "pl_inyector.png", dpi=170)
    plt.close(fig)


if __name__ == "__main__":
    render_3d()
    lamina_rodete()
    lamina_cuchara()
    lamina_inyector()
    (BASE / "resultados" / "valores6.tex").write_text("% Generado por calc/planos_turbina.py\n"
        f"\\newcommand{{\\EscRod}}{{1:{10*KR:g}}}\n\\newcommand{{\\EscCuch}}{{1:{4*KC:g} / 1:4}}\n\\newcommand{{\\EscIny}}{{1:{10*KR:g} / DETALLE 1:{4*KC:g}}}\n")
    print("ok: t_rodete_3d.png, pl_rodete.pdf, pl_cuchara.pdf, pl_inyector.pdf")
