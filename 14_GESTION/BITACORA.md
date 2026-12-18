# Bitácora del proyecto

## 2026-12-10 — Sesión 1: análisis del avance y planteamiento

**Hecho**
- Clonado el repositorio (commit `4c0603c`, avance 50 %) en `~/Downloads/expediente-ch-cuyocuyo-sandia`.
- Revisión de coherencia con DEM Copernicus 90 m (Open-Meteo) y GloFAS v4 → `revision/REVISION_COHERENCIA_2026-12-10.md`.
  - Coordenadas de captación y casa de máquinas fuera del cauce (DEM: 3 780 y 3 923 m vs 3 240 y 2 940 m del expediente).
  - Perfil del talweg: Cuyocuyo ≈3 450 → ‑14.446° ≈3 250 → ‑14.42° ≈2 900 → Sandia ≈2 200 m s.n.m.
  - Dos brazos a la latitud de la captación (lon ≈ ‑69.531 y ‑69.491), confluencia ≈ ‑14.43°.
  - Serie de caudales sintética; GloFAS no resuelve la cuenca (sólo orden de magnitud).
  - Generador 4 000 kVA para 3 998 kVA requeridos (sin margen).
- Creado el sistema normativo: `normativa/MATRIZ_NORMATIVA.md`, `requisitos.yaml` (31 requisitos),
  `verificar_normativa.py`, `REPORTE_VERIFICACION.md`.
- Creados `PLANTEAMIENTO.md` y `CLAUDE.md`.

**Resultado del verificador:** 1 NO CUMPLE (CT-ELE-01 margen del generador); 22 requisitos con texto oficial pendiente;
componentes sin requisitos: excitación, control, protecciones, transformador.

**Pendiente (siguiente sesión)**
- Instalar herramientas (FreeCAD, QGIS/GDAL, entorno Python 3.12 con librerías GIS/CAD).
- F1: descargar DEM GLO-30, delimitar cuenca, perfil, relocalizar obras, capturas satelitales.
- Descargar textos oficiales prioritarios (caudal ecológico ANA, LCE, DL 1002, CNE-S, COES PR-20).
- Respuestas del usuario a las decisiones abiertas (PLANTEAMIENTO §9).

## 2026-12-11 — Sesión 2: Fase 1 (sitio real)

**Hecho**
- Entorno `~/.venvs/pch` (Python 3.12 con GIS/CAD/3D). Los programas de pacman (FreeCAD, QGIS…) aún NO están instalados.
- DEM GLO-30; `calc/sitio_dem.py` (cauce, cuencas, perfil, alternativas) y `calc/capturas_satelite.py` → `revision/FASE1_SITIO_2026-12-11.md`.
- Datos SENAMHI en `datos/senamhi/` (PISCOp v2.1 recortado y GR2M subcuenca 3363).
- Normas leídas en texto oficial: R.J. 267-2019-ANA, LCE art. 3, R.V.M. 000016-2021-VMPCIC/MC. `requisitos.yaml` pasa a 37.

**Hallazgos**
- Cuenca en la captación: 168.6 km² (no 410). Qd = 3.0 m³/s no es sostenible en ese punto.
- Caudal ecológico de referencia 15 %, no 10 % (NOR-AGUA-02 NO CUMPLE).
- Paisaje Cultural Cuyocuyo (Patrimonio de la Nación) en el distrito de la captación original.
- No se halló SET de 60 kV en Sandia; sí SET Ananea.

**Pendiente**
- Usuario: elegir alternativa (recomendada C); instalar programas; rúbrica, formato de planos, impresora 3D.
- F2: serie diaria modelada con la lluvia de estación; reescribir `caudales_diarios.csv`; Qeco 15 %; avenidas; luego `calculos.py`.
- Normas por descargar: DL 1002, CNE-S, COES PR-20, RPAAE, E.030/E.060, R.M. 0342-2019-MINAGRI.

## 2026-12-11 — Sesión 2 (continuación): Fase 2

El usuario eligió C y luego pidió considerar también D. FreeCAD, QGIS y OpenSCAD ya están instalados.

**Hecho:** serie diaria modelada 1981–2016, caudal ecológico 15 %, avenidas, trazos por ambas márgenes, peligros INGEMMET,
comparación económica C/D → `revision/FASE2_HIDROLOGIA_Y_CD_2026-12-11.md`. Requisito nuevo CT-GEO-01.

**Hallazgos:** Q medio 2.2 m³/s (1.8–3.3); Q100 = 295 m³/s; ninguna alternativa es rentable con los supuestos actuales;
D derecha cruza el deslizamiento activo de Ayo. Recomendada C por margen izquierda.

**Pendiente:** confirmar sitio (C, D o evaluar E aguas abajo de Sandia). Después: pasar `caudales_diarios_fase2.csv` a `caudales_diarios.csv`,
actualizar `calculos.py` (sitio, Qeco 15 %, área, avenidas, margen del generador), recalcular y recompilar.

## 2026-12-11 — Sesión 2 (continuación): Fase 3, barrido completo

