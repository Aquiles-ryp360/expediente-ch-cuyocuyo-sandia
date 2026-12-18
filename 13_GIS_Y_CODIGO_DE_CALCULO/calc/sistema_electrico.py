"""
VOL. 05-F - SUBESTACION, SISTEMA ELECTRICO, BARRAS, CONEXION AL SEIN Y SCADA (PCH Inambari-Limbani)

Todo sale de resultados/*.json y valores*.tex (nada escrito a mano):
  1. Diagrama unifilar DEFINITIVO (PDF para el volumen y DXF para el CAD): figuras/se_unifilar.pdf, dxf/PE-01_Unifilar.dxf
  2. Configuracion y DIMENSIONAMIENTO DE BARRAS:
       - barra 13.8 kV (platina de cobre en celdas metal-clad): corriente (DIN 43671), cortocircuito termico
         (IEC 60865-1 / IEC 60949) y electrodinamico (IEC 60865-1);
       - barra 138 kV (tubo de aluminio 6063-T6): corona (Peek, con densidad del aire del sitio), corriente,
         cortocircuito termico, flecha y esfuerzo por peso y viento.
     Figuras se_barras.pdf (bahias 138 kV) y se_celdas13.pdf (frente de celdas 13.8 kV).
  3. Coordinacion de aislamiento (IEC 60071-1/-2) con correccion por altitud: SET (1027 m) y LT (hasta 4790 m).
  4. Puesta a tierra del neutro del generador (alta resistencia).
  5. Conexion al SEIN: modelo pi exacto de la LT, flujo de potencia a plena carga, perdidas, efecto Ferranti, SIL,
     curva de capacidad P-Q del generador (se_capacidad.pdf, se_perfil_lt.pdf).
  6. Servicios auxiliares CA/CC (se_ssaa.pdf).
  7. SCADA: niveles (se_scada_niveles.pdf), red de comunicaciones (se_scada_red.pdf), pantalla HMI (se_hmi.pdf),
     lazos de control (se_lazos.pdf), diagrama de instrumentacion P&ID (se_pid.pdf), logica de disparo (se_logica.pdf),
     disposicion de la SET (se_set_planta.pdf).
  8. Tablas: equipos, barras, aislamiento, flujo, senales, enclavamientos, matriz disparo->bloqueo.
Lee : resultados/resultados.json, valores.tex, valores7.tex
Sale: figuras/se_*.pdf, dxf/PE-01_Unifilar.dxf, resultados/tab_se_*.tex, resultados/valores10.tex (macros \\H...),
      resultados/sistema_electrico.json
"""
import cmath
import json
import math
import re
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle, FancyArrowPatch, Polygon

BASE = Path(__file__).resolve().parent.parent
RES, FIG, DXF = BASE / "resultados", BASE / "figuras", BASE / "dxf"
FIG.mkdir(exist_ok=True); DXF.mkdir(exist_ok=True)
plt.rcParams.update({"font.family": "serif", "font.size": 8.5})
AZ, AZ2, AMB, ROJ, VER, GR, NE, MOR = "#0B3D91", "#1E88E5", "#FF8F00", "#C62828", "#2E7D32", "#6b7280", "#111111", "#6A1B9A"

R = json.load(open(RES / "resultados.json", encoding="utf-8"))


def macros(nombre):
    txt = (RES / nombre).read_text(encoding="utf-8")
    return {k: float(v.replace("\\,", "")) for k, v in re.findall(r"\\newcommand\{\\(\w+)\}\{([\d.,\\]+)\}", txt)}


M0, M7 = macros("valores.tex"), macros("valores7.tex")
Sg = R["Sg_nom"] / 1e3          # MVA por generador
ST = R["S_T"]                   # MVA del trafo elevador
Vg = R["V_gen"] / 1e3           # kV
Vl = R["V_lin"] / 1e3           # kV
Ig = R["Ig"]                    # A por generador
Llt = R["L_lt"]                 # km
Pe = R["Pe"] / 1e3              # MW en bornes (2 unidades)
fp = R["fp"]
Icc13, ip13 = M0["Iccsseis"], M0["ipsseis"]            # kA en la barra de generacion (Vol. 05)
Icc138 = M0["Iccsesenta"]; ip138 = math.sqrt(2) * 1.8 * Icc138
r_km, x_km = M0["rlkm"], M0["xlkm"]                     # ohm/km de la LT (Vol. 05)
Scc_red = M0["Sccred"]                                  # MVA en la SET Ananea
IT13 = ST * 1e3 / (math.sqrt(3) * Vg)                   # A lado 13.8 kV del trafo
IT138 = ST * 1e3 / (math.sqrt(3) * Vl)
Z_set = R["Z_cm"]                                       # m s.n.m. (SET junto a la casa de maquinas)
Z_lt_max = 4790.0                                       # punto mas alto de la LT (sitio_config / Vol. 06)
V, OUT = {}, {}


def put(k, v, d=2):
    V[k] = v if isinstance(v, str) else f"{v:,.{d}f}".replace(",", "\\,")


def tabla(n, filas):
    (RES / f"tab_se_{n}.tex").write_text("\n".join(filas) + "\n\\bottomrule\n", encoding="utf-8")


def std_sup(x, serie):
    return next(s for s in serie if s >= x)


def caja(ax, x, y, w, h, t, fc="#EAF3FF", ec=AZ, fs=6.8, lw=0.9, weight="normal"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02", fc=fc, ec=ec, lw=lw))
    ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=fs, weight=weight)


def flecha(ax, p, q, c=GR, lw=1.0, estilo="-|>", ms=9, rad=0.0):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=estilo, mutation_scale=ms, color=c, lw=lw,
                                 connectionstyle=f"arc3,rad={rad}"))


# =====================================================================================
#  0. LIENZO DOBLE (matplotlib para el PDF / ezdxf para el DXF) - el unifilar se dibuja una sola vez
# =====================================================================================
class LienzoMpl:
    def __init__(self, ax):
        self.ax = ax

    def linea(self, x0, y0, x1, y1, c=NE, lw=1.1, ls="-"):
        self.ax.plot([x0, x1], [y0, y1], color=c, lw=lw, ls=ls, zorder=2, solid_capstyle="round")

    def rect(self, x, y, w, h, c=NE, lw=1.2, fill="white"):
        self.ax.add_patch(Rectangle((x, y), w, h, fc=fill if fill else "none", ec=c, lw=lw, zorder=4))

    def circ(self, x, y, r, c=NE, lw=1.2, fill=None):
        self.ax.add_patch(Circle((x, y), r, fill=bool(fill), fc=fill or "none", ec=c, lw=lw, zorder=4))

    def texto(self, x, y, s, h=7, ha="left", va="center", c=NE, peso="normal"):
        self.ax.text(x, y, s, fontsize=h, ha=ha, va=va, color=c, weight=peso, zorder=6)

    def flecha(self, x0, y0, x1, y1, c=AZ):
        self.ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=12, color=c, lw=1.4))


class LienzoDxf:
    CAPA = {NE: "EQUIPOS", AZ: "BARRAS", VER: "TIERRA", GR: "TEXTO", ROJ: "PROTECCION", AMB: "TRAFO", AZ2: "BARRAS"}

    def __init__(self, esc=1.0):
        import ezdxf
        self.doc = ezdxf.new("R2010", setup=True, units=6)
        for n, col in {"EQUIPOS": 7, "BARRAS": 5, "TIERRA": 3, "TEXTO": 8, "PROTECCION": 1, "TRAFO": 30, "ZONAS": 6}.items():
            self.doc.layers.add(n, color=col)
        self.msp = self.doc.modelspace(); self.e = esc

    def _capa(self, c):
        return self.CAPA.get(c, "EQUIPOS")

    def linea(self, x0, y0, x1, y1, c=NE, lw=1.1, ls="-"):
        self.msp.add_line((x0 * self.e, y0 * self.e), (x1 * self.e, y1 * self.e),
                          dxfattribs={"layer": "ZONAS" if ls != "-" else self._capa(c),
                                      "lineweight": int(min(211, max(13, lw * 35)))})

    def rect(self, x, y, w, h, c=NE, lw=1.2, fill="white"):
        e = self.e
        self.msp.add_lwpolyline([(x * e, y * e), ((x + w) * e, y * e), ((x + w) * e, (y + h) * e), (x * e, (y + h) * e)],
                                close=True, dxfattribs={"layer": self._capa(c)})

    def circ(self, x, y, r, c=NE, lw=1.2, fill=None):
        self.msp.add_circle((x * self.e, y * self.e), r * self.e, dxfattribs={"layer": self._capa(c)})

    def texto(self, x, y, s, h=7, ha="left", va="center", c=NE, peso="normal"):
        from ezdxf.enums import TextEntityAlignment as TA
        al = {("left", "center"): TA.MIDDLE_LEFT, ("center", "center"): TA.MIDDLE_CENTER, ("right", "center"): TA.MIDDLE_RIGHT,
              ("left", "top"): TA.TOP_LEFT, ("center", "top"): TA.TOP_CENTER, ("left", "bottom"): TA.BOTTOM_LEFT,
              ("center", "bottom"): TA.BOTTOM_CENTER, ("right", "top"): TA.TOP_RIGHT, ("right", "bottom"): TA.BOTTOM_RIGHT}
        s = s.replace("$^2$", "2").replace("$\\phi$", "f").replace("$_N$", "N").replace("$", "")
        lineas = s.split("\n"); hh = h * 0.0125 * self.e
        for i, ln in enumerate(lineas):
            yy = y * self.e - (i - (len(lineas) - 1) / 2) * hh * 1.45
            self.msp.add_text(ln, height=hh, dxfattribs={"layer": "TEXTO"}).set_placement(
                (x * self.e, yy), align=al.get((ha, va), TA.MIDDLE_LEFT))

    def flecha(self, x0, y0, x1, y1, c=AZ):
        self.linea(x0, y0, x1, y1, c=c, lw=1.4)
        d = 0.12; ang = math.atan2(y1 - y0, x1 - x0)
        for s in (+1, -1):
            self.linea(x1, y1, x1 - d * math.cos(ang + s * 0.4), y1 - d * math.sin(ang + s * 0.4), c=c)


# ------------------------------ simbolos unifilares -----------------------------------
def s_tierra(L, x, y, c=NE, sc=1.0):
    for i, w in enumerate([0.14, 0.09, 0.05]):
        L.linea(x - w * sc, y - i * 0.035 * sc, x + w * sc, y - i * 0.035 * sc, c=c, lw=1.0)


def s_interruptor(L, x, y, s=0.18, label=None, extraible=False):
    L.rect(x - s / 2, y - s / 2, s, s, lw=1.4)
    if extraible:                                   # interruptor extraible de celda metal-clad (chevrones)
        for yy, sg in ((y + s / 2 + 0.06, 1), (y - s / 2 - 0.06, -1)):
            L.linea(x - 0.06, yy - sg * 0.04, x, yy, lw=0.9); L.linea(x, yy, x + 0.06, yy - sg * 0.04, lw=0.9)
    if label:
        L.texto(x + s * 0.9, y, label, h=6.8)


def s_seccionador(L, x, y, h=0.26, label=None, tierra=False):
    L.linea(x, y - h / 2, x, y - h / 2 + 0.03)
    L.linea(x, y - h / 2 + 0.03, x + 0.12, y + h / 2 - 0.02, lw=1.3)
    L.linea(x, y + h / 2 - 0.02, x, y + h / 2)
    L.circ(x, y + h / 2, 0.018, fill=NE)
    if tierra:
        L.linea(x, y, x - 0.14, y - 0.08, c=VER); s_tierra(L, x - 0.14, y - 0.08, c=VER, sc=0.5)
    if label:
        L.texto(x + 0.16, y, label, h=6.4)


def s_ct(L, x, y, label=None):
    L.circ(x, y, 0.055, lw=1.1); L.circ(x, y + 0.03, 0.055, lw=1.1)
    if label:
        L.texto(x + 0.10, y, label, h=6.0)


def s_tt(L, x, y, label=None, lado=1):
    L.linea(x, y, x + lado * 0.28, y)
    L.circ(x + lado * 0.28, y - 0.12, 0.07, lw=1.1); L.circ(x + lado * 0.28, y - 0.23, 0.07, lw=1.1)
    s_tierra(L, x + lado * 0.28, y - 0.33, sc=0.6)
    if label:
        L.texto(x + lado * 0.40, y - 0.12, label, h=6.0, ha="left" if lado > 0 else "right")


def s_pararrayos(L, x, y, label=None):
    L.rect(x - 0.05, y, 0.10, 0.22, lw=1.2); L.linea(x - 0.03, y + 0.16, x + 0.03, y + 0.06, lw=0.8)
    L.linea(x, y + 0.22, x, y + 0.30); L.linea(x, y, x, y - 0.04); s_tierra(L, x, y - 0.04, sc=0.7)
    if label:
        L.texto(x + 0.09, y + 0.11, label, h=5.9)


