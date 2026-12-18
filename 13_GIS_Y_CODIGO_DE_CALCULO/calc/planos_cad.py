"""
PLANOS CAD (DXF) DE LAS OBRAS CIVILES — fase F9
PCH Inambari–Limbani — Curso Centrales Hidroeléctricas, UNA Puno – EPIME

Dibuja en DXF (ezdxf), en metros y a partir de los resultados de los scripts:
  dxf/PC-01_Bocatoma.dxf            corte del barraje y planta de la bocatoma (Vol. 05 y 05-D)
  dxf/PC-02_Tuberia_anclajes.dxf    perfil de la tubería forzada con tramos, anclajes y silletas (Vols. 05, 05-D y 06)
  dxf/PM-01_Casa_maquinas.dxf       casa de máquinas de eje vertical: planta y corte A-A (Vols. 05-B y 05-D)
  dxf/PC-03_Obras_conduccion.dxf    canal, desarenador y cámara de carga con espesores y acero (Vol. 05-D)
y los exporta a PDF a escala exacta para las láminas A3 del Vol. 10 (figuras/cad_*.pdf).

Lee : resultados/resultados.json, resultados/estructural.json, resultados/valores4.tex
Ejecutar DESPUÉS de calc/estructural.py y calc/complementos.py.
Los dibujos son de anteproyecto: sin topografía de detalle ni estudio de suelos (ver Vol. 05-D).
"""
import json
import re
from pathlib import Path

import ezdxf
from ezdxf.enums import TextEntityAlignment
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from ezdxf.addons.drawing import RenderContext, Frontend
from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
from ezdxf.addons.drawing.config import Configuration, BackgroundPolicy, ColorPolicy

BASE = Path(__file__).resolve().parent.parent
RES, FIG, DXF = BASE / "resultados", BASE / "figuras", BASE / "dxf"
DXF.mkdir(exist_ok=True)
R = json.load(open(RES / "resultados.json", encoding="utf-8"))
E = json.load(open(RES / "estructural.json", encoding="utf-8"))
EC = json.load(open(RES / "estructural_conduccion.json", encoding="utf-8"))
G4 = {k: float(v.replace("\\,", "")) for k, v in
      re.findall(r"\\newcommand\{\\(G\w+)\}\{([\d.,\\]+)\}", (RES / "valores4.tex").read_text(encoding="utf-8"))}
W_MM, H_MM = 390.0, 220.0                       # área de dibujo de la lámina A3 (igual que las demás láminas)

CAPAS = {"CONCRETO": 7, "TERRENO": 30, "AGUA": 5, "EJES": 1, "COTAS": 3, "TEXTO": 7, "EQUIPOS": 4, "ACERO": 6, "OCULTO": 8}


def nuevo():
    doc = ezdxf.new("R2010", setup=True, units=6)          # 6 = metros
    for n, c in CAPAS.items():
        doc.layers.add(n, color=c)
    doc.layers.get("EJES").dxf.linetype = "CENTER"
    doc.layers.get("OCULTO").dxf.linetype = "DASHED"
    return doc, doc.modelspace()


def poli(msp, pts, capa="CONCRETO", cerrada=True):
    msp.add_lwpolyline(pts, close=cerrada, dxfattribs={"layer": capa})


def rect(msp, x, y, w, h, capa="CONCRETO"):
    poli(msp, [(x, y), (x + w, y), (x + w, y + h), (x, y + h)], capa)


def texto(msp, s, x, y, h, capa="TEXTO", al=TextEntityAlignment.MIDDLE_CENTER, rot=0):
    msp.add_text(s, height=h, rotation=rot, dxfattribs={"layer": capa, "style": "OpenSans"}).set_placement((x, y), align=al)


def cota(msp, p1, p2, base, ang=0, txt=None, esc=1.0):
    d = msp.add_linear_dim(base=base, p1=p1, p2=p2, angle=ang, dimstyle="EZDXF",
                           override={"dimtxt": 2.0 * esc, "dimasz": 1.6 * esc, "dimexe": 0.8 * esc, "dimexo": 0.8 * esc,
                                     "dimdec": 2, "dimclrd": 3, "dimclre": 3, "dimclrt": 3},
                           dxfattribs={"layer": "COTAS"})
    if txt:
        d.set_text(txt)
    d.render()