El usuario pidió evaluar todas las opciones posibles y elegir la mejor.

**Hecho:** DEM regional de 4 hojas; caudal en cada tramo (GR2M SENAMHI, escenarios conservador y GR2M); inventario INGEMMET de peligros
(424 registros) y capas oficiales (paisaje cultural, ANP, zona de amortiguamiento, zonas arqueológicas y urbanas, vías, centros poblados,
catastro minero); barrido de 51 222 esquemas; análisis fino a 30 m de los 6 mejores → `revision/FASE3_BARRIDO_Y_ELECCION_2026-12-11.md`.

**Resultado:** el mejor sitio es el río Inambari bajo (Limbani), margen derecha: 242 m de salto, 17–23 MW, 86–132 GWh, LCOE 50/37 US$/MWh, TIR 13–18 %.
Es el único rentable aun con el caudal conservador. El mejor sobre el río Sandia (zona C/D) da LCOE 75/57.
Riesgos: minería aurífera, línea de ~85 km, bosque montano y falta de aforos. Requisito nuevo NOR-MIN-01.

**Pendiente:** que el usuario confirme el cambio de río y nombre (o mantener el Sandia por exigencia del curso).
Después: hidrología fina del Inambari, pasar al flujo `calculos.py` y recompilar todo.

## 2026-12-11 — Sesión 2 (continuación): diseño completo en el sitio Inambari

**Decisión del usuario:** "si se puede llegar, hazlo completo". El acceso se verificó (PU-503) y se rediseñó todo.

**Hecho**
- Acceso: rutas MTC + OSM, imágenes de la PU-503 → `revision/ACCESO_INAMBARI_2026-12-11.md`.
- Hidrología del Inambari (`hidrologia_inambari.py`): 3 escenarios, Q100 930 m³/s por HU SCS tipo II, sedimentos (supuesto).
- `datos/sitio.json` como fuente única del sitio; `geo_comun.py` reescrito (río del DEM, LT por la vía).
- `calculos.py`: sitio nuevo, Qeco 15 %, Q100 adoptado, tope RER de 20 MW, optimización de Qd con costos por componente, Pelton vertical
  multichorro, generador con 10 % de margen, 13.8/138 kV, perfil real del DEM.
- `turbina_pelton.py`, `complementos.py` (LT 138 kV, AAAC 240, torres, PU-503 en el presupuesto), `mapas.py`, `planos_*.py` adaptados.
- Generador: D calculado con L/τ = 1.5 (antes fijo en 1.8 m) → D = 4.21 m, J = 117 t·m², sin volante.
- Vol. 05-C nuevo (`control.py`): modelo dinámico, PID de Hovey, isla, rechazo y regulación primaria; protecciones; SCADA.
- Volúmenes 00–12 reescritos; Anexo B generado desde `requisitos.yaml` (`normativa/exportar_latex.py`).
- Requisitos: 46 (0 NO CUMPLE, sin huecos de componentes). `ejecutar_todo.sh` recalcula todo.
- Modelos 3D (`modelos_3d.py`): rodete, cuchara e inyector en STEP/STL; conjunto vertical en curso.

**Bloqueos:** no se pudo instalar babel-spanish en el árbol de usuario (permiso denegado) → falta compilar los PDF.
El repo original es de solo lectura para la cuenta del usuario → se sube a un fork propio.

**Pendiente:** DXF, estructural, compilar, leer normas pendientes, validar con el docente el cambio de río.

## 2026-12-12 — Recompilación de los PDF (sitio Inambari)

**Hecho**
- TeX Live con `texlive-lang-spanish`; compilados con pdfLaTeX (latexmk, pasadas hasta estabilizar) los volúmenes 00–12,
  05-B, 05-C, `10_Lista_de_Planos` y `10_Planos_A3`, con los resultados ya presentes en el repo (sin recalcular).
- `EXPEDIENTE_COMPLETO.pdf` regenerado en el orden del índice: 00, 01, 02, 03, 04, 05, 05-B, 05-C, 06, 07, 08, 09,
  10 lista, 10 láminas A3, 11, 12 → 147 páginas (antes 127, sin 05-C).
- Vol. 05-C no compilaba: `control.py` emitía la macro `\Ct90` (los dígitos no valen en un nombre de macro). Renombrada a
  `\CtNoventa` en `calc/control.py` y en el .tex; `valores7.tex` regenerado con `control.py` (mismos valores, solo cambia el nombre).
- `comun/estilo_expediente.sty`: se declararon los caracteres Unicode −, Ω, Δ, φ y ≤ que escriben los scripts en las tablas.
- `10_Planos_A3.tex`: el rótulo de las láminas decía "Cuyocuyo–Sandia"; ahora "Inambari–Limbani" y ubicación "Limbani – Sandia – Puno".
- `CLAUDE.md`, `AVANCE.md` y `LEEME_PRIMERO.txt` actualizados al estado real (sitio Inambari, PDF al día).

