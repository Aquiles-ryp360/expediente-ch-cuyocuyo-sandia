"""Escena 3D de la animación: terreno real con las obras de la PCH Inambari–Limbani en su sitio.

Disposición (coordenadas locales de datos.py, z = cota − 1000):
  * río: talweg trazado sobre el modelo de elevación (D8) que pasa por la bocatoma;
  * canal: eje del GIS (rio_eje.geojson), nivel de agua lineal de Z_cap − 0.15 a Z_cc;
  * obras: los mismos sólidos de la maqueta (calc/maqueta_3d.py), colocados en su punto del GIS
    y orientados según el canal, el río y la tubería;
  * tubería forzada: recta de la cámara de carga a la casa de máquinas, con silletas cada sep_sill
    y los 4 anclajes del Vol. 05;
  * subestación: ubicación referencial entre la casa de máquinas y la torre E-001 (no tiene coordenadas
    en el expediente);
  * el modelo de 30 m no ve las obras ni coincide al metro con las cotas de diseño, así que el terreno
    se ajusta con campos suaves (banqueta del canal, plataformas y cauce) — se declara en el LEEME.
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import datos as D
import geom as G

R, E, EC = D.R, D.E, D.EC
Z0 = D.Z0


# ---------------------------------------------------------------------------------------------
# utilidades geométricas
def remuestrear(P, paso):
    P = np.asarray(P, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    n = max(2, int(s[-1] / paso) + 1)
    si = np.linspace(0, s[-1], n)
    return np.stack([np.interp(si, s, P[:, k]) for k in range(P.shape[1])], 1), si


def suavizar_linea(P, sigma):
    Q = P.copy()
    for k in range(P.shape[1]):
        Q[:, k] = gaussian_filter(P[:, k], sigma, mode="nearest")
    Q[0], Q[-1] = P[0], P[-1]
    return Q


def muestrear(Z, xy, x0=0.0, y0=0.0, paso=None):
    """Cota del terreno (malla Z, fila 0 = sur) en puntos locales xy (bilineal)."""
    xy = np.atleast_2d(xy); paso = paso or D.PASO
    return map_coordinates(Z, [(xy[:, 1] - y0) / paso, (xy[:, 0] - x0) / paso], order=1, mode="nearest")


def rot2(a):
    return np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])


class Marco:
    """Marco local de una obra: origen (x, y, z mundo), eje x local con ángulo 'ang', espejo opcional en y."""

    def __init__(self, o, ang, espejo=False):
        self.o, self.ang, self.esp = np.asarray(o, float), ang, espejo

    def M(self):
        """Matriz de giro y traslado (el espejo se aplica a la malla con prep())."""
        return D_matriz(self.o, self.ang).astype(np.float32)

    def prep(self, arr):
        if not self.esp:
            return arr
        return G.transformar(arr, np.diag([1.0, -1.0, 1.0, 1.0]))

    def M_esp(self):
        S = np.diag([1, -1 if self.esp else 1, 1, 1]).astype(np.float32)
        return (D_matriz(self.o, self.ang) @ S).astype(np.float32)

    def a_mundo(self, p):
        p = np.atleast_2d(np.asarray(p, float)).copy()
        if self.esp:
            p[:, 1] *= -1
        q = p[:, :2] @ rot2(self.ang).T + self.o[:2]
        z = p[:, 2] + self.o[2] if p.shape[1] > 2 else None
        return np.c_[q, z] if z is not None else q


def D_matriz(o, ang):
    from motor import matriz
    return matriz(pos=o, rot_z=ang)


# ---------------------------------------------------------------------------------------------
# sólidos de la maqueta en metros (se intercepta la conversión a mm y el guardado del STL)
def solidos_maqueta():
    import maqueta_3d as mq

    class _P:
        def __init__(self, m):
            self.m = m

        def translate(self, *a, **k):
            return self

    cap = {}
    mq.a_mm = lambda man, k: _P(man)
    mq.grabar_abajo = lambda s, *a, **k: s
    mq.guardar = lambda man, ruta, *a, **k: cap.__setitem__(Path(ruta).stem, man.m if isinstance(man, _P) else man)
    mq.bocatoma(); mq.desarenador(); mq.camara_carga(); mq.casa_maquinas(); mq.subestacion()
    return cap


CONCRETO = np.array([0.74, 0.73, 0.70]); CONCRETO_OSC = np.array([0.58, 0.57, 0.55])
PASTO = np.array([0.33, 0.44, 0.22]); TIERRA = np.array([0.52, 0.40, 0.27]); GRAVA = np.array([0.62, 0.59, 0.53])
ACERO = np.array([0.36, 0.43, 0.50]); ACERO_PINT = np.array([0.18, 0.35, 0.52])


def _hash(c):
    v = np.sin(c[:, 0] * 12.9898 + c[:, 1] * 78.233 + c[:, 2] * 37.719) * 43758.5453
    return v - np.floor(v)


def solido_coloreado(man, clasif, quitar=None):
    """Malla plana (un color por triángulo) de un sólido manifold; clasif(centros, normales) → colores (n, 3)."""
    mg = man.to_mesh()
    V = np.asarray(mg.vert_properties)[:, :3].astype(float)
    F = np.asarray(mg.tri_verts).astype(int)
    P = V[F]                                      # (n, 3, 3)
    nrm = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
    c = P.mean(1)
    col = clasif(c, nrm)
    col = col * (0.94 + 0.12 * _hash(c))[:, None]
    if quitar is not None:
        keep = ~quitar(c, nrm)
        P, nrm, col, c = P[keep], nrm[keep], col[keep], c[keep]
    n = len(P)
    out = np.zeros((n * 3, 11), np.float32)
    out[:, :3] = P.reshape(-1, 3)
    out[:, 3:6] = np.repeat(nrm, 3, 0)
    out[:, 6:8] = P.reshape(-1, 3)[:, :2] * 0.25
    out[:, 8:11] = np.repeat(col, 3, 0)
    return out


def clasif_caja(bb, extra=None, suelo_z=None, tol=0.02):
    """Clasificador genérico: caras del borde de la maqueta → corte de suelo; caras de arriba fuera de la obra → pasto."""
    x0, y0, z0, x1, y1, z1 = bb

    def f(c, n):
        col = np.tile(CONCRETO, (len(c), 1))
        borde = (np.abs(c[:, 0] - x0) < tol) | (np.abs(c[:, 0] - x1) < tol) | (np.abs(c[:, 1] - y0) < tol) | \
                (np.abs(c[:, 1] - y1) < tol) | (np.abs(c[:, 2] - z0) < tol)
        estr = (np.sin(c[:, 2] * 2.3) * 0.5 + 0.5)[:, None]
        col[borde] = (TIERRA * (0.8 + 0.25 * estr) + 0.0)[borde]
        if extra is not None:
            m, cc = extra(c, n)
            col[m & ~borde] = cc[m & ~borde] if np.ndim(cc) == 2 else cc
        return col
    return f


# ---------------------------------------------------------------------------------------------
class Sitio:
    """Disposición de todas las obras en el terreno y terreno ajustado."""

    def __init__(self):
        self.g = D.gis()
        self.Z_dem = D.terreno().astype(float)
        self.sol = solidos_maqueta()
        self._rio()
        self._disposicion()
        self._terreno()

    # ---- obras ------------------------------------------------------------------------------
    def _disposicion(self):
        g = self.g
        # canal: eje del GIS remuestreado cada 2 m y suavizado
        C, s = remuestrear(g["canal"], 2.0)
        C = suavizar_linea(C, 4)
        C, s = remuestrear(C, 2.0)
        self.canal_xy, self.canal_s = C, s
        Lc = s[-1]
        self.wl_canal = (R["Z_cap"] - 0.15 - Z0) + (R["Z_cc"] - R["Z_cap"] + 0.15) * s / Lc
        tang = lambda P, i: (P[min(i + 3, len(P) - 1)] - P[max(i - 3, 0)]) / np.linalg.norm(P[min(i + 3, len(P) - 1)] - P[max(i - 3, 0)])

        # desarenador: centrado en su punto del GIS, alineado con el canal
        N, Bn, Ld, Lcd, Lout = int(R["N_nave"]), R["B_d_nave"], R["L_d"], R["L_cd"], R["Lt_out"]
        Ltot = Lcd + Ld + Lout
        i_d = int(np.argmin(np.linalg.norm(C - g["desarenador"], axis=1)))
        i_d = max(i_d, int(np.searchsorted(s, 90.0 + Ltot / 2)))       # que no se monte sobre la bocatoma
        td = tang(C, i_d)
        wl_d = self.wl_canal[i_d]
        # que el desarenador no se meta al cauce: se aleja del río lo necesario (≥ 22 m del borde)
        from scipy.spatial import cKDTree as _KD
        trio = _KD(self.rio_xy)
        nd = np.r_[-td[1], td[0]]
        Btd = N * Bn + (N + 1) * EC["desarenador"]["t_int"]
        def libre(c):
            q = np.array([c + nd * (Btd / 2 + 3), c - nd * (Btd / 2 + 3), c + td * Ltot / 2 + nd * Btd / 2,
                          c + td * Ltot / 2 - nd * Btd / 2, c - td * Ltot / 2 + nd * Btd / 2, c - td * Ltot / 2 - nd * Btd / 2])
            return trio.query(q)[0].min()
        cen = C[i_d].copy()
        lado = 1 if trio.query(cen + nd * 10)[0] > trio.query(cen - nd * 10)[0] else -1
        while libre(cen) < 22.0:
            cen = cen + nd * lado * 1.0
        self.des_desplazo = float(np.linalg.norm(cen - C[i_d]))
        zt_d = wl_d + (R["H_canal"] - R["yc"])           # corona del muro = nivel + borde libre del canal
        o = np.r_[cen - td * Ltot / 2, zt_d - 0.3]
        self.m_des = Marco(o, math.atan2(td[1], td[0]))
        self.des = dict(i=i_d, s0=s[i_d] - Ltot / 2 - 6, s1=s[i_d] + Ltot / 2 + 4, wl=wl_d, zt=zt_d, L=Ltot, N=N, Bn=Bn,
                        Ld=Ld, Lcd=Lcd, Lout=Lout)

        # casa de máquinas: el punto del GIS está casi en el cauce; se aleja del río para que el edificio
        # (15 m de ancho) y su canal de descarga queden en la margen
        trio = _KD(self.rio_xy)
        dc, jc = trio.query(g["casa"])
        n_aw = g["casa"] - self.rio_xy[jc]
        n_aw = n_aw / (np.linalg.norm(n_aw) + 1e-9) if dc > 1 else np.r_[-(self.rio_xy[jc + 1] - self.rio_xy[jc - 1])[1],
                                                                           (self.rio_xy[jc + 1] - self.rio_xy[jc - 1])[0]]
        n_aw = n_aw / np.linalg.norm(n_aw)
        self.casa_xy = self.rio_xy[jc] + n_aw * 30.0
        # tubería: de la cámara de carga hacia la casa de máquinas
        dirp = self.casa_xy - g["camara"]; Lp = np.linalg.norm(dirp); dirp /= Lp
        ang_p = math.atan2(dirp[1], dirp[0])
        K = EC["camara"]; Bc, Lcam, Hc, tc = K["B"], K["L"], K["H"], K["t"]
        y_c = K["y"]
        zf_loc = 0.3 - Hc; zw_loc = zf_loc + y_c
        oz = (R["Z_cc"] - Z0) - zw_loc
        # el aliviadero (lado +y local) hacia el río: elegimos espejo para que quede del lado de la casa/río
        o_cam = np.r_[g["camara"] - dirp * Lcam, oz]
        self.m_cam = Marco(o_cam, ang_p)
        self.cam = dict(zf=zf_loc + oz, zw=R["Z_cc"] - Z0, zt=0.3 + oz, B=Bc, L=Lcam)
        D_ = R["D"]
        zp0_loc = zf_loc + 0.3 + D_ / 2
        p_ini = self.m_cam.a_mundo([[Lcam - 0.3, 0, zp0_loc]])[0]

        # casa de máquinas: eje x local = dirección de la tubería; el colector entra por y = −4 (local)
        Cc = E["casa"]
        zp_c = 0.2 + D_ / 2
        oz_c = (R["Z_cm"] - Z0) - zp_c
        # punto del colector (local xa = −7, y = −4) cerca del punto GIS de la casa
        rio_xy = self.rio_xy
        # lado del río respecto a la tubería: el edificio (y local > 0) hacia el río
        j = jc
        lado = np.cross(np.r_[dirp, 0], np.r_[-n_aw, 0])[2]
        esp = lado < 0
        self.esp_casa = esp
        # el origen local (0, 0) es la esquina aguas arriba del lado de la ladera; el edificio queda hacia el río
        o_casa = np.r_[self.casa_xy, oz_c]
        tmp = Marco(o_casa, ang_p, esp)
        cen_loc = tmp.a_mundo([[Cc["L"] / 2, Cc["B"] / 2]])[0]
        o_casa[:2] += self.casa_xy - cen_loc
        o_casa[:2] -= n_aw * 4.0
        self.m_casa = Marco(o_casa, ang_p, esp)
        p_col = self.m_casa.a_mundo([[-7.0, -4.0, zp_c]])[0]
        p_codo = p_col - np.r_[dirp, 0] * 6.0
        # tubería: tramo inclinado recto hasta el codo inferior y tramo horizontal al colector
        self.tub = np.array([p_ini, p_codo, p_col])
        self.casa = dict(L=Cc["L"], B=Cc["B"], sep=Cc["sep_u"], z0=oz_c, zp=R["Z_cm"] - Z0)
        xs = [9.0 + Cc["sep_u"] / 2, 9.0 + 3 * Cc["sep_u"] / 2]
        self.unidades = [self.m_casa.a_mundo([[x, Cc["B"] / 2, 0.0]])[0] for x in xs]

        # descarga al río: canal de salida (local y > B) hasta el talweg
        self.desc_ini = self.m_casa.a_mundo([[(xs[0] + xs[1]) / 2, Cc["B"] + 0.3, -1.2]])[0]
        self.desc_fin = np.r_[self.rio_xy[j] + n_aw * 8.0, R["NAME_desc"] - Z0 - 1.2]

        # subestación (referencial): al otro lado del eje de la tubería, hacia la torre E-001
        e1 = [t for t in g["torres"] if t[0] == "E-001"][0][2]
        u = np.r_[dirp]; v = np.r_[-dirp[1], dirp[0]] * (-1 if esp else 1)
        # subestación: primera posición libre (≥ 30 m del eje del río, fuera de la casa y de la tubería)
        cand = []
        for ox in np.arange(-90, 80, 4.0):
            for oy in np.r_[np.arange(-80.0, -30.0, 4.0), np.arange(20.0, 70.0, 4.0)]:
                esq = np.array([[ox, oy], [ox + 44, oy], [ox, oy + 28], [ox + 44, oy + 28], [ox + 22, oy + 14]])
                w = self.m_casa.a_mundo(esq)
                dmin = trio.query(w)[0].min()
                pen = (ox < 0) and (oy < -4 < oy + 28 + 6)
                if dmin >= 32 and not pen:
                    zz = muestrear(self.Z_dem, w) - Z0
                    cand.append((np.abs(zz - oz_c).mean() + 0.05 * (abs(ox - 10) + abs(oy)), ox, oy))
        _, ox, oy = min(cand)
        self.m_se = Marco(np.r_[self.m_casa.a_mundo([[ox, oy]])[0], oz_c], ang_p, esp)
        self.e1 = e1

        # bocatoma: eje del barraje sobre el río; captación (y local > B) del lado del canal
        P = rio_xy
        i_b = int(np.argmin(np.linalg.norm(P - g["bocatoma"], axis=1)))
        tr = P[min(i_b + 2, len(P) - 1)] - P[max(i_b - 2, 0)]; tr /= np.linalg.norm(tr)
        izq = np.r_[-tr[1], tr[0]]
        hacia_canal = C[40] - g["bocatoma"]
        esp_b = np.dot(izq, hacia_canal) < 0
        Bw = R["B_rio"]
        zl_b = R["Z_cap"] - R["P_barr"] - Z0          # lecho del río en la bocatoma
        o_b = np.r_[g["bocatoma"] - (izq * (-1 if esp_b else 1)) * Bw / 2, zl_b]
        self.m_boc = Marco(o_b, math.atan2(tr[1], tr[0]), esp_b)
        self.boc = dict(zl=zl_b, Bw=Bw, P=R["P_barr"], t_rio=tr)
        # el eje del río pasa por el centro del barraje (corrección local suave del talweg)
        cb = self.m_boc.a_mundo([[0.0, Bw / 2]])[0]
        jb = int(np.argmin(np.linalg.norm(self.rio_xy - cb, axis=1)))
        # en el tramo de la obra el río sigue recto el eje del barraje; fuera, se une suavemente
        ds = self.rio_s - self.rio_s[jb]
        dd = np.clip(np.abs(ds - 5.0) - 50.0, 0, None)
        w = np.exp(-(dd / 70.0) ** 2)
        recto = cb + np.outer(ds, tr)
        self.rio_xy = self.rio_xy * (1 - w[:, None]) + recto * w[:, None]

        # torres de la LT dentro de la zona
        self.torres = [(c, t, xy) for c, t, xy in self.g["torres"] if 30 < xy[0] < D.L - 30 and 30 < xy[1] < D.L - 30]

    # ---- río ----------------------------------------------------------------------------------
    def _rio(self):
        """Talweg completo dentro de la zona: D8 sobre el terreno a 30 m que pasa por la bocatoma."""
        import maqueta_3d as mq
        f = D.CACHE / "rio_talweg.npz"
        if f.exists():
            T = np.load(f)["T"]
        else:
            Zc = self.Z_dem[::3, ::3]
            acc, dirn = mq.drenaje(Zc, 30.0)
            vec = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
            ny, nx = Zc.shape
            b = self.g["bocatoma"] / 30.0
            # celda de mayor acumulación cerca de la bocatoma
            i0, j0 = int(round(b[1])), int(round(b[0]))
            win = acc[i0 - 3:i0 + 4, j0 - 3:j0 + 4]
            a, c = np.unravel_index(np.argmax(win), win.shape); i0, j0 = i0 - 3 + a, j0 - 3 + c
            abajo = [(i0, j0)]
            while True:
                i, j = abajo[-1]; k = dirn[i, j]
                if k < 0:
                    break
                i, j = i + vec[k][0], j + vec[k][1]
                if not (0 <= i < ny and 0 <= j < nx):
                    break
                abajo.append((i, j))
            arriba = [(i0, j0)]
            while True:
                i, j = arriba[-1]; best = None
                for k, (di, dj) in enumerate(vec):
                    a, c = i - di, j - dj
                    if 0 <= a < ny and 0 <= c < nx and dirn[a, c] == k:
                        if best is None or acc[a, c] > acc[best]:
                            best = (a, c)
                if best is None or acc[best] < 50:
                    break
                arriba.append(best)
            celdas = arriba[::-1] + abajo[1:]
            T = np.array([(j * 30.0, i * 30.0) for i, j in celdas])
            np.savez(f, T=T)
        T, s = remuestrear(T, 10.0)
        T = suavizar_linea(T, 2.5)
        # sustituye el tramo trazado en el GIS (bocatoma → casa) por el eje del GIS, más fino
        Pg, _ = remuestrear(self.g["rio"], 10.0)
        ia = int(np.argmin(np.linalg.norm(T - Pg[0], axis=1))); ib = int(np.argmin(np.linalg.norm(T - Pg[-1], axis=1)))
        T = np.vstack([T[:ia], Pg, T[ib + 1:]])
        T, s = remuestrear(T, 8.0)
        zr = muestrear(self.Z_dem, T)
        zr = gaussian_filter(zr, 6, mode="nearest")
        zr = np.minimum.accumulate(zr)                   # el lecho solo baja
        # anclajes de diseño: lecho en la bocatoma y en la descarga
        sb = s[int(np.argmin(np.linalg.norm(T - self.g["bocatoma"], axis=1)))]
        sd = s[int(np.argmin(np.linalg.norm(T - self.g["casa"], axis=1)))]
        zb_d = R["Z_cap"] - R["P_barr"]; zd_d = R["Z_lecho"]
        db = zb_d - np.interp(sb, s, zr); dd = zd_d - np.interp(sd, s, zr)
        corr = np.interp(s, [s[0], sb - 1500, sb, sd, sd + 1500, s[-1]], [0, 0, db, dd, 0, 0])
        lecho = zr + corr - Z0
        # remanso aguas arriba del barraje: el lecho sube poco a poco hasta empalmar con el natural
        up = s <= sb
        lecho[up] = np.minimum(lecho[up], zb_d - Z0 + (sb - s[up]) * 0.03)
        lecho = np.minimum.accumulate(lecho)
        ag = lecho + 1.1
        # remanso aguas arriba del barraje
        ag = np.where((s > sb - 250) & (s <= sb), np.maximum(ag, R["Z_cap"] - Z0 + 0.28), ag)
        self.rio_xy, self.rio_s, self.rio_lecho, self.rio_ag, self.rio_sb = T, s, lecho, ag, sb
        # ancho: 25 m en la zona de obras, 22–32 m fuera
        self.rio_ancho = np.clip(24 + 6 * np.sin(s / 310.0) + 3 * np.sin(s / 97.0), 20, 34)
        self.rio_ancho[np.abs(s - sb) < 60] = R["B_rio"]

    # ---- terreno ajustado ---------------------------------------------------------------------
    def _terreno(self):
        """Terreno ajustado a las obras: malla gruesa de 10 m en toda la zona y un parche fino de 2 m
        en la bocatoma (las márgenes y el cauce de 25 m no caben en la malla de 10 m)."""
        f = D.CACHE / "terreno_ajustado.npz"
        cb = self.m_boc.a_mundo([[7.0, R["B_rio"] / 2]])[0][:2]
        hb = 110.0
        self.parche = dict(x0=float(np.floor((cb[0] - hb) / 2) * 2), y0=float(np.floor((cb[1] - hb) / 2) * 2), paso=2.0, n=int(2 * hb / 2) + 1)
        if f.exists():
            d = np.load(f)
            self.Z, self.mask_cauce, self.mask_corte = d["Z"], d["cauce"], d["corte"]
            self.parche.update(Z=d["Zp"], cauce=d["cauce_p"], corte=d["corte_p"])
            return
        self.Z, self.mask_cauce, self.mask_corte = self._ajustar(self.Z_dem.copy(), 0.0, 0.0, D.PASO)
        pc = self.parche
        X = pc["x0"] + np.arange(pc["n"]) * pc["paso"]; Y = pc["y0"] + np.arange(pc["n"]) * pc["paso"]
        XX, YY = np.meshgrid(X, Y)
        Zp0 = map_coordinates(self.Z_dem, [YY / D.PASO, XX / D.PASO], order=3, mode="nearest")
        pc["Z"], pc["cauce"], pc["corte"] = self._ajustar(Zp0, pc["x0"], pc["y0"], pc["paso"])
        np.savez_compressed(f, Z=self.Z, cauce=self.mask_cauce, corte=self.mask_corte,
                            Zp=pc["Z"], cauce_p=pc["cauce"], corte_p=pc["corte"])

    def _ajustar(self, Z, gx0, gy0, paso):
        ny, nx = Z.shape
        XX, YY = np.meshgrid(gx0 + np.arange(nx) * paso, gy0 + np.arange(ny) * paso)
        pts = np.c_[XX.ravel(), YY.ravel()]
        Z = Z.copy()
        corte = np.zeros_like(Z)
        mz = lambda Zg, xy: muestrear(Zg, xy, gx0, gy0, paso)
        sel_pts = None

        def campo(linea_xy, z_obj, plano, decae):
            """Ajusta Z hacia z_obj(linea) — plano: semiancho exacto; decae: distancia de transición."""
            nonlocal Z, corte
            tree = cKDTree(linea_xy)
            d, i = tree.query(pts, distance_upper_bound=plano + decae * 3)
            ok = np.isfinite(d)
            if not ok.any():
                return
            dz_lin = z_obj - mz(Z, linea_xy)
            dz_lin = gaussian_filter(dz_lin, 8, mode="nearest")
            w_lejos = np.zeros(len(pts)); w_cerca = np.zeros(len(pts))
            dd = d[ok]
            w_lejos[ok] = np.exp(-np.maximum(dd - plano, 0) ** 2 / (2 * decae ** 2))
            t = np.clip((dd - plano) / (decae * 0.35), 0, 1)
            w_cerca[ok] = 1 - t * t * (3 - 2 * t)
            idx = np.minimum(i, len(linea_xy) - 1)
            Zf = Z.ravel().copy()
            Zf[ok] += w_lejos[ok] * dz_lin[idx[ok]] * (1 - corte.ravel()[ok])   # no deshace plataformas ya hechas
            Zf[ok] = Zf[ok] * (1 - w_cerca[ok]) + z_obj[idx[ok]] * w_cerca[ok]
            Z = Zf.reshape(Z.shape)
            cf = corte.ravel(); cf[ok] = np.maximum(cf[ok], w_cerca[ok]); corte = cf.reshape(Z.shape)

        # banqueta del canal: plataforma en la corona de los muros
        zban = self.wl_canal - 0.3 + Z0                 # bajo la lámina de agua: los muros quedan ~0.8 m a la vista
        campo(self.canal_xy, zban, 9.0, 45.0)
        # banqueta de la tubería (desde aguas abajo del anclaje A1)
        Kc = EC["camara"]
        a0 = self.m_cam.a_mundo([[Kc["L"] + Kc["t"] + 4.0, 0.0]])[0]
        v = self.tub[1, :2] - self.tub[0, :2]; Lh = np.linalg.norm(v)
        f0 = np.dot(a0 - self.tub[0, :2], v) / Lh ** 2
        Pq = np.vstack([self.tub[0, :2] + v * f0, self.tub[1, :2], self.tub[2, :2]])
        zq = np.r_[self.tub[0, 2] + (self.tub[1, 2] - self.tub[0, 2]) * f0, self.tub[1, 2], self.tub[2, 2]]
        P, sP = remuestrear(np.c_[Pq, zq], 2.0)
        campo(P[:, :2], P[:, 2] - R["D"] / 2 - 1.2 + Z0, 7.0, 30.0)
        # plataformas de las obras (polígonos locales → puntos densos)
        def plataforma(m, x0, x1, y0, y1, z, plano=6.0, decae=30.0, paso_p=2.0):
            xs = np.arange(x0, x1 + 0.01, paso_p); ys = np.arange(y0, y1 + 0.01, paso_p)
            XXl, YYl = np.meshgrid(xs, ys)
            q = m.a_mundo(np.c_[XXl.ravel(), YYl.ravel(), np.zeros(XXl.size)])[:, :2]
            campo(q, np.full(len(q), z + Z0), plano, decae)

        dz = self.des
        bbd = (-6.0, dz["L"] + 4.0)
        Btd = dz["N"] * dz["Bn"] + (dz["N"] + 1) * EC["desarenador"]["t_int"]
        plataforma(self.m_des, bbd[0], bbd[1], -Btd / 2 - 4, Btd / 2 + 4, dz["zt"] - 0.3)
        cm = self.cam
        plataforma(self.m_cam, -25, cm["L"] + Kc["t"], -cm["B"] / 2 - Kc["t"] - 2.5, cm["B"] / 2 + Kc["t"] + 4.3, cm["zt"] - 0.3)
        cs = self.casa
        plataforma(self.m_casa, -7, cs["L"] + 6, -7, cs["B"] + 2, cs["z0"])
        plataforma(self.m_se, -1.5, 45.5, -1.5, 29.5, self.m_se.o[2])
        # márgenes de la bocatoma a la cota de coronación de los muros
        tb, Bw, Hm = E["muro"]["t_base"], R["B_rio"], E["muro"]["H"]
        zb_ = self.m_boc.o[2] + Hm
        plataforma(self.m_boc, -16, 30, -tb - 8, -tb, zb_, plano=2.0, decae=18.0, paso_p=1.0)
        plataforma(self.m_boc, -16, 30, Bw + tb, Bw + tb + 11, zb_, plano=2.0, decae=18.0, paso_p=1.0)
        xs = np.arange(-16, 30.1, 1.0)
        mrg = [self.m_boc.a_mundo(np.c_[a.ravel(), b_.ravel()]) for a, b_ in
               (np.meshgrid(xs, np.arange(-tb - 8, -tb + 0.1, 1.0)), np.meshgrid(xs, np.arange(Bw + tb, Bw + tb + 11.1, 1.0)))]
        boc_margen = cKDTree(np.vstack(mrg))
        # cauce del río: lecho y márgenes 1:1 (al final, manda sobre todo lo demás)
        tree = cKDTree(self.rio_xy)
        d, i = tree.query(pts, distance_upper_bound=120)
        ok = np.isfinite(d); i = np.minimum(i, len(self.rio_xy) - 1)
        Zf = Z.ravel().copy()
        lecho = self.rio_lecho[i] + Z0; anch = self.rio_ancho[i] / 2
        dl = np.where(np.isfinite(d), d, 1e3)
        z_lim = np.where(dl <= anch, lecho - 0.4, lecho + 1.6 + (dl - anch) * 0.9 + np.maximum(dl - anch - 30.0, 0) ** 2 * 0.03)   # sin escalón al borde
        dm, _ = boc_margen.query(pts, distance_upper_bound=1.5)
        ok &= ~np.isfinite(dm)                              # las márgenes de la bocatoma no se excavan
        Zf[ok] = np.minimum(Zf[ok], z_lim[ok])
        Z = Zf.reshape(Z.shape)
        cauce = np.zeros(len(pts)); cauce[ok] = np.clip(1.4 - (d[ok] - anch[ok]) / 10.0, 0, 1)
        cauce = cauce.reshape(Z.shape)
        return Z.astype(np.float32), cauce.astype(np.float32), corte.astype(np.float32)

    def cota(self, xy):
        xy = np.atleast_2d(np.asarray(xy, float))[:, :2]
        z = muestrear(self.Z, xy)
        pc = getattr(self, "parche", None)
        if pc is not None and "Z" in pc:
            L = (pc["n"] - 1) * pc["paso"]
            dentro = (xy[:, 0] > pc["x0"]) & (xy[:, 0] < pc["x0"] + L) & (xy[:, 1] > pc["y0"]) & (xy[:, 1] < pc["y0"] + L)
            if dentro.any():
                z[dentro] = muestrear(pc["Z"], xy[dentro], pc["x0"], pc["y0"], pc["paso"])
        return z - Z0


if __name__ == "__main__":
    import time
    t = time.time(); S = Sitio(); print("sitio", time.time() - t)
    print("canal", S.canal_s[-1], "río", S.rio_s[-1], "tub", S.tub.round(1))
    print("casa espejo", S.esp_casa, "boc", S.m_boc.o.round(1), S.m_boc.esp)
    for k, v in S.sol.items():
        print(k, np.round(v.bounding_box(), 1))
