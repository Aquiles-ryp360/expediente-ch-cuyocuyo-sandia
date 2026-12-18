"""Construye en el motor todos los objetos de la escena del sitio (terreno, río, canal, obras, tubería, LT)
y la escena de detalle del grupo turbina-generador. Devuelve un diccionario con los objetos animables."""
import math
from pathlib import Path

import numpy as np
from PIL import Image

import datos as D
import geom as G
from escena import (Sitio, solido_coloreado, clasif_caja, remuestrear, muestrear, CONCRETO, CONCRETO_OSC, PASTO, TIERRA,
                    GRAVA, ACERO, ACERO_PINT, Marco)
from motor import matriz

R, E, EC, T, G4 = D.R, D.E, D.EC, D.T, D.G4
Z0 = D.Z0
AGUA_RIO = (0.80, 0.86, 0.80, 1.0)
AGUA = (0.85, 0.95, 1.0, 1.0)
VERDE_GEN = np.array([0.30, 0.48, 0.52]); AMARILLO = np.array([0.93, 0.72, 0.12]); ROJO = np.array([0.72, 0.16, 0.12])


def textura_sitio(S):
    f = D.CACHE / "textura_sitio.png"
    if f.exists():
        return np.asarray(Image.open(f))[::-1].copy()
    tex = D.textura_relieve(S.Z, {"cauce": S.mask_cauce, "corte": S.mask_corte}, n=4096)
    Image.fromarray(tex[::-1]).save(f)
    return tex


def quad(x0, y0, x1, y1, z, col=(1, 1, 1), uvx=None):
    """Rectángulo horizontal (uv.x = x local para el agua que corre hacia +x)."""
    V = np.array([[x0, y0, z], [x1, y0, z], [x1, y1, z], [x0, y0, z], [x1, y1, z], [x0, y1, z]])
    N = np.tile([0, 0, 1.0], (6, 1))
    UV = V[:, :2].copy()
    return G._arr(V, N, UV, col)


def poligono_h(pts, z, col=(1, 1, 1)):
    """Polígono horizontal convexo (abanico)."""
    pts = np.asarray(pts, float)
    V = []
    for i in range(1, len(pts) - 1):
        V += [pts[0], pts[i], pts[i + 1]]
    V = np.c_[np.array(V), np.full(len(V), z)]
    return G._arr(V, np.tile([0, 0, 1.0], (len(V), 1)), V[:, :2].copy(), col)