def nivel(msp, x, z, s, esc):
    """Símbolo de nivel (triángulo) y su texto."""
    a = 1.4 * esc
    poli(msp, [(x - a / 2, z + a), (x + a / 2, z + a), (x, z)], "COTAS")
    texto(msp, s, x + a, z + a * 1.1, 1.8 * esc, "COTAS", TextEntityAlignment.BOTTOM_LEFT)


def rotulo_grafico(msp, x, y, s, esc):
    texto(msp, s, x, y, 3.0 * esc, "TEXTO", TextEntityAlignment.BOTTOM_LEFT)


def exportar(doc, nombre, centro, esc):
    """Guarda el DXF y lo exporta a PDF con la escala exacta 1:esc_n (1 mm de papel = esc m)."""
    doc.saveas(DXF / f"{nombre}.dxf")
    fig = plt.figure(figsize=(W_MM / 25.4, H_MM / 25.4))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_axis_off()
    cfg = Configuration(background_policy=BackgroundPolicy.WHITE, color_policy=ColorPolicy.BLACK,
                        min_lineweight=0.18)
    Frontend(RenderContext(doc), MatplotlibBackend(ax), config=cfg).draw_layout(doc.modelspace(), finalize=False)
    cx, cy = centro
    ax.set_xlim(cx - W_MM * esc / 2, cx + W_MM * esc / 2); ax.set_ylim(cy - H_MM * esc / 2, cy + H_MM * esc / 2)
    ax.set_aspect("equal", adjustable="datalim")
    fig.savefig(FIG / f"cad_{nombre.split('_')[0].lower().replace('-', '')}.pdf"); plt.close(fig)