**Verificación:** 0 referencias rotas (??) y 0 figuras faltantes. Todas las carátulas y fichas dicen Inambari–Limbani;
"Cuyocuyo" solo aparece donde se explica el descarte del sitio (Vols. 00, 01) y en la matriz normativa (Vol. 12).

**Advertencias para corregir (cosméticas)**
- Tildes dentro de subíndices en modo matemático (p. ej. `Q_{río}`): LaTeX descarta la tilde. Vols. 05 (líneas 118, 197, 322–326,
  393, 405, 547, 563), 05-B (303) y 06 (90). Usar `Q_{\text{río}}`.
- Líneas que se salen del margen (overfull): Vol. 05 (hasta 2.6 cm), 05-C (hasta 1.8 cm), 12 y 01 (menores).
- La fecha de carátulas y láminas sigue en "Octubre de 2026" (`\Fecha` en el .sty y en `10_Planos_A3.tex`).

**Pendiente:** DXF, estructural, normas por leer (sin cambios).

## 2026-12-12 — F10 cálculo estructural (predimensionamiento) y plan de cierre

**Hecho**
- `14_GESTION/PLAN_CIERRE.md`: tareas pendientes, orden (estructural antes que CAD; normas y forma en paralelo), reparto
  sugerido entre los 4 integrantes y calendario hasta la entrega del sábado 19-dic-2026 (contenido congelado el jueves 17, 20:00).
- `calc/estructural.py` (nuevo, solo biblioteca estándar): parámetros sísmicos E.030 (Limbani zona 2, Z = 0.25; U = 1.5,
  categoría A2), barraje de gravedad (volteo, deslizamiento, presiones, Lane, losa de la poza por Bligh) en operación normal,
  avenida de 100 años y sismo; muros de encauzamiento (Rankine y Mononobe–Okabe, acero por E.060); los 4 anclajes de la
  tubería en su perfil real; casa de máquinas (puente grúa, cortante basal, flotación, bloque de cimentación de cada grupo).
  Escribe `resultados/valores8.tex`, `tab_e_*.tex` y `estructural.json`. Agregado a `ejecutar_todo.sh` y `LEEME.txt`.
- `05_CALCULOS_JUSTIFICATIVOS/05D_Calculo_Estructural.tex`: Vol. 05-D con supuestos, métodos, resultados y conclusiones.
  El Vol. 05 remite al 05-D en la sección de anclajes.
- `normativa/requisitos.yaml`: NOR-CIV-01 y 02 con criterio y evidencia; nuevos NOR-CIV-04 (E.030 art. 34.2, C/R ≥ 0.11)
  y CT-EST-01…07 (chequeos del 05-D). `verificar_normativa.py`: 54 requisitos, 0 NO CUMPLE, 0 errores
  (27 verificados, 27 por leer). `tab_normativa.tex` regenerada.

**Supuestos (no hay estudio de mecánica de suelos):** aluvión en la bocatoma (γ 21 kN/m³, φ 35°, q_adm 300 kPa,
C_Lane 3.0), roca meteorizada en la ladera y la casa (q_adm 300 y 250 kPa), concreto f'c 28 MPa, acero fy 420 MPa.
Todos declarados en la tabla de supuestos del 05-D; se reemplazan por el EMS cuando exista.

**Hallazgos que cambian otros volúmenes**
- Los anclajes suman 440 m³ de concreto (el Vol. 05 y los metrados usaban 243 m³ de un solo bloque): actualizar Vols. 07 y 08.
- El rotor pesa 38.1 t: el puente grúa debe ser de 50 t; la lámina PM-01 todavía muestra 20 t y la casa horizontal.
- En la avenida, el deslizamiento del barraje cumple gracias al empuje pasivo del dentellón de aguas abajo (sin él, FS = 0.54).
- Muros de 10.8 m de alto y losa de la poza de 2.3 m: revisar en los planos de la bocatoma.

**Compilación:** Vol. 05-D compilado con pdfLaTeX (TeX Live de Ubuntu con `texlive-lang-spanish`): 10 páginas, sin errores
ni líneas fuera de margen. Se corrigió `comun/estilo_expediente.sty`: el título de las cajas "Nota" y "Criterio de diseño"
salía en blanco sobre blanco (invisible); ahora es negro. Los demás volúmenes toman la corrección al recompilarlos.

**Pendiente:** agregar el 05-D al índice del Vol. 00 y a `EXPEDIENTE_COMPLETO.pdf`; resto según `PLAN_CIERRE.md`.

## 2026-12-12 (2) — Compilación adelantada (rama `cierre-adelantado`)

A pedido de Renzo se adelantó la compilación completa para que el equipo tenga días de revisión.

**Hecho**
- Estructural llevado a los demás volúmenes: `calc/estructural.py` exporta `metrado` (sección del barraje con dentellones
  de 0.60 m, losa de la poza, sección de los muros, 440.4 m³ de anclajes, bloques de los grupos, nave de 34 × 15 m, grúa de 50 t)
  en `estructural.json`; `calc/complementos.py` lo lee para metrados, planilla de anclajes y presupuesto (puente grúa de 50 t con
  precio escalado, SUPUESTO). En `ejecutar_todo.sh` el orden pasa a ser `... estructural complementos planos_cad ...`.
