# Avance del expediente — resumen para el equipo (11-dic-2026)

## Lo más importante
1. **Cambiamos de sitio.** El esquema Cuyocuyo–Sandia que traíamos tenía errores de fondo:
   - las coordenadas estaban en la ladera, no en el río;
   - la cuenca real era de 169 km² (no 410);
   - los caudales eran inventados;
   - la captación caía dentro del **Paisaje Cultural Cuyocuyo**, que es Patrimonio de la Nación.
2. **Se evaluaron 51 222 esquemas** en toda la provincia de Sandia, con datos oficiales: DEM Copernicus, caudales SENAMHI y
   restricciones de INGEMMET (peligros, patrimonio, áreas protegidas, minería). El mejor sitio es el
   **río Inambari aguas abajo de Limbani**: 20 MW y 118 GWh/año, con TIR de 12.6 %.
3. **Sí hay acceso**: Juliaca → Limbani (vías existentes) → 28 km de trocha PU-503, que el proyecto mejora a afirmado.
4. **Conexión**: línea de 138 kV de 112.5 km hasta la SET Ananea (Electro Puno).

## Qué ya está hecho
- **PDF recompilados** (12-dic): volúmenes 00–12, 05-B, 05-C, láminas A3 y `EXPEDIENTE_COMPLETO.pdf` (147 p.) con el sitio Inambari.
- Volúmenes 00 a 12 reescritos al sitio nuevo; nuevo **Vol. 05-C de control y protecciones**, con simulación del regulador.
- Turbina: 2 Pelton de **eje vertical** de 3 inyectores, 300 rpm, rodete de 1.94 m y 21 cucharas.
- Generador de 12.5 MVA y 13.8 kV, dimensionado por Esson.
- **Matriz normativa de 46 requisitos** (`normativa/`), cada uno con su artículo y verificación automática.
  Hoy hay **0 incumplimientos**: el caudal ecológico usa el 15 % de la R.J. 267-2019-ANA y se corrigió el generador sin margen.
- **Modelos 3D** en `16_MODELOS_3D/`: STEP a escala real y STL verificados como sólidos cerrados (rodete 1:12, cuchara 1:3, inyector 1:15). Guía en `16_MODELOS_3D/LEEME.md`.
- Mapas, perfiles, capturas satelitales y GIS en `13_GIS_Y_CODIGO_DE_CALCULO/figuras` y `gis/`.

## Qué falta (se puede repartir)
| Tarea | Detalle |
|---|---|
| Planos CAD (DXF) | Casa de máquinas vertical, bocatoma, canal, desarenador, tubería, planta, unifilar |
| Estructural | Estabilidad del barraje y de los muros; anclajes; casa de máquinas (E.030/E.060) |
| Leer normas | 26 requisitos marcados "Por leer" (lista en `normativa/REPORTE_VERIFICACION.md`) |
| Validar con el docente | ¿Acepta el cambio del río Sandia al Inambari? |

## Dónde leer más
- Plan y estado: `PLANTEAMIENTO.md` · Bitácora: `14_GESTION/BITACORA.md`
- Por qué se cambió el sitio: `14_GESTION/revision/` (revisión de coherencia y fases 1, 2, 3 y acceso)
- Normas: `normativa/MATRIZ_NORMATIVA.md` y `normativa/requisitos.yaml`