def s_capacitor(L, x, y):
    L.linea(x - 0.08, y, x + 0.08, y, lw=1.3); L.linea(x - 0.08, y - 0.05, x + 0.08, y - 0.05, lw=1.3)
    L.linea(x, y - 0.05, x, y - 0.14); s_tierra(L, x, y - 0.14, sc=0.6)


def s_trafo(L, x, y, r=0.19, label=None, c=NE):
    L.circ(x, y + r * 0.75, r, c=c, lw=1.4); L.circ(x, y - r * 0.75, r, c=c, lw=1.4)
    if label:
        L.texto(x + r + 0.08, y, label, h=6.8)


def s_generador(L, x, y, r=0.30, label="G"):
    L.circ(x, y, r, lw=1.6, fill="white"); L.texto(x, y, label, h=10, ha="center", peso="bold")


def s_resistencia(L, x, y):
    L.linea(x, y, x, y - 0.18); L.rect(x - 0.05, y - 0.38, 0.10, 0.20, lw=1.2); L.linea(x, y - 0.38, x, y - 0.50)
    s_tierra(L, x, y - 0.50, sc=0.7)


# =====================================================================================
#  1. CALCULOS: BARRAS, AISLAMIENTO, NEUTRO, LT, CAPACIDAD
# =====================================================================================
# ---------- densidad relativa del aire (atmosfera estandar ISA) ----------
def dens_rel(z, t_amb):
    p = 101.325 * (1 - 2.25577e-5 * z) ** 5.25588             # kPa
    return (p / 101.325) * (293.0 / (273.0 + t_amb)), p


delta_set, p_set = dens_rel(Z_set, 20.0)
delta_lt, p_lt = dens_rel(Z_lt_max, 5.0)
put("Hzset", Z_set, 0); put("Hdelta", delta_set, 3); put("Hpset", p_set, 1); put("Hdeltalt", delta_lt, 3)


# ---------- k de cortocircuito adiabatico (IEC 60949): S = I sqrt(t) / k ----------
def k_cc(K, beta, ti, tf):
    return K * math.sqrt(math.log((beta + tf) / (beta + ti)))


k_cu = k_cc(226, 234.5, 65, 200)
k_al = k_cc(148, 228, 65, 200)
put("Hkcu", k_cu, 1); put("Hkal", k_al, 1)

# ---------- BARRA 13.8 kV (celdas metal-clad, platina de cobre) ----------
serie_I = [630, 800, 1250, 1600, 2000, 2500, 3150]
serie_Icc = [16, 20, 25, 31.5, 40]
I_bar13 = std_sup(1.10 * IT13, serie_I)                       # corriente asignada de la barra/celdas
Icc_asig13 = std_sup(1.10 * Icc13, serie_Icc)                 # kA, 1 s (IEC 62271-200)
DIN43671 = [(40, 10, 861), (50, 10, 1060), (60, 10, 1250), (80, 10, 1600), (100, 10, 1940), (120, 10, 2300)]   # Cu pintada, 1 barra, CA
f_celda = 0.80                                                # reduccion por ir encerrada en la celda (supuesto)
bb, hb, Ib_tab = next(t for t in DIN43671 if t[2] * f_celda >= I_bar13)
S_bar13 = bb * hb                                             # mm2
S_min13 = Icc_asig13 * 1e3 * math.sqrt(1.0) / k_cu            # mm2 con la corriente asignada (1 s)
a13, l13 = 0.24, 0.90                                         # m: separacion entre fases y entre aisladores soporte
F13 = 2e-7 * (math.sqrt(3) / 2) * (ip13 * 1e3) ** 2 / a13     # N/m, conductor central (IEC 60865-1)
beta_v = 0.73                                                 # viga continua de mas de 2 vanos
Zb13 = bb * hb ** 2 / 6                                       # mm3, fuerza en la direccion del espesor (caso critico)
sig13 = beta_v * F13 * l13 ** 2 / (8 * Zb13 * 1e-9) / 1e6     # MPa (V_sigma*V_r <= 1, conservador)
Rp_cu = 250.0; q_rect = 1.5
F_ais13 = 1.1 * F13 * l13 / 1e3                               # kN sobre el aislador soporte (alpha = 1.1)
ok13 = (Ib_tab * f_celda >= I_bar13) and (S_bar13 >= S_min13) and (sig13 <= q_rect * Rp_cu) and F_ais13 < 4.0
put("Hibar", I_bar13, 0); put("Hiccasig", Icc_asig13, 1); put("Hbb", bb, 0); put("Hhb", hb, 0); put("Hibtab", Ib_tab, 0)
put("Hfcelda", f_celda, 2); put("Hibcorr", Ib_tab * f_celda, 0); put("Hsbar", S_bar13, 0); put("Hsmin", S_min13, 0)
put("Hasep", a13 * 1000, 0); put("Hlap", l13, 2); put("Hfuerza", F13, 0); put("Hsig", sig13, 1); put("Hsigadm", q_rect * Rp_cu, 0)
put("Hfais", F_ais13, 2); put("Hokbar", "CUMPLE" if ok13 else "REVISAR"); put("HITbt", IT13, 0); put("HITat", IT138, 0)

# ---------- BARRA 138 kV (tubo de aluminio 6063-T6, SET convencional AIS) ----------
I_bar138 = std_sup(max(1.10 * IT138, 1250), serie_I)          # 1250 A es el minimo de catalogo de equipos de 145 kV
Icc_asig138 = std_sup(max(1.10 * Icc138, 31.5), [31.5, 40])     # 31.5 kA: valor normalizado minimo usual en 145 kV
a138, vano = 3.0, 10.0                                        # m: separacion entre fases y vano entre soportes
TUBOS = [("2 1/2\" sch 40", 73.0, 5.16, 1600), ("3\" sch 40", 88.9, 5.49, 1900), ("4\" sch 40", 114.3, 6.02, 2550),
         ("5\" sch 40", 141.3, 6.55, 3200)]                    # (nombre, D ext mm, espesor mm, A de catalogo a 30 C)
Vfase = 145 / math.sqrt(3)                                    # kV, tension maxima del equipo (Um = 145 kV)
m_peek = 0.95                                                 # tubo pulido; conductor cableado 0.85
E_al, Fy_al, rho_al = 69e9, 170.0, 2700.0
v_viento = 25.0; rho_aire = 1.225 * delta_set
q_viento = 0.5 * rho_aire * v_viento ** 2


def peek_V0(r_cm, D_cm, m, delta):
    return 21.1 * m * delta * r_cm * math.log(D_cm / r_cm)    # kV eficaces fase-tierra (disruptivo)


filas_tubo, sel = [], None
for nom, D_, e_, Iamp in TUBOS:
    d_ = D_ - 2 * e_; A_ = math.pi / 4 * (D_ ** 2 - d_ ** 2); I_ = math.pi / 64 * (D_ ** 4 - d_ ** 4); Z_ = I_ / (D_ / 2)
    w_ = A_ * 1e-6 * rho_al * 9.81                            # N/m
    f_ = 5 * w_ * vano ** 4 / (384 * E_al * I_ * 1e-12)        # m
    wv = q_viento * D_ / 1000                                  # N/m viento
    sig_ = math.hypot(w_, wv) * vano ** 2 / 8 / (Z_ * 1e-9) / 1e6
    V0 = peek_V0(D_ / 20, a138 * 100, m_peek, delta_set)
    Smin = Icc_asig138 * 1e3 / k_al
    ok = V0 >= 1.10 * Vfase and Iamp >= I_bar138 and A_ >= Smin and f_ <= vano / 200 and sig_ <= Fy_al / 1.5
    filas_tubo.append((nom, D_, e_, A_, V0, f_ * 1000, sig_, ok))
    if ok and sel is None:
        sel = (nom, D_, e_, A_, I_, w_, f_, sig_, V0, Iamp, Smin)
assert sel, "ningun tubo cumple"
# conductor flexible de conexiones (bajantes) y de la LT: AAAC 240 mm2, verificado por corona
d_aaac = 20.1
V0_aaac = peek_V0(d_aaac / 20, a138 * 100, 0.85, delta_set)
put("Hibarat", I_bar138, 0); put("Hiccasigat", Icc_asig138, 1); put("Hatubo", sel[0].replace('"', "''")); put("HDtubo", sel[1], 1)
put("Hetubo", sel[2], 2); put("HAtubo", sel[3], 0); put("Hftubo", sel[6] * 1000, 0); put("Hflim", vano / 200 * 1000, 0)
put("Hsigtubo", sel[7], 1); put("Hsigadmtubo", Fy_al / 1.5, 0); put("HVcero", sel[8], 0); put("Hvfase", Vfase, 1)
put("Hiamp", sel[9], 0); put("Hsminat", sel[10], 0); put("Hvano", vano, 0); put("Hafase", a138, 1); put("Hmpeek", m_peek, 2)
put("HVceroaaac", V0_aaac, 0); put("Hqviento", q_viento, 0); put("Hvviento", v_viento, 0)
put("Hrazcorona", sel[8] / Vfase, 2); put("Hrazaaac", V0_aaac / Vfase, 2)
tabla("tubos", [f"{n} & {D:.1f} & {e:.2f} & {A:.0f} & {v0:.0f} & {f:.0f} & {s:.1f} & {'Cumple' if ok else 'No cumple'} \\\\"
                for n, D, e, A, v0, f, s, ok in [(a.replace('"', "''"), b, c, d, e2, f2, g2, h2) for a, b, c, d, e2, f2, g2, h2 in filas_tubo]])

tabla("barras", [
    f"Nivel de tensión (nominal / máx. del equipo) & {Vg:.1f} / 17.5 kV & {Vl:.0f} / 145 kV \\\\",
    f"Configuración & Barra simple en celdas metal-clad & Barra simple al exterior (AIS) \\\\",
    f"Corriente de cálculo / asignada & {IT13:.0f} A / {I_bar13:.0f} A & {IT138:.0f} A / {I_bar138:.0f} A \\\\",
    f"Cortocircuito calculado / asignado (1 s) & {Icc13:.2f} kA / {Icc_asig13:.0f} kA & {Icc138:.2f} kA / {Icc_asig138:.1f} kA \\\\",
    f"Conductor de barra & Platina Cu {bb:.0f}$\\times${hb:.0f} mm (1 por fase) & Tubo Al 6063-T6 {sel[0].replace(chr(34), chr(39)*2)} (Ø {sel[1]:.1f} mm) \\\\",
    f"Separación entre fases & {a13 * 1000:.0f} mm & {a138:.1f} m \\\\",
    f"Vano entre soportes & {l13:.2f} m & {vano:.0f} m \\\\",
    f"Verificación de corriente & {Ib_tab * f_celda:.0f} A $\\geq$ {I_bar13:.0f} A & {sel[9]:.0f} A $\\geq$ {I_bar138:.0f} A \\\\",
    f"Sección mínima por cortocircuito & {S_min13:.0f} mm$^2$ < {S_bar13:.0f} mm$^2$ & {sel[10]:.0f} mm$^2$ < {sel[3]:.0f} mm$^2$ \\\\",
    f"Esfuerzo mecánico & {sig13:.1f} MPa < {q_rect * Rp_cu:.0f} MPa (electrodinámico) & {sel[7]:.1f} MPa < {Fy_al / 1.5:.0f} MPa (peso + viento) \\\\",
    f"Otra verificación & Aislador soporte: {F_ais13:.2f} kN < 4 kN & Flecha {sel[6] * 1000:.0f} mm < L/200 = {vano / 200 * 1000:.0f} mm; corona $V_0$ = {sel[8]:.0f} kV $\\gg$ {Vfase:.1f} kV \\\\",
])

# ---------- COORDINACION DE AISLAMIENTO (IEC 60071) ----------
def Ka(z, m=1.0):
    return math.exp(m * max(0.0, z - 1000.0) / 8150.0)


Ka_set, Ka_lt = Ka(Z_set), Ka(Z_lt_max)
Ks = 1.05
NIVELES = [("Generación y celdas", Vg, 17.5, 95, 38, "Resistencia (alta)", 1.0),
           ("Subestación elevadora", Vl, 145.0, 650, 275, "Efectivamente a tierra (YN)", 0.0)]
