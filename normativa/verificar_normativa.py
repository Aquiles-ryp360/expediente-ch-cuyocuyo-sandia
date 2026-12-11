"""
VERIFICADOR NORMATIVO — PCH Cuyocuyo–Sandia

Evalúa cada requisito de normativa/requisitos.yaml contra los resultados del cálculo
(13_GIS_Y_CODIGO_DE_CALCULO/resultados/resultados.json y las macros valores*.tex).

Uso:   python normativa/verificar_normativa.py            (reporte en consola)
       python normativa/verificar_normativa.py --md       (además escribe normativa/REPORTE_VERIFICACION.md)
Salida con código 1 si algún requisito aplicable NO CUMPLE.

Ejecutar SIEMPRE después de correr los scripts de cálculo y antes de dar por buena una versión.
"""
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
RES = RAIZ / "13_GIS_Y_CODIGO_DE_CALCULO" / "resultados"
COMPONENTES = ["proyecto", "hidrologia", "bocatoma", "desarenador", "canal", "camara_carga", "tuberia", "anclajes",
               "casa_maquinas", "turbina", "inyector", "generador", "regulador", "excitacion", "control", "protecciones",
               "transformador", "subestacion", "linea", "conexion", "descarga"]


def cargar_macros():
    V = {}
    for f in sorted(RES.glob("valores*.tex")):
        for m in re.finditer(r"\\newcommand\{\\(\w+)\}\{([^}]*)\}", f.read_text(encoding="utf-8")):
            k, v = m.group(1), m.group(2).replace("\\,", "").strip()
            try:
                V[k] = float(v)
            except ValueError:
                V[k] = v
    return V


def main():
    reqs = yaml.safe_load((RAIZ / "normativa" / "requisitos.yaml").read_text(encoding="utf-8"))["requisitos"]
    R = json.loads((RES / "resultados.json").read_text(encoding="utf-8"))
    V = cargar_macros()
    # caudal medio de cada mes calendario (12 valores) de la serie en uso
    meses = {}
    for lin in (RES.parent / "datos" / "caudales_diarios.csv").read_text(encoding="utf-8").splitlines()[1:]:
        f, q = lin.split(",")[:2]
        meses.setdefault(f[5:7], []).append(float(q))
    Qmes = [sum(v) / len(v) for _, v in sorted(meses.items())]
    ctx = dict(R=R, V=V, Qmes=Qmes, all=all, any=any, max=max, min=min, abs=abs)

    ids = Counter(r["id"] for r in reqs)
    dup = [k for k, n in ids.items() if n > 1]
    filas, fallas, errores = [], 0, 0
    for r in reqs:
        for c in r.get("aplica_a", []):
            if c not in COMPONENTES:
                print(f"[AVISO] {r['id']}: componente desconocido '{c}'")
        if r.get("estado") == "NO_APLICA":
            res = "NO APLICA"
        elif r.get("aplica_si") and not eval(r["aplica_si"], ctx):
            res = "NO APLICA (condición)"
        elif r.get("chequeo"):
            try:
                ok = bool(eval(r["chequeo"], ctx))
                res = "CUMPLE" if ok else "NO CUMPLE"
                fallas += not ok
            except Exception as e:  # variable ausente, etc.
                res = f"ERROR ({type(e).__name__}: {e})"
                errores += 1
        else:
            res = "MANUAL (sin chequeo automático)"
        filas.append((r["id"], r["norma"], r.get("estado", "?"), res, r["requisito"]))

    print(f"\nVERIFICACIÓN NORMATIVA — {date.today()}  ({len(reqs)} requisitos)\n")
    for f in filas:
        marca = "✗" if f[3].startswith("NO CUMPLE") or f[3].startswith("ERROR") else ("✓" if f[3] == "CUMPLE" else "·")
        print(f" {marca} {f[0]:13s} {f[1]:16s} [{f[2]:15s}] {f[3]}")

    est = Counter(r.get("estado") for r in reqs)
    cubiertos = {c for r in reqs for c in r.get("aplica_a", [])}
    sin_req = [c for c in COMPONENTES if c not in cubiertos]
    print(f"\nEstados del texto oficial: {dict(est)}")
    print(f"NO CUMPLE: {fallas}   ERRORES: {errores}   IDs duplicados: {dup or 'ninguno'}")
    print(f"Componentes SIN ningún requisito (huecos de la matriz): {', '.join(sin_req) or 'ninguno'}")

    if "--md" in sys.argv:
        out = RAIZ / "normativa" / "REPORTE_VERIFICACION.md"
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(f"# Reporte de verificación normativa — {date.today()}\n\n")
            fh.write("Generado por `normativa/verificar_normativa.py`. No editar a mano.\n\n")
            fh.write("| ID | Norma | Estado del texto | Resultado | Requisito |\n|---|---|---|---|---|\n")
            for f in filas:
                fh.write(f"| {f[0]} | {f[1]} | {f[2]} | **{f[3]}** | {f[4]} |\n")
            fh.write(f"\n- Estados: {dict(est)}\n- NO CUMPLE: {fallas} — ERRORES: {errores}\n")
            fh.write(f"- Componentes sin requisitos: {', '.join(sin_req) or 'ninguno'}\n")
        print(f"\nReporte escrito en {out.relative_to(RAIZ)}")
    sys.exit(1 if (fallas or errores or dup) else 0)


if __name__ == "__main__":
    main()
