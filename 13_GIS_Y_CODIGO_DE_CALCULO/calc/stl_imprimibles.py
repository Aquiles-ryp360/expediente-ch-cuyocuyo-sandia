"""
STL PARA IMPRESIÓN 3D garantizados como sólidos cerrados (booleanas sobre mallas con manifold3d).
Misma geometría paramétrica que calc/modelos_3d.py (los STEP para CAD salen de allí), construida con mallas para
asegurar archivos estancos que cualquier laminador acepte.
Salida: 16_MODELOS_3D/stl/*_esc1-N.stl y 16_MODELOS_3D/png/vistas_stl.png
"""
import json, math
from pathlib import Path
import numpy as np
import trimesh
from trimesh.creation import icosphere, cylinder, box, revolve
import manifold3d as mf

B = Path(__file__).resolve().parent.parent; OUT = B.parent / "16_MODELOS_3D"; (OUT / "stl").mkdir(parents=True, exist_ok=True); (OUT / "png").mkdir(exist_ok=True)
T = json.load(open(B / "resultados/turbina.json"))
mm = lambda v: v * 1000.0 if v < 5 else v
Dp, Dext, Ddisc = mm(T["D"]), mm(T["D_ext"]), mm(T["D_disc"]); d0, Bc, Lc, Tc = mm(T["d0"]), mm(T["B"]), mm(T["L"]), mm(T["T"])
zb = int(T["zb"]); e_disc, d_eje = mm(T["e_disc"]), mm(T["d_eje"]); dt, d_ag, D_iny, s_max, D_pist = mm(T["dt"]), mm(T["d_aguja"]), mm(T["D_iny"]), mm(T["s_max"]), mm(T["D_pist"])
Rp, r0, r1 = Dp / 2, Ddisc / 2, Dext / 2; t_par = max(12.0, 0.12 * d0); a_esc, e_esc = 1.2 * d0, 0.35 * d0
ESC = {"rodete": 12, "cuchara": 3, "inyector": 15}


def M(t):                      # trimesh -> manifold
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32)))


def T_(m):                     # manifold -> trimesh
    g = m.to_mesh(); return trimesh.Trimesh(g.vert_properties[:, :3], g.tri_verts, process=True)


def elip(a, b, c, ctr, sub=5):
    s = icosphere(subdivisions=sub); s.apply_scale((a, b, c)); s.apply_translation(ctr); return M(s)


def caja(lo, hi):
    lo, hi = np.array(lo, float), np.array(hi, float); b_ = box(extents=hi - lo); b_.apply_translation((lo + hi) / 2); return M(b_)


def cil(r, h, ctr, eje="z", sec=96):
    c = cylinder(radius=r, height=h, sections=sec)
    if eje == "y": c.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, (1, 0, 0)))
    if eje == "x": c.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, (0, 1, 0)))
    c.apply_translation(ctr); return M(c)


def cuchara(sub=5):
    a, b, c, xc = 0.50 * Lc, Tc, 0.26 * Bc, 0.52 * Lc
    ext = elip(a, b, c, (xc, 0, Bc / 4), sub) + elip(a, b, c, (xc, 0, -Bc / 4), sub)
    cuerpo = ext ^ caja((-Lc, 0, -Bc), (2 * Lc, 2 * Tc, Bc))                    # ^ = intersección (y >= 0)
    inte = elip(a - t_par, b - t_par, c - t_par, (xc, -1, Bc / 4), sub) + elip(a - t_par, b - t_par, c - t_par, (xc, -1, -Bc / 4), sub)
    cuerpo = cuerpo - inte
    cuerpo = cuerpo - cil(a_esc / 2, 3 * Tc, (xc + a - e_esc + a_esc / 2, 0, 0), eje="y")
    raiz = caja((-0.12 * Lc, 0.10 * Tc, -0.28 * Bc), (0.18 * Lc, 0.85 * Tc, 0.28 * Bc))
    return cuerpo + raiz