- Efecto en el presupuesto: anclajes 440 m³ (los metrados anteriores tenían 629 m³ en 5 bloques); bocatoma S/ 0.85 → 2.66 M;
  casa de máquinas 1.49 → 1.91 M; inversión total S/ 190.49 M. VAN económico 1.83 → **0.89 M US$**, TIR 12.6 → **12.3 %**,
  B/C 1.04 → 1.02. Con +20 % de inversión, −20 % de precio o año seco el VAN es negativo: se corrigió el texto del Vol. 08
  ("VAN positivo en todos los escenarios" ya no es cierto) y se agregó una línea en el resumen del Vol. 00.
- CAD (F9): `calc/planos_cad.py` (ezdxf) dibuja en metros y exporta DXF a escala más PDF: PC-01 bocatoma (1:250),
  PC-02 perfil de la tubería con los 4 anclajes (1:1500) y PM-01 casa de máquinas vertical con grúa de 50 t (1:200).
  Las láminas PC-01 y PC-02 se agregaron al Vol. 10; PM-01 reemplaza la lámina matplotlib (que se quitó de `planos_obras.py`).
- Forma: tildes en subíndices (`\text{}`) en Vols. 05, 05-B y 06; fecha "Diciembre de 2026" en carátulas y láminas;
  carátula "RÍO SANDIA" → "RÍO INAMBARI"; tablas y ecuaciones fuera de margen corregidas en Vols. 01, 05 y 05-C.
- Normas: 6 requisitos pasan a VERIFICADO por lectura web (NOR-ELEC-02 D.L. 1002 art. 3; NOR-ELEC-07 NTCSE 5.1.2;
  NOR-AMB-01 Ley 27446 art. 3 y RPAAE art. 7.1; NOR-SOC-01 Ley 29785 art. 2; NOR-CIV-01 zona 2 de Limbani; NOR-CIV-04
  E.030 art. 34.2). Citas en `normativa/textos/EXTRACTOS_WEB_2026-12-12.md`; los PDF no se pudieron descargar desde el entorno.
  Quedan 21 por leer. Criterios de NOR-ELEC-04/09 y NOR-AGUA-03 actualizados a 138 kV y río Inambari.
- Vol. 05-D agregado al índice del Vol. 00. Recompilados todos los volúmenes (00–12, 05-B, 05-C, 05-D, 10 lista y A3):
  sin errores, sin referencias indefinidas, sin líneas fuera de margen de más de 10 pt. `EXPEDIENTE_COMPLETO.pdf`: 159 páginas.
- `verificar_normativa.py --md`: 54 requisitos, 0 NO CUMPLE, 0 errores (33 verificados, 21 por leer).

**Archivos tocados:** `calc/{estructural,complementos,calculos,planos_obras,planos_cad}.py`, `ejecutar_todo.sh`, `LEEME.txt`,
resultados regenerados, `dxf/*.dxf`, `figuras/cad_*.pdf`, `comun/estilo_expediente.sty`, `.tex` de los Vols. 00, 01, 05, 05-B,
05-C, 05-D, 06, 08, 10 (lista y A3), todos los PDF, `normativa/{requisitos.yaml,MATRIZ_NORMATIVA.md,textos/}`, `PLAN_CIERRE.md`.

**Pendiente (para la revisión del 13 al 17):** nombres de los 4 integrantes en carátulas; PH-01 sigue con la sección del
barraje antigua (la vigente está en PC-01); DXF de desarenador, canal, planta general y unifilar; 21 normas; el barrido de
sitios del Vol. 01 usa su propio modelo de costos y no recoge el aumento de la bocatoma; `sitio_config.py` y
`hidrologia_inambari.py` no se pudieron reejecutar (falta `region60.npz`, que pide pysheds), sus salidas no cambiaron.

## 2026-12-11 (tarde) — Revisión del trabajo de Renzo, integrantes y 7 normas leídas del texto oficial
**Revisión del repositorio:** las ramas de Renzo (PR 1 a 4) ya están integradas en `main` (a888a08). Este trabajo
continúa en la rama `continuar-cierre`.

**Hecho**
- Carátulas para trabajo grupal: `comun/integrantes.tex` tiene los 5 integrantes en orden alfabético (Chaña Calizaya, Mamani
  Galindo, Mayta Lampa, Ramos Yapo, Siguayro Coila), `\AutorCorto` para el encabezado y `\IntegrantesCorto` para el rótulo
  "INTEGRANTES" de las láminas A3 (antes decía "ALUMNO" con un solo nombre).
- Textos oficiales descargados a `normativa/textos/` (.pdf + .txt): CNE Suministro 2011, D.S. 014-2019-EM (RPAAE),
  RNE E.050 y E.060 (fuentes en `FUENTES.md`).
