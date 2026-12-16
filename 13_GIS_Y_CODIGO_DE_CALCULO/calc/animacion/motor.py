"""Motor de render fuera de pantalla (OpenGL 3.3 por EGL, moderngl) para la animación de la central.

Mundo con z hacia arriba, en metros. Cada objeto es una malla con posición, normal, uv y color por vértice,
y un material: opaco iluminado, agua animada, emisivo o vidrio. Sombras del sol con mapa de sombras (PCF),
niebla atmosférica, cielo degradado, partículas (gotas, sedimento, pulsos de energía) y plano de corte
para ver el interior de las obras. Antialiasing MSAA 4×.
"""
import math

import moderngl
import numpy as np

VS = """
#version 330
uniform mat4 u_model; uniform mat4 u_vp; uniform mat4 u_lvp;
in vec3 in_pos; in vec3 in_nrm; in vec2 in_uv; in vec3 in_col;
out vec3 v_w; out vec3 v_n; out vec2 v_uv; out vec3 v_c; out vec4 v_ls;
void main(){
  vec4 w = u_model * vec4(in_pos, 1.0);
  v_w = w.xyz; v_n = normalize(mat3(u_model) * in_nrm); v_uv = in_uv; v_c = in_col;
  v_ls = u_lvp * w;
  gl_Position = u_vp * w;
}
"""

