"""Escena de detalle del grupo turbina Pelton (eje vertical, 3 inyectores) + generador síncrono.

Geometría del rodete y de los inyectores: STL del expediente (16_MODELOS_3D/stl), escalados a tamaño real.
Medidas: resultados.json (bloque T de la turbina y G4 del generador). Todo en metros, origen en el centro
del rodete, eje z hacia arriba; la escena se coloca lejos del terreno (C_T) para dibujarla sola.
"""
import math
from pathlib import Path

import numpy as np
import trimesh

import datos as D
import geom as G
from motor import matriz

R, T, G4 = D.R, D.T, D.G4
STL = Path(__file__).resolve().parents[3] / "16_MODELOS_3D" / "stl"
C_T = np.array([-2500.0, 3500.0, 0.0])        # lejos del terreno (que ocupa 0..7000 m)

ACERO_ROD = (0.74, 0.71, 0.64)
ACERO = (0.56, 0.59, 0.62)
AZUL_INY = (0.20, 0.36, 0.58)
VERDE_GEN = (0.18, 0.40, 0.33)
COBRE = (0.78, 0.45, 0.22)
CONCRETO = (0.46, 0.46, 0.45)


def _stl(nombre, esc, col, suave=0.6):
    tm = trimesh.load(STL / nombre)
    tm.apply_scale(esc)
    return G.de_trimesh(tm, col, suave=suave)


