"""
VOL. 05-E - SIMULACION CFD DEL DESARENADOR (PCH Inambari-Limbani)

Solver propio (no requiere OpenFOAM): Navier-Stokes 2D incompresible en formulacion
funcion de corriente - vorticidad (psi-omega), con viscosidad turbulenta efectiva, mas
transporte escalar (trazador para la curva de distribucion de tiempos de residencia, RTD,
y concentracion de sedimento con sedimentacion) y seguimiento lagrangiano de particulas.

Casos:
  A) PLANTA, geometria del AVANCE (una sola camara 28.6 m de ancho x 23 m de largo):
     muestra el cortocircuito hidraulico (chorro central + recirculaciones laterales).
  B) PLANTA, geometria CORREGIDA (una nave esbelta 6.4 m x 31 m): flujo casi piston.
  C) CORTE LONGITUDINAL-VERTICAL de una nave corregida (31 m x 2.5 m): transporte de
     sedimento con sedimentacion -> eficiencia de retencion de la particula de diseno,
     por metodo euleriano (adveccion-difusion-sedimentacion) y lagrangiano (particulas).

Lee : resultados/resultados.json
Sale: figuras/cfd_*.pdf/png, resultados/cfd_desarenador.json, resultados/valores9.tex (macros \\F...),
      resultados/tab_cfd_rtd.tex

Metodo:
  - psi-omega: nabla^2 psi = -omega (Poisson Dirichlet, factorizado una vez con splu);
    transporte de vorticidad explicito (upwind + difusion turbulenta); vorticidad de pared por Thom.
  - Escalar: adveccion upwind + difusion; sedimento con velocidad de caida w_s y deposito en el fondo.
  - RTD por inyeccion de pulso de trazador y registro de la concentracion de salida.
Solo numpy/scipy/matplotlib.
"""
import json
import math
from pathlib import Path

import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import splu
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = Path(__file__).resolve().parent.parent
RES = BASE / "resultados"
FIG = BASE / "figuras"
FIG.mkdir(exist_ok=True)
plt.rcParams.update({"font.family": "serif", "font.size": 9.5, "axes.grid": False})
AZ, AZ2, AMB, ROJ, VER, GR = "#0B3D91", "#1E88E5", "#FF8F00", "#C62828", "#2E7D32", "#6b7280"

R = json.load(open(RES / "resultados.json"))
Qcap = R["Qcap"]
N_nave = int(R.get("N_nave", 4))
b_nave = R.get("B_d_nave", 6.4)
L_d = R.get("L_d", 31)
h_d = R.get("h_d", 2.5)
b_c = R.get("b_c", 3.3)
W_SED = 0.0216            # m/s, velocidad de caida de la particula de 0.20 mm (Arkhangelski)
D_MM = 0.20
NU_T = 1.5e-2            # m2/s, viscosidad turbulenta de momento (campo de flujo)
D_SED = 1.5e-3          # m2/s, difusividad turbulenta vertical del sedimento ~ (k/6) u* h (< NU_T)

V = {}
def put(k, v, d=2):
    V[k] = v if isinstance(v, str) else f"{v:,.{d}f}".replace(",", "\\,")


