# Matriz normativa — catálogo de normas

> **Regla de oro:** una norma de este catálogo no "cuenta" para el diseño hasta que sus exigencias concretas
> están en `requisitos.yaml` como requisitos atómicos, con artículo, criterio y (si se puede) un chequeo automático.
> El texto oficial se guarda en `textos/` para poder buscarlo con `grep` en cualquier sesión futura.

## Cómo se evita que un criterio "se olvide"

1. **Texto oficial local**: cada norma se descarga a `textos/<CODIGO>.pdf` y se extrae a `textos/<CODIGO>.txt`
   (`pdftotext -layout`). Así cualquier sesión puede buscar con `grep -n "caudal ecológico" normativa/textos/*.txt`
   en vez de depender de la memoria.
2. **Requisitos atómicos**: cada exigencia se copia a `requisitos.yaml` con id, artículo, cita literal y componente.
   Un PDF de 200 páginas se convierte en, por ejemplo, 15 requisitos concretos.
3. **Chequeo automático**: si el requisito es numérico, se le pone una expresión en `chequeo:`; el script
   `verificar_normativa.py` lo evalúa contra los resultados del cálculo cada vez.
4. **Cobertura**: el verificador lista los componentes que no tienen ningún requisito (huecos).
5. **`CLAUDE.md`** en la raíz obliga a cada sesión a leer este sistema antes de decidir algo de diseño.

Procedimiento para incorporar una norma nueva (o un PDF que pase el usuario):
1. Guardar el PDF en `textos/` con el código del catálogo y extraer el `.txt`.
2. Leerlo completo; por cada artículo que imponga algo al proyecto, crear un requisito en `requisitos.yaml`.
3. Llenar `cita` (≤ 2 líneas literales) y `articulo` con página; poner `estado: VERIFICADO`.
4. Correr `python normativa/verificar_normativa.py --md` y anotar el cambio en `14_GESTION/BITACORA.md`.

## Catálogo

Estado: ✅ texto oficial descargado y leído · 🟡 identificado, falta descargar/verificar vigencia · ❓ número o vigencia dudosos

### Marco eléctrico
| Código | Norma | Entidad | Qué regula para este proyecto | Estado |
|---|---|---|---|---|
| LCE | D.L. 25844, Ley de Concesiones Eléctricas, y su Reglamento D.S. 009-93-EM (textos actualizados) | MINEM | Concesión temporal (estudios) y definitiva (generación), servidumbres | ✅ ley (art. 3, texto a jun-2020) · 🟡 reglamento |
| DL1002 | D.L. 1002, promoción de generación con RER, y su reglamento vigente | MINEM / OSINERGMIN | Calificación RER (hidro ≤ 20 MW), subastas, prioridad de despacho | ✅ art. 3 leído por web (2026-12-12; sin PDF local) |
| LEY28832 | Ley 28832, desarrollo eficiente de la generación | MINEM | Contratos, licitaciones, mercado | 🟡 |
| COES-PR20 | Procedimiento Técnico COES PR-20: ingreso, modificación y retiro de instalaciones en el SEIN | COES | Pre-operatividad, operatividad, requisitos de conexión | 🟡 |
| COES-OTROS | Procedimientos COES de regulación primaria de frecuencia, telecontrol y registros | COES | Gobernador, SCADA, medición | ❓ identificar números |
| CNE-S-2011 | Código Nacional de Electricidad – Suministro 2011 (R.M. 214-2011-MEM/DM) | MINEM | Distancias de seguridad, puesta a tierra, subestaciones, líneas | ✅ Reglas 036, 219, 232, 234, 235 leídas (2026-12-11) |
| CNE-U-2006 | Código Nacional de Electricidad – Utilización (R.M. 037-2006-MEM/DM) | MINEM | Instalaciones interiores de la casa de máquinas | 🟡 |
| NTCSE | Norma Técnica de Calidad de los Servicios Eléctricos (D.S. 020-97-EM y modificatorias) | MINEM / OSINERGMIN | Tolerancias de tensión, frecuencia, interrupciones | ✅ num. 5.1.2 leído por web (2026-12-12) |
| RESESATAE | Reglamento de Seguridad y Salud en el Trabajo con Electricidad (R.M. 111-2013-MEM/DM) | MINEM | Seguridad en montaje y operación | 🟡 |

