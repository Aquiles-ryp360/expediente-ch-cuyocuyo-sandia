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

Pendiente: confirmar el tipo de impresora y el volumen de impresión (se supuso una cama de 220 × 220 mm).


## Maqueta de la central (terreno real + todas las obras)

Generada con `13_GIS_Y_CODIGO_DE_CALCULO/calc/maqueta_3d.py` (≈ 10 s):

```bash
~/.venvs/pch/bin/python 13_GIS_Y_CODIGO_DE_CALCULO/calc/maqueta_3d.py
```

- **Terreno real en relieve**, como la vista 3D de un mapa: modelo de elevación libre Copernicus GLO-30 (30 m),
  zona de 4.8 × 4.8 km centrada en las obras (UTM 19S, E 424560 / N 8459220),
  cotas 969–2391 m. Escala **1:10 000 en planta y en altura** (relieve verdadero, sin exagerar).
  **9 piezas de 160 × 160 mm** (fila A al norte, columna 1 al oeste) que arman un tablero de 480 × 480 mm; código y flecha
  al norte grabados debajo; se unen con **12 pasadores Ø3 × 14 mm** (agujeros Ø3.4 mm a 4 mm de altura).
- Sobre el terreno van marcados: el río Inambari y las quebradas (surcos para pintar de azul), el canal (banqueta a su cota de
  diseño con una ranura), la tubería forzada (lomo de 1 mm), las obras (bloques) y las torres de la LT 138 kV (postes).
  El modelo de 30 m no "ve" obras de pocos metros, así que se agrandaron para que se vean.
- `T-GENERAL`: la misma zona en **una sola pieza** de 192 × 192 mm a 1:25 000.
- **Obras con las medidas del expediente** (Vols. 05, 05-D, 05-F y PC-01/02/03, PM-01): bocatoma, canal, desarenador,
  cámara de carga, tubería forzada completa con anclajes y silletas, casa de máquinas con los 2 grupos (techo desmontable y
  puente grúa aparte) y subestación 13.8/138 kV.
- `plano_de_armado.pdf`: cuadrícula de piezas sobre el relieve, ubicación de las obras, tabla de piezas y guía de impresión.
  Vistas en `maqueta/png/`. Todo el detalle numérico en `maqueta/resumen_maqueta.json`.