- **Incumplimiento encontrado y corregido (NOR-ELEC-04):** la línea de 138 kV usaba 7.7 m al terreno. Con el CNE, Tabla 232-1
  (7.0 m en carreteras) + Regla 232.C.1.a (10 mm/kV sobre 23 kV, Um = 145 kV: +1.22 m) + 232.C.1.b (+3 %/300 m sobre 1000 m;
  a 4790 m: +0.46 m), se requieren 8.68 m. `calc/complementos.py` ahora lo calcula y adopta 8.7 m; la altura de suspensión
  pasa a 19.75 m (cabe en las torres de 24 m). Vol. 06 tiene una sección nueva con la tabla de distancias.
- NOR-ELEC-05: distancias a edificaciones (Tabla 234-1 + 234.G) de 4.18 m en horizontal y 5.68 m en vertical. La 235.B.1.b no exige
  separación entre fases del mismo circuito de más de 50 kV (excepción).
- NOR-ELEC-06: la Regla 036.B no fija resistencia máxima para estaciones; exige limitar toque, paso y transferidas (IEEE 80).
- NOR-ELEC-09: faja de servidumbre de 20 m (Tabla 219, 115–145 kV), 225 ha en total; LCE arts. 110–112.
- NOR-AMB-02: Anexo 1 del RPAAE → **EIA-sd** (de pasada ≤ 20 MW con LT > 20 km). Riesgos: barraje considerado regulación
  (EIA-d) o bofedales SERFOR (área A). Con EIA-sd el caudal ecológico debe ir por simulación de hábitat (R.J. 267-2019-ANA).
  Vol. 11 (TdR 4) y Vol. 01 (permisos) actualizados.
- NOR-CIV-02: E.060 Tabla 4.2 (a/mc ≤ 0.50, f'c ≥ 28 MPa) y art. 7.7.1 (70 mm contra el suelo): cumple con 28 MPa y 75 mm;
  `calc/estructural.py` exporta `\Efc`, `\Eacmax`, `\Erec`.
- NOR-CIV-03: E.050 art. 3.1 a): EMS obligatorio para centrales de generación y subestaciones.
- `verificar_normativa.py --md`: 54 requisitos, **40 verificados, 14 por leer, 0 NO CUMPLE**. `tab_normativa.tex` regenerada.
- Prueba de compilación de los Vols. 01, 06, 11 y 12 (copia con babel inglés porque falta `texlive-langspanish`): sin errores
  ni cajas desbordadas en el Vol. 06.

**Archivos tocados:** `calc/{complementos,estructural}.py`, `resultados/valores{2,8}.tex`, `tab_normativa.tex`, Vols. 01, 06, 11,
`comun/{integrantes.tex,estilo_expediente.sty}`, `normativa/{requisitos.yaml,MATRIZ_NORMATIVA.md,REPORTE_VERIFICACION.md,textos/}`.

**Pendiente:** 14 normas (COES PR-20/PR-21, RESESATAE, LRH y su reglamento, ECA-agua, Ley ANP,
CIRA, Ley Forestal, LGM y los estándares IEC/IEEE, que son de pago y sólo se citan); 232.C.1.c (5 mA) e hipótesis de hielo
(Regla 250); DXF de desarenador, canal, planta general y unifilar; recompilar los PDF con babel español.

## 2026-12-12 (3) — Plan de cierre para un cierre el viernes 18 (rama `plan-cierre-viernes`, sin fusionar)
- El evento de entrega del calendario de Renzo dice que el Aula Virtual cierra el **viernes 18-dic a las 23:00**, con un solo
  intento y 100 MB como máximo; el plan usaba el sábado 19. Versión alternativa de `PLAN_CIERRE.md`: congelar el miércoles 16
  a las 20:00, compilar el jueves 17 y subir el viernes 18 antes de las 18:00. `EXPEDIENTE_COMPLETO.pdf` pesa 16 MB.
- Renzo confirmó el 12-dic que el cierre es el viernes 18 a las 23:00.

## 2026-12-14 — Reevaluación: desarenador, CFD, subestación/SCADA y silletas
**Reevaluación completa del expediente** (auditoría parte por parte) y corrección de errores/huecos.

**Hecho**
- **Error de diseño del desarenador corregido.** El avance tenía 2 naves de 14.3×23 m (más anchas que largas, L/b=1.6 →
  cortocircuito hidráulico, no sedimenta). Rediseño a **4 naves esbeltas de 6.40×31 m, h=2.5 m (L/b=4.8)** con velocidad
  horizontal de diseño al 90 % de la límite de Camp (10 % de margen) y carga superficial 14.2 < 21.6 mm/s. Cámara de
  distribución con pantalla difusora + transición de salida; purga continua de fondo. `calc/calculos.py` §4; propagado a
  memoria de cálculo (05), resumen (00), memoria descriptiva (01), metrados (07) y presupuesto (muros a N+1 tabiques).