class Turbina:
    def __init__(self, M):
        self.M = M
        self.Rp = T["D"] / 2                       # radio del círculo de chorros (Pelton)
        self.d0 = T["d0"]
        self.objs = []
        g = "turbina"
        C = C_T
        # rodete
        self.rodete = M.agregar(_stl("rodete_pelton_esc1-12.stl", 12 / 1000, ACERO_ROD), grupo=g, spec=0.9,
                                modelo=matriz(C))
        # eje y generador
        z_gen = 5.4
        eje = G.cilindro((0, 0, 0.25), (0, 0, z_gen + 1.2), T["d_eje"] / 2, ACERO, 24)
        cubo = G.cilindro((0, 0, -0.32), (0, 0, 0.32), 0.36, ACERO, 32)
        Rr = G4["GDg"] / 2 * 0.93; Lr = G4["GLg"]
        rotor = G.cilindro((0, 0, z_gen - Lr / 2), (0, 0, z_gen + Lr / 2), Rr * 0.82, (0.35, 0.36, 0.38), 48)
        polos = []
        npol = int(T["polos"])
        for k in range(npol):
            a = 2 * math.pi * k / npol
            c = np.r_[math.cos(a), math.sin(a)] * Rr * 0.91
            b = G.caja(-0.16, -0.22, z_gen - Lr / 2, 0.16, 0.22, z_gen + Lr / 2, COBRE)
            polos.append(G.transformar(b, matriz((c[0], c[1], 0), rot_z=a)))
        self.giro = M.agregar(G.unir(eje, cubo, rotor, *polos), grupo=g, spec=0.5, modelo=matriz(C))
        # estátor (vidrio para ver el rotor) y bobinas que brillan con la carga
        Re = G4["GDcarc"] / 2
        self.estator = M.agregar(G.cilindro((0, 0, z_gen - G4["GLcarc"] / 2), (0, 0, z_gen + G4["GLcarc"] / 2), Re, VERDE_GEN, 64),
                                 grupo=g, modo=3, tint=(1, 1, 1, 0.28), modelo=matriz(C))
        bob = []
        for k in range(36):
            a = 2 * math.pi * (k + 0.5) / 36
            c = np.r_[math.cos(a), math.sin(a)] * (Rr + 0.28)
            b = G.caja(-0.05, -0.16, z_gen - Lr / 2 - 0.1, 0.05, 0.16, z_gen + Lr / 2 + 0.1, (1.0, 0.55, 0.15))
            bob.append(G.transformar(b, matriz((c[0], c[1], 0), rot_z=a)))
        self.bobinas = M.agregar(G.unir(*bob), grupo=g, modo=2, emis=0.0, modelo=matriz(C))
        self.z_gen = z_gen
        # piso del foso y losa del generador (anillo cuadrado)
        piso = G.caja(-7, -7, -2.6, 7, 7, -2.3, CONCRETO)
        losa = [G.caja(-7, -7, 3.6, 7, -3.2, 3.9, CONCRETO), G.caja(-7, 3.2, 3.6, 7, 7, 3.9, CONCRETO),
                G.caja(-7, -3.2, 3.6, -3.2, 3.2, 3.9, CONCRETO), G.caja(3.2, -3.2, 3.6, 7, 3.2, 3.9, CONCRETO)]
        self.losa = M.agregar(G.unir(*losa), grupo="turbina_losa", modelo=matriz(C))
        self.piso = M.agregar(piso, grupo=g, modelo=matriz(C))
        # inyectores (3, a 120°), chorro tangente al círculo Pelton, sentido antihorario
        tob = _stl("inyector_tobera_esc1-15.stl", 15 / 1000, AZUL_INY)
        agu = _stl("inyector_aguja_esc1-15.stl", 15 / 1000, ACERO)
        self.iny = []
        self.sep = 0.62                                       # boquilla → punto de impacto (m)
        Lt = 158.7 * 15 / 1000
        traseros = []
        for k in range(int(T["z"])):
            th = math.radians(90 + 120 * k)
            P = np.r_[math.cos(th), math.sin(th), 0] * self.Rp
            d = np.r_[-math.sin(th), math.cos(th), 0]
            sal = P - d * self.sep
            ang = math.atan2(d[1], d[0])
            Mi = matriz(C + sal, rot_z=ang)
            o_t = M.agregar(tob, grupo=g, spec=0.4, modelo=Mi)
            o_a = M.agregar(agu, grupo=g, spec=0.8, modelo=Mi)
            # deflector: placa curva que gira sobre un pivote por encima del chorro
            dfl = G.unir(G.caja(0.0, -0.17, -0.02, 0.42, 0.17, 0.03, (0.80, 0.62, 0.18)),
                         G.caja(0.36, -0.17, -0.20, 0.42, 0.17, 0.03, (0.80, 0.62, 0.18)))
            o_d = M.agregar(dfl, grupo=g, spec=0.5, modelo=Mi)
            self.iny.append(dict(P=P, d=d, sal=sal, ang=ang, aguja=o_a, defl=o_d, tob=o_t))
            traseros.append(sal - d * Lt)
        # anillo distribuidor que une los inyectores y la entrada desde la tubería forzada
        Rm = 3.35
        a0 = math.radians(150); arc = np.linspace(a0, a0 + math.radians(300), 60)
        ring = np.c_[np.cos(arc) * Rm, np.sin(arc) * Rm, np.zeros_like(arc)]
        partes = [G.tubo(ring, 0.42, ACERO, 24)]
        for tr in traseros:
            q = tr / np.linalg.norm(tr[:2]) * Rm; q[2] = 0
            partes.append(G.cilindro(tr, q, 0.3, ACERO, 20))
        ent0 = np.r_[math.cos(a0), math.sin(a0), 0] * Rm
        self.entrada = (ent0 + np.r_[-9.0, 0, 0], ent0)
        partes.append(G.cilindro(ent0 + np.r_[-9.0, 0, 0], ent0, R["D"] / 2 * 0.55, (0.20, 0.28, 0.42), 32))
        self.distribuidor = M.agregar(G.unir(*partes), grupo=g, spec=0.5, modelo=matriz(C))
        # chorros y salpicaduras
        self.nube = M.nube(14000, brillo=True, grupo=g)
        self.rng = np.random.default_rng(3)
        self.estado(0.0, 1.0, 0.0, 1.0)

    # ---------------------------------------------------------------------------------------------
    def estado(self, ang_rod, apertura, defl, carga):
        """ang_rod (rad) del rodete; apertura 0..1 de la aguja; defl 0..1 del deflector; carga 0..1 (brillo)."""
        C = C_T
        self.rodete.modelo = matriz(C, rot_z=ang_rod)
        self.giro.modelo = matriz(C, rot_z=ang_rod)
        self.bobinas.emis = 0.15 + 0.9 * carga
        carrera = T["s_max"] * 1.2
        for it in self.iny:
            back = -carrera * (apertura - 1.0)          # aguja: 0 = abierta (retrocede), cierra hacia la boquilla
            it["aguja"].modelo = matriz(C + it["sal"] + it["d"] * (back - carrera), rot_z=it["ang"])
            it["defl"].modelo = matriz(C + it["sal"] + np.r_[0, 0, 0.22 - 0.25 * defl], rot_z=it["ang"], rot_y=-0.9 * defl)
        self._ap, self._defl = apertura, defl

    def chorros(self, t, lento=1.0):
        """Partículas del chorro (velocidad c1 ralentizada) y del agua que sale de las cucharas."""
        rng = self.rng
        pts, cols, tams = [], [], []
        ap, df = self._ap, self._defl
        r0 = self.d0 / 2 * math.sqrt(max(ap, 0.02))
        for it in self.iny:
            n = int(900 * max(ap, 0.05))
            u = (rng.random(n) + t * 2.2 * lento) % 1.0
            L = self.sep + 0.05
            if df > 0.05:
                L = self.sep * (1 - 0.6 * df)
            rr = r0 * np.sqrt(rng.random(n)); ph = rng.random(n) * 2 * math.pi
            lat = np.c_[-it["d"][1], it["d"][0], 0]
            p = it["sal"] + np.outer(u * L, it["d"]) + lat * (rr * np.cos(ph))[:, None] + np.c_[0, 0, 1] * (rr * np.sin(ph))[:, None]
            pts.append(p); cols.append(np.tile([0.55, 0.70, 0.85, 0.55], (n, 1))); tams.append(np.full(n, 0.035))
            # agua desviada: hacia abajo en abanico (cucharas) o hacia el foso (deflector)
            m = int(1300 * max(ap, 0.05))
            v = rng.random(m); ts = (v + t * 1.6 * lento) % 1.0
            if df > 0.05:
                o = it["sal"] + it["d"] * L
                dirs = np.tile([it["d"][0] * 0.6, it["d"][1] * 0.6, -0.9], (m, 1)) + rng.normal(0, 0.13, (m, 3))
            else:
                o = it["P"]
                rad = it["P"] / np.linalg.norm(it["P"])
                lado = np.where(rng.random(m) < 0.5, -1, 1)
                dirs = np.tile([rad[0] * 0.35 - it["d"][0] * 0.45, rad[1] * 0.35 - it["d"][1] * 0.45, 0.0], (m, 1)) \
                    + np.c_[0, 0, 1] * (lado * 0.55)[:, None] + rng.normal(0, 0.12, (m, 3))
            q = o + dirs * (ts * 2.2)[:, None] + np.c_[0, 0, -1] * (4.0 * ts ** 2)[:, None]
            pts.append(q); a = (1 - ts) * 0.7
            cols.append(np.c_[np.full(m, 0.50), np.full(m, 0.62), np.full(m, 0.75), a * 0.6]); tams.append(0.025 + 0.04 * ts)
        P = np.vstack(pts) + C_T
        self.nube.poner(P.astype(np.float32), np.vstack(cols).astype(np.float32), np.concatenate(tams).astype(np.float32))

    def ver(self, *p):
        return C_T + np.asarray(p, float)


if __name__ == "__main__":
    from PIL import Image
    from motor import Motor
    M = Motor(1280, 720)
    tb = Turbina(M)
    M.zenit = np.array([0.10, 0.12, 0.15]); M.niebla = np.array([0.20, 0.22, 0.25])
    ims = []
    for k, (ojo, obj, ap, df) in enumerate([((7, -8, 6), (0, 0, 1.5), 1, 0), ((3.5, -3.5, 2.2), (0, 0, 0), 1, 0),
                                            ((0, 0, 12), (0, 0.01, 0), 1, 0), ((2.5, 1.5, 1.5), (0, 1, 0), 0.4, 1)]):
        tb.estado(0.3, ap, df, ap); tb.chorros(0.4)
        ims.append(M.render(tb.ver(*ojo), tb.ver(*obj), t=1, grupos=["turbina"], sombra_centro=tb.ver(0, 0, 0), sombra_radio=12,
                            cerca=0.1, lejos=200))
    a = np.vstack([np.hstack(ims[:2]), np.hstack(ims[2:])])
    Image.fromarray(a).resize((1280, 720)).save("/tmp/v_turbina.jpg", quality=85)
