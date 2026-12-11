"""
MODELOS 3D PARAMÉTRICOS (CadQuery / OpenCascade) — turbina Pelton y grupo de eje vertical.

Todas las dimensiones salen de resultados/turbina.json (Vol. 05-B) y resultados/valores4.tex (generador).
Salida (carpeta 16_MODELOS_3D/):
  step/  modelos a escala real (mm) para CAD/CAE
  stl/   solo la maqueta del grupo vertical; las piezas imprimibles salen de calc/stl_imprimibles.py
  png/   vistas de control
Uso: ~/.venvs/pch/bin/python calc/modelos_3d.py
"""
import json, math, re
from pathlib import Path
import cadquery as cq
import numpy as np

B = Path(__file__).resolve().parent.parent; ROOT = B.parent; OUT = ROOT / "16_MODELOS_3D"
for d in ("step", "stl", "png"): (OUT / d).mkdir(parents=True, exist_ok=True)
T = json.load(open(B / "resultados/turbina.json")); R = json.load(open(B / "resultados/resultados.json"))
G4 = {k: float(v.replace("\\,", "")) for k, v in re.findall(r"\\newcommand\{\\(G\w+)\}\{([\d.,\\]+)\}", (B / "resultados/valores4.tex").read_text())}
mm = lambda m: m * 1000.0
# ------------------------------------------------------------------ dimensiones (mm)
Dp, Dext, Ddisc = mm(T["D"]), mm(T["D_ext"]), mm(T["D_disc"])
d0, Bc, Lc, Tc = mm(T["d0"]) if T["d0"] < 5 else T["d0"], mm(T["B"]) if T["B"] < 5 else T["B"], mm(T["L"]) if T["L"] < 5 else T["L"], mm(T["T"]) if T["T"] < 5 else T["T"]
zb, z_iny = int(T["zb"]), int(T["z"])
e_disc = mm(T["e_disc"]) if T["e_disc"] < 5 else T["e_disc"]; d_eje = mm(T["d_eje"]) if T["d_eje"] < 5 else T["d_eje"]
dt = mm(T["dt"]) if T["dt"] < 5 else T["dt"]; d_ag = mm(T["d_aguja"]) if T["d_aguja"] < 5 else T["d_aguja"]
D_iny = mm(T["D_iny"]) if T["D_iny"] < 5 else T["D_iny"]; s_max = mm(T["s_max"]) if T["s_max"] < 5 else T["s_max"]; D_pist = mm(T["D_pist"]) if T["D_pist"] < 5 else T["D_pist"]
Rp, r0, r1 = Dp / 2, Ddisc / 2, Dext / 2
t_par = max(12.0, 0.12 * d0)                                     # espesor de pared de la cuchara
a_esc, e_esc = 1.2 * d0, 0.35 * d0                                # escotadura (ancho, profundidad)
ESCALAS = {"rodete": 12, "cuchara": 3, "inyector": 6, "grupo_vertical": 30}
print(f"Dp={Dp:.0f} Dext={Dext:.0f} Ddisc={Ddisc:.0f} d0={d0:.1f} B={Bc:.0f} L={Lc:.0f} T={Tc:.0f} zb={zb} e_disc={e_disc:.0f} d_eje={d_eje:.0f}")


def elipsoide(a, b, c, centro):
    s = cq.Solid.makeSphere(1.0, angleDegrees1=-90, angleDegrees2=90)
    m = cq.Matrix([[a, 0, 0, 0], [0, b, 0, 0], [0, 0, c, 0]])
    return s.transformGeometry(m).translate(cq.Vector(*centro))


