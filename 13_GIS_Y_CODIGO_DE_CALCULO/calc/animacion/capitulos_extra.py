"""Capítulos explicativos añadidos al video (diagramas 2D animados, sincronizados con la narración).

    A  Por qué el río Inambari (reubicación desde Cuyocuyo, áreas protegidas)
    B  Dónde y cómo se capta el agua (planta de la bocatoma)
    C  Caudal ecológico (balance mensual del río)
    D  Compuertas, control y mantenimiento con la central en servicio
    E  ¿Por qué no bajo tierra? (túnel, pique y caverna frente al esquema exterior)

Uso:  python capitulos_extra.py --narr DIR_NARRACION --sal DIR_SALIDA [--caps A B] [--prev]
DIR_NARRACION tiene nX.mp3 y nX_words.json (tiempos por palabra de ElevenLabs). Cada capítulo dura
0.6 s + la voz + 1.2 s, y los rótulos cambian con cada oración. Las cifras salen de resultados.json y
alternativas.json (calc/alternativas_subterraneas.py); los polígonos, de GEOCATMIN (datos/ingemmet).
Sólo usa numpy, Pillow y ffmpeg.
"""
import argparse
import json
import math
import subprocess
import sys
import textwrap
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).parent))
import hud as Hh  # noqa: E402

BASE = Path(__file__).resolve().parents[2]
RES = BASE / "resultados"
R = json.load(open(RES / "resultados.json"))
AL = json.load(open(RES / "alternativas.json"))
W, H, FPS = 1920, 1080, 24
OFF, COLA = 0.6, 1.2
FD = Hh.FD
AC, AC2, BL = Hh.ACENTO, Hh.ACENTO2, Hh.BLANCO
VERDE, ROJO, AGUA, AGUA2, ARENA, GRIS = (90, 200, 120), (235, 90, 80), (70, 160, 230), (140, 210, 250), (196, 160, 110), (120, 132, 148)
fnt = lambda n, s: ImageFont.truetype(FD + n, s)
F = dict(t=fnt("Inter-Bold.otf", 30), b=fnt("Inter-SemiBold.otf", 26), r=fnt("Inter-Regular.otf", 24),
         s=fnt("Inter-Medium.otf", 21), xs=fnt("Inter-Medium.otf", 18), big=fnt("InterDisplay-Black.otf", 84),
         mid=fnt("InterDisplay-Bold.otf", 44))

f1 = lambda x: f"{x:,.1f}".replace(",", " ")
f2 = lambda x: f"{x:,.2f}".replace(",", " ")
f0 = lambda x: f"{x:,.0f}".replace(",", " ")