# =====================================================================================
# PC-01  BOCATOMA: CORTE DEL BARRAJE Y PLANTA (Esc. 1:250)
# =====================================================================================
def bocatoma():
    doc, msp = nuevo()
    es = 0.25                                    # 1:250 -> 1 mm = 0.25 m (alturas de texto en mm de papel × es)
    B = E["barraje"]; M = E["muro"]; ME = E["metrado"]
    P, Hd, Lp, Bw = R["P_barr"], R["Hd"], R["Lpoza"], R["B_rio"]
    b, c, H, d1, d2, df, ep, ed = B["b"], B["c"], B["H"], B["d1"], B["d2"], B["H"] - P, B["e_poza"], ME["e_dent"]
    # ---------------- CORTE (origen: talón aguas arriba, z = 0 en el lecho)
    ox, oz = 0.0, 0.0
    poli(msp, [(ox, oz - df), (ox, oz + P), (ox + c, oz + P), (ox + b, oz - df)])            # cuerpo
    rect(msp, ox, oz - df - d1, ed, d1); rect(msp, ox + b - ed, oz - df - d2, ed, d2)         # dentellones
    rect(msp, ox + b + 0.05, oz - ep, Lp, ep)                                              # losa de la poza (junta 5 cm)
    rect(msp, ox + b + Lp - 0.6, oz, 0.6, 0.5)                                             # umbral final
    msp.add_line((ox - 12, oz), (ox, oz), dxfattribs={"layer": "TERRENO"})
    msp.add_line((ox + b + Lp + 0.05, oz), (ox + b + Lp + 10, oz), dxfattribs={"layer": "TERRENO"})
    for (x0, x1, z) in [(ox - 12, ox, oz + P), (ox - 12, ox + b + Lp + 10, oz + P + Hd)]:
        msp.add_line((x0, z), (x1, z), dxfattribs={"layer": "AGUA"})
    nivel(msp, ox - 8, oz + P, f"Cresta +{P:.2f}", es)
    nivel(msp, ox - 8, oz + P + Hd, f"Avenida Q100 +{P + Hd:.2f}", es)
    nivel(msp, ox + b + Lp + 6, oz, "Lecho ±0.00", es)
    cota(msp, (ox, oz - df - d1 - 1.5), (ox + b, oz - df - d1 - 1.5), (0, oz - df - max(d1, d2) - 3), txt=f"b = {b:.2f}", esc=es)
    cota(msp, (ox + b, oz - ep - 1.5), (ox + b + Lp, oz - ep - 1.5), (0, oz - df - max(d1, d2) - 3), txt=f"Poza {Lp:.2f}", esc=es)
    cota(msp, (ox, oz + P), (ox + c, oz + P), (0, oz + P + 1.5), txt=f"c = {c:.2f}", esc=es)
    cota(msp, (ox - 1, oz - df), (ox - 1, oz + P), (ox - 3, 0), ang=90, txt=f"H = {H:.2f}", esc=es)
    cota(msp, (ox - 1, oz - df - d1), (ox - 1, oz - df), (ox - 3, 0), ang=90, txt=f"d1 = {d1:.2f}", esc=es)
    cota(msp, (ox + b + Lp + 1, oz - ep), (ox + b + Lp + 1, oz), (ox + b + Lp + 3, 0), ang=90, txt=f"e = {ep:.2f}", esc=es)
    texto(msp, f"Dentellones {ed:.2f} m de espesor; d1 = {d1:.1f} m, d2 = {d2:.1f} m", ox + b / 2 + Lp / 2, oz - df - max(d1, d2) - 6, 2.0 * es)
    rotulo_grafico(msp, ox - 12, oz + P + Hd + 4, "CORTE DEL BARRAJE   Esc. 1:250", es)
    # ---------------- PLANTA (a la derecha; y = 0 en la margen izquierda, flujo hacia +x)
    px, py = 45.0, -12.0
    Lm = Lp + 10                                   # longitud de cada muro (igual al metrado)
    rect(msp, px, py, b, Bw)                                                                # barraje
    rect(msp, px + b + 0.05, py, Lp, Bw)                                                    # poza
    for yb, s in ((py, -1), (py + Bw, 1)):                                                   # muros: pantalla y zapata
        rect(msp, px - 5, yb if s > 0 else yb - M["t_base"], Lm, M["t_base"])
        zap_y = yb - (M["Bz"] - M["punta"]) if s < 0 else yb + M["punta"] - M["Bz"] + M["t_base"]
        rect(msp, px - 5, zap_y if s < 0 else yb + M["t_base"] - M["punta"], Lm, M["Bz"], "OCULTO")
    rect(msp, px - 5, py + Bw + M["t_base"], 4.0, R["b_c"], "CONCRETO")                    # boca de captación (margen derecha)
    texto(msp, "Captación", px - 3, py + Bw + M["t_base"] + R["b_c"] / 2, 2.0 * es)
    msp.add_line((px - 12, py + Bw / 2), (px + b + Lp + 12, py + Bw / 2), dxfattribs={"layer": "EJES"})
    texto(msp, "Flujo →", px - 9, py + Bw / 2 + 1.0, 2.2 * es, "AGUA")
    texto(msp, "BARRAJE", px + b / 2, py + Bw * 0.75, 2.0 * es, rot=90)
    texto(msp, "POZA DISIPADORA", px + b + Lp / 2, py + Bw * 0.75, 2.0 * es)
    cota(msp, (px + b + Lp + 4, py), (px + b + Lp + 4, py + Bw), (px + b + Lp + 7, 0), ang=90, txt=f"B = {Bw:.1f}", esc=es)
    cota(msp, (px - 5, py - 12), (px - 5 + Lm, py - 12), (0, py - 13.5), txt=f"Muro {Lm:.1f}", esc=es)
    texto(msp, f"Muros en voladizo H = {M['H']:.2f} m; zapata {M['Bz']:.1f} m (línea discontinua)", px + Lm / 2, py - 17, 2.0 * es)
    rotulo_grafico(msp, px - 12, py + Bw + 10, "PLANTA DE LA BOCATOMA   Esc. 1:250", es)
    exportar(doc, "PC-01_Bocatoma", (32.0, 0.0), es)