- **Nuevo requisito normativo CT-HID-07**: verifica la GEOMETRÍA del desarenador (L/b≥4, v_h≤0.95 v_lim, q_s<w), no solo la
  partícula. `verificar_normativa.py` ahora lo chequea (antes el error pasaba inadvertido).
- **Simulación CFD (Vol. 05-E nuevo).** Solver propio `calc/cfd_desarenador.py` (Navier-Stokes 2D función de
  corriente-vorticidad + transporte de sedimento euleriano y lagrangiano, sin OpenFOAM). Demuestra el cortocircuito del
  avance (t10/τ=0.14) frente al flujo pistón de la corrección (t10/τ≈1.0) y una retención de la partícula de 0.20 mm del
  **98 % (euler) / 99 % (lagrangiano)**. Figuras `cfd_*.pdf`, `resultados/cfd_desarenador.json`, `valores9.tex`.
- **Subestación, sistema eléctrico y SCADA (Vol. 05-F nuevo).** `calc/sistema_electrico.py` genera el **unifilar
  definitivo**, el **esquema de barras 138 kV** (barra simple, bahía de trafo y de línea), la **disposición de la SET
  elevadora** y los **niveles de control y comunicaciones con el COES** (IEC 61850 / ICCP), más tablas de señales,
  enclavamientos y matriz disparo→bloqueo (86E/86M) con el análisis del transitorio en la otra unidad. Láminas PE-01
  (unifilar) actualizada a `se_unifilar.pdf` y **PE-02 nueva** (barras+SET+SCADA). `valores10.tex`.
- **Silletas de la tubería forzada (Vol. 05-D).** Antes solo se contaban (43 a 9 m); ahora se diseñan: viga continua +
  von Mises (116.4 < 150 MPa), deflexión 0.2 < 25 mm (L/360), base 1.0×1.0 m, fricción 64 kN, apoyo 120° → CUMPLE.
  `calc/estructural.py` §4b; requisito **CT-EST-08**.
- **Coherencia de planos:** `calc/planos_obras.py` (PH-01) redibuja el desarenador de 4 naves con escala y encuadre
  automáticos.
- `verificar_normativa.py`: **42 verificados, 14 por leer, 0 NO CUMPLE, sin duplicados**.

**Archivos tocados:** `calc/{calculos,complementos,estructural,planos_obras}.py` (modificados); `calc/{cfd_desarenador,
sistema_electrico}.py` (nuevos); `05_CALCULOS_JUSTIFICATIVOS/{05E_Simulacion_CFD,05F_Subestacion_SCADA}.tex` (nuevos);
`05_.../{05_Calculos_Justificativos,05D_Calculo_Estructural}.tex`, `00_...`, `01_...`, `07_...`, `10_PLANOS/{10_Planos_A3,
10_Lista_de_Planos}.tex`; `normativa/requisitos.yaml` (CT-HID-07, CT-EST-08); `ejecutar_todo.sh`, `LEEME.txt`,
`LEEME_PRIMERO.txt`; `resultados/{valores9,valores10,cfd_desarenador.json,tab_*}`; figuras `cfd_*`, `se_*`, `pl_secciones`.

**Pendiente:** DXF de canal y planta general; extender la CFD al barraje/poza (resalto hidráulico) y al inyector Pelton;
recompilar los PDF con babel español (falta `texlive-langspanish`); estudio de pre-operatividad del COES (PR-20) para los
ajustes definitivos de protecciones; EMS para los parámetros geotécnicos reales.

## 2026-12-15 — Cierre técnico: control, transitorios, barras, conexión al SEIN, SCADA y obras de conducción
Continuación en la nube de la sesión del 14-dic (que se cortó en la PC). Rama `claude/project-thread-3j1zkf` del fork.

**Hecho**
- **Control (Vol. 05-C).** `calc/control.py` integra la columna de agua de forma implícita (antes oscilaba numéricamente con
  el paso de tiempo usado) y se renombraron macros con nombres ambiguos. Ajustes del regulador: Kp 7.56, Ki 2.578, bp 4 %.
- **Sistema eléctrico (Vol. 05-F reescrito, 19 p.).** `calc/sistema_electrico.py` ya no tiene números fijos: lee el
  cortocircuito, los conductores y el regulador. Calcula:
  barra 13.8 kV en platina Cu 80×10 (1250 A, 16 kA; σ 28.7 MPa; Smín 116 mm²);
  barra 138 kV en tubo Al 4" sch 40 (1250 A, 31.5 kA; flecha 34 < 50 mm; corona V0 401 kV);
  coordinación de aislamiento con Ka por altitud (SET y línea a 4790 m: 14 discos); neutro por resistencia (1304 Ω, 6.1 A);
  flujo de potencia de la LT con modelo π (SIL 49.9 MW, Ferranti 139.4 kV, pérdidas 1.62 %, tensión en ±5 %);
  curva de capacidad del generador. Diagramas nuevos: celdas 13.8 kV, servicios auxiliares, red SCADA (IEC 61850 PRP,
  IEC 62443), HMI, lazos de control, P&ID y lógica de disparo. Unifilar también en DXF (`dxf/PE-01_Unifilar.dxf`).
