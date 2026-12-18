"""
Volumen 05-G: alternativas subterráneas, captación, caudal ecológico, compuertas y mantenimiento.
Escribe el mismo contenido en LaTeX (05_CALCULOS_JUSTIFICATIVOS/05G_Alternativas_y_Operacion.tex, con macros de
resultados/valores_alt.tex) y en PDF directo con reportlab (05G_Alternativas_y_Operacion.pdf), para poder leerlo sin
compilar LaTeX. Los números salen de calc/alternativas_subterraneas.py.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import alternativas_subterraneas as A  # noqa: E402  (calcula y escribe resultados/alternativas.json)

ROOT = A.B.parent
OUTD = ROOT / "05_CALCULOS_JUSTIFICATIVOS"
V = A.V
R = A.R
E = A.OUT["eco"]

# --------------------------------------------------------------------------- contenido
# Bloques: ("h1"|"h2", texto) · ("p", texto) · ("ul", [textos]) · ("tab", caption, cabecera, filas, anchos) · ("caja", título, texto)
# En los textos: {macro} se reemplaza por el valor (PDF) o por \macro{} (LaTeX); **negrita**.
SG2 = ("C.H. San Gabán II (Carabaya, Puno; en servicio desde 2000): 110 MW, salto neto 644 m, 19 m³/s, dos Pelton verticales de 5 "
       "inyectores, túnel de aducción de 7 270 m (herradura de 3.60 m), chimenea de equilibrio vertical de 289 m, conducto forzado "
       "inclinado a 60° de 3.35 m y unos 738 m, y casa de máquinas en caverna de 51.05 × 18.6 × 29.8 m")
C = []
h1 = lambda t: C.append(("h1", t)); h2 = lambda t: C.append(("h2", t)); p = lambda t: C.append(("p", t))
ul = lambda *t: C.append(("ul", list(t))); tab = lambda *a: C.append(("tab",) + a); caja = lambda a, b: C.append(("caja", a, b))

h1("OBJETIVO")
p("Este volumen responde a las preguntas del equipo después de ver la animación de la central: **¿no convenía llevar el agua por un "
  "túnel, bajar la tubería forzada por dentro del cerro y poner la casa de máquinas en caverna, como en San Gabán II y III?**, "
  "**¿de dónde exactamente se toma el agua y cuánta se deja al río?**, **¿cómo se manejan las compuertas y cómo se hace el "
  "mantenimiento sin parar la central?** y **¿por qué el proyecto se trasladó de Cuyocuyo al río Inambari?**")
p("Todos los números salen de calc/alternativas_subterraneas.py, que usa los resultados del diseño (Vols. 05, 05-D y 08), los "
  "precios unitarios del presupuesto y los polígonos oficiales de GEOCATMIN. Lo que es supuesto se declara como tal.")

h1("POR QUÉ EL RÍO INAMBARI Y NO CUYOCUYO")
p("El primer planteamiento captaba el río Sandia en Cuyocuyo. La revisión de la Fase 1 lo descartó por cuatro razones medidas, "
  "no por preferencia:")
ul("las coordenadas del avance no caían sobre el río;",
   "la cuenca real en ese punto es de 169 km², no de 410 km², así que el caudal estaba sobrestimado;",
   "la serie de caudales era sintética, sin base hidrológica;",
   "la captación caía **dentro del Paisaje Cultural Cuyocuyo** (Patrimonio Cultural de la Nación, R.V.M. N.° 000016-2021-VMPCIC/MC, "
   "11 594.7 ha, Ministerio de Cultura). Una bocatoma y un canal en las andenerías del paisaje protegido no son autorizables.")
p("Después se evaluaron **51 222 esquemas** en toda la provincia de Sandia (Fase 3), vetando el Paisaje Cultural y las Áreas "
  "Naturales Protegidas y penalizando la zona de amortiguamiento, las zonas arqueológicas, urbanas y los peligros geológicos. "
  "El tramo bajo del Inambari en Limbani fue el único rentable incluso con el caudal pesimista.")
tab("Distancias del sitio elegido a las áreas restringidas (polígonos GEOCATMIN, recalculadas en este volumen).",
    ["Punto", "PN Bahuaja-Sonene", "Zona de amortiguamiento", "Paisaje Cultural Cuyocuyo"],
    [[k] + [f"{d[c]:.1f} km" if d[c] > 0 else "dentro" for c in ("parque_BS", "amort_BS", "paisaje_cuyocuyo")]
     for k, d in A.DIST.items()], [5.2, 3.2, 3.6, 3.6])
p("El Parque Nacional Bahuaja-Sonene (D.S. 012-96-AG, SERNANP) queda a {altDistPq} km de la captación y su zona de "
  "amortiguamiento a {altDistAm} km: ninguna obra está dentro de un área protegida ni de su zona de amortiguamiento. Eso no "
  "elimina el impacto: el sitio está en bosque montano (yungas), el desbosque requiere autorización forestal (Ley 29763) y, por "
  "la línea de 138 kV, el proyecto se clasificaría como EIA-sd.")

h1("DÓNDE Y CÓMO SE CAPTA EL AGUA")
p("La bocatoma está en el río Inambari, **margen derecha, distrito de Limbani (Sandia)**, en {lat} , {lon} (WGS84), con el "
  "lecho a 1 263 m s.n.m. El río mide unos 25 m de ancho y baja con 8.1 % de pendiente; la orilla opuesta ya es Coasa "
  "(Carabaya). El agua recorre, en este orden:".format(lat=f"{R['lat_cap']:.5f}", lon=f"{R['lon_cap']:.5f}"))
ul("**Barraje fijo tipo Creager** de 1.50 m de alto a todo el ancho del río: levanta el nivel para que el agua entre a la toma. "
   "Lo que no se capta pasa por encima del barraje y sigue por el río; en la avenida de 100 años (930 m³/s) vierte con "
   "6.80 m de carga y se disipa en una poza de 12 m.",
   "**Ventana de captación** lateral de 12.40 m con **rejilla gruesa** inclinada: deja pasar el agua y detiene troncos y piedras. "
   "Su umbral está por encima del fondo para que no entre el material que arrastra el río.",
   "**Dos compuertas de admisión** de {altBcomp} × {altHcomp} m detrás de la rejilla. Regulan el caudal que entra (hasta "
   "11.28 m³/s) y cierran la toma en crecidas. Cada una puede pasar el 60 % del caudal, de modo que una sola mantiene la "
   "central en estiaje.",
   "**Canal de limpia** de 2.50 m con **compuerta radial** junto a la ventana: se abre en crecidas para arrastrar la arena y la "
   "grava que se acumula delante de la toma.",
   "**Orificio de caudal ecológico** regulable ({altAorif} m² de área útil) y **escala de peces** en la margen: devuelven al río, "
   "siempre, el caudal ecológico del mes. Aguas abajo hay un limnímetro con medición diaria.",
   "**Desarenador de 4 naves**, canal de 2.44 km, cámara de carga y tubería forzada (Vols. 05 y 05-E).")

h1("CAUDAL ECOLÓGICO Y TRAMO DERIVADO")
p("La R.J. 267-2019-ANA (art. 4 y Anexo I, num. 4.2) fija el caudal ecológico **mes a mes**, con el 15 % del caudal medio "
  "mensual como referencia del método hidrológico. Con el escenario medio de la hidrología (sin aforos), el río conserva:")
tab("Caudal del río, caudal ecológico, caudal captado y caudal que queda en los 2 977 m de río entre la toma y la descarga "
    "(m³/s, escenario medio).",
    ["Mes", "Río", "Ecológico", "Captado", "Vierte", "Queda en el tramo", "% del río"],
    [[f["mes"], f"{f['Qrio']:.2f}", f"{f['Qeco']:.2f}", f"{f['Qcapt']:.2f}", f"{f['vierte']:.2f}", f"{f['Qtramo']:.2f}",
      f"{f['pct']:.0f} %"] for f in E["filas"]], [1.4, 1.8, 2.0, 2.0, 1.8, 3.0, 1.8])
ul("De diciembre a abril el río trae más de lo que la central puede tomar: sobre el barraje vierte el excedente y en el tramo "
   "queda entre el 18 % y el 60 % del caudal.",
   "De mayo a noviembre la central toma todo lo disponible y en el tramo queda exactamente el caudal ecológico (0.76 a "
   "1.43 m³/s), más el aporte de las quebradas laterales (el canal cruza 8).",
   "El tramo afectado es corto (2 977 m) y el agua vuelve completa al mismo río en la descarga: la central no consume agua.")
caja("Lo que falta para que el caudal ecológico sea definitivo",
     "Con la clasificación EIA-sd, la norma exige el método de simulación de hábitat u holístico (art. 6.1), con trabajo de "
     "campo: secciones del río, especies presentes y su hábitat. El 15 % es el valor inicial de diseño; la Autoridad "
     "Administrativa del Agua aprueba el definitivo. Se mide el caudal a diario aguas abajo de la toma y aguas arriba de la "
     "descarga y se reporta cada trimestre (Anexo I, num. 8; art. 12.1).")

h1("COMPUERTAS, CONTROL Y SEGURIDAD")
tab("Órganos de cierre y su control.",
    ["Equipo", "Dónde", "Tipo y accionamiento", "Estado normal", "Mando"],
    [["Compuertas de admisión (2)", "Bocatoma", "Deslizantes, motor eléctrico con volante manual", "Abiertas, regulando", "Automático por nivel; remoto; local"],
     ["Compuerta de limpia", "Bocatoma", "Radial, servomotor hidráulico", "Cerrada", "Remoto o local con sirena"],
     ["Orificio ecológico", "Bocatoma", "Compuerta pequeña con posición fija por mes", "Abierto", "Local; se verifica con el limnímetro"],
     ["Compuertas de purga (4)", "Desarenador", "Deslizantes de fondo", "Purga continua", "Programada por PLC"],
     ["Compuerta de cabecera", "Cámara de carga", "Vagón con tubo de aireación", "Abierta", "Remoto; cierra sola si se rompe la tubería"],
     ["Válvulas esféricas (2)", "Casa de máquinas", "Una por grupo, con sello de mantenimiento", "Abiertas", "Secuencia de arranque y parada"],
     ["Ataguías de vigas (stoplogs)", "Ranuras aguas arriba de cada compuerta", "Vigas que se bajan con tecle", "Guardadas", "Manual, sólo para mantenimiento"]],
    [3.0, 2.2, 3.8, 2.4, 3.4])
p("El control tiene tres niveles, como pide el Vol. 05-C: **local manual** (volante o pulsadores junto al equipo, sirve aunque "
  "falle todo lo demás), **remoto** desde el SCADA de la casa de máquinas por fibra óptica a lo largo del canal, y **automático** "
  "(el PLC de la toma mantiene el nivel de la cámara de carga y el caudal ecológico). Las compuertas de la toma tienen respaldo de "
  "baterías y grupo electrógeno.")
ul("**Enclavamientos**: la compuerta de limpia no abre sin aviso de sirena y semáforo, porque el agua sube de golpe aguas abajo; "
   "la compuerta de cabecera no abre sin igualar presiones con el by-pass.",
   "**Bloqueo y etiquetado** antes de intervenir: el equipo queda sin energía, con candado y tarjeta del responsable.",
   "**Doble aislamiento**: nadie entra a un recinto que sólo esté cerrado por una compuerta; se baja además la ataguía y se drena.",
   "Trabajo en espacio confinado con permiso, medición de gases y vigía en la tubería, el canal cubierto y las naves.")

h1("MANTENIMIENTO CON LA CENTRAL EN SERVICIO")
p("El principio es **aislar sólo lo que se repara**. Para eso cada compuerta tiene aguas arriba unas ranuras donde se bajan "
  "ataguías de vigas (stoplogs): con ellas la compuerta queda en seco y se revisa mientras el resto sigue funcionando. No hace "
  "falta desviar todo el río.")
tab("Cómo se aísla cada parte y si la central sigue generando.",
    ["Parte", "Cómo se aísla", "¿Sigue generando?", "Cuándo"],
    [["Una compuerta de admisión", "Se cierra y se bajan sus ataguías", "Sí, con la otra (60 % del caudal)", "Mayo a noviembre, sin pérdida"],
     ["Una nave del desarenador", "Compuerta de entrada + ataguía y purga", "Sí, con 3 naves", "{altMesesNave}: sin pérdida"],
     ["Barraje y canal de limpia", "Ataguía de enrocado en medio río", "Sí", "Estiaje, por mitades"],
     ["Canal o tubería forzada", "Se cierran las compuertas de admisión", "No: parada anual corta", "{altMesParo}, el mes de menos agua"],
     ["Un grupo turbina-generador", "Su válvula esférica", "Sí, con el otro grupo", "Estiaje (basta un grupo)"],
     ["Rejillas", "Limpiarrejas automático", "Sí", "Continuo"]],
    [3.4, 4.2, 3.6, 3.6])
p("Con una nave cerrada, las otras tres llevarían el caudal completo a una velocidad mayor que la de arrastre, así que se trabaja "
  "en los meses en que el río no da más del 75 % del caudal de captación ({altMesesNave}): ahí no se pierde energía. La parada "
  "anual para revisar el canal y la tubería (5 a 7 días) se hace en {altMesParo}, cuando la central sólo podría generar unos "
  "{altEparo} MWh por día.")
tab("Plan de mantenimiento.",
    ["Tipo", "Qué se hace", "Frecuencia"],
    [["Preventivo", "Limpieza de rejillas y desarenador, prueba de apertura y cierre de compuertas, engrase, revisión de sellos", "Diario a mensual"],
     ["Preventivo", "Desbroce de la franja del canal y la tubería, cunetas y drenes (selva: la vegetación vuelve rápido)", "Mensual y tras lluvias fuertes"],
     ["Predictivo", "Vibraciones y temperatura de cojinetes, termografía, análisis de aceite, espesor de la tubería por ultrasonido", "Mensual a anual"],
     ["Predictivo", "Inspección del rodete Pelton por erosión de arena (tintes penetrantes) y de los inyectores", "Cada parada anual"],
     ["Correctivo", "Reparación de juntas del canal, recarga de soldadura en cucharas, pintura de compuertas", "Según hallazgo; pintura cada 5 a 7 años"]],
    [2.4, 9.0, 3.4])

h1("ALTERNATIVAS SUBTERRÁNEAS")
h2("Conducción: canal en ladera o túnel")
p("El canal sigue la curva de nivel por la margen derecha: {altLad} % de su trazo cruza laderas de más de 70 % de pendiente, un "
  "riesgo real en selva (deslizamientos, caída de árboles y rocas). La alternativa es un túnel recto de {altLtunel} m hasta la "
  "cámara de carga. Con la sección mínima que permite excavar con equipo mecanizado ({altBt} m de ancho, {altAexc} m² excavados) "
  "el agua va con {altYt} m de tirante, {altVt} m/s y {altLlen} % de llenado, con la misma pérdida de carga del canal.")
tab("Costo directo (MUS$) y pérdida de carga de cada alternativa, según la calidad de la roca.",
    ["Alternativa", "Roca buena", "Roca media", "Roca mala", "Pérdida (m)"],
    [r.replace("\\%", "%").replace(" \\\\", "").split(" & ") for r in open(A.RES / "tab_alt_costos.tex", encoding="utf-8").read().strip().split("\n")],
    [6.2, 2.0, 2.0, 2.0, 2.2])
p("El túnel cuesta unos {altdInv} MUS$ más con gastos generales, IGV y supervisión. Su ventaja es que no se corta por "
  "deslizamientos. Una parada en época de lluvias cuesta {altUSdia} mil US$ por día; para que el túnel se pague, el canal tendría "
  "que estar parado **{altDias} días por año** durante 30 años. Aun si el canal costara el doble de lo presupuestado y la roca "
  "fuera buena, harían falta {altDiasMin} días por año, algo que no ocurre en un canal bien protegido.")
tab("Días de parada del canal por año que igualarían el sobrecosto del túnel.",
    ["Caso", "Sobrecosto (MUS$)", "Días/año"],
    [[k, f"{v['dInv']/1e6:.2f}", f"{v['dias']:.0f}"] for k, v in A.SENS.items()], [6.0, 3.6, 2.4])
p("El túnel a presión pierde menos carga ({altHftp} m frente a {altHfc} m), pero el tiempo de arranque del agua sube de "
  "{altTw} s a {altTwtp} s y obliga a una chimenea de equilibrio de unos {altDch} m de diámetro. La ganancia es de {altGanE} MWh "
  "por año ({altGanEpct} %), que vale {altGanVA} MUS$ en 30 años: no cubre el sobrecosto.")
h2("Tubería forzada: a la intemperie o por un pique")
p("La pérdida de carga depende del diámetro, la longitud y la rugosidad, no de si la tubería está afuera o dentro del cerro: un "
  "pique inclinado por el mismo trazo **no es más eficiente**. Cuesta entre {altCpiqB} y {altCpiqR} MUS$ frente a {altCtubE} MUS$ "
  "de la tubería sobre silletas, porque hay que excavar en inclinación, rellenar con concreto alrededor del blindaje e inyectar. "
  "Un pique vertical sería peor: obligaría a un túnel horizontal blindado de unos 300 m hasta la casa de máquinas. La tubería "
  "exterior, además, se inspecciona a simple vista y se repara sin entrar a un espacio confinado.")
h2("Casa de máquinas: exterior o en caverna")
p("Una caverna para dos grupos Pelton verticales necesita unos {altLcav} × {altBcav} × {altHcav} m ({altVcav} m³ de roca), un "
  "túnel de acceso por donde entre el estator del generador, un túnel de descarga, ventilación, bombeo de drenaje y protección "
  "contra incendio. Cuesta entre {altCcavB} y {altCcavR} MUS$ más que la casa exterior y suma gastos de operación. La casa "
  "exterior está a {altZpiso} m s.n.m., por encima del nivel del río en la avenida de 100 años ({altZcien} m) y en la de 500 años "
  "({altZqui} m), así que no necesita protegerse de crecidas metiéndose en el cerro. Además, el Vol. 11 registra una **falla "
  "inferida cerca de la casa de máquinas**: excavar una caverna ahí sin sondeos ni galería de exploración sería un riesgo grande.")
h2("¿Por qué San Gabán sí está bajo tierra?")
p(SG2 + ". Esa central tiene 5.5 veces nuestra potencia y 2.8 veces nuestro salto: su agua llega por un túnel largo a presión, baja "
  "638 m por un pique y la caverna queda al pie, en un cañón estrecho sin terrazas. Para San Gabán III (unos 206 MW, Three Gorges, "
  "en servicio desde 2025) el esquema también es subterráneo, con túnel, cámara de equilibrio y túnel de descarga. A esas "
  "escalas el costo de las obras subterráneas se reparte entre muchos más kilovatios. En nuestro caso hay una terraza junto al río, "
  "el salto se gana en sólo 390 m de tubería y la central tiene 20 MW.")
h2("Impacto ambiental y en la fauna")
tab("Comparación ambiental.",
    ["Aspecto", "Esquema exterior (diseño)", "Esquema subterráneo"],
    [["Desbosque", "Franja del canal y de la tubería ({altFranja} ha la tubería)", "Sólo portales, chimenea y botaderos"],
     ["Material excedente", "{altVexcC} m³ de corte en ladera", "{altVexcT} m³ del túnel, más caverna y accesos"],
     ["Barrera para la fauna", "Canal abierto: se mitiga cubriéndolo y con pasos de fauna", "Ninguna"],
     ["Ruido y voladuras", "Cortes superficiales", "Voladuras durante {altMesT} meses o más"],
     ["Agua subterránea", "Sin efecto", "Puede drenar manantiales que alimentan quebradas"],
     ["Paisaje", "Canal y tubería visibles", "Casi invisible"]], [3.4, 5.8, 5.6])

h1("DECISIÓN")
caja("Se mantiene el esquema exterior",
     "Hacer toda la central subterránea (túnel a presión, pique y caverna) costaría unos {altdTodo} MUS$ más, es decir "
     "{altdTodoPct} % de la inversión de {altInvTot} MUS$, para ganar sólo {altGanEpct} % de energía. El proyecto ya tiene VAN "
     "cercano a cero, así que ese sobrecosto lo haría inviable. Se mantienen el canal en ladera, la tubería a la intemperie y la "
     "casa de máquinas exterior.")
p("Para el clima de selva se recomienda reforzar el esquema exterior, con estas medidas para el estudio definitivo:")
ul("**Cubrir el canal en todos los tramos de ladera empinada**, no sólo en el 30 % previsto: cuesta {altdInvCub} MUS$ más y se paga "
   "si evita {altDiasCub} días de parada por año. Además impide que caigan ramas, rocas y animales, y la losa sirve de paso de fauna.",
   "Cunetas de coronación, drenes y subdrenes en todo el canal; zanjas de drenaje y protección contra caída de rocas en la tubería.",
   "Bloques de anclaje fundados en roca y válvula de cierre automático en la cabecera de la tubería por si se rompe.",
   "Túneles cortos sólo donde la geología de campo muestre espolones rocosos o tramos inestables que el canal no pueda cruzar.",
   "Sondeos y geología de campo en la terraza de la casa de máquinas por la falla inferida.")

h1("SUPUESTOS Y LÍMITES")
ul("Costo de túnel: 2 500 US$/m en sección de 2.2 × 2.5 m, escalado con el área a la potencia 0.75 (el mismo supuesto de las "
   "Fases 2 y 3, sin cotización). Roca buena × 0.8, mala × 1.6 (NVE, 2015: la roca difícil puede triplicar la obra en roca).",
   "Caverna: 90 a 180 US$/m³ excavado y sostenido; NVE (2015) da 50 US$/m³ en Noruega sin sostenimiento. Piques: 1.5 veces el "
   "costo del túnel de igual sección.",
   "Precios del canal, la tubería y la casa: Vol. 08 (S/, tipo de cambio 3.70). Valor del día de parada: potencia nominal × 24 h × "
   "56.5 US$/MWh.",
   "Hidrología modelada (PISCO, SENAMHI) sin aforos; geotecnia sin datos de campo. Los datos de San Gabán II son de fuentes "
   "secundarias publicadas y deben confirmarse con la empresa.")
p("Referencias: R.J. 267-2019-ANA; Ley 29338; Ley 29763; D.S. 012-96-AG; R.V.M. 000016-2021-VMPCIC/MC; GEOCATMIN-INGEMMET; "
  "NVE, Cost base for small hydropower plants (2015); Vols. 05, 05-C, 05-D, 05-E, 08 y 11 de este expediente.")


# --------------------------------------------------------------------------- LaTeX
def tex_txt(s):
    s = s.replace("\\%", "%")
    out = []
    for parte in re.split(r"(\{alt\w+\})", s):
        m = re.fullmatch(r"\{(alt\w+)\}", parte)
        if m:
            out.append(f"\\{m.group(1)}{{}}"); continue
        parte = (parte.replace("&", "\\&").replace("%", "\\%").replace("#", "\\#").replace("_", "\\_")
                 .replace("m³", "m$^3$").replace("m²", "m$^2$").replace("km²", "km$^2$").replace("×", "$\\times$")
                 .replace("°", "$^\\circ$").replace("≈", "$\\approx$"))
        parte = re.sub(r"\*\*(.+?)\*\*", r"\\textbf{\1}", parte)
        out.append(parte)
    return "".join(out)


L = [r"""\documentclass[12pt]{article}
\usepackage{../comun/estilo_expediente}
\input{../13_GIS_Y_CODIGO_DE_CALCULO/resultados/valores.tex}
\input{../13_GIS_Y_CODIGO_DE_CALCULO/resultados/valores_alt.tex}
\graphicspath{{../13_GIS_Y_CODIGO_DE_CALCULO/figuras/}}
\renewcommand{\Volumen}{Alternativas subterráneas, captación y operación}
\renewcommand{\VolNum}{05-G}
% Generado por calc/informe_alternativas.py — no editar a mano
\begin{document}
\Caratula{VOLUMEN 05-G}{ALTERNATIVAS SUBTERRÁNEAS, CAPTACIÓN, CAUDAL ECOLÓGICO, COMPUERTAS Y MANTENIMIENTO}
\tableofcontents
\newpage
"""]
for b in C:
    k = b[0]
    if k == "h1":
        L.append(f"\n\\section{{{tex_txt(b[1])}}}")
    elif k == "h2":
        L.append(f"\n\\subsection{{{tex_txt(b[1])}}}")
    elif k == "p":
        L.append(tex_txt(b[1]) + "\n")
    elif k == "ul":
        L.append("\\begin{itemize}[leftmargin=*]\n" + "\n".join("\\item " + tex_txt(t) for t in b[1]) + "\n\\end{itemize}")
    elif k == "caja":
        L.append(f"\\begin{{Caja}}[{tex_txt(b[1])}]\n{tex_txt(b[2])}\n\\end{{Caja}}")
    elif k == "tab":
        _, cap, cab, filas, anchos = b
        cols = "".join(f"p{{{w*0.98:.2f}cm}}" for w in anchos)
        L.append("\\begin{table}[H]\\centering\\footnotesize\n\\caption{" + tex_txt(cap) + "}\n\\begin{tabular}{@{}" + cols + "@{}}\n\\toprule\n"
                 + " & ".join(tex_txt(c) for c in cab) + "\\\\\\midrule\n"
                 + "\n".join(" & ".join(tex_txt(str(c)) for c in f) + "\\\\" for f in filas)
                 + "\n\\bottomrule\n\\end{tabular}\n\\end{table}")
L.append("\n\\end{document}\n")
(OUTD / "05G_Alternativas_y_Operacion.tex").write_text("\n".join(L), encoding="utf-8")


# --------------------------------------------------------------------------- PDF (reportlab)
from reportlab.lib import colors  # noqa: E402
from reportlab.lib.enums import TA_JUSTIFY  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.styles import ParagraphStyle  # noqa: E402
from reportlab.lib.units import cm  # noqa: E402
from reportlab.pdfbase import pdfmetrics  # noqa: E402
from reportlab.pdfbase.ttfonts import TTFont  # noqa: E402
from reportlab.platypus import (KeepTogether, ListFlowable, ListItem, PageBreak, Paragraph, SimpleDocTemplate,  # noqa: E402
                                Spacer, Table, TableStyle)

FD = "/usr/share/fonts/truetype/dejavu/"
pdfmetrics.registerFont(TTFont("DV", FD + "DejaVuSans.ttf")); pdfmetrics.registerFont(TTFont("DVB", FD + "DejaVuSans-Bold.ttf"))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DVB", italic="DV", boldItalic="DVB")
AZ = colors.HexColor("#0B3D91")
st = dict(
    p=ParagraphStyle("p", fontName="DV", fontSize=9.6, leading=13.4, alignment=TA_JUSTIFY, spaceAfter=5),
    h1=ParagraphStyle("h1", fontName="DVB", fontSize=13, leading=17, textColor=AZ, spaceBefore=12, spaceAfter=6),
    h2=ParagraphStyle("h2", fontName="DVB", fontSize=11, leading=14, textColor=AZ, spaceBefore=8, spaceAfter=4),
    td=ParagraphStyle("td", fontName="DV", fontSize=7.8, leading=9.6),
    th=ParagraphStyle("th", fontName="DVB", fontSize=7.8, leading=9.6, textColor=colors.white),
    cap=ParagraphStyle("cap", fontName="DVB", fontSize=8.4, leading=11, spaceBefore=4, spaceAfter=3),
    tit=ParagraphStyle("tit", fontName="DVB", fontSize=18, leading=24, textColor=AZ, spaceAfter=10),
)


def pdf_txt(s):
    s = s.replace("\\%", "%")
    s = re.sub(r"\{(alt\w+)\}", lambda m: V[m.group(1)].replace("\\,", " "), s)
    s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)


F = [Paragraph("PCH Inambari–Limbani — Volumen 05-G", st["h2"]),
     Paragraph("Alternativas subterráneas, captación, caudal ecológico, compuertas y mantenimiento", st["tit"]),
     Paragraph("Curso Centrales Hidroeléctricas — UNA Puno, EPIME. Generado por calc/informe_alternativas.py.", st["p"]), Spacer(1, 8)]
ntab = 0
for b in C:
    k = b[0]
    if k in ("h1", "h2"):
        F.append(Paragraph(pdf_txt(b[1]).capitalize() if k == "h1" else pdf_txt(b[1]), st[k]))
    elif k == "p":
        F.append(Paragraph(pdf_txt(b[1]), st["p"]))
    elif k == "ul":
        F.append(ListFlowable([ListItem(Paragraph(pdf_txt(t), st["p"]), leftIndent=12) for t in b[1]], bulletType="bullet",
                              start="•", leftIndent=12, bulletFontName="DV"))
    elif k == "caja":
        t = Table([[Paragraph("<b>" + pdf_txt(b[1]) + "</b><br/>" + pdf_txt(b[2]), st["p"])]], colWidths=[17 * cm])
        t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 1, AZ), ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#EEF3FB")),
                               ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                               ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
        F += [Spacer(1, 4), t, Spacer(1, 6)]
    elif k == "tab":
        _, cap, cab, filas, anchos = b
        ntab += 1
        esc = 17.0 / sum(anchos)
        data = [[Paragraph(pdf_txt(c), st["th"]) for c in cab]] + [[Paragraph(pdf_txt(str(c)), st["td"]) for c in f] for f in filas]
        t = Table(data, colWidths=[w * esc * cm for w in anchos], repeatRows=1)
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), AZ), ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#9aa5b8")),
                               ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F3F6FB")]),
                               ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        F.append(KeepTogether([Paragraph(f"Tabla {ntab}. " + pdf_txt(cap), st["cap"]), t, Spacer(1, 6)]))


def pie(c, d):
    c.setFont("DV", 7.5); c.setFillColor(colors.grey)
    c.drawString(2 * cm, 1.2 * cm, "PCH Inambari–Limbani · Vol. 05-G · Alternativas subterráneas y operación")
    c.drawRightString(19 * cm, 1.2 * cm, f"Pág. {d.page}")


SimpleDocTemplate(str(OUTD / "05G_Alternativas_y_Operacion.pdf"), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                  topMargin=1.8 * cm, bottomMargin=1.8 * cm, title="Vol. 05-G Alternativas subterráneas y operación").build(
    F, onFirstPage=pie, onLaterPages=pie)
print("Escritos 05G_Alternativas_y_Operacion.tex y .pdf")
