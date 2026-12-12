#!/usr/bin/env bash
# Descarga las 4 hojas del DEM Copernicus GLO-30 usadas en el proyecto (AWS Open Data, ~175 MB).
set -euo pipefail
cd "$(dirname "$0")/datos/dem"
for t in S15_00_W070_00 S14_00_W070_00 S14_00_W069_00 S15_00_W069_00; do
  n="Copernicus_GLO30_$(echo $t | sed 's/_00_/_/; s/_00$//').tif"
  [[ -f "$n" ]] || curl -sS -f -o "$n" "https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_${t}_DEM/Copernicus_DSM_COG_10_${t}_DEM.tif"
  echo "$n"
done