- **Transitorios con tubería compartida** (`calc/transitorios.py`, nuevo, `valores12.tex`). Dos unidades sobre la misma
  tubería: disparo de U1 con U2 en el SEIN (324 rpm, +1.5 % de presión, U2 varía 2.2 %); disparo de la línea (329 rpm,
  +3.0 %); falla del deflector (423 rpm, actúa el relé 12 a 3.8 s y el 86M). Control de nivel de la cámara de carga:
  sin él la cámara se vacía en 59 s si baja el canal; con él, el nivel baja 44 cm (banda de 50 cm).
- **Obras de conducción (Vol. 05-D, `calc/estructural_conduccion.py` nuevo, `valores11.tex`).** Muros en voladizo con
  ACI 350 (Sd 1.3), sismo Seed–Whitman y flotación. Canal 0.20 m; desarenador 0.30 m con losa de 0.40 m y **subdrenaje
  obligatorio** (FS 1.14); cámara de carga redimensionada a **8 × 15 × 6.20 m** (antes 15 × 6 × 4.5 m, que no dejaba banda
  de control), muros de 0.60 m.
- **Metrados y presupuesto** (`complementos.py`) usan esos espesores. **La economía queda marginal: TIR 12.0 %, VAN −0.15
  MUS$, B/C 1.00** (antes TIR 12.2 %). Textos de los Vol. 00 y 08 ajustados.
- **Planos:** nueva lámina **PC-03** (canal, desarenador y cámara de carga, DXF); PH-01 con la cámara nueva; lámina PE-01
  arreglada (no compilaba por `max totalheight`). Imágenes PNG de `10_PLANOS/imagenes/` regeneradas, con PC-01, PC-02, PC-03 y PE-02.
- `ejecutar_todo.sh --pdf` corre completo; `verificar_normativa.py`: **56 requisitos, 0 NO CUMPLE, 0 errores**. Todos los
  volúmenes compilan sin errores ni líneas fuera de margen de más de 20 pt. `EXPEDIENTE_COMPLETO.pdf`: **193 páginas**.

**Pendiente:** que el docente acepte el cambio de río (Inambari); EMS y topografía reales; estudio de pre-operatividad del
COES (PR-20) para los ajustes definitivos; revisar si se acepta un proyecto con VAN cercano a cero o se optimiza el costo
(la línea de 138 kV es el 64 % del costo directo); DXF de la planta general.

## 2026-12-15 — Maqueta 3D imprimible (terreno real y obras)

**Hecho**
- Nuevo `calc/maqueta_3d.py` (manifold3d + trimesh): terreno Copernicus GLO-30 a 1:10 000 (H = V) en 9 piezas de 160 mm
  con pasadores y código grabado; pieza general 1:25 000; río trazado por D8 desde la bocatoma (coincide con el talweg del
  GIS a < 50 m), quebradas, canal, tubería, obras y torres de la LT sobre el relieve.
- Obras con las dimensiones de `resultados.json`, `estructural*.json` y `valores4.tex`: O1 bocatoma, O2 canal (1:100),
  O3 desarenador (2 piezas), O4 cámara de carga, O5 tubería forzada (1:1000, 3 piezas), O6 casa de máquinas (edificio,
  techo y puente grúa), O7 subestación. 23 STL, todos sólidos cerrados de un cuerpo y dentro de una cama de 220 mm.
- `16_MODELOS_3D/maqueta/plano_de_armado.pdf`, vistas PNG y `resumen_maqueta.json`; LEEME actualizado.

**Supuestos:** cama 220 × 220 mm; obras agrandadas en el terreno para que se vean; altura de márgenes de la bocatoma,
equipos del patio y ubicación de la SET en el terreno son esquemáticos.

**Pendiente:** confirmar la impresora del usuario; imprimir una pieza de prueba (T-B2, la más baja) para calibrar pasadores.

## 2026-12-16 — Animaciones de toda la central (video 1080p)

**Hecho**
- Nuevo paquete `calc/animacion/` (motor 3D propio con moderngl sin pantalla, ffmpeg): terreno Copernicus ajustado a las
  cotas de diseño (parche fino de 2 m en la bocatoma), río con agua animada, todas las obras desde los sólidos de la maqueta,
  tubería con silletas y anclajes, casa de máquinas sin techo, grupo Pelton con los STL del rodete y del inyector,
  generador, subestación y LT 138 kV.
- Guion de 14 capítulos (3 min 25 s) siguiendo el agua: bocatoma, canal, desarenador (sedimentación acelerada), cámara de
  carga, tubería forzada (gráfico de presión con golpe de ariete), casa de máquinas, turbina y generador, regulación ante
  un disparo (deflector y cierre de aguja en 20 s), restitución, subestación y SEIN, resumen de potencia y créditos.
  Cifras leídas de `resultados/*.json`, sin valores escritos a mano.
