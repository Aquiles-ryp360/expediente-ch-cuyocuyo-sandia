"""Rótulos sobre el video (PIL): título del capítulo, subtítulo explicativo, panel de datos, etiquetas
ancladas a puntos 3D, barra de avance por capítulos, gráficos pequeños y tarjetas de título."""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FD = "/usr/share/fonts/opentype/inter/"
ACENTO = (64, 170, 230)
ACENTO2 = (255, 186, 60)
BLANCO = (245, 247, 250)


class HUD:
    def __init__(self, W, H):
        self.W, self.H = W, H
        self.k = k = W / 1920
        f = lambda n, s: ImageFont.truetype(FD + n, max(8, int(round(s * k))))
        self.f_cap = f("Inter-Bold.otf", 40)
        self.f_capn = f("InterDisplay-Black.otf", 40) if True else None
        self.f_txt = f("Inter-Medium.otf", 33)
        self.f_pan_t = f("Inter-Bold.otf", 27)
        self.f_pan = f("Inter-Regular.otf", 25)
        self.f_pan_v = f("Inter-SemiBold.otf", 25)
        self.f_lab = f("Inter-SemiBold.otf", 24)
        self.f_marca = f("Inter-SemiBold.otf", 22)
        self.f_peq = f("Inter-Medium.otf", 19)
        self.f_tit = f("InterDisplay-Black.otf", 92)
        self.f_sub = f("Inter-Medium.otf", 38)
        self.f_g = f("Inter-Medium.otf", 20)

    # ---------------------------------------------------------------------------------------------
    def _caja(self, d, xy, r, a):
        d.rounded_rectangle(xy, radius=int(r * self.k), fill=(12, 18, 26, int(190 * a)))

    def componer(self, img, cuadro):
        """img: H×W×3 uint8; cuadro: dict con las capas a dibujar (cada una con su opacidad 'a')."""
        k, W, H = self.k, self.W, self.H
        base = Image.fromarray(img).convert("RGBA")
        if cuadro.get("negro", 0) > 0:
            base = Image.blend(base, Image.new("RGBA", (W, H), (0, 0, 0, 255)), min(1, cuadro["negro"]))
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        if cuadro.get("viñeta", True):
            self._vineta(ov)
            d = ImageDraw.Draw(ov)
        for e in cuadro.get("etiquetas", []):
            self._etiqueta(d, *e)
        if cuadro.get("capitulo"):
            self._capitulo(d, *cuadro["capitulo"])
        if cuadro.get("marca", True):
            t = "PCH Inambari–Limbani  ·  20 MW  ·  Puno, Perú"
            w = d.textlength(t, font=self.f_marca)
            d.text((W - w - 40 * k, 34 * k), t, font=self.f_marca, fill=(235, 240, 245, 210))
        if cuadro.get("panel"):
            self._panel(d, *cuadro["panel"])
        if cuadro.get("grafico"):
            g, a = cuadro["grafico"]
            gi = g(self).convert("RGBA")
            if a < 1:
                al = np.asarray(gi)[..., 3].astype(np.float32) * a
                gi.putalpha(Image.fromarray(al.astype(np.uint8)))
            pos = cuadro.get("grafico_pos", "izq")
            x = int(40 * k) if pos == "izq" else W - gi.width - int(40 * k)
            y = int(150 * k)
            ov.alpha_composite(gi, (x, y))
            d = ImageDraw.Draw(ov)
        if cuadro.get("texto"):
            self._texto(d, *cuadro["texto"])
        if cuadro.get("avance"):
            self._avance(d, *cuadro["avance"])
        if cuadro.get("titulo"):
            self._titulo(ov, *cuadro["titulo"])
        out = Image.alpha_composite(base, ov)
        if cuadro.get("fundido", 0) > 0:
            out = Image.blend(out, Image.new("RGBA", (W, H), (0, 0, 0, 255)), min(1, cuadro["fundido"]))
        return np.asarray(out.convert("RGB"))

    # ---------------------------------------------------------------------------------------------
    def _vineta(self, ov):
        W, H = self.W, self.H
        g = Image.new("L", (1, 256))
        for i in range(256):
            g.putpixel((0, i), int(150 * max(0, (i - 150) / 105) ** 1.6))
        g = g.resize((W, int(H * 0.36)))
        capa = Image.new("RGBA", (W, int(H * 0.36)), (0, 0, 0, 0)); capa.putalpha(g)
        ov.alpha_composite(capa, (0, H - capa.height))
        g2 = g.transpose(Image.FLIP_TOP_BOTTOM).resize((W, int(H * 0.2)))
        capa2 = Image.new("RGBA", (W, int(H * 0.2)), (0, 0, 0, 0)); capa2.putalpha(g2.point(lambda v: int(v * 0.8)))
        ov.alpha_composite(capa2, (0, 0))

    def _capitulo(self, d, num, titulo, a):
        k = self.k
        x, y = 40 * k, 30 * k
        A = int(255 * a)
        d.rectangle((x, y + 4 * k, x + 8 * k, y + 52 * k), fill=ACENTO + (A,))
        d.text((x + 24 * k, y), f"{num:02d}", font=self.f_cap, fill=ACENTO + (A,))
        w = d.textlength(f"{num:02d}", font=self.f_cap)
        d.text((x + 24 * k + w + 18 * k, y), titulo, font=self.f_cap, fill=BLANCO + (A,))

    def _texto(self, d, lineas, a):
        if a <= 0.01 or not lineas:
            return
        k, W, H = self.k, self.W, self.H
        lh = 46 * k
        ws = [d.textlength(l, font=self.f_txt) for l in lineas]
        bw = max(ws) + 64 * k; bh = lh * len(lineas) + 36 * k
        x0 = (W - bw) / 2; y0 = H - 92 * k - bh
        self._caja(d, (x0, y0, x0 + bw, y0 + bh), 18, a)
        d.rectangle((x0, y0 + 16 * k, x0 + 6 * k, y0 + bh - 16 * k), fill=ACENTO2 + (int(255 * a),))
        for i, l in enumerate(lineas):
            d.text((x0 + 32 * k, y0 + 16 * k + i * lh), l, font=self.f_txt, fill=BLANCO + (int(255 * a),))

    def _panel(self, d, titulo, filas, a):
        if a <= 0.01:
            return
        k, W = self.k, self.W
        lh = 38 * k
        wl = max(d.textlength(f, font=self.f_pan) for f, _ in filas)
        wv = max(d.textlength(v, font=self.f_pan_v) for _, v in filas)
        bw = max(wl + wv + 70 * k, d.textlength(titulo, font=self.f_pan_t) + 48 * k)
        bh = 70 * k + lh * len(filas)
        x0 = W - bw - 40 * k; y0 = 100 * k
        self._caja(d, (x0, y0, x0 + bw, y0 + bh), 16, a)
        A = int(255 * a)
        d.text((x0 + 24 * k, y0 + 18 * k), titulo, font=self.f_pan_t, fill=ACENTO + (A,))
        d.line((x0 + 24 * k, y0 + 58 * k, x0 + bw - 24 * k, y0 + 58 * k), fill=(255, 255, 255, int(70 * a)), width=max(1, int(2 * k)))
        for i, (f, v) in enumerate(filas):
            yy = y0 + 66 * k + i * lh
            d.text((x0 + 24 * k, yy), f, font=self.f_pan, fill=(200, 208, 218, A))
            wvv = d.textlength(v, font=self.f_pan_v)
            d.text((x0 + bw - 24 * k - wvv, yy), v, font=self.f_pan_v, fill=BLANCO + (A,))

    def _etiqueta(self, d, px, texto, a, lado=1, alto=1.0):
        """px = (x, y, w) del punto proyectado; la etiqueta se dibuja arriba con una línea guía."""
        x, y, w = px
        if w <= 0 or a <= 0.01 or not (-50 < x < self.W + 50 and -50 < y < self.H + 50):
            return
        k = self.k; A = int(255 * a)
        h = 70 * k * alto
        tx, ty = x + lado * 28 * k, y - h
        tw = d.textlength(texto, font=self.f_lab)
        bx0 = tx if lado > 0 else tx - tw - 28 * k
        d.line((x, y, tx, ty + 18 * k), fill=(255, 255, 255, int(220 * a)), width=max(1, int(2 * k)))
        r = 6 * k
        d.ellipse((x - r, y - r, x + r, y + r), fill=ACENTO2 + (A,), outline=(255, 255, 255, A), width=max(1, int(2 * k)))
        d.rounded_rectangle((bx0, ty, bx0 + tw + 28 * k, ty + 38 * k), radius=int(10 * k), fill=(12, 18, 26, int(200 * a)))
        d.text((bx0 + 14 * k, ty + 5 * k), texto, font=self.f_lab, fill=BLANCO + (A,))

    def _avance(self, d, caps, i_cap, frac):
        k, W, H = self.k, self.W, self.H
        y = H - 34 * k; x0 = 40 * k; x1 = W - 40 * k
        tot = sum(c[1] for c in caps)
        x = x0
        for i, (nombre, dur) in enumerate(caps):
            w = (x1 - x0) * dur / tot - 4 * k
            d.rounded_rectangle((x, y, x + w, y + 8 * k), radius=int(4 * k), fill=(255, 255, 255, 60))
            if i < i_cap:
                d.rounded_rectangle((x, y, x + w, y + 8 * k), radius=int(4 * k), fill=ACENTO + (200,))
            elif i == i_cap:
                d.rounded_rectangle((x, y, x + max(w * frac, 8 * k), y + 8 * k), radius=int(4 * k), fill=ACENTO2 + (235,))
                tw = d.textlength(nombre, font=self.f_peq)
                d.text((min(x, x1 - tw), y - 28 * k), nombre, font=self.f_peq, fill=(235, 240, 245, 220))
            x += w + 4 * k

    def _titulo(self, ov, lineas, a, yfr=0.40):
        if a <= 0.01:
            return
        d = ImageDraw.Draw(ov)
        k, W, H = self.k, self.W, self.H
        A = int(255 * a)
        tit, sub = lineas[0], lineas[1:]
        tw = d.textlength(tit, font=self.f_tit)
        yc = H * yfr
        d.text(((W - tw) / 2, yc - 70 * k), tit, font=self.f_tit, fill=BLANCO + (A,))
        d.rectangle((W / 2 - 80 * k, yc + 52 * k, W / 2 + 80 * k, yc + 58 * k), fill=ACENTO2 + (A,))
        for i, s in enumerate(sub):
            sw = d.textlength(s, font=self.f_sub)
            d.text(((W - sw) / 2, yc + 82 * k + i * 54 * k), s, font=self.f_sub, fill=(225, 232, 240, A))


