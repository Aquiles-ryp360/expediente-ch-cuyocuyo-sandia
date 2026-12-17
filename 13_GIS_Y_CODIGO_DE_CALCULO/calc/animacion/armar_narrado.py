#!/usr/bin/env python3
"""Arma el video narrado completo de la central Inambari–Limbani (versión 2).

Une los 14 capítulos originales (cap01..cap14, sin audio) con los 5 capítulos explicativos
nuevos de capitulos_extra.py (capA..capE), pone la narración de ElevenLabs (voz Alvaro) en
cada uno, un fondo suave con rumor de agua que baja cuando habla la voz, y los subtítulos.

Si la voz dura más que un capítulo original, se congela un cuadro justo antes del fundido
a negro (no se acelera la voz). Los capítulos nuevos ya duran lo que su voz.

Uso:
  python3 armar_narrado.py --cap DIR_CAPITULOS --extra DIR_CAP_EXTRA --narr DIR_NARRACION \
                           --trab DIR_TRABAJO --sal VIDEO.mp4
Requisitos: ffmpeg/ffprobe. Sale MP4 H.264 + AAC, menos de 100 MB (límite del Aula Virtual).
"""
import argparse
import json
import re
import subprocess
from pathlib import Path

import capitulos_extra as CE

ORDEN = ["01", "02", "A", "03", "B", "C", "04", "05", "06", "07", "08", "E", "09", "10", "11", "D", "12", "13", "14"]

# Texto de la narración de los capítulos originales (lo que dice la voz, con cifras).
TEXTOS = {
    "01": "Central hidroeléctrica Inambari Limbani, en Puno: veinte megavatios. Este es el recorrido del agua, desde la bocatoma hasta la red.",
    "02": "El agua del río Inambari se capta en la bocatoma y avanza por un canal de 2.44 kilómetros, casi sin pendiente. Desde la cámara de carga cae 238 metros por la tubería forzada hasta las turbinas, y luego vuelve al mismo río.",
    "03": "En la bocatoma, un barraje fijo de 1.5 metros eleva el río y desvía el agua hacia una ventana lateral protegida por una rejilla. El desripiador devuelve al río las piedras y la grava. En la avenida de diseño, de 930 m³/s, el agua pasa sobre el barraje.",
    "04": "El canal rectangular de concreto conduce 10.76 m³/s, a casi 2 m/s: rápido para no sedimentar, y lento para no erosionar. Sigue la ladera con una pendiente mínima.",
    "05": "En el desarenador, de cuatro naves, el agua se frena y la arena fina cae al fondo antes de salir. Así no desgasta las cucharas de las turbinas, y cada nave se purga sin parar la central.",
    "06": "La cámara de carga mantiene la entrada de la tubería sumergida 2.60 metros, para que no entre aire. El agua que sobra sale por un aliviadero y vuelve al río.",
    "07": "La tubería forzada de acero, de casi dos metros de diámetro, baja 238 metros. La altura se convierte en presión: unos 23 bar al pie. Se apoya en 43 silletas y en 4 bloques de anclaje.",
    "08": "La casa de máquinas está junto al río. Adentro hay dos grupos iguales: una turbina Pelton de eje vertical bajo cada generador.",
    "09": "Un anillo distribuidor reparte el agua entre tres inyectores. Cada aguja regula un chorro de 18 centímetros, que sale a 66 m/s. Los chorros golpean las 21 cucharas del rodete y lo hacen girar a 300 rpm. El mismo eje mueve el generador de 24 polos: 12.5 MVA por grupo.",
    "10": "Si la red se desconecta de golpe, el deflector desvía el chorro en un instante y el rodete no se embala. Luego la aguja cierra despacio, en 20 segundos, para limitar el golpe de ariete.",
    "11": "El agua turbinada vuelve al río Inambari. La central usa su energía, no la consume.",
    "12": "En la subestación, el transformador eleva la tensión de 13.8 a 138 kilovoltios. La línea recorre 112.5 kilómetros hasta la subestación Ananea, donde la energía entra al Sistema Eléctrico Interconectado Nacional.",
    "13": "En total, 20 megavatios de energía renovable: unos 118 GWh al año, con un factor de planta de 67 %.",
    "14": "Expediente técnico de la central Inambari Limbani. Universidad Nacional del Altiplano, Ingeniería Mecánica Eléctrica.",
}
OFF, COLA = 0.6, 0.7


def run(cmd):
    subprocess.check_call([str(c) for c in cmd])


def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]))


