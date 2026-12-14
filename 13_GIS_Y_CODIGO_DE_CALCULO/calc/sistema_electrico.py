"""
VOL. 05-F - SUBESTACION, SISTEMA ELECTRICO Y SCADA (PCH Inambari-Limbani)

Genera, de forma reproducible, los diagramas y tablas del sistema electrico de alta:
  1. Diagrama unifilar DEFINITIVO de la central (se_unifilar.pdf).
  2. Esquema de barras de la SET elevadora 13.8/138 kV con detalle de bahias (se_barras.pdf).
  3. Disposicion fisica de la SET elevadora de 138 kV en planta (se_set_planta.pdf).
  4. Niveles de control y comunicaciones con el COES/SEIN (se_scada_niveles.pdf).
  5. Tablas: lista de senales (E/S), matriz de enclavamientos de maniobra y matriz disparo->bloqueo (86E/86M).

Lee : resultados/resultados.json
Sale: figuras/se_*.pdf, resultados/tab_se_*.tex, resultados/valores10.tex (macros \\H...)
Solo numpy/matplotlib.
"""
import json
import math
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle, FancyArrowPatch

BASE = Path(__file__).resolve().parent.parent
RES, FIG = BASE / "resultados", BASE / "figuras"
FIG.mkdir(exist_ok=True)
plt.rcParams.update({"font.family": "serif", "font.size": 8.5})
AZ, AZ2, AMB, ROJ, VER, GR, NE = "#0B3D91", "#1E88E5", "#FF8F00", "#C62828", "#2E7D32", "#6b7280", "#111111"

R = json.load(open(RES / "resultados.json"))
Sg = R["Sg_nom"] / 1e3          # MVA por generador
ST = R["S_T"]                   # MVA del trafo elevador
Vg = R["V_gen"] / 1e3           # 13.8 kV
Vl = R["V_lin"] / 1e3           # 138 kV
Ig = R["Ig"]                    # A
Ilt = R.get("Ig", 0)
Llt = R["L_lt"]
Pe = R["Pe"] / 1e3              # MW
V = {}
def put(k, v, d=2):
    V[k] = v if isinstance(v, str) else f"{v:,.{d}f}".replace(",", "\\,")
def tabla(n, filas):
    (RES / f"tab_se_{n}.tex").write_text("\n".join(filas) + "\n\\bottomrule\n", encoding="utf-8")


# =====================================================================================
#  BIBLIOTECA DE SIMBOLOS UNIFILARES (matplotlib)
# =====================================================================================
def barra(ax, x0, x1, y, lw=3.4, c=NE):
    ax.plot([x0, x1], [y, y], color=c, lw=lw, solid_capstyle="round", zorder=3)

def linea(ax, x0, y0, x1, y1, c=NE, lw=1.1):
    ax.plot([x0, x1], [y0, y1], color=c, lw=lw, zorder=2)

def interruptor(ax, x, y, s=0.17, c=NE, label=None):
    ax.add_patch(Rectangle((x - s / 2, y - s / 2), s, s, fill=True, fc="white", ec=c, lw=1.4, zorder=4))
    if label:
        ax.text(x + s * 0.9, y, label, fontsize=7, va="center", ha="left")

def seccionador(ax, x, y, h=0.26, c=NE, label=None, tierra=False):
    ax.plot([x, x], [y - h / 2, y - h / 2 + 0.03], color=c, lw=1.1)
    ax.plot([x, x + 0.12], [y - h / 2 + 0.03, y + h / 2 - 0.02], color=c, lw=1.3)   # cuchilla abierta
    ax.plot([x, x], [y + h / 2 - 0.02, y + h / 2], color=c, lw=1.1)
    ax.plot(x, y + h / 2, marker="o", ms=2.5, color=c)
    if tierra:
        ax.plot([x, x - 0.14], [y, y - 0.08], color=VER, lw=1.0)
        _tierra(ax, x - 0.14, y - 0.08, c=VER, sc=0.5)
    if label:
        ax.text(x + 0.16, y, label, fontsize=6.6, va="center", ha="left", color=c)