# ---- gráficos pequeños (devuelven una imagen RGBA) -------------------------------------------------
def _lienzo(h, w, hgt, titulo):
    k = h.k
    im = Image.new("RGBA", (int(w * k), int(hgt * k)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, im.width - 1, im.height - 1), radius=int(16 * k), fill=(12, 18, 26, 195))
    d.text((22 * k, 16 * k), titulo, font=h.f_pan_t, fill=ACENTO + (255,))
    return im, d, k


def g_seccion_canal(R, EC):
    """Sección transversal del canal con el tirante."""
    def f(h):
        im, d, k = _lienzo(h, 520, 380, "Sección del canal")
        b, H, y, t = R["b_c"], R["H_canal"], R["yc"], EC["canal"]["t"]
        s = 75 * k; ox = im.width / 2; oy = im.height - 70 * k
        X = lambda v: ox + v * s; Y = lambda v: oy - v * s
        d.polygon([(X(-b / 2), Y(0)), (X(b / 2), Y(0)), (X(b / 2), Y(y)), (X(-b / 2), Y(y))], fill=(70, 150, 210, 230))
        gris = (190, 190, 185, 255)
        d.rectangle((X(-b / 2 - t), Y(0), X(b / 2 + t), Y(-t)), fill=gris)
        d.rectangle((X(-b / 2 - t), Y(H), X(-b / 2), Y(-t)), fill=gris)
        d.rectangle((X(b / 2), Y(H), X(b / 2 + t), Y(-t)), fill=gris)
        c = (235, 240, 245, 255)
        d.line((X(-b / 2), Y(-t) + 22 * k, X(b / 2), Y(-t) + 22 * k), fill=c, width=2)
        tb = f"b = {b:.2f} m"; d.text((ox - d.textlength(tb, font=h.f_g) / 2, Y(-t) + 26 * k), tb, font=h.f_g, fill=c)
        d.text((X(b / 2 + t) + 12 * k, Y(H) - 10 * k), f"H = {H:.2f} m", font=h.f_g, fill=c)
        d.text((X(b / 2 + t) + 12 * k, Y(y) - 10 * k), f"y = {y:.2f} m", font=h.f_g, fill=(130, 200, 250, 255))
        return im
    return f


