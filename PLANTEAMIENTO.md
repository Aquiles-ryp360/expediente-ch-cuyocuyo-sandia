# PLANTEAMIENTO MAESTRO — PCH Inambari–Limbani (antes "Cuyocuyo–Sandia")

> Documento de referencia permanente. Toda sesión de trabajo empieza leyendo este archivo, `CLAUDE.md`,
> `14_GESTION/BITACORA.md` y `normativa/requisitos.yaml`. Resumen para el equipo: `AVANCE.md`.
> Última actualización: 2026-12-11.

## 1. Objetivo
Llevar el expediente técnico de la pequeña central hidroeléctrica del curso Centrales Hidroeléctricas
(UNA Puno – EPIME, docente Ing. Gregorio Meza Marocho) del 50 % inicial a un **proyecto completo y coherente**:
sitio real, hidrología trazable, obras civiles, turbina, generador, control y protecciones, conexión al SEIN,
planos CAD, modelos 3D imprimibles, cumplimiento normativo verificable, costos y cronograma.

## 2. Decisión de sitio (lo más importante del avance)
El sitio original **Cuyocuyo–Sandia se descartó** por cuatro razones documentadas:
- las coordenadas no caían sobre el río;
- la cuenca real era 169 km², no 410;
- la serie de caudales era sintética;
- la captación caía dentro del **Paisaje Cultural Cuyocuyo**, Patrimonio de la Nación.

Se evaluaron **51 222 esquemas** en toda la provincia de Sandia (Fase 3) y se eligió el **río Inambari aguas abajo de
Limbani, margen derecha**. Es el único rentable incluso con el caudal pesimista, es accesible (vía PU-503) y está fuera
de todas las restricciones oficiales.

| Parámetro | Valor actual | Fuente |
|---|---|---|
| Captación / casa de máquinas | -13.946, -69.703 / -13.926, -69.693 | DEM Copernicus 30 m |
| Cuenca / lluvia | 1 142 km² / 950 mm | DEM + PISCO SENAMHI |
| Caudal medio (pesimista / diseño / GR2M) | 8.9 / 12.0 / 15.2 m³/s | PISCO_HyM_GR2M SENAMHI (sin aforos) |
| Q100 / Q500 | 930 / 1 380 m³/s | Hidrograma unitario SCS |
| Salto bruto / neto | 238 / 233 m | DEM |
| Caudal de diseño / potencia | 10.25 m³/s / 19.99 MW (tope RER 20 MW) | Optimización por VAN |
| Energía / factor de planta | 118 GWh / 67 % | Serie diaria |
| Turbinas | 2 Pelton de eje vertical, 3 inyectores, 300 rpm, Dp = 1.94 m | Vol. 05-B |
| Generadores | 2 × 12.5 MVA, 13.8 kV, D = 4.21 m | Vol. 05-B |
| Conexión | LT 138 kV de 112.5 km a la SET Ananea (321 torres) | Vol. 06 |
| Inversión / TIR / LCOE | 50.5 MUS$ / 12.6 % / 52 US$/MWh | Vol. 08 |

## 3. Principios de trabajo
1. **Un solo origen de datos**: `datos/sitio.json` + scripts de `13_GIS_Y_CODIGO_DE_CALCULO/calc/` → `resultados/`
   → LaTeX, planos y 3D. Ningún número se escribe a mano en los volúmenes: se usan macros.
2. **Trazabilidad**: cada dato indica su fuente y si es medido, modelado o supuesto.
3. **Normativa como requisitos atómicos** (`normativa/`): se verifica con `verificar_normativa.py`.
4. **Bitácora** de cada sesión en `14_GESTION/BITACORA.md`.
5. **Honestidad**: lo modelado se dice modelado. No se inventan mediciones de campo.