# =====================================================================================
#  SOLVER psi-omega 2D (dominio rectangular, entrada izquierda, salida derecha)
# =====================================================================================
class Flujo2D:
    """Navier-Stokes 2D incompresible, psi-omega, viscosidad turbulenta NU_T.
    x = direccion principal del flujo (largo L), y = transversal (ancho/alto W).
    Entrada: tramo de ancho w_in centrado en el borde izquierdo, caudal por unidad de
    profundidad q2d = Q/espesor. Salida: todo el borde derecho (o tramo superior si weir)."""

    def __init__(self, L, W, nx, ny, q2d, w_in, y_in_c, outlet="full", w_out=None, y_out_c=None):
        self.L, self.W, self.nx, self.ny = L, W, nx, ny
        self.dx, self.dy = L / (nx - 1), W / (ny - 1)
        self.q2d = q2d
        self.w_in = w_in
        self.u_in = q2d / w_in                       # velocidad media de entrada (m/s)
        self.x = np.linspace(0, L, nx)
        self.y = np.linspace(0, W, ny)
        # psi en los bordes (Dirichlet). psi va de 0 (pared inferior) a q2d (pared superior).
        self.psiB = np.zeros((ny, nx))
        # --- borde izquierdo: pared solida salvo la ventana de entrada
        y0, y1 = y_in_c - w_in / 2, y_in_c + w_in / 2
        for j in range(ny):
            yy = self.y[j]
            if yy <= y0:
                self.psiB[j, 0] = 0.0
            elif yy >= y1:
                self.psiB[j, 0] = q2d
            else:
                self.psiB[j, 0] = q2d * (yy - y0) / (y1 - y0)
        # --- borde derecho: salida
        if outlet == "full":
            self.psiB[:, -1] = q2d * (self.y / W)
        else:  # salida por tramo (vertedero) centrado en y_out_c de ancho w_out
            yo0, yo1 = y_out_c - w_out / 2, y_out_c + w_out / 2
            for j in range(ny):
                yy = self.y[j]
                if yy <= yo0:
                    self.psiB[j, -1] = 0.0
                elif yy >= yo1:
                    self.psiB[j, -1] = q2d
                else:
                    self.psiB[j, -1] = q2d * (yy - yo0) / (yo1 - yo0)
        # --- paredes inferior (psi=0) y superior (psi=q2d)
        self.psiB[0, :] = 0.0
        self.psiB[-1, :] = q2d
        # suaviza esquinas superiores con el valor del borde vertical
        self.psiB[-1, 0] = q2d
        self.psiB[-1, -1] = q2d
        self._factorizar()
        self.psi = self.psiB.copy()
        self.omega = np.zeros((ny, nx))
        self.u = np.zeros((ny, nx))
        self.v = np.zeros((ny, nx))

    def _factorizar(self):
        ny, nx, dx, dy = self.ny, self.nx, self.dx, self.dy
        N = ny * nx
        idx = lambda j, i: j * nx + i
        rows, cols, data = [], [], []
        for j in range(ny):
            for i in range(nx):
                k = idx(j, i)
                if j == 0 or j == ny - 1 or i == 0 or i == nx - 1:
                    rows.append(k); cols.append(k); data.append(1.0)   # Dirichlet
                else:
                    rows += [k, k, k, k, k]
                    cols += [k, idx(j, i - 1), idx(j, i + 1), idx(j - 1, i), idx(j + 1, i)]
                    data += [-2 / dx ** 2 - 2 / dy ** 2, 1 / dx ** 2, 1 / dx ** 2, 1 / dy ** 2, 1 / dy ** 2]
        A = sp.csc_matrix((data, (rows, cols)), shape=(N, N))
        self.lu = splu(A)

    def _resolver_psi(self):
        ny, nx = self.ny, self.nx
        rhs = (-self.omega).copy()
        rhs[0, :] = self.psiB[0, :]; rhs[-1, :] = self.psiB[-1, :]
        rhs[:, 0] = self.psiB[:, 0]; rhs[:, -1] = self.psiB[:, -1]
        self.psi = self.lu.solve(rhs.ravel()).reshape(ny, nx)

    def _velocidades(self):
        dy, dx = self.dy, self.dx
        self.u[1:-1, :] = (self.psi[2:, :] - self.psi[:-2, :]) / (2 * dy)     # u = d psi/dy
        self.v[:, 1:-1] = -(self.psi[:, 2:] - self.psi[:, :-2]) / (2 * dx)    # v = -d psi/dx
        # bordes: entrada impone u, salida extrapola
        self.u[:, 0] = np.gradient(self.psiB[:, 0], self.y)
        self.u[:, -1] = self.u[:, -2]; self.v[:, -1] = self.v[:, -2]
        self.u[0, :] = 0; self.u[-1, :] = 0; self.v[0, :] = 0; self.v[-1, :] = 0

    def resolver(self, n_iter=9000, dt=None, tol=1e-4):
        dx, dy, nu = self.dx, self.dy, NU_T
        if dt is None:
            # paso de tiempo limitado por conveccion (CFL) Y por difusion
            dt = min(0.15 * min(dx, dy) / max(self.u_in, 1e-3),
                     0.20 * min(dx, dy) ** 2 / nu)
        wscale = self.u_in / min(dx, dy)             # escala de vorticidad para el corte de seguridad
        self._resolver_psi(); self._velocidades()
        for it in range(n_iter):
            w = self.omega
            u, v = self.u, self.v
            # adveccion upwind
            dwdx = np.where(u[1:-1, 1:-1] > 0, (w[1:-1, 1:-1] - w[1:-1, :-2]) / dx,
                            (w[1:-1, 2:] - w[1:-1, 1:-1]) / dx)
            dwdy = np.where(v[1:-1, 1:-1] > 0, (w[1:-1, 1:-1] - w[:-2, 1:-1]) / dy,
                            (w[2:, 1:-1] - w[1:-1, 1:-1]) / dy)
            lap = ((w[1:-1, 2:] - 2 * w[1:-1, 1:-1] + w[1:-1, :-2]) / dx ** 2 +
                   (w[2:, 1:-1] - 2 * w[1:-1, 1:-1] + w[:-2, 1:-1]) / dy ** 2)
            wn = w.copy()
            wn[1:-1, 1:-1] = w[1:-1, 1:-1] + dt * (-u[1:-1, 1:-1] * dwdx - v[1:-1, 1:-1] * dwdy + nu * lap)
            # vorticidad de pared (Thom), paredes solidas = inf/sup y tramos solidos de izq/der
            wn[0, :] = 2 * (self.psi[0, :] - self.psi[1, :]) / dy ** 2
            wn[-1, :] = 2 * (self.psi[-1, :] - self.psi[-2, :]) / dy ** 2
            wn[:, 0] = 2 * (self.psi[:, 0] - self.psi[:, 1]) / dx ** 2
            wn[:, -1] = 2 * (self.psi[:, -1] - self.psi[:, -2]) / dx ** 2
            # en las ventanas de entrada/salida la vorticidad de pared no aplica -> 0
            self.omega = np.clip(np.nan_to_num(wn, nan=0.0, posinf=0.0, neginf=0.0), -50 * wscale, 50 * wscale)
            self._resolver_psi(); self._velocidades()
            if it % 50 == 0:
                res = np.nanmax(np.abs(self.omega - w)) / (wscale + 1e-9)
                if it > 300 and res < tol:
                    break
        self.dt_used = dt
        return self

    def residencia_nominal(self, espesor):
        return self.L * self.W * espesor / (self.q2d * espesor)   # = L*W/q2d

    def rtd(self, n_steps=4000, n_pulse=1):
        """Inyecta un pulso de trazador en la entrada y registra la concentracion media de salida.
        Devuelve (t, Cout) normalizados; sirve para t10, t50, t_medio."""
        dx, dy = self.dx, self.dy
        u, v = self.u, self.v
        umax = np.nanmax(np.abs(u)) + 1e-9
        dt = 0.25 * dx / umax
        D = NU_T
        C = np.zeros((self.ny, self.nx))
        y0 = self.psiB[:, 0]
        inj = (np.gradient(y0, self.y) > 1e-6)   # celdas de la ventana de entrada
        tau = self.L * self.W / self.q2d
        t_hist, c_hist = [], []
        peak = 0.0
        for s in range(n_steps):
            if s < n_pulse:
                C[inj, 0] = 1.0
            else:
                C[:, 0] = C[:, 1]      # despues del pulso, entrada limpia (conveccion de salida)
                C[inj, 0] = 0.0
            dCdx = np.where(u[1:-1, 1:-1] > 0, (C[1:-1, 1:-1] - C[1:-1, :-2]) / dx,
                            (C[1:-1, 2:] - C[1:-1, 1:-1]) / dx)
            dCdy = np.where(v[1:-1, 1:-1] > 0, (C[1:-1, 1:-1] - C[:-2, 1:-1]) / dy,
                            (C[2:, 1:-1] - C[1:-1, 1:-1]) / dy)
            lap = ((C[1:-1, 2:] - 2 * C[1:-1, 1:-1] + C[1:-1, :-2]) / dx ** 2 +
                   (C[2:, 1:-1] - 2 * C[1:-1, 1:-1] + C[:-2, 1:-1]) / dy ** 2)
            C[1:-1, 1:-1] += dt * (-u[1:-1, 1:-1] * dCdx - v[1:-1, 1:-1] * dCdy + D * lap)
            C[0, :] = C[1, :]; C[-1, :] = C[-2, :]
            C[:, -1] = C[:, -2]
            # concentracion de salida ponderada por el caudal
            uo = np.clip(u[:, -1], 0, None)
            flujo = uo * C[:, -1]
            cout = flujo.sum() / (uo.sum() + 1e-12)
            t_hist.append(s * dt); c_hist.append(cout)
            peak = max(peak, cout)
            # cortar solo despues de que el pulso salio (pico visto) y la cola decayo
            if peak > 0.02 and cout < 0.01 * peak and s * dt > tau:
                break
        t = np.array(t_hist); c = np.array(c_hist)
        return t, c, tau


