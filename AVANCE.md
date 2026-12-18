# Avance del expediente — resumen para el equipo (actualizado el 15-dic-2026)

## Lo más importante
1. **Cambiamos de sitio.** El esquema Cuyocuyo–Sandia que traíamos tenía errores de fondo:
   - las coordenadas estaban en la ladera, no en el río;
   - la cuenca real era de 169 km² (no 410);
   - los caudales eran inventados;
   - la captación caía dentro del **Paisaje Cultural Cuyocuyo**, que es Patrimonio de la Nación.
2. **Se evaluaron 51 222 esquemas** en toda la provincia de Sandia, con datos oficiales: DEM Copernicus, caudales SENAMHI y
   restricciones de INGEMMET (peligros, patrimonio, áreas protegidas, minería). El mejor sitio es el
   **río Inambari aguas abajo de Limbani**: 20 MW y 118 GWh/año. Con los metrados corregidos del 15-dic la TIR es 12.0 % y el VAN queda en cero (proyecto marginal).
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
- **Maqueta imprimible** en `16_MODELOS_3D/maqueta/`: terreno real (Copernicus 30 m) a 1:10 000 en 9 piezas de 160 mm con pasadores, pieza general 1:25 000 y todas las obras con las medidas del expediente (bocatoma, canal, desarenador, cámara de carga, tubería forzada, casa de máquinas, subestación); plano de armado en PDF.
- **Animación de toda la central** en `17_ANIMACIONES/`: video 1080p de 3 min 25 s que sigue el agua de la bocatoma a la red (14 capítulos con textos, datos y gráficos del expediente), capítulos sueltos, subtítulos e imágenes fijas.
- Mapas, perfiles, capturas satelitales y GIS en `13_GIS_Y_CODIGO_DE_CALCULO/figuras` y `gis/`.

## Novedades de la tarde del 11-dic
- **Línea de 138 kV corregida según el CNE:** la distancia al terreno pasa de 7.7 m a **8.7 m** (Reglas 232.B y 232.C, por la altitud
  de 4790 m). Faja de servidumbre de 20 m (Tabla 219).
- **Categoría ambiental: EIA-sd** (Anexo 1 del D.S. 014-2019-EM), por la línea de más de 20 km.
- Concreto (E.060) y estudio de suelos (E.050) verificados. Normas: **40 de 54 verificadas, 0 incumplimientos**.
- Carátulas y rótulos de láminas con los **5 integrantes** (`comun/integrantes.tex`, orden alfabético). Revisen que su nombre esté bien escrito.

## Reevaluación del 14-dic-2026 (hecho)
- **Desarenador corregido**: el avance tenía 2 naves más anchas que largas (cortocircuito). Ahora **4 naves de 6.40×31 m**
  con márgenes y chequeo normativo nuevo (CT-HID-07). **Vol. 05-E** con **simulación CFD** propia que lo valida (retención
  98–99 % de la partícula de 0.20 mm; flujo pistón).
- **Vol. 05-F** nuevo: **unifilar definitivo, esquema de barras 138 kV, SET elevadora y SCADA completo** (niveles,
  comunicaciones con el COES, señales, enclavamientos, matriz de disparo/bloqueo 86E/86M). Láminas PE-01 y PE-02.
- **Silletas** de la tubería diseñadas estructuralmente (Vol. 05-D, CT-EST-08). Normas: **42 verificadas, 0 incumplimientos**.

## Cierre técnico del 15-dic-2026 (hecho)
- **Vol. 05-F reescrito (19 p.)**: barras calculadas (13.8 kV en platina Cu 80×10; 138 kV en tubo Al 4"), aislamiento
  a 4790 m, neutro de generadores, **conexión al SEIN** con flujo de potencia de la línea, curva de capacidad,
  protecciones y **qué pasa cuando una turbina se dispara** (simulado con las dos unidades en la misma tubería), control
  de nivel de la cámara de carga y **SCADA completo** (niveles, red, HMI, lazos, P&ID, señales, enclavamientos).
- **Vol. 05-D**: muros y losas del canal, desarenador y cámara de carga. La cámara crece a 8 × 15 × 6.20 m.
- **Lámina PC-03** nueva (DXF). Todo se recalcula con `ejecutar_todo.sh --pdf`; normas: **56 requisitos, 0 incumplimientos**.
- `EXPEDIENTE_COMPLETO.pdf`: 193 páginas.

## Qué falta (se puede repartir)
| Tarea | Detalle |
|---|---|
| Planos CAD (DXF) | Planta general (bocatoma, tubería, canal, desarenador, cámara, casa de máquinas y unifilar ya están) |
| CFD adicional | Barraje/poza (resalto hidráulico) e inyector Pelton, si se quiere cubrir todas las obras |
| Leer normas | 14 requisitos marcados "Por leer" (lista en `normativa/REPORTE_VERIFICACION.md`) |
| Economía | VAN ≈ 0: decidir si se acepta o se optimiza el costo (la línea de 138 kV es el 64 % del costo directo) |
| Validar con el docente | ¿Acepta el cambio del río Sandia al Inambari? |

## Dónde leer más
- Plan y estado: `PLANTEAMIENTO.md` · Bitácora: `14_GESTION/BITACORA.md`
- Por qué se cambió el sitio: `14_GESTION/revision/` (revisión de coherencia y fases 1, 2, 3 y acceso)
- Normas: `normativa/MATRIZ_NORMATIVA.md` y `normativa/requisitos.yaml`
