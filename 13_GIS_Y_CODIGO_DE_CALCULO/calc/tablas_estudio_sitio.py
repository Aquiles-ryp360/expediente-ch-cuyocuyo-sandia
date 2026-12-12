"""Tablas LaTeX del estudio de selección de sitio (fases 1-3) y de accesibilidad. Salida: resultados/tab_sitios.tex, tab_acceso.tex, valores5.tex"""
import json
from pathlib import Path
import pandas as pd
B = Path(__file__).resolve().parent.parent; RES = B / "resultados"
D = pd.read_csv(RES / "fase3_detalle.csv"); E = pd.read_csv(RES / "fase3_esquemas.csv"); A = json.load(open(RES / "acceso.json"))
b = D.loc[D.groupby("sitio").LCOE_cons.idxmin()].sort_values("LCOE_cons")
n = lambda x, d=0: f"{x:,.{d}f}".replace(",", "\\,")
fil = []
for _, r in b.iterrows():
    sel = r.sitio == "Inambari bajo"
    fil.append(("\\rowcolor{AzulFondo}" if sel else "") + f"{'\\textbf{' + r.sitio + '}' if sel else r.sitio} & {n(r.Hb)} & {n(r.A)} & {r.MW_cons:.1f}--{r.MW_gr2m:.1f} & {n(r.GWh_cons)}--{n(r.GWh_gr2m)} & "
               f"{r.Inv_cons:.1f} & {r.LCOE_cons:.0f} / {r.LCOE_gr2m:.0f} & {r.TIR_cons*100:.1f} / {r.TIR_gr2m*100:.1f} & {int(r.concesiones)} \\\\")
(RES / "tab_sitios.tex").write_text("\n".join(fil) + "\n\\bottomrule\n")
fa = []
for k in ("Juliaca -> casa de máquinas", "Ananea (SET 60 kV) -> casa de máquinas", "Limbani -> casa de máquinas"):
    v = A[k]; o = k.split(" ->")[0].replace("(SET 60 kV)", "(SET)")
    pav = sum(x for s, x in v["por_superficie"].items() if s in ("asphalt", "paved", "concrete")); tro = v["por_superficie"].get("Trocha", 0) + v["por_superficie"].get("Sin Afirmar", 0)
    fa.append(f"{o} & {v['km']:.1f} & {pav:.0f} & {tro:.0f} & {' > '.join(v['tramos_nombrados'][-4:])} \\\\")
(RES / "tab_acceso.tex").write_text("\n".join(fa) + "\n\\bottomrule\n")
V = dict(nEsquemas=n(len(E)), nVetados=n(int(E.veto.sum())), nCaptaciones=n(E.k0.nunique()), nViables=n(int(((E.LCOE_cons < 56.5) & ~E.veto).sum())))
(RES / "valores5.tex").write_text("% Generado por calc/tablas_estudio_sitio.py\n" + "".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in V.items()))
print(V)