def indices_rtd(t, c, tau):
    """t10, t50, t_medio (normalizados por tau) e indice de cortocircuito t10/tau."""
    F = np.cumsum(c) / (np.sum(c) + 1e-12)
    def tq(q):
        return float(np.interp(q, F, t))
    t10, t50 = tq(0.10), tq(0.50)
    tmed = float(np.sum(t * c) / (np.sum(c) + 1e-12))
    return dict(t10=t10, t50=t50, tmed=tmed, tau=tau,
                t10_tau=t10 / tau, t50_tau=t50 / tau, tmed_tau=tmed / tau)


# =====================================================================================
#  CASO A y B (PLANTA): cortocircuito vs flujo piston
# =====================================================================================
def caso_planta(L, W, q2d, w_in, titulo, nx=110, ny=95):
    f = Flujo2D(L, W, nx, ny, q2d, w_in, y_in_c=W / 2, outlet="full").resolver()
    t, c, tau = f.rtd()
    idx = indices_rtd(t, c, tau)
    return f, (t, c, tau, idx)


print("[CFD] Caso A: geometria del avance (camara ancha)...")
L0, B0, h0 = 23.0, 28.65, 2.0                     # geometria del avance (error)
qA = Qcap / 1.0                                   # una sola camara: todo el caudal (m2/s por unidad de profundidad=Qcap/h0... usamos q2d=Qcap/h0)
fA, rA = caso_planta(L0, B0, Qcap / h0, b_c, "avance")
print("[CFD] Caso B: geometria corregida (una nave)...")
qB = (Qcap / N_nave) / h_d
fB, rB = caso_planta(L_d, b_nave, qB, min(b_c, b_nave * 0.9), "corregida")

