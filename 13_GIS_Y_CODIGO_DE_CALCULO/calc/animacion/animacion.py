"""Animación técnica de la PCH Inambari–Limbani: recorrido completo del agua, en capítulos.

Uso:
    python animacion.py                      # todo, 1920×1080 a 24 cps → 17_ANIMACIONES/
    python animacion.py --prev               # vista previa rápida (960×540, 1 de cada 4 cuadros)
    python animacion.py --caps 3 4           # solo esos capítulos
    python animacion.py --fotos              # una imagen fija por capítulo

Cada capítulo se graba en su propio MP4 (se puede reanudar) y al final se unen en uno solo con el .srt.
Todas las cifras salen de resultados.json (datos.py); nada se escribe a mano.
"""
import argparse
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
import datos as D  # noqa: E402
import hud as Hh  # noqa: E402
import obras  # noqa: E402
import turbina as TB  # noqa: E402
from escena import remuestrear  # noqa: E402
from motor import Motor  # noqa: E402

R, E, EC, T, G4 = D.R, D.E, D.EC, D.T, D.G4
Z0 = D.Z0
FPS = 24
SALIDA = Path(__file__).resolve().parents[3] / "17_ANIMACIONES"
W_SED = 0.0216          # m/s, caída de la partícula de 0.20 mm (cfd_desarenador.py, Arkhangelski)
D_MM = 0.20


def f1(x):
    return f"{x:,.1f}".replace(",", " ")


def f2(x):
    return f"{x:,.2f}".replace(",", " ")


def f0(x):
    return f"{x:,.0f}".replace(",", " ")