FS = """
#version 330
uniform vec3 u_sun; uniform vec3 u_sun_col; uniform vec3 u_sky; uniform vec3 u_gnd;
uniform vec3 u_cam; uniform vec3 u_fog; uniform float u_fog_d; uniform float u_fog_h;
uniform vec4 u_tint; uniform int u_mode; uniform float u_time; uniform float u_flow;
uniform int u_use_tex; uniform sampler2D u_tex; uniform int u_shadow_on; uniform sampler2DShadow u_shadow;
uniform vec4 u_clip; uniform int u_clip_on; uniform float u_spec; uniform float u_emis;
in vec3 v_w; in vec3 v_n; in vec2 v_uv; in vec3 v_c; in vec4 v_ls;
out vec4 f_col;
uniform int u_nh; uniform int u_hole_on; uniform vec4 u_ha[12]; uniform vec4 u_hb[12]; uniform float u_hl[12];
bool en_hueco(vec3 w){
  if(u_hole_on == 0) return false;
  for(int i = 0; i < 12; i++){
    if(i >= u_nh) break;
    if(u_hl[i] > 1.5 && u_hole_on < 2) continue;
    vec2 d = w.xy - u_ha[i].xy;
    float a = dot(d, u_ha[i].zw), b = dot(d, vec2(-u_ha[i].w, u_ha[i].z));
    if(abs(a - u_hb[i].z) < u_hb[i].x && abs(b - u_hb[i].w) < u_hb[i].y) return true;
  }
  return false;
}

float hash(vec2 p){ p = mod(p, 251.0); return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
float vnoise(vec2 p){
  vec2 i = floor(p), f = fract(p); vec2 u = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1, 0)), u.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), u.x), u.y);
}
float fbm(vec2 p){ float a = 0.5, s = 0.0; for(int i = 0; i < 4; i++){ s += a * vnoise(p); p *= 2.03; a *= 0.5; } return s; }

float sombra(){
  if(u_shadow_on == 0) return 1.0;
  vec3 p = v_ls.xyz / v_ls.w * 0.5 + 0.5;
  if(p.x < 0.0 || p.x > 1.0 || p.y < 0.0 || p.y > 1.0 || p.z > 1.0) return 1.0;
  float s = 0.0; vec2 t = 1.0 / vec2(textureSize(u_shadow, 0));
  for(int i = -1; i <= 1; i++) for(int j = -1; j <= 1; j++)
    s += texture(u_shadow, vec3(p.xy + vec2(i, j) * t * 1.2, p.z - 0.0015));
  return s / 9.0;
}

vec3 niebla(vec3 c){
  float d = length(v_w - u_cam);
  float h = exp(-max(v_w.z - u_fog_h, 0.0) / 900.0);
  float f = 1.0 - exp(-d * u_fog_d * (0.55 + 0.45 * h));
  return mix(c, u_fog, clamp(f, 0.0, 1.0));
}

void main(){
  if(u_clip_on == 1 && dot(vec4(v_w, 1.0), u_clip) > 0.0) discard;
  if(en_hueco(v_w)) discard;
  vec3 n = normalize(v_n);
  vec3 vdir = normalize(u_cam - v_w);
  if(!gl_FrontFacing) n = -n;
  if(!gl_FrontFacing && u_hole_on > 0){   // cara inferior del terreno vista por un recorte: talud de tierra
    float e = 0.5 + 0.5 * sin(v_w.z * 2.3) * fbm(v_w.xy * 0.5);
    f_col = vec4(niebla(vec3(0.46, 0.36, 0.26) * (0.62 + 0.18 * e)), u_tint.a); return;
  }
  vec3 base = v_c * u_tint.rgb;
  if(u_use_tex == 1){
    base *= texture(u_tex, v_uv).rgb;
    float dcam = length(v_w - u_cam);
    float dn = fbm(v_w.xy * 0.12) * 0.55 + fbm(v_w.xy * 0.7) * 0.45;
    base *= mix(0.74 + 0.52 * dn, 1.0, clamp(dcam / 1500.0, 0.0, 1.0));
  }
  if(u_mode == 2){                      // emisivo (sin luz)
    f_col = vec4(niebla(base * u_emis), u_tint.a); return;
  }
  if(u_mode == 1){                      // agua que corre a lo largo de u (m) con velocidad u_flow (m/s)
    vec2 q = vec2(v_uv.x - u_time * u_flow, v_uv.y);
    float r1 = fbm(q * vec2(0.35, 0.9));
    float r2 = fbm(q * vec2(1.3, 2.6) + vec2(u_time * 0.3, 0.0));
    float est = smoothstep(0.55, 0.85, r1 * 0.6 + r2 * 0.5);
    vec3 hondo = vec3(0.05, 0.22, 0.30), claro = vec3(0.18, 0.46, 0.55);
    vec3 c = mix(hondo, claro, r2) * u_tint.rgb;
    vec3 np = normalize(n + vec3((r2 - 0.5) * 0.35, (r1 - 0.5) * 0.35, 0.0));
    float fres = pow(1.0 - max(dot(np, vdir), 0.0), 3.0);
    vec3 cielo = mix(u_fog, u_sky * 1.4, 0.5);
    c = mix(c, cielo, 0.15 + 0.55 * fres);
    vec3 hv = normalize(u_sun + vdir);
    c += u_sun_col * pow(max(dot(np, hv), 0.0), 90.0) * 0.9 * sombra();
    c = mix(c, vec3(0.92, 0.96, 0.97), est * u_emis);   // espuma (u_emis = cantidad)
    c *= 0.65 + 0.35 * max(dot(n, u_sun), 0.0);
    f_col = vec4(niebla(c), u_tint.a); return;
  }
  float dif = max(dot(n, u_sun), 0.0) * sombra();
  vec3 amb = mix(u_gnd, u_sky, n.z * 0.5 + 0.5);
  vec3 c = base * (amb + u_sun_col * dif);
  if(u_spec > 0.0){
    vec3 hv = normalize(u_sun + vdir);
    c += u_sun_col * pow(max(dot(n, hv), 0.0), 40.0) * u_spec * dif;
  }
  if(u_mode == 3){                      // vidrio / volumen transparente con borde
    float fr = pow(1.0 - abs(dot(n, vdir)), 2.0);
    f_col = vec4(niebla(c), clamp(u_tint.a + fr * 0.4, 0.0, 1.0)); return;
  }
  f_col = vec4(niebla(c) + base * u_emis, u_tint.a);
}
"""

VS_SHADOW = """
#version 330
uniform mat4 u_model; uniform mat4 u_lvp;
in vec3 in_pos; out vec3 v_w;
void main(){ vec4 w = u_model * vec4(in_pos, 1.0); v_w = w.xyz; gl_Position = u_lvp * w; }
"""
FS_SHADOW = """
#version 330
in vec3 v_w;
uniform int u_nh; uniform int u_hole_on; uniform vec4 u_ha[12]; uniform vec4 u_hb[12]; uniform float u_hl[12];
bool en_hueco(vec3 w){
  if(u_hole_on == 0) return false;
  for(int i = 0; i < 12; i++){
    if(i >= u_nh) break;
    if(u_hl[i] > 1.5 && u_hole_on < 2) continue;
    vec2 d = w.xy - u_ha[i].xy;
    float a = dot(d, u_ha[i].zw), b = dot(d, vec2(-u_ha[i].w, u_ha[i].z));
    if(abs(a - u_hb[i].z) < u_hb[i].x && abs(b - u_hb[i].w) < u_hb[i].y) return true;
  }
  return false;
}

void main(){ if(en_hueco(v_w)) discard; }
"""