# =====================================================================================
# PC-02  TUBERÍA FORZADA: PERFIL CON ANCLAJES Y SILLETAS (Esc. 1:1500)
# =====================================================================================
def tuberia():
    doc, msp = nuevo()
    es = 1.50
    L, Lh, Zcc, Zcm = R["L_tub"], R["Lh_tub"], R["Z_cc"], R["Z_cm"]
    x = lambda s: s / L * Lh
    z = lambda s: Zcc - s / L * (Zcc - Zcm)
    msp.add_line((x(0), z(0)), (x(L), z(L)), dxfattribs={"layer": "ACERO", "lineweight": 50})
    for t in R["tramos"]:                                                          # tramos y espesores
        sm = (t["x0"] + t["x1"]) / 2
        texto(msp, f"Tramo {t['i']}: e = {t['e']} mm", x(sm) + 6, z(sm) + 6, 2.2 * es, al=TextEntityAlignment.BOTTOM_LEFT)
        msp.add_line((x(t["x1"]) - 2, z(t["x1"]) - 2), (x(t["x1"]) + 2, z(t["x1"]) + 2), dxfattribs={"layer": "COTAS"})
    for a in E["anclajes"]:                                                        # bloques de anclaje (a escala)
        s, lado = a["s"], a["a"]
        rect(msp, x(s) - lado / 2, z(s) - a["h"] / 2, lado, a["h"])
        texto(msp, f"{a['id']}  {a['a']:.1f}×{a['a']:.1f}×{a['h']:.1f} m  V = {a['V']:.0f} m³", x(s) - 8, z(s) - 4,
              2.2 * es, al=TextEntityAlignment.TOP_RIGHT)
        nivel(msp, x(s) + 4, z(s), f"{z(s):.2f}", es)
    s_a = [a["s"] for a in E["anclajes"]]
    for j in range(len(s_a) - 1):                                                   # silletas
        si = s_a[j] + R["sep_sill"]
        while si < s_a[j + 1] - 3:
            msp.add_line((x(si), z(si)), (x(si), z(si) - 2.0), dxfattribs={"layer": "CONCRETO"})
            si += R["sep_sill"]
    msp.add_line((x(0) - 30, Zcm - 15), (x(L) + 40, Zcm - 15), dxfattribs={"layer": "EJES"})
    cota(msp, (x(0), Zcm - 15), (x(L), Zcm - 15), (0, Zcm - 25), txt=f"Lh = {Lh:.2f}", esc=es)
    cota(msp, (x(L) + 20, Zcm), (x(L) + 20, Zcc), (x(L) + 35, 0), ang=90, txt=f"ΔZ = {Zcc - Zcm:.2f}", esc=es)
    rect(msp, x(0) - 25, Zcc - 3, 25, 6); texto(msp, "Cámara de carga", x(0) - 12.5, Zcc + 6, 2.4 * es)
    rect(msp, x(L), Zcm - 4, 30, 18); texto(msp, "Casa de máquinas", x(L) + 15, Zcm + 18, 2.4 * es)
    texto(msp, f"Tubería de acero ⌀ {R['D']:.2f} m, L = {L:.0f} m; silletas cada {R['sep_sill']:.0f} m", x(L / 2) + 40,
          z(L / 2) + 40, 2.6 * es, al=TextEntityAlignment.BOTTOM_LEFT)
    rotulo_grafico(msp, x(0) - 30, Zcc + 25, "PERFIL DE LA TUBERÍA FORZADA   Esc. 1:1500 (H = V)", es)
    exportar(doc, "PC-02_Tuberia_anclajes", ((x(0) + x(L)) / 2 + 20, (Zcc + Zcm) / 2 - 5), es)


