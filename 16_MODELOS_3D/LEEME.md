# Modelos 3D — PCH Inambari–Limbani

Generados desde los resultados del Vol. 05-B (`13_GIS_Y_CODIGO_DE_CALCULO/resultados/turbina.json`). Si cambia el diseño,
se regeneran con:

```bash
~/.venvs/pch/bin/python 13_GIS_Y_CODIGO_DE_CALCULO/calc/stl_imprimibles.py   # STL imprimibles (sólidos cerrados)
~/.venvs/pch/bin/python 13_GIS_Y_CODIGO_DE_CALCULO/calc/modelos_3d.py        # STEP a escala real (CAD/CAE) + maqueta del grupo
```

| Archivo | Pieza real | Escala | Tamaño impreso (mm) |
|---|---|---|---|
| `stl/rodete_pelton_esc1-12.stl` | Rodete Pelton, Dp = 1.94 m, 21 cucharas | 1:12 | 205 × 205 × 49 |
| `stl/cuchara_pelton_esc1-3.stl` | Una cuchara (B = 580 mm) con raíz | 1:3 | 193 × 57 × 197 |
| `stl/inyector_tobera_esc1-15.stl` | Tobera e inyector | 1:15 | 159 × 60 × 60 |
| `stl/inyector_aguja_esc1-15.stl` | Aguja, vástago y servomotor | 1:15 | 227 × 20 × 20 |
| `step/*.step` | Mismas piezas a escala real (mm) | 1:1 | Para FreeCAD, SolidWorks o simulación |

Todos los STL se verificaron como **sólidos cerrados (estancos) de un solo cuerpo**: booleanas con manifold3d.

## Recomendaciones de impresión (FDM)
- Material: PLA o PETG; capa de 0.16–0.20 mm; 3 perímetros; relleno del 15–20 %.
- **Rodete**: imprimir acostado sobre una cara del disco; activar soportes solo desde la placa, porque las cucharas sobresalen.
- **Cuchara**: imprimir con la raíz hacia abajo y soportes en árbol dentro de las cazoletas; en resina sale mejor el filo.
- **Inyector**: tobera de pie sobre la brida; aguja acostada. Encajan en conjunto: la aguja entra en la tobera.
- Si la impresora tiene menos de 210 mm de cama, escalar el rodete a 1:15 en el laminador (≈ 164 mm).

Pendiente: confirmar el tipo de impresora y el volumen de impresión para fijar escalas definitivas (PLANTEAMIENTO §8).
