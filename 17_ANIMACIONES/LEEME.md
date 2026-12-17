# Animaciones — PCH Inambari–Limbani

Video técnico que recorre **toda la central siguiendo el agua**, de la bocatoma a la red, con las medidas, caudales y cotas
del expediente. Cada parte se explica con textos en pantalla, etiquetas sobre las obras, una tabla de datos y, donde
ayuda, un gráfico (sección del canal, presión en la tubería con golpe de ariete, potencia en cada etapa).

| Archivo | Contenido |
|---|---|
| `PCH_Inambari-Limbani_recorrido_del_agua.mp4` | Video completo, 1920 × 1080, 24 cuadros/s, ≈ 3 min 25 s, sin audio |
| `PCH_Inambari-Limbani_recorrido_del_agua.srt` | Los textos del video como subtítulos (para leerlos aparte o traducirlos) |
| `PCH_Inambari-Limbani_recorrido_del_agua_narrado.mp4` | **Versión con narración en español y fondo suave**, 1920 × 1080, ≈ 3 min 32 s, 71 MB (cabe en el límite de 100 MB del Aula Virtual) |
| `PCH_Inambari-Limbani_recorrido_del_agua_narrado.srt` | Subtítulos de lo que dice la voz, sincronizados con la versión narrada |
| `PCH_Inambari-Limbani_narracion.mp3` | Solo el audio (voz + fondo) de la versión narrada |
| `PCH_Inambari-Limbani_recorrido_del_agua_narrado_v2.mp4` | **Versión 2, la que se entrega**: los 14 capítulos más 5 capítulos explicativos nuevos (A–E), voz en todos, 1920 × 1080, ≈ 6 min 30 s, < 100 MB |
| `PCH_Inambari-Limbani_recorrido_del_agua_narrado_v2.srt` | Subtítulos de la voz de la versión 2 (los capítulos nuevos, sincronizados palabra por palabra) |
| `capitulos/capNN.mp4` | Cada capítulo por separado (no se sube al repositorio por su peso; se generan con `--caps`) |
| `fotos/NN_*.png` | Una imagen fija de cada capítulo, para el informe o las diapositivas |

## Capítulos

| N.° | Capítulo | Duración | Qué muestra |
|---|---|---|---|
| 1 | Portada | 9 s | Vuelo sobre el valle del Inambari con las obras |
| 2 | Esquema general | 16 s | El agua recorre toda la ruta (bocatoma → canal → desarenador → cámara → tubería → casa de máquinas → río) y las cifras de la central |
| 3 | Bocatoma | 18 s | Barraje fijo de 1.5 m, ventana de captación con rejilla, muros de encauzamiento, desripiador; Q captado 11.28 m³/s, avenida 930 m³/s |
| 4 | Canal de conducción | 16 s | Vuelo a lo largo del canal de 2.44 km; sección 3.30 × 2.20 m, tirante 1.64 m, 1.98 m/s |
| 5 | Desarenador | 16 s | 4 naves de 6.40 × 31 m; la arena de 0.20 mm cae al fondo (vista acelerada ×12) |
| 6 | Cámara de carga | 12 s | 15 × 8 m, sumergencia de 2.60 m, aliviadero de 33 m |
| 7 | Tubería forzada | 18 s | Ø 1.95 m, 390 m, 43 silletas y 4 anclajes; gráfico de presión estática y con golpe de ariete |
| 8 | Casa de máquinas | 12 s | Exterior y, sin techo, los 2 grupos y el puente grúa de 50 t |
| 9 | Turbina Pelton y generador | 26 s | Anillo distribuidor, 3 inyectores, chorros de 0.18 m a 66 m/s sobre el rodete de 21 cucharas y el generador de 24 polos |
| 10 | Regulación y protección | 12 s | Disparo: el deflector se cruza en ~1 s y la aguja cierra en 20 s (sobrepresión máxima 13.6 m) |
| 11 | Restitución al río | 8 s | Canal de descarga y vuelta del agua al Inambari |
| 12 | Subestación y conexión al SEIN | 18 s | Transformador de 25 MVA 13.8/138 kV, pórtico de salida y línea de 112.5 km a la SE Ananea |
| 13 | Resumen | 14 s | De 23.9 MW del salto bruto a 20.0 MW en bornes; 118 GWh al año, factor de planta 67 % |
| 14 | Créditos | 10 s | Integrantes y fuentes |

## Cómo se hizo y cómo regenerarlo

Todo sale del código, sin programas de diseño: un motor 3D propio en Python (moderngl, OpenGL sin pantalla) en
`13_GIS_Y_CODIGO_DE_CALCULO/calc/animacion/`. Las cifras se leen de `resultados/*.json` (los mismos cálculos del
expediente) y las obras son los sólidos de la maqueta (`16_MODELOS_3D/maqueta`) y los STL del rodete y del inyector.

```bash
cd 13_GIS_Y_CODIGO_DE_CALCULO/calc/animacion
~/.venvs/pch/bin/python animacion.py --fotos --W 960 --H 540   # imágenes de prueba (≈ 15 s)
~/.venvs/pch/bin/python animacion.py --prev                     # vista previa rápida en 17_ANIMACIONES/previa.mp4 (≈ 7 min)
~/.venvs/pch/bin/python animacion.py                            # video final 1080p (≈ 1–1.5 h en 4 núcleos)
~/.venvs/pch/bin/python animacion.py --caps 7 9                 # solo los capítulos 7 y 9
~/.venvs/pch/bin/python animacion.py --unir                     # vuelve a unir los capítulos en el video completo
```