# =====================================================================================
# PM-01  CASA DE MÁQUINAS DE EJE VERTICAL: PLANTA Y CORTE A-A (Esc. 1:200)
# =====================================================================================
def casa():
    doc, msp = nuevo()
    es = 0.20
    C = E["casa"]; Lc, Bc, sep = C["L"], C["B"], C["sep_u"]
    a_b = G4["GDcarc"] + 2.0; h_b = 3.0; Dg = G4["GDcarc"]; mur = 0.30
    xs = [9.0 + sep / 2, 9.0 + 3 * sep / 2]                       # ejes de las unidades (área de montaje de 9 m)
    # ---------------- PLANTA
    rect(msp, -mur, -mur, Lc + 2 * mur, Bc + 2 * mur); rect(msp, 0, 0, Lc, Bc)
    for xc in [Lc * k / 4 for k in range(5)]:                       # columnas de los pórticos
        for yc in (0.0, Bc):
            rect(msp, xc - 0.25, yc - 0.25, 0.5, 0.5)
    for yr in (0.5, Bc - 0.5):                                      # rieles del puente grúa
        msp.add_line((0, yr), (Lc, yr), dxfattribs={"layer": "OCULTO"})
    rect(msp, 0, 0, 9.0, Bc, "OCULTO"); texto(msp, "ÁREA DE MONTAJE", 4.5, 3.0, 2.0 * es)
    rect(msp, Lc - 7.0, 0, 7.0, Bc / 2, "CONCRETO"); texto(msp, "SALA DE CONTROL", Lc - 3.5, Bc / 4, 1.8 * es)
    rect(msp, Lc - 7.0, Bc / 2, 7.0, Bc / 2, "CONCRETO"); texto(msp, "CELDAS 13.8 kV / SS.AA.", Lc - 3.5, 3 * Bc / 4, 1.6 * es)
    for i, xc in enumerate(xs):
        rect(msp, xc - a_b / 2, Bc / 2 - a_b / 2, a_b, a_b, "OCULTO")
        msp.add_circle((xc, Bc / 2), Dg / 2, dxfattribs={"layer": "EQUIPOS"})
        msp.add_circle((xc, Bc / 2), G4["GDg"] / 2, dxfattribs={"layer": "EQUIPOS"})
        msp.add_line((xc, -2), (xc, Bc + 2), dxfattribs={"layer": "EJES"})
        texto(msp, f"G{i + 1}", xc, Bc / 2, 2.6 * es)
    msp.add_line((-3, Bc / 2), (Lc + 3, Bc / 2), dxfattribs={"layer": "EJES"})
    texto(msp, "A", xs[0], Bc + 3.0, 3.0 * es); texto(msp, "A", xs[0], -3.0, 3.0 * es)
    cota(msp, (0, -4), (Lc, -4), (0, -5.5), txt=f"{Lc:.2f}", esc=es)
    cota(msp, (xs[0], -2), (xs[1], -2), (0, -2.8), txt=f"{sep:.2f}", esc=es)
    cota(msp, (Lc + 2, 0), (Lc + 2, Bc), (Lc + 3.5, 0), ang=90, txt=f"{Bc:.2f}", esc=es)
    texto(msp, f"Bloques de cimentación {a_b:.2f} × {a_b:.2f} × {h_b:.1f} m (línea discontinua)", Lc / 2, -8.0, 2.0 * es)
    rotulo_grafico(msp, -mur, Bc + 5, "PLANTA   Esc. 1:200", es)
    # ---------------- CORTE A-A (transversal por G1; a la derecha)
    ox = Lc + 12.0
    hn = 14.0; z_riel = 10.5; z_fondo = -h_b - 1.0
    poli(msp, [(ox - mur, z_fondo), (ox - mur, hn), (ox, hn), (ox, 0), (ox + Bc, 0), (ox + Bc, hn), (ox + Bc + mur, hn),
               (ox + Bc + mur, z_fondo)])                           # muros y piso
    msp.add_line((ox - mur, z_fondo), (ox + Bc + mur, z_fondo), dxfattribs={"layer": "CONCRETO"})
    poli(msp, [(ox - 1, hn), (ox + Bc / 2, hn + 2.2), (ox + Bc + 1, hn)], "ACERO", cerrada=False)   # cubierta metálica
    rect(msp, ox + Bc / 2 - a_b / 2, -h_b, a_b, h_b, "CONCRETO")                                    # bloque de la unidad
    rect(msp, ox + Bc / 2 - Dg / 2, 0.3, Dg, G4["GLcarc"], "EQUIPOS")                               # generador (carcasa)
    rect(msp, ox + Bc / 2 - 1.6, -h_b + 0.6, 3.2, h_b - 0.9, "OCULTO")                              # cámara de la turbina
    msp.add_line((ox + Bc / 2, z_fondo - 1), (ox + Bc / 2, hn + 3), dxfattribs={"layer": "EJES"})
    rect(msp, ox + 0.3, z_riel, Bc - 0.6, 0.9, "ACERO"); texto(msp, f"Puente grúa {C['grua_t']} t", ox + Bc / 2, z_riel + 1.6, 2.2 * es)
    texto(msp, f"Turbina Pelton {R.get('z_iny', '')}".strip(), ox + Bc / 2, -h_b / 2, 1.8 * es)
    texto(msp, "Generador", ox + Bc / 2, 0.3 + G4["GLcarc"] / 2, 1.8 * es)
    nivel(msp, ox + Bc + 2, 0, "Piso de generadores ±0.00", es)
    nivel(msp, ox + Bc + 2, z_riel, f"Riel +{z_riel:.2f}", es)
    nivel(msp, ox + Bc + 2, z_fondo, f"Fondo {z_fondo:.2f}", es)
    cota(msp, (ox, hn + 4), (ox + Bc, hn + 4), (0, hn + 5), txt=f"Luz {Bc:.2f}", esc=es)
    cota(msp, (ox - 2, 0), (ox - 2, hn), (ox - 3.5, 0), ang=90, txt=f"{hn:.2f}", esc=es)
    rotulo_grafico(msp, ox - mur, hn + 7, "CORTE A-A   Esc. 1:200", es)
    exportar(doc, "PM-01_Casa_maquinas", (Lc / 2 + 12, 3.0), es)


