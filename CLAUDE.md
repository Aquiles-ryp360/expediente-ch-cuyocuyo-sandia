# Reglas del proyecto — PCH Inambari–Limbani (antes Cuyocuyo–Sandia)

Expediente técnico de una pequeña central hidroeléctrica (río Inambari, provincia de Sandia, Puno, Perú). Idioma de trabajo: español.

## Al empezar cada sesión
1. Leer `PLANTEAMIENTO.md` (objetivo, fases, decisiones abiertas) y la última entrada de `14_GESTION/BITACORA.md`.
2. Antes de cualquier decisión de diseño, buscar en `normativa/requisitos.yaml` los requisitos del componente
   afectado (campo `aplica_a`) y, si hace falta, el texto oficial en `normativa/textos/*.txt` con `grep`.
   No confiar en la memoria para criterios legales: si no está en `requisitos.yaml`, agregarlo con su artículo.

## Al cambiar cálculos
- Los números salen sólo de `13_GIS_Y_CODIGO_DE_CALCULO/calc/*.py` (orden en `13_.../LEEME.txt`).
  No editar a mano `resultados/*.tex` ni `resultados.json`.
- Después de recalcular: `python normativa/verificar_normativa.py --md`. Un `NO CUMPLE` se corrige o se
  justifica por escrito en el requisito; no se ignora.

## Al terminar cada sesión
- Agregar entrada en `14_GESTION/BITACORA.md`: fecha, qué se hizo, archivos tocados, pendientes.
- Si una norma nueva llegó (PDF del usuario, descarga), guardarla en `normativa/textos/` y convertir sus
  exigencias en requisitos atómicos (procedimiento en `normativa/MATRIZ_NORMATIVA.md`).

## Datos
- Sitio vigente: río Inambari aguas abajo de Limbani (PCH Inambari–Limbani). `datos/sitio.json`
  es la fuente única del sitio; `datos/caudales_diarios.csv` es el escenario medio que escribe `calc/hidrologia_inambari.py`
  (modelada, sin aforos). `calculos.py`, los volúmenes 00–12 y los PDF ya usan el sitio Inambari.
- Historia del cambio de sitio: `14_GESTION/revision/FASE1_SITIO_2026-12-11.md` y `FASE2_HIDROLOGIA_Y_CD_2026-12-11.md`
  (esquema Cuyocuyo–Sandia descartado); `datos/caudales_diarios_fase2.csv` es del río Sandia y ya no se usa.
- Resumen del avance para el equipo: `AVANCE.md`.
- Barrido de todos los sitios posibles y elección: `14_GESTION/revision/FASE3_BARRIDO_Y_ELECCION_2026-12-11.md`
  (recomendado: río Inambari bajo, Limbani). Restricciones oficiales descargadas en `datos/ingemmet/`.
- Entorno Python: `~/.venvs/pch/bin/python` (GIS, CAD y 3D).
- Lo referencial se declara como tal en el expediente. No inventar mediciones de campo.
