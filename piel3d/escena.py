"""Gota, escena de la piel. MODO=cuerpo | pulsado | encendido | luz | ids | pieza_<nombre>   ->  $CACHE/<MODO>.exr
Uso: MODO=cuerpo ESCALA=.5 MUESTRAS=32 PASO=3 r.sh escena.py"""
import sys, os
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [AQUI]
from estudio import *
import numpy as np, entorno
from scipy.ndimage import gaussian_filter1d
from forma import *; from mallas import *; from geometria import contorno, eje_carril
MODO = os.environ.get('MODO', 'cuerpo'); PULSADO = MODO == 'pulsado'; ENC = MODO in ('encendido', 'derrame'); LUZ = MODO in ('luz', 'derrame'); IDS = MODO == 'ids'; PIEZA = MODO[6:] if MODO.startswith('pieza_') else ''
HUNDE = 34 if PULSADO else 0
s = nuevo(2400, 1500, 160); s.render.image_settings.file_format = 'OPEN_EXR'; s.render.image_settings.color_depth = '16'
s.cycles.sample_clamp_indirect = 10; s.cycles.max_bounces = 12; s.cycles.glossy_bounces = 8; s.cycles.caustics_reflective = True; s.cycles.blur_glossy = .1
s.cycles.use_adaptive_sampling = True; s.cycles.adaptive_threshold = .003; s.cycles.seed = 3
if IDS: s.cycles.use_denoising = False; s.cycles.samples = 1; s.cycles.filter_width = .01; s.cycles.pixel_filter_type = 'BOX'

# ---------- mundo ----------
W = bpy.data.worlds.new('w'); s.world = W; W.use_nodes = True; nt = W.node_tree
if LUZ or IDS: nt.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1)
else:
    m = entorno.mapa(4096, 'cromo' if not PIEZA else 'joya' if PIEZA in ('cuenta', 'gotita') else 'boton_on' if PIEZA.endswith('_on') else 'boton' if PIEZA in ('cerrar', 'minimizar') else 'gota'); h, w = m.shape[:2]
    im = bpy.data.images.new('mundo', w, h, alpha=False, float_buffer=True); im.colorspace_settings.name = 'Non-Color'
    im.pixels.foreach_set(np.dstack([m, np.ones((h, w), F)]).ravel()); im.pack()
    t = nt.nodes.new('ShaderNodeTexEnvironment'); t.image = im; nt.links.new(t.outputs[0], nt.nodes['Background'].inputs[0])

# ---------- materiales ----------
NIDS = {}
def flat(clave):
    """color plano por zona, para medir contornos"""
    if clave not in NIDS: NIDS[clave] = len(NIDS) + 1
    k = NIDS[clave]; return espec(mat(clave, (0, 0, 0), emision=(k / 64, 0, 0), fuerza=1, rugosidad=1), 0)
def con_luz(m, fuerza=1.0):
    """suma la emisión guardada en los vértices (atributo 'luz')"""
    n, l = m.node_tree.nodes, m.node_tree.links; a = n.new('ShaderNodeAttribute'); a.attribute_name = 'luz'; b = n['Principled BSDF'].inputs
    l.new(a.outputs['Color'], b['Emission Color']); b['Emission Strength'].default_value = 0 if LUZ and m.name != 'opal' else fuerza; return m
def espec(m, v): m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = v; return m
negro = espec(mat('negro', (0, 0, 0), rugosidad=1), 0)
CROMO = cromo((.93, .955, .97), .012)
if LUZ: b = CROMO.node_tree.nodes['Principled BSDF'].inputs; b['Roughness'].default_value = .30; b['Coat Weight'].default_value = 1; b['Coat IOR'].default_value = 2.6; b['Coat Roughness'].default_value = .03
CAUCHO = negro if LUZ else espec(mat('caucho', (.0025, .007, .009), rugosidad=.32), .30)
CUENCO = negro if LUZ else con_luz(espec(mat('cuenco', (.006, .024, .031), rugosidad=.42), .25))
OPAL = negro if MODO == 'luz' else con_luz(mat('opal', (.10, .22, .03) if ENC else (.25, .42, .45) if PULSADO else (.46, .67, .70), rugosidad=.22, barniz=1, barniz_rug=.045, subsup=.5))
if MODO != 'luz':
    b = OPAL.node_tree.nodes['Principled BSDF'].inputs; b['Coat IOR'].default_value = 2.1; b['Subsurface Radius'].default_value = (.7, 1.0, 1.0); b['Subsurface Scale'].default_value = .10