def torre(base, h=32.0, col=np.array([0.62, 0.64, 0.66])):
    """Torre de celosía esquemática (patas, cruces y 3 crucetas)."""
    x, y, z = base
    partes = []
    b0, b1 = 4.0, 1.0
    niv = np.linspace(0, h, 7)
    def esq(zz):
        r = b0 + (b1 - b0) * zz / h
        return [np.r_[x + sx * r, y + sy * r, z + zz] for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for k in range(4):
        partes.append(G.cilindro(esq(0)[k], esq(h)[k], 0.22, col, 6, tapas=False))
    for a, bz in zip(niv[:-1], niv[1:]):
        ea, eb = esq(a), esq(bz)
        for k in range(4):
            partes.append(G.cilindro(ea[k], eb[(k + 1) % 4], 0.09, col, 4, tapas=False))
            partes.append(G.cilindro(eb[k], eb[(k + 1) % 4], 0.09, col, 4, tapas=False))
    for zz, ancho in ((h - 8, 6.5), (h - 4, 5.0), (h, 3.5)):
        partes.append(G.caja(x - ancho, y - 0.3, z + zz - 0.25, x + ancho, y + 0.3, z + zz + 0.25, col))
    return G.unir(*partes)


def enlace(pa, ta, pb, tb, paso=2.0):
    """Curva de Hermite (plano xy) de pa a pb con tangentes ta, tb."""
    pa, pb = np.asarray(pa, float)[:2], np.asarray(pb, float)[:2]
    L = np.linalg.norm(pb - pa)
    ta = np.asarray(ta, float)[:2]; tb = np.asarray(tb, float)[:2]
    ta = ta / np.linalg.norm(ta) * L * 0.8; tb = tb / np.linalg.norm(tb) * L * 0.8
    t = np.linspace(0, 1, max(3, int(L / paso)))[:, None]
    h00 = 2 * t ** 3 - 3 * t ** 2 + 1; h10 = t ** 3 - 2 * t ** 2 + t; h01 = -2 * t ** 3 + 3 * t ** 2; h11 = t ** 3 - t ** 2
    return h00 * pa + h10 * ta + h01 * pb + h11 * tb


def dir_local(m, dx=1.0):
    a = m.a_mundo([[0.0, 0.0], [dx, 0.0]])
    return a[1] - a[0]


def catenaria(p0, p1, flecha_m, n=24):
    t = np.linspace(0, 1, n)[:, None]
    P = p0 + (p1 - p0) * t
    P[:, 2] -= 4 * flecha_m * t[:, 0] * (1 - t[:, 0])
    return P


def borde(bb, tol=0.02):
    x0, y0, z0, x1, y1, z1 = bb
    return lambda c: (np.abs(c[:, 0] - x0) < tol) | (np.abs(c[:, 0] - x1) < tol) | (np.abs(c[:, 1] - y0) < tol) | \
        (np.abs(c[:, 1] - y1) < tol) | (np.abs(c[:, 2] - z0) < tol)


def poner(M, S, man, marco, clasif, suelo, bb, tex, **kw):
    """Coloca un sólido de la maqueta: sus caras de suelo llevan la textura del terreno y el terreno
    se recorta (hueco) en su rectángulo, para que la obra quede 'excavada' en la ladera."""
    fondo = lambda c, nn: (np.abs(c[:, 2] - bb[2]) < 0.02) & (nn[:, 2] < -0.7)
    arr = solido_coloreado(man, clasif, lambda c, nn: fondo(c, nn) | suelo(c, nn))
    o = M.agregar(marco.prep(arr), modelo=marco.M(), **kw)
    blanco = lambda c, nn: np.ones((len(c), 3)) * 0.97
    sa = solido_coloreado(man, blanco, lambda c, nn: ~suelo(c, nn) | fondo(c, nn))
    sa = marco.prep(sa)
    w = (np.c_[sa[:, :3], np.ones(len(sa))] @ marco.M().T)[:, :3]
    sa[:, 6] = w[:, 0] / D.L; sa[:, 7] = w[:, 1] / D.L
    o2 = M.agregar(sa, modelo=marco.M(), tex=tex, **kw)
    x0, y0, x1, y1 = bb[0] + 0.05, bb[1] + 0.05, bb[3] - 0.05, bb[4] - 0.05
    if marco.esp:
        y0, y1 = -y1, -y0
    M.huecos.append((marco.o[0], marco.o[1], marco.ang, x0, x1, y0, y1))
    return o, o2


def construir(M, S=None):
    S = S or Sitio()
    O = {"S": S}
    # ---- terreno -----------------------------------------------------------------------------
    n = D.NPTS; X = np.arange(n) * D.PASO
    tex = M.textura(textura_sitio(S))
    O["terreno"] = M.agregar(G.malla_xy(X, X, S.Z - Z0), tex=tex, grupo="sitio", recorte=False)
    O["terreno"].huecos = 2                       # 2: también lo recorta el hueco del parche fino
    O["tex_terreno"] = tex
    # parche fino (2 m) en la bocatoma, con faldón para tapar la junta con la malla gruesa
    pc = S.parche
    Xp = pc["x0"] + np.arange(pc["n"]) * pc["paso"]
    XXp, YYp = np.meshgrid(Xp, Xp - pc["x0"] + pc["y0"])
    Yp = Xp - pc["x0"] + pc["y0"]
    Zp = pc["Z"] - Z0
    O["terreno_fino"] = M.agregar(G.malla_xy(Xp, Yp, Zp, uv=(XXp / D.L, YYp / D.L)), tex=tex, grupo="sitio", recorte=False)
    O["terreno_fino"].huecos = 1
    Lp = (pc["n"] - 1) * pc["paso"]
    borde_p = np.vstack([np.c_[Xp, np.full(len(Xp), Yp[0]), Zp[0]], np.c_[np.full(len(Yp), Xp[-1]), Yp, Zp[:, -1]],
                         np.c_[Xp[::-1], np.full(len(Xp), Yp[-1]), Zp[-1, ::-1]], np.c_[np.full(len(Yp), Xp[0]), Yp[::-1], Zp[::-1, 0]]])
    O["faldon"] = M.agregar(G.pared(borde_p, borde_p[:, 2] - 30.0, borde_p[:, 2], (0.32, 0.25, 0.18)), grupo="sitio", recorte=False, sombra=False, modo=2, emis=1.0)
    O["faldon"].huecos = 1                         # su cara de atrás se ve como talud de tierra
    M.huecos.append((pc["x0"] + Lp / 2, pc["y0"] + Lp / 2, 0.0, -Lp / 2 + 1, Lp / 2 - 1, -Lp / 2 + 1, Lp / 2 - 1, 2))

    # ---- río ---------------------------------------------------------------------------------
    P3 = np.c_[S.rio_xy, S.rio_ag]
    sb = S.rio_sb
    partes_r = []
    for sel in (S.rio_s <= sb - 14.0, S.rio_s >= sb + 30.0):
        idx = np.where(sel)[0]
        partes_r.append(G.cinta(P3[idx], 1.0, anchos=S.rio_ancho[idx] + 3.0))
    O["rio"] = M.agregar(G.unir(*partes_r), grupo="sitio", modo=1, flujo=2.6, espuma=0.35,
                         tint=AGUA_RIO, sombra=False, recorte=False)

    # ---- canal (empalmado con desarenador, bocatoma y cámara) -------------------------------
    b, Hc_, t_, yc = R["b_c"], R["H_canal"], EC["canal"]["t"], R["yc"]
    Bw, tb = R["B_rio"], E["muro"]["t_base"]
    yR = Bw + tb; yk0 = yR + 3.6 + 0.15; yk1 = yk0 + b
    ini = S.m_boc.a_mundo([[29.0, (yk0 + yk1) / 2]])[0]
    ent_d = S.m_des.a_mundo([[-6.0, 0.0]])[0]; sal_d = S.m_des.a_mundo([[S.des["L"] + 4.0, 0.0]])[0]
    yb_c = EC["camara"]["B"] / 2 - b / 2
    fin = S.m_cam.a_mundo([[-25.0, yb_c]])[0]
    C, s = S.canal_xy, S.canal_s

    def idx_cerca(p, desde=0):
        return desde + int(np.argmin(np.linalg.norm(C[desde:] - p[:2], axis=1)))
    tng = lambda i: C[min(i + 2, len(C) - 1)] - C[max(i - 2, 0)]
    d_boc = dir_local(S.m_boc); d_des = dir_local(S.m_des); d_cam = dir_local(S.m_cam)
    i0 = idx_cerca(ini); ja = int(np.searchsorted(s, s[i0] + 35.0))
    i1 = idx_cerca(ent_d); j1 = int(np.searchsorted(s, s[i1] - 30.0))
    if j1 <= ja + 2:
        tramo1 = np.vstack([ini, enlace(ini, d_boc, S.m_des.a_mundo([[-12.0, 0.0]])[0], d_des)[1:], ent_d])
    else:
        tramo1 = np.vstack([ini, enlace(ini, d_boc, C[ja], tng(ja))[1:-1], C[ja:j1],
                            enlace(C[j1], tng(j1), S.m_des.a_mundo([[-12.0, 0.0]])[0], d_des)[1:], ent_d])
    p_s = S.m_des.a_mundo([[S.des["L"] + 10.0, 0.0]])[0]
    i2 = idx_cerca(sal_d, i1); j2 = int(np.searchsorted(s, s[i2] + 35.0))
    i3 = idx_cerca(fin, i2); j3 = int(np.searchsorted(s, s[i3] - 70.0))
    p_c = S.m_cam.a_mundo([[-31.0, yb_c]])[0]
    tramo2 = np.vstack([sal_d, p_s, enlace(p_s, d_des, C[j2], tng(j2))[1:-1], C[j2:j3],
                        enlace(C[j3], tng(j3), p_c, d_cam)[1:], fin])
    O["canal_eje"] = []
    for tramo, z_a, z_b in ((tramo1, R["Z_cap"] - 0.15 - Z0, S.des["wl"]), (tramo2, S.des["wl"] - 0.25, R["Z_cc"] - Z0)):
        P, ss = remuestrear(tramo, 2.0)
        wl = z_a + (z_b - z_a) * ss / ss[-1]
        fondo = wl - yc; cor = fondo + Hc_
        d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); lat = np.c_[-d[:, 1], d[:, 0]]
        partes = [G.cinta(np.c_[P, fondo], b + 2 * t_, CONCRETO_OSC)]
        for sg in (1, -1):
            Pi = P + lat * sg * b / 2; Pe = P + lat * sg * (b / 2 + t_)
            partes += [G.pared(Pi, fondo, cor, CONCRETO), G.pared(Pe, fondo - 0.6, cor, CONCRETO),
                       G.cinta(np.c_[P + lat * sg * (b / 2 + t_ / 2), cor], t_, CONCRETO)]
        O.setdefault("canal_obj", []).append(M.agregar(G.unir(*partes), grupo="sitio"))
        O.setdefault("canal_agua", []).append(
            M.agregar(G.cinta(np.c_[P, wl], b, (1, 1, 1)), grupo="sitio", modo=1, flujo=10.25 / (b * yc), espuma=0.12,
                      tint=AGUA, sombra=False))
        O["canal_eje"].append((P, wl))

    # ---- obras de la maqueta ---------------------------------------------------------------
    sol = S.sol
    # bocatoma
    Bb = E["barraje"]; Lp = R["Lpoza"]; Hm = E["muro"]["H"]
    xv1 = -2.5; xv0 = xv1 - R["b_vent"]
    def ext_boc(c, nn):
        top = nn[:, 2] > 0.7
        margen = top & ((c[:, 1] < -tb - 0.05) | (c[:, 1] > yR + 0.05)) & (np.abs(c[:, 2] - Hm) < 0.05)
        lecho = top & (np.abs(c[:, 2]) < 0.05) & (c[:, 1] > 0) & (c[:, 1] < Bw) & ((c[:, 0] < -2.2) | (c[:, 0] > Bb["b"] + Lp))
        m = margen | lecho
        col = np.where(margen[:, None], PASTO, GRAVA)
        return m, col
    bbb = (-15, -tb - 6, -2.5, 29, yR + 9.5, 99)
    bbb = tuple(np.round(sol["O1_bocatoma_1-250"].bounding_box(), 3))
    q_boc = lambda c, nn: ((nn[:, 2] > 0.7) & ((c[:, 1] < -tb - 0.05) | (c[:, 1] > yR + 0.05)) & (np.abs(c[:, 2] - Hm) < 0.05))
    O["bocatoma"] = poner(M, S, sol["O1_bocatoma_1-250"], S.m_boc, clasif_caja(bbb, ext_boc), q_boc, bbb, tex, grupo="sitio")
    # agua de la bocatoma: remanso, lámina sobre el barraje, poza, desripiador y canal de salida
    P_ = R["P_barr"]; hv = 0.28
    xv1 = -2.5; xv0 = xv1 - R["b_vent"]
    zr = P_ + hv
    agua_b = [quad(xv0, yR, xv1, yR + 3.6, zr - 0.05), quad(xv1, yk0, 29.0, yk1, R["Z_cap"] - 0.15 - Z0 - S.m_boc.o[2])]
    O["boc_agua"] = M.agregar(S.m_boc.prep(G.unir(*agua_b)), grupo="sitio", modo=1, flujo=0.6, espuma=0.05, tint=AGUA,
                              sombra=False, modelo=S.m_boc.M())
    # lámina vertiente: perfil del barraje (cresta c, talud hasta b) + poza
    c_ = Bb["c"]; bb_ = Bb["b"]
    xs_ = np.r_[-15.5, -1.0, 0.0, c_, c_ + 0.5, bb_, bb_ + 1.5, bb_ + Lp, bb_ + Lp + 6, 29.5]
    zs_ = np.r_[zr, zr, zr, P_ + 0.22, P_ * 0.7, 0.35, 0.9, 1.0, 1.05, 1.08]
    lam = []
    for y0, y1 in ((0.0, Bw),):
        Pl = np.c_[xs_, np.full(len(xs_), (y0 + y1) / 2), zs_]
        lam.append(G.cinta(Pl, y1 - y0))
    O["boc_lamina"] = M.agregar(S.m_boc.prep(G.unir(*lam)), grupo="sitio", modo=1, flujo=3.2, espuma=0.9,
                                tint=(1, 1, 1, 0.97), sombra=False, modelo=S.m_boc.M())

    # desarenador
    O["desarenador"] = []
    for k in ("O3a_desarenador_1-250", "O3b_desarenador_1-250"):
        bbx = np.round(sol[k].bounding_box(), 3)
        def ext_des(c, nn, zt=0.3):
            return (nn[:, 2] > 0.7) & (np.abs(c[:, 2]) < 0.02), PASTO
        q = lambda c, nn: ((nn[:, 2] > 0.7) & (np.abs(c[:, 2]) < 0.02))
        O["desarenador"].append(poner(M, S, sol[k], S.m_des, clasif_caja(bbx, ext_des), q, tuple(bbx), tex, grupo="sitio"))
    dz = S.des
    N, Bn = dz["N"], dz["Bn"]; tw = EC["desarenador"]["t_int"]
    Bt = N * Bn + (N + 1) * tw; Lcd, Ld, Lout = dz["Lcd"], dz["Ld"], dz["Lout"]
    xe, xs = Lcd, Lcd + Ld; xf = xs + Lout
    wl_loc = dz["wl"] - S.m_des.o[2]
    O["des_wl_loc"] = wl_loc
    agua_d = [quad(-6, -b / 2, 0, b / 2, wl_loc), poligono_h([(0, -b / 2), (xe, -Bt / 2), (xe, Bt / 2), (0, b / 2)], wl_loc),
              quad(xe, -Bt / 2, xs, Bt / 2, wl_loc), poligono_h([(xs, -Bt / 2), (xf, -b / 2), (xf, b / 2), (xs, Bt / 2)], wl_loc - 0.02),
              quad(xf, -b / 2, xf + 4, b / 2, wl_loc - 0.03)]
    O["des_agua"] = M.agregar(S.m_des.prep(G.unir(*agua_d)), grupo="sitio", modo=1, flujo=0.18, espuma=0.0, tint=(0.95, 1.0, 1.0, 0.82),
                              sombra=False, modelo=S.m_des.M())
    O["des_geo"] = dict(Bt=Bt, xe=xe, xs=xs, xf=xf, zf=0.3 - EC["desarenador"]["H"], tw=tw)

    # cámara de carga
    K = EC["camara"]; Bc, Lc = K["B"], K["L"]
    bbx = np.round(sol["O4_camara_de_carga_1-250"].bounding_box(), 3)
    def ext_cam(c, nn):
        return (nn[:, 2] > 0.6) & ((np.abs(c[:, 1]) > Bc / 2 + K["t"] + 1.6) | (c[:, 0] > Lc + K["t"] + 0.5)) & (c[:, 2] > -11), PASTO
    q_cam = lambda c, nn: ext_cam(c, nn)[0]
    O["camara"] = poner(M, S, sol["O4_camara_de_carga_1-250"], S.m_cam, clasif_caja(bbx, ext_cam), q_cam, tuple(bbx), tex,
                        grupo="sitio")
    zw_loc = S.cam["zw"] - S.m_cam.o[2]
    zcan = 0.3 - Hc_
    agua_c = [quad(-25, yb_c - b / 2, -20, yb_c + b / 2, zw_loc + 0.1),
              poligono_h([(-20, Bc / 2 - b), (0, -Bc / 2), (0, Bc / 2), (-20, Bc / 2)], zw_loc + 0.05),
              quad(0, -Bc / 2, Lc, Bc / 2, zw_loc)]
    O["cam_agua"] = M.agregar(S.m_cam.prep(G.unir(*agua_c)), grupo="sitio", modo=1, flujo=0.35, espuma=0.0, tint=(0.95, 1, 1, 0.85),
                              sombra=False, modelo=S.m_cam.M())

    # tubería forzada
    D_ = R["D"]
    P = S.tub
    Pt, st = remuestrear(np.vstack([P[0], P[1] + (P[1] - P[0]) / np.linalg.norm(P[1] - P[0]) * 0.0, P[2]]), 1.0)
    O["tub_eje"] = (Pt, st)
    O["tuberia"] = M.agregar(G.tubo(Pt, D_ / 2, ACERO_PINT, 28), grupo="sitio", spec=0.6)
    v = P[1] - P[0]; Lt = np.linalg.norm(v); u = v / Lt
    lat = np.r_[-u[1], u[0], 0]; lat /= np.linalg.norm(lat)
    sil = []
    anc_s = [a["s"] / R["L_tub"] for a in E["anclajes"]]
    for k in range(1, int(Lt / R["sep_sill"])):
        f = k * R["sep_sill"] / Lt
        if min(abs(f - a) for a in anc_s) * Lt < 4:
            continue
        p = P[0] + v * f; zg = S.cota(p[:2])[0]
        sil.append(G.caja(-0.45, -1.25, zg - p[2] - 0.6, 0.45, 1.25, -D_ / 2, CONCRETO))
        sil[-1] = G.transformar(sil[-1], matriz(pos=p, rot_z=math.atan2(u[1], u[0])))
    for a in E["anclajes"]:
        f = a["s"] / R["L_tub"]
        p = P[0] + v * min(f, 1.0) if f < 1 else P[1]
        zg = S.cota(p[:2])[0]
        aa = max(a["a"], 3.0)
        blk = G.caja(-aa / 2, -aa / 2, zg - p[2] - 1.0, aa / 2, aa / 2, aa / 2, CONCRETO)
        sil.append(G.transformar(blk, matriz(pos=p, rot_z=math.atan2(u[1], u[0]))))
    O["silletas"] = M.agregar(G.unir(*sil), grupo="sitio")
    O["anclajes_pos"] = [(a["id"], P[0] + v * min(a["s"] / R["L_tub"], 1.0)) for a in E["anclajes"]]

    # casa de máquinas, techo y puente grúa
    Cc = E["casa"]; Lca, Bca = Cc["L"], Cc["B"]
    Dg, Lg = G4["GDcarc"], G4["GLcarc"]
    xu = [9.0 + Cc["sep_u"] / 2, 9.0 + 3 * Cc["sep_u"] / 2]
    def ext_casa(c, nn):
        dentro = (c[:, 0] > -0.4) & (c[:, 0] < Lca + 0.4) & (c[:, 1] > -0.4) & (c[:, 1] < Bca + 0.4)
        top = (nn[:, 2] > 0.7) & (np.abs(c[:, 2]) < 0.02) & ~dentro
        gen = np.zeros(len(c), bool)
        for x in xu:
            r = np.hypot(c[:, 0] - x, c[:, 1] - Bca / 2)
            gen |= (r < Dg / 2 + 0.05) & (c[:, 2] > 0.75)
        tubo_ = (c[:, 1] < -0.4) & (c[:, 2] > 0.05) & (c[:, 2] < 0.2 + R["D"] + 0.1) & ~top
        piso = (nn[:, 2] > 0.7) & dentro & (np.abs(c[:, 2] - 0.2) < 0.02)
        col = np.tile(np.array([0.88, 0.84, 0.74]), (len(c), 1))
        col[top] = PASTO; col[gen] = VERDE_GEN; col[tubo_] = ACERO_PINT; col[piso] = np.array([0.55, 0.60, 0.58])
        return top | gen | tubo_ | piso, col
    bbx = np.round(sol["O6a_casa_de_maquinas_1-250"].bounding_box(), 3)
    q_casa = lambda c, nn: ((nn[:, 2] > 0.7) & (np.abs(c[:, 2]) < 0.02) &
                            ~((c[:, 0] > -0.4) & (c[:, 0] < Lca + 0.4) & (c[:, 1] > -0.4) & (c[:, 1] < Bca + 0.4)))
    O["casa"] = poner(M, S, sol["O6a_casa_de_maquinas_1-250"], S.m_casa, clasif_caja(bbx, ext_casa), q_casa, tuple(bbx), tex,
                      grupo="sitio")
    techo_col = lambda c, nn: np.tile(np.array([0.66, 0.30, 0.22]), (len(c), 1))
    O["techo"] = M.agregar(S.m_casa.prep(G.transformar(solido_coloreado(sol["O6b_casa_techo_1-250"], techo_col),
                                                         matriz(pos=(0, 0, 14.0)))), grupo="techo", modelo=S.m_casa.M())
    grua_col = lambda c, nn: np.tile(AMARILLO, (len(c), 1))
    O["grua"] = M.agregar(S.m_casa.prep(G.transformar(solido_coloreado(sol["O6c_puente_grua_1-250"], grua_col),
                                                        matriz(pos=(xu[0] + 3.0, 0, 10.5)))), grupo="sitio", modelo=S.m_casa.M())
    O["casa_geo"] = dict(xu=xu, Dg=Dg, Lg=Lg, L=Lca, B=Bca)
    # descarga al río
    Pd = np.vstack([S.desc_ini, S.m_casa.a_mundo([[sum(xu) / 2, Bca + 8, -1.2]])[0], S.desc_fin])
    Pd, _ = remuestrear(Pd, 1.0)
    wl_d = np.linspace(S.desc_ini[2] + 0.9, S.desc_fin[2] + 1.2, len(Pd))
    wl_d = np.maximum(wl_d, S.cota(Pd[:, :2]) + 0.35)
    wl_d = np.minimum.accumulate(wl_d)
    O["descarga"] = M.agregar(G.unir(G.cinta(np.c_[Pd[:, :2], wl_d - 1.0], 6.5, CONCRETO_OSC)), grupo="sitio")
    O["descarga_agua"] = M.agregar(G.cinta(np.c_[Pd[:, :2], wl_d], 5.5), grupo="sitio", modo=1, flujo=1.6, espuma=0.5,
                                   tint=AGUA, sombra=False)

    # subestación
    def col_se(c, nn):
        col = np.tile(np.array([0.70, 0.71, 0.72]), (len(c), 1))
        top = (nn[:, 2] > 0.7) & (np.abs(c[:, 2] - 0.15) < 0.02)
        col[top] = np.array([0.60, 0.58, 0.54])
        trafo = (c[:, 0] > 9.4) & (c[:, 0] < 14.6) & (c[:, 1] > 4.3) & (c[:, 1] < 8.3) & (c[:, 2] > 0.1)
        col[trafo] = np.array([0.42, 0.50, 0.44])
        borde = (np.abs(c[:, 0] + 1.5) < 0.02) | (np.abs(c[:, 0] - 45.5) < 0.02) | (np.abs(c[:, 1] + 1.5) < 0.02) | \
                (np.abs(c[:, 1] - 29.5) < 0.02)
        col[borde] = TIERRA
        return col
    bse = tuple(np.round(sol["O7_subestacion_1-250"].bounding_box(), 3))
    q_se = lambda c, nn: ((nn[:, 2] > 0.7) & (np.abs(c[:, 2]) < 0.02))
    O["subestacion"] = poner(M, S, sol["O7_subestacion_1-250"], S.m_se, col_se, q_se, bse, tex, grupo="sitio")

    # ---- línea de transmisión ----------------------------------------------------------------
    tor = []
    pos_t = []
    salida = S.m_se.a_mundo([[30.0, 6.0, 14.0]])[0]
    for c, tp, xy in S.torres:
        z = S.cota(xy)[0]
        tor.append(torre((xy[0], xy[1], z)))
        pos_t.append((c, np.r_[xy, z]))
    O["torres"] = M.agregar(G.unir(*tor), grupo="lt") if tor else None
    cond = []
    O["lt_puntos"] = []
    cadena = [salida] + [p + np.r_[0, 0, 32.0] for _, p in pos_t]
    for f, dx in ((0, -3.5), (1, 0.0), (2, 3.5)):
        pts = []
        for a, bq in zip(cadena[:-1], cadena[1:]):
            d = bq[:2] - a[:2]; d /= np.linalg.norm(d) + 1e-9; l = np.r_[-d[1], d[0], 0]
            vano = np.linalg.norm(bq[:2] - a[:2])
            Pc = catenaria(a + l * dx, bq + l * dx, vano * 0.025)
            cond.append(G.tubo(Pc, 0.09, (0.22, 0.22, 0.24), 5))
            pts.append(Pc)
        O["lt_puntos"].append(np.vstack(pts))
    O["conductores"] = M.agregar(G.unir(*cond), grupo="lt", sombra=False) if cond else None
    O["pos_torres"] = pos_t
    return O