# =====================================================================================
# PC-03  OBRAS DE CONDUCCIÓN: CANAL, DESARENADOR Y CÁMARA DE CARGA (Esc. 1:100)
# =====================================================================================
BARRA = {12.7: '1/2"', 15.9: '5/8"', 19.1: '3/4"', 25.4: '1"'}
REC = 0.05


def acero_muro(msp, x_cara, z0, z1, lado, m, es, dx_txt=0.0, dz_txt=0.0):
    """Barra vertical a REC de la cara mojada (lado=+1 si el muro está a la derecha de la cara) y su rótulo."""
    xa = x_cara + lado * REC
    msp.add_line((xa, z0 + REC), (xa, z1 - REC), dxfattribs={"layer": "ACERO"})
    msp.add_line((xa, z0 + REC), (xa - lado * 0.35, z0 + REC), dxfattribs={"layer": "ACERO"})   # pata de anclaje
    zt = (z0 + z1) / 2 + dz_txt
    msp.add_line((xa, zt), (xa - lado * 0.6 + dx_txt, zt + 0.4), dxfattribs={"layer": "COTAS"})
    al = TextEntityAlignment.BOTTOM_RIGHT if lado > 0 else TextEntityAlignment.BOTTOM_LEFT
    texto(msp, f"Ø{BARRA[m['barra']]}@{m['s']:.1f}", xa - lado * 0.6 + dx_txt, zt + 0.45, 1.6 * es, "ACERO", al)