idxA, idxB = rA[3], rB[3]
put("FccAvance", idxA["t10_tau"], 2); put("FccCorreg", idxB["t10_tau"], 2)
put("FtcincAvance", idxA["t50_tau"], 2); put("FtcincCorreg", idxB["t50_tau"], 2)
put("FLBmalo", B0 / L0, 2); put("FLBbueno", L_d / b_nave, 2)


# =====================================================================================
#  CASO C (CORTE VERTICAL): sedimentacion y eficiencia de retencion
# =====================================================================================
def caso_vertical(L, H, q2d, w_s, nx=170, ny=56):
    """Nave corregida en el plano x-z (modelo de Camp). Entrada: perfil uniforme en toda la
    profundidad, C=1. Transporte: adveccion horizontal (upwind con u), difusion turbulenta
    (D_SED) y SEDIMENTACION en forma de flujo conservativa: flujo descendente w_s*C entre
    celdas, flujo nulo en la superficie y deposito en el fondo (trampa). Eficiencia de
    retencion = masa depositada / masa que entra = 1 - (flujo de salida / flujo de entrada)."""
    f = Flujo2D(L, H, nx, ny, q2d, w_in=H, y_in_c=H / 2, outlet="full").resolver(n_iter=6000)
    dx, dz = f.dx, f.dy
    u = f.u
    umax = np.nanmax(np.abs(u)) + 1e-9
    dt = 0.4 * min(dx / umax, dz / (w_s + 1e-9))
    D = D_SED
    tau_v = L / (q2d / H)                              # tiempo de residencia (s)
    n_scal = int(10 * tau_v / dt) + 3000              # asegura >= 10 tiempos de residencia
    C = np.zeros((ny, nx)); C[:, 0] = 1.0
    for s in range(n_scal):
        # adveccion horizontal (upwind con u) sobre el interior en x; todas las filas en z
        dCdx = np.where(u[:, 1:-1] > 0, (C[:, 1:-1] - C[:, :-2]) / dx, (C[:, 2:] - C[:, 1:-1]) / dx)
        adv_x = np.zeros_like(C); adv_x[:, 1:-1] = -u[:, 1:-1] * dCdx
        # sedimentacion en forma de flujo conservativa: flujo descendente por la cara inferior de la celda j = w_s*C[j]
        # dC/dt[j] = (entra de arriba - sale por abajo)/dz = w_s*(C[j+1]-C[j])/dz ; superficie no recibe; fondo deposita
        set_term = np.zeros_like(C)
        set_term[:-1, :] = w_s * (C[1:, :] - C[:-1, :]) / dz      # celdas j = 0..ny-2
        set_term[-1, :] = -w_s * C[-1, :] / dz                    # superficie (sin aporte desde arriba)
        dep_flux = w_s * C[0, :]                                  # fondo: flujo depositado (sale del dominio)
        # difusion (x,z)
        lap = np.zeros_like(C)
        lap[1:-1, 1:-1] = ((C[1:-1, 2:] - 2 * C[1:-1, 1:-1] + C[1:-1, :-2]) / dx ** 2 +
                           (C[2:, 1:-1] - 2 * C[1:-1, 1:-1] + C[:-2, 1:-1]) / dz ** 2)
        Cn = C + dt * (adv_x + set_term + D * lap)
        Cn[:, 0] = 1.0                                    # entrada
        Cn[0, :] = np.clip(Cn[0, :], 0, None)             # fondo: la celda pierde por deposito (ya en set_term)
        Cn[-1, :] = np.clip(Cn[-1, :], 0, None)
        Cn[:, -1] = Cn[:, -2]                             # salida: adveccion (gradiente nulo)
        Cn = np.clip(Cn, 0, 1.2)
        if s % 500 == 0 and s * dt > 8 * tau_v and np.nanmax(np.abs(Cn - C)) < 1e-7:
            C = Cn; break
        C = Cn
    uo = np.clip(u[:, -1], 0, None)
    flujo_out = float(np.sum(uo * C[:, -1]) * dz)
    flujo_in = float(np.sum(np.clip(u[:, 0], 0, None) * C[:, 0]) * dz)
    efic = 1 - flujo_out / (flujo_in + 1e-12)
    return f, C, efic