METAL = mat('metal', (.95, .97, .98) if not PULSADO else (.50, .56, .58), metal=1, rugosidad=.34)          # teclas macizas, satinadas, del mismo metal que el chasis
RANURA = mat('ranura', (0, 0, 0), emision=(.15, .52, .01), fuerza=.9) if ENC else CAUCHO                        # al encenderse, la luz sale por la junta
LIMA = espec(con_luz(mat('lima', (.05, .10, .0), rugosidad=.03)), .6)
def Z(m, clave): return flat(clave) if IDS else m

# ---------- mallas ----------
def crea(nombre, v, f, material, n=None, luz=None):
    me = bpy.data.meshes.new(nombre); vp = np.asarray(v, F); v = a_blender(vp).astype(F); f = np.asarray(f, np.int32); k = f.shape[1]
    me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel()); me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.ravel())
    me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(len(f), dtype=np.int32) * k); me.update(calc_edges=True); me.validate(clean_customdata=False)
    o = objeto(me, material)
    if n is not None: me.normals_split_custom_set_from_vertices(n.astype(np.float64))
    if luz is not None:
        c = np.ones((len(v), 4), F); c[:, :3] = luz(vp[:, 0], vp[:, 1]); me.attributes.new('luz', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', c.ravel())
    return o
def sdf(nombre, f, caja, material, paso=2.0, luz=None, extra=''):
    x, y, p = [np.arange(a - 3 * paso, b + 4 * paso, paso, F) for a, b in caja]
    v, c, n = malla_sdf(f, x, y, p, nombre, extra); return crea(nombre, v, c, material, n, luz)
def cuenco(nombre, f2, caja, base, hondo, r, material, luz, paso=1.5, eje=None, vuelo=3):
    """fondo cóncavo de un recipiente cualquiera a partir de su contorno 2D"""
    x, y = [np.arange(a, b, paso, F) for a, b in caja]; X, Y = np.meshgrid(x, y, indexing='ij'); d = f2(X, Y)
    if eje is not None: r = np.minimum(r, ancho_local(f2, eje, x)[:, None] + 1); hondo = hondo * np.clip(r / np.max(r), .35, 1)
    t = np.clip(-d / r, 0, 1); P = base + hondo * np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1)); ok = d < vuelo           # vuelo: cuánto se mete por debajo del cromo, para que no quede rendija
    q = ok[:-1, :-1] & ok[1:, :-1] & ok[1:, 1:] & ok[:-1, 1:]; I, J = np.nonzero(q); ny = len(y); k = lambda i, j: i * ny + j
    f = np.stack([k(I, J), k(I + 1, J), k(I + 1, J + 1), k(I, J + 1)], 1); us, inv = np.unique(f, return_inverse=True)
    v = np.stack([X, Y, P], -1).reshape(-1, 3)[us]; return crea(nombre, v, inv.reshape(f.shape), material, luz=luz)
def varilla(puntos, r, material, cerrada=False):
    cu = bpy.data.curves.new('v', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r / U; cu.bevel_resolution = 8; cu.use_fill_caps = True
    sp = cu.splines.new('POLY'); q = a_blender(np.asarray(puntos, F)); sp.points.add(len(q) - 1)
    sp.points.foreach_set('co', np.c_[q, np.ones(len(q))].astype(F).ravel()); sp.use_cyclic_u = cerrada
    o = bpy.data.objects.new('v', cu); s.collection.objects.link(o); cu.materials.append(material); return o
def junta(f2, caja, p, r, clave):
    c = np.array(contorno(f2, caja, .04)); varilla(np.c_[c, np.full(len(c), p)], r, Z(CAUCHO, clave), True)
def bola(x, y, p, r, material):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=r / U, location=((x - 1200) / U, p / U, (750 - y) / U))
    o = bpy.context.object; o.data.shade_smooth(); o.data.materials.append(material); return o