filas_ais = []
for nom, Vn, Um, LIWL, PF, neutro, efect in NIVELES:
    if efect == 0.0:                                       # sistema efectivamente aterrado: TOV 1.4 p.u. (falla a tierra)
        MCOV = 1.05 * Um / math.sqrt(3); Ur = std_sup(MCOV * 1.25 * 1.06, [96, 102, 108, 114, 120, 132, 144])
    else:                                                  # neutro por resistencia: TOV = tension de linea mientras dura la falla
        MCOV = Um; Ur = std_sup(Um * 1.20, [18, 21, 24, 27, 30])
    Ures = 2.35 * Ur                                       # tension residual a 10 kA (catalogo tipico, clase 10 kA)
    req = Ures * 1.20 * Ks * Ka_set                        # soportabilidad requerida con margen 20 % (IEC 60071-2)
    filas_ais.append((nom, Um, LIWL, PF, neutro, MCOV, Ur, Ures, req, LIWL >= req))
    OUT.setdefault("aislamiento", []).append(dict(nivel=nom, Um=Um, LIWL=LIWL, Ur=Ur, Ures=Ures, req=req))
tabla("aislamiento", [f"{n} & {Um:.1f} & {L:.0f} / {P:.0f} & {neu} & {mc:.1f} / {ur:.0f} & {ures:.0f} & {req:.0f} & {'Cumple' if ok else 'Revisar'} \\\\"
                      for n, Um, L, P, neu, mc, ur, ures, req, ok in filas_ais])
# cadena de la LT en el punto mas alto: CFO aprox 560 kV/m (impulso positivo), sigma 3 %
LIWL_lt = 650.0
req_lt = LIWL_lt * Ka_lt
d_arco = req_lt / (0.96 * 560.0)
d_arco_sl = LIWL_lt / (0.96 * 560.0)
put("HKaset", Ka_set, 3); put("HKalt", Ka_lt, 2); put("Hreqlt", req_lt, 0); put("Hdarco", d_arco, 2); put("Hdarcosl", d_arco_sl, 2)
put("Hndiscos", math.ceil(d_arco / 0.146), 0); put("HUres", filas_ais[1][7], 0); put("HUr", filas_ais[1][6], 0)
put("HMarg", (filas_ais[1][2] / filas_ais[1][7] - 1) * 100, 0)

# ---------- PUESTA A TIERRA DEL NEUTRO DEL GENERADOR (alta resistencia) ----------
C_gen, C_cap, C_cab, C_tr = 0.30, 0.25, 0.02, 0.01       # uF por fase (supuestos de catalogo: estator, capacitor de surge, cables, trafo)
C0 = 2 * (C_gen + C_cap) + C_cab + C_tr
w_ = 2 * math.pi * 60
I3C0 = 3 * w_ * C0 * 1e-6 * Vg * 1e3 / math.sqrt(3)
I_RN = 1.2 * I3C0                                         # IR >= 3 I_C0 (evita sobretensiones transitorias)
R_N = Vg * 1e3 / math.sqrt(3) / (I_RN / 2)               # cada generador aporta la mitad (dos neutros en paralelo)
put("HCcero", C0, 2); put("Hitrescc", I3C0, 1); put("HIRN", I_RN, 1); put("HRN", R_N, 0); put("HIRNu", I_RN / 2, 1)

# ---------- LINEA DE TRANSMISION: modelo pi exacto y flujo de potencia ----------
f0 = 60.0; w0 = 2 * math.pi * f0
L_km = x_km / w0; v_onda = 0.98 * 2.998e5                 # km/s (linea aerea)
C_km = 1 / (L_km * v_onda ** 2); b_km = w0 * C_km
z = complex(r_km, x_km); y = complex(0, b_km)
Zc = cmath.sqrt(z / y); gl = cmath.sqrt(z * y) * Llt
A_ = cmath.cosh(gl); B_ = Zc * cmath.sinh(gl); C_ = cmath.sinh(gl) / Zc
SIL = Vl ** 2 / abs(Zc)
Qcarga = Vl ** 2 * b_km * Llt                              # Mvar
# la central entrega P en 138 kV (bornes - perdidas del trafo y SSAA); la SET Ananea se toma como barra de 1.0 p.u.
P_ss = M0.get("Pss", 60.0) / 1e3                           # MW servicios auxiliares
P_tr = 0.008 * ST                                          # perdidas del transformador (~0.8 % de S a plena carga)
P_env = Pe - P_ss - P_tr


def flujo(P_mw, Q_mvar, Vr_kv=Vl):
    """Extremo receptor (SET Ananea) fijo en Vr_kv; resuelve la corriente de recepcion que hace que el envio
    (barra 138 kV de la central) entregue P_mw + jQ_mvar. Ecuaciones ABCD del modelo pi exacto."""
    from scipy.optimize import fsolve
    Vr = Vr_kv * 1e3 / math.sqrt(3)

    def res(v):
        Ir = complex(v[0], v[1])
        Vs = A_ * Vr + B_ * Ir; Is = C_ * Vr + A_ * Ir
        Ss = 3 * Vs * Is.conjugate() / 1e6
        return [Ss.real - P_mw, Ss.imag - Q_mvar]
    I0 = P_mw * 1e6 / (3 * Vr)
    sol = fsolve(res, [I0, 0.0], xtol=1e-10)
    Ir = complex(*sol); Vs = A_ * Vr + B_ * Ir; Is = C_ * Vr + A_ * Ir
    Ss = 3 * Vs * Is.conjugate() / 1e6; Sr = 3 * Vr * Ir.conjugate() / 1e6
    return abs(Vs) * math.sqrt(3) / 1e3, Ss, Sr, math.degrees(cmath.phase(Vs))


casos = []
for nom, Q in (("fp 0.95 inductivo (entrega Q)", P_env * math.tan(math.acos(0.95))), ("fp 1.00", 0.0),
               ("fp 0.98 capacitivo (absorbe Q)", -P_env * math.tan(math.acos(0.98)))):
    Vs, Ss, Sr, dl = flujo(P_env, Q)
    casos.append((nom, Vs, Ss, Sr, dl))
Vs_ok = [c for c in casos if 0.95 * Vl <= c[1] <= 1.05 * Vl]
# Ferranti: linea abierta en la central (energizada desde Ananea)
V_ferr = abs(1 / A_) * Vl
P_perd = casos[1][2].real - casos[1][3].real
tabla("flujo", [f"{n} & {Ss.real:.2f} & {Ss.imag:+.2f} & {Vs:.1f} ({Vs / Vl:.3f} p.u.) & {Sr.real:.2f} & {Sr.imag:+.2f} & {dl:.1f} & {(Ss.real - Sr.real) / Ss.real * 100:.2f} \\\\"
                for n, Vs, Ss, Sr, dl in casos])
put("HLmh", L_km * 1e3, 3); put("HCnf", C_km * 1e9, 2); put("Hbus", b_km * 1e6, 2); put("HZc", abs(Zc), 0); put("HSIL", SIL, 1)
put("HQcarga", Qcarga, 2); put("HPenv", P_env, 2); put("HPss", P_ss * 1e3, 0); put("HPtr", P_tr * 1e3, 0)
put("HVferr", V_ferr, 1); put("HVferrpu", V_ferr / Vl, 3); put("HPperd", P_perd, 2); put("HPperdpct", P_perd / P_env * 100, 2)
put("HPsil", P_env / SIL * 100, 0); put("HSCR", Scc_red / Pe, 0); put("HSccred", Scc_red, 0)
put("HVsunit", casos[1][1], 1); put("HVsind", casos[0][1], 1); put("HVscap", casos[2][1], 1)
put("Hrlkm", r_km, 3); put("Hxlkm", x_km, 2); put("HAbs", abs(A_), 4); put("HBabs", abs(B_), 1)
OUT["lt"] = dict(Zc=abs(Zc), SIL=SIL, Qc=Qcarga, Vferr=V_ferr, casos=[(n, Vs, Ss.real, Ss.imag, Sr.real, Sr.imag) for n, Vs, Ss, Sr, dl in casos])

# perfil de tension a lo largo de la LT (caso fp 1.0 y linea en vacio)
fig, ax = plt.subplots(figsize=(7.2, 3.0))
xs = np.linspace(0, Llt, 120)
for nom, Q, col in (("Plena carga, fp 1.00", 0.0, AZ), ("Plena carga, fp 0.95 ind.", P_env * math.tan(math.acos(0.95)), VER),
                    ("Línea en vacío (abierta en la central)", None, ROJ)):
    Vr = Vl * 1e3 / math.sqrt(3)
    if Q is None:
        Ir = 0j
    else:
        Vs, Ss, Sr, dl = flujo(P_env, Q); Ir = (Sr * 1e6 / (3 * Vr)).conjugate()
    perf = []
    for xk in xs:                               # distancia desde Ananea (receptor)
        g_ = cmath.sqrt(z * y) * xk
        perf.append(abs(cmath.cosh(g_) * Vr + Zc * cmath.sinh(g_) * Ir) * math.sqrt(3) / 1e3 / Vl)
    ax.plot(Llt - xs, perf, color=col, label=nom)
ax.axhspan(0.95, 1.05, color=VER, alpha=0.06); ax.axhline(1.05, color=GR, ls=":", lw=.8); ax.axhline(0.95, color=GR, ls=":", lw=.8)
ax.set_xlabel("Distancia desde la central (km)"); ax.set_ylabel("Tensión (p.u. de 138 kV)"); ax.grid(alpha=.3)
ax.legend(fontsize=7, frameon=False); ax.set_title(f"Perfil de tensión en la LT {Vl:.0f} kV de {Llt:.1f} km (SET Ananea = 1.00 p.u.)", fontsize=9)
fig.tight_layout(); fig.savefig(FIG / "se_perfil_lt.pdf"); plt.close(fig)

# ---------- CURVA DE CAPACIDAD P-Q DEL GENERADOR ----------
xd_pu = 1.10
Pmax_turb = R["Pt_u"] * R["eta_g"] / 1e3 / Sg                 # p.u. del generador (limite de la turbina)
phi_n = math.acos(fp)
Eq_max = abs(complex(1, 0) + 1j * xd_pu * complex(fp, -math.sin(phi_n)))     # f.e.m. nominal (sobreexcitacion)
fig, ax = plt.subplots(figsize=(5.6, 4.6))
th = np.linspace(-math.pi / 2, math.pi / 2, 300)
qs = np.sin(th); ps = np.cos(th); ax.plot(qs, ps, color=AZ, label="Corriente de estátor (S = 1 p.u.)")
# limite de rotor: centro (-1/xd, 0) en el plano Q-P, radio Eq/xd
cen = -1 / xd_pu; rr = Eq_max / xd_pu
thr = np.linspace(0, math.pi / 2, 200); ax.plot(cen + rr * np.cos(thr) * 1, rr * np.sin(thr), color=ROJ, label="Corriente de rotor (excitación máx.)")
ax.axhline(Pmax_turb, color=VER, ls="--", label=f"Límite de la turbina ({Pmax_turb:.2f} p.u.)")
ax.plot([-0.30, -0.30 + 0.10], [0, 0.95], color=AMB, ls="-.", label="Límite de subexcitación (UEL, práctico)")
ax.plot([0, math.sin(phi_n)], [0, fp], color=GR, lw=0.8, ls=":"); ax.text(math.sin(phi_n) + 0.02, fp, "Punto nominal\nfp 0.90", fontsize=7)
ax.plot([0, -math.tan(math.acos(0.95)) * Pmax_turb], [0, Pmax_turb], color=GR, lw=0.8, ls=":")
ax.text(-0.33 * Pmax_turb - 0.18, Pmax_turb * 0.6, "fp 0.95\ncapacitivo", fontsize=7)
ax.set_xlim(-0.8, 1.05); ax.set_ylim(0, 1.12); ax.set_xlabel("Q (p.u. de %.1f MVA)  — capacitivo | inductivo" % Sg); ax.set_ylabel("P (p.u.)")
ax.grid(alpha=.3); ax.legend(fontsize=6.5, frameon=False, loc="lower left"); ax.set_aspect("equal")
ax.set_title("Curva de capacidad de cada generador", fontsize=9)
fig.tight_layout(); fig.savefig(FIG / "se_capacidad.pdf"); plt.close(fig)
put("HPmaxturb", Pmax_turb, 2); put("HEqmax", Eq_max, 2); put("Hxd", xd_pu, 2)
put("HQnom", Sg * math.sin(phi_n), 2); put("HQcap", Sg * fp * math.tan(math.acos(0.95)), 2)