def suave(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def vent(t, t0, t1=1e9, f=0.5):
    return min(1.0, max(0.0, (t - t0) / f)) * min(1.0, max(0.0, (t1 - t) / f))


def col(c, a):
    return tuple(c[:3]) + (int(255 * max(0.0, min(1.0, a))),)


# ------------------------------------------------------------------------------------------------- textos
SUBS = {
    "A": ["El primer trazo captaba el río Sandia en Cuyocuyo, dentro del Paisaje Cultural Cuyocuyo, patrimonio cultural de la Nación.",
          "Además, su cuenca era de 169 km², no de 410 km².",
          "Se evaluaron más de 51 000 esquemas en la provincia de Sandia; el tramo bajo del Inambari fue el único rentable.",
          f"La captación queda a {f1(AL['distancias']['Captación Inambari']['parque_BS'])} km del Parque Nacional Bahuaja-Sonene y a "
          f"{f1(AL['distancias']['Captación Inambari']['amort_BS'])} km de su zona de amortiguamiento: ninguna obra está dentro de un área protegida."],
    "B": ["La bocatoma está en la margen derecha del Inambari, distrito de Limbani, a 1 263 m de altitud.",
          "El barraje levanta el nivel del río.",
          f"El agua entra por una ventana lateral con rejilla, y dos compuertas de admisión regulan hasta {f2(R['Qcap'])} m³/s.",
          "El canal de limpia se abre en las crecidas para arrastrar la arena; el agua que no se capta pasa sobre el barraje y sigue por el río."],
    "C": ["Antes de captar, la bocatoma deja pasar siempre el caudal ecológico, por un orificio regulable y una escala de peces.",
          "Según la R.J. 267-2019-ANA, es el 15 % del caudal medio de cada mes: de 0.76 a 4.20 m³/s.",
          "De mayo a noviembre en el río queda justo ese caudal; en lluvias, además, vierte el excedente sobre el barraje.",
          "El tramo derivado mide unos 3 km, y toda el agua vuelve al Inambari.",
          "El valor definitivo lo fija el estudio de hábitat del EIA."],
    "D": ["Las compuertas se manejan en tres niveles: a mano junto a cada equipo, a distancia desde el SCADA, y en automático.",
          "Para el mantenimiento no se desvía el río: delante de cada compuerta se bajan vigas de ataguía y sólo esa parte queda en seco, con candado y tarjeta.",
          "Una compuerta, una nave del desarenador o un grupo se revisan con la central generando.",
          "El canal y la tubería, en una parada corta en agosto, el mes de menos agua."],
    "E": ["¿Y si todo fuera subterráneo, como en San Gabán II?",
          "Un túnel en lugar del canal costaría unos 12 millones de dólares más.",
          "Una tubería en pique no pierde menos carga, y una caverna para las turbinas suma unos 7 millones.",
          "En total: 55 % más de inversión para ganar apenas 0.4 % de energía.",
          "San Gabán II tiene 5 veces nuestra potencia y está en un cañón sin terrazas.",
          "Aquí la casa de máquinas queda por encima de la crecida de 500 años.",
          "Por eso las obras se quedan afuera, con el canal cubierto en las laderas más empinadas."],
}
TITULOS = {"A": "Por qué el río Inambari", "B": "Dónde y cómo se capta el agua", "C": "Caudal ecológico",
           "D": "Compuertas, control y mantenimiento", "E": "¿Por qué no bajo tierra?"}
ETIQ = {"A": "02+", "B": "03+", "C": "03+", "D": "11+", "E": "08+"}


def oraciones(words):
    out, ini = [], None
    for x in words:
        if x["type"] != "word":
            continue
        if ini is None:
            ini = x["start"]
        if x["text"][-1] in ".?!":
            out.append((ini + OFF, x["end"] + OFF)); ini = None
    return out


# ------------------------------------------------------------------------------------------------- base común
class Lienzo:
    def __init__(self, cap, dur, tiempos):
        self.cap, self.dur, self.T = cap, dur, tiempos
        self.hud = Hh.HUD(W, H)
        fondo = Image.new("RGB", (W, H))
        g = np.linspace(0, 1, H)[:, None]
        arr = (np.array([10, 16, 24]) * (1 - g) + np.array([18, 30, 44]) * g)[:, :, None].repeat(W, 2).transpose(0, 2, 1)
        fondo = Image.fromarray(arr.astype(np.uint8))
        d = ImageDraw.Draw(fondo)
        for x in range(0, W, 60):
            d.line((x, 0, x, H), fill=(26, 38, 52))
        for y in range(0, H, 60):
            d.line((0, y, W, y), fill=(26, 38, 52))
        self.fondo = fondo.convert("RGBA")

    def s(self, i):
        """inicio de la oración i (0..n-1)"""
        return self.T[i][0]

    def frame(self, t, capa):
        im = self.fondo.copy()
        im.alpha_composite(capa)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        # encabezado
        k = 1
        x, y = 40, 30
        d.rectangle((x, y + 4, x + 8, y + 52), fill=AC + (255,))
        d.text((x + 24, y), ETIQ[self.cap], font=self.hud.f_cap, fill=AC + (255,))
        w = d.textlength(ETIQ[self.cap], font=self.hud.f_cap)
        d.text((x + 24 + w + 18, y), TITULOS[self.cap], font=self.hud.f_cap, fill=BL + (255,))
        tm = "PCH Inambari–Limbani  ·  20 MW  ·  Puno, Perú"
        d.text((W - d.textlength(tm, font=self.hud.f_marca) - 40, 34), tm, font=self.hud.f_marca, fill=(235, 240, 245, 210))
        # subtítulo de la oración actual
        for i, (a, b) in enumerate(self.T):
            fin = self.T[i + 1][0] if i + 1 < len(self.T) else self.dur
            al = vent(t, a - 0.15, fin - 0.05, 0.25)
            if al > 0:
                lin = textwrap.wrap(SUBS[self.cap][i], 72)
                self.hud._texto(d, lin, al)
        im.alpha_composite(ov)
        neg = max(0.0, 1 - t / 0.4) + max(0.0, 1 - (self.dur - t) / 0.4)
        if neg > 0:
            im = Image.blend(im, Image.new("RGBA", (W, H), (0, 0, 0, 255)), min(1.0, neg))
        return im.convert("RGB")


def panel(d, x0, y0, titulo, filas, a, ancho=520):
    if a <= 0.01:
        return
    lh = 38
    bh = 70 + lh * len(filas)
    d.rounded_rectangle((x0, y0, x0 + ancho, y0 + bh), radius=16, fill=(12, 18, 26, int(200 * a)))
    d.text((x0 + 24, y0 + 18), titulo, font=F["b"], fill=col(AC, a))
    d.line((x0 + 24, y0 + 58, x0 + ancho - 24, y0 + 58), fill=(255, 255, 255, int(70 * a)), width=2)
    for i, fila in enumerate(filas):
        f, v = fila[0], fila[1]
        aa = a * (fila[2] if len(fila) > 2 else 1)
        if aa <= 0.01:
            continue
        yy = y0 + 68 + i * lh
        d.text((x0 + 24, yy), f, font=F["r"], fill=col((200, 208, 218), aa))
        wv = d.textlength(v, font=F["b"])
        c = fila[3] if len(fila) > 3 else BL
        d.text((x0 + ancho - 24 - wv, yy - 1), v, font=F["b"], fill=col(c, aa))


def etiqueta(d, x, y, texto, a, dx=30, dy=-60, c=BL):
    if a <= 0.01:
        return
    tx, ty = x + dx, y + dy
    tw = d.textlength(texto, font=F["s"])
    bx0 = tx if dx >= 0 else tx - tw - 24
    d.line((x, y, tx if dx >= 0 else tx, ty + 16), fill=(255, 255, 255, int(220 * a)), width=2)
    d.ellipse((x - 6, y - 6, x + 6, y + 6), fill=col(AC2, a), outline=(255, 255, 255, int(255 * a)), width=2)
    d.rounded_rectangle((bx0, ty, bx0 + tw + 24, ty + 34), radius=9, fill=(12, 18, 26, int(210 * a)))
    d.text((bx0 + 12, ty + 5), texto, font=F["s"], fill=col(c, a))


def flecha(d, p0, p1, c, a, w=4, punta=16):
    if a <= 0.01:
        return
    d.line((*p0, *p1), fill=col(c, a), width=w)
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    pts = [p1, (p1[0] - punta * math.cos(ang - 0.4), p1[1] - punta * math.sin(ang - 0.4)),
           (p1[0] - punta * math.cos(ang + 0.4), p1[1] - punta * math.sin(ang + 0.4))]
    d.polygon(pts, fill=col(c, a))


def x2(fn):
    """Dibuja con fn(draw, escala) a doble resolución y reduce (bordes suaves)."""
    im = Image.new("RGBA", (2 * W, 2 * H), (0, 0, 0, 0))
    fn(ImageDraw.Draw(im), 2)
    return im.resize((W, H), Image.LANCZOS)


class Particulas:
    """Partículas que recorren polilíneas (flujo de agua)."""
    def __init__(self, ruta, n, vel, seed=0, disp=6.0):
        r = np.asarray(ruta, float)
        seg = np.hypot(*np.diff(r, axis=0).T)
        self.r, self.cum, self.L = r, np.concatenate([[0], np.cumsum(seg)]), seg.sum()
        rng = np.random.default_rng(seed)
        self.s0 = rng.uniform(0, self.L, n)
        self.off = rng.normal(0, disp, (n, 2))
        self.vel = vel

    def pos(self, t):
        s = (self.s0 + self.vel * t) % self.L
        x = np.interp(s, self.cum, self.r[:, 0]) + self.off[:, 0]
        y = np.interp(s, self.cum, self.r[:, 1]) + self.off[:, 1]
        return x, y, s / self.L

    def dibujar(self, d, t, c, a, rad=3):
        if a <= 0.01:
            return
        x, y, u = self.pos(t)
        for xi, yi, ui in zip(x, y, u):
            aa = a * min(1, ui * 8, (1 - ui) * 8)
            d.ellipse((xi - rad, yi - rad, xi + rad, yi + rad), fill=col(c, 0.85 * aa))


# ================================================================================================= A
def cap_A(L):
    ING = BASE / "datos" / "ingemmet"

    def geoms(nombre, filtro):
        gj = json.load(open(ING / f"{nombre}.geojson", encoding="utf-8"))
        return [f["geometry"] for f in gj["features"] if filtro(f["properties"])]

    def anillos(g):
        if g["type"] == "Polygon":
            return [g["coordinates"]]
        return g["coordinates"]

    lon0, lon1, lat0, lat1 = -70.42, -69.02, -13.48, -14.68
    kx = 111.32 * math.cos(math.radians(-14.1)); ky = 110.57
    esc = 680 / ((lat0 - lat1) * ky)
    X0, Y0 = 70, 110
    P = lambda lon, lat: (X0 + (lon - lon0) * kx * esc, Y0 + (lat0 - lat) * ky * esc)
    xmax = P(lon1, lat0)[0]

    parque = geoms("restr_area_natural", lambda p: p["NOMBRE"] == "BAHUAJA SONENE")[0]
    amort = geoms("restr_amortiguamiento", lambda p: p["NOMBRE"] == "BAHUAJA SONENE")[0]
    paisaje = geoms("restr_paisaje_cultural", lambda p: p["NOMBRE"] == "CUYOCUYO")[0]
    cuenca = json.load(open(BASE / "gis" / "cuenca_inambari.geojson"))["features"][0]["geometry"]
    rio = json.load(open(BASE / "gis" / "fase1_rio.geojson"))["features"][0]["geometry"]["coordinates"]
    cuyo = {f["properties"].get("nombre"): f["geometry"]["coordinates"] for f in
            json.load(open(BASE / "gis" / "PCH_Cuyocuyo_Sandia.geojson"))["features"] if f["geometry"]["type"] == "Point"}
    cap_i = (R["lon_cap"], R["lat_cap"]); cm_i = (R["lon_cm"], R["lat_cm"]); cap_c = tuple(cuyo["Bocatoma"][:2])
    pueblos = {"Cuyocuyo": (-69.54009, -14.47183), "Sandia": (-69.46691, -14.32315), "Limbani": (-69.68979, -14.14585),
               "Patambuco": (-69.60186, -14.35123), "Yanahuaya": (-69.18446, -14.28246)}

    def cercano(lon, lat, g):
        best, bp = 1e9, None
        for poly in anillos(g):
            for ring in poly:
                r = np.array(ring)
                x = (r[:, 0] - lon) * kx; y = (r[:, 1] - lat) * ky
                x0, y0, x1, y1 = x[:-1], y[:-1], x[1:], y[1:]
                dx, dy = x1 - x0, y1 - y0
                tt = np.clip(-(x0 * dx + y0 * dy) / np.maximum(dx * dx + dy * dy, 1e-12), 0, 1)
                px, py = x0 + tt * dx, y0 + tt * dy
                dd = np.hypot(px, py); i = int(np.argmin(dd))
                if dd[i] < best:
                    best, bp = dd[i], (lon + px[i] / kx, lat + py[i] / ky)
        return best, bp

    dP, pP = cercano(*cap_i, parque)
    dA, pA = cercano(*cap_i, amort)

    def poly_px(g, s):
        out = []
        for poly in anillos(g):
            out.append([[(P(*pt)[0] * s, P(*pt)[1] * s) for pt in ring] for ring in poly])
        return out

    def capa_poly(g, relleno, borde, ancho=2):
        def fn(d, s):
            for poly in poly_px(g, s):
                d.polygon(poly[0], fill=relleno, outline=borde, width=ancho * s)
                for hole in poly[1:]:
                    d.polygon(hole, fill=(0, 0, 0, 0))
        im = x2(fn)
        msk = Image.new("L", (W, H), 0)
        ImageDraw.Draw(msk).rectangle((X0, Y0, xmax, Y0 + 680), fill=255)
        out = Image.new("RGBA", (W, H), (0, 0, 0, 0)); out.paste(im, (0, 0), msk)
        return out

    L_amort = capa_poly(amort, (90, 200, 120, 38), (120, 220, 150, 200), 2)
    L_parque = capa_poly(parque, (60, 170, 95, 120), (130, 230, 160, 255), 2)
    L_paisaje = capa_poly(paisaje, (255, 186, 60, 110), (255, 200, 90, 255), 3)
    L_cuenca = capa_poly(cuenca, (70, 160, 230, 26), (110, 190, 245, 160), 2)

    def marco(d, s):
        d.rounded_rectangle((X0 * s, Y0 * s, xmax * s, (Y0 + 680) * s), radius=14 * s, outline=(90, 110, 130, 255), width=2 * s)
        d.line([(P(*c)[0] * s, P(*c)[1] * s) for c in rio], fill=(110, 180, 240, 200), width=3 * s)
        # escala 20 km
        x, y = X0 + 30, Y0 + 650
        d.line((x * s, y * s, (x + 20 * esc) * s, y * s), fill=(230, 235, 240, 255), width=3 * s)
        for xx in (x, x + 20 * esc):
            d.line((xx * s, (y - 8) * s, xx * s, (y + 8) * s), fill=(230, 235, 240, 255), width=3 * s)
    L_marco = x2(marco)
    tL = [L.s(i) for i in range(4)]

    def dibujar(t):
        c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        c.alpha_composite(L_marco)
        a_cu = vent(t, tL[2] - 0.5) * 0.9
        if a_cu > 0:
            c.alpha_composite(Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 0)), L_cuenca, a_cu))
        c.alpha_composite(L_paisaje)
        a_bs = vent(t, tL[3] - 0.3, f=0.9)
        if a_bs > 0:
            c.alpha_composite(Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 0)), L_amort, a_bs))
            c.alpha_composite(Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 0)), L_parque, a_bs))
        d = ImageDraw.Draw(c)
        d.text((X0 + 30, Y0 + 616), "20 km", font=F["xs"], fill=(230, 235, 240, 230))
        d.text((X0 + 24, Y0 + 18), "Provincias de Sandia y Carabaya (GEOCATMIN)", font=F["xs"], fill=(200, 210, 220, 220))
        for n, p in pueblos.items():
            x, y = P(*p)
            d.ellipse((x - 4, y - 4, x + 4, y + 4), fill=(230, 235, 240, 220))
            d.text((x + 8, y - 12), n, font=F["xs"], fill=(220, 228, 236, 220))
        # Cuyocuyo: punto que late, luego una X
        x, y = P(*cap_c)
        pul = 10 + 6 * math.sin(t * 6)
        d.ellipse((x - pul, y - pul, x + pul, y + pul), outline=col(ROJO, 0.9), width=3)
        d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=col(ROJO, 1))
        etiqueta(d, x, y, "Captación Cuyocuyo (descartada)", vent(t, 0.4), dx=50, dy=20)
        etiqueta(d, *P(-69.64, -14.46), "Paisaje Cultural Cuyocuyo", vent(t, 1.2), dx=-90, dy=60, c=AC2)
        ax = vent(t, tL[1] - 0.3)
        if ax > 0:
            r = 22
            d.line((x - r, y - r, x + r, y + r), fill=col(ROJO, ax), width=6)
            d.line((x - r, y + r, x + r, y - r), fill=col(ROJO, ax), width=6)
        # traslado al Inambari
        u = suave((t - tL[2]) / 2.5)
        if u > 0:
            xi, yi = P(*cap_i)
            pts = []
            for k in np.linspace(0, u, 40):
                xx = x + (xi - x) * k; yy = y + (yi - y) * k - math.sin(math.pi * k) * 90
                pts.append((xx, yy))
            d.line(pts, fill=col(AC2, 1), width=5)
            if u >= 0.98:
                flecha(d, pts[-3], pts[-1], AC2, 1, 5, 20)
        a_i = vent(t, tL[2] + 2.3)
        if a_i > 0:
            for p, n, dx, dy in ((cap_i, "Captación Inambari", -40, 60), (cm_i, "Casa de máquinas", 40, -60)):
                xx, yy = P(*p)
                d.ellipse((xx - 8, yy - 8, xx + 8, yy + 8), fill=col(AC, a_i), outline=col(BL, a_i), width=2)
            etiqueta(d, *P(*cap_i), "Captación Inambari", a_i, dx=-60, dy=50, c=AC)
            etiqueta(d, *P(-69.85, -14.25), "Cuenca Inambari en la toma", vent(t, tL[2] + 3), dx=-30, dy=60)
        # distancias al parque
        for (dist, pp, nom, t0) in ((dA, pA, "zona de amortiguamiento", tL[3] + 4.0), (dP, pP, "PN Bahuaja-Sonene", tL[3] + 1.5)):
            u2 = suave((t - t0) / 1.2)
            if u2 > 0:
                xa, ya = P(*cap_i); xb, yb = P(*pp)
                xe, ye = xa + (xb - xa) * u2, ya + (yb - ya) * u2
                d.line((xa, ya, xe, ye), fill=col(BL, 1), width=3)
                d.ellipse((xe - 5, ye - 5, xe + 5, ye + 5), fill=col(BL, 1))
                if u2 > 0.95:
                    txt = f"{f1(dist)} km a {nom}"
                    tx, ty = xa + 60, ya - (110 if "Bahuaja" in nom else 60)
                    tw = d.textlength(txt, font=F["s"])
                    d.rounded_rectangle((tx - 8, ty - 4, tx + tw + 10, ty + 30), radius=8, fill=(12, 18, 26, 210))
                    d.text((tx, ty), txt, font=F["s"], fill=(240, 245, 250, 255))
        etiqueta(d, *P(-69.55, -13.62), "Parque Nacional Bahuaja-Sonene", a_bs, dx=40, dy=-10, c=VERDE)
        DI = AL["distancias"]
        panel(d, 1290, 110, "Por qué se reubicó", [
            ("Toma Cuyocuyo en el Paisaje Cultural", "dentro", vent(t, 1.0), ROJO),
            ("Cuenca real en Cuyocuyo", "169 km²", vent(t, tL[1])),
            ("Cuenca supuesta en el avance", "410 km²", vent(t, tL[1] + 1.0)),
            ("Esquemas evaluados (Fase 3)", "51 222", vent(t, tL[2])),
            ("Cuenca del Inambari en la toma", "1 142 km²", vent(t, tL[2] + 3)),
            ("Toma Inambari al PN Bahuaja-Sonene", f"{f1(DI['Captación Inambari']['parque_BS'])} km", vent(t, tL[3] + 1.5), VERDE),
            ("Toma a la zona de amortiguamiento", f"{f1(DI['Captación Inambari']['amort_BS'])} km", vent(t, tL[3] + 4.0), VERDE),
            ("Casa de máquinas a la zona de amort.", f"{f1(DI['Casa de máquinas Inambari']['amort_BS'])} km", vent(t, tL[3] + 5.0), VERDE),
            ("Toma Inambari al Paisaje Cultural", f"{f1(DI['Captación Inambari']['paisaje_cuyocuyo'])} km", vent(t, tL[3] + 6.0)),
        ], 1.0, ancho=590)
        return c
    return dibujar