def suave(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def ventana(t, t0, t1, f=0.5):
    """Opacidad de un rótulo visible entre t0 y t1 con entrada y salida suaves."""
    return float(np.clip((t - t0) / f, 0, 1) * np.clip((t1 - t) / f, 0, 1))


def mezcla(a, b, u):
    return np.asarray(a, float) * (1 - u) + np.asarray(b, float) * u


class Escena:
    def __init__(self, W, H):
        self.M = M = Motor(W, H)
        self.O = O = obras.construir(M)
        self.S = S = O["S"]
        self.tb = TB.Turbina(M)
        self.hud = Hh.HUD(W, H)
        self.amb_sitio = dict(zenit=M.zenit.copy(), niebla=M.niebla.copy(), niebla_d=M.niebla_d, cielo=M.cielo.copy(),
                              suelo=M.suelo.copy())
        self.nube = M.nube(9000, brillo=True, grupo="sitio")
        self.sed = M.nube(3000, brillo=False, grupo="sitio")
        self.sed.bajo_agua = True
        self.rng = np.random.default_rng(7)
        # recorrido completo del agua (para el esquema): canal → cámara → tubería → casa → descarga
        tramos = [np.c_[P, wl] for P, wl in [(c[0][:, :2], c[1]) for c in O["canal_eje"]]]
        Pt = O["tub_eje"][0]
        ruta = np.vstack(tramos + [Pt, S.desc_ini[None], S.desc_fin[None]])
        self.ruta, self.ruta_s = remuestrear(ruta, 4.0)
        self.canal = [c for c in O["canal_eje"]]

    def suelo_ok(self, p, h=6.0):
        p = np.array(p, float)
        z = self.S.cota(p[None, :2])[0]
        p[2] = max(p[2], z + h)
        return p

    def ambiente(self, tipo):
        M = self.M
        if tipo == "estudio":
            M.zenit = np.array([0.06, 0.08, 0.11]); M.niebla = np.array([0.16, 0.19, 0.23]); M.niebla_d = 0.0
            M.cielo = np.array([0.40, 0.46, 0.55]); M.suelo = np.array([0.22, 0.20, 0.18])
        else:
            for k, v in self.amb_sitio.items():
                setattr(M, k, v.copy() if hasattr(v, "copy") else v)


# ---- cámaras --------------------------------------------------------------------------------------
def orbita(c, r, h, a0, a1, u, obj_dz=0.0):
    a = math.radians(a0 + (a1 - a0) * u)
    c = np.asarray(c, float)
    return c + np.r_[r * math.cos(a), r * math.sin(a), h], c + np.r_[0, 0, obj_dz]


def por_linea(P, s, u, atras, alto, adelante, lado=0.0):
    """Cámara que viaja a lo largo de la polilínea P (s: progresiva) mirando hacia adelante."""
    L = s[-1]
    s0 = u * L
    p = np.array([np.interp(s0, s, P[:, k]) for k in range(3)])
    q = np.array([np.interp(min(s0 + adelante, L), s, P[:, k]) for k in range(3)])
    b = np.array([np.interp(max(s0 - atras, 0), s, P[:, k]) for k in range(3)])
    d = q - b; d[2] = 0; d /= np.linalg.norm(d) + 1e-9
    lat = np.r_[-d[1], d[0], 0]
    return b + np.r_[0, 0, alto] + lat * lado, q


# ---- guion ----------------------------------------------------------------------------------------
def guion(X):
    S, O, M, tb = X.S, X.O, X.M, X.tb
    Bw = R["B_rio"]; Hm = E["muro"]["H"]
    boc_c = S.m_boc.a_mundo([[7.0, Bw / 2, 2.0]])[0]
    des_c = S.m_des.a_mundo([[S.des["L"] / 2, 0.0, 0.0]])[0]
    cam_c = S.m_cam.a_mundo([[S.cam["L"] / 2, 0.0, 0.0]])[0]
    casa_c = S.m_casa.a_mundo([[S.casa["L"] / 2, S.casa["B"] / 2, 0.0]])[0]
    se_c = S.m_se.a_mundo([[22.0, 14.0, 0.0]])[0]
    Pt, st = O["tub_eje"]
    centro = (boc_c + casa_c) / 2
    caps = []

    def cap(nombre, dur, fn):
        caps.append(dict(nombre=nombre, dur=dur, fn=fn))

    V_c = R["Qc"] / (R["b_c"] * R["yc"])
    p_bar = R["Hb"] * 9.81e3 / 1e5

    # 1 · portada
    def c1(t, u):
        o, c = orbita(centro, 3300, 1700, 125, 152, u, -150)
        return dict(cam=(o, c), fov=42, grupos=["sitio", "techo", "lt"],
                    titulo=(["Central Hidroeléctrica Inambari–Limbani", "El recorrido del agua, de la bocatoma a la red",
                             f"{f1(R['Pe'] / 1000)} MW  ·  Q = {f2(R['Qd'])} m³/s  ·  salto bruto {f0(R['Hb'])} m"],
                            ventana(t, 0.8, 8.4, 0.9)))
    cap("Portada", 9.0, c1)

    # 2 · esquema general con el agua que viaja por toda la ruta
    def c2(t, u):
        o, c = orbita(centro + np.r_[0, 0, -100], 2200, 2000, 150, 168, u)
        X.flujo_ruta(t, tam=13.0)
        et = [(boc_c, "Bocatoma", 1.0, 15.5, 1, 1.0), (S.m_des.a_mundo([[S.des["L"] / 2, 0, 3]])[0], "Desarenador", 2.2, 15.5, -1, 0.6),
              (X.ruta[len(X.ruta) // 3], "Canal de conducción (2.44 km)", 3.4, 15.5, -1),
              (cam_c, "Cámara de carga", 4.6, 15.5, 1, 3.2), (Pt[len(Pt) // 2], "Tubería forzada", 5.8, 15.5, 1, 1.6),
              (casa_c, "Casa de máquinas", 7.0, 15.5, -1, 0.7), (se_c + np.r_[0, 0, 8], "Subestación", 8.2, 15.5, -1, 2.3)]
        txt = [(0.5, 7.8, ["El agua del río Inambari se capta en la bocatoma y recorre",
                           f"{f2(R['L_canal'] / 1000)} km de canal por la ladera, casi sin pendiente."]),
               (8.0, 15.6, [f"En la cámara de carga entra a la tubería forzada y cae {f0(R['Hb'])} m",
                            "hasta las turbinas; luego vuelve al mismo río."])]
        return dict(cam=(o, c), fov=40, grupos=["sitio", "techo", "lt"], etiquetas=et, textos=txt,
                    panel=("La central en cifras", [("Caudal de diseño", f"{f2(R['Qd'])} m³/s"), ("Salto bruto", f"{f0(R['Hb'])} m"),
                                                    ("Salto neto", f"{f1(R['Hn'])} m"), ("Potencia", f"{f1(R['Pe'] / 1000)} MW"),
                                                    ("Energía anual", f"{f0(R['E_an'] / 1000)} GWh"), ("Grupos", "2 Pelton")], (0.5, 15.6)))
    cap("Esquema general", 16.0, c2)

    # 3 · bocatoma
    def c3(t, u):
        o, c = orbita(boc_c, 125, 55, 95, 175, suave(u), -6)
        o = X.suelo_ok(o, 15)
        et = [(S.m_boc.a_mundo([[3.0, Bw / 2, R["P_barr"] + 0.5]])[0], "Barraje fijo", 2.0, 17.5, 1, 0.7),
              (S.m_boc.a_mundo([[20.0, -1.0, Hm]])[0], "Muro de encauzamiento", 3.0, 17.5, -1, 1.5),
              (S.m_boc.a_mundo([[10.0, Bw + 4.0, Hm - 3.0]])[0], "Ventana de captación con rejilla", 4.5, 17.5, 1, 2.4),
              (np.r_[O["canal_eje"][0][0][8, :2], O["canal_eje"][0][1][8] + 1.5], "Inicio del canal", 6.0, 17.5, -1)]
        txt = [(0.6, 8.8, [f"El barraje fijo eleva el río {f1(R['P_barr'])} m y desvía el agua",
                           "hacia una ventana lateral protegida por una rejilla."]),
               (9.0, 17.6, ["El desripiador y el canal de limpia devuelven al río piedras y grava;",
                            f"en la avenida de diseño ({f0(R['Q100'])} m³/s) el agua pasa sobre el barraje."])]
        return dict(cam=(o, c), fov=42, grupos=["sitio", "techo", "lt"], etiquetas=et, textos=txt, sombra=(boc_c, 170), sin_lt=True, cerca_parche=True,
                    panel=("Bocatoma", [("Caudal captado", f"{f2(R['Qcap'])} m³/s"), ("Altura del barraje", f"{f1(R['P_barr'])} m"),
                                        ("Ancho del cauce", f"{f0(Bw)} m"), ("Avenida de diseño", f"{f0(R['Q100'])} m³/s"),
                                        ("Muros de encauzamiento", f"{f1(Hm)} m"), ("Cota de captación", f"{f0(R['Z_cap'])} msnm")], (0.6, 17.6)))
    cap("Bocatoma", 18.0, c3)

    # 4 · canal
    P2, wl2 = O["canal_eje"][1][0][:, :2], O["canal_eje"][1][1]
    Pc3 = np.c_[P2, wl2]
    Pc3, sc3 = remuestrear(Pc3, 2.0)
    i0, i1 = int(len(Pc3) * 0.30), int(len(Pc3) * 0.45)
    tramo_c, sct = Pc3[i0:i1], sc3[i0:i1] - sc3[i0]

    def c4(t, u):
        o, c = por_linea(tramo_c, sct, 0.05 + 0.9 * u, 26, 11, 40, lado=7)
        o = X.suelo_ok(o, 4)
        txt = [(0.6, 7.8, [f"El canal rectangular de concreto conduce {f2(R['Qc'])} m³/s",
                           f"a {f2(V_c)} m/s: rápido para no sedimentar, lento para no erosionar."]),
               (8.0, 15.6, ["Sigue la ladera con una pendiente muy pequeña, por eso",
                            "el agua llega a la cámara de carga casi a la misma cota."])]
        return dict(cam=(o, c), fov=50, grupos=["sitio", "techo", "lt"], textos=txt, sombra=(c, 80),
                    grafico=(Hh.g_seccion_canal(R, EC), ventana(t, 1.0, 15.6)),
                    panel=("Canal de conducción", [("Longitud", f"{f0(R['L_canal'])} m"), ("Ancho × alto", f"{f2(R['b_c'])} × {f2(R['H_canal'])} m"),
                                                   ("Tirante normal", f"{f2(R['yc'])} m"), ("Borde libre", f"{f2(R['BL'])} m"),
                                                   ("Velocidad media", f"{f2(V_c)} m/s"), ("Espesor de muros", f"{f2(EC['canal']['t'])} m")], (0.6, 15.6)))
    cap("Canal de conducción", 16.0, c4)

    # 5 · desarenador
    def c5(t, u):
        o, c = orbita(des_c, 82, 46, 120, 205, suave(u), -3)
        o = X.suelo_ok(o, 12)
        X.sedimento(t)
        dg = O["des_geo"]
        et = [(S.m_des.a_mundo([[dg["xe"] / 2, 0, 0.5]])[0], "Transición de entrada", 1.5, 15.5, -1),
              (S.m_des.a_mundo([[(dg["xe"] + dg["xs"]) / 2, -dg["Bt"] / 2 + 3, 0.5]])[0], "4 naves de decantación", 2.5, 15.5, -1, 1.6),
              (S.m_des.a_mundo([[dg["xs"] + 4, 0, 0.5]])[0], "Vertedero de salida", 3.5, 15.5, 1)]
        txt = [(0.6, 7.8, [f"En el desarenador el agua se frena a {f2(R['v_h_des'])} m/s: la arena",
                           f"de {f2(D_MM)} mm o más cae al fondo antes de salir (vista acelerada)."]),
               (8.0, 15.6, ["Así no desgasta las cucharas de las turbinas. Cada nave",
                            "se purga por el fondo sin parar la central."])]
        return dict(cam=(o, c), fov=42, grupos=["sitio", "techo", "lt"], textos=txt, etiquetas=et, sombra=(des_c, 110), sin_lt=True, cerca_parche=True,
                    panel=("Desarenador", [("Naves", f"{int(R['N_nave'])} × {f2(R['B_d_nave'])} m"), ("Longitud de decantación", f"{f0(R['L_d'])} m"),
                                           ("Profundidad útil", f"{f1(R['h_d'])} m"), ("Velocidad horizontal", f"{f2(R['v_h_des'])} m/s"),
                                           ("Partícula de diseño", f"{f2(D_MM)} mm"), ("Caída de la partícula", f"{f2(W_SED * 100)} cm/s")], (0.6, 15.6)))
    cap("Desarenador", 16.0, c5)

    # 6 · cámara de carga
    def c6(t, u):
        o, c = orbita(cam_c, 68, 34, 150, 230, suave(u), -2)
        o = X.suelo_ok(o, 10)
        et = [(cam_c + np.r_[0, 0, 1], "Cámara de carga", 1.0, 11.5, 1), (Pt[12], "Entrada a la tubería", 2.0, 11.5, -1)]
        txt = [(0.6, 5.8, ["La cámara de carga es el último depósito antes de la caída: mantiene",
                           f"la entrada de la tubería sumergida {f2(R['h_sum'])} m para que no entre aire."]),
               (6.0, 11.6, [f"Si las turbinas toman menos agua, el exceso sale por un aliviadero",
                            f"de {f0(R['L_alv'])} m y vuelve al río."])]
        return dict(cam=(o, c), fov=42, grupos=["sitio", "techo", "lt"], textos=txt, etiquetas=et, sombra=(cam_c, 90), sin_lt=True,
                    panel=("Cámara de carga", [("Largo × ancho", f"{f0(EC['camara']['L'])} × {f0(EC['camara']['B'])} m"),
                                               ("Volumen", f"{f0(EC['camara']['Vol'])} m³"), ("Sumergencia", f"{f2(R['h_sum'])} m"),
                                               ("Aliviadero", f"{f0(R['L_alv'])} m"), ("Nivel de agua", f"{f2(R['Z_cc'])} msnm")], (0.6, 11.6)))
    cap("Cámara de carga", 12.0, c6)

    # 7 · tubería forzada
    Pv = Pt.copy()
    Ptv, stv = remuestrear(Pv, 2.0)

    def c7(t, u):
        uu = suave(u)
        o, c = por_linea(Ptv, stv, 0.03 + 0.88 * uu, 30, 14, 45, lado=-16)
        o = X.suelo_ok(o, 6)
        X.frac_tub = min(1.0, uu / 0.9)
        txt = [(0.6, 8.8, [f"La tubería forzada de acero ({f2(R['D'])} m de diámetro) baja {f0(R['Hb'])} m:",
                           f"la altura se convierte en presión, unos {f0(p_bar)} bar al pie."]),
               (9.0, 17.6, [f"Se apoya en {int(R['n_sill'])} silletas cada {f0(R['sep_sill'])} m y en {len(E['anclajes'])} bloques de anclaje",
                            "que toman el peso y el empuje en cada cambio de dirección."])]
        et = [(np.asarray(p) + np.r_[0, 0, 2.5], f"Anclaje {i}", 3.0, 17.5, 1, 0.8 + 0.9 * (k % 2)) for k, (i, p) in enumerate(O["anclajes_pos"])]
        return dict(cam=(o, c), fov=48, grupos=["sitio", "techo", "lt"], textos=txt, etiquetas=et, sombra=(c, 90),
                    grafico=(Hh.g_presion(R, lambda: X.frac_tub), ventana(t, 0.8, 17.6)),
                    panel=("Tubería forzada", [("Diámetro", f"{f2(R['D'])} m"), ("Longitud", f"{f0(R['L_tub'])} m"),
                                               ("Velocidad del agua", f"{f2(R['Vt'])} m/s"), ("Espesor mínimo", f"{f1(R['emin'])} mm"),
                                               ("Golpe de ariete", f"+{f1(R['dH'])} m"), ("Silletas / anclajes", f"{int(R['n_sill'])} / {len(E['anclajes'])}")], (0.6, 17.6)))
    cap("Tubería forzada", 18.0, c7)

    # 8 · casa de máquinas (por fuera y por dentro)
    def c8(t, u):
        if u < 0.45:
            o, c = orbita(casa_c, 95, 40, 200, 245, u / 0.45, 3)
            gr = ["sitio", "techo", "lt"]
        else:
            o, c = orbita(casa_c, mezcla(60, 34, suave((u - 0.45) / 0.55)), mezcla(48, 30, suave((u - 0.45) / 0.55)), 245, 262,
                          (u - 0.45) / 0.55, 2)
            gr = ["sitio", "lt"]
        o = X.suelo_ok(o, 10)
        cg = O["casa_geo"]
        et = [(S.m_casa.a_mundo([[x, cg["B"] / 2, 3.0]])[0], f"Grupo {k + 1}: turbina + generador", 7.0, 11.5, 1 if k else -1)
              for k, x in enumerate(cg["xu"])] + [(S.m_casa.a_mundo([[cg["L"] / 2, cg["B"] / 2, 10.5]])[0], "Puente grúa", 7.6, 11.5, 1)]
        txt = [(0.6, 5.6, ["La casa de máquinas está junto al río, al pie de la ladera."]),
               (5.8, 11.6, [f"Adentro, 2 grupos iguales: una turbina Pelton de eje vertical",
                            "bajo cada generador. Quitamos el techo para verlos."])]
        return dict(cam=(o, c), fov=44, grupos=gr, textos=txt, etiquetas=et, sombra=(casa_c, 90),
                    panel=("Casa de máquinas", [("Planta", f"{f0(S.casa['L'])} × {f0(S.casa['B'])} m"), ("Grupos", "2 × Pelton vertical"),
                                                ("Separación entre ejes", f"{f0(S.casa['sep'])} m"), ("Puente grúa", f"{f0(E['casa']['grua_t'])} t"),
                                                ("Cota de piso", f"{f0(R['Z_cm'])} msnm")], (0.6, 11.6)))
    cap("Casa de máquinas", 12.0, c8)

    # 9 · turbina Pelton y generador
    def c9(t, u):
        X.ambiente("estudio")
        w = 2 * math.pi * 0.22                       # rodete ralentizado (real: 5 vueltas por segundo)
        tb.estado(w * t, 1.0, 0.0, 1.0)
        tb.chorros(t)
        if u < 0.5:
            o, c = orbita(np.zeros(3), mezcla(10.5, 6.2, suave(u / 0.5)), mezcla(7.5, 3.0, suave(u / 0.5)), 250, 300, u / 0.5, 1.0)
        else:
            v = suave((u - 0.5) / 0.5)
            o, c = orbita(np.zeros(3), mezcla(6.2, 10.5, v), mezcla(3.0, 8.0, v), 300, 345, (u - 0.5) / 0.5, mezcla(1.0, 4.6, v))
        o, c = tb.ver(*o), tb.ver(*c)
        it0 = tb.iny[0]
        et = [(tb.ver(*(it0["sal"] - it0["d"] * 1.4 + np.r_[0, 0, 0.5])), "Inyector", 2.0, 12.5, -1),
              (tb.ver(*(it0["sal"] + it0["d"] * 0.3)), "Chorro de agua", 3.0, 12.5, 1),
              (tb.ver(*(tb.iny[1]["P"] * 1.25 + np.r_[0, 0, 0.3])), "Rodete Pelton (21 cucharas)", 4.0, 12.5, 1),
              (tb.ver(*(tb.iny[2]["sal"] - tb.iny[2]["d"] * 2.6 + np.r_[0, 0, 0.6])), "Anillo distribuidor", 5.0, 12.5, -1, 2.6),
              (tb.ver(0, G4["GDcarc"] / 2, tb.z_gen + 0.6), "Generador síncrono", 14.5, 25.5, 1),
              (tb.ver(0, 0, 3.0), "Eje", 15.0, 25.5, -1)]
        txt = [(0.6, 8.6, [f"Un anillo distribuidor reparte el agua entre {int(T['z'])} inyectores; cada aguja regula",
                           f"un chorro de {f0(T['d0'] * 100)} cm que sale a {f0(T['c1'])} m/s."]),
               (8.8, 16.6, [f"Los chorros golpean las {int(T['zb'])} cucharas del rodete (D = {f2(T['D'])} m) y lo hacen girar",
                            f"a {f0(T['n'])} rpm. Aquí lo mostramos muy ralentizado."]),
               (16.8, 25.6, [f"El mismo eje mueve el generador de {int(T['polos'])} polos: {f1(R['Sg_nom'] / 1000)} MVA a {f1(R['V_gen'] / 1000)} kV",
                             "por grupo. El agua, ya sin energía, cae al canal de descarga."])]
        return dict(cam=(o, c), fov=46, grupos=["turbina"], textos=txt, etiquetas=et, sombra=(tb.ver(0, 0, 0), 11), ambiente="estudio",
                    cerca=0.08, lejos=300,
                    panel=("Turbina Pelton y generador", [("Velocidad", f"{f0(T['n'])} rpm"), ("Chorros por turbina", f"{int(T['z'])}"),
                                                          ("Caudal por chorro", f"{f2(T['Qj'])} m³/s"), ("Potencia en el eje", f"{f2(T['Pt'] / 1000)} MW"),
                                                          ("Rendimiento turbina", f"{f0(R['eta_t'] * 100)} %"), ("Generador", f"{f1(R['Sg_nom'] / 1000)} MVA · {f1(R['V_gen'] / 1000)} kV"),
                                                          ("Rendimiento generador", f"{f0(R['eta_g'] * 100)} %")], (0.6, 14.5)))
    cap("Turbina Pelton y generador", 26.0, c9)

    # 10 · regulación y protección ante un disparo
    def c10(t, u):
        defl = suave((t - 2.0) / 1.2)
        ap = 1.0 - suave((t - 4.0) / 6.5)
        w = 2 * math.pi * 0.22 * (1.0 + 0.25 * suave((t - 1.5) / 1.0) - 0.9 * suave((t - 5.0) / 6.0))
        X.ang_reg = getattr(X, "ang_reg", 0.0) + w / FPS * X.paso
        tb.estado(X.ang_reg, max(ap, 0.0), defl, 1.0 - suave((t - 1.8) / 0.6))
        tb.chorros(t)
        it0 = tb.iny[0]
        o, c = orbita(tb.ver(*it0["sal"]) - TB.C_T, 3.4, 1.7, math.degrees(it0["ang"]) - 140, math.degrees(it0["ang"]) - 110, u, 0)
        o, c = tb.ver(*o), tb.ver(*c)
        et = [(tb.ver(*(it0["sal"] + np.r_[0, 0, 0.35])), "Deflector", 2.2, 11.5, 1),
              (tb.ver(*(it0["sal"] - it0["d"] * 1.0 + np.r_[0, 0, 0.45])), "Aguja", 4.0, 11.5, -1)]
        txt = [(0.6, 5.8, ["Si la red se desconecta de golpe, el deflector se cruza",
                           "en un instante y desvía el chorro: el rodete no se embala."]),
               (6.0, 11.6, [f"Después la aguja cierra despacio, en {f0(R['T_cierre'])} s, para que la presión",
                            f"en la tubería no suba más de {f1(R['dH'])} m (golpe de ariete)."])]
        return dict(cam=(o, c), fov=44, grupos=["turbina"], textos=txt, etiquetas=et, sombra=(tb.ver(0, 0, 0), 11), ambiente="estudio",
                    cerca=0.05, lejos=300,
                    panel=("Protección ante un disparo", [("Deflector", "actúa en ~1 s"), ("Cierre de la aguja", f"{f0(R['T_cierre'])} s"),
                                                          ("Sobrepresión máxima", f"{f1(R['dH'])} m"), ("Velocidad de embalamiento", f"{f0(T['n_emb'])} rpm")],
                           (0.6, 11.6)))
    cap("Regulación y protección", 12.0, c10)

    # 11 · restitución al río
    def c11(t, u):
        p = (S.desc_ini + S.desc_fin) / 2
        v = S.desc_fin[:2] - casa_c[:2]; az = math.degrees(math.atan2(v[1], v[0]))
        o, c = orbita(p, 85, 32, az - 25, az + 10, u, -1)
        o = X.suelo_ok(o, 10)
        txt = [(0.5, 7.6, ["El agua turbinada sale por el canal de descarga y vuelve al río Inambari:",
                           "la central usa la energía del agua, no la consume."])]
        return dict(cam=(o, c), fov=44, grupos=["sitio", "techo", "lt"], textos=txt, sombra=(p, 90), sin_lt=True,
                    etiquetas=[(S.desc_fin + np.r_[0, 0, 1], "Restitución al río", 1.0, 7.6, 1)],
                    panel=("Descarga", [("Nivel máx. en la descarga", f"{f2(R['NAME_desc'])} msnm"), ("Tirante", f"{f2(R['y_desc'])} m")], (0.5, 7.6)))
    cap("Restitución al río", 8.0, c11)

    # 12 · subestación y línea a la red
    def c12(t, u):
        X.pulsos(t)
        if u < 0.5:
            o, c = orbita(se_c, 70, 34, 330, 400, suave(u / 0.5), 2)
        else:
            v = suave((u - 0.5) / 0.5)
            o, c = orbita(se_c, mezcla(70, 900, v), mezcla(34, 480, v), 400, 420, v, 2)
            c = mezcla(c, se_c + np.r_[400, 300, 0] if len(O["pos_torres"]) < 3 else O["pos_torres"][min(3, len(O["pos_torres"]) - 1)][1], v * 0.6)
        o = X.suelo_ok(o, 10)
        et = [(S.m_se.a_mundo([[12.0, 6.3, 5.0]])[0], f"Transformador {f0(R['S_T'])} MVA", 1.5, 8.6, 1),
              (S.m_se.a_mundo([[30.0, 6.0, 12.0]])[0], "Pórtico de salida 138 kV", 2.5, 8.6, -1)]
        if O["pos_torres"]:
            et.append((O["pos_torres"][min(2, len(O["pos_torres"]) - 1)][1] + np.r_[0, 0, 30], "Línea de transmisión 138 kV", 10.0, 17.5, 1))
        txt = [(0.6, 8.6, [f"En la subestación, el transformador eleva la tensión de {f1(R['V_gen'] / 1000)} kV",
                           f"a {f0(R['V_lin'] / 1000)} kV para transportar la energía con pocas pérdidas."]),
               (8.8, 17.6, [f"La línea de 138 kV recorre {f1(R['L_lt'])} km hasta la subestación Ananea,",
                            "donde la energía entra al Sistema Eléctrico Interconectado Nacional."])]
        return dict(cam=(o, c), fov=44, grupos=["sitio", "techo", "lt"], textos=txt, etiquetas=et, sombra=(se_c, 110) if u < 0.55 else None,
                    panel=("Subestación y conexión", [("Transformador", f"{f0(R['S_T'])} MVA"), ("Relación", f"{f1(R['V_gen'] / 1000)} / {f0(R['V_lin'] / 1000)} kV"),
                                                      ("Línea", f"{f0(R['V_lin'] / 1000)} kV · {f1(R['L_lt'])} km"), ("Llegada", "SE Ananea → SEIN")], (0.6, 17.6)))
    cap("Subestación y conexión al SEIN", 18.0, c12)

    # 13 · resumen
    def c13(t, u):
        o, c = orbita(centro, 2600, 1500, 168, 190, u, -120)
        X.flujo_ruta(t, tam=13.0)
        txt = [(0.6, 13.6, [f"{f1(R['Pe'] / 1000)} MW de energía renovable: unos {f0(R['E_an'] / 1000)} GWh al año,",
                            f"con un factor de planta de {f0(R['FP'] * 100)} %."])]
        return dict(cam=(o, c), fov=42, grupos=["sitio", "techo", "lt"], textos=txt, grafico=(Hh.g_energia(R), ventana(t, 0.8, 13.6)),
                    panel=("Producción", [("Potencia instalada", f"{f1(R['Pe'] / 1000)} MW"), ("Energía anual", f"{f0(R['E_an'] / 1000)} GWh"),
                                          ("Factor de planta", f"{f0(R['FP'] * 100)} %")], (0.6, 13.6)))
    cap("Resumen", 14.0, c13)

    # 14 · créditos
    import re
    tex = (Path(__file__).resolve().parents[3] / "comun" / "integrantes.tex").read_text(encoding="utf-8")
    integrantes = [n.title() for n in re.findall(r"\\Integrante(?:Uno|Dos|Tres|Cuatro|Cinco)\}\{([^}]*)\}", tex) if n.strip()]

    def c14(t, u):
        o, c = orbita(centro, 3600, 2100, 160, 170, u, -150)
        lineas = ["PCH Inambari–Limbani", "Animación técnica del expediente · Universidad Nacional del Altiplano · Ingeniería Mecánica Eléctrica", ""] + \
            integrantes + ["", "Relieve: DEM Copernicus GLO-30 · Obras y cifras: cálculos del expediente",
                           "Texturas ilustrativas · Giro de la turbina ralentizado"]
        return dict(cam=(o, c), fov=42, grupos=["sitio", "techo", "lt"], titulo=(lineas, ventana(t, 0.6, 9.4, 0.8), 0.17), creditos=True,
                    negro=0.6 * ventana(t, 0.2, 10.5, 0.6))
    cap("Créditos", 10.0, c14)
    return caps


# ---- efectos de partículas -------------------------------------------------------------------------
def _instalar_efectos(X):
    def flujo_ruta(t, tam=10.0):
        P, s = X.ruta, X.ruta_s
        n = 450
        u = (np.arange(n) / n + t * 0.06) % 1.0
        ss = u * s[-1]
        q = np.c_[[np.interp(ss, s, P[:, k]) for k in range(3)]].T + np.r_[0, 0, 4.0]
        col = np.tile([0.35, 0.75, 1.0, 0.95], (n, 1))
        X.nube.poner(q.astype(np.float32), col.astype(np.float32), np.full(n, tam, np.float32))

    def sedimento(t):
        dg = X.O["des_geo"]; S = X.S
        N = int(R["N_nave"]); Bn = R["B_d_nave"]; tw = dg["tw"]
        rng = np.random.default_rng(11)
        n = 1800
        nave = rng.integers(0, N, n)
        y = -dg["Bt"] / 2 + tw + nave * (Bn + tw) + rng.random(n) * Bn
        acel = 12.0
        t0 = rng.random(n) * 14.0
        tt = np.clip((t - t0 * 0.6) * acel, 0, None)
        wl = X.O["des_wl_loc"]
        z0 = wl - rng.random(n) * 0.4
        prof = wl - (dg["zf"] if dg["zf"] < wl else wl - R["h_d"])
        ws = W_SED * (0.6 + 0.8 * rng.random(n))
        x = dg["xe"] + np.minimum(tt * R["v_h_des"], dg["xs"] - dg["xe"] - 0.5)
        z = np.maximum(z0 - tt * ws, wl - min(prof, R["h_d"]) + 0.05)
        vis = (t - t0 * 0.6) > 0
        loc = np.c_[x, y, z][vis]
        pw = S.m_des.a_mundo(loc)
        col = np.tile([0.92, 0.62, 0.22, 1.0], (len(pw), 1))
        X.sed.poner(pw.astype(np.float32), col.astype(np.float32), np.full(len(pw), 0.42, np.float32))

    def pulsos(t):
        pts = []
        for P in X.O["lt_puntos"]:
            s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
            n = max(10, int(s[-1] / 60))
            u = (np.arange(n) / n + t * 0.05) % 1.0
            pts.append(np.c_[[np.interp(u * s[-1], s, P[:, k]) for k in range(3)]].T)
        if pts:
            q = np.vstack(pts)
            X.nube.poner(q.astype(np.float32), np.tile([1.0, 0.72, 0.25, 1.0], (len(q), 1)).astype(np.float32),
                         np.full(len(q), 1.4, np.float32))

    X.flujo_ruta, X.sedimento, X.pulsos = flujo_ruta, sedimento, pulsos


# ---- grabación ------------------------------------------------------------------------------------
def _srt_t(s):
    h = int(s // 3600); m = int(s % 3600 // 60); se = s % 60
    return f"{h:02d}:{m:02d}:{int(se):02d},{int(round((se - int(se)) * 1000)):03d}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prev", action="store_true")
    ap.add_argument("--fotos", action="store_true")
    ap.add_argument("--en", type=float, default=0.62, help="con --fotos: fracción del capítulo")
    ap.add_argument("--caps", type=int, nargs="*")
    ap.add_argument("--W", type=int, default=1920)
    ap.add_argument("--H", type=int, default=1080)
    ap.add_argument("--unir", action="store_true", help="solo une los capítulos ya grabados")
    a = ap.parse_args()
    W, H = (960, 540) if a.prev else (a.W, a.H)
    paso = 4 if a.prev else 1
    out = SALIDA / ("previa" if a.prev else "capitulos")
    out.mkdir(parents=True, exist_ok=True)
    (SALIDA / "fotos").mkdir(parents=True, exist_ok=True)

    X = Escena(W, H)
    X.paso = paso
    X.frac_tub = 0.0
    _instalar_efectos(X)
    caps = guion(X)
    lista = [(c["nombre"], c["dur"]) for c in caps]
    # subtítulos (.srt) del video completo
    srt, k_srt, t_acum = [], 1, 0.0
    for c in caps:
        d = c["fn"](0.0, 0.0)
        for (t0, t1, lin) in d.get("textos", []):
            srt.append(f"{k_srt}\n{_srt_t(t_acum + t0)} --> {_srt_t(t_acum + t1)}\n" + "\n".join(lin) + "\n")
            k_srt += 1
        t_acum += c["dur"]
    if not a.prev:
        (SALIDA / "PCH_Inambari-Limbani_recorrido_del_agua.srt").write_text("\n".join(srt), encoding="utf-8")

    sel = a.caps or list(range(1, len(caps) + 1))
    if not a.unir:
        for ic in sel:
            c = caps[ic - 1]
            nf = int(round(c["dur"] * FPS))
            arch = out / f"cap{ic:02d}.mp4"
            if a.fotos:
                cuadros = [int(nf * a.en)]
            else:
                cuadros = range(0, nf, paso)
                ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                                       "-r", str(FPS / paso), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18" if not a.prev else "26",
                                       "-pix_fmt", "yuv420p", "-r", str(FPS), str(arch)], stdin=subprocess.PIPE)
            X.ang_reg = 0.0
            for f in cuadros:
                t = f / FPS; u = f / max(nf - 1, 1)
                img = render_cuadro(X, c, ic, t, u, lista)
                if a.fotos:
                    Image.fromarray(img).save(SALIDA / "fotos" / f"{ic:02d}_{c['nombre'].replace(' ', '_')}.png")
                else:
                    ff.stdin.write(img.tobytes())
            if not a.fotos:
                ff.stdin.close(); ff.wait()
            print(f"capítulo {ic} listo: {c['nombre']}", flush=True)
    if a.fotos:
        return
    # unir todo
    lst = out / "lista.txt"
    lst.write_text("".join(f"file 'cap{i:02d}.mp4'\n" for i in range(1, len(caps) + 1) if (out / f"cap{i:02d}.mp4").exists()))
    final = SALIDA / ("previa.mp4" if a.prev else "PCH_Inambari-Limbani_recorrido_del_agua.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy",
                    "-movflags", "+faststart", str(final)], check=True)
    print("video:", final)


def render_cuadro(X, c, ic, t, u, lista):
    M = X.M
    X.nube.poner(np.zeros((0, 3)), None, None); X.sed.poner(np.zeros((0, 3)), None, None)
    d = c["fn"](t, u)
    X.O["terreno"].sombra = not d.get("cerca_parche", False)   # el borde del terreno grueso dejaba una sombra fina sobre el parche de 2 m
    if d.get("sin_lt") and d.get("grupos"):
        d["grupos"] = [g for g in d["grupos"] if g != "lt"]
    X.ambiente(d.get("ambiente", "sitio"))
    o, ob = d["cam"]
    som = d.get("sombra", None)
    img = M.render(o, ob, t=t, grupos=d.get("grupos"), sombra_centro=None if som is None else som[0],
                   sombra_radio=200 if som is None else som[1], fov=d.get("fov"), cerca=d.get("cerca"), lejos=d.get("lejos"))
    cuadro = {"capitulo": (ic, c["nombre"], ventana(t, 0.3, c["dur"] - 0.1, 0.6)) if ic > 1 and not d.get("creditos") else None,
              "avance": (lista, ic - 1, u)}
    etq = []
    for e in d.get("etiquetas", []):
        p, txt, t0, t1, lado = e[:5]
        a_ = ventana(t, t0, t1)
        if a_ > 0:
            etq.append((tuple(M.proyectar(p)[0]), txt, a_, lado, e[5] if len(e) > 5 else 1.0))
    cuadro["etiquetas"] = etq
    for (t0, t1, lin) in d.get("textos", []):
        a_ = ventana(t, t0, t1)
        if a_ > 0:
            cuadro["texto"] = (lin, a_)
    if d.get("panel"):
        ti, fil, (t0, t1) = d["panel"]
        cuadro["panel"] = (ti, fil, ventana(t, t0, t1))
    if d.get("grafico"):
        cuadro["grafico"] = d["grafico"]
    if d.get("titulo"):
        cuadro["titulo"] = d["titulo"]
    cuadro["negro"] = d.get("negro", 0.0)
    cuadro["fundido"] = max(0.0, 1 - min(1, t / 0.35), 1 - min(1, (c["dur"] - t) / 0.35))
    return X.hud.componer(img, cuadro)


if __name__ == "__main__":
    main()