## 4. Fases
| Fase | Contenido | Estado |
|---|---|---|
| F0 Gestión y normativa | Planteamiento, revisión, matriz de 46 requisitos, verificador | ✅ (26 normas con texto oficial por leer) |
| F1 Sitio real | DEM, cauces, cuencas, perfiles, capturas satelitales | ✅ |
| F2 Hidrología | Fase 2 (Sandia) + hidrología del Inambari en 3 escenarios, Q ecológico 15 %, avenidas, sedimentos | ✅ modelada · ❗ faltan aforos |
| F3 Selección de sitio | Barrido de 51 222 esquemas con restricciones de GEOCATMIN y análisis fino de los 6 mejores | ✅ |
| F3b Accesos | MTC + OpenStreetMap + imágenes: Juliaca–Limbani–PU-503 (234 km) | ✅ gabinete · ❗ verificar en campo |
| F4 Cálculo hidráulico y eléctrico | `calculos.py` con el sitio nuevo; optimización de Qd y de D; LT 138 kV | ✅ |
| F5 Turbina y generador | Pelton vertical de 3 inyectores; generador por Esson (L/τ = 1.5) | ✅ |
| F6 Control y protecciones | Vol. 05-C: modelo dinámico, PID, simulaciones, protecciones ANSI, SCADA | ✅ |
| F7 Volúmenes LaTeX | 00–12 reescritos al sitio nuevo + Vol. 05-C | ✅ redactados · ❗ falta compilar (ver §7) |
| F8 Modelos 3D | Rodete, cuchara e inyector en STEP/STL (`16_MODELOS_3D/`) | 🟡 conjunto vertical en curso |
| F9 Planos CAD (DXF) | Casa de máquinas vertical, bocatoma, canal, desarenador, tubería, planta, unifilar | ⏳ siguiente |
| F10 Estructural | Estabilidad del barraje, muros, anclajes y casa de máquinas (E.030/E.060) | ⏳ |
| F11 Integración | Compilar todo, `EXPEDIENTE_COMPLETO.pdf`, revisión final | ⏳ |

## 5. Fuentes de datos usadas
DEM Copernicus GLO-30 (AWS) · PISCOp v2.1 y PISCO_HyM_GR2M (SENAMHI) · estaciones SENAMHI Cuyo Cuyo y Ananea ·
caudales aforados del Titicaca (Roche et al., INGEMMET) · GEOCATMIN-INGEMMET (peligros, geología, paisaje cultural,
ANP y zona de amortiguamiento, zonas arqueológicas y urbanas, catastro minero, vías MTC) · OpenStreetMap ·
Esri World Imagery · Electro Puno, Plan de Inversiones 2025–2029 · normas en `normativa/textos/`.

## 6. Cómo reproducir (para el equipo)
```bash
# 1) Entorno Python (una sola vez)
uv venv --python 3.12 ~/.venvs/pch
uv pip install --python ~/.venvs/pch numpy pandas scipy matplotlib openpyxl pyyaml requests pillow pyproj shapely geopandas rasterio pysheds numba networkx ezdxf cadquery build123d trimesh numpy-stl
# 2) Descargar los DEM (no se suben al repo por su peso: ~225 MB)
bash 13_GIS_Y_CODIGO_DE_CALCULO/descargar_dem.sh
~/.venvs/pch/bin/python 13_GIS_Y_CODIGO_DE_CALCULO/calc/region_dem.py
# 3) Recalcular todo y verificar normas (agregar --pdf para compilar los volúmenes)
bash 13_GIS_Y_CODIGO_DE_CALCULO/ejecutar_todo.sh
# 4) Modelos 3D (STEP + STL)
~/.venvs/pch/bin/python 13_GIS_Y_CODIGO_DE_CALCULO/calc/modelos_3d.py
```
Los estudios de sitio (fases 1–3) tienen sus propios scripts (`sitio_dem.py`, `hidrologia_fase2.py`, `caudal_regional.py`,
`barrido_esquemas.py`, `detalle_sitios.py`, `accesibilidad.py`); ver `14_GESTION/revision/`.

## 7. Pendientes conocidos
1. **Compilar LaTeX**: falta el paquete de idioma español de babel → `sudo pacman -S texlive-langspanish`
   (o compilar en Overleaf). Los PDF del repo son de la versión anterior hasta recompilar.
2. Planos CAD en DXF (F9) y estabilidad estructural (F10).
3. Descargar y leer los textos oficiales pendientes (26 requisitos "Por leer"): D.L. 1002, CNE-S (Tabla 232-1), COES PR-20,
   RPAAE, RNE E.030/E.060, Ley 29785, Ley 29763, Ley General de Minería, procedimiento COES de regulación primaria.
4. Validaciones de campo: aforos, vía PU-503, geotecnia (falla inferida cerca de la casa de máquinas), concesiones mineras.
5. Confirmar con Electro Puno y el COES la barra de 138 kV en Ananea.

## 8. Decisiones abiertas (equipo / docente)
1. **¿El docente acepta cambiar de río (Sandia → Inambari)?** Si exige el río Sandia, la mejor opción es la zona C/D
   (`14_GESTION/revision/FASE2_HIDROLOGIA_Y_CD_2026-12-11.md`), viable técnicamente pero no rentable.
2. Impresora 3D (FDM o resina, volumen de impresión) para ajustar las escalas de `16_MODELOS_3D/`.
3. Formato de planos (DWG/DXF/PDF, A1/A3, rótulo de la UNA).