def cuchara():
    """Cuchara en coordenadas locales: X radial (raíz en x=0, punta en x=L), Y tangencial (abre hacia -Y), Z axial (ancho B)."""
    a, b, c = 0.50 * Lc, Tc, 0.26 * Bc
    xc = 0.52 * Lc
    ext = elipsoide(a, b, c, (xc, 0, Bc / 4)).fuse(elipsoide(a, b, c, (xc, 0, -Bc / 4)))
    caja = cq.Solid.makeBox(2 * Lc, 2 * Tc, 2 * Bc, pnt=cq.Vector(-Lc / 2, 0, -Bc))    # conserva y >= 0 (detrás del plano de apertura)
    cuerpo = ext.intersect(caja)
    inte = elipsoide(a - t_par, b - t_par, c - t_par, (xc, -1.0, Bc / 4)).fuse(elipsoide(a - t_par, b - t_par, c - t_par, (xc, -1.0, -Bc / 4)))
    cuerpo = cuerpo.cut(inte)
    # escotadura en la punta, centrada en la arista divisoria
    esc = cq.Solid.makeCylinder(a_esc / 2, 3 * Tc, pnt=cq.Vector(xc + a - e_esc + a_esc / 2, -Tc, 0), dir=cq.Vector(0, 1, 0))
    cuerpo = cuerpo.cut(esc)
    # raíz (pie) de unión al disco
    raiz = cq.Solid.makeBox(0.30 * Lc, 0.75 * Tc, 0.56 * Bc, pnt=cq.Vector(-0.12 * Lc, 0.10 * Tc, -0.28 * Bc))
    return cuerpo.fuse(raiz).clean()


def rodete():
    disco = cq.Workplane("XY").circle(r0).extrude(e_disc / 2, both=True)
    cubo = cq.Workplane("XY").circle(max(1.6 * d_eje / 2 + 40, 0.28 * r0)).extrude(0.75 * e_disc + 40, both=True)
    rod = disco.union(cubo).faces(">Z").workplane().hole(d_eje).val()
    for k in range(8):                                                    # agujeros de bridas
        ang = 2 * math.pi * k / 8; rb = 0.80 * max(1.6 * d_eje / 2 + 40, 0.28 * r0)
        rod = rod.cut(cq.Solid.makeCylinder(18, 4 * e_disc, pnt=cq.Vector(rb * math.cos(ang), rb * math.sin(ang), -2 * e_disc)))
    cu = cuchara()
    # local -> global: X radial, Y tangencial (contra el giro), Z axial = eje del rodete
    r_raiz = r0 - 0.10 * Lc
    for i in range(zb):
        th = 360.0 * i / zb
        c = cu.translate(cq.Vector(r_raiz, 0, 0)).rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), th)
        rod = rod.fuse(c)
    return rod.clean()


def inyector():
    """Tobera, aguja y servomotor revolucionados alrededor del eje X (boca en x = 0, el chorro sale hacia +X)."""
    Ri, Lcon = D_iny / 2, 2.2 * D_iny
    e_w = max(15.0, 0.06 * D_iny)
    perfil_cuerpo = [(-Lcon - 1.2 * D_iny, Ri), (-Lcon, Ri), (0, dt / 2), (0, dt / 2 + e_w), (-Lcon, Ri + e_w), (-Lcon - 1.2 * D_iny, Ri + e_w)]
    cuerpo = cq.Workplane("XY").polyline(perfil_cuerpo).close().revolve(360, (0, 0, 0), (1, 0, 0))
    brida = cq.Workplane("YZ").workplane(offset=-Lcon - 1.2 * D_iny).circle(Ri + e_w + 60).circle(Ri).extrude(40)
    tip = d_ag / 2 / math.tan(math.radians(T.get("alfa", 50.0) / 2))
    x_tip = -0.25 * s_max
    aguja = cq.Workplane("XY").polyline([(x_tip, 0), (x_tip - tip, d_ag / 2), (x_tip - tip - 0.6 * D_iny, d_ag / 2), (x_tip - tip - 0.6 * D_iny, 0.18 * d_ag),
                                         (-Lcon - 2.5 * D_iny, 0.18 * d_ag), (-Lcon - 2.5 * D_iny, 0)]).close().revolve(360, (0, 0, 0), (1, 0, 0))
    servo = cq.Workplane("YZ").workplane(offset=-Lcon - 2.5 * D_iny - 0.9 * D_pist).circle(D_pist / 2 + 25).extrude(0.9 * D_pist)
    return cuerpo.union(brida).union(aguja).union(servo).val().clean(), cuerpo.union(brida).val(), aguja.val()


