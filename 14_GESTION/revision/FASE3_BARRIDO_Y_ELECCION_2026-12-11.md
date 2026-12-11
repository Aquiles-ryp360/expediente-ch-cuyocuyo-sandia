# Fase 3 — Barrido de todos los esquemas posibles y elección del sitio (2026-12-11)

El usuario pidió evaluar todas las opciones posibles y elegir la mejor.
Scripts (`13_GIS_Y_CODIGO_DE_CALCULO/calc/`), en orden: `region_dem.py`, `caudal_regional.py`, `descargar_ingemmet.py`, `descargar_restricciones.py`,
`barrido_esquemas.py`, `detalle_sitios.py`, `capturas_fase3.py`, `mapa_barrido.py`.
Resultados: `resultados/fase3_esquemas.csv` (todos), `fase3_ranking.csv` (20 mejores sin solaparse), `fase3_detalle.csv` (análisis fino).
Figuras: `figuras/fase3_mapa_barrido.png` y `figuras/satelite/fase3_*.jpg`.

## Método
1. **Terreno:** DEM Copernicus GLO-30 de 4 hojas (‑70/‑68, ‑15/‑13), remuestreado a 60 m para el barrido; 30 m para el análisis fino.
2. **Caudal en cada tramo:** escorrentía por subcuenca de PISCO_HyM_GR2M (SENAMHI, 86 subcuencas, 1981–2016) acumulada por el DEM.
   Hay dos escenarios. El **conservador** multiplica por K = 0.587, factor que iguala GR2M a la hidrología de la Fase 2 en la captación C;
   como esa hidrología se calibró con ríos secos del altiplano, este escenario probablemente subestima las zonas lluviosas.
   El otro escenario es **GR2M tal cual**. La forma diaria es la de la serie de la Fase 2, con caudal ecológico de 15 % mensual.
3. **Esquemas:** 5 232 captaciones (cauces de 50 km² o más dentro de la provincia de Sandia). Cada una se combina con todas las casas de
   máquinas posibles hasta 15 km de río aguas abajo, con salto ≥ 40 m y pendiente ≥ 1 %. Resultan **51 222 esquemas**.
4. **Costos:** Vol. 08 reescalado: canal (o túnel, si sale más barato), tubería por peso, equipos ∝ P^0.7 y línea a la SET Ananea (recta × 1.25).
   Caudal de diseño optimizado por esquema (0.4–2 veces el caudal medio).
5. **Restricciones (GEOCATMIN-INGEMMET):**
   - Veto: polígono oficial del Paisaje Cultural Cuyocuyo (11 594.6 ha, igual a la R.V.M.) y Áreas Naturales Protegidas.
   - Penalización: zona de amortiguamiento, zonas arqueológicas (200 m), zonas urbanas, peligros geológicos (424 registros) y distancia a vías.
   - **11 478 esquemas vetados.**
6. **Análisis fino a 30 m** de los 6 mejores: perfil real, canal por cada margen siguiendo la curva de nivel, tubería, túnel alternativo,
   peligros a 300 m, concesiones mineras a 50 m, restricciones y distrito.

## Resultado (mejor variante de cada sitio)
| Sitio | Salto | Cuenca | Potencia (cons. / GR2M) | Energía (cons. / GR2M) | Inversión | LCOE (cons. / GR2M) | TIR (cons. / GR2M) | Comentario |
|---|---|---|---|---|---|---|---|---|
| **Inambari bajo, margen derecha** | 242 m | 1 142 km² | 17.1 / 23.4 MW | 86 / 132 GWh | 29.8 MUS$ | **50 / 37 US$/MWh** | **13.3 % / 18.3 %** | Canal de 2.4 km; tubería de 0.4 km; 9 concesiones mineras en el trazo |
| Patambuco, margen izquierda | 585 m | 420 km² | 19.9 / 34.0 MW | 110 / 187 GWh | 45.1 MUS$ | 59 / 49 | 10.7 % / 13.5 % | Canal de 14 km; casa de máquinas a 11 km de vía; 22 concesiones |
| Inambari alto | 350 m | 1 041 km² | 15.3 / 20.8 MW | 80 / 122 GWh | 36.0 MUS$ | 65 / 49 | 9.4 % / 13.5 % | Está aguas arriba del elegido: sirve como 2.ª etapa en cascada |
| Limbani (salto de 1 117 m) | 1 117 m | 245 km² | 14.9 / 19.1 MW | 85 / 123 GWh | 39.4 MUS$ | 67 / 52 | 9.1 % / 12.6 % | Canal de 15 km; salto extremo para una PCH |
| Sandia, zona C/D (referencia) | 493 m | 317 km² | 8.5 / 11.6 MW | 43 / 65 GWh | 22.3 MUS$ | 75 / 57 | 7.6 % / 11.2 % | El mejor sobre el río Sandia |
| Huari Huari (Vilauma) | 22–70 m | 2 029 km² | — | — | — | 79–150 | — | Río grande pero casi plano; descartado |

Precio de venta supuesto: 56.5 US$/MWh. Tasa: 12 %. Fuera del Paisaje Cultural, solo 31 de los 51 222 esquemas bajan de 56.5 US$/MWh en el escenario conservador.

## Elección: **río Inambari, tramo bajo de Limbani (margen derecha)**
- Captación: ‑13.946, ‑69.703, 1 263 m (distrito de Limbani, provincia de Sandia).
- Casa de máquinas: ‑13.926, ‑69.693, 1 021 m. El río es límite distrital: la orilla opuesta es Coasa (Carabaya).
- **Es el único de los evaluados que resulta rentable incluso con el caudal conservador**, y es el mejor en los dos escenarios.
- Tiene conducción corta (2.4 km), queda dentro del límite RER de ≤ 20 MW si se instala ≤ 20 MW, hay una vía a ~0.3 km, ningún peligro
  inventariado a menos de 300 m, y no hay paisaje cultural, ANP ni zona arqueológica cerca.
- Queda a 5.7 km de la zona de amortiguamiento del PN Bahuaja-Sonene y a 14 km del parque.

**Riesgos y pendientes de este sitio:**
1. **Minería aurífera:** 9 concesiones cruzan el trazo y hay cientos en la zona. Implica mucho sedimento, posible mercurio y conflicto social.
   Hacen falta servidumbres y acuerdos (las concesiones mineras no dan derecho superficial, pero su presencia es real) y un desarenador robusto.
2. **Conexión:** ~85 km en línea recta a Ananea (7.2 MUS$ incluidos). Es el mayor costo aislado. Conviene revisar si hay un punto del SEIN
   más cercano (sistema de Carabaya/San Gabán) y la capacidad de la barra de Ananea.
3. **Bosque montano (yungas):** el desbosque requiere autorización (Ley 29763) y la línea de base biológica pesa más.
4. **Hidrología sin aforos:** la diferencia entre escenarios es de ±30 %. Es obligatorio aforar el río.
5. El inventario de peligros es escaso en zonas remotas: que no haya registros no significa que no haya peligro. Falta geología de campo.
6. El sitio está fuera del valle Cuyocuyo–Sandia, así que **cambia el nombre y el río del proyecto**.
