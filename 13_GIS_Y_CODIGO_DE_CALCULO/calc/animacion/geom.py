"""Construcción de mallas para el motor: cada malla es un arreglo (n, 11) de triángulos sueltos
con posición (3), normal (3), uv (2) y color (3)."""
import math

import numpy as np
import trimesh


def _arr(V, N, UV, C):
    n = len(V)
    out = np.zeros((n, 11), np.float32)
    out[:, :3] = V; out[:, 3:6] = N; out[:, 6:8] = UV
    out[:, 8:11] = C if np.ndim(C) == 2 else np.broadcast_to(np.asarray(C, np.float32), (n, 3))
    return out


def color(hexa):
    hexa = hexa.lstrip("#")
    return np.array([int(hexa[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def de_trimesh(tm, col=(0.7, 0.7, 0.7), suave=0.5, uv_escala=None):
    """Malla de trimesh → arreglo. 'suave' = ángulo (rad) bajo el cual las normales se promedian."""
    if suave:
        tm = trimesh.graph.smooth_shade(tm, angle=suave) if hasattr(trimesh.graph, "smooth_shade") else tm.smooth_shaded
        V = tm.vertices[tm.faces].reshape(-1, 3)
        N = tm.vertex_normals[tm.faces].reshape(-1, 3)
    else:
        V = tm.vertices[tm.faces].reshape(-1, 3)
        N = np.repeat(tm.face_normals, 3, axis=0)
    if uv_escala:
        UV = V[:, :2] / uv_escala
    else:
        UV = np.zeros((len(V), 2))
    return _arr(V, N, UV, col)


def de_manifold(man, col=(0.7, 0.7, 0.7), suave=0.5):
    mg = man.to_mesh()
    tm = trimesh.Trimesh(np.asarray(mg.vert_properties)[:, :3], np.asarray(mg.tri_verts), process=True)
    return de_trimesh(tm, col, suave)


def unir(*partes):
    partes = [p for p in partes if p is not None and len(p)]
    return np.concatenate(partes) if partes else np.zeros((0, 11), np.float32)


def transformar(a, M):
    a = a.copy()
    a[:, :3] = a[:, :3] @ M[:3, :3].T + M[:3, 3]
    Ni = np.linalg.inv(M[:3, :3]).T
    n = a[:, 3:6] @ Ni.T
    a[:, 3:6] = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    if np.linalg.det(M[:3, :3]) < 0:                        # espejo: invertir el sentido de los triángulos
        a = a.reshape(-1, 3, 11)[:, ::-1].reshape(-1, 11)
    return a


def caja(x0, y0, z0, x1, y1, z1, col=(0.7, 0.7, 0.7)):
    tm = trimesh.creation.box(extents=[abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)])
    tm.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
    return de_trimesh(tm, col, suave=0)


def cilindro(p0, p1, r, col=(0.7, 0.7, 0.7), n=32, tapas=True, r1=None):
    """Cilindro (o tronco de cono si r1) entre dos puntos."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    r1 = r if r1 is None else r1
    eje = p1 - p0; L = np.linalg.norm(eje); w = eje / L
    a = np.array([1.0, 0, 0]) if abs(w[0]) < 0.9 else np.array([0, 1.0, 0])
    u = np.cross(w, a); u /= np.linalg.norm(u); v = np.cross(w, u)
    th = np.linspace(0, 2 * np.pi, n + 1)
    c, s = np.cos(th), np.sin(th)
    ring = lambda p, rr: p + rr * (np.outer(c, u) + np.outer(s, v))
    A, B = ring(p0, r), ring(p1, r1)
    nrm = np.outer(c, u) + np.outer(s, v)
    slope = (r - r1) / L
    nrm = nrm + slope * w; nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    V, N = [], []
    for i in range(n):
        V += [A[i], B[i], B[i + 1], A[i], B[i + 1], A[i + 1]]
        N += [nrm[i], nrm[i], nrm[i + 1], nrm[i], nrm[i + 1], nrm[i + 1]]
    if tapas:
        for P, R, sg in ((A, p0, -1), (B, p1, 1)):
            for i in range(n):
                V += [R, P[i + 1], P[i]] if sg < 0 else [R, P[i], P[i + 1]]
                N += [sg * w] * 3
    V, N = np.array(V), np.array(N)
    UV = np.zeros((len(V), 2))
    return _arr(V, N, UV, col)


def esfera(c, r, col=(0.7, 0.7, 0.7), sub=2):
    tm = trimesh.creation.icosphere(subdivisions=sub, radius=r)
    tm.apply_translation(c)
    return de_trimesh(tm, col, suave=1.5)


def _marcos(P):
    """Tangentes y normales (transporte paralelo) a lo largo de una polilínea 3D."""
    P = np.asarray(P, float)
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    a = np.array([0, 0, 1.0]) if abs(T[0, 2]) < 0.9 else np.array([1.0, 0, 0])
    U = [np.cross(T[0], a)]; U[0] /= np.linalg.norm(U[0])
    for i in range(1, len(P)):
        u = U[-1] - np.dot(U[-1], T[i]) * T[i]
        U.append(u / np.linalg.norm(u))
    U = np.array(U)
    W = np.cross(T, U)
    return T, U, W


def tubo(P, r, col=(0.7, 0.7, 0.7), n=24, uv_largo=True):
    """Tubo de radio r a lo largo de la polilínea P (uv.x = progresiva en m, uv.y = ángulo)."""
    P = np.asarray(P, float)
    T, U, W = _marcos(P)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    th = np.linspace(0, 2 * np.pi, n + 1)
    V, N, UV = [], [], []
    for i in range(len(P) - 1):
        for j in range(n):
            q = []
            for (k, a) in ((i, j), (i + 1, j + 1), (i + 1, j), (i, j), (i, j + 1), (i + 1, j + 1)):   # antihorario visto desde fuera
                nn = math.cos(th[a]) * U[k] + math.sin(th[a]) * W[k]
                V.append(P[k] + r * nn); N.append(nn); UV.append((s[k], th[a] * r))
    return _arr(np.array(V), np.array(N), np.array(UV), col)


def cinta(P, ancho, col=(0.7, 0.7, 0.7), arriba=(0, 0, 1), anchos=None):
    """Cinta horizontal de 'ancho' a lo largo de P (uv.x = progresiva, uv.y = posición transversal, m)."""
    P = np.asarray(P, float)
    d = np.gradient(P[:, :2], axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True)
    lat = np.c_[-d[:, 1], d[:, 0], np.zeros(len(P))]
    w = np.full(len(P), ancho) if anchos is None else np.asarray(anchos)
    A = P + lat * (w[:, None] / 2); B = P - lat * (w[:, None] / 2)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    V, UV = [], []
    for i in range(len(P) - 1):
        V += [A[i], B[i], B[i + 1], A[i], B[i + 1], A[i + 1]]
        UV += [(s[i], w[i] / 2), (s[i], -w[i] / 2), (s[i + 1], -w[i + 1] / 2), (s[i], w[i] / 2), (s[i + 1], -w[i + 1] / 2),
               (s[i + 1], w[i + 1] / 2)]
    V = np.array(V)
    N = np.tile(np.asarray(arriba, float), (len(V), 1))
    return _arr(V, N, np.array(UV), col)


def pared(P, z0, z1, col=(0.7, 0.7, 0.7)):
    """Pared vertical delgada (una cara, doble iluminación) sobre la polilínea P entre z0(s) y z1(s)."""
    P = np.asarray(P, float)
    z0 = np.broadcast_to(z0, len(P)); z1 = np.broadcast_to(z1, len(P))
    V, N = [], []
    for i in range(len(P) - 1):
        a0 = np.r_[P[i, :2], z0[i]]; a1 = np.r_[P[i, :2], z1[i]]
        b0 = np.r_[P[i + 1, :2], z0[i + 1]]; b1 = np.r_[P[i + 1, :2], z1[i + 1]]
        d = P[i + 1, :2] - P[i, :2]; nn = np.r_[-d[1], d[0], 0] / (np.linalg.norm(d) + 1e-9)
        V += [a0, b0, b1, a0, b1, a1]; N += [nn] * 6
    return _arr(np.array(V), np.array(N), np.zeros((len(V), 2)), col)


def malla_xy(X, Y, Z, col=(1, 1, 1), uv=None):
    """Superficie de una grilla regular (Z[j, i] en X[i], Y[j]); uv en [0, 1] si no se da."""
    ny, nx = Z.shape
    XX, YY = np.meshgrid(X, Y)
    P = np.dstack([XX, YY, Z])
    gy, gx = np.gradient(Z, Y, X)
    Nn = np.dstack([-gx, -gy, np.ones_like(Z)]); Nn /= np.linalg.norm(Nn, axis=2, keepdims=True)
    if uv is None:
        U = (XX - X[0]) / (X[-1] - X[0]); Vv = (YY - Y[0]) / (Y[-1] - Y[0])
    else:
        U, Vv = uv
    UVg = np.dstack([U, Vv])
    i = np.arange(nx - 1); j = np.arange(ny - 1)
    I, J = np.meshgrid(i, j)
    I, J = I.ravel(), J.ravel()
    idx = np.stack([np.c_[J, I], np.c_[J, I + 1], np.c_[J + 1, I + 1], np.c_[J, I], np.c_[J + 1, I + 1], np.c_[J + 1, I]], axis=1)
    jj, ii = idx[..., 0].ravel(), idx[..., 1].ravel()
    C = col[jj, ii] if np.ndim(col) == 3 else col
    return _arr(P[jj, ii], Nn[jj, ii], UVg[jj, ii], C)


def flecha(p0, p1, r, col):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = p1 - p0; L = np.linalg.norm(d)
    pm = p0 + d * (1 - min(0.35, 4 * r / L))
    return unir(cilindro(p0, pm, r, col, 16), cilindro(pm, p1, r * 2.4, col, 16, r1=0.001))