def cabujon(d2, p, base, alto, r):
    e = np.maximum(d2 + r, 0); q = (p - base) * F(r / alto); return np.sqrt(e * e + q * q) - r
def tecla3d(f2, Y, base=-24, alto=44, r=40.0, n=2.5, cae=.13):
    """cojín de cristal: hombros redondos y cara casi plana, vencida un poco hacia abajo para que el centro quede limpio de reflejos"""
    def f(x, y, p):
        e = np.maximum(f2(x, y) + r, 0) / r; q = np.abs(p - base - cae * (y - Y)) / alto; return ((e ** n + q ** n + 1e-9) ** (1 / n) - 1) * F(r)
    return f
paso_s = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def ancho_local(f2, cuello, x):
    """semianchura del recipiente en cada x, solo hacia el lado del cuello. cuello=(y del eje, x del centro, sentido, R)"""
    ay, xc, sg, R = cuello; xs = np.arange(xc - 420, xc + 420, 1, F); q = np.maximum(np.max([-f2(xs, ay + k + 0 * xs) for k in (-15, -10, -6, -2, 0, 2)], 0), 5)
    q = np.where((xs - xc) * sg > 0, np.minimum(q, R), R); return np.interp(x, xs, gaussian_filter1d(q, 13)).astype(F)
def fondo_luz(f2, R, oscuro=(.0018, .009, .013), claro=(.010, .080, .096), filo=(.03, .23, .25), ancho=.05, eje=None):
    """profundidad de un recipiente vacío, siguiendo su contorno: arriba en sombra, abajo recoge luz, y un filo fino junto al borde inferior"""
    def f(x, y):
        Q = R if eje is None else ancho_local(f2, eje, x); h = max(2.0, R * .06); g = np.clip((f2(x, y + h) - f2(x, y - h)) / (2 * h), -1, 1); r = 1 - np.clip(-f2(x, y) / Q, 0, 1); v = g * paso_s(0, .5, r)
        t = paso_s(-.5, 1.05, v) ** 1.6 * paso_s(.15, 1.0, r); q = np.exp(-((r - .90) / ancho) ** 2) * paso_s(.25, .98, g)
        return np.array(oscuro) + t[:, None] * (np.array(claro) - oscuro) + q[:, None] * np.array(filo)
    return f

def invisible(m):
    """emite hacia la escena, pero la cámara la ve negra"""
    if m is negro: return
    n, l = m.node_tree.nodes, m.node_tree.links; b = n['Principled BSDF']; lp = n.new('ShaderNodeLightPath'); mx = n.new('ShaderNodeMixShader'); h = n.new('ShaderNodeEmission'); h.inputs[1].default_value = 0
    l.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); l.new(b.outputs[0], mx.inputs[1]); l.new(h.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], n['Material Output'].inputs[0])