VS_SKY = """
#version 330
in vec2 in_p; out vec2 v_p;
void main(){ v_p = in_p; gl_Position = vec4(in_p, 0.9999, 1.0); }
"""
FS_SKY = """
#version 330
uniform mat4 u_ivp; uniform vec3 u_fog; uniform vec3 u_zen; uniform vec3 u_sun; uniform vec3 u_sun_col;
in vec2 v_p; out vec4 f_col;
void main(){
  vec4 a = u_ivp * vec4(v_p, -1.0, 1.0), b = u_ivp * vec4(v_p, 1.0, 1.0);
  vec3 d = normalize(b.xyz / b.w - a.xyz / a.w);
  float e = clamp(d.z, -0.2, 1.0);
  vec3 c = mix(u_fog, u_zen, pow(max(e, 0.0), 0.55));
  c += u_sun_col * 0.25 * pow(max(dot(d, u_sun), 0.0), 12.0);
  f_col = vec4(c, 1.0);
}
"""

VS_PT = """
#version 330
uniform mat4 u_vp; uniform float u_px;   // u_px = alto de pantalla / (2 tan(fov/2))
uniform vec3 u_cam;
in vec3 in_pos; in vec4 in_col; in float in_size;
out vec4 v_c; out float v_d;
void main(){
  vec4 p = u_vp * vec4(in_pos, 1.0);
  gl_Position = p; v_c = in_col; v_d = length(in_pos - u_cam);
  gl_PointSize = clamp(in_size * u_px / max(p.w, 0.01), 1.5, 64.0);
}
"""
FS_PT = """
#version 330
uniform vec3 u_fog; uniform float u_fog_d; uniform int u_glow;
in vec4 v_c; in float v_d; out vec4 f_col;
void main(){
  vec2 q = gl_PointCoord * 2.0 - 1.0; float r2 = dot(q, q);
  if(r2 > 1.0) discard;
  vec3 c;
  float a = v_c.a;
  if(u_glow == 1){ c = v_c.rgb * (1.0 + 0.8 * (1.0 - r2)); a *= (1.0 - r2 * 0.7); }
  else {
    float nz = sqrt(1.0 - r2); vec3 n = vec3(q.x, -q.y, nz);
    float l = max(dot(n, normalize(vec3(-0.4, 0.5, 0.75))), 0.0);
    c = v_c.rgb * (0.45 + 0.75 * l) + vec3(1.0) * pow(l, 24.0) * 0.5;
  }
  float f = 1.0 - exp(-v_d * u_fog_d);
  f_col = vec4(mix(c, u_fog, f), a);
}
"""


def perspectiva(fov_deg, asp, n, f):
    t = 1.0 / math.tan(math.radians(fov_deg) / 2)
    m = np.zeros((4, 4), np.float32)
    m[0, 0] = t / asp; m[1, 1] = t; m[2, 2] = (f + n) / (n - f); m[2, 3] = 2 * f * n / (n - f); m[3, 2] = -1
    return m


def orto(l, r, b, t, n, f):
    m = np.eye(4, dtype=np.float32)
    m[0, 0] = 2 / (r - l); m[1, 1] = 2 / (t - b); m[2, 2] = -2 / (f - n)
    m[0, 3] = -(r + l) / (r - l); m[1, 3] = -(t + b) / (t - b); m[2, 3] = -(f + n) / (f - n)
    return m


def mirar(ojo, obj, arriba=(0, 0, 1)):
    ojo, obj, arriba = (np.asarray(v, np.float64) for v in (ojo, obj, arriba))
    f = obj - ojo; f /= np.linalg.norm(f)
    if abs(np.dot(f, arriba)) > 0.999:
        arriba = np.array([0, 1.0, 0])
    s = np.cross(f, arriba); s /= np.linalg.norm(s); u = np.cross(s, f)
    m = np.eye(4)
    m[0, :3] = s; m[1, :3] = u; m[2, :3] = -f
    m[:3, 3] = -m[:3, :3] @ ojo
    return m.astype(np.float32)