# =====================================================================================
#  2. DIAGRAMA UNIFILAR (PDF + DXF)
# =====================================================================================
def dibujar_unifilar(L):
    xg = [2.4, 5.6]; yG, yB13 = 0.95, 3.0
    for i, x in enumerate(xg):
        s_generador(L, x, yG, label=f"G{i + 1}")
        L.linea(x - 0.3, yG, x - 0.85, yG); s_resistencia(L, x - 0.85, yG); L.texto(x - 1.0, yG - 0.30, "R$_N$", h=6.3, ha="right")
        L.linea(x, yG + 0.3, x, yB13)
        s_ct(L, x, 1.55, "87G")
        s_interruptor(L, x, 2.15, extraible=True, label=f"52-G{i + 1}")
        L.linea(x, 1.85, x - 0.45, 1.85); s_pararrayos(L, x - 0.45, 1.52); L.linea(x - 0.45, 1.85, x - 0.45, 1.82)
        L.linea(x, 1.85, x + 0.45, 1.85); L.linea(x + 0.45, 1.85, x + 0.45, 1.78); s_capacitor(L, x + 0.45, 1.78)
        L.linea(x, 1.30, x + 0.75, 1.30); s_trafo(L, x + 0.75, 1.05, r=0.08); L.texto(x + 0.88, 0.95, "Exc.", h=5.6)
        L.texto(x, 0.35, "87G 51V 40 32 46 64G\n24 59/27 81O/U 12", h=5.4, ha="center", c=ROJ)
    L.texto(0.25, 0.05, f"2 × generador síncrono 3$\\phi$, {Sg:.1f} MVA, {Vg:.1f} kV, fp {fp:.2f}, {R['n_turb']:.0f} rpm, "
            f"excitación sin escobillas; neutro por resistencia R$_N$ = {R_N:.0f} Ω", h=6.5, c=AZ)
    L.linea(0.6, yB13, 9.6, yB13, c=AZ, lw=3.6)
    L.texto(4.4, yB13 + 0.30, f"BARRA {Vg:.1f} kV — barra simple en celdas metal-clad\nplatina Cu {bb:.0f}×{hb:.0f} mm, "
            f"{I_bar13:.0f} A, {Icc_asig13:.0f} kA/1 s", h=6.4, c=AZ, peso="bold")
    # celda de medicion: TT + pararrayos de barra
    s_tt(L, 1.1, yB13, "TT barra", lado=-1)
    # servicios auxiliares
    xS = 8.4
    L.linea(xS, yB13, xS, 2.25); s_interruptor(L, xS, 2.25, extraible=True, label="52-SA")
    s_trafo(L, xS, 1.55, r=0.15); L.texto(xS + 0.22, 1.55, f"{R['S_ss']:.0f} kVA\n{Vg:.1f}/0.40 kV", h=5.9)
    L.linea(xS, 1.18, xS, 0.85); L.linea(xS - 0.6, 0.85, xS + 0.9, 0.85, lw=2.0)
    L.texto(xS + 0.95, 0.85, "Tablero SSAA 400/230 V", h=5.8)
    s_generador(L, xS + 0.65, 0.45, r=0.16, label="GE"); L.linea(xS + 0.65, 0.61, xS + 0.65, 0.85)
    L.texto(xS + 0.85, 0.40, "Grupo electrógeno\nde emergencia", h=5.4)
    # bahia del transformador
    xT = 4.0
    L.linea(xT, yB13, xT, 3.35); s_interruptor(L, xT, 3.35, extraible=True); L.texto(xT - 0.15, 3.35, "52-T1", h=6.6, ha="right")
    s_ct(L, xT, 3.75, "87T")
    L.linea(xT, 3.8, xT, 4.05); s_trafo(L, xT, 4.45, r=0.27, c=AMB)
    L.texto(xT + 0.38, 4.45, f"Transformador elevador\n{ST:.0f} MVA, {Vg:.1f}/{Vl:.0f} kV, YNd11\nONAN/ONAF, uk = 10 %, OLTC ±10 %\n87T 50/51 63 49 26", h=6.0)
    L.linea(xT, 4.85, xT, 5.05); L.linea(xT - 0.05, 5.05, xT - 0.45, 5.05)
    s_pararrayos(L, xT - 0.45, 4.95); L.texto(xT - 0.58, 5.05, f"PR {filas_ais[1][6]:.0f} kV", h=5.9, ha="right")
    s_ct(L, xT, 5.25, "TC")
    L.linea(xT, 5.3, xT, 5.45)
    s_seccionador(L, xT, 5.6, label="89-T2")
    L.linea(xT, 5.73, xT, 5.9); s_interruptor(L, xT, 6.0, label="52-T2 (SF6)")
    L.linea(xT, 6.09, xT, 6.25); s_seccionador(L, xT, 6.4, label="89-T1 (barra)")
    L.linea(xT, 6.53, xT, 6.9)
    # barra 138 kV
    yB = 6.9
    L.linea(2.2, yB, 9.6, yB, c=AZ, lw=4.0)
    L.texto(2.2, yB + 0.24, f"BARRA {Vl:.0f} kV — barra simple, tubo Al {sel[0]}, {I_bar138:.0f} A, {Icc_asig138:.1f} kA/1 s",
            h=6.6, c=AZ, peso="bold")
    s_tt(L, 2.6, yB, "TT barra (25)", lado=-1)
    # bahia de linea (hacia arriba)
    xL = 7.6
    L.linea(xL, yB, xL, 7.1); s_seccionador(L, xL, 7.25, label="89-L2 (barra)")
    L.linea(xL, 7.38, xL, 7.62); s_interruptor(L, xL, 7.72, label="52-L (SF6)")
    L.linea(xL, 7.81, xL, 8.05); s_ct(L, xL, 8.12, "TC prot. + 0.2S")
    L.linea(xL, 8.17, xL, 8.45); s_tt(L, xL, 8.45, "TT 0.2", lado=-1)
    L.linea(xL, 8.45, xL, 8.75); s_seccionador(L, xL, 8.9, label="89-L1", tierra=True)
    L.linea(xL, 9.03, xL, 9.3); L.linea(xL, 9.2, xL - 0.55, 9.2); s_pararrayos(L, xL - 0.55, 8.9)
    L.texto(xL - 0.68, 9.0, "PR", h=5.9, ha="right")
    L.flecha(xL, 9.3, xL, 9.85)
    L.texto(xL - 0.2, 10.0, f"LT {Vl:.0f} kV, {Llt:.1f} km, AAAC 240 mm$^2$ + OPGW → SET Ananea (SEIN)", h=6.3, c=AZ, ha="center")
    L.texto(xL + 1.25, 7.72, "87L 21 67N 79 25\n50BF 27/59 81 DTT", h=5.6, c=ROJ)
    L.texto(xL + 0.25, 7.08, "Medición comercial clase 0.2S (COES)", h=5.6, c=GR)
    # zonas de proteccion (punteadas)
    for (x0, y0, x1, y1, t) in ((1.35, 0.6, 3.25, 2.55, "zona 87G-1"), (4.55, 0.6, 6.45, 2.55, "zona 87G-2"),
                                (3.35, 3.6, 4.7, 5.4, "zona 87T"), (7.0, 7.95, 9.6, 9.5, "zona 87L")):
        for a, b, c_, d in ((x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)):
            L.linea(a, b, c_, d, c=MOR, lw=0.6, ls="--")
        L.texto(x0 + 0.05, y1 - 0.08, t, h=5.2, c=MOR, va="top")


def unifilar():
    fig, ax = plt.subplots(figsize=(11.5, 10.1)); ax.axis("off"); ax.set_xlim(0, 11.2); ax.set_ylim(-0.1, 10.2)
    dibujar_unifilar(LienzoMpl(ax))
    ax.set_title(f"DIAGRAMA UNIFILAR — PCH Inambari–Limbani ({Pe:.1f} MW)  |  Vol. 05-F", fontsize=11, weight="bold")
    fig.tight_layout(); fig.savefig(FIG / "se_unifilar.pdf"); plt.close(fig)
    try:
        Ld = LienzoDxf(esc=10.0)
        dibujar_unifilar(Ld)
        Ld.texto(0.2, 10.35, f"PE-01 DIAGRAMA UNIFILAR - PCH Inambari-Limbani ({Pe:.1f} MW) - Vol. 05-F", h=11)
        Ld.doc.saveas(DXF / "PE-01_Unifilar.dxf")
    except ImportError:
        print("[SE] ezdxf no instalado: se omite el DXF del unifilar")


# =====================================================================================
#  3. ESQUEMA DE BARRAS 138 kV Y FRENTE DE CELDAS 13.8 kV
# =====================================================================================
def esquema_barras():
    fig, ax = plt.subplots(figsize=(10, 5.8)); ax.axis("off"); ax.set_xlim(0, 10); ax.set_ylim(-0.2, 5.9)
    L = LienzoMpl(ax); yB = 5.0
    L.linea(0.6, yB, 9.4, yB, c=AZ, lw=4.4)
    ax.text(0.6, yB + 0.25, f"BARRA SIMPLE {Vl:.0f} kV — tubo Al 6063-T6 {sel[0]} (Ø {sel[1]:.1f} mm), vanos de {vano:.0f} m, "
            f"fases a {a138:.1f} m", fontsize=8.6, color=AZ, weight="bold")
    s_tt(L, 9.4, yB, "TT de barra\n(sincronismo 25)", lado=-1)
    bahias = [(2.4, "BAHÍA DE\nTRANSFORMADOR", "52-T2", f"al transformador {ST:.0f} MVA\n{Vg:.1f}/{Vl:.0f} kV", True),
              (6.2, "BAHÍA DE LÍNEA", "52-L", f"a la LT {Vl:.0f} kV ({Llt:.0f} km)\nSET Ananea", False)]
    for x, tit, br, dest, es_trafo in bahias:
        L.linea(x, yB, x, yB - 0.35); s_seccionador(L, x, yB - 0.5, label="89 barra")
        L.linea(x, yB - 0.63, x, yB - 1.15); s_interruptor(L, x, yB - 1.3, s=0.22, label=br + f" SF6, 145 kV, {I_bar138:.0f} A, {Icc_asig138:.1f} kA")
        L.linea(x, yB - 1.41, x, yB - 1.85); s_ct(L, x, yB - 1.95, "TC 3× (prot. + medida)")
        L.linea(x, yB - 2.0, x, yB - 2.4)
        if not es_trafo:
            s_tt(L, x, yB - 2.4, "TT 3× capacitivo")
        L.linea(x, yB - 2.4, x, yB - 2.85)
        s_seccionador(L, x, yB - 3.0, label=("89 trafo" if es_trafo else "89 línea"), tierra=not es_trafo)
        L.linea(x, yB - 3.13, x, yB - 3.45); L.linea(x, yB - 3.3, x - 0.75, yB - 3.3); s_pararrayos(L, x - 0.75, yB - 3.62, "PR")
        L.flecha(x, yB - 3.45, x, yB - 4.0)
        ax.text(x, yB - 4.35, dest, fontsize=7, ha="center", color=AZ)
        ax.text(x + 1.25, yB - 0.12, tit, fontsize=8, ha="left", va="top", weight="bold")
    ax.text(5.0, -0.1, "Barra simple: con solo dos bahías la doble barra o el interruptor y medio no se justifican. Queda espacio para una 2.ª línea.\n"
                       f"Barra rígida en tubo por flecha ({sel[6] * 1000:.0f} mm < {vano / 200 * 1000:.0f} mm) y corona (V0 = {sel[8]:.0f} kV >> {Vfase:.1f} kV); "
                       "conexiones a equipos con AAAC 240 mm².", fontsize=6.9, ha="center", color=GR)
    ax.set_title("ESQUEMA DE BARRAS DE LA SUBESTACIÓN ELEVADORA (138 kV)", fontsize=10.5, weight="bold")
    fig.tight_layout(); fig.savefig(FIG / "se_barras.pdf"); plt.close(fig)