def g_presion(R, frac_fn):
    """Línea piezométrica / presión a lo largo de la tubería: crece con la caída. frac_fn() da el avance."""
    def f(h):
        im, d, k = _lienzo(h, 560, 380, "Presión en la tubería forzada")
        x0, x1 = 80 * k, im.width - 30 * k; y0, y1 = im.height - 60 * k, 80 * k
        pmax = 30.0
        c = (235, 240, 245, 255)
        d.line((x0, y0, x1, y0), fill=c, width=2); d.line((x0, y0, x0, y1), fill=c, width=2)
        for p in (0, 10, 20, 30):
            yy = y0 - (y0 - y1) * p / pmax
            d.line((x0 - 6 * k, yy, x0, yy), fill=c, width=2)
            d.text((x0 - 48 * k, yy - 11 * k), f"{p}", font=h.f_g, fill=c)
        d.text((x0 + 8 * k, y1 - 6 * k), "bar", font=h.f_g, fill=c)
        d.text((x1 - 150 * k, y0 + 12 * k), "longitud →", font=h.f_g, fill=c)
        Hb = R["Hb"]; dH = R["dH"]
        fr = frac_fn()
        n = 60
        pts = []
        for i in range(n + 1):
            s = i / n
            if s > fr:
                break
            p = (Hb * s) * 9.81 * 1000 / 1e5
            pts.append((x0 + (x1 - x0) * s, y0 - (y0 - y1) * p / pmax))
        if len(pts) > 1:
            d.line(pts, fill=(120, 200, 255, 255), width=max(2, int(4 * k)))
        # golpe de ariete (envolvente)
        if fr >= 0.999:
            pts2 = [(x0 + (x1 - x0) * s, y0 - (y0 - y1) * ((Hb * s + dH * s) * 9.81e3 / 1e5) / pmax) for s in np.linspace(0, 1, 30)]
            d.line(pts2, fill=ACENTO2 + (255,), width=max(2, int(3 * k)))
            d.text((x0 + 14 * k, y1 + 24 * k), f"con golpe de ariete: {(Hb + dH) * 9.81e3 / 1e5:.1f} bar", font=h.f_g, fill=ACENTO2 + (255,))
        pf = Hb * fr * 9.81e3 / 1e5
        d.text((x0 + 14 * k, y1 + 50 * k), f"estática: {pf:.1f} bar", font=h.f_g, fill=(120, 200, 255, 255))
        return im
    return f