def matriz(pos=(0, 0, 0), rot_z=0.0, escala=(1, 1, 1), rot_x=0.0, rot_y=0.0):
    cz, sz = math.cos(rot_z), math.sin(rot_z)
    cx, sx = math.cos(rot_x), math.sin(rot_x)
    cy, sy = math.cos(rot_y), math.sin(rot_y)
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    m = np.eye(4)
    m[:3, :3] = Rz @ Ry @ Rx @ np.diag(escala)
    m[:3, 3] = pos
    return m.astype(np.float32)


class Objeto:
    """Malla en la GPU con su material."""

    def __init__(self, motor, datos, grupo="", modo=0, tint=(1, 1, 1, 1), tex=None, flujo=0.0, espuma=0.0,
                 sombra=True, spec=0.0, emis=0.0, modelo=None, recorte=True):
        self.m = motor
        self.grupo, self.modo, self.tint, self.tex = grupo, modo, tuple(tint), tex
        self.flujo, self.espuma, self.sombra, self.spec, self.emis = flujo, espuma, sombra, spec, emis
        self.modelo = np.eye(4, dtype=np.float32) if modelo is None else modelo
        self.visible = True
        self.recorte = recorte              # le afecta el plano de corte
        self.huecos = False                 # el terreno se recorta donde están las obras
        self.n = len(datos)
        ctx = motor.ctx
        self.vbo = ctx.buffer(np.ascontiguousarray(datos, dtype="f4").tobytes())
        self.vao = ctx.vertex_array(motor.p, [(self.vbo, "3f 3f 2f 3f", "in_pos", "in_nrm", "in_uv", "in_col")])
        self.vao_s = ctx.vertex_array(motor.ps, [(self.vbo, "3f 12x 8x 12x", "in_pos")])

    @property
    def transparente(self):
        return self.tint[3] < 0.999 or self.modo == 3


class Particulas:
    """Nube de puntos con tamaño en metros (se actualiza en cada cuadro)."""

    def __init__(self, motor, nmax, brillo=False, grupo=""):
        self.m, self.nmax, self.brillo, self.grupo = motor, nmax, brillo, grupo
        self.bajo_agua = False      # True: se dibuja antes que el agua, que la vela por encima
        self.vbo = motor.ctx.buffer(reserve=nmax * 8 * 4)
        self.vao = motor.ctx.vertex_array(motor.pp, [(self.vbo, "3f 4f 1f", "in_pos", "in_col", "in_size")])
        self.n = 0
        self.visible = True

    def poner(self, pos, col, tam):
        n = min(len(pos), self.nmax)
        if n == 0:
            self.n = 0
            return
        d = np.zeros((n, 8), np.float32)
        d[:, :3] = pos[:n]; d[:, 3:7] = col[:n] if np.ndim(col) == 2 else col; d[:, 7] = tam[:n] if np.ndim(tam) else tam
        self.vbo.write(d.tobytes())
        self.n = n