def celdas13():
    fig, ax = plt.subplots(figsize=(11, 4.6)); ax.axis("off"); ax.set_xlim(0, 11); ax.set_ylim(0, 4.8)
    celdas = [("TT + PR\nde barra", "TT 13.8/√3 / 0.11/√3\npararrayos\n" + f"{filas_ais[0][6]:.0f} kV"),
              ("Llegada G1", f"52-G1 extraíble\n{I_bar13:.0f} A {Icc_asig13:.0f} kA\nTC {M7.get('CTCg', 800):.0f}/1 87G"),
              ("Llegada G2", f"52-G2 extraíble\n{I_bar13:.0f} A {Icc_asig13:.0f} kA\nTC {M7.get('CTCg', 800):.0f}/1 87G"),
              ("Transformador\nelevador", f"52-T1 extraíble\n{I_bar13:.0f} A {Icc_asig13:.0f} kA\nTC 87T"),
              ("Servicios\nauxiliares", f"52-SA\ntrafo {R['S_ss']:.0f} kVA\n{Vg:.1f}/0.40 kV")]
    w = 1.7
    for i, (t, d) in enumerate(celdas):
        x = 0.6 + i * (w + 0.12)
        ax.add_patch(Rectangle((x, 0.5), w, 3.6, fc="#F1F4F8", ec=NE, lw=1.1))
        ax.add_patch(Rectangle((x + 0.12, 3.3), w - 0.24, 0.6, fc="#FFFFFF", ec=GR, lw=0.7)); ax.text(x + w / 2, 3.6, "Relé / IED\nmedidor", fontsize=5.8, ha="center", va="center")
        ax.add_patch(Rectangle((x + 0.12, 1.45), w - 0.24, 1.65, fc="#E3ECF7", ec=GR, lw=0.7))
        ax.text(x + w / 2, 2.27, d, fontsize=6.0, ha="center", va="center")
        ax.add_patch(Rectangle((x + 0.12, 0.62), w - 0.24, 0.7, fc="#FFFFFF", ec=GR, lw=0.7)); ax.text(x + w / 2, 0.97, "Cables / terminales", fontsize=5.8, ha="center", va="center")
        ax.text(x + w / 2, 4.25, t, fontsize=7.4, ha="center", va="bottom", weight="bold")
        ax.plot([x + 0.1, x + w - 0.1], [3.2, 3.2], color=AZ, lw=2.4)
    ax.plot([0.6, 0.6 + 5 * (w + 0.12) - 0.12], [3.2, 3.2], color=AZ, lw=1.0, ls=":")
    ax.text(10.95, 3.2, f"Barra Cu\n{bb:.0f}×{hb:.0f} mm\n{I_bar13:.0f} A", fontsize=6.6, color=AZ, ha="right", va="center")
    ax.text(5.5, 0.15, f"Celdas metal-clad IEC 62271-200, 17.5 kV, LIWL 95 kV, {I_bar13:.0f} A, {Icc_asig13:.0f} kA/1 s, clasificación de arco interno IAC AFLR. "
                       "Interruptores en vacío extraíbles.", fontsize=6.6, ha="center", color=GR)
    ax.set_title(f"FRENTE DE CELDAS DE {Vg:.1f} kV (BARRA DE GENERACIÓN)", fontsize=10, weight="bold")
    fig.tight_layout(); fig.savefig(FIG / "se_celdas13.pdf"); plt.close(fig)


# =====================================================================================
#  4. DISPOSICION FISICA DE LA SET (planta, metros)
# =====================================================================================
def set_planta():
    fig, ax = plt.subplots(figsize=(10, 6.2)); ax.set_xlim(-1, 45); ax.set_ylim(-1, 29); ax.set_aspect("equal"); ax.axis("off")
    ax.add_patch(Rectangle((0, 0), 44, 28, fill=False, ec=NE, lw=1.6)); ax.text(0.3, 27.4, "Cerco perimétrico", fontsize=6.5, color=GR)
    yb = 22.0
    for k in range(3):
        ax.plot([4, 40], [yb + (k - 1) * a138 / 3, yb + (k - 1) * a138 / 3], color=AZ, lw=1.6)
    ax.text(4, yb + 1.4, f"Barra 138 kV (tubo Al {sel[0]}, pórticos cada {vano:.0f} m)", fontsize=7, color=AZ)
    for xp in np.arange(4, 41, vano):
        ax.add_patch(Rectangle((xp - 0.4, yb - 2.0), 0.8, 4.0, fc=GR, ec=NE, lw=0.5))
    equipos = [(12, 15.5, "Bahía de\ntransformador\n89-52-TC-89-PR", VER, 7, 6), (30, 15.5, "Bahía de línea\n89-52-TC-TT-89-PR", VER, 8, 6),
               (12, 6.5, f"Transformador\n{ST:.0f} MVA\n(foso y muro\ncortafuego)", AMB, 7, 6),
               (30, 6.0, "Pórtico de salida\nde la LT 138 kV", GR, 7, 3), (40.5, 15.5, "Ampliación\nfutura\n(2.ª línea)", GR, 5, 6)]
    for x, y_, t, c, w, h in equipos:
        ax.add_patch(FancyBboxPatch((x - w / 2, y_ - h / 2), w, h, boxstyle="round,pad=0.15", fc=c + "22", ec=c, lw=1.2, ls="-" if "futura" not in t else "--"))
        ax.text(x, y_, t, ha="center", va="center", fontsize=6.8)
    for x in (12, 30):
        ax.plot([x, x], [18.5, yb - 1.0], color=VER, lw=1.4)
    ax.plot([12, 12], [9.5, 12.5], color=AMB, lw=1.4); ax.plot([30, 30], [12.5, 7.5], color=VER, lw=1.4)
    ax.annotate("", (30, 1.0), (30, 4.5), arrowprops=dict(arrowstyle="-|>", color=AZ, lw=1.4)); ax.text(30.6, 1.6, "LT a Ananea", fontsize=6.6, color=AZ)
    ax.add_patch(FancyBboxPatch((1.5, 1.5), 7, 3.5, boxstyle="round,pad=0.1", fc=AZ2 + "22", ec=AZ2)); ax.text(5, 3.25, "Ducto de barras / cables\n13.8 kV desde las celdas\n(casa de máquinas)", fontsize=6.2, ha="center", va="center")
    ax.annotate("", (8.6, 6.5), (8.5, 4.0), arrowprops=dict(arrowstyle="-", color=AZ2, lw=1.4))
    ax.text(22, -0.7, f"Área {44 * 28:.0f} m² · malla de tierra IEEE 80 bajo todo el patio + 1 m fuera del cerco (Vol. 05) · "
                      f"SET a {Z_set:.0f} m s.n.m. (Ka = {Ka_set:.3f}) · distancias de seguridad según CNE-Suministro", ha="center", fontsize=6.2, color=GR)
    # cotas
    ax.annotate("", (0, 28.6), (44, 28.6), arrowprops=dict(arrowstyle="<|-|>", lw=0.6)); ax.text(22, 28.8, "44.0 m", ha="center", fontsize=6.5)
    ax.annotate("", (44.6, 0), (44.6, 28), arrowprops=dict(arrowstyle="<|-|>", lw=0.6)); ax.text(44.8, 14, "28.0 m", rotation=90, va="center", fontsize=6.5)
    ax.set_title("SET ELEVADORA 13.8/138 kV — DISPOSICIÓN EN PLANTA (patio de 138 kV)", fontsize=9.5, weight="bold")
    fig.tight_layout(); fig.savefig(FIG / "se_set_planta.pdf"); plt.close(fig)


# =====================================================================================
#  5. SERVICIOS AUXILIARES CA / CC
# =====================================================================================
def ssaa():
    fig, ax = plt.subplots(figsize=(11, 5.0)); ax.axis("off"); ax.set_xlim(0, 11); ax.set_ylim(0, 5.2)
    L = LienzoMpl(ax)
    L.linea(1.5, 4.6, 1.5, 4.1); s_trafo(L, 1.5, 3.75, r=0.16); L.texto(1.75, 3.75, f"Desde la barra {Vg:.1f} kV\n52-SA, {R['S_ss']:.0f} kVA", h=6.2)
    L.linea(1.5, 3.38, 1.5, 3.0); s_interruptor(L, 1.5, 3.0, s=0.14)
    s_generador(L, 3.4, 3.75, r=0.2, label="GE"); L.texto(3.65, 3.85, "Grupo electrógeno\n(arranque automático)", h=6.0)
    L.linea(3.4, 3.55, 3.4, 3.0); s_interruptor(L, 3.4, 3.0, s=0.14); L.texto(2.45, 3.0, "ATS", h=6.2, ha="center", c=ROJ)
    L.linea(0.8, 2.6, 6.8, 2.6, c=AZ, lw=2.6); L.linea(1.5, 2.93, 1.5, 2.6); L.linea(3.4, 2.93, 3.4, 2.6)
    L.texto(0.8, 2.78, "Tablero general SSAA 400/230 V CA", h=6.6, c=AZ, peso="bold")
    cargas = ["Bombas de aceite\ndel regulador", "Refrigeración\ny ventilación", "Puente grúa\ny talleres", "Iluminación\ny tomas", "Cargadores\nde baterías", "Obras de toma\n(alim. por LP)"]
    for i, t in enumerate(cargas):
        x = 1.0 + i * 1.0; L.linea(x, 2.6, x, 2.2); s_interruptor(L, x, 2.1, s=0.10); L.linea(x, 2.05, x, 1.85); L.texto(x, 1.6, t, h=5.5, ha="center")
    # CC
    L.linea(7.4, 4.1, 10.6, 4.1, c=ROJ, lw=2.6); L.texto(7.4, 4.3, f"Barra 110 V CC (2 bancos de {R['Ah']:.0f} Ah, 4 h)", h=6.6, c=ROJ, peso="bold")
    for i, t in enumerate(["Rectificador-\ncargador 1", "Rectificador-\ncargador 2"]):
        x = 7.9 + i * 1.2; L.rect(x - 0.35, 4.6, 0.7, 0.4, lw=1.0); L.texto(x, 4.8, t, h=5.3, ha="center"); L.linea(x, 4.6, x, 4.1)
    for i, t in enumerate(["Bobinas de disparo\ny cierre (52)", "IED / relés 86", "PLC y regulador", "UPS 230 V CA\n(SCADA, HMI)", "Iluminación\nde emergencia"]):
        x = 7.5 + i * 0.75; L.linea(x, 4.1, x, 3.6); L.texto(x, 3.3, t, h=5.0, ha="center")
    ax.add_patch(Rectangle((10.0, 4.35), 0.5, 0.25, fc="white", ec=NE)); ax.text(10.25, 4.47, "Bat.", fontsize=5.5, ha="center", va="center")
    ax.text(5.5, 0.55, "Criterio N-1: la barra CA tiene dos fuentes (trafo de SSAA y grupo electrógeno con transferencia automática ATS); la CC tiene dos cargadores\n"
                       "y baterías que mantienen protecciones, interruptores, PLC y SCADA durante 4 h sin CA. Sin CC no hay disparo: por eso la CC es redundante.",
            fontsize=6.6, ha="center", color=GR)
    ax.set_title("SERVICIOS AUXILIARES DE LA CENTRAL (CA y CC)", fontsize=10, weight="bold")
    fig.tight_layout(); fig.savefig(FIG / "se_ssaa.pdf"); plt.close(fig)


# =====================================================================================
#  6. SCADA: NIVELES, RED, HMI, LAZOS, P&ID, LOGICA DE DISPARO
# =====================================================================================
def scada_niveles():
    fig, ax = plt.subplots(figsize=(12.5, 6.6)); ax.set_xlim(0, 14); ax.set_ylim(0, 6.8); ax.axis("off")
    niveles = [
        (5.8, "NIVEL 3 — Supervisión y despacho", "Centro de control del titular (remoto, VPN) y Centro de Coordinación del COES.\nTelemedida, telecontrol, consignas de generación y regulación secundaria (AGC) si el COES la asigna.", "#FFF3E0"),
        (4.4, "NIVEL 2 — Estación", "SCADA de central: 2 servidores redundantes, 2 HMI, historiador, gateway ICCP / IEC 60870-5-104, reloj GPS (IRIG-B/PTP),\ncortafuegos (IEC 62443), estación de ingeniería.", "#EAF3FF"),
        (3.0, "NIVEL 1 — Bahía / control", "PLC de unidad (secuencias), regulador de velocidad PID, AVR/excitación con PSS, IED de protección (generador, transformador, línea),\nPLC de obras de toma (compuertas, purga, caudal ecológico) y controlador conjunto de la central (potencia / nivel).", "#E8F5E9"),
        (1.6, "NIVEL 0 — Proceso", "Sensores y actuadores: velocidad (2 de 3), posición de agujas y deflectores, presiones, RTD, vibraciones, niveles de río, desarenador y\ncámara de carga, caudal ecológico y turbinado, posición de 52/89, TC y TT, servomotores, válvula esférica, compuertas.", "#F3E5F5"),
    ]
    for y_, tit, txt, col in niveles:
        ax.add_patch(FancyBboxPatch((0.4, y_ - 0.58), 10.3, 1.06, boxstyle="round,pad=0.03", fc=col, ec=AZ, lw=1.0))
        ax.text(0.65, y_ + 0.24, tit, fontsize=8.6, weight="bold", va="center")
        ax.text(0.65, y_ - 0.20, txt, fontsize=6.6, va="center")
    for y0, y1 in [(5.22, 4.98), (3.82, 3.58), (2.42, 2.18)]:
        flecha(ax, (5.5, y0), (5.5, y1), estilo="<|-|>", ms=12, lw=1.3)
    def lado(y_, txt, col):
        flecha(ax, (10.75, y_), (11.15, y_), c=col, estilo="-")
        ax.text(11.2, y_, txt, fontsize=6.8, ha="left", va="center", color=col)
    lado(5.1, "ICCP / IEC 60870-5-104\nal COES por OPGW\n(respaldo satelital)", AMB)
    lado(3.75, "Bus de estación IEC 61850\nMMS + GOOSE (fibra, PRP)", AZ)
    lado(3.0, "Teleprotección 87L / DTT\npor OPGW con Ananea", ROJ)
    lado(2.2, "Bus de proceso: cableado y\nIEC 61850-9-2 (opcional)", MOR)
    ax.set_title("NIVELES DE CONTROL Y COMUNICACIONES CON EL COES / SEIN", fontsize=10.5, weight="bold")
    fig.tight_layout(); fig.savefig(FIG / "se_scada_niveles.pdf"); plt.close(fig)