# ================================================================================================= B
def cap_B(L):
    # planta esquemática: el río corre de izquierda a derecha; la margen derecha queda abajo
    yr0, yr1 = 300, 560            # orillas (25 m → 260 px)
    xb = 1000                      # eje del barraje
    xv0, xv1 = 790, 950            # ventana de captación (12.4 m)
    ylim = 520                     # canal de limpia: franja junto a la margen derecha
    t = [L.s(i) for i in range(4)]

    def base(d, s):
        S = lambda *p: [v * s for v in p]
        # laderas
        d.rectangle(S(0, 150, W, yr0), fill=(46, 74, 56, 255))
        d.rectangle(S(0, yr1, W, 880), fill=(46, 74, 56, 255))
        d.rectangle(S(0, yr0, W, yr1), fill=(36, 92, 140, 255))
        # muros de encauzamiento
        d.rectangle(S(700, yr0 - 14, 1180, yr0), fill=(170, 176, 184, 255))
        d.rectangle(S(700, yr1, 1180, yr1 + 14), fill=(170, 176, 184, 255))
        # barraje (cresta)
        d.rectangle(S(xb - 10, yr0, xb + 10, ylim), fill=(205, 210, 216, 255))
        d.rectangle(S(xb + 10, yr0, xb + 120, ylim), fill=(70, 120, 160, 255))   # poza de disipación
        # canal de limpia y compuerta radial
        d.rectangle(S(xv0 - 30, ylim, xb + 120, yr1), fill=(32, 80, 124, 255))
        d.line(S(xv0 - 30, ylim, xb + 10, ylim), fill=(205, 210, 216, 255), width=6 * s)
        # ventana con rejilla
        d.rectangle(S(xv0, yr1, xv1, yr1 + 14), fill=(36, 92, 140, 255))
        for x in range(xv0 + 6, xv1, 12):
            d.line(S(x, yr1 - 2, x, yr1 + 16), fill=(220, 225, 230, 255), width=2 * s)
        # cámara de captación, compuertas y canal
        d.rectangle(S(xv0, yr1 + 14, xv1, yr1 + 90), fill=(40, 100, 150, 255), outline=(170, 176, 184, 255), width=3 * s)
        d.rectangle(S(xv1, yr1 + 30, 1500, yr1 + 75), fill=(40, 100, 150, 255), outline=(170, 176, 184, 255), width=3 * s)
        d.rectangle(S(1500, yr1 + 10, 1640, yr1 + 210), fill=(40, 100, 150, 255), outline=(170, 176, 184, 255), width=3 * s)
        for i in range(4):
            y = yr1 + 20 + i * 48
            d.line(S(1505, y + 44, 1635, y + 44), fill=(170, 176, 184, 255), width=2 * s)
        # escala de peces y orificio ecológico (margen izquierda)
        d.rectangle(S(900, yr0 - 70, 1110, yr0 - 14), fill=(40, 100, 150, 255), outline=(170, 176, 184, 255), width=3 * s)
        for x in range(925, 1110, 26):
            d.line(S(x, yr0 - 70, x, yr0 - 30), fill=(170, 176, 184, 255), width=3 * s)
        # norte y flujo
        d.text(S(60, 170), "N ↑", font=ImageFont.truetype(FD + "Inter-Bold.otf", 26 * s), fill=(220, 228, 236, 255))
    L_base = x2(base)
    P_rio = Particulas([(0, 430), (xb, 430), (W, 430)], 140, 160, 1, 55)
    P_capt = Particulas([(0, 500), (xv0 - 20, 520), ((xv0 + xv1) / 2, yr1 + 50), (xv1 + 40, yr1 + 52), (1500, yr1 + 52),
                         (1570, yr1 + 110), (1570, yr1 + 230)], 80, 150, 2, 7)
    P_eco = Particulas([(0, 330), (880, 320), (930, yr0 - 45), (1100, yr0 - 45), (1200, 330), (W, 340)], 26, 110, 3, 5)
    P_lim = Particulas([(500, 540), (xb + 120, 540), (W, 540)], 40, 220, 4, 6)

    def dibujar(tt):
        c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        c.alpha_composite(L_base)
        d = ImageDraw.Draw(c)
        # nivel levantado por el barraje: aguas arriba más oscuro
        if tt > t[1] - 0.3:
            a = vent(tt, t[1] - 0.3, f=1.0)
            d.rectangle((0, yr0, xb - 10, ylim), fill=col((20, 70, 120), 0.35 * a))
            d.text((420, 350), "remanso: +1.5 m", font=F["b"], fill=col(BL, a))
        P_rio.dibujar(d, tt, AGUA2, 1.0, 3)
        P_capt.dibujar(d, tt, (150, 230, 255), vent(tt, t[2] - 0.5), 3)
        P_eco.dibujar(d, tt, (120, 235, 160), 1.0, 3)
        u_lim = vent(tt, t[3] - 0.2, t[3] + 6.5, 0.8)
        P_lim.dibujar(d, tt, ARENA, u_lim, 4)
        # compuerta radial
        ang = 0.9 * u_lim
        cx, cy = xb + 10, yr1 - 20
        d.arc((cx - 40, cy - 40, cx + 40, cy + 40), 180 + math.degrees(ang) * 0, 180 + 90 - math.degrees(ang) * 0.5, fill=col(AC2, 1), width=5)
        # compuertas de admisión
        for i, y in enumerate((yr1 + 36, yr1 + 60)):
            d.rectangle((xv1 + 10, y - 10, xv1 + 22, y + 14), fill=col(AC2, 1))
        lab = [
            (xb, yr0 + 40, "Barraje fijo Creager, 1.5 m", vent(tt, t[1] - 0.3), 40, -150),
            ((xv0 + xv1) / 2, yr1, "Ventana 12.4 m con rejilla", vent(tt, t[2]), -420, 90),
            (xv1 + 16, yr1 + 50, f"2 compuertas {AL['eco']['b_comp']:.1f} × {AL['eco']['h_comp']:.1f} m", vent(tt, t[2] + 2.5), 30, 120),
            (1570, yr1 + 120, "Desarenador, 4 naves", vent(tt, t[2] + 4.5), 60, -40),
            (xb + 10, yr1 - 20, "Canal de limpia, compuerta radial", vent(tt, t[3]), -560, 170),
            (1000, yr0 - 45, "Orificio ecológico + escala de peces", vent(tt, 2.0), -420, -90),
            (1300, 430, "Rebose al río", vent(tt, t[3] + 3.5), 40, -100),
        ]
        for x, y, txt, a, dx, dy in lab:
            etiqueta(d, x, y, txt, a, dx, dy)
        d.text((40, 440), "río Inambari →", font=F["b"], fill=(230, 240, 250, 230))
        d.text((40, yr1 + 30), "margen derecha (Limbani)", font=F["s"], fill=(220, 230, 220, 230))
        d.text((40, yr0 - 44), "margen izquierda (Coasa)", font=F["s"], fill=(220, 230, 220, 230))
        panel(d, 1340, 650 - 300 - 250, "Ubicación de la toma", [
            ("Latitud, longitud", f"{R['lat_cap']:.4f}, {R['lon_cap']:.4f}", vent(tt, 0.6)),
            ("Distrito", "Limbani (Sandia)", vent(tt, 1.0)),
            ("Lecho del río", "1 263 m s.n.m.", vent(tt, 3.0)),
            ("Ancho del río", "25 m", vent(tt, t[1])),
            ("Caudal captado máx.", f"{f2(R['Qcap'])} m³/s", vent(tt, t[2] + 2.5), AC),
        ], 1.0, ancho=540)
        return c
    return dibujar