def ct(ax, x, y, label=None):
    ax.add_patch(Circle((x, y), 0.055, fill=False, ec=NE, lw=1.1, zorder=4))
    ax.add_patch(Circle((x, y + 0.02), 0.055, fill=False, ec=NE, lw=1.1, zorder=4))
    if label:
        ax.text(x + 0.12, y, label, fontsize=6.4, va="center", ha="left")

def vt(ax, x, y, label=None):
    linea(ax, x, y, x + 0.28, y)
    ax.add_patch(Circle((x + 0.28, y - 0.12), 0.07, fill=False, ec=NE, lw=1.1))
    ax.add_patch(Circle((x + 0.28, y - 0.23), 0.07, fill=False, ec=NE, lw=1.1))
    _tierra(ax, x + 0.28, y - 0.33, sc=0.6)
    if label:
        ax.text(x + 0.40, y - 0.1, label, fontsize=6.4, va="center", ha="left")

def pararrayos(ax, x, y, label=None):
    ax.add_patch(Rectangle((x - 0.05, y), 0.10, 0.22, fill=False, ec=NE, lw=1.2))
    ax.plot([x, x], [y + 0.22, y + 0.30], color=NE, lw=1.0)
    _tierra(ax, x, y, sc=0.7)
    if label:
        ax.text(x + 0.10, y + 0.11, label, fontsize=6.2, va="center", ha="left")

def trafo2(ax, x, y, label=None, r=0.19):
    ax.add_patch(Circle((x, y + r * 0.75), r, fill=False, ec=NE, lw=1.4, zorder=4))
    ax.add_patch(Circle((x, y - r * 0.75), r, fill=False, ec=NE, lw=1.4, zorder=4))
    if label:
        ax.text(x + r + 0.08, y, label, fontsize=7, va="center", ha="left")

def generador(ax, x, y, r=0.3, label=None):
    ax.add_patch(Circle((x, y), r, fill=True, fc="white", ec=NE, lw=1.6, zorder=4))
    ax.text(x, y, label or "G", fontsize=10, ha="center", va="center", weight="bold")

def _tierra(ax, x, y, c=NE, sc=1.0):
    for i, w in enumerate([0.14, 0.09, 0.05]):
        ax.plot([x - w * sc, x + w * sc], [y - i * 0.035 * sc, y - i * 0.035 * sc], color=c, lw=1.0)

def resist_neutro(ax, x, y):
    linea(ax, x, y, x, y - 0.18)
    ax.add_patch(Rectangle((x - 0.05, y - 0.38), 0.10, 0.20, fill=False, ec=NE, lw=1.2))
    linea(ax, x, y - 0.38, x, y - 0.52)
    _tierra(ax, x, y - 0.52, sc=0.7)