def scada_red():
    fig, ax = plt.subplots(figsize=(13, 7.2)); ax.set_xlim(0, 13); ax.set_ylim(0, 7.4); ax.axis("off")
    # zonas IEC 62443
    for (x, y_, w, h, t, c) in ((0.2, 5.55, 12.6, 1.7, "ZONA 3 — Externa / despacho", "#FFF3E0"), (0.2, 2.85, 12.6, 2.55, "ZONA 2 — DMZ y estación (sala de control)", "#EAF3FF"),
                                (0.2, 0.2, 12.6, 2.55, "ZONA 1 — Control y protección (bahías, unidades, obras de toma)", "#E8F5E9")):
        ax.add_patch(Rectangle((x, y_), w, h, fc=c, ec=GR, lw=0.8, ls="--")); ax.text(x + 0.1, y_ + h - 0.12, t, fontsize=7.2, va="top", weight="bold", color=GR)
    caja(ax, 0.6, 6.0, 2.6, 0.75, "Centro de Coordinación\ndel COES (ICCP / 104)", "#FFE0B2")
    caja(ax, 3.6, 6.0, 2.4, 0.75, "Centro de control\ndel titular (VPN)", "#FFE0B2")
    caja(ax, 6.4, 6.0, 2.6, 0.75, "SET Ananea (Electro Puno):\nteleprotección 87L / DTT", "#FFE0B2")
    caja(ax, 9.5, 6.0, 3.0, 0.75, "Enlace satelital VSAT\n(respaldo de voz y datos)", "#FFE0B2")
    caja(ax, 4.6, 4.75, 3.6, 0.45, "Cortafuegos redundantes + DMZ (gateway, servidor de parches)", "#FFCDD2")
    for x_ in (1.9, 4.8, 11.0):
        ax.plot([x_, x_], [6.0, 5.2 if x_ != 4.8 else 5.2], color=AMB, lw=1.2)
    ax.plot([1.9, 4.6], [5.2, 5.0], color=AMB, lw=1.2); ax.plot([4.8, 4.8], [5.2, 5.2], color=AMB); ax.plot([11.0, 8.2], [5.2, 5.0], color=AMB, lw=1.2)
    ax.plot([8.9, 8.9, 9.65, 9.65, 10.15, 10.15], [6.0, 5.45, 5.45, 2.62, 2.62, 2.5], color=ROJ, lw=1.4, ls="-."); ax.text(9.0, 5.62, "OPGW (fibra dedicada)", fontsize=6.0, color=ROJ)
    est = [("Servidor\nSCADA A", 0.6), ("Servidor\nSCADA B", 1.95), ("HMI 1", 3.3), ("HMI 2 /\ningeniería", 4.55), ("Historiador", 5.9),
           ("Gateway\nICCP/104", 8.4), ("GPS\nIRIG-B / PTP", 9.75), ("Impresora\nalarmas", 11.1)]
    for t, x in est:
        caja(ax, x, 3.75, 1.15, 0.6, t, "#FFFFFF", fs=6.3)
    # dos LAN (PRP)
    for yy, c, t in ((3.3, AZ, "LAN A"), (3.1, AZ2, "LAN B")):
        ax.plot([0.5, 12.6], [yy, yy], color=c, lw=2.2); ax.text(12.65, yy, t, fontsize=6.2, va="center", color=c)
    for t, x in est:
        ax.plot([x + 0.4, x + 0.4], [3.75, 3.3], color=AZ, lw=0.8); ax.plot([x + 0.75, x + 0.75], [3.75, 3.1], color=AZ2, lw=0.8)
    ax.plot([6.4, 6.4], [4.75, 3.3], color=AZ, lw=0.9); ax.plot([6.6, 6.6], [4.75, 3.1], color=AZ2, lw=0.9)
    ax.text(6.5, 2.96, "Bus de estación IEC 61850 (MMS + GOOSE), PRP (IEC 62439-3), switches gestionables IEC 61850-3", fontsize=6.4, ha="center", color=AZ)
    camp = [("PLC U1", "#C8E6C9"), ("Reg. vel. U1", "#C8E6C9"), ("AVR U1", "#C8E6C9"), ("IED gen. U1", "#FFCDD2"), ("PLC U2", "#C8E6C9"), ("Reg. vel. U2", "#C8E6C9"),
            ("AVR U2", "#C8E6C9"), ("IED gen. U2", "#FFCDD2"), ("IED trafo", "#FFCDD2"), ("IED línea\n87L/21", "#FFCDD2"), ("Control\nconjunto", "#C8E6C9"), ("Medidor\n0.2S", "#BBDEFB")]
    for i, (t, c) in enumerate(camp):
        x = 0.4 + i * 1.03
        caja(ax, x, 1.75, 0.95, 0.75, t, c, fs=5.9)
        ax.plot([x + 0.3, x + 0.3], [2.5, 3.3], color=AZ, lw=0.6); ax.plot([x + 0.65, x + 0.65], [2.5, 3.1], color=AZ2, lw=0.6)
    caja(ax, 0.4, 0.45, 4.6, 0.85, "Obras de toma (bocatoma, desarenador, cámara de carga):\nPLC + RTU, fibra en anillo por el canal (2.4 km) y radio de respaldo", "#DCEDC8", fs=6.2)
    ax.plot([2.7, 2.7], [1.3, 3.1], color=AZ2, lw=0.8, ls="--")
    caja(ax, 5.4, 0.45, 3.4, 0.85, "Hilos de disparo directos (cableados) IED → 86 → 52:\nla protección NO depende de la red", "#FFCDD2", fs=6.2)
    caja(ax, 9.2, 0.45, 3.4, 0.85, "Cámaras CCTV y control de acceso\n(VLAN separada, sin acceso al control)", "#ECEFF1", fs=6.2)
    ax.set_title("ARQUITECTURA DE LA RED SCADA Y DE COMUNICACIONES (zonas y conductos IEC 62443)", fontsize=10, weight="bold")
    fig.tight_layout(); fig.savefig(FIG / "se_scada_red.pdf"); plt.close(fig)