# ================================================================================================= C
def cap_C(L):
    fil = AL["eco"]["filas"]
    Qcap = R["Qcap"]
    t = [L.s(i) for i in range(5)]
    x0, y0, x1, y1 = 140, 170, 1280, 820
    qmax = 30.0
    Y = lambda q: y1 - (y1 - y0) * q / qmax
    bw = (x1 - x0) / 12

    def ejes(d, s):
        S = lambda *p: [v * s for v in p]
        for q in range(0, 31, 5):
            d.line(S(x0, Y(q), x1, Y(q)), fill=(60, 74, 90, 255), width=1 * s)
        d.line(S(x0, y0, x0, y1), fill=(170, 180, 190, 255), width=2 * s)
        d.line(S(x0, y1, x1, y1), fill=(170, 180, 190, 255), width=2 * s)
    L_ejes = x2(ejes)

    def dibujar(tt):
        c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        c.alpha_composite(L_ejes)
        d = ImageDraw.Draw(c)
        for q in range(0, 31, 5):
            d.text((x0 - 50, Y(q) - 12), f"{q}", font=F["xs"], fill=(200, 208, 218, 230))
        d.text((x0, y0 - 46), "Caudal del río Inambari en la toma (m³/s, escenario medio)", font=F["b"], fill=AC + (255,))
        for i, f in enumerate(fil):
            u = suave((tt - 0.6 - i * 0.25) / 0.8)
            xl = x0 + i * bw + 14; xr = xl + bw - 28
            d.text((xl + (xr - xl) / 2 - 18, y1 + 8), f["mes"], font=F["s"], fill=(220, 228, 236, 240))
            if u <= 0:
                continue
            capt, eco, vt = f["Qcapt"], f["Qeco"], f["vierte"]
            hl = 1.0
            if t[2] - 0.2 < tt < t[3] - 0.2 and f["vierte"] > 0.01:
                hl = 0.35
            yb = y1
            for q, cc, a in ((capt * u, AC, vent(tt, 0.6)), (eco * u, VERDE, 1), (vt * u, AGUA2, vent(tt, 0.6))):
                if q <= 0:
                    continue
                yt = Y((y1 - yb) / (y1 - y0) * qmax + q)
                d.rectangle((xl, yt, xr, yb), fill=col(cc, (0.9 if cc != VERDE else 1) * hl * a))
                yb = yt
        # línea de caudal de captación
        a = vent(tt, 2.0)
        for x in range(int(x0), int(x1), 24):
            d.line((x, Y(Qcap), x + 12, Y(Qcap)), fill=col(AC2, a), width=3)
        d.text((x1 - 330, Y(Qcap) - 34), f"capacidad de la toma {f2(Qcap)} m³/s", font=F["s"], fill=col(AC2, a))
        # leyenda
        ly = 190
        for txt, cc in (("Captado por la central", AC), ("Caudal ecológico (15 %)", VERDE), ("Vierte sobre el barraje", AGUA2)):
            d.rectangle((1330, ly, 1356, ly + 22), fill=cc + (255,))
            d.text((1370, ly - 2), txt, font=F["r"], fill=(230, 236, 242, 255))
            ly += 38
        # estiaje: llave
        a3 = vent(tt, t[2] - 0.2, t[3] - 0.2)
        if a3 > 0:
            xa = x0 + 4 * bw + 6; xb_ = x0 + 11 * bw - 6
            d.line((xa, Y(13), xb_, Y(13)), fill=col(VERDE, a3), width=3)
            d.text((xa + 40, Y(13) - 40), "may–nov: en el río queda sólo el ecológico", font=F["b"], fill=col(VERDE, a3))
        # esquema del tramo derivado
        a4 = vent(tt, t[3] - 0.2)
        if a4 > 0:
            yy = 340
            d.rounded_rectangle((1330, yy - 30, 1880, yy + 160), radius=14, fill=(12, 18, 26, int(200 * a4)))
            d.text((1350, yy - 18), "Tramo derivado", font=F["b"], fill=col(AC, a4))
            d.line((1370, yy + 70, 1840, yy + 70), fill=col(AGUA2, a4), width=6)
            d.line((1380, yy + 70, 1450, yy + 30, 1770, yy + 30, 1830, yy + 70), fill=col(AC, a4), width=4)
            d.text((1395, yy + 82), "toma", font=F["s"], fill=col(BL, a4))
            d.text((1745, yy + 82), "descarga", font=F["s"], fill=col(BL, a4))
            d.text((1505, yy + 112), "2 977 m de río con Qeco", font=F["s"], fill=col(VERDE, a4))
            d.text((1520, yy + 36), "canal + tubería", font=F["xs"], fill=col(BL, a4))
        panel(d, 1330, 560, "Norma y control", [
            ("R.J. 267-2019-ANA", "15 % Qmedio mensual", vent(tt, t[1])),
            ("Rango del ecológico", "0.76 – 4.20 m³/s", vent(tt, t[1] + 3), VERDE),
            ("Medición", "diaria, 2 estaciones", vent(tt, t[4])),
            ("Método definitivo (EIA-sd)", "simulación de hábitat", vent(tt, t[4] + 1), AC2),
        ], 1.0, ancho=550)
        return c
    return dibujar