def grupo_vertical(rod, iny):
    """Conjunto de una unidad: rodete horizontal (eje vertical Z), inyectores a 120°, distribuidor anular, eje y generador encima."""
    g = rod
    Rdist = r1 + 1.6 * D_iny
    for k in range(z_iny):
        a = 90.0 + 360.0 * k / z_iny
        # inyector tangente al círculo Pelton: boca a ~0.25 Rp antes del punto de impacto, eje X local = dirección del chorro
        p = iny.translate(cq.Vector(-0.35 * Rp, 0, 0)).rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), -90).translate(cq.Vector(Rp, 0, 0)).rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), a)
        g = g.fuse(p)
    toro = cq.Solid.makeTorus(Rdist, 0.45 * D_iny).cut(cq.Solid.makeBox(4 * Rdist, 4 * Rdist, 4 * Rdist, pnt=cq.Vector(-2 * Rdist, -4 * Rdist, -2 * Rdist)).rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), 30))
    g = g.fuse(toro)
    L_eje = 3.0 * mm(G4["GLg"]) + 2500
    eje = cq.Solid.makeCylinder(d_eje / 2, L_eje, pnt=cq.Vector(0, 0, -400))
    Dg, Lg = mm(G4["GDest"]), mm(G4["GLg"])
    z_gen = 1600.0
    estator = cq.Solid.makeCylinder(Dg / 2 + 150, Lg + 400, pnt=cq.Vector(0, 0, z_gen)).cut(cq.Solid.makeCylinder(mm(G4["GDg"]) / 2 + 15, Lg + 400, pnt=cq.Vector(0, 0, z_gen)))
    rotor = cq.Solid.makeCylinder(mm(G4["GDg"]) / 2 - 15, Lg, pnt=cq.Vector(0, 0, z_gen + 200))
    cruceta = cq.Solid.makeBox(Dg + 900, 400, 300, pnt=cq.Vector(-(Dg + 900) / 2, -200, z_gen + Lg + 500))
    cruceta = cruceta.fuse(cruceta.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), 90))
    return g.fuse(eje).fuse(estator).fuse(rotor).fuse(cruceta).clean()


def exportar(nombre, sol, esc):
    cq.exporters.export(cq.Workplane().add(sol), str(OUT / "step" / f"{nombre}.step"))
    if nombre == "grupo_vertical":                       # maqueta de exhibición; los STL de piezas salen de calc/stl_imprimibles.py (sólidos cerrados)
        cq.exporters.export(cq.Workplane().add(sol.scale(1.0 / esc)), str(OUT / "stl" / f"{nombre}_esc1-{esc}.stl"), tolerance=0.05, angularTolerance=0.15)
    bb = sol.BoundingBox(); print(f"{nombre}: {bb.xlen:.0f} x {bb.ylen:.0f} x {bb.zlen:.0f} mm reales -> {bb.xlen/esc:.0f} x {bb.ylen/esc:.0f} x {bb.zlen/esc:.0f} mm impresos (1:{esc}); volumen {sol.Volume()/1e9:.3f} m3")


if __name__ == "__main__":
    cu = cuchara(); exportar("cuchara_pelton", cu, ESCALAS["cuchara"])
    rod = rodete(); exportar("rodete_pelton", rod, ESCALAS["rodete"])
    print("masa rodete (acero inox 7 750 kg/m3):", round(rod.Volume() / 1e9 * 7750), "kg  (Vol. 05-B:", round(T["m_rod"]), "kg)")
    iny, cuerpo, aguja = inyector(); exportar("inyector", iny, ESCALAS["inyector"]); exportar("inyector_tobera", cuerpo, ESCALAS["inyector"]); exportar("inyector_aguja", aguja, ESCALAS["inyector"])
    gv = grupo_vertical(rod, iny); exportar("grupo_vertical", gv, ESCALAS["grupo_vertical"])
    json.dump(dict(escalas=ESCALAS, Dp=Dp, Dext=Dext, zb=zb, z_iny=z_iny), open(OUT / "parametros_modelos.json", "w"), indent=1)
