#!/usr/bin/env bash
# Recalcula TODO el expediente en el orden correcto. Uso: bash 13_GIS_Y_CODIGO_DE_CALCULO/ejecutar_todo.sh [--pdf]
# Requiere el entorno ~/.venvs/pch (ver PLANTEAMIENTO.md). Los pasos de descarga y barrido de sitios (fases 1-3) no se repiten aquí.
set -euo pipefail
cd "$(dirname "$0")"
PY="${PY:-$HOME/.venvs/pch/bin/python}"
for s in sitio_config hidrologia_inambari calculos turbina_pelton planos_obras control estructural estructural_conduccion complementos cfd_desarenador sistema_electrico transitorios planos_cad mapas planos_turbina tablas_estudio_sitio; do
  echo "== $s"; "$PY" "calc/$s.py" 2>&1 | grep -v -i "warning" | tail -3
done
cd ..
"$PY" normativa/verificar_normativa.py --md | tail -4
"$PY" normativa/exportar_latex.py
"$PY" 13_GIS_Y_CODIGO_DE_CALCULO/calc/verificar_macros.py | grep -v -E "^(00|03|05|06|10|12|comun)" || true
if [[ "${1:-}" == "--pdf" ]]; then
  for f in 0[0-9]_*/*.tex 1[0-2]_*/*.tex; do
    (cd "$(dirname "$f")" && for i in 1 2; do pdflatex -interaction=nonstopmode -halt-on-error "$(basename "$f")" >/dev/null || { echo "ERROR en $f"; break; }; done)
  done
fi
