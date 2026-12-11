# Revisión de coherencia del avance (50 %) — 2026-12-10

Revisión hecha sobre el commit `4c0603c` ("Expediente técnico PCH Cuyocuyo-Sandia (avance 50%)").
Evidencias en `14_GESTION/revision/evidencias/`.

> **Corrección 2026-12-11 (manda `FASE1_SITIO_2026-12-11.md`).** Con el DEM de 30 m, tres datos de C1–C4 de abajo resultaron inexactos:
> (a) los dos ríos grandes se juntan en ‑14.4186, ‑69.4956 a ~2 800 m, no cerca de ‑14.43°;
> (b) la cuenca en la captación es 168.6 km², no 410; (c) la casa de máquinas original queda a ~1.15 km del cauce más próximo (la captación, a ~0.6 km)
> (los 2.4 km eran medidos sobre el mismo paralelo).

## 1. Veredicto general

El expediente está **bien armado como cadena de cálculo** (un CSV de caudales → `calculos.py` → macros LaTeX →
volúmenes PDF): si cambian los datos, todo se recalcula. La **ingeniería interna es coherente** (Qd, D, Hn,
Pelton, generador, transformador se encadenan bien).

El problema está en los **datos de entrada del sitio**, que son de gabinete o inventados, y en que faltan
entregables de un proyecto real (CAD, 3D, control, estructural, geotecnia). **Antes de diseñar más hay que
fijar el sitio real**; si no, todo lo que se dibuje se tendrá que rehacer.

## 2. Hallazgos críticos (bloquean el diseño)

| # | Hallazgo | Evidencia | Consecuencia | Acción |
|---|---|---|---|---|
| C1 | **Coordenadas fuera del río.** Captación (‑14.4478, ‑69.5265) está a **3 780 m** según el DEM y la casa de máquinas (‑14.4114, ‑69.5090) a **3 923 m**. El expediente les asigna 3 240 y 2 940 m. | DEM Copernicus 90 m vía Open‑Meteo (`dem_malla_*.json`). En la latitud ‑14.41 el cauce está en lon ≈ ‑69.487 (≈2 730 m), **2.4 km al este** del punto de la casa de máquinas. | Planos PU‑01, PG‑01, KML, trazo de LT y perfil no corresponden al terreno. | Relocalizar obras sobre el talweg real con DEM de 30 m (o 12.5 m) y delimitar la cuenca. |
| C2 | **Cotas "interpoladas entre capitales"** (`calculos.py` línea 36). Las cotas 3 240/2 940 sí son plausibles para el río a esas latitudes, pero no salen de un perfil real. | Perfil DEM del talweg: Cuyocuyo ≈3 450 m → ‑14.446 ≈3 250 m → ‑14.42 ≈2 870–2 990 m → Sandia ≈2 200 m (pendiente media ≈6.5 %). | El salto bruto de 300 m es razonable, pero la longitud real de canal/tubería depende del perfil. | Extraer perfil longitudinal y secciones del DEM; recalcular `L_canal`, `L_tub`, `Z_cap`, `Z_cm`. |
| C3 | **Hay dos brazos de río** a la latitud de la captación (lon ≈ ‑69.531 y ≈ ‑69.491) que confluyen cerca de ‑14.43. | Malla DEM. | Hay que decidir si se capta antes o después de la confluencia: cambia el área de cuenca y el caudal. | Delimitar ambas subcuencas y elegir. |
| C4 | **Serie de caudales sintética** (lluvia–escorrentía con ruido aleatorio, semilla 2026). Área 410 km², P = 950 mm, C = 0.50 **adoptados**, no medidos. | `generar_serie_referencial.py`. GloFAS v4 (5 km) no resuelve la cuenca (celdas mal enrutadas: da 1.6 m³/s en Sandia y 11.9 a la latitud de captación); sólo confirma el orden de magnitud 3–12 m³/s. | Qd, potencia, energía, VAN y todos los equipos dependen de esto. | Usar PISCO‑HyD (SENAMHI) + estaciones pluviométricas SENAMHI (Cuyocuyo, Sandia, Limbani, Patambuco) + área real del DEM; validar con aforos si existen (ANA‑SNIRH). |
| C5 | **Punto de conexión al SEIN no definido.** Se asume una "SET de llegada al sur de Sandia" de 60 kV a 10.5 km. No está verificado que exista una barra de 60 kV en Sandia. | `geo_comun.py`, Vol. 01 §Sistema eléctrico. | Si la barra más cercana está lejos, cambian la tensión, la línea, el presupuesto y la viabilidad. | Revisar el sistema de Electro Puno / COES (diagramas unifilares del SEIN y planes de inversión); fijar el punto real. |