def ts(x):
    ms = int(round(x * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cap", default="/mnt/project-files/cuyocuyo/animaciones/capitulos")
    ap.add_argument("--extra", default="/mnt/project-files/cuyocuyo/animaciones/capitulos")
    ap.add_argument("--narr", default="/mnt/project-files/cuyocuyo/animaciones/narracion_audios")
    ap.add_argument("--trab", default="/tmp/armar_narrado")
    ap.add_argument("--sal", default="PCH_Inambari-Limbani_recorrido_del_agua_narrado_v2.mp4")
    ap.add_argument("--vbit", default="1700k", help="tasa de video (dos pasadas)")
    a = ap.parse_args()
    cap, extra, narr, W, sal = Path(a.cap), Path(a.extra), Path(a.narr), Path(a.trab), Path(a.sal)
    W.mkdir(parents=True, exist_ok=True)

    plan, t0 = [], 0.0
    for k in ORDEN:
        nuevo = not k.isdigit()
        v = extra / f"cap{k}.mp4" if nuevo else cap / f"cap{k}.mp4"
        au = narr / f"n{k}.mp3"
        d, ad = dur(v), dur(au)
        off = 0.5 if k == "01" else OFF
        ext = 0.0 if nuevo else max(0.0, round(off + ad + COLA - d, 2))
        plan.append(dict(k=k, v=str(v), a=str(au), d=d, ad=ad, off=off, ext=ext, ini=t0, L=d + ext))
        t0 += d + ext
    json.dump(plan, open(W / "plan.json", "w"), indent=1)
    for p in plan:
        print(p["k"], f"{p['d']:.2f}", f"voz {p['ad']:.2f}", f"+{p['ext']:.2f}")
    print("total", f"{t0:.1f} s", flush=True)

    vlist, alist = [], []
    for p in plan:
        k = p["k"]
        vout = W / f"v{k}.mp4"
        if p["ext"] > 0:
            T = p["d"] - 0.5
            fc = (f"[0:v]trim=0:{T},setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration={p['ext']}[a];"
                  f"[0:v]trim={T},setpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=1[o]")
            run(["ffmpeg", "-v", "error", "-y", "-i", p["v"], "-filter_complex", fc, "-map", "[o]",
                 "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", "-r", "24", vout])
            vlist.append(vout)
        else:
            vlist.append(Path(p["v"]))
        aout = W / f"a{k}.wav"
        ms = int(p["off"] * 1000)
        run(["ffmpeg", "-v", "error", "-y", "-i", p["a"], "-af",
             f"aresample=48000,aformat=channel_layouts=stereo,adelay={ms}|{ms},apad", "-t", f"{p['L']:.3f}", aout])
        alist.append(aout)
        print("ok", k, flush=True)

    (W / "vlist.txt").write_text("".join(f"file '{x}'\n" for x in vlist))
    (W / "alist.txt").write_text("".join(f"file '{x}'\n" for x in alist))
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", W / "alist.txt", "-c", "pcm_s16le", W / "voz.wav"])

    # Fondo: acorde suave (La–Mi–Si) con vaivén lento + ruido marrón filtrado (rumor de agua).
    T = t0
    fondo = (f"sine=f=110:d={T},volume=0.10[s1];sine=f=164.81:d={T},volume=0.07[s2];sine=f=246.94:d={T},volume=0.05[s3];"
             f"[s1][s2][s3]amix=inputs=3:normalize=0,tremolo=f=0.12:d=0.35[pad];"
             f"anoisesrc=color=brown:amplitude=0.5:d={T},highpass=f=120,lowpass=f=900,volume=0.35[agua];"
             f"[pad][agua]amix=inputs=2:normalize=0,aformat=channel_layouts=stereo,aresample=48000,"
             f"afade=t=in:d=3,afade=t=out:st={T - 4:.2f}:d=4,volume=0.55[o]")
    run(["ffmpeg", "-v", "error", "-y", "-filter_complex", fondo, "-map", "[o]", "-t", f"{T:.3f}", W / "fondo.wav"])
    mezcla = ("[0:a]asplit=2[v1][v2];[1:a][v1]sidechaincompress=threshold=0.02:ratio=8:attack=20:release=600[fd];"
              "[v2][fd]amix=inputs=2:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11,alimiter=limit=0.89,aresample=48000[o]")
    run(["ffmpeg", "-v", "error", "-y", "-i", W / "voz.wav", "-i", W / "fondo.wav", "-filter_complex", mezcla,
         "-map", "[o]", "-c:a", "pcm_s16le", W / "mezcla.wav"])

    # Video final en dos pasadas para asegurar < 100 MB.
    base = ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", W / "vlist.txt"]
    venc = ["-c:v", "libx264", "-preset", "medium", "-b:v", a.vbit, "-maxrate", "4M", "-bufsize", "8M",
            "-pix_fmt", "yuv420p", "-r", "24", "-g", "48"]
    run(base + ["-an"] + venc + ["-pass", "1", "-passlogfile", W / "x264", "-f", "mp4", "/dev/null"])
    run(base + ["-i", W / "mezcla.wav", "-map", "0:v", "-map", "1:a"] + venc +
        ["-pass", "2", "-passlogfile", W / "x264", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", sal])

    # Subtítulos de la narración.
    srt, n = [], 1
    for p in plan:
        k = p["k"]
        if k in CE.SUBS:
            words = json.load(open(narr / f"n{k}_words.json"))
            for (i0, i1), s in zip(CE.oraciones(words), CE.SUBS[k]):  # oraciones() ya suma OFF
                srt.append(f"{n}\n{ts(p['ini'] + i0)} --> {ts(p['ini'] + i1)}\n{s}\n"); n += 1
        else:
            sents = [s.strip() for s in re.split(r"(?<=[.:])\s+(?=[A-ZÁÉÍÓÚ¿])", TEXTOS[k]) if s.strip()]
            tot = sum(len(s) for s in sents); t = p["ini"] + p["off"]
            for s in sents:
                dt = p["ad"] * len(s) / tot
                srt.append(f"{n}\n{ts(t)} --> {ts(t + dt - 0.05)}\n{s}\n"); n += 1; t += dt
    sal.with_suffix(".srt").write_text("\n".join(srt))
    mb = sal.stat().st_size / 1e6
    print(f"listo: {sal} {dur(sal):.1f} s {mb:.1f} MB")


if __name__ == "__main__":
    main()