if __name__ == "__main__":
    import time
    from motor import Motor
    t = time.time()
    M = Motor(1280, 720)
    O = construir(M)
    S = O["S"]
    print("construido", time.time() - t, sum(o.n for o in M.objetos) / 1e6, "M vért")
    vistas = {
        "general": (np.r_[(S.g["bocatoma"] + S.g["casa"]) / 2 + np.r_[-1800, -2600], 1500], np.r_[(S.g["bocatoma"] + S.g["casa"]) / 2, 250]),
        "boc": (S.m_boc.a_mundo([[-35, -40, 30]])[0], S.m_boc.a_mundo([[8, 15, 0]])[0]),
        "des": (S.m_des.a_mundo([[-25, -50, 40]])[0], S.m_des.a_mundo([[30, 0, 0]])[0]),
        "cam": (S.m_cam.a_mundo([[-40, -45, 35]])[0], S.m_cam.a_mundo([[5, 0, -2]])[0]),
        "tub": (S.tub[0] + np.r_[-140, -60, 40], (S.tub[0] + S.tub[1]) / 2),
        "casa": (S.m_casa.a_mundo([[-30, -50, 40]])[0], S.m_casa.a_mundo([[17, 7, 5]])[0]),
    }
    for k, (ojo, obj) in vistas.items():
        t = time.time()
        img = M.render(ojo, obj, t=1.0, sombra_centro=obj, sombra_radio=np.linalg.norm(ojo - obj) * 1.2)
        Image.fromarray(img).save(f"/tmp/v_{k}.jpg", quality=88)
        print(k, time.time() - t)
