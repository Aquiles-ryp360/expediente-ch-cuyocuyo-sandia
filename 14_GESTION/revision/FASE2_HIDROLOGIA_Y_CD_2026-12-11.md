# Fase 2 — Hidrología y comparación C / D (2026-12-11)

Scripts (en `13_GIS_Y_CODIGO_DE_CALCULO/calc/`): `hidrologia_fase2.py`, `trazos_CD.py`, `comparar_CD.py`, `mapa_CD.py`.
Resultados: `resultados/fase2_*.json|csv`. Series: `datos/caudales_diarios_fase2.csv` (escenario medio) y `datos/caudales_fase2_escenarios.csv`.
C y D captan en el mismo punto (‑14.4156, ‑69.4931; 2 795 m; 310.3 km²): la hidrología es común.

## 1. Hidrología
**No existen aforos del río Sandia entre las fuentes encontradas.** La serie diaria 1981–2016 (36 años) es MODELADA con GR4J; sus
parámetros no están calibrados contra caudal medido, sólo condicionados a ríos vecinos aforados. Antes de construir hay que aforar ≥ 1 año.

| Dato | Valor | Fuente |
|---|---|---|
| Lluvia normal de la cuenca, 1991–2020 | 680 mm/año | Estaciones Cuyo Cuyo (695) y Ananea (611). Enero y noviembre de Cuyo Cuyo verificados en boletines SENAMHI; el resto vía Wikipedia, que cita al SENAMHI |
| Lluvia normal 1981–2010 | 844 mm/año | Atlas climático SENAMHI (Cuyo Cuyo 887, Ananea 641) |
| Forma diaria | PISCOp v2.1 | Corregida por mes: el producto daba 380 mm/año |
| Escorrentía de ríos vecinos aforados | Huancané 25.7 %, Coata 35.7 %, Ilave 26.4 %, Ramis 22.2 % | Roche et al., HISBOL/ORSTOM (biblioteca INGEMMET), 1968–1987 |

| Escenario | Escorrentía | Q medio | Q50 | Q95 |
|---|---|---|---|---|
| Bajo | 25.7 % | 1.76 m³/s | 0.88 | 0.23 |
| **Medio** | 32 % | **2.20 m³/s** | 1.13 | 0.27 |
| Alto (lluvia 1981–2010) | 38.3 % | 3.26 m³/s | 1.72 | 0.45 |
| Medio con más estiaje | 32 % | 2.20 m³/s | 1.48 | 0.54 |

- Rendimiento medio de 7.1 l/s/km², entre Huancané (5.8) y Coata (10.0). Suches, vecino al sur, rinde menos (≈3.5): riesgo a la baja.
- Reemplaza los 2.7 m³/s de la Fase 1, que usaban una escorrentía de 39 %.
- **Supuesto sensible:** caudal de agosto–setiembre = 25 % del medio anual (40 % en la sensibilidad).
- Caudal ecológico, 15 % mensual (R.J. 267-2019-ANA): 0.08 m³/s en setiembre a 0.88 m³/s en febrero.
- Avenidas: **Q100 = 295 m³/s, Q500 = 435 m³/s** (hidrograma triangular, CN 78 supuesto). La transposición regional da 72–214 m³/s para 100 años;
  se adopta el mayor. El expediente original usaba 112 m³/s: **la bocatoma estaba subdimensionada para este sitio**.

## 2. Comparación C / D (Qd = 2.0 m³/s, escenario medio)
| | C, margen izquierda | C, margen derecha | D, margen izquierda | D, margen derecha |
|---|---|---|---|---|
| Potencia | 4.8 MW | 4.8 MW | 7.6 MW | 7.6 MW |
| Energía | 22.9 GWh | 22.9 GWh | 36.3 GWh | 36.3 GWh |
| Canal / tubería (m) | 4 545 / 462 | 5 230 / 434 | 8 254 / 674 | 7 568 / 835 |
| Inversión | 16.2 MUS$ | 16.9 MUS$ | 22.7 MUS$ | 22.2 MUS$ |
| Costo de la energía (LCOE) | 102 US$/MWh | 106 | 90 | 88 |
| VAN al 12 % y 56.5 US$/MWh | −8.4 MUS$ | −9.2 | −9.8 | −9.3 |
| Ladera > 70 % de pendiente | 80 % | 74 % | 70 % | 67 % |
| Peligros INGEMMET | Puntos inventariados a > 580 m; cruza la margen del deslizamiento antiguo Tucosenco | Zona crítica a ~170 m, derrumbe Iguapa a ~115 m | Igual que C izquierda, más la quebrada con abanico de huaico y andenes | **Cruza el deslizamiento activo de Ayo** (peligro alto, INGEMMET A7805, set-2026) |

Con túnel (2 500 US$/m supuesto) se evita la ladera, pero el LCOE sube a 146 (C) y 131 (D) US$/MWh.
Costos: Vol. 08 reescalado; canal ×1.5 por ladera empinada; línea de 60 kV a Ananea de ~40 km. Son comparativos, no cotizaciones.

## 3. Conclusiones
1. **Ninguna es rentable** con los supuestos del expediente, ni en el escenario alto. El original daba TIR 18.4 % y LCOE 37 US$/MWh porque usaba
   casi el triple del caudal (6.18 frente a 2.20 m³/s), una línea de 10.5 km y un factor de planta de 89 % (aquí 54 %).
2. D produce ~58 % más y su energía es ~12 % más barata, pero cuesta ~40 % más, pierde más dinero en total y su mejor trazo cruza un deslizamiento activo.
3. **Recomendación: C por la margen izquierda**, con tramos en túnel o conducto enterrado donde lo pida la geología. D queda documentada como
   alternativa estudiada y descartada por riesgo geológico.
4. Verificar en campo si el canal C izquierda pisa el cuerpo del deslizamiento Tucosenco.

## 4. Idea por evaluar: alternativa E, aguas abajo de la ciudad de Sandia
El DEM muestra ~300 m de desnivel (≈2 127 → 1 827 m) en ~6.6 km, con **559 km²** de cuenca y clima más lluvioso. Con el mismo rendimiento
serían ~4 m³/s, casi el doble que en C. Aún no se revisaron peligros, conexión ni uso del suelo.

## 5. Conexión
El estudio 2025–2029 de Electro Puno no menciona ninguna SET en Sandia. La barra de 60 kV de Ananea aparece con 0.90 p.u. en 2025 y 1.02 p.u.
desde 2026, con el enlace de 138 kV San Rafael–Ananea previsto. La distancia de ~34 km es en línea recta al pueblo de Ananea; falta la coordenada de la SET.