# =====================================================================================
#  1. DIAGRAMA UNIFILAR DEFINITIVO
# =====================================================================================
def unifilar():
    fig, ax = plt.subplots(figsize=(11, 8.2)); ax.axis("off")
    ax.set_xlim(0, 11); ax.set_ylim(0, 8.4)
    xg = [2.3, 4.3]                 # ejes de los dos grupos
    yG, yB13 = 0.9, 2.6             # generadores y barra 13.8 kV
    # generadores + 52-G + resistencia de neutro
    for i, x in enumerate(xg):
        generador(ax, x, yG, label=f"G{i+1}")
        linea(ax, x, yG + 0.3, x, yB13)
        interruptor(ax, x, 1.75, label=f"52-G{i+1}")
        resist_neutro(ax, x - 0.0, yG - 0.3) if False else None
        linea(ax, x - 0.5, yG, x - 0.9, yG)
        resist_neutro(ax, x - 0.9, yG)
        ax.text(x - 1.15, yG - 0.25, "R$_N$", fontsize=6.5, ha="right")
    ax.text(xg[0], yG - 0.55, f"2 x Sincrono 3$\\phi$, {Sg:.1f} MVA, {Vg:.1f} kV, fp 0.90, 300 rpm",
            fontsize=7.5, ha="left", color=AZ)
    # barra 13.8 kV
    barra(ax, 1.4, 6.2, yB13)
    ax.text(6.3, yB13, f"Barra de generacion {Vg:.1f} kV\n(barra simple, Icc = {R.get('Icc13',10.55) if False else 10.55:.1f} kA)",
            fontsize=7.5, va="center", ha="left", color=AZ, weight="bold")
    # servicios auxiliares
    xS = 5.6
    linea(ax, xS, yB13, xS, 2.0); interruptor(ax, xS, 2.0)
    trafo2(ax, xS, 1.35, r=0.14)
    ax.text(xS + 0.25, 1.3, f"SS.AA. {R['S_ss']:.0f} kVA\n{Vg:.1f}/0.40-0.23 kV", fontsize=6.8, va="center")
    # celda del transformador elevador
    xT = 3.3
    linea(ax, xT, yB13, xT, 3.3); interruptor(ax, xT, 3.0, label="52-T (BT)")
    trafo2(ax, xT, 3.9, r=0.26)
    ax.text(xT + 0.4, 3.9, f"Transformador elevador\n{ST:.0f} MVA, {Vg:.1f}/{Vl:.0f} kV\nYNd11, ONAN/ONAF, Z=10 %", fontsize=7.4, va="center")
    linea(ax, xT, 4.45, xT, 5.0)
    # ====== nivel 138 kV: barra simple con bahia de trafo y bahia de linea ======
    yB138 = 6.9
    # bahia del transformador (subida desde el trafo a la barra)
    pararrayos(ax, xT - 0.6, 4.7, "PR 138 kV")
    seccionador(ax, xT, 5.2, label="89-T2 (barra)")
    interruptor(ax, xT, 5.7, label="52-T2 (AT)")
    ct(ax, xT, 6.1, "TC")
    seccionador(ax, xT, 6.5, label="89-T1", tierra=True)
    linea(ax, xT, 6.75, xT, yB138)
    # barra 138 kV
    barra(ax, 2.0, 8.4, yB138, lw=4.0, c=AZ)
    ax.text(8.5, yB138, f"Barra {Vl:.0f} kV (barra simple)\nIcc = {10.55 if False else 1.24:.2f} kA", fontsize=7.6, va="center", color=AZ, weight="bold")
    # bahia de linea
    xL = 6.6
    linea(ax, xL, yB138, xL, 6.6)
    seccionador(ax, xL, 6.35, label="89-L2 (barra)")
    interruptor(ax, xL, 5.80, label="52-L")
    ct(ax, xL, 5.35, "TC")
    vt(ax, xL, 5.00, "TT")
    seccionador(ax, xL, 4.35, label="89-L1 (linea)", tierra=True)
    pararrayos(ax, xL - 0.7, 3.75, "PR")
    linea(ax, xL, 4.2, xL, 3.5)
    ax.add_patch(FancyArrowPatch((xL, 3.5), (xL, 2.8), arrowstyle="-|>", mutation_scale=12, color=AZ, lw=1.4))
    ax.text(xL + 0.25, 3.1, f"LT {Vl:.0f} kV, {Llt:.1f} km\nAAAC 240 mm$^2$\n-> SET Ananea 138/60 kV\n(Electro Puno / SEIN)", fontsize=7.4, va="center", color=AZ)
    # medicion comercial
    ax.plot([xL + 0.12, xL + 1.0], [5.35, 5.35], ls=":", color=GR, lw=1)
    ax.text(xL + 1.05, 5.35, "Medicion comercial 0.2S\n(COES) + reles 21/67N/79/25", fontsize=6.4, va="center", color=GR,
            bbox=dict(boxstyle="round", fc="white", ec=GR, lw=0.6))
    ax.set_title(f"DIAGRAMA UNIFILAR - PCH Inambari-Limbani ({Pe:.1f} MW)  |  Vol. 05-F", fontsize=11, weight="bold")
    fig.tight_layout(); fig.savefig(FIG / "se_unifilar.pdf", dpi=130); plt.close(fig)