class Motor:
    def __init__(self, W=1920, H=1080, msaa=4, sombra_px=4096):
        self.W, self.H = W, H
        self.ctx = ctx = moderngl.create_standalone_context(backend="egl")
        self.p = ctx.program(vertex_shader=VS, fragment_shader=FS)
        self.ps = ctx.program(vertex_shader=VS_SHADOW, fragment_shader=FS_SHADOW)
        self.psky = ctx.program(vertex_shader=VS_SKY, fragment_shader=FS_SKY)
        self.pp = ctx.program(vertex_shader=VS_PT, fragment_shader=FS_PT)
        tri = np.array([-1, -1, 3, -1, -1, 3], "f4")
        self.vao_sky = ctx.vertex_array(self.psky, [(ctx.buffer(tri.tobytes()), "2f", "in_p")])
        self.fbo_ms = ctx.framebuffer([ctx.renderbuffer((W, H), 4, samples=msaa)], ctx.depth_renderbuffer((W, H), samples=msaa))
        self.fbo = ctx.framebuffer([ctx.renderbuffer((W, H), 4)], ctx.depth_renderbuffer((W, H)))
        self.tsom = ctx.depth_texture((sombra_px, sombra_px))
        self.tsom.compare_func = "<="
        self.tsom.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.fbo_s = ctx.framebuffer(depth_attachment=self.tsom)
        self.objetos, self.particulas = [], []
        self.blanco = ctx.texture((1, 1), 3, bytes([255, 255, 255]))
        # ambiente por defecto (día claro en la selva alta)
        self.sol = np.array([-0.45, 0.35, 0.82]); self.sol /= np.linalg.norm(self.sol)
        self.sol_col = np.array([1.0, 0.95, 0.86]) * 1.05
        self.cielo = np.array([0.42, 0.52, 0.66]) * 0.9
        self.suelo = np.array([0.30, 0.27, 0.22]) * 0.8
        self.niebla = np.array([0.72, 0.78, 0.84]); self.zenit = np.array([0.30, 0.48, 0.74])
        self.niebla_d = 0.00012; self.niebla_h = 400.0
        self.corte = None
        self.fov = 45.0
        self.huecos = []                     # (cx, cy, ang, x0, x1, y0, y1): rectángulos donde no se dibuja el terreno

    # ---------------------------------------------------------------------------------------
    def textura(self, img, mip=True):
        h, w = img.shape[:2]
        t = self.ctx.texture((w, h), img.shape[2], np.ascontiguousarray(img[::-1]).tobytes())
        if mip:
            t.build_mipmaps(); t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR); t.anisotropy = 8.0
        return t

    def agregar(self, datos, **kw):
        o = Objeto(self, datos, **kw)
        self.objetos.append(o)
        return o

    def nube(self, nmax, brillo=False, grupo=""):
        p = Particulas(self, nmax, brillo, grupo)
        self.particulas.append(p)
        return p

    # ---------------------------------------------------------------------------------------
    def render(self, ojo, obj, t=0.0, grupos=None, sombra_centro=None, sombra_radio=200.0, cerca=None, lejos=None,
               fov=None, arriba=(0, 0, 1)):
        """Dibuja la escena y devuelve la imagen RGB (H × W × 3, uint8)."""
        ctx = self.ctx
        fov = fov or self.fov
        ojo = np.asarray(ojo, float); obj = np.asarray(obj, float)
        dist = float(np.linalg.norm(obj - ojo))
        cerca = cerca or max(0.05, dist / 400)
        lejos = lejos or max(20000.0, dist * 6)
        V = mirar(ojo, obj, arriba)
        P = perspectiva(fov, self.W / self.H, cerca, lejos)
        VP = (P @ V).astype(np.float32)
        self.VP, self.ojo = VP, ojo
        vis = lambda o: o.visible and (grupos is None or o.grupo in grupos or o.grupo == "")
        # ---- sombras
        som = sombra_centro is not None
        if som:
            c = np.asarray(sombra_centro, float); r = sombra_radio
            LV = mirar(c + self.sol * r * 3, c)
            LP = orto(-r, r, -r, r, r * 0.5, r * 6)
            LVP = (LP @ LV).astype(np.float32)
            self.fbo_s.use(); ctx.viewport = (0, 0) + self.tsom.size
            ctx.clear(depth=1.0); ctx.enable(moderngl.DEPTH_TEST); ctx.disable(moderngl.CULL_FACE)
            self.ps["u_lvp"].write(LVP.T.tobytes())
            self._huecos(self.ps)
            for o in self.objetos:
                if vis(o) and o.sombra and not o.transparente and o.modo != 1:
                    self.ps["u_model"].write(o.modelo.T.tobytes())
                    self.ps["u_hole_on"].value = int(o.huecos)
                    o.vao_s.render(moderngl.TRIANGLES)
        else:
            LVP = np.eye(4, dtype=np.float32)
        # ---- escena
        self.fbo_ms.use(); ctx.viewport = (0, 0, self.W, self.H)
        ctx.clear(*self.niebla, 1.0, depth=1.0)
        ctx.disable(moderngl.DEPTH_TEST)
        ps = self.psky
        ps["u_ivp"].write(np.linalg.inv(VP).T.astype("f4").tobytes())
        ps["u_fog"].value = tuple(self.niebla); ps["u_zen"].value = tuple(self.zenit)
        ps["u_sun"].value = tuple(self.sol); ps["u_sun_col"].value = tuple(self.sol_col)
        self.vao_sky.render(moderngl.TRIANGLES)
        ctx.enable(moderngl.DEPTH_TEST); ctx.disable(moderngl.CULL_FACE)
        p = self.p
        p["u_vp"].write(VP.T.tobytes()); p["u_lvp"].write(LVP.T.tobytes())
        p["u_sun"].value = tuple(self.sol); p["u_sun_col"].value = tuple(self.sol_col)
        p["u_sky"].value = tuple(self.cielo); p["u_gnd"].value = tuple(self.suelo)
        p["u_cam"].value = tuple(ojo); p["u_fog"].value = tuple(self.niebla)
        p["u_fog_d"].value = self.niebla_d; p["u_fog_h"].value = self.niebla_h
        p["u_time"].value = t
        p["u_shadow_on"].value = 1 if som else 0
        self.tsom.use(1); p["u_shadow"].value = 1
        p["u_tex"].value = 0
        self._huecos(p)
        if self.corte is not None:
            p["u_clip"].value = tuple(self.corte)
        opacos = [o for o in self.objetos if vis(o) and not o.transparente]
        transp = [o for o in self.objetos if vis(o) and o.transparente]
        transp.sort(key=lambda o: -np.linalg.norm(o.modelo[:3, 3] + getattr(o, "centro", np.zeros(3)) - ojo))
        for o in opacos:
            self._dibujar(o)
        ctx.enable(moderngl.BLEND); ctx.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA
        pp = self.pp
        pp["u_vp"].write(VP.T.tobytes()); pp["u_cam"].value = tuple(ojo)
        pp["u_px"].value = self.H / (2 * math.tan(math.radians(fov) / 2))
        pp["u_fog"].value = tuple(self.niebla); pp["u_fog_d"].value = self.niebla_d
        ctx.enable(moderngl.PROGRAM_POINT_SIZE)

        def particulas(bajo):
            for q in self.particulas:
                if q.bajo_agua == bajo and q.visible and q.n and (grupos is None or q.grupo in grupos or q.grupo == ""):
                    pp["u_glow"].value = 1 if q.brillo else 0
                    if q.brillo:
                        ctx.blend_func = moderngl.SRC_ALPHA, moderngl.ONE
                        ctx.depth_mask = False
                    q.vao.render(moderngl.POINTS, vertices=q.n)
                    ctx.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA
                    ctx.depth_mask = True
        particulas(True)
        for o in transp:
            self._dibujar(o)
        particulas(False)
        ctx.disable(moderngl.BLEND)
        ctx.copy_framebuffer(self.fbo, self.fbo_ms)
        img = np.frombuffer(self.fbo.read(components=3), np.uint8).reshape(self.H, self.W, 3)[::-1]
        return img

    def _huecos(self, prog):
        n = min(len(self.huecos), 12)
        prog["u_nh"].value = n
        a = np.zeros((12, 4), np.float32); b = np.zeros((12, 4), np.float32); lv = np.zeros(12, np.float32)
        for i, h in enumerate(self.huecos[:12]):
            cx, cy, ang, x0, x1, y0, y1 = h[:7]
            a[i] = (cx, cy, math.cos(ang), math.sin(ang)); b[i] = ((x1 - x0) / 2, (y1 - y0) / 2, (x0 + x1) / 2, (y0 + y1) / 2)
            lv[i] = h[7] if len(h) > 7 else 1      # nivel 2: solo recorta objetos con huecos == 2 (terreno grueso)
        prog["u_ha"].write(a.tobytes()); prog["u_hb"].write(b.tobytes())
        if "u_hl" in prog: prog["u_hl"].write(lv.tobytes())

    def _dibujar(self, o):
        p = self.p
        p["u_hole_on"].value = int(o.huecos)
        p["u_model"].write(o.modelo.T.tobytes())
        p["u_tint"].value = o.tint; p["u_mode"].value = o.modo; p["u_flow"].value = o.flujo
        p["u_spec"].value = o.spec; p["u_emis"].value = o.espuma if o.modo == 1 else o.emis
        p["u_clip_on"].value = 1 if (self.corte is not None and o.recorte) else 0
        if o.tex is not None:
            o.tex.use(0); p["u_use_tex"].value = 1
        else:
            self.blanco.use(0); p["u_use_tex"].value = 0
        o.vao.render(moderngl.TRIANGLES)

    def proyectar(self, pts):
        """Coordenadas de pantalla (px) de puntos del mundo, con la cámara del último render. z<0: detrás."""
        pts = np.atleast_2d(np.asarray(pts, float))
        h = np.c_[pts, np.ones(len(pts))] @ self.VP.T
        w = h[:, 3:4]
        ndc = h[:, :3] / np.where(np.abs(w) < 1e-9, 1e-9, w)
        x = (ndc[:, 0] * 0.5 + 0.5) * self.W
        y = (1 - (ndc[:, 1] * 0.5 + 0.5)) * self.H
        return np.c_[x, y, w[:, 0]]