- Integrado el `main` de Renzo (gaelrenzo, commit 3052873): plan de cierre con entrega en el Aula Virtual el **viernes 18 a
  las 23:00** (un intento, 100 MB máx.). No toca datos del diseño, así que el video no cambia.
- Salida en `17_ANIMACIONES/`: video completo, capítulos sueltos, subtítulos `.srt`, una imagen por capítulo y `LEEME.md`.

**Supuestos:** textura del terreno ilustrativa (sin imagen satelital); desarenador y casa movidos unos metros para asentar en
el relieve; patio de llaves, torres y compuertas esquemáticos; giro del rodete ralentizado y caída de la arena acelerada ×12.

**Pendiente:** narración en audio si se quiere proyectar sin texto; foto satelital real cuando haya acceso al servidor de imágenes.

## 2026-12-17 — Alternativas subterráneas, operación de la bocatoma y video narrado v2

**Pedido:** analizar túnel en vez de canal, tubería forzada en pique y casa de máquinas en caverna (como San Gabán II y
III); explicar de dónde se capta, el caudal ecológico, las compuertas y su control, el mantenimiento sin parar la central
y por qué se dejó Cuyocuyo; rehacer el video con voz en todos los capítulos.

**Hecho**
- `calc/alternativas_subterraneas.py` → `resultados/alternativas.json`, `valores_alt.tex`, `tab_alt_*.tex`: costo y
  energía de 4 esquemas (exterior, túnel, pique blindado, caverna) en roca buena, media y mala; pérdidas de carga;
  nivel de crecidas Q100/Q500 en la casa; caudal ecológico mes a mes (15 % del caudal medio mensual, R.J. 267-2019-ANA);
  distancias GIS a Bahuaja-Sonene, su zona de amortiguamiento y el Paisaje Cultural Cuyocuyo.
- **Decisión: las obras se quedan afuera.** Todo subterráneo cuesta ≈ +28.8 MUS$ (+55 % de la inversión) para ganar
  ≈ 0.4 % de energía; el túnel solo se paga si el canal estuviera fuera de servicio ≈ 56 días al año. La casa queda sobre
  la crecida de 500 años. Se recomienda canal cubierto en laderas empinadas, drenes, anclajes en roca y válvula
  automática a la entrada de la tubería; túneles cortos solo donde la geología de campo muestre tramos inestables.
- Nuevo volumen **05-G** (`05_CALCULOS_JUSTIFICATIVOS/05G_Alternativas_y_Operacion.tex` y `.pdf`, 6 págs.) con
  `calc/informe_alternativas.py`.
- Video narrado v2 (`17_ANIMACIONES/…_narrado_v2.mp4`): 5 capítulos explicativos nuevos (`calc/animacion/capitulos_extra.py`)
  y voz en los 19 capítulos (`calc/animacion/armar_narrado.py`).

**Supuestos:** costos unitarios de túnel, pique y caverna de referencias generales (no cotizados); geología de la casa
inferida de GEOCATMIN; datos de San Gabán II de fuentes secundarias.

**Pendiente:** el `.pdf` de 05-G se hizo con reportlab porque aquí no hay LaTeX; compilar el `.tex` en Kiles u Overleaf
para que quede con el estilo del expediente. No se corrió `ejecutar_todo.sh` (el resto del expediente no cambió).

## 2026-12-17 (noche) — Integración en main y revisión final

**Hecho**
- Fusionado en `main` el PR #7 de Aquiles (incluye el PR #5): sistema eléctrico y SCADA (Vol. 05-F), obras de conducción,
  CFD del desarenador (Vol. 05-E), maqueta 3D, animación y carátulas con los 5 integrantes.
- Revisión de coherencia de los PDF de `main` (15-dic): las cifras clave coinciden entre volúmenes y con
  `resultados/valores*.tex` (19.99 MW, Qd 10.25 m³/s, Hn 232.55 m, 118.11 GWh/año, LT 138 kV de 112.5 km,
  valor referencial de obra S/ 183.69 M, inversión total S/ 194.71 M, VAN US$ -0.15 M, TIR 12.0 %, B/C 1.00).
  `EXPEDIENTE_COMPLETO.pdf` (193 p.) = suma de los volúmenes; sin referencias rotas; fechas "Diciembre de 2026";
  las menciones a Cuyocuyo son las del sitio descartado y del Paisaje Cultural, que son correctas. Ningún .tex cambió
  después de los PDF del 15-dic.
- `LEEME_PRIMERO.txt` todavía decía "Cuyocuyo–Sandia" y un solo estudiante en el encabezado: corregido al sitio Inambari
  y a los 5 integrantes. `CLAUDE.md`: río Inambari.

**No verificado:** no se recompiló LaTeX ni se reejecutó el código en esta revisión (sin TeX Live en el entorno).

**Pendiente (equipo):** aceptar el VAN ≈ 0 como resultado marginal o bajar el costo de la LT 138 kV; DXF de planta
general; 14 requisitos con texto oficial por leer (declarados como pendientes); confirmar la escritura de los nombres.