def aparato():
    v, c, n = malla_cuerpo(float(os.environ.get('PASO', 2))); crea('cuerpo', v, c, Z(CROMO, 'cromo'), n)
    if IDS or LUZ:
        for x, y, r in SATELITES: bola(x, y, 0, r, Z(CROMO, 'satelite'))           # en las demás capas se montan aparte, con su propio mundo
    (cx, cy), R = LENTE['c'], LENTE['r']; k = CANCIONES
    # lente
    fl = lambda x, y: np.hypot(x - cx, y - cy) - R; caja = ((cx - R - 30, cx + R + 30), (cy - R - 30, cy + R + 30))
    cuenco('f_lente', lambda x, y: fl(x, y) - 8, caja, -14, 74, R * .8, Z(CUENCO, 'lente'), fondo_luz(fl, R), 3, vuelo=16); junta(lambda x, y: fl(x, y) - 5.2, caja, -34, 5.4, 'j_lente')
    # canciones
    fc = lambda x, y: super2(x, y, k['c'], k['a'], k['b'], k['n']); (kx, ky), ka, kb = k['c'], k['a'], k['b']; caja = ((kx - ka - 30, kx + ka + 30), (ky - kb - 30, ky + kb + 30))
    cuenco('f_canciones', lambda x, y: fc(x, y) - 8, caja, -12, 66, ka * .8, Z(CUENCO, 'canciones'), fondo_luz(fc, ka), 3, vuelo=16); junta(lambda x, y: fc(x, y) - 5.2, caja, -30, 5.4, 'j_canciones')
    # ampollas, sueltas, formato
    for i, (x0, x1, ay) in enumerate(AMPOLLAS):
        caja = ((x0 - 20, x1 + 30), (ay - 66, ay + 66)); f = lambda x, y: amp2(x, y, x0, x1, ay)
        cuenco('f_amp', lambda x, y: f(x, y) + 2, caja, -6, 46, 50, Z(CUENCO, f'ampolla{i}'), fondo_luz(lambda x, y: f(x, y) + 6, 47, ancho=.085, eje=(ay, (x0 + x1) / 2, -1, 47)), eje=(ay, (x0 + x1) / 2, -1, 49)); junta(lambda x, y: f(x, y) + 3.6, caja, -20, 2.5, 'j_amp')
    for i, (x0, x1, ay) in enumerate(SUELTAS):
        caja = ((x0 - 20, x1 + 20), (ay - 60, ay + 60)); f = lambda x, y: suelta2(x, y, x0, x1, ay)
        cuenco('f_sue', lambda x, y: f(x, y) + 1.5, caja, -6, 38, 41, Z(CUENCO, f'suelta{i}'), fondo_luz(lambda x, y: f(x, y) + 5, 38, ancho=.10, eje=(ay, (x0 + x1) / 2 - 40, 1, 38)), eje=(ay, (x0 + x1) / 2 - 40, 1, 40)); junta(lambda x, y: f(x, y) + 2.9, caja, -18, 2.2, 'j_sue')
    fo = lambda x, y: tubo(x, y, 0 * x, FORMATO['r'], 0, 24); caja = ((1430, 1940), (180, 400))
    cuenco('f_formato', lambda x, y: fo(x, y) + 2, caja, -10, 40, 40, Z(CUENCO, 'formato'), fondo_luz(lambda x, y: fo(x, y) + 6, 36, ancho=.10)); junta(lambda x, y: fo(x, y) + 3.6, caja, -26, 2.6, 'j_formato')
    # carril: canal vacío
    caja = ((2070, 2200), (570, 1010)); cuenco('f_carril', lambda x, y: carril2(x, y) - 2.5, caja, -48, 28, 22, Z(CUENCO, 'carril'), fondo_luz(carril2, 20, ancho=.12)); junta(lambda x, y: carril2(x, y) - 1.6, caja, -52, 2.2, 'j_carril')
    # teclas y píldora
    tec = [(n, lambda x, y, q=q: tecla2(x, y, *q), LENTE['c'][0] + R_TECLA * math.cos(math.radians(q[0])), LENTE['c'][1] + R_TECLA * math.sin(math.radians(q[0])), q[1] / 2 + 34) for n, q in TECLAS.items()]
    fx, fy, fw, fh = FALLOS; tec.append(('pildora', lambda x, y: pildora2(x, y, *FALLOS), fx, fy, fw / 2 + 8))
    for n, f2, X, Y, q in tec:
        caja = ((X - q, X + q), (max(Y - q, 900) if n != 'pildora' else fy - 46, Y + q if n != 'pildora' else fy + 46), (-80, -10))
        def luz(x, y, f2=f2):
            """luz interior: se acumula abajo y en el borde queda una veta más honda"""
            g = np.clip((f2(x, y + 3) - f2(x, y - 3)) / 6, -1, 1); t = np.clip(-f2(x, y) / 38, 0, 1); v = g * (1 - t)            # v: -1 arriba, 1 abajo
            foco = np.exp(-((v - .50) / .30) ** 2); velo = paso_s(-1.0, .75, v); canto = (1 - t) ** 4
            if ENC: c = np.array((.26, .74, .0)) * (.62 + .75 * velo)[:, None] + np.array((.80, .86, .12)) * (1.15 * foco)[:, None]
            else: c = np.array((.10, .24, .26)) * (.25 + .9 * velo)[:, None] + np.array((.50, .70, .70)) * (.74 * foco)[:, None]
            if PULSADO: c = c * (.62 * paso_s(-1.0, .25, v) + .12)[:, None]; canto = (1 - t) ** 2.2           # el collar le da sombra desde arriba
            return c * (1 - .85 * canto)[:, None]
        maciza = n != 'pildora'; o = sdf('t_' + n, tecla3d(f2, Y, cae=.17) if maciza else tecla3d(f2, Y), caja, Z(METAL if maciza else OPAL, 't_' + n), 2, None if maciza else luz, 'm' if maciza else 'c'); o.location.y = HUNDE / U; junta(lambda x, y, f2=f2: f2(x, y) - 3.3, ((X - q - 8, X + q + 8), (Y - q - 8, Y + q + 8)), -34, 3.6, 'j_tecla') if n == 'pildora' or IDS or not ENC else varilla(np.c_[np.array(contorno(lambda x, y, f2=f2: f2(x, y) - 3.3, ((X - q - 8, X + q + 8), (Y - q - 8, Y + q + 8)), .04)), np.full(len(contorno(lambda x, y, f2=f2: f2(x, y) - 3.3, ((X - q - 8, X + q + 8), (Y - q - 8, Y + q + 8)), .04)), -52)], 3.6, RANURA, True)
    # volumen: casquillo de cromo con su recipiente
    (dx, dy), dr = DETENER['c'], DETENER['r']; fv = lambda x, y: np.hypot(x - dx, y - dy) - dr; caja = ((dx - 112, dx + 112), (dy - 112, dy + 112)); antes = set(bpy.data.objects)
    a = np.linspace(0, 2 * np.pi, 360, endpoint=False); b = np.linspace(0, 2 * np.pi, 48, endpoint=False); A, B = np.meshgrid(a, b, indexing='ij'); rr = dr - 4 + 5.5 * np.cos(B)
    v = np.stack([dx + rr * np.cos(A), dy + rr * np.sin(A), -36 + 40 * np.sin(B)], -1).reshape(-1, 3); I, J = np.meshgrid(np.arange(360), np.arange(48), indexing='ij'); k2 = lambda i, j: ((i % 360) * 48 + j % 48).ravel()
    crea('casquillo', v, np.stack([k2(I, J), k2(I, J + 1), k2(I + 1, J + 1), k2(I + 1, J)], 1), Z(CROMO, 'casquillo'))
    cuenco('f_volumen', lambda x, y: fv(x, y) + 6, caja, -44, 40, 84, Z(CUENCO, 'volumen'), fondo_luz(lambda x, y: fv(x, y) + 11, 89, ancho=.06)); junta(lambda x, y: fv(x, y) + 9, caja, -58, 2.4, 'j_volumen')
    for o in set(bpy.data.objects) - antes: o.location.y += HUNDE / U
    junta(lambda x, y: fv(x, y) - 5.0, ((dx - 125, dx + 125), (dy - 125, dy + 125)), -40, 4.0, 'j_volumen2')
    # boca: líquido con ondas
    t = math.radians(BOCA['incl']); th = np.linspace(0, 2 * np.pi, 360, endpoint=False); RR, T = np.meshgrid(np.linspace(0, 1, 260), th, indexing='ij')
    uu, vv = (BOCA['a'] + 7) * RR * np.cos(T), (BOCA['b'] / math.sin(t) + 7) * RR * np.sin(T); rho = np.hypot(uu, vv - 20)
    ww = -8 + 2.6 * np.cos(rho / 12) * np.exp(-rho / 100) + 6 * np.exp(-(1 - RR) * 26)
    v = np.stack([BOCA['c'][0] + uu, BOCA['c'][1] - (vv * math.sin(t) + ww * math.cos(t)), -30 + vv * math.cos(t) - ww * math.sin(t)], -1).reshape(-1, 3)
    I, J = np.meshgrid(np.arange(259), np.arange(360), indexing='ij'); k3 = lambda i, j: (i * 360 + j % 360).ravel()
    def luz_boca(x, y):
        r = np.hypot((x - BOCA['c'][0]) / 257, (y - BOCA['c'][1]) / 79); c = np.stack([np.interp(r, (0, .5, .82, 1), q) for q in ((.62, .47, .24, .05), (.96, .88, .62, .24), (.06, .02, .005, .0))], 1); c = c * (.80 + .28 * paso_s(-60, 62, y - BOCA['c'][1]))[:, None]; return c * np.array((.95, 1.32, .8) if ENC else (.95, .95, .95))
    crea('liquido_boca', v, np.stack([k3(I, J), k3(I, J + 1), k3(I + 1, J + 1), k3(I + 1, J)], 1), Z(LIMA, 'boca'), luz=luz_boca)
    if LUZ:   # la lente y la boca como lámparas (en 'derrame', la boca y las teclas); la cámara las ve negras
        LIMA.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 1.6
        if MODO == 'luz':
            L = mat('lampara', (0, 0, 0), emision=(.50, .92, .03), fuerza=1.5); cuenco('lampara', lambda x, y: fl(x, y) + 1, ((cx - R - 9, cx + R + 9), (cy - R - 9, cy + R + 9)), -30, -92, R, L, None, 4); invisible(L)
            L2 = mat('lampara2', (0, 0, 0), emision=(.50, .92, .03), fuerza=2.2); o = bola(cx, cy + 40, -330, 230, L2); o.visible_camera = False
        invisible(LIMA); invisible(OPAL)

