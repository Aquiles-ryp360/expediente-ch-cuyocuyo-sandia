"""Lista macros usadas en los volúmenes .tex que no están definidas en el proyecto (valores*.tex, estilo) ni son comandos LaTeX comunes."""
import re, sys
from pathlib import Path
R = Path(__file__).resolve().parents[2]
defs = set()
for f in list((R / "13_GIS_Y_CODIGO_DE_CALCULO/resultados").glob("valores*.tex")) + [R / "comun/estilo_expediente.sty"]:
    defs |= set(re.findall(r"\\(?:re)?newcommand\{?\\(\w+)", f.read_text(encoding="utf-8")))
    defs |= set(re.findall(r"\\newenvironment\{(\w+)", f.read_text(encoding="utf-8")))
    defs |= set(re.findall(r"\\(?:DeclareMathOperator|def)\\(\w+)", f.read_text(encoding="utf-8")))
COMUNES = set("""documentclass usepackage input graphicspath renewcommand begin end Caratula tableofcontents newpage section subsection subsubsection textbf emph
item caption centering small toprule midrule bottomrule multicolumn rowcolor includegraphics linewidth textwidth label ref SI num footnotesize scriptsize tiny
resizebox hline cline textcolor frac sqrt cdot times left right quad qquad mathrm text boxed approx le ge leq geq pi alpha beta gamma delta Delta eta theta lambda
mu nu rho sigma tau phi omega Omega psi sum int infty partial textsuperscript textsubscript url href noindent vspace hspace medskip smallskip bigskip par newline
tabinput clearpage pagebreak footnote cite rule hfill vfill ldots dots cdots mathbf mathit sin cos tan log ln exp max min arctan arcsin textit underline texttt
bm overline hat bar dot tilde vec prime circ degree pm mp leftarrow rightarrow Rightarrow to mapsto equiv neq propto sim nabla Gamma Lambda Sigma Phi Psi Theta
xi zeta kappa chi epsilon varepsilon varphi iota upsilon displaystyle textstyle large Large normalsize hfil arraystretch setlength tabcolsep columnsep raggedright
raggedleft makebox parbox mbox fbox colorbox fcolorbox ensuremath operatorname limits nolimits sup inf lim det dim ker arg deg gcd hom Pr sec csc cot sinh cosh tanh
coth cdotp checkmark small normalfont bfseries itshape ttfamily rmfamily sffamily upshape mdseries textrm textsf textup textmd ifthenelse value the thepage
pageref eqref nameref autoref listoffigures listoftables appendix today newline linebreak nolinebreak allowbreak protect relax expandafter csname endcsname
centerline tabularnewline addlinespace cmidrule specialrule endhead endfirsthead endfoot endlastfoot lefteqn underbrace overbrace stackrel substack
draw node fill path coordinate foreach filldraw shade clip pgfmathsetmacro tikzset usetikzlibrary scope tikzstyle chkS chkP chkN""".split())
malas = {}
for f in sorted(R.glob("[01][0-9]_*/*.tex")) + sorted(R.glob("comun/*.tex")):
    usados = set(re.findall(r"\\([A-Za-z]+)", re.sub(r"(?<!\\)%.*", "", f.read_text(encoding="utf-8"))))
    loc = set(re.findall(r"\\(?:re)?newcommand\{?\\(\w+)", f.read_text(encoding="utf-8"))) | set(re.findall(r"\\def\\(\w+)", f.read_text(encoding="utf-8")))
    falt = sorted(usados - defs - COMUNES - loc)
    if falt: malas[f.relative_to(R)] = falt
for k, v in malas.items(): print(k, ":", " ".join(v))