# ================================================================================================= D
def cap_D(L):
    t = [L.s(i) for i in range(4)]
    niveles = [("Automático", "PLC de la toma: nivel de la cámara de carga", "y caudal ecológico"),
               ("Remoto", "SCADA en la casa de máquinas", "por fibra óptica a lo largo del canal"),
               ("Local manual", "volante y pulsadores junto al equipo", "funciona aunque falle todo lo demás")]
    # corte de la compuerta con ranuras de ataguía
    gx, gy0, gy1 = 1480, 300, 620     # compuerta
    sx = 1340                          # ranura de ataguía (aguas arriba)
    nv = 6

    def dibujar(tt):
        c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(c)
        # --- tres niveles de control
        for i, (n, l1, l2) in enumerate(niveles):
            a = vent(tt, 0.6 + i * 0.3)
            act = 0.45 + 0.55 * vent(tt, t[0] + [8.6, 4.2, 1.6][i], t[1], 0.4)
            y = 140 + i * 150
            d.rounded_rectangle((70, y, 840, y + 124), radius=16, fill=(12, 18, 26, int(200 * a)),
                                outline=col(AC2 if act > 0.9 else (90, 110, 130), a), width=3)
            d.text((96, y + 14), n, font=F["t"], fill=col(AC if act > 0.9 else BL, a))
            d.text((96, y + 58), l1, font=F["r"], fill=col((220, 228, 236), a * act))
            d.text((96, y + 88), l2, font=F["s"], fill=col((190, 200, 212), a * act))
        d.text((70, 600), "Respaldo: baterías y grupo electrógeno", font=F["s"], fill=col(BL, vent(tt, 4)))
        d.text((70, 632), "Enclavamientos: sirena antes de abrir la limpia", font=F["s"], fill=col(BL, vent(tt, 6)))
        # --- corte de la compuerta
        a2 = vent(tt, t[1] - 0.6)
        if a2 > 0:
            d.text((1000, 140), "Corte de una compuerta de admisión", font=F["b"], fill=col(AC, a2))
            d.rectangle((960, gy1, 1860, gy1 + 30), fill=col((150, 156, 164), a2))       # solera
            for xx in (sx - 12, sx + 12):
                d.rectangle((xx - 6, 200, xx + 6, gy1), fill=col((90, 96, 104), a2))   # ranuras
            d.rectangle((gx - 10, 200, gx + 10, gy1), fill=col((90, 96, 104), a2))
            u = suave((tt - t[1] - 1.5) / 6.0)            # bajada de vigas
            nbaj = u * nv
            dren = suave((tt - t[1] - 7.5) / 2.5)
            # agua aguas arriba (siempre) y entre ataguía y compuerta (se drena)
            d.rectangle((960, 260, sx - 12, gy1), fill=col((40, 110, 170), a2 * 0.9))
            hgap = (gy1 - 260) * (1 - dren)
            d.rectangle((sx + 18, gy1 - hgap, gx - 10, gy1), fill=col((40, 110, 170), a2 * 0.9))
            # compuerta (cerrada)
            d.rectangle((gx - 8, 250, gx + 8, gy1), fill=col(AC2, a2))
            d.rectangle((gx + 20, gy1 - 40, 1860, gy1), fill=col((40, 110, 170), a2 * 0.4))
            # vigas
            hv = (gy1 - 230) / nv
            for k in range(nv):
                frac = min(1.0, max(0.0, nbaj - k))
                if frac <= 0:
                    continue
                ytop_final = gy1 - (k + 1) * hv
                ytop = 140 + (ytop_final - 140) * suave(frac)
                d.rectangle((sx - 14, ytop + 2, sx + 14, ytop + hv - 2), fill=col((210, 170, 110), a2), outline=col((90, 60, 30), a2))
            # tecle
            d.line((sx, 120, sx, 140 + (gy1 - 140) * 0.05), fill=col(BL, a2 * (1 - dren)), width=2)
            d.text((sx - 120, 640 + 30), "vigas de ataguía", font=F["s"], fill=col(BL, a2))
            d.text((gx - 60, 640 + 30), "compuerta", font=F["s"], fill=col(BL, a2))
            d.text((1000, 220), "río", font=F["s"], fill=col(BL, a2))
            if dren > 0.8:
                a3 = vent(tt, t[1] + 10.0)
                d.text((sx + 24, gy1 - 100), "en seco", font=F["b"], fill=col(VERDE, a3))
                # candado y tarjeta
                lx, ly = gx + 60, 330
                d.rounded_rectangle((lx, ly, lx + 46, ly + 40), radius=6, fill=col(ROJO, a3))
                d.arc((lx + 8, ly - 26, lx + 38, ly + 10), 180, 360, fill=col(ROJO, a3), width=6)
                d.rounded_rectangle((lx + 60, ly - 4, lx + 270, ly + 50), radius=6, fill=col((250, 220, 90), a3))
                d.text((lx + 72, ly + 8), "BLOQUEADO", font=F["b"], fill=col((40, 30, 10), a3))
        # --- qué sigue generando
        a4 = vent(tt, t[2] - 0.3)
        filas = [("Una compuerta de admisión", "sigue con la otra"), ("Una nave del desarenador", "sigue con 3 naves"),
                 ("Un grupo turbina-generador", "sigue con el otro grupo")]
        for i, (a_, b_) in enumerate(filas):
            aa = vent(tt, t[2] - 0.3 + i * 0.8) * (1 - vent(tt, t[3] - 0.3, f=0.4) * 0.0)
            y = 720 + i * 0  # placeholder
        if a4 > 0:
            x0 = 70
            for i, (a_, b_) in enumerate(filas):
                aa = vent(tt, t[2] - 0.3 + i * 0.8)
                y = 690 + i * 44
                d.ellipse((x0, y + 4, x0 + 26, y + 30), fill=col(VERDE, aa))
                d.line((x0 + 6, y + 17, x0 + 12, y + 24, x0 + 21, y + 10), fill=col((12, 18, 26), aa), width=4)
                d.text((x0 + 40, y), a_, font=F["r"], fill=col(BL, aa))
                d.text((x0 + 400, y), b_, font=F["r"], fill=col(VERDE, aa))
        # --- calendario
        a5 = vent(tt, t[3] - 0.3)
        if a5 > 0:
            meses = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Set", "Oct", "Nov", "Dic"]
            x0, y0, w = 960, 700, 74
            d.text((x0, y0 - 40), "Calendario de mantenimiento", font=F["b"], fill=col(AC, a5))
            for i, m in enumerate(meses):
                xx = x0 + i * w
                nave = m in AL["eco"]["meses_mant_naves"]
                paro = m == AL["eco"]["mes_paro"]
                cc = ROJO if paro else (VERDE if nave else (60, 74, 90))
                d.rounded_rectangle((xx, y0, xx + w - 6, y0 + 60), radius=8, fill=col(cc, a5 * (0.9 if nave or paro else 0.6)))
                d.text((xx + 14, y0 + 16), m, font=F["s"], fill=col(BL, a5))
            d.rectangle((x0, y0 + 80, x0 + 24, y0 + 100), fill=col(VERDE, a5))
            d.text((x0 + 34, y0 + 76), "naves y compuertas sin perder energía", font=F["s"], fill=col(BL, a5))
            d.rectangle((x0 + 470, y0 + 80, x0 + 494, y0 + 100), fill=col(ROJO, a5))
            d.text((x0 + 504, y0 + 76), "parada: canal y tubería (5 a 7 días)", font=F["s"], fill=col(BL, a5))
        return c
    return dibujar