# =====================================================================================
#  2. ESQUEMA DE BARRAS - detalle de bahia tipica 138 kV
# =====================================================================================
def esquema_barras():
    fig, ax = plt.subplots(figsize=(10, 5.6)); ax.axis("off"); ax.set_xlim(0, 10); ax.set_ylim(0, 5.8)
    yB = 5.0
    barra(ax, 0.6, 9.4, yB, lw=4.2, c=AZ)
    ax.text(0.6, yB + 0.22, f"BARRA SIMPLE {Vl:.0f} kV - SET elevadora de la central", fontsize=9.5, color=AZ, weight="bold")
    bahias = [(2.2, "BAHIA DE\nTRANSFORMADOR", "52-T2", "hacia trafo 25 MVA", True),
              (6.2, "BAHIA DE LINEA", "52-L", f"hacia LT {Vl:.0f} kV ({Llt:.0f} km)\nSET Ananea", False)]
    for x, tit, br, dest, es_trafo in bahias:
        seccionador(ax, x, yB - 0.5, label="89 barra", tierra=True)
        interruptor(ax, x, yB - 1.3, s=0.22, label=br)
        ct(ax, x, yB - 1.9, "TC 3x")
        if not es_trafo:
            vt(ax, x, yB - 2.4, "TT 3x")
        seccionador(ax, x, yB - 3.0, label=("89 trafo" if es_trafo else "89 linea"), tierra=True)
        pararrayos(ax, x - 0.75, yB - 3.7, "PR")
        linea(ax, x, yB - 0.1, x, yB - 3.25)
        ax.add_patch(FancyArrowPatch((x, yB - 3.35), (x, yB - 3.95), arrowstyle="-|>", mutation_scale=12, color=AZ, lw=1.4))
        ax.text(x, yB - 4.25, dest, fontsize=7, ha="center", color=AZ)
        ax.text(x + 1.15, yB - 0.1, tit, fontsize=8, ha="left", va="top", color=NE, weight="bold")
    ax.text(5.0, 0.35, "Cada bahia: seccionador de barra con cuchilla de puesta a tierra, interruptor de potencia SF6, TC (proteccion + medida),\n"
                       "TT en la bahia de linea, seccionador de salida con puesta a tierra y pararrayos. Barra simple ampliable a una 2.a linea/trafo.",
            fontsize=7, ha="center", color=GR)
    ax.set_title("ESQUEMA DE BARRAS DE LA SUBESTACION ELEVADORA (138 kV)", fontsize=10.5, weight="bold")
    fig.tight_layout(); fig.savefig(FIG / "se_barras.pdf", dpi=130); plt.close(fig)


# =====================================================================================
#  3. DISPOSICION FISICA DE LA SET 138 kV (planta)
# =====================================================================================
def set_planta():
    fig, ax = plt.subplots(figsize=(10, 6)); ax.set_xlim(0, 40); ax.set_ylim(0, 24); ax.set_aspect("equal")
    ax.add_patch(Rectangle((1, 1), 38, 22, fill=False, ec=NE, lw=1.4))
    ax.text(20, 23.3, "SET ELEVADORA 13.8/138 kV - DISPOSICION EN PLANTA (patio de 138 kV)", ha="center", fontsize=9.5, weight="bold")
    # porticos y barra
    for yb in [17.5]:
        ax.plot([5, 35], [yb, yb], color=AZ, lw=3)
        ax.text(5, yb + 0.5, "Barra 138 kV (porticos de celosia)", fontsize=7.5, color=AZ)
    equipos = [
        (8, 14, "Trafo\n25 MVA\n13.8/138", AMB, 4, 4),
        (8, 9, "Celda 13.8 kV\nGIS interior", AZ2, 5, 2.4),
        (20, 13.5, "Bahia\ntrafo 138:\n89-52-TC-89-PR", VER, 5, 3),
        (30, 13.5, "Bahia linea\n138 kV:\n89-52-TC-TT-89-PR", VER, 6, 3),
        (30, 6, "Portico de\nsalida de linea", GR, 4.5, 2.2),
        (14.5, 4.5, "Sala de control, SCADA,\nSSAA, bancos de bateria", AZ, 10, 2.6),
        (33, 19.5, "Malla de\npuesta a tierra\n(todo el patio)", VER, 5, 2.2),
    ]
    for x, y, t, c, w, h in equipos:
        ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.1", fc=c + "22" if len(c) == 7 else c, ec=c, lw=1.3))
        ax.text(x, y, t, ha="center", va="center", fontsize=6.8)
    # conexiones
    ax.annotate("", (8, 15.9), (8, 16.0)); ax.plot([8, 8], [16, 17.5], color=AMB, lw=1.4)
    ax.plot([20, 20], [15, 17.5], color=VER, lw=1.4); ax.plot([30, 30], [15, 17.5], color=VER, lw=1.4)
    ax.plot([8, 8], [10.2, 12], color=AZ2, lw=1.4); ax.plot([8, 20], [12, 12], color=AMB, lw=1.4); ax.plot([20, 20], [12, 12], color=AMB, lw=1.4)
    ax.plot([30, 30], [12, 8], color=VER, lw=1.4)
    ax.text(2, 2, "Escala indicativa. Franja de servidumbre y malla de tierra IEEE 80 (Vol. 05). Distancias minimas al terreno 8.7 m (CNE, 4790 m).",
            fontsize=6.5, color=GR)
    ax.axis("off")
    fig.tight_layout(); fig.savefig(FIG / "se_set_planta.pdf", dpi=130); plt.close(fig)