| Archivo | Pieza | Escala | Tamaño (mm) | Volumen (cm³) |
|---|---|---|---|---|
| `maqueta/terreno/T-C1_terreno_1-10000.stl` | Terreno pieza C1 | 1:10 000 | 160 × 160 × 147 | 1969 |
| `maqueta/terreno/T-B1_terreno_1-10000.stl` | Terreno pieza B1 | 1:10 000 | 160 × 160 × 136 | 2026 |
| `maqueta/terreno/T-A1_terreno_1-10000.stl` | Terreno pieza A1 | 1:10 000 | 160 × 160 × 142 | 2253 |
| `maqueta/terreno/T-C2_terreno_1-10000.stl` | Terreno pieza C2 | 1:10 000 | 160 × 160 × 141 | 1859 |
| `maqueta/terreno/T-B2_terreno_1-10000.stl` | Terreno pieza B2 | 1:10 000 | 160 × 160 × 80 | 1006 |
| `maqueta/terreno/T-A2_terreno_1-10000.stl` | Terreno pieza A2 | 1:10 000 | 160 × 160 × 117 | 1512 |
| `maqueta/terreno/T-C3_terreno_1-10000.stl` | Terreno pieza C3 | 1:10 000 | 160 × 160 × 151 | 2215 |
| `maqueta/terreno/T-B3_terreno_1-10000.stl` | Terreno pieza B3 | 1:10 000 | 160 × 160 × 94 | 1340 |
| `maqueta/terreno/T-A3_terreno_1-10000.stl` | Terreno pieza A3 | 1:10 000 | 160 × 160 × 83 | 923 |
| `maqueta/terreno/PASADOR_3x14mm.stl` | Pasador de unión Ø3 × 14 mm | — | 14 × 3 × 3 | 0 |
| `maqueta/terreno/T-GENERAL_terreno_1-25000.stl` | Terreno general (una pieza) | 1:25 000 | 192 × 192 × 62 | 1032 |
| `maqueta/obras/O1_bocatoma_1-250.stl` | Bocatoma (barraje, poza, muros, limpia, ventana) | 1:250 | 176 × 172 × 54 | 760 |
| `maqueta/obras/O2_canal_tramo_tipo_1-100.stl` | Canal de conducción, tramo tipo de 15 m | 1:100 | 150 × 115 × 62 | 577 |
| `maqueta/obras/O3a_desarenador_1-250.stl` | Desarenador: cámara de distribución y naves | 1:250 | 191 × 132 × 24 | 266 |
| `maqueta/obras/O3b_desarenador_1-250.stl` | Desarenador: transición de salida | 1:250 | 120 × 132 × 20 | 227 |
| `maqueta/obras/O4_camara_de_carga_1-250.stl` | Cámara de carga, aliviadero lateral, rejilla y anclaje A1 | 1:250 | 196 × 64 × 55 | 462 |
| `maqueta/obras/O5a_tuberia_forzada_1-1000.stl` | Tubería forzada: parte alta (cámara de carga, A1, A2) | 1:1000 | 176 × 40 × 120 | 460 |
| `maqueta/obras/O5b_tuberia_forzada_1-1000.stl` | Tubería forzada: bloque de apoyo bajo la parte alta | 1:1000 | 176 × 40 × 124 | 868 |
| `maqueta/obras/O5c_tuberia_forzada_1-1000.stl` | Tubería forzada: parte baja (casa de máquinas) | 1:1000 | 198 × 40 × 126 | 422 |
| `maqueta/obras/O6a_casa_de_maquinas_1-250.stl` | Casa de máquinas: edificio con los 2 grupos | 1:250 | 188 × 108 × 64 | 209 |
| `maqueta/obras/O6b_casa_techo_1-250.stl` | Casa de máquinas: techo desmontable | 1:250 | 146 × 70 × 12 | 48 |
| `maqueta/obras/O6c_puente_grua_1-250.stl` | Casa de máquinas: puente grúa 50 t | 1:250 | 4 × 61 × 8 | 1 |
| `maqueta/obras/O7_subestacion_1-250.stl` | Subestación elevadora 13.8/138 kV | 1:250 | 188 × 124 × 62 | 170 |

Todos los archivos se verificaron como **sólidos cerrados de un solo cuerpo** y caben en una cama de **220 × 220 mm**
(supuesto: impresora común tipo Ender-3; si la cama es menor, escalar en el laminador y escalar igual los pasadores).

### Cómo imprimir la maqueta
- PLA, boquilla 0.4 mm, capa 0.2 mm, 2–3 perímetros, **relleno 8–10 % giroide** (las piezas del terreno son macizas y
  altas, hasta 15 cm: con poco relleno cada una gasta 150–250 g). Borde (brim) de 5 mm en las piezas altas.
- Sin soportes. Excepciones: el techo `O6b` se imprime **volteado** (reborde hacia arriba) y la ventana de captación de
  `O1` necesita un buen puente (si la impresora deja caer el puente, activar soportes solo ahí).
- `O5a` va encima de `O5b`, y las dos junto a `O5c` (pasadores); `O3a` y `O3b` se unen con 2 pasadores.
- Pintura sugerida: río y quebradas azul; canal, tubería y obras gris concreto; casa de máquinas y subestación de color.

### Lo que es esquemático (no son datos del expediente)
- Altura de las márgenes en la bocatoma (igual a la de los muros); ventanas y portón de la casa de máquinas; equipos del patio
  de la subestación (pórticos, polos y transformador simplificados); la transición canal–cámara de carga se dibuja en 20 m.
- La ubicación de la subestación en el terreno es referencial (entre la casa de máquinas y la torre E-001).
- En el terreno, el canal se marca a su cota de diseño; como el modelo de 30 m suaviza el fondo del valle, en algunos tramos
  aparece como una banqueta elevada de 1–3 mm.