def rodete():
    rh = max(1.6 * d_eje / 2 + 40, 0.28 * r0)
    r = cil(r0, e_disc, (0, 0, 0), sec=256) + cil(rh, 1.5 * e_disc + 80, (0, 0, 0))
    r = r - cil(d_eje / 2, 4 * e_disc, (0, 0, 0))
    for k in range(8):
        a = 2 * math.pi * k / 8; r = r - cil(18, 4 * e_disc, (0.8 * rh * math.cos(a), 0.8 * rh * math.sin(a), 0), sec=32)
    cu = cuchara(sub=4); r_raiz = r0 - 0.10 * Lc
    for i in range(zb):
        th = 2 * math.pi * i / zb
        r = r + cu.translate((r_raiz, 0, 0)).rotate((0, 0, math.degrees(th)))
    return r


def rev(perfil, sec=128):
    """Revoluciona un perfil (x axial, r radial) alrededor del eje X (revolución nativa de manifold3d, siempre cerrada)."""
    p = np.array(perfil, float)
    pts = np.c_[np.maximum(p[:, 1], 0.0), p[:, 0]]                                     # (r, z): manifold revoluciona alrededor de su eje Y
    area = 0.5 * np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1])
    if area < 0: pts = pts[::-1]                                                         # contorno antihorario (área positiva)
    m = mf.CrossSection([pts.tolist()]).revolve(sec)                                     # resultado: eje de revolución = Z
    return m.rotate((0, 90, 0))                                                          # Z -> X


def inyector():
    Ri, Lcon, e_w = D_iny / 2, 2.2 * D_iny, max(15.0, 0.06 * D_iny)
    x0 = -Lcon - 1.2 * D_iny
    tobera = rev([(x0, Ri), (-Lcon, Ri), (0, dt / 2), (0, dt / 2 + e_w), (-Lcon, Ri + e_w), (x0, Ri + e_w)])
    brida = rev([(x0, Ri), (x0 + 40, Ri), (x0 + 40, Ri + e_w + 60), (x0, Ri + e_w + 60)])
    tip = d_ag / 2 / math.tan(math.radians(T.get("alfa", 50.0) / 2)); xt = -0.25 * s_max; xs = -Lcon - 2.5 * D_iny
    aguja = rev([(xt, 0.0), (xt - tip, d_ag / 2), (xt - tip - 0.6 * D_iny, d_ag / 2), (xt - tip - 0.6 * D_iny, 0.18 * d_ag), (xs, 0.18 * d_ag), (xs, 0.0)])
    servo = cil(D_pist / 2 + 25, 0.9 * D_pist, (xs - 0.45 * D_pist, 0, 0), eje="x")
    return tobera + brida, aguja + servo


def guardar(nombre, m, esc):
    t = T_(m.scale((1 / esc, 1 / esc, 1 / esc))); t.export(OUT / "stl" / f"{nombre}_esc1-{esc}.stl")
    print(f"{nombre} 1:{esc}: {np.round(t.extents, 1)} mm, cerrado={t.is_watertight}, cuerpos={len(t.split(only_watertight=False))}, vol={t.volume/1e3:.1f} cm3")
    return t


if __name__ == "__main__":
    tc = guardar("cuchara_pelton", cuchara(), ESC["cuchara"])
    tr = guardar("rodete_pelton", rodete(), ESC["rodete"])
    tob, ag = inyector(); ti = guardar("inyector_tobera", tob, ESC["inyector"]); ta = guardar("inyector_aguja", ag, ESC["inyector"]); guardar("inyector", tob + ag, ESC["inyector"])
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    fig = plt.figure(figsize=(14, 4.8))
    for i, (nm, m) in enumerate([("Rodete Pelton 1:12", tr), ("Cuchara 1:3", tc), ("Inyector (tobera) 1:6", ti)]):
        ax = fig.add_subplot(1, 3, i + 1, projection="3d"); n = m.face_normals; luz = np.clip(n @ np.array([.4, -.5, .75]), 0.15, 1)
        ax.add_collection3d(Poly3DCollection(m.vertices[m.faces], facecolors=plt.cm.Greys(0.25 + 0.6 * luz), edgecolor="none"))
        c, e = m.bounds.mean(0), m.extents.max() / 2; ax.set_xlim(c[0] - e, c[0] + e); ax.set_ylim(c[1] - e, c[1] + e); ax.set_zlim(c[2] - e, c[2] + e)
        ax.view_init(32, -60); ax.set_axis_off(); ax.set_title(nm, fontsize=10)
    fig.tight_layout(); fig.savefig(OUT / "png" / "vistas_stl.png", dpi=110)