### Agua
| Código | Norma | Entidad | Qué regula | Estado |
|---|---|---|---|---|
| LRH | Ley 29338, Ley de Recursos Hídricos, y su Reglamento (D.S. 001-2010-AG) | ANA | Uso no consuntivo, licencias, caudal ecológico, fajas marginales | 🟡 |
| ANA-PROC | Reglamento de procedimientos administrativos para derechos de uso de agua (R.J. ANA vigente) | ANA | Acreditación de disponibilidad hídrica, autorización de obras, licencia | ❓ identificar R.J. vigente |
| ANA-CAUDAL-ECO | R.J. 267-2019-ANA, Lineamientos generales para determinar caudales ecológicos (deroga la R.J. 154-2016-ANA) | ANA | Método del caudal ecológico, series ≥ 20 años, monitoreo | ✅ leído (OCR; sin derogatoria encontrada al 2026-12-11) |
| ANA-FAJA | Reglamento para la delimitación de fajas marginales | ANA | Ubicación de obras junto al río | 🟡 |
| ECA-AGUA | Estándares de Calidad Ambiental para Agua (D.S. 004-2017-MINAM) | MINAM | Calidad del agua devuelta y purgas | 🟡 |

### Ambiental, social y cultural
| Código | Norma | Entidad | Qué regula | Estado |
|---|---|---|---|---|
| LGA | Ley 28611, Ley General del Ambiente | MINAM | Principios, responsabilidad ambiental | 🟡 |
| SEIA | Ley 27446 del SEIA y su Reglamento (D.S. 019-2009-MINAM) | MINAM | Certificación ambiental obligatoria | ✅ art. 3 leído por web (2026-12-12, parcial) |
| RPAAE | Reglamento de Protección Ambiental en Actividades Eléctricas (D.S. 014-2019-EM) y modificatorias | MINEM-DGAAE | Categoría del instrumento, contenido del EIA | ✅ Anexo 1 leído (2026-12-11): EIA-sd · modificatorias sin descargar (D.S. 011-2026-EM ❓) |
| LEY-ANP | Ley 26834 de Áreas Naturales Protegidas y su reglamento | SERNANP | Compatibilidad si hay superposición con ANP o zona de amortiguamiento | 🟡 |
| LEY-FORESTAL | Ley 29763, Ley Forestal y de Fauna Silvestre, y reglamentos | SERFOR | Desbosque en trazo de canal, tubería y línea | 🟡 |
| CULTURA-CIRA | Reglamento de Intervenciones Arqueológicas vigente; CIRA / certificado vigente | Min. Cultura | Certificado y monitoreo arqueológico | ❓ (expediente cita R.V.M. 356-2024-VMPCIC/MC) |
| CULTURA-CUYOCUYO | R.V.M. 000016-2021-VMPCIC/MC, Paisaje Cultural Cuyocuyo | Min. Cultura | Evaluación previa de obras que impacten el paisaje (11 594.74 ha) | ✅ leído · falta el plano PP-001-2020 |
| AGROBIO-CUYOCUYO | R.M. 0342-2019-MINAGRI, Zona de Agrobiodiversidad Andenes de Cuyocuyo (6 554.82 ha) | MIDAGRI | Compatibilidad de obras con la zona | 🟡 **nuevo** (fuente secundaria) |
| CONSULTA-PREVIA | Ley 29785 de consulta previa y su reglamento (D.S. 001-2012-MC) | Min. Cultura / MINEM | Consulta si se afectan derechos colectivos de pueblos indígenas | ✅ art. 2 leído por web (2026-12-12) |
| CC | Ley 24656, Ley General de Comunidades Campesinas | — | Acuerdos y uso de tierras comunales | 🟡 **nuevo** |
| RUIDO | ECA para ruido (D.S. 085-2003-PCM) | MINAM | Ruido de casa de máquinas | 🟡 **nuevo** |