def hmi():
    fig, ax = plt.subplots(figsize=(13, 7.0)); ax.set_xlim(0, 13); ax.set_ylim(0, 7.2); ax.axis("off")
    ax.add_patch(Rectangle((0, 0), 13, 7.2, fc="#263238", ec="none"))
    ax.add_patch(Rectangle((0, 6.65), 13, 0.55, fc="#37474F", ec="none"))
    ax.text(0.2, 6.92, "PCH INAMBARI–LIMBANI · VISTA GENERAL", color="white", fontsize=9.5, weight="bold", va="center")
    for i, t in enumerate(["General", "Unidad 1", "Unidad 2", "SET 138 kV", "Obras de toma", "Alarmas", "Tendencias", "Eventos (SOE)"]):
        ax.add_patch(Rectangle((4.6 + i * 1.05, 6.72), 1.0, 0.4, fc="#455A64" if i else "#0277BD", ec="#90A4AE", lw=0.5))
        ax.text(5.1 + i * 1.05, 6.92, t, color="white", fontsize=5.8, ha="center", va="center")
    # perfil hidraulico
    def tanque(x, y_, w, h, nombre, val, nivel=0.7):
        ax.add_patch(Rectangle((x, y_), w, h, fc="none", ec="#B0BEC5", lw=1.0)); ax.add_patch(Rectangle((x, y_), w, h * nivel, fc="#0288D1", ec="none", alpha=0.8))
        ax.text(x + w / 2, y_ + h + 0.08, nombre, color="#ECEFF1", fontsize=6.2, ha="center", va="bottom")
        ax.text(x + w / 2, y_ - 0.1, val, color="#80DEEA", fontsize=6.0, ha="center", va="top", family="monospace")
    tanque(0.3, 4.3, 1.4, 1.2, "Río / bocatoma", f"Q río --- m³/s\nNivel {R['Z_cap'] + R['P_barr']:.2f}", 0.75)
    tanque(2.3, 4.3, 1.4, 1.0, f"Desarenador ({R['N_nave']} naves)", "Purga: AUTO", 0.8)
    tanque(4.3, 4.0, 1.4, 1.1, "Cámara de carga", f"Nivel {R['Z_cc']:.2f}\nConsigna AUTO", 0.72)
    for (x0, x1, yy) in ((1.7, 2.3, 4.7), (3.7, 4.3, 4.6)):
        ax.plot([x0, x1], [yy, yy], color="#0288D1", lw=4)
    ax.text(1.75, 4.85, f"Q eco ≥ --- m³/s", color="#A5D6A7", fontsize=5.6)
    ax.plot([5.7, 6.6, 7.0], [4.2, 2.9, 2.9], color="#0288D1", lw=5); ax.text(6.0, 3.7, f"Tubería Ø{R['D']:.2f} m\nP = --- bar", color="#ECEFF1", fontsize=5.8)
    for k, yy in enumerate((3.3, 2.3)):
        ax.plot([7.0, 7.6], [2.9, yy], color="#0288D1", lw=3)
        ax.add_patch(Circle((7.9, yy), 0.28, fc="#2E7D32", ec="white", lw=1.0)); ax.text(7.9, yy, f"U{k + 1}", color="white", fontsize=7, ha="center", va="center", weight="bold")
        ax.text(8.3, yy + 0.12, f"EN CARGA  P = {Pe / 2:.2f} MW  n = {R['n_turb']:.0f} rpm", color="#C8E6C9", fontsize=5.8, family="monospace")
        ax.text(8.3, yy - 0.12, f"Agujas 3/3 · Deflector 0 % · Válv. esf. ABIERTA", color="#B0BEC5", fontsize=5.6, family="monospace")
    # electrico
    ax.plot([7.9, 7.9], [1.55, 1.15], color="#FFCA28", lw=1.2); ax.plot([7.0, 11.5], [1.15, 1.15], color="#FFCA28", lw=2.5); ax.text(7.0, 1.27, f"Barra {Vg:.1f} kV", color="#FFCA28", fontsize=5.8)
    ax.add_patch(Circle((10.3, 1.55), 0.18, fc="none", ec="#FFCA28")); ax.add_patch(Circle((10.3, 1.8), 0.18, fc="none", ec="#FFCA28"))
    ax.plot([10.3, 10.3], [1.15, 1.37], color="#FFCA28"); ax.plot([10.3, 10.3], [1.98, 2.4], color="#EF5350", lw=1.2)
    ax.plot([9.6, 12.6], [2.4, 2.4], color="#EF5350", lw=2.5); ax.text(9.6, 2.52, f"Barra {Vl:.0f} kV", color="#EF5350", fontsize=5.8)
    ax.plot([12.2, 12.2], [2.4, 3.6], color="#EF5350", lw=1.2); ax.add_patch(Rectangle((12.12, 2.85), 0.16, 0.16, fc="#C62828", ec="white"))
    ax.text(12.35, 3.5, "LT a Ananea", color="#EF5350", fontsize=5.8, rotation=90)
    for (x_, y_) in ((7.9, 1.4), (10.3, 1.25)):
        ax.add_patch(Rectangle((x_ - 0.08, y_ - 0.08), 0.16, 0.16, fc="#C62828", ec="white"))
    # paneles
    ax.add_patch(Rectangle((0.3, 0.3), 5.9, 2.3, fc="#37474F", ec="#90A4AE", lw=0.6))
    ax.text(0.45, 2.45, "MEDIDAS DE LA CENTRAL", color="white", fontsize=6.8, weight="bold", va="top")
    meds = [("P total", f"{Pe:.2f} MW"), ("Q total", "+--- Mvar"), (f"V barra {Vl:.0f}", "--- kV"), ("f", "60.00 Hz"),
            ("Energía del día", "--- MWh"), ("Consigna COES", f"{Pe:.1f} MW"), ("Modo", "POTENCIA / NIVEL"), ("Caudal turbinado", f"{R['Qd']:.2f} m³/s")]
    for i, (k, v) in enumerate(meds):
        ax.text(0.5 + (i % 2) * 2.9, 2.0 - (i // 2) * 0.42, f"{k}:", color="#B0BEC5", fontsize=6.0)
        ax.text(1.85 + (i % 2) * 2.9, 2.0 - (i // 2) * 0.42, v, color="#80DEEA", fontsize=6.0, family="monospace")
    ax.add_patch(Rectangle((0.3, 0.05), 12.4, 0.22, fc="#B71C1C", ec="none"))
    ax.text(0.4, 0.16, "ALARMA ACTIVA (ejemplo): U2 temperatura cojinete guía 72 °C (alarma 75 °C / disparo 85 °C) — reconocer", color="white", fontsize=6.0, va="center")
    ax.text(12.7, 6.45, "Verde: en servicio · Rojo: cerrado/energizado · Gris: fuera de servicio\nValores '---': medidos en tiempo real", color="#B0BEC5", fontsize=5.2, ha="right", va="top")
    ax.set_title("PANTALLA PRINCIPAL DEL HMI (mímico de proceso y eléctrico; valores de diseño)", fontsize=10, weight="bold")
    fig.tight_layout(); fig.savefig(FIG / "se_hmi.pdf"); plt.close(fig)


def lazos():
    fig, ax = plt.subplots(figsize=(13, 7.4)); ax.set_xlim(0, 13); ax.set_ylim(0, 7.6); ax.axis("off")
    def sumador(x, y_):
        ax.add_patch(Circle((x, y_), 0.16, fc="white", ec=NE, lw=1.0)); ax.text(x, y_, "Σ", fontsize=7.5, ha="center", va="center")
    # 1) control conjunto + nivel
    ax.text(0.2, 7.3, "1) CONTROL CONJUNTO DE LA CENTRAL (potencia / nivel de la cámara de carga)", fontsize=8.2, weight="bold", color=AZ)
    caja(ax, 0.2, 6.05, 1.8, 0.75, "Consigna COES\n(despacho / AGC)", "#FFF3E0")
    caja(ax, 2.5, 6.05, 1.9, 0.75, "Controlador PI de nivel\nde la cámara de carga", "#E8F5E9")
    caja(ax, 4.9, 6.05, 1.9, 0.75, "Selector de modo:\nmín(P COES, P nivel)", "#E8F5E9")
    caja(ax, 7.3, 6.05, 2.0, 0.75, "Reparto entre unidades\n(igual carga / ηmáx)", "#E8F5E9")
    caja(ax, 9.8, 6.05, 1.5, 0.75, "Pref U1, Pref U2", "#FFFFFF")
    caja(ax, 2.5, 5.05, 1.9, 0.6, "Sensor de nivel LT-301\n(2 de 3)", "#F3E5F5", fs=6.2)
    ax.plot([1.1, 1.1, 5.85], [6.8, 7.02, 7.02], color=NE, lw=1.0); flecha(ax, (5.85, 7.02), (5.85, 6.8), c=NE); flecha(ax, (4.4, 6.42), (4.9, 6.35), c=NE); flecha(ax, (6.8, 6.42), (7.3, 6.42), c=NE); flecha(ax, (9.3, 6.42), (9.8, 6.42), c=NE)
    flecha(ax, (3.45, 5.65), (3.45, 6.05), c=NE)
    ax.text(11.4, 6.42, "Mantiene el nivel entre el mínimo de\nsumergencia y el aliviadero: la central\nturbina lo que llega por el canal.", fontsize=6.2, va="center")
    # 2) regulador de velocidad
    ax.text(0.2, 4.55, "2) REGULADOR DE VELOCIDAD (PID con estatismo) — cada unidad", fontsize=8.2, weight="bold", color=AZ)
    sumador(0.75, 3.75); ax.text(0.2, 4.0, "n ref", fontsize=6.5); ax.text(0.45, 3.35, "n medida", fontsize=6.5)
    caja(ax, 1.2, 3.4, 1.7, 0.7, f"PID\nKp = {M7['CKp']:.2f}, Ki = {M7['CKi']:.2f}", "#E8F5E9", fs=6.2)
    sumador(3.3, 3.75); ax.text(3.15, 4.05, "Pref", fontsize=6.5)
    caja(ax, 3.7, 3.4, 1.8, 0.7, "Limitador de apertura\ny de velocidad de cierre\n(cierre pleno %.0f s)" % M7["CTcierre"], "#E8F5E9", fs=5.9)
    caja(ax, 5.9, 3.4, 1.6, 0.7, f"Servomotor de agujas\nTg = {M7['CTg']:.2f} s", "#FFFFFF", fs=6.2)
    caja(ax, 7.9, 3.4, 1.7, 0.7, f"Turbina + tubería\nTw = {M7['CTw']:.3f} s", "#BBDEFB", fs=6.2)
    sumador(10.0, 3.75)
    caja(ax, 10.4, 3.4, 1.5, 0.7, f"Rotor\nTa = {M7['CTa']:.2f} s", "#BBDEFB", fs=6.2)
    for p, q in (((0.91, 3.75), (1.2, 3.75)), ((2.9, 3.75), (3.14, 3.75)), ((3.46, 3.75), (3.7, 3.75)), ((5.5, 3.75), (5.9, 3.75)), ((7.5, 3.75), (7.9, 3.75)),
                 ((9.6, 3.75), (9.84, 3.75)), ((10.16, 3.75), (10.4, 3.75))):
        flecha(ax, p, q, c=NE)
    ax.plot([11.9, 12.5, 12.5, 0.75, 0.75], [3.75, 3.75, 2.95, 2.95, 3.59], color=NE, lw=0.9); ax.text(6.4, 2.82, "realimentación de velocidad", fontsize=6.0, ha="center")
    ax.text(10.0, 4.05, "Pe (carga)", fontsize=6.2, ha="center")
    ax.plot([6.7, 6.7, 3.3], [3.4, 3.2, 3.2], color=GR, lw=0.8, ls="--"); flecha(ax, (3.3, 3.2), (3.3, 3.59), c=GR); ax.text(4.9, 3.08, f"estatismo bp = {M7['Cbp']:.0f} %", fontsize=6.0, color=GR)
    caja(ax, 7.9, 4.25, 1.7, 0.42, "Deflector (2 s)", "#FFCDD2", fs=6.2); flecha(ax, (8.75, 4.25), (8.75, 4.1), c=ROJ)
    # 3) AVR
    ax.text(0.2, 2.35, "3) REGULACIÓN DE TENSIÓN (AVR + PSS + limitadores) — cada unidad", fontsize=8.2, weight="bold", color=AZ)
    sumador(0.75, 1.55); ax.text(0.2, 1.8, "V ref", fontsize=6.5)
    caja(ax, 1.2, 1.2, 1.6, 0.7, "AVR digital PID\n(IEEE 421.5)", "#E8F5E9", fs=6.2)
    caja(ax, 3.2, 1.2, 1.7, 0.7, "Excitatriz sin\nescobillas (AC)", "#FFFFFF", fs=6.2)
    caja(ax, 5.3, 1.2, 1.5, 0.7, "Generador\n" + f"{Sg:.1f} MVA", "#BBDEFB", fs=6.2)
    caja(ax, 1.2, 0.2, 1.6, 0.6, "PSS (PSS2B)\nΔω, ΔP", "#FFF3E0", fs=6.2)
    caja(ax, 3.2, 0.2, 2.7, 0.6, "Limitadores OEL / UEL / V/Hz\ny compensación de reactiva", "#FFF3E0", fs=6.2)
    for p, q in (((0.91, 1.55), (1.2, 1.55)), ((2.8, 1.55), (3.2, 1.55)), ((4.9, 1.55), (5.3, 1.55))):
        flecha(ax, p, q, c=NE)
    ax.plot([6.8, 7.2, 7.2, 0.75, 0.75], [1.55, 1.55, 1.05, 1.05, 1.39], color=NE, lw=0.9)
    flecha(ax, (2.0, 0.8), (0.75, 1.39), c=AMB); flecha(ax, (3.2, 0.5), (0.85, 1.42), c=AMB, rad=-0.2)
    ax.text(7.5, 1.55, "Modos: tensión (AVR), Q, fp, manual (FCR).\nConsigna de Q / V que pide el COES en la barra\nde 138 kV (con el OLTC del transformador).", fontsize=6.2, va="center")
    ax.set_title("LAZOS DE CONTROL DE LA CENTRAL", fontsize=10.5, weight="bold")
    fig.tight_layout(); fig.savefig(FIG / "se_lazos.pdf"); plt.close(fig)


def pid():
    fig, ax = plt.subplots(figsize=(13.5, 6.0)); ax.set_xlim(0, 13.5); ax.set_ylim(0, 6.2); ax.axis("off")
    def inst(x, y_, tag, sub, c="#FFFFFF"):
        ax.add_patch(Circle((x, y_), 0.27, fc=c, ec=NE, lw=0.9)); ax.plot([x - 0.27, x + 0.27], [y_, y_], color=NE, lw=0.6)
        ax.text(x, y_ + 0.09, tag.split("-")[0], fontsize=5.6, ha="center", va="center", weight="bold"); ax.text(x, y_ - 0.1, tag.split("-")[1], fontsize=5.2, ha="center", va="center")
        if sub:
            ax.text(x, y_ - 0.38, sub, fontsize=5.0, ha="center", va="top")
    def valv(x, y_, t):
        ax.add_patch(Polygon([(x - 0.15, y_ + 0.1), (x + 0.15, y_ - 0.1), (x + 0.15, y_ + 0.1), (x - 0.15, y_ - 0.1)], closed=True, fc="white", ec=NE, lw=0.9))
        ax.text(x, y_ + 0.18, t, fontsize=5.2, ha="center", va="bottom")
    W = "#0288D1"
    # rio y bocatoma
    ax.add_patch(Rectangle((0.2, 2.4), 1.4, 1.4, fc="#B3E5FC", ec=NE, lw=0.8)); ax.text(0.9, 3.95, "Río Inambari\n+ barraje", fontsize=6.3, ha="center", va="bottom")
    inst(0.55, 1.75, "LT-101", "nivel del río"); inst(1.25, 1.75, "FT-102", "Q ecológico\n(limnímetro aguas abajo)", "#FFF9C4")
    valv(1.85, 3.1, "XV-103\ncompuerta\ncaptación"); valv(1.0, 2.25, "XV-104 limpia")
    ax.plot([1.6, 2.6], [3.1, 3.1], color=W, lw=3)
    ax.add_patch(Rectangle((2.6, 2.6), 1.6, 1.0, fc="#B3E5FC", ec=NE, lw=0.8)); ax.text(3.4, 3.75, f"Desarenador\n{R['N_nave']} naves", fontsize=6.3, ha="center", va="bottom")
    inst(2.9, 1.75, "LT-201", "nivel"); valv(3.6, 2.45, "XV-202 purga"); inst(3.9, 1.75, "AT-203", "turbidez /\nsedimento")
    ax.plot([4.2, 6.0], [3.1, 3.1], color=W, lw=3); ax.text(5.1, 3.25, f"Canal {R['L_canal'] / 1000:.2f} km", fontsize=6.2, ha="center")
    ax.add_patch(Rectangle((6.0, 2.4), 1.5, 1.4, fc="#B3E5FC", ec=NE, lw=0.8)); ax.text(6.75, 3.95, "Cámara de carga", fontsize=6.3, ha="center", va="bottom")
    inst(6.3, 1.75, "LT-301", "nivel 2 de 3\n(control conjunto)", "#FFF9C4"); inst(7.0, 1.75, "LSH-302", "aliviadero /\nsumergencia mín."); valv(7.25, 2.6, "XV-303\ncompuerta")
    ax.plot([7.5, 8.6], [2.9, 2.9], color=W, lw=4); ax.plot([8.6, 9.4], [2.9, 1.6], color=W, lw=4)
    inst(8.2, 3.6, "FT-304", "caudal ultrasónico\n(detección rotura)", "#FFCDD2"); inst(8.9, 3.6, "PT-305", "presión de\ncabecera")
    ax.text(8.4, 2.3, f"Tubería Ø{R['D']:.2f} m\n{R['L_tub']:.0f} m", fontsize=6.0)
    for k, yy in enumerate((2.3, 0.9)):
        ax.plot([9.4, 10.2], [1.6, yy], color=W, lw=3)
        valv(10.4, yy, f"XV-{k + 1}01\nválv. esférica")
        inst(10.4, yy - 0.55, f"ZT-{k + 1}02", "")
        ax.add_patch(Circle((11.4, yy), 0.32, fc="#C8E6C9", ec=NE)); ax.text(11.4, yy, f"T{k + 1}", fontsize=7, ha="center", va="center", weight="bold")
        ax.plot([10.6, 11.08], [yy, yy], color=W, lw=3)
        for j, (tg, s) in enumerate((("ST-%d03" % (k + 1), "velocidad\n2 de 3"), ("ZT-%d04" % (k + 1), "agujas /\ndeflector"), ("PT-%d05" % (k + 1), "presión\ninyector"),
                                     ("TT-%d06" % (k + 1), "RTD\ncojinetes"), ("VT-%d07" % (k + 1), "vibración"))):
            inst(12.1 + (j % 3) * 0.6 - 0.3, yy + (0.4 if j < 3 else -0.55) + (0 if k == 0 else 0), tg, "")
    ax.text(6.7, 0.15, "Tags ISA-5.1: L nivel, F caudal, P presión, S velocidad, Z posición, T temperatura, V vibración, A análisis; T transmisor, SH interruptor de alto.\n"
                       "Amarillo: lazos de control de la central · Rojo: disparo de emergencia (cierre de compuerta de cámara y válvulas esféricas por rotura de tubería).",
            fontsize=6.0, ha="center")
    ax.set_title("DIAGRAMA DE INSTRUMENTACIÓN DEL CIRCUITO HIDRÁULICO (P&ID simplificado)", fontsize=10, weight="bold")
    fig.tight_layout(); fig.savefig(FIG / "se_pid.pdf"); plt.close(fig)


def logica():
    fig, ax = plt.subplots(figsize=(13, 7.3)); ax.set_xlim(0, 13); ax.set_ylim(0, 7.75); ax.axis("off")
    def compuerta(x, y_, t, c):
        ax.add_patch(FancyBboxPatch((x, y_ - 0.45), 0.9, 0.9, boxstyle="round,pad=0.02", fc=c, ec=NE, lw=1.0))
        ax.text(x + 0.45, y_, t, fontsize=7, ha="center", va="center", weight="bold")
    grupos = [
        (6.3, ["87G diferencial", "51V sobrecorriente", "40 pérdida de excitación", "46 sec. negativa", "64G tierra estátor", "24 V/Hz", "32 potencia inversa", "59 / 81O"], "86E\nunidad", "#FFCDD2",
         ["Abrir 52-G (y 52-T1 si 87T)", "Desexcitar (abrir campo)", "Deflector a 'desviado' (2 s)", "Agujas a cero en 20 s", "Frenado y parada", "Bloquear rearranque (reposición manual)"]),
        (3.9, ["12 sobrevelocidad 125 %", "Temp. cojinetes (TT)", "Vibración (VT)", "Baja presión de aceite", "Falla del deflector", "Rotura de tubería (FT-304)"], "86M\nunidad", "#FFE0B2",
         ["Todo lo del 86E", "Cerrar válvula esférica (contrapeso)", "Contrachorro de frenado", "Rotura: cerrar compuerta de la cámara", "Exige inspección antes de reponer"]),
        (1.6, ["87T / 63 Buchholz", "49 / 26 temperatura", "87L / 21 de la línea", "DTT desde Ananea", "50BF falla de interruptor"], "86T / 86L", "#E1BEE7",
         ["Abrir 52-T2 / 52-L", "Abrir 52-G1 y 52-G2 (rechazo total)", "Ambas unidades: deflector y agujas", "50BF: dispara los interruptores vecinos", "Unidades a vacío o parada según causa"]),
    ]
    for y_, entradas, nom, col, salidas in grupos:
        n = len(entradas)
        for i, e in enumerate(entradas):
            yy = y_ + 0.9 - i * (1.8 / max(n - 1, 1))
            ax.text(2.9, yy, e, fontsize=6.4, ha="right", va="center"); ax.plot([2.95, 3.7], [yy, y_], color=GR, lw=0.6)
        compuerta(3.7, y_, "≥1\n(OR)", "#FFFFFF"); flecha(ax, (4.6, y_), (5.3, y_), c=NE)
        compuerta(5.3, y_, nom, col)
        for i, s in enumerate(salidas):
            yy = y_ + 0.9 - i * (1.8 / max(len(salidas) - 1, 1))
            ax.plot([6.2, 7.0], [y_, yy], color=ROJ, lw=0.6); ax.text(7.05, yy, s, fontsize=6.4, va="center")
    ax.text(0.2, 7.6, "Entradas (funciones ANSI)", fontsize=7.5, weight="bold"); ax.text(5.3, 7.6, "Relé de bloqueo", fontsize=7.5, weight="bold")
    ax.text(7.05, 7.6, "Acciones (salidas cableadas, independientes del SCADA)", fontsize=7.5, weight="bold")
    ax.text(10.4, 1.0, "86 = relé de bloqueo (lockout): mantiene la orden\nhasta reposición manual desde el panel.\nLa lógica es cableada y en el IED; el SCADA\nsolo registra la secuencia (SOE 1 ms).",
            fontsize=6.4, bbox=dict(boxstyle="round", fc="#FFF8E1", ec=AMB))
    ax.set_title("LÓGICA DE DISPARO Y BLOQUEO (86E / 86M / 86T / 86L)", fontsize=10.5, weight="bold")
    fig.tight_layout(); fig.savefig(FIG / "se_logica.pdf"); plt.close(fig)


unifilar(); esquema_barras(); celdas13(); set_planta(); ssaa(); scada_niveles(); scada_red(); hmi(); lazos(); pid(); logica()

# =====================================================================================
#  7. TABLAS DE EQUIPOS, SENALES, ENCLAVAMIENTOS Y DISPARO
# =====================================================================================
equipos = [
    ("Interruptor de generador 52-G1/G2", f"17.5 kV, {I_bar13:.0f} A, {Icc_asig13:.0f} kA, vacío, extraíble", f"{Ig:.0f} A; {Icc13:.2f} kA"),
    ("Interruptor 52-T1 (13.8 kV del trafo)", f"17.5 kV, {I_bar13:.0f} A, {Icc_asig13:.0f} kA, vacío", f"{IT13:.0f} A; {Icc13:.2f} kA"),
    ("Transformador elevador", f"{ST:.0f} MVA, {Vg:.1f}/{Vl:.0f} kV, YNd11, uk 10 \\%, OLTC $\\pm$10 \\%", f"2 $\\times$ {Sg:.1f} MVA"),
    ("Interruptores 52-T2 y 52-L", f"145 kV, {I_bar138:.0f} A, {Icc_asig138:.1f} kA, SF$_6$, mando tripolar (52-L monopolar)", f"{IT138:.0f} A; {Icc138:.2f} kA"),
    ("Seccionadores 89", f"145 kV, {I_bar138:.0f} A, {Icc_asig138:.1f} kA, apertura central, con cuchilla de tierra en línea", "--"),
    ("TC de generador / de línea", f"{M7.get('CTCg', 800):.0f}/1 A 5P20 + 0.2S / {M7.get('CTCl', 150):.0f}/1 A 5P20 + 0.2S", "Vol. 05-C"),
    ("Pararrayos 138 kV", f"ZnO, $U_r$ = {filas_ais[1][6]:.0f} kV, 10 kA, clase de descarga 2", "tabla de aislamiento"),
    ("Pararrayos y capacitor de generador", f"$U_r$ = {filas_ais[0][6]:.0f} kV + 0.25 $\\mu$F por fase", "frente escarpado"),
    ("Resistencia de neutro (c/ generador)", f"{R_N:.0f} $\\Omega$, {I_RN / 2:.1f} A, 10 s", f"$3I_{{C0}}$ = {I3C0:.1f} A"),
    ("Servicios auxiliares", f"Trafo {R['S_ss']:.0f} kVA {Vg:.1f}/0.40 kV + grupo electrógeno + 2 $\\times$ {R['Ah']:.0f} Ah 110 V CC", "Vol. 05"),
]
tabla("equipos", [f"{a} & {b} & {c} \\\\" for a, b, c in equipos])

senales = [
    ("Velocidad de la turbina (ST)", "AE", "3", "Regulación y 12 (2 de 3)"),
    ("Posición de agujas y deflectores (ZT)", "AE / AS", "3 + 3", "Regulador, secuencias"),
    ("Presión de inyector y cabecera (PT)", "AE", "3", "Golpe de ariete, 63"),
    ("RTD de cojinetes y devanados (TT)", "AE", "12", "49, alarma y 86M"),
    ("Vibración de cojinetes (VT)", "AE", "4", "Alarma y 86M"),
    ("Tensión, corriente, P, Q, f del generador", "AE", "6", "Medida, protecciones"),
    ("Posición de 52 / 89 / cuchillas de tierra", "DE", "16", "Enclavamientos, SCADA"),
    ("Caudal ecológico (FT-102)", "AE", "1", "R.J. 267-2019-ANA"),
    ("Nivel de cámara de carga (LT-301)", "AE", "3", "Control conjunto (2 de 3)"),
    ("Caudal de tubería (FT-304)", "AE", "2", "Detección de rotura"),
    ("Órdenes de arranque, parada, sincronización", "DS", "12", "PLC de unidad, 25"),
    ("Consignas P / Q desde el COES", "AS (red)", "2", "ICCP / IEC 60870-5-104"),
]
tabla("senales", [f"{d} & {t} & {n} & {u} \\\\" for d, t, n, u in senales])

enclav = [
    ("Cerrar 52-L", "89-L1 y 89-L2 cerrados, cuchillas de tierra abiertas, verificación de sincronismo 25 o línea muerta/barra viva autorizada por el COES"),
    ("Abrir o cerrar un 89", "Interruptor 52 de su bahía ABIERTO (el seccionador no maniobra bajo carga)"),
    ("Cerrar una cuchilla de tierra", "Seccionadores de la bahía abiertos y ausencia de tensión (27) en el tramo"),
    ("Cerrar 52-G", "Función 25: $\\Delta V \\leq$ 5 \\%, $\\Delta f \\leq$ 0.1 Hz, $\\Delta\\varphi \\leq$ 10°; 86E y 86M repuestos"),
    ("Cerrar 52-T2 / 52-T1", "87T y Buchholz repuestos; OLTC en posición de energización"),
    ("Arrancar una unidad", "SSAA y CC normales, aceite y refrigeración OK, frenos liberados, válvula esférica abierta, nivel de cámara sobre el mínimo"),
    ("Abrir la válvula esférica", "Presiones igualadas por el bypass (diferencial < 5 \\%)"),
    ("Insertar o extraer un interruptor 13.8 kV", "Interruptor abierto (enclavamiento mecánico de la celda)"),
]
tabla("enclav", [f"{a} & {b} \\\\" for a, b in enclav])

disparo = [
    ("87G, 51V, 40, 46, 64G, 24, 32", "86E", "Abre 52-G, desexcita, deflector + cierre de agujas en %.0f s, frena; bloquea el rearranque" % M7["CTcierre"]),
    ("12 (125 \\%), cojinetes, vibración, aceite, falla de deflector", "86M", "Todo lo de 86E + cierre de la válvula esférica y contrachorro; exige inspección"),
    ("Rotura de tubería (FT-304, caudal alto / caída de presión)", "86M de ambas", "Cierra válvulas esféricas y la compuerta de la cámara de carga"),
    ("87T, 63 Buchholz, 49/26", "86T", "Abre 52-T2 y 52-T1; abre 52-G1/G2 (las unidades quedan sin carga)"),
    ("87L, 21, 67N; DTT desde Ananea", "86L", "Abre 52-L; reenganche 79 solo si lo autoriza el COES; sin línea, ambas unidades a vacío"),
    ("81O/81U, 59/27 de la central", "86E", "Separación de la red según los ajustes del estudio de operatividad del COES"),
    ("50BF (falla de interruptor)", "86 del vecino", "Dispara los interruptores adyacentes y envía DTT al extremo remoto"),
]
tabla("disparo", [f"{a} & {b} & {c} \\\\" for a, b, c in disparo])

put("HIccGen", Icc13, 2); put("HIccAT", Icc138, 2); put("HipAT", ip138, 2); put("Hipgen", ip13, 1); put("HnBahias", 2, 0)
put("HconfBarra", "barra simple"); put("HVg", Vg, 1); put("HVl", Vl, 0); put("HST", ST, 0); put("HSg", Sg, 1)
put("Hmedicion", "0.2S"); put("HPe", Pe, 2); put("HLlt", Llt, 1); put("HIg", Ig, 0)
(RES / "valores10.tex").write_text("% Generado por calc/sistema_electrico.py (Vol. 05-F)\n" +
                                   "".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in V.items()), encoding="utf-8")
OUT.update(barra13=dict(I=I_bar13, Icc=Icc_asig13, platina=f"Cu {bb}x{hb}", sigma=sig13, ok=ok13),
           barra138=dict(I=I_bar138, Icc=Icc_asig138, tubo=sel[0], D=sel[1], flecha_mm=sel[6] * 1000, V0=sel[8]),
           neutro=dict(C0=C0, I3C0=I3C0, R_N=R_N))
(RES / "sistema_electrico.json").write_text(json.dumps(OUT, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
print(f"[SE] barra 13.8: Cu {bb}x{hb} {I_bar13} A, sig={sig13:.1f} MPa, Smin={S_min13:.0f} mm2 -> {'OK' if ok13 else 'REVISAR'} | "
      f"barra 138: tubo {sel[0]} f={sel[6] * 1000:.0f} mm V0={sel[8]:.0f} kV | LT: Zc={abs(Zc):.0f} SIL={SIL:.1f} MW Qc={Qcarga:.2f} Mvar "
      f"Vs(fp1)={casos[1][1]:.1f} kV Ferranti={V_ferr:.1f} kV perd={P_perd:.2f} MW | RN={R_N:.0f} ohm | Ka_lt={Ka_lt:.2f} d_arco={d_arco:.2f} m")
