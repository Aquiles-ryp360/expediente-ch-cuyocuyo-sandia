"""Exporta normativa/requisitos.yaml (con el resultado del verificador) a una tabla LaTeX longtable para el Vol. 12, Anexo B.
Salida: 13_GIS_Y_CODIGO_DE_CALCULO/resultados/tab_normativa.tex"""
import re, subprocess, sys
from pathlib import Path
import yaml
R = Path(__file__).resolve().parent.parent
reqs = yaml.safe_load((R / "normativa/requisitos.yaml").read_text(encoding="utf-8"))["requisitos"]
out = subprocess.run([sys.executable, str(R / "normativa/verificar_normativa.py")], capture_output=True, text=True).stdout
res = {m.group(1): m.group(2).strip() for m in re.finditer(r"^\s*\S\s+(\S+)\s+\S+\s+\[[^\]]*\]\s+(.*)$", out, re.M)}
esc = lambda s: str(s).replace("\\", "/").replace("&", "\\&").replace("%", "\\%").replace("_", "\\_").replace("#", "\\#").replace("$", "\\$").replace(">=", "$\\geq$").replace("<=", "$\\leq$").replace("~", "-")
col = {"CUMPLE": "Verde", "NO CUMPLE": "Rojo"}
fil = []
for r in reqs:
    v = res.get(r["id"], "")
    v_ = "Cumple" if v == "CUMPLE" else ("No cumple" if v.startswith("NO CUMPLE") else ("No aplica" if v.startswith("NO APLICA") else "Manual"))
    c = col.get(v, "black" if not v.startswith("NO CUMPLE") else "Rojo")
    e = {"VERIFICADO": "\\textcolor{Verde}{Texto leído}", "PENDIENTE_TEXTO": "\\textcolor{Ambar}{Por leer}", "NO_APLICA": "--"}.get(r.get("estado"), r.get("estado"))
    fil.append(f"{esc(r['id'])} & {esc(r['norma'])} & {esc(r.get('articulo', ''))[:70]} & {esc(r['requisito'])} & {e} & \\textcolor{{{c}}}{{{v_}}} \\\\")
(R / "13_GIS_Y_CODIGO_DE_CALCULO/resultados/tab_normativa.tex").write_text("\n".join(fil) + "\n\\bottomrule\n", encoding="utf-8")
print(len(fil), "requisitos exportados;", sum(1 for x in fil if "No cumple" in x), "no cumplen")