# ================================================================================================= E
def cap_E(L):
    t = [L.s(i) for i in range(7)]
    CO = AL["conduccion"]; TU = AL["tuberia"]; CA = AL["casa"]

    def perfil(y0, sub):
        """Perfil esquemático: ladera de la toma (izq.) al río (der.)."""
        def fn(d, s):
            S = lambda *p: [v * s for v in p]
            pts = [(60, y0 + 40), (300, y0 + 30), (560, y0 + 50), (700, y0 + 70), (760, y0 + 150), (880, y0 + 270), (1000, y0 + 290)]
            d.polygon(S(*sum(pts, ()), 1000, y0 + 330, 60, y0 + 330), fill=(58, 82, 62, 255))
            d.line(S(*sum(pts, ())), fill=(110, 150, 110, 255), width=3 * s)
            d.rectangle(S(960, y0 + 282, 1000, y0 + 296), fill=(36, 92, 140, 255))
            if sub:
                d.line(S(80, y0 + 70, 700, y0 + 95), fill=(150, 160, 170, 255), width=14 * s)    # túnel
                d.line(S(700, y0 + 95, 860, y0 + 280), fill=(150, 160, 170, 255), width=12 * s)  # pique
                d.rectangle(S(800, y0 + 250, 900, y0 + 310), fill=(150, 160, 170, 255))       # caverna
                d.line(S(900, y0 + 300, 975, y0 + 290), fill=(150, 160, 170, 255), width=10 * s)
                d.line(S(700, y0 + 95, 700, y0 + 20), fill=(150, 160, 170, 255), width=10 * s)   # chimenea
            else:
                d.line(S(80, y0 + 36, 300, y0 + 26, 560, y0 + 46, 690, y0 + 64), fill=(200, 205, 212, 255), width=10 * s)  # canal
                d.line(S(700, y0 + 66, 760, y0 + 146, 880, y0 + 266), fill=(200, 205, 212, 255), width=9 * s)           # tubería
                d.rectangle(S(880, y0 + 246, 950, y0 + 286), fill=(200, 205, 212, 255))
        return x2(fn)
    YA, YB = 140, 500
    L_ext, L_sub = perfil(YA, False), perfil(YB, True)
    P_ext = Particulas([(80, YA + 36), (300, YA + 26), (560, YA + 46), (690, YA + 64), (760, YA + 146), (880, YA + 266), (915, YA + 270), (975, YA + 288)], 50, 140, 5, 1.5)
    P_sub = Particulas([(80, YB + 70), (700, YB + 95), (860, YB + 280), (900, YB + 300), (975, YB + 290)], 50, 140, 6, 1.5)
    M = lambda v: v / 1e6

    def dibujar(tt):
        c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        a_ext = 1.0
        a_sub = vent(tt, 1.0, f=0.8)
        c.alpha_composite(L_ext)
        if a_sub > 0:
            c.alpha_composite(Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 0)), L_sub, a_sub))
        d = ImageDraw.Draw(c)
        P_ext.dibujar(d, tt, AGUA2, a_ext, 3)
        P_sub.dibujar(d, tt, AGUA2, a_sub, 3)
        d.text((70, YA - 36), "Diseño: canal en ladera, tubería a la intemperie, casa exterior", font=F["b"], fill=AC + (255,))
        d.text((70, YB - 36), "Alternativa: túnel, pique y casa en caverna (como San Gabán II)", font=F["b"], fill=col(AC2, a_sub))
        etiqueta(d, 300, YA + 26, "canal 2.44 km", vent(tt, t[1]), 20, 50)
        etiqueta(d, 400, YB + 78, f"túnel {f0(CO['L_tunel'])} m", vent(tt, t[1]), 20, -60)
        etiqueta(d, 790, YB + 190, "pique blindado", vent(tt, t[2]), 40, -40)
        etiqueta(d, 850, YB + 280, "caverna", vent(tt, t[2] + 2.5), -160, -30)
        etiqueta(d, 700, YB + 30, "chimenea", vent(tt, t[1] + 2), 30, -20)
        # crecidas junto a la casa exterior
        a6 = vent(tt, t[5] - 0.3)
        if a6 > 0:
            for z, cc in ((CA["z_piso"], BL), (CA["z_Q500"], AGUA2), (CA["z_Q100"], AGUA)):
                y = YA + 292 - (z - 1021.0) * 14
                d.line((850, y, 1000, y), fill=col(cc, a6), width=3)
            d.rounded_rectangle((1010, YA + 140, 1160, YA + 236), radius=10, fill=(12, 18, 26, int(220 * a6)))
            for i, (txt, cc) in enumerate(((f"piso {f1(CA['z_piso'])}", BL), (f"Q500 {f1(CA['z_Q500'])}", AGUA2), (f"Q100 {f1(CA['z_Q100'])}", AGUA))):
                d.text((1022, YA + 148 + i * 28), txt, font=F["xs"], fill=col(cc, a6))
        # --- costos (MUS$, roca media)
        a1 = vent(tt, t[1] - 0.3)
        gx0, gy0 = 1170, 150
        d.text((gx0, gy0 - 40), "Costo directo (millones de US$, roca media)", font=F["b"], fill=col(AC, a1))
        filas = [("Conducción", CO["C_canal"], CO["C_tunel"]["media"], t[1]),
                 ("Tubería forzada", TU["C_exterior"], TU["C_pique"]["media"], t[2]),
                 ("Casa (adicional)", 0.0, CA["C_extra"]["media"], t[2] + 2.5)]
        esc = 25.0
        for i, (n, ce, cs, t0) in enumerate(filas):
            a = vent(tt, t0 - 0.3); u = suave((tt - t0) / 1.0)
            if a <= 0:
                continue
            y = gy0 + 20 + i * 120
            d.text((gx0, y), n, font=F["r"], fill=col(BL, a))
            d.rectangle((gx0, y + 36, gx0 + M(ce) * esc * u + 2, y + 62), fill=col(AC, a))
            d.text((gx0 + M(ce) * esc * u + 10, y + 36), f2(M(ce)), font=F["s"], fill=col(AC, a))
            d.rectangle((gx0, y + 68, gx0 + M(cs) * esc * u + 2, y + 94), fill=col(AC2, a))
            d.text((gx0 + M(cs) * esc * u + 10, y + 68), f2(M(cs)), font=F["s"], fill=col(AC2, a))
        a3 = vent(tt, t[3] - 0.3)
        if a3 > 0:
            y = 540
            d.rounded_rectangle((gx0, y, gx0 + 700, y + 150), radius=16, fill=(12, 18, 26, int(210 * a3)))
            d.text((gx0 + 30, y + 14), f"+{CO['dInv_todo'] / CO['Inv_total'] * 100:.0f} %", font=F["big"], fill=col(AC2, a3))
            d.text((gx0 + 30, y + 112), "inversión", font=F["s"], fill=col(BL, a3))
            d.text((gx0 + 380, y + 14), f"+{CO['gan_E'] / R['E_an'] * 100:.1f} %", font=F["big"], fill=col(VERDE, a3))
            d.text((gx0 + 380, y + 112), "energía", font=F["s"], fill=col(BL, a3))
        a5 = vent(tt, t[4] - 0.3)
        panel(d, gx0, 705, "San Gabán II frente a esta central", [
            ("Potencia", "110 MW  vs  20 MW", a5),
            ("Salto neto", "644 m  vs  233 m", a5)], a5, ancho=700) if a5 > 0 and tt < t[6] - 0.3 else None
        a7 = vent(tt, t[6] - 0.3)
        if a7 > 0:
            d.rounded_rectangle((gx0, 705, gx0 + 700, 850), radius=16, fill=(12, 18, 26, int(220 * a7)), outline=col(VERDE, a7), width=3)
            d.text((gx0 + 28, 720), "Decisión: se queda afuera", font=F["t"], fill=col(VERDE, a7))
            d.text((gx0 + 28, 768), "+ canal cubierto en laderas empinadas", font=F["r"], fill=col(BL, a7))
            d.text((gx0 + 28, 804), "+ drenes, anclajes en roca, válvula automática", font=F["r"], fill=col(BL, a7))
        return c
    return dibujar