## 3. Hallazgos importantes (corregir en el rediseño)

| # | Hallazgo | Detalle | Acción |
|---|---|---|---|
| I1 | **Generador sin margen.** Pe/unidad = 3 598 kW; S = 3 598/0.90 = **3 998 kVA** → se adopta 4 000 kVA (margen 0.05 %). | `Sg_nom = ceil(Sg/250)*250`. | Adoptar ≥ 10–15 % de margen (p. ej. 4 500 kVA) o justificar fp 0.85 con sobrecarga continua según IEC 60034‑1. |
| I2 | **Caudal ecológico = 10 % del caudal medio mensual.** No está ligado a la metodología oficial ANA vigente. | `Qeco_mes = 0.10 * est["mean"]`. | Aplicar la metodología de la R.J. ANA vigente (ver `normativa/`) y registrar el criterio en `requisitos.yaml`. |
| I3 | **No hay represa ni regulación**: es central de pasada con barraje fijo. Es una decisión válida, pero no está justificada frente a una regulación diaria. | Vol. 01. | Evaluar reservorio de regulación horaria en la cámara de carga (punta vs. fuera de punta) y documentar la decisión. |
| I4 | **Desarenador con d = 0.20 mm para H ≈ 300 m en Pelton.** Es el límite superior usual; las cucharas sufren abrasión con cuarzo. | `d_mm = 0.20`. | Revisar con estudio sedimentológico (contenido de cuarzo); considerar d = 0.15 mm. |
| I5 | **Golpe de ariete sólo por Michaud** con cierre de 20 s y sin deflector modelado. | `calculos.py` §6. | Simular transitorios (método de las características) con rechazo de carga y deflector; verificar presión mínima (columna) en el perfil real. |
| I6 | **Anclajes con ángulo único de 15°** y sin perfil real. | `dth = radians(15)`. | Recalcular anclajes en cada quiebre del perfil real. |
| I7 | **Geología/geotecnia sin datos.** | Vol. 11. | Consultar GEOCATMIN (INGEMMET) y estudios de peligros (deslizamientos, huaicos) en el valle. |
| I8 | **Precios unitarios referenciales**. | Vol. 08. | Actualizar con CAPECO/Revista Costos y cotizaciones de equipos; comparar con US$/kW de PCH RER peruanas. |

## 4. Lo que falta para un "proyecto completo"

1. **Planos CAD** (DXF/DWG) con rótulo, escalas y cotas: hoy son PNG/PDF de matplotlib.
2. **Modelos 3D imprimibles** (STL/STEP): rodete, cuchara, inyector (tobera + aguja + deflector), carcasa, distribuidor; modelos de las obras civiles a escala.
3. **Control y automatización**: regulador de velocidad (gobernador electro‑hidráulico), sistema de excitación, lógica de arranque/parada/emergencia, SCADA, protecciones del generador y transformador (funciones ANSI), telecontrol COES.
4. **Diseño electromagnético del generador** (dimensiones principales, refrigeración) y elección del tipo de alternador.
5. **Diseño estructural**: estabilidad del barraje (volteo, deslizamiento, subpresión), muros, canal, cámara de carga, anclajes, casa de máquinas (E.030 sismo, E.060 concreto).
6. **Estudios básicos reales**: topografía (DEM → luego levantamiento), hidrología, sedimentos, geología, ambiental, arqueología, social (consulta previa si aplica).
7. **Matriz normativa trazable** con requisitos atómicos verificados (ver `normativa/`).
8. **Manual de operación y mantenimiento**, plan de pruebas y puesta en servicio.

## 5. Lo que está bien y se conserva

- Arquitectura de cálculo reproducible (CSV → Python → LaTeX).
- Selección Pelton de eje horizontal, 2 unidades × 2 inyectores, 514 rpm (14 polos, 60 Hz): coherente para Hn ≈ 290 m y 1.5 m³/s por unidad (ns por chorro ≈ 21.9; D/d ≈ 11.1).
- Optimización de Qd por VAN y de D por costo anual mínimo.
- Puesta a tierra por IEEE 80, cortocircuito por unidad, SSAA.
- Estructura de 13 volúmenes.