# =====================================================================================
#  4. NIVELES DE CONTROL Y COMUNICACIONES (SCADA)
# =====================================================================================
def scada_niveles():
    fig, ax = plt.subplots(figsize=(12.5, 6.6)); ax.set_xlim(0, 14); ax.set_ylim(0, 6.8); ax.axis("off")
    niveles = [
        (5.8, "NIVEL 3 - Supervision y despacho", "Centro de control del titular (remoto, VPN) + Centro de Control del COES (CDC).\nTelemedida, telecontrol, consignas de generacion, regulacion secundaria AGC.", "#FFF3E0"),
        (4.4, "NIVEL 2 - Estacion", "SCADA de central: 2 servidores redundantes, HMI, historiador, gateway ICCP, GPS (IRIG-B/PTP), firewall (IEC 62443).", "#EAF3FF"),
        (3.0, "NIVEL 1 - Bahia / control", "PLC de unidad, regulador de velocidad PID, AVR/excitacion, IED de proteccion (gen/trafo/linea), PLC de obras de toma.", "#E8F5E9"),
        (1.6, "NIVEL 0 - Proceso", "Sensores y actuadores: velocidad (2 de 3), posicion de agujas/deflector, presion, RTD, vibracion, niveles, caudal ecologico y turbinado, posicion de 52/89.", "#F3E5F5"),
    ]
    for y, tit, txt, col in niveles:
        ax.add_patch(FancyBboxPatch((0.5, y - 0.55), 10, 1.0, boxstyle="round,pad=0.03", fc=col, ec=AZ, lw=1.0))
        ax.text(0.75, y + 0.22, tit, fontsize=8.6, weight="bold", va="center")
        ax.text(0.75, y - 0.22, txt, fontsize=6.9, va="center")
    for y0, y1 in [(5.25, 4.95), (3.85, 3.55), (2.45, 2.15)]:
        ax.add_patch(FancyArrowPatch((5.5, y0), (5.5, y1), arrowstyle="<|-|>", mutation_scale=12, color=GR, lw=1.3))
    # anotaciones laterales (fuera de las cajas, a la derecha)
    def lado(y, txt, col):
        ax.add_patch(FancyArrowPatch((10.5, y), (10.95, y), arrowstyle="-", color=col, lw=1.0))
        ax.text(11.05, y, txt, fontsize=6.8, ha="left", va="center", color=col)
    lado(5.1, "ICCP / IEC 60870-5-104\nal COES (telemedida,\ntelecontrol, AGC)", AMB)
    lado(3.7, "Bus de estacion IEC 61850\n(fibra optica, PRP/HSR)", AZ)
    lado(3.0, "Teleproteccion de linea\n(87L / comparacion por OPGW)", ROJ)
    ax.set_title("NIVELES DE CONTROL Y COMUNICACIONES CON EL COES / SEIN", fontsize=10.5, weight="bold")
    fig.tight_layout(); fig.savefig(FIG / "se_scada_niveles.pdf", dpi=130); plt.close(fig)