def g_energia(R):
    """Del agua a la red: potencia hidráulica bruta → pérdidas → potencia eléctrica."""
    def f(h):
        im, d, k = _lienzo(h, 600, 400, "Del agua a la red (por grupo y total)")
        Q, Hb, Hn = R["Qd"], R["Hb"], R["Hn"]
        P_b = 9.81 * Q * Hb / 1000
        P_n = 9.81 * Q * Hn / 1000
        P_t = P_n * R["eta_t"]
        P_e = R["Pe"] / 1000
        filas = [("Potencia del salto bruto", P_b), ("tras pérdidas en tubería", P_n), ("en el eje de las turbinas", P_t),
                 ("eléctrica en bornes", P_e)]
        x0 = 30 * k; wmax = im.width - 60 * k
        for i, (n, v) in enumerate(filas):
            y = 82 * k + i * 76 * k
            w = wmax * v / P_b
            col = [(90, 160, 220), (90, 175, 205), (110, 190, 160), ACENTO2][i]
            d.rounded_rectangle((x0, y + 30 * k, x0 + w, y + 58 * k), radius=int(6 * k), fill=col + (255,))
            d.text((x0, y), n, font=h.f_g, fill=(220, 226, 234, 255))
            t = f"{v:,.1f} MW".replace(",", " ")
            d.text((x0 + w - d.textlength(t, font=h.f_g) - 8 * k, y + 32 * k), t, font=h.f_g, fill=(15, 20, 28, 255))
        return im
    return f
