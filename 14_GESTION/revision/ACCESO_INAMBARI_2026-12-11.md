# Accesibilidad al sitio Inambari bajo (2026-12-11)

Fuentes: red vial oficial del MTC (GEOCATMIN: nacional, departamental, vecinal) + OpenStreetMap (Overpass, 14 820 tramos) + Esri World Imagery.
Scripts: `calc/descargar_osm.py`, `calc/accesibilidad.py`, `calc/capturas_acceso.py`. Salidas: `resultados/acceso.json`, `gis/acceso_rutas.geojson`, `figuras/satelite/acceso_PU503.jpg`.

| Ruta | Longitud | Composición |
|---|---|---|
| Juliaca → casa de máquinas | **234 km** | PE-34H > … > PE-34K > PU-106 > **PU-503**; 75 km asfaltados, ~45 km de vecinal, ~18 km afirmados |
| Ananea (SET) → casa de máquinas | 121 km | PE-34L > PU-110 > PE-34H > PE-34K > PU-104 > PU-106 > PU-503 |
| **Limbani → casa de máquinas** | **33 km** | PU-106 (5 km) + **PU-503: 23.4 km de trocha y 4.5 km sin afirmar**; termina a 308 m de la casa de máquinas |

- OpenStreetMap no registra vías a menos de 3 km de las obras. La ruta existe en el **registro oficial del MTC (PU-503)**.
- En la imagen se ven caminos en la zona de la casa de máquinas y cerca de Limbani. En los ~20 km intermedios, la trocha no se distingue bajo el bosque.
- La departamental PU-108 (Boca Limbani), a 6 km, figura **en proyecto**: no se cuenta.

## Conclusión
**Accesible con mejora de vía.** "Trocha" en el clasificador del MTC es un camino angosto que no sirve para carga pesada. El proyecto incluye:
1. Mejorar 28 km de la PU-503 a **afirmado** (calzada de 4.0 m, pendiente ≤ 10 %, badenes y pontones), más 0.3 km de acceso nuevo.
   Costo referencial: 100 000 US$/km (supuesto; validar con un estudio de la vía).
2. Logística de carga pesada: transformadores sin aceite (transporte en nitrógeno), grupos desarmados (rotor y estator por separado) y
   tubería en virolas de 6 m. **La pieza más pesada se limita a ~25 t.**
3. Verificación en campo del tramo intermedio (puentes, ancho y radios de curva) **antes de los estudios definitivos**.
