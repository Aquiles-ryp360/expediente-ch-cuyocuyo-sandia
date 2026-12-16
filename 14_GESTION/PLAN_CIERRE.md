# Plan de cierre del expediente — PCH Inambari–Limbani

> Entrega al Ing. Gregorio Meza Marocho: **cierre del Aula Virtual el viernes 18 de diciembre de 2026 a las 23:00**
> (1 solo intento, archivo de 100 MB como máximo). Renzo lo confirmó el 12-dic (antes se había anotado sábado 19).
> Contenido congelado el **miércoles 16 a las 20:00**; el jueves 17 es solo para compilar y revisar, y el viernes 18 se sube
> el archivo con margen (antes de las 18:00), porque hay un solo intento.
>
> **Actualización 12-dic (compilación adelantada):** a pedido de Renzo, el expediente completo ya se compiló el 12-dic
> (rama `cierre-adelantado`, 159 páginas) para que el equipo tenga del 13 al 16 para revisarlo. Las tareas 1, 3, 5 y 7
> están hechas, la 2 en parte y la 4 en parte (ver la tabla). Del 13 al 16 el trabajo es **revisar**, completar lo marcado
> como pendiente y volver a compilar solo si algo cambia.

## 1. Qué falta

| # | Tarea | Depende de | Volumen | Estado |
|---|---|---|---|---|
| 1 | Cálculo estructural (F10): barraje, muros, anclajes, casa de máquinas | — | 05-D | ✅ fusionado (PR #3) y compilado |
| 2 | Planos CAD en DXF (F9): bocatoma, desarenador, canal, tubería con anclajes, casa de máquinas vertical, planta general, unifilar | 1 (medidas) | 10 | 🟡 hechas PC-01 bocatoma, PC-02 tubería con anclajes y PM-01 casa de máquinas (`calc/planos_cad.py`, DXF en `13_.../dxf/`); faltan desarenador, canal, planta general y unifilar en DXF |
| 3 | Actualizar metrados y presupuesto con las cantidades del 05-D (anclajes 440 m³ en vez de 243, muros, barraje, poza) | 1 | 07, 08 | ✅ recalculado con `complementos.py` (VAN baja de 1.83 a 0.89 M US$) |
| 4 | Leer los 27 requisitos "Por leer" y guardar los textos oficiales | — | 12 | 🟡 6 verificados por lectura web el 12-dic (D.L. 1002, NTCSE, SEIA, consulta previa, E.030 zona y C/R); 21 siguen por leer (ver `normativa/textos/EXTRACTOS_WEB_2026-12-12.md`) |
| 5 | Forma: tildes en subíndices (`Q_{río}` → `Q_{\text{río}}`) en Vols. 05, 05-B y 06; líneas fuera de margen en 05 y 05-C; fecha "Octubre de 2026" → "Diciembre de 2026" en carátulas y láminas | — | varios | ✅ (también "RÍO SANDIA" → "RÍO INAMBARI" en la carátula) |
| 6 | Carátulas con los nombres de los 4 integrantes (hoy solo figura un estudiante en `\Autor`) | decisión del equipo | todos | ⏳ |
| 7 | Integración: Vol. 05-D en el índice del Vol. 00 y en `EXPEDIENTE_COMPLETO.pdf`, recompilar todo, revisión cruzada | 1–6 | todos | ✅ 12-dic; repetir el 18 si hay cambios |

**Orden:** el estructural va antes que los planos, porque los planos usan sus medidas. Las normas y la forma no dependen de
nada y se hacen en paralelo desde el primer día.

## 2. Reparto sugerido (4 personas)

| Integrante | Responsabilidad | Entregables |
|---|---|---|
| **A — Renzo (coordinación)** | Revisar y aprobar el Vol. 05-D; tareas 3, 6 y 7; revisión final | PR del estructural fusionado; Vols. 07 y 08 actualizados; expediente completo |
| **B — Planos de obras de toma** | DXF de bocatoma (barraje, dentellones, poza, muros), desarenador y canal, con las medidas del 05-D y del 05 | 3 láminas DXF + PDF A3 |
| **C — Planos de casa de máquinas y tubería** | DXF de la casa de máquinas vertical (34 × 15 m, grúa de 50 t, bloques de 7.0 × 7.0 m), perfil de la tubería con los 4 anclajes, planta general y unifilar 13.8/138 kV | 4 láminas DXF + PDF A3 |
| **D — Normas y forma** | Tareas 4 y 5: leer las normas pendientes (empezar por E.030, E.060, E.050, CNE-S), guardar los textos en `normativa/textos/`, pasar cada uno a VERIFICADO con su cita; corregir tildes, márgenes y fechas | `requisitos.yaml` con citas; volúmenes sin advertencias de forma |

Cada uno trabaja en su propia rama y abre un PR. Quien abre el PR no lo fusiona: lo revisa otro integrante.
Los números salen solo de `13_GIS_Y_CODIGO_DE_CALCULO/calc/*.py` (regla de `CLAUDE.md`); en los planos se usan las medidas de
`resultados/estructural.json` y `resultados/resultados.json`.

## 3. Calendario

| Día | A — Renzo | B — Obras de toma | C — Casa de máquinas y tubería | D — Normas y forma |
|---|---|---|---|---|
| **Sáb 12** | Revisar el 05-D y los supuestos del terreno; fusionar el PR | Definir formato de lámina y rótulo UNA (con A) | Definir formato de lámina (con A) | E.030 y E.060: citas y zona sísmica de Limbani en el anexo vigente |
| **Dom 13** | Metrados (Vol. 07) con el 05-D | DXF bocatoma | DXF casa de máquinas vertical | E.050, CNE-S (Tabla 232-1) |
| **Lun 14** | Presupuesto (Vol. 08); revisar que el VAN/TIR siga bien | DXF desarenador | DXF perfil de tubería con anclajes | D.L. 1002, COES PR-20, RPAAE |
| **Mar 15** | Nombres en carátulas; Vol. 00 con el 05-D en el índice | DXF canal | DXF planta general | Leyes 29785 y 29763, Ley General de Minería |
| **Mié 16** | Revisar PR de B y C; **congelar a las 20:00** | Láminas a PDF A3 en el Vol. 10 | Unifilar 13.8/138 kV; láminas a PDF A3 | Correr `verificar_normativa.py`; Anexo B del Vol. 12 |
| **Jue 17** | Recompilar todo y armar `EXPEDIENTE_COMPLETO.pdf`; comprobar que pese menos de 100 MB (hoy pesa 16 MB) | Revisión cruzada: Vols. 01–04 y 05-D contra sus planos | Revisión cruzada: Vols. 05–06 y Vol. 10 | Revisión cruzada: Vols. 07–12 |
| **Vie 18** | **Subir al Aula Virtual antes de las 18:00** (cierra a las 23:00, un solo intento); impresión si se entrega en papel | Comprobar que el archivo subido abre | | |

## 4. Reglas para no fallar la fecha
1. Después del miércoles 16 a las 20:00 solo se corrigen errores; no se agrega contenido nuevo.
2. Cada PR debe compilar su volumen sin errores y dejar `verificar_normativa.py` con 0 NO CUMPLE.
3. Si una tarea se atrasa más de un día, se avisa en el grupo y A la reasigna.
4. Lo que no esté verificado en campo (geotecnia, aforos, topografía) se declara como supuesto o modelado; no se inventan datos.

## 5. Decisiones que tiene que tomar el equipo
- Formato de los planos: DXF + PDF A3 (propuesto), o A1 con rótulo de la UNA.
- Nombres y orden de los 4 integrantes en las carátulas.
- Si la entrega es solo en PDF o también impresa (si es impresa, imprimir el jueves 17).

## 6. Revisión del equipo (13 al 16 de diciembre)
Con el expediente ya compilado, cada integrante revisa su parte en `EXPEDIENTE_COMPLETO.pdf` y anota errores en un PR:
- **A (Renzo):** Vols. 00, 07 y 08. El resultado económico quedó marginal (VAN 0.89 M US$, TIR 12.3 %; negativo con +20 %
  de inversión, −20 % de precio o año seco). Decidir si se acepta así o se revisa algún supuesto de costo.
- **B:** lámina PH-01 (sección del barraje dibujada en matplotlib con medidas anteriores; la medida vigente está en PC-01) y
  DXF de desarenador y canal si da el tiempo.
- **C:** láminas PC-02 y PM-01 contra el Vol. 05-D; planta general y unifilar en DXF si da el tiempo.
- **D:** normas que faltan: CNE-S (reglas 036, 232, 234, 235), E.060 vigente (recubrimiento), E.050, Anexo 1 del RPAAE,
  COES PR-20, Ley Forestal. Descargar los PDF a mano (el entorno de Claude no puede bajarlos) y guardarlos en `normativa/textos/`.
- **Todos:** nombres de los 4 integrantes en las carátulas (`\Autor` en `comun/estilo_expediente.sty`).