CAPS = {"A": cap_A, "B": cap_B, "C": cap_C, "D": cap_D, "E": cap_E}


def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--narr", default="/mnt/project-files/cuyocuyo/animaciones/narracion_audios")
    ap.add_argument("--sal", default=str(BASE.parent / "17_ANIMACIONES" / "capitulos_extra"))
    ap.add_argument("--caps", nargs="*", default=list(CAPS))
    ap.add_argument("--foto", type=float, default=None, help="sólo una imagen en ese segundo")
    a = ap.parse_args()
    narr, sal = Path(a.narr), Path(a.sal)
    sal.mkdir(parents=True, exist_ok=True)
    for k in a.caps:
        words = json.load(open(narr / f"n{k}_words.json"))
        T = oraciones(words)
        assert len(T) == len(SUBS[k]), (k, len(T), len(SUBS[k]))
        D = OFF + dur(narr / f"n{k}.mp3") + COLA
        Lz = Lienzo(k, D, T)
        fn = CAPS[k](Lz)
        if a.foto is not None:
            Lz.frame(a.foto, fn(a.foto)).save(sal / f"foto_{k}_{a.foto:g}.png")
            continue
        n = int(round(D * FPS))
        out = sal / f"cap{k}.mp4"
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                              "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-g", "48", str(out)],
                             stdin=subprocess.PIPE)
        for i in range(n):
            tt = i / FPS
            p.stdin.write(Lz.frame(tt, fn(tt)).tobytes())
        p.stdin.close(); p.wait()
        print(k, f"{D:.2f} s", n, "cuadros ->", out, flush=True)


if __name__ == "__main__":
    main()