### Civil y estructural (Reglamento Nacional de Edificaciones)
| Código | Norma | Qué regula | Estado |
|---|---|---|---|
| RNE-E020 | E.020 Cargas | Cargas de diseño | 🟡 |
| RNE-E030 | E.030 Diseño sismorresistente | Zona sísmica, espectro | ✅ Z, U, C/R (2026) y zona de Limbani (anexo 2016) leídos por web |
| RNE-E050 | E.050 Suelos y cimentaciones | EMS, capacidad portante | ✅ art. 3 leído (2026-12-11) |
| RNE-E060 | E.060 Concreto armado | Diseño de concreto, durabilidad | ✅ texto vigente 2009: Tabla 4.2 y art. 7.7 leídos (2026-12-11) |
| RNE-E090 | E.090 Estructuras metálicas | Puente grúa, estructuras de la LT | 🟡 |
| RNE-A130 | A.130 Seguridad (evacuación, incendio) | Casa de máquinas | 🟡 |

### Estándares técnicos internacionales (no son ley en el Perú; se usan como criterio de diseño y en especificaciones)
| Código | Estándar | Uso |
|---|---|---|
| ASCE-M79 | ASCE Manual of Practice 79, Steel Penstocks | Tubería forzada: espesores, anclajes, apoyos |
| ASME-VIII | ASME BPVC Sección VIII (referencia) | Soldadura y presión |
| AWWA-M11 | AWWA M11 Steel Pipe | Tubería, juntas |
| IEC-60041 | IEC 60041 Ensayos de recepción en campo de turbinas | Pruebas de rendimiento |
| IEC-60193 | IEC 60193 Ensayos de modelo | Curvas de colina |
| IEC-60609 | IEC 60609 Erosión por cavitación / abrasión | Garantías de desgaste en cucharas |
| IEC-61362 | IEC 61362 Especificación de sistemas de regulación de turbinas | Gobernador |
| IEC-62006 | IEC 62006 Ensayos de recepción de pequeñas centrales | Puesta en servicio |
| IEC-60034-1 | IEC 60034-1 Máquinas eléctricas rotativas | Generador: potencias, calentamiento, sobrecargas |
| IEC-60034-33 | IEC 60034-33 Hidrogeneradores síncronos | Generador |
| IEEE-421 | IEEE 421.1/421.5 Sistemas de excitación | Excitación y modelos |
| IEEE-C37.102 | IEEE C37.102 Guía de protección de generadores | Protecciones (ANSI 87G, 40, 32, 46, 64, 81, 59, 27, 24…) |
| IEEE-1020 | IEEE 1020 Control de pequeñas centrales hidroeléctricas | Control y automatización |
| IEC-60076 | IEC 60076 Transformadores de potencia | Transformador |
| IEC-62271 | IEC 62271 Aparamenta de alta tensión | Celdas y patio |
| IEEE-80 | IEEE 80 Puesta a tierra de subestaciones | Malla de tierra |
| ISO-21940 | ISO 21940-11 Equilibrado de rotores | Calidad de equilibrado del rodete |
| IEC-61850 | IEC 61850 Comunicaciones en subestaciones | SCADA |

### Criterios técnicos del proyecto
| Código | Fuente |
|---|---|
| CRIT-PCH | Criterios de práctica de PCH (OLADE, Ortiz Flórez, ESHA *Guide on how to develop a small hydropower plant*, USBR) adoptados por el proyecto y registrados en `requisitos.yaml` |

## Referencias normativas a descargar (orden de prioridad)
1. ANA-CAUDAL-ECO (define Qd) → 2. LCE + reglamento (umbral de concesión, servidumbres) → 3. DL1002 + reglamento RER
→ 4. CNE-S-2011 (distancias, tierra) → 5. COES-PR20 → 6. RPAAE + modificatorias → 7. RNE E.030/E.060
→ 8. Ley 29785 + base de datos de pueblos indígenas → 9. resto.