def pieza():
    """piezas sueltas, cada una en su caja (mismo tamaño que en el aparato)"""
    n, on = PIEZA.replace('_on', ''), PIEZA.endswith('_on'); k = CAJAS[n]; s.render.resolution_x, s.render.resolution_y = k['tam']; s.render.resolution_percentage = 100
    w, h = k['tam']; ax, ay = k['ancla']; s.camera.data.ortho_scale = max(w, h) / U; s.camera.location = ((w / 2 - ax) / U, -30, (ay - h / 2) / U); X0, Y0 = 1200, 750      # la pieza se construye centrada en el lienzo
    if n in ('bola', 'sat0', 'sat1'): bola(X0, Y0, 0, dict(bola=31, sat0=20, sat1=9)[n], CROMO)
    if n == 'cuenta':
        def luz(x, y): v = (y - Y0) / 17; r = np.hypot(x - X0, y - Y0) / 17; return np.array((.62, .035, .018)) * (.30 + .75 * paso_s(-.8, .8, v))[:, None] + np.array((1.0, .34, .16)) * (.85 * np.exp(-((v - .55) / .28) ** 2) * (1 - paso_s(.6, 1, r)))[:, None]
        m = con_luz(mat('coral', (.35, .02, .01), rugosidad=.12, barniz=1, barniz_rug=.02)); m.node_tree.nodes['Principled BSDF'].inputs['Coat IOR'].default_value = 1.9
        me = bola(X0, Y0, 0, 17, m).data; co = np.empty(len(me.vertices) * 3, F); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3) * U; c = np.ones((len(co), 4), F); c[:, :3] = luz(X0 + co[:, 0], Y0 - co[:, 2])
        me.attributes.new('luz', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', c.ravel())
    if n == 'gotita':
        g = lambda x, y, p: smin(np.sqrt((x - X0) ** 2 + (y - Y0) ** 2 + p * p) - 28, capsula(x, y, p, (X0, Y0 - 16, 0), (X0, Y0 - 66, 0), 20, 1.6), 26)
        def luz(x, y): v = (y - Y0) / 28; r = np.hypot(x - X0, np.maximum(y - Y0, 0)) / np.interp(y - Y0, (-66, -16, 0, 28), (2, 20, 28, 28)); return np.array((.36, .72, .01)) * (.35 + .65 * paso_s(-1.6, .6, v))[:, None] + np.array((.70, .80, .20)) * (.95 * np.exp(-((v - .42) / .34) ** 2) * (1 - paso_s(.45, .95, r)))[:, None] - np.array((.20, .30, .0)) * paso_s(.7, 1, r)[:, None] * .8
        m = con_luz(mat('gotita', (.05, .10, .0), rugosidad=.03, barniz=1, barniz_rug=.01)); m.node_tree.nodes['Principled BSDF'].inputs['Coat IOR'].default_value = 1.8
        sdf('p_gotita', g, ((X0 - 31, X0 + 31), (Y0 - 70, Y0 + 31), (-31, 31)), m, 1.0, luz)
    if n in ('cerrar', 'minimizar'):
        R = (CERRAR if n == 'cerrar' else MINIMIZAR)[2]; q = R * .36; tr = [((-q, -q), (q, q)), ((-q, q), (q, -q))] if n == 'cerrar' else [((-q * 1.25, 0), (q * 1.25, 0))]; g = R * .115
        def signo(x, y, p, m, pz):
            d = None
            for a, b in tr: e = capsula(x, y, p, (X0 + a[0], Y0 + a[1], pz), (X0 + b[0], Y0 + b[1], pz), g + m, g + m); d = e if d is None else smin(d, e, 3)
            return d
        cara = lambda x, y, p: elipn(x, y, p - .20 * (y - Y0), (X0, Y0, 0), (R, R, R * .74), 2.35)          # gota algo aplastada, con la cara vencida hacia el cielo
        z = -R * .74
        gota = lambda x, y, p: smax(cara(x, y, p), -signo(x, y, 0 * p, 2.0, 0), 5)
        cj = ((X0 - R - 1, X0 + R + 1), (Y0 - R - 1, Y0 + R + 1), (-R - 4, R + 4)); sdf('p_' + n, gota, cj, CROMO, 1.0)
        L = mat('signo_on', (.05, .10, 0), emision=(.62, .95, .04), fuerza=1.5, rugosidad=.1, barniz=1, barniz_rug=.02) if on else mat('signo', (.0, .012, .018), rugosidad=.18, barniz=1, barniz_rug=.02)
        cresta = lambda x, y, p: signo(x, y, p - .20 * (y - Y0), 0, z + 1.5)
        sdf('p_s' + n, cresta, ((X0 - R * .6, X0 + R * .6), (Y0 - R * .6, Y0 + R * .6), (z - 16, 8)), L, 1.0)
        f = mat('hueco', (0, 0, 0), emision=(.30, .60, .0) if on else (0, 0, 0), fuerza=.5, rugosidad=.6); bola(X0, Y0, 6, R * .62, f)
CAJAS = dict(sat0=dict(tam=(48, 48), ancla=(24, 24)), sat1=dict(tam=(24, 24), ancla=(12, 12)), bola=dict(tam=(80, 80), ancla=(40, 38)), cuenta=dict(tam=(48, 48), ancla=(24, 23)), gotita=dict(tam=(72, 112), ancla=(36, 76)), cerrar=dict(tam=(84, 84), ancla=(42, 42)), minimizar=dict(tam=(76, 76), ancla=(38, 38)))
if not PIEZA: aparato()
else: pieza()
if IDS: import json; json.dump(NIDS, open(f'{CACHE}/ids.json', 'w'))
render(f'{CACHE}/{MODO}.exr')