def conduccion():
    doc, msp = nuevo()
    es = 0.15
    M = EC["muros"]
    # ---------------- (1) DESARENADOR, CORTE TRANSVERSAL
    D_ = EC["desarenador"]; N = int(R["N_nave"]); Bn = R["B_d_nave"]; H = D_["H"]; e = D_["e"]
    te, ti = D_["t_ext"], D_["t_int"]; ox, oz = 2.0, 16.0
    Btot = N * Bn + (N - 1) * ti
    rect(msp, ox - te, oz - e, Btot + 2 * te, e)                                 # losa
    rect(msp, ox - te, oz, te, H); rect(msp, ox + Btot, oz, te, H)              # muros exteriores
    x = ox
    for k in range(N):
        ht = 0.50                                                                # tolva de sedimentos
        poli(msp, [(x, oz + ht), (x + Bn / 2, oz), (x + Bn, oz + ht)], "CONCRETO", cerrada=False)
        msp.add_line((x, oz + R["h_d"]), (x + Bn, oz + R["h_d"]), dxfattribs={"layer": "AGUA"})
        texto(msp, f"Nave {k + 1}", x + Bn / 2, oz + 1.2, 2.0 * es)
        x += Bn
        if k < N - 1:
            rect(msp, x, oz, ti, H); x += ti
    msp.add_line((ox - te - 1.5, oz + H), (ox - te, oz + H), dxfattribs={"layer": "TERRENO"})
    msp.add_line((ox + Btot + te, oz + H), (ox + Btot + te + 1.5, oz + H), dxfattribs={"layer": "TERRENO"})
    rect(msp, ox - te, oz - e - 0.30, Btot + 2 * te, 0.30, "OCULTO")
    texto(msp, "Subdrenaje: grava 0.30 m, tubo perforado Ø4\" y válvulas de alivio al canal de purga", ox + Btot / 2, oz - e - 0.75, 1.6 * es)
    acero_muro(msp, ox, oz, oz + H, -1, M["des_ext"], es)
    acero_muro(msp, ox + Bn + ti, oz, oz + H, -1, M["des_int"], es, dz_txt=0.6)
    nivel(msp, ox + Btot + te + 0.3, oz + R["h_d"], f"Agua +{R['h_d']:.2f}", es)
    cota(msp, (ox - te, oz + H), (ox + Btot + te, oz + H), (0, oz + H + 0.9), txt=f"{Btot + 2 * te:.2f}", esc=es)
    cota(msp, (ox, oz + H), (ox + Bn, oz + H), (0, oz + H + 0.4), txt=f"{Bn:.2f}", esc=es)
    cota(msp, (ox - te - 0.6, oz), (ox - te - 0.6, oz + H), (ox - te - 0.6, 0), ang=90, txt=f"{H:.2f}", esc=es)
    texto(msp, f"Muros exteriores {te:.2f} m, tabiques {ti:.2f} m, losa {e:.2f} m", ox + Btot / 2, oz + H + 1.6, 1.8 * es)
    rotulo_grafico(msp, ox - te, oz + H + 2.3, f"1. DESARENADOR DE {N} NAVES, CORTE TRANSVERSAL   Esc. 1:150", es)
    # ---------------- (2) CANAL, SECCIÓN TÍPICA
    C_ = EC["canal"]; b, Hc, t, ec = C_["b"], C_["H"], C_["t"], C_["e"]; ox, oz = 37.0, 16.0
    poli(msp, [(ox - t, oz - ec), (ox + b + t, oz - ec), (ox + b + t, oz + Hc), (ox + b, oz + Hc), (ox + b, oz),
               (ox, oz), (ox, oz + Hc), (ox - t, oz + Hc)])
    msp.add_line((ox, oz + R["yc"]), (ox + b, oz + R["yc"]), dxfattribs={"layer": "AGUA"})
    msp.add_line((ox - t - 2.0, oz + Hc + 1.0), (ox - t, oz + Hc), dxfattribs={"layer": "TERRENO"})
    msp.add_line((ox + b + t, oz + Hc), (ox + b + t + 1.2, oz + Hc), dxfattribs={"layer": "TERRENO"})
    acero_muro(msp, ox + b, oz, oz + Hc, +1, M["canal"], es, dx_txt=-0.4, dz_txt=-0.9)
    nivel(msp, ox + 0.3, oz + R["yc"], f"y = {R['yc']:.2f}", es)
    cota(msp, (ox, oz - ec), (ox + b, oz - ec), (0, oz - ec - 0.6), txt=f"{b:.2f}", esc=es)
    cota(msp, (ox + b + t + 0.4, oz), (ox + b + t + 0.4, oz + Hc), (ox + b + t + 0.4, 0), ang=90, txt=f"{Hc:.2f}", esc=es)
    texto(msp, f"Muros {t:.2f} m, losa {ec:.2f} m", ox + b / 2, oz - ec - 1.3, 1.8 * es)
    rotulo_grafico(msp, ox - t - 1.0, oz + Hc + 2.3, "2. CANAL, SECCIÓN TÍPICA   Esc. 1:150", es)
    # ---------------- (3) CÁMARA DE CARGA, CORTE LONGITUDINAL
    K = EC["camara"]; L, Bk, Hk, y, tk, ek = K["L"], K["B"], K["H"], K["y"], K["t"], K["e"]
    Dt = R["D"]; ox, oz = 5.0, 1.0
    rect(msp, ox - tk, oz - ek, L + 2 * tk, ek)
    z_can = oz + y - R["yc"]                                                     # fondo del canal de llegada
    rect(msp, ox - tk, oz, tk, z_can - oz)                                      # muro de entrada (umbral = fondo del canal)
    poli(msp, [(ox + L, oz), (ox + L + tk, oz), (ox + L + tk, oz + 0.30), (ox + L, oz + 0.30)])
    rect(msp, ox + L, oz + 0.30 + Dt, tk, Hk - 0.30 - Dt)                         # muro de salida sobre la tubería
    rect(msp, ox + L + tk, oz + 0.30, 2.5, Dt, "EQUIPOS")                          # tubería forzada
    msp.add_line((ox + L - 0.5, oz + 0.30 + Dt / 2), (ox + L + tk + 3.0, oz + 0.30 + Dt / 2), dxfattribs={"layer": "EJES"})
    msp.add_line((ox, oz + y), (ox + L, oz + y), dxfattribs={"layer": "AGUA"})
    msp.add_line((ox, oz + y - K["banda"]), (ox + L, oz + y - K["banda"]), dxfattribs={"layer": "OCULTO"})
    xr = ox + L - 3.0
    msp.add_line((xr, oz), (xr + (Hk - 0.2) / 3.73, oz + Hk - 0.2), dxfattribs={"layer": "ACERO"})   # rejilla fina 75°
    texto(msp, "Rejilla fina 75°", xr - 0.2, oz + Hk + 0.2, 1.6 * es, al=TextEntityAlignment.BOTTOM_RIGHT)
    rect(msp, ox - tk - 3.0, z_can - 0.20, 3.0, 0.20)                             # losa del canal de llegada
    msp.add_line((ox - tk - 3.0, oz + y), (ox, oz + y), dxfattribs={"layer": "AGUA"})
    texto(msp, "Canal", ox - tk - 1.5, z_can - 0.7, 1.8 * es)
    acero_muro(msp, ox + L, oz + 0.30 + Dt, oz + Hk, +1, M["cc"], es, dx_txt=-0.2)
    nivel(msp, ox + 0.4, oz + y, f"N. normal +{y:.2f}", es)
    nivel(msp, ox + 4.5, oz + y - K["banda"], f"N. mínimo de control +{y - K['banda']:.2f}", es)
    nivel(msp, ox + 0.4, oz, "Fondo ±0.00", es)
    cota(msp, (ox, oz - ek), (ox + L, oz - ek), (0, oz - ek - 0.6), txt=f"{L:.2f}", esc=es)
    cota(msp, (ox + L + tk + 2.8, oz + 0.30 + Dt), (ox + L + tk + 2.8, oz + y), (ox + L + tk + 2.8, 0), ang=90,
         txt=f"hs+banda {y - 0.30 - Dt:.2f}", esc=es)
    cota(msp, (ox + L + tk + 1.4, oz + 0.30), (ox + L + tk + 1.4, oz + 0.30 + Dt), (ox + L + tk + 1.4, 0), ang=90, txt=f"Ø{Dt:.2f}", esc=es)
    texto(msp, f"Muros {tk:.2f} m, losa {ek:.2f} m; volumen útil {K['Vol']:.0f} m³", ox + L / 2, oz - ek - 1.3, 1.8 * es)
    rotulo_grafico(msp, ox - tk - 3.0, oz + Hk + 1.0, "3. CÁMARA DE CARGA, CORTE LONGITUDINAL   Esc. 1:150", es)
    # ---------------- (4) CÁMARA DE CARGA, PLANTA
    ox, oz = 32.0, 0.5
    rect(msp, ox - tk, oz - tk, L + 2 * tk, Bk + 2 * tk); rect(msp, ox, oz, L, Bk)
    poli(msp, [(ox - tk - 3.0, oz + Bk / 2 - b / 2), (ox - tk, oz + Bk / 2 - b / 2)], "CONCRETO", cerrada=False)
    poli(msp, [(ox - tk - 3.0, oz + Bk / 2 + b / 2), (ox - tk, oz + Bk / 2 + b / 2)], "CONCRETO", cerrada=False)
    texto(msp, "Canal", ox - tk - 1.5, oz + Bk / 2, 1.8 * es)
    rect(msp, ox + 1.5, oz + Bk, R["L_alv"] * 0 + L - 3.0, tk, "AGUA")
    texto(msp, f"Aliviadero lateral L = {R['L_alv']:.0f} m (cresta en el muro y canal de demasías)", ox + L / 2, oz + Bk + tk + 0.4, 1.6 * es)
    msp.add_line((ox + L - 3.0, oz), (ox + L - 3.0, oz + Bk), dxfattribs={"layer": "ACERO"})
    texto(msp, "Rejilla", ox + L - 3.4, oz + Bk / 2, 1.6 * es, rot=90)
    rect(msp, ox + L + tk, oz + Bk / 2 - Dt / 2, 2.5, Dt, "EQUIPOS")
    texto(msp, "Tubería", ox + L + tk + 1.25, oz + Bk / 2 - Dt / 2 - 0.4, 1.6 * es)
    rect(msp, ox + 0.5, oz + 0.3, 1.2, 1.2, "OCULTO"); texto(msp, "Purga", ox + 1.1, oz + 1.9, 1.6 * es)
    cota(msp, (ox, oz - tk), (ox + L, oz - tk), (0, oz - tk - 0.6), txt=f"{L:.2f}", esc=es)
    cota(msp, (ox + L + tk + 3.0, oz), (ox + L + tk + 3.0, oz + Bk), (ox + L + tk + 3.0, 0), ang=90, txt=f"{Bk:.2f}", esc=es)
    rotulo_grafico(msp, ox - tk - 3.0, oz + Bk + tk + 1.2, "4. CÁMARA DE CARGA, PLANTA   Esc. 1:150", es)
    exportar(doc, "PC-03_Obras_conduccion", (26.0, 11.5), es)


if __name__ == "__main__":
    bocatoma(); tuberia(); casa(); conduccion()
    print("DXF:", ", ".join(sorted(p.name for p in DXF.glob("*.dxf"))))