| Módulo | Qué hace |
|---|---|
| `datos.py` | Lee resultados, maqueta, DEM y GIS; textura del terreno |
| `escena.py` | Ubica cada obra en el terreno y ajusta el relieve a sus cotas (parche fino de 2 m en la bocatoma) |
| `obras.py` | Construye terreno, río, canal, obras, tubería, casa, subestación y línea |
| `turbina.py` | Grupo Pelton + generador en detalle (rodete e inyectores de `16_MODELOS_3D/stl`) |
| `motor.py`, `geom.py` | Render: luz solar con sombras, agua que corre, partículas, niebla |
| `hud.py` | Textos, etiquetas, tablas, gráficos y barra de avance |
| `animacion.py` | Guion de los 14 capítulos, cámaras y grabación con ffmpeg |

Los archivos intermedios (`datos/animacion/`) se regeneran solos y no se suben al repositorio.

## Supuestos y simplificaciones (decirlo si se proyecta)

- **El color del terreno es ilustrativo** (textura generada a partir del relieve, el río y las pendientes), no una foto
  satelital: el servidor de imágenes no estaba disponible desde aquí.
- El relieve es el DEM Copernicus de 30 m **ajustado a las cotas de diseño** alrededor de cada obra (plataformas y cortes),
  porque el modelo de 30 m no ve obras de pocos metros.
- El desarenador y la casa de máquinas se movieron unos metros respecto del punto GIS para que asienten en el terreno; la
  ubicación de la subestación en el patio es referencial.
- Los equipos del patio de llaves, las torres y algunos detalles (rejilla, compuertas) son **esquemáticos**.
- **El giro del rodete está ralentizado** (a 300 rpm no se vería) y **la caída de la arena está acelerada ×12**.
- Las partículas luminosas que viajan por la ruta y por la línea son una ayuda visual del sentido del flujo, no una
  velocidad real.

## Versión narrada

- Voz: **Alvaro** (español latino, clara), generada con ElevenLabs (modelo `eleven_v4`), una toma por capítulo.
- Cada capítulo lleva su propia narración, que empieza 0.6 s después de que el capítulo arranca. Donde la voz dura más
  que la escena (capítulos 1, 2, 3 y 10), la escena se alarga congelando un cuadro justo antes del fundido a negro
  (entre 1.6 y 2.4 s); la voz **no** se aceleró. Por eso el video narrado dura ≈ 3 min 32 s en vez de 3 min 25 s.
- En la primera versión narrada los capítulos 8, 11 y 14 quedaron sin voz (ElevenLabs bloqueó la cuenta gratuita a mitad
  del trabajo). **En la versión 2 ya tienen voz**, igual que todos los demás.
- Fondo: acorde suave con rumor de agua, generado con ffmpeg (sin música de terceros), que baja de volumen cuando habla
  la voz.

## Versión 2: capítulos explicativos nuevos (A–E)

Se añadieron 5 capítulos en diagramas 2D (no 3D), intercalados donde corresponde, para responder las preguntas de
diseño: de dónde se capta exactamente, cuánto caudal se deja al río, cómo se manejan las compuertas y el mantenimiento
sin parar la central, por qué el proyecto se movió de Cuyocuyo al Inambari y por qué las obras no van bajo tierra.
Las cifras salen de `resultados/alternativas.json` (script `calc/alternativas_subterraneas.py`); el sustento escrito
está en el volumen **05-G** (`05_CALCULOS_JUSTIFICATIVOS/05G_Alternativas_y_Operacion.pdf`).

| Orden | Rótulo | Capítulo | Va después de | Qué explica |
|---|---|---|---|---|
| 3 | 02+ | Por qué el río Inambari | Esquema general | Mapa GEOCATMIN: la toma de Cuyocuyo caía dentro del Paisaje Cultural Cuyocuyo; distancias de la nueva toma al Parque Nacional Bahuaja-Sonene y a su zona de amortiguamiento |
| 5 | 03+ | Dónde y cómo se capta el agua | Bocatoma | Planta de la bocatoma con coordenadas, barraje, ventana con rejilla, 2 compuertas, canal de limpia, orificio ecológico y escala de peces |
| 6 | 03+ | Caudal ecológico | Dónde y cómo se capta | Caudal mes a mes: lo que se capta, el ecológico (15 % del caudal medio mensual, R.J. 267-2019-ANA) y lo que vierte sobre el barraje |
| 12 | 08+ | ¿Por qué no bajo tierra? | Casa de máquinas | Perfil del diseño exterior frente a túnel + pique + caverna (como San Gabán II), costos y decisión |
| 16 | 11+ | Compuertas, control y mantenimiento | Restitución al río | Control automático, remoto y manual; vigas de ataguía (stoplogs) con candado y tarjeta; calendario de mantenimiento |

```bash
cd 13_GIS_Y_CODIGO_DE_CALCULO/calc/animacion
python3 capitulos_extra.py --narr DIR_NARRACION --sal DIR_SALIDA            # dibuja capA…capE (≈ 2 min, solo numpy + PIL + ffmpeg)
python3 capitulos_extra.py --caps E --foto 20 --narr DIR_NARRACION --sal /tmp  # una imagen de prueba
python3 armar_narrado.py --cap DIR_CAP_ORIG --extra DIR_SALIDA --narr DIR_NARRACION --sal video_v2.mp4
```

`DIR_NARRACION` tiene `n01…n14.mp3` y `nA…nE.mp3` con `nX_words.json` (tiempos por palabra de ElevenLabs, que sincronizan
los textos de los capítulos nuevos con la voz). Los audios no se suben al repositorio; están en la carpeta del proyecto
`cuyocuyo/animaciones/narracion_audios`. El video final se codifica en dos pasadas (≈ 1.7 Mb/s) para quedar bajo 100 MB.