def particulas(f, w_s, n=240):
    """Seguimiento lagrangiano: libera n particulas en la entrada repartidas en la profundidad,
    las advecta con (u, v - w_s) + difusion turbulenta; cuenta las que tocan el fondo (retenidas)."""
    rng = np.random.default_rng(7)
    ys = np.linspace(0.02 * f.W, 0.98 * f.W, n)
    xs = np.full(n, 0.02 * f.L)
    estado = np.zeros(n, dtype=int)   # 0 en vuelo, 1 retenida (fondo), 2 escapa (salida)
    trk = [np.column_stack([xs.copy(), ys.copy()])]
    dt = 0.3 * f.dx / (np.nanmax(np.abs(f.u)) + 1e-9)
    for _ in range(6000):
        viv = estado == 0
        if not viv.any():
            break
        ix = np.clip((xs / f.dx).astype(int), 0, f.nx - 2)
        iy = np.clip((ys / f.dy).astype(int), 0, f.ny - 2)
        up = f.u[iy, ix]; vp = f.v[iy, ix] - w_s
        sig = math.sqrt(2 * D_SED * dt)
        xs = np.where(viv, xs + up * dt + rng.normal(0, sig, n), xs)
        ys = np.where(viv, ys + vp * dt + rng.normal(0, sig, n), ys)
        estado = np.where(viv & (ys <= 0), 1, estado)         # toca el fondo -> retenida
        estado = np.where(viv & (xs >= f.L), 2, estado)       # llega a la salida -> escapa
        ys = np.clip(ys, 0, f.W); xs = np.clip(xs, 0, f.L)
        trk.append(np.column_stack([xs.copy(), ys.copy()]))
    ret = int((estado == 1).sum())
    return np.array(trk), estado, ret / n