unifilar(); esquema_barras(); set_planta(); scada_niveles()

# =====================================================================================
#  TABLAS
# =====================================================================================
# a) Lista de senales por unidad (resumen)
senales = [
    ("Velocidad de la turbina", "AE", "2 de 3", "Regulacion y 12 (sobrevelocidad)"),
    ("Posicion de agujas / deflector", "AE/AS", "3+1", "Regulador, secuencias"),
    ("Presion de caja espiral / tuberia", "AE", "2", "Golpe de ariete, 63"),
    ("RTD cojinetes y devanados", "AE", "8", "49, alarma/disparo"),
    ("Vibracion de cojinetes", "AE", "4", "Alarma/disparo mecanico"),
    ("Tension y corriente de generador", "AE", "6", "Medida, 87G/51V/40/32/46"),
    ("Posicion de 52-G / 52-T / 52-L / 89", "DE", "8", "Enclavamientos y SCADA"),
    ("Caudal ecologico (limnimetro aguas abajo)", "AE", "1", "R.J. 267-2019-ANA, COES"),
    ("Caudal turbinado y nivel de camara", "AE", "2", "Balance y control de toma"),
    ("Ordenes de arranque/parada/sincron.", "DS", "varias", "PLC de unidad, 25"),
]
tabla("senales", [f"{d} & {t} & {n} & {u} \\\\" for d, t, n, u in senales])

# b) Matriz de enclavamientos de maniobra (interlocks)
enclav = [
    ("Cerrar 52-L (linea)", "89-L1 y 89-L2 cerrados, sin puesta a tierra, 25 (sincronismo) OK"),
    ("Abrir 89 (seccionador)", "Su interruptor asociado 52 ABIERTO (no maniobra bajo carga)"),
    ("Cerrar cuchilla de tierra", "Seccionadores adyacentes abiertos y linea/barra sin tension (27)"),
    ("Cerrar 52-G (generador)", "25 cumplido: dV<=5 %, df<=0.1 Hz, dphi<=10 grados"),
    ("Energizar barra 138 kV", "Un solo camino de alimentacion; 89 de barra enclavados entre si"),
    ("Arranque de unidad", "SSAA OK, aceite y refrigeracion OK, frenos liberados, valvula esferica lista"),
]
tabla("enclav", [f"{a} & {b} \\\\" for a, b in enclav])

# c) Matriz disparo -> bloqueo (86E / 86M)
disparo = [
    ("87G, 87T, 51V, 40, 46, 64G, 24", "86E (electrico)", "Abre 52-G y 52-T2; apaga excitacion; deflector + cierre de agujas; bloquea rearranque"),
    ("21, 67N (linea)", "86E + 86L", "Abre 52-L; orden de transferencia al extremo remoto; reenganche 79 segun COES"),
    ("59/27, 81O/81U", "86E", "Separacion de la red segun PR COES; parada ordenada"),
    ("12 sobrevelocidad 125 %", "86M (mecanico)", "Deflector inmediato + cierre valvula esferica + cierre de agujas + freno"),
    ("Cojinetes / aceite / vibracion", "86M", "Parada de emergencia; requiere inspeccion antes de reponer"),
    ("63/49 transformador (Buchholz/temp.)", "86T", "Abre 52-T2 y 52-G; aisla el transformador"),
]
tabla("disparo", [f"{a} & {b} & {c} \\\\" for a, b, c in disparo])

put("HIccGen", 10.55, 2); put("HIccAT", 1.24, 2); put("HnBahias", 2, 0)
put("HconfBarra", "barra simple"); put("HVg", Vg, 1); put("HVl", Vl, 0); put("HST", ST, 0)
put("Hmedicion", "0.2S")
(RES / "valores10.tex").write_text("% Generado por calc/sistema_electrico.py (Vol. 05-F)\n" +
                                   "".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in V.items()), encoding="utf-8")
print("[SE] unifilar, barras, SET y SCADA generados; tablas senales/enclavamientos/disparo OK")