print("[CFD] Caso C: sedimentacion en nave corregida...")
qC = (Qcap / N_nave) / b_nave          # caudal por unidad de ancho de nave (plano x-z): u_in = qC/h = v_h
fC, Cfield, efic = caso_vertical(L_d, h_d, qC, W_SED)
trk, est, efic_lag = particulas(fC, W_SED)
put("Fefic", efic * 100, 1); put("FeficLag", efic_lag * 100, 1); put("FdPart", D_MM)
put("FnuT", NU_T * 1e3, 1); put("Fws", W_SED * 100, 2)
print(f"[CFD] eficiencia euleriana {efic*100:.1f} %, lagrangiana {efic_lag*100:.1f} %")


# =====================================================================================
#  FIGURAS
# =====================================================================================
def fig_planta(f, idx, fname, titulo, esbeltez):
    fig, ax = plt.subplots(figsize=(6.6, 6.6 * f.W / f.L + 1.2))
    vel = np.sqrt(f.u ** 2 + f.v ** 2)
    X, Y = np.meshgrid(f.x, f.y)
    cf = ax.contourf(X, Y, vel, levels=18, cmap="viridis")
    ax.contour(X, Y, f.psi, levels=22, colors="w", linewidths=0.5, alpha=0.8)
    st = max(1, f.nx // 26)
    ax.quiver(X[::st, ::st], Y[::st, ::st], f.u[::st, ::st], f.v[::st, ::st],
              color="w", scale=np.nanmax(vel) * 22, width=0.0025, alpha=0.7)
    ax.set_title(f"{titulo}  (L/b={esbeltez:.1f}; t10/$\\tau$={idx['t10_tau']:.2f})", fontsize=10)
    ax.set_xlabel("x - direccion del flujo (m)"); ax.set_ylabel("y - ancho (m)")
    ax.set_aspect("equal")
    fig.colorbar(cf, ax=ax, orientation="horizontal", pad=0.12, label="|velocidad| (m/s)", shrink=0.85)
    fig.tight_layout(); fig.savefig(FIG / fname, dpi=130); plt.close(fig)


fig_planta(fA, idxA, "cfd_plan_avance.pdf", "Geometria del avance: camara 28.6 x 23 m", B0 / L0)
fig_planta(fB, idxB, "cfd_plan_corregida.pdf", "Geometria corregida: nave 6.4 x 31 m", L_d / b_nave)

# RTD comparada
fig, ax = plt.subplots(figsize=(7, 3.4))
tA, cA, tauA, _ = rA; tB, cB, tauB, _ = rB
ax.plot(tA / tauA, cA / (cA.max() + 1e-9), color=ROJ, lw=2, label=f"Avance (t10/$\\tau$={idxA['t10_tau']:.2f})")
ax.plot(tB / tauB, cB / (cB.max() + 1e-9), color=VER, lw=2, label=f"Corregida (t10/$\\tau$={idxB['t10_tau']:.2f})")
ax.axvline(1.0, color=GR, ls=":", lw=1, label="flujo piston ideal ($t=\\tau$)")
ax.set_xlabel("tiempo normalizado  $t/\\tau$"); ax.set_ylabel("concentracion de salida (norm.)")
ax.set_xlim(0, 2.5); ax.legend(fontsize=8, frameon=False); ax.grid(alpha=0.3)
fig.tight_layout(); fig.savefig(FIG / "cfd_rtd.pdf"); plt.close(fig)

# Sedimento (campo de concentracion) + eficiencia
fig, ax = plt.subplots(figsize=(8, 3.0))
X, Z = np.meshgrid(fC.x, fC.y)
cf = ax.contourf(X, Z, Cfield, levels=np.linspace(0, 1, 21), cmap="YlOrBr")
ax.contour(X, Z, fC.psi, levels=12, colors="k", linewidths=0.4, alpha=0.5)
ax.set_title(f"Concentracion de sedimento (d={D_MM} mm) - eficiencia {efic*100:.1f} %", fontsize=10)
ax.set_xlabel("x (m)"); ax.set_ylabel("z (m)"); ax.set_aspect(3.0)
fig.colorbar(cf, ax=ax, label="C/C0", shrink=0.9)
fig.tight_layout(); fig.savefig(FIG / "cfd_sedimento.pdf", dpi=130); plt.close(fig)

# Particulas lagrangianas
fig, ax = plt.subplots(figsize=(8, 3.0))
col = {0: GR, 1: VER, 2: ROJ}
for p in range(trk.shape[1]):
    xs, ys = trk[:, p, 0], trk[:, p, 1]
    m = (xs > 0) & (ys >= 0)
    ax.plot(xs[m], ys[m], lw=0.5, color=col[int(est[p])], alpha=0.5)
ax.set_title(f"Trayectorias de particulas: retenidas (verde) {efic_lag*100:.0f} %, escapan (rojo)", fontsize=10)
ax.set_xlabel("x (m)"); ax.set_ylabel("z (m)"); ax.set_xlim(0, L_d); ax.set_ylim(0, h_d); ax.set_aspect(3.0)
fig.tight_layout(); fig.savefig(FIG / "cfd_particulas.pdf", dpi=130); plt.close(fig)

# =====================================================================================
#  SALIDAS
# =====================================================================================
tabla = [
    f"$L/b$ (esbeltez) & {B0/L0:.2f} & {L_d/b_nave:.2f} & $\\geq 4$ \\\\",
    f"$t_{{10}}/\\tau$ (indice de cortocircuito) & {idxA['t10_tau']:.2f} & {idxB['t10_tau']:.2f} & $\\to 1$ (piston) \\\\",
    f"$t_{{50}}/\\tau$ & {idxA['t50_tau']:.2f} & {idxB['t50_tau']:.2f} & $\\to 1$ \\\\",
    f"$\\bar t/\\tau$ (tiempo medio) & {idxA['tmed_tau']:.2f} & {idxB['tmed_tau']:.2f} & $\\to 1$ \\\\",
]
(RES / "tab_cfd_rtd.tex").write_text("\n".join(tabla) + "\n\\bottomrule\n", encoding="utf-8")
(RES / "valores9.tex").write_text("% Generado por calc/cfd_desarenador.py (Vol. 05-E)\n" +
                                  "".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in V.items()), encoding="utf-8")
json.dump(dict(avance=idxA, corregida=idxB, efic_euler=efic, efic_lag=efic_lag,
               d_mm=D_MM, w_s=W_SED, nu_t=NU_T, L_d=L_d, b_nave=b_nave, h_d=h_d, N_nave=N_nave),
          open(RES / "cfd_desarenador.json", "w"), indent=1, default=float)
print(f"[CFD] OK. t10/tau avance={idxA['t10_tau']:.2f} corregida={idxB['t10_tau']:.2f}; "
      f"eficiencia euler={efic*100:.1f}% lag={efic_lag*100:.1f}%")
