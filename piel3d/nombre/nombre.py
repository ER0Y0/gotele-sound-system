"""El nombre integrado en el aparato. D=1..5  CACHE  ESCALA  MUESTRAS  -> $CACHE/n<D>.exr   (1, 3 y 4 con el aparato entero; 2 y 5 sueltos)"""
import os, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [AQUI, os.path.dirname(AQUI)]
D = int(os.environ['D']); SOLO = D in (2, 5)
import mallas, forma
from letras import *
K6, KO = AQUI + '/k2d-600.ttf', AQUI + '/kodchasan-600.ttf'
smin, smax, FF = forma.smin, forma.smax, forma.F
def trazos3d(tr, x, y, p, p0, achat, k):
    d = None
    for t in tr:
        b, r = t(x, y); e = np.maximum(b + r, 0); q = (p - p0) * FF(achat); f = np.sqrt(e * e + q * q) - r; d = f if d is None else smin(d, f, k)
    return d
def recta(x0, y0, a=0): c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); return lambda s_: (x0 + s_ * c, y0 + s_ * s, a)
def elipse(cx, cy, a, b, t0, sg=1):
    """recorre una elipse desde t0 (grados, 0 = izquierda, 90 = arriba)"""
    t = np.radians(np.linspace(t0, t0 + sg * 170, 6000)); x, y = cx - a * np.cos(t), cy - b * np.sin(t); L = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]; an = np.degrees(np.arctan2(np.gradient(y), np.gradient(x)))
    return lambda s: (float(np.interp(s, L, x)), float(np.interp(s, L, y)), float(np.interp(s, L, an)))
def caja_tr(tr, m=4): lo = np.min([q[:, :2].min(0) - q[:, 2].max() for q in tr], 0) - m; hi = np.max([q[:, :2].max(0) + q[:, 2].max() for q in tr], 0) + m; return (lo[0], hi[0]), (lo[1], hi[1])
import hashlib; HU = 'n' + hashlib.md5((open(__file__).read() + open(AQUI + '/letras.py').read()).encode()).hexdigest()[:6]
CX, CY = forma.LENTE['c']; extra = None; extras = lambda: None
def brilla(nombre, centro, borde, f=1.0):
    """tubo encendido: más claro en el eje que en el canto"""
    m = mat(nombre, (.03, .05, .02), emision=centro, fuerza=f, rugosidad=.08, barniz=1, barniz_rug=.02); n, l = m.node_tree.nodes, m.node_tree.links; w = n.new('ShaderNodeLayerWeight'); w.inputs[0].default_value = .35; x = n.new('ShaderNodeMix'); x.data_type = 'RGBA'
    x.inputs[6].default_value = (*centro, 1); x.inputs[7].default_value = (*borde, 1); l.new(w.outputs['Facing'], x.inputs[0]); l.new(x.outputs[2], n['Principled BSDF'].inputs['Emission Color']); return m
LIMAS, HIELOS = ((.62, 1.02, .05), (.16, .42, .0)), ((.80, 1.02, 1.0), (.20, .55, .60))
if D == 1:      # colada: las letras brotan del arco
    A = forma.ALA; q = coloca('Gotelé', 100, elipse(*A['c'], A['a'] + 26, A['b'] + 26, 26)); tr = [Trazo(t) for t in q]
    rot = Rotulo('Sound System', KO, 30, recta(583, 414), 1)
    def extra(d, x, y, p):
        d = smin(d, trazos3d(tr, x, y, p, -4, .80, 16), 30)
        return d
    def extras(): sdf(HU + 'sub', lambda x, y, p: cabujon(rot(x, y), p, -6, 9, 5), (*rot.caja, (-20, 8)), brilla('sub', *LIMAS), 1.0)
if D == 4:      # placa: cápsula curva colgada de la barbilla
    R0, H, LA = 602, 92, 670; f2 = lambda x, y: forma.tecla2(x, y, 90, LA, H, R0); em = 37; an_w = ancho('Gotelé') * em
    base = lambda r: (lambda s: (lambda t: (CX - r * math.cos(t), CY + r * math.sin(t), math.degrees(math.pi / 2 - t)))(math.pi / 2 + (s - TOT / 2) / r * 1 if False else math.pi / 2 - 0 + (s - TOT / 2) / r))
    SUB = 330; TOT = an_w + 34 + SUB; b = base(R0 + 22); q = coloca('Gotelé', em, b); tr = [Trazo(t, 12) for t in q]
    b2 = base(R0 + 15); rot = Rotulo('Sound System', KO, 43, lambda s: b2(an_w + 34 + s), 1.5); print('largo sub', rot.largo)
    def extra(d, x, y, p):
        t = f2(x, y); e = np.maximum(t + 46, 0); m = np.sqrt(e * e + (p - 14) ** 2 * FF(.8)) - 60; d = smin(d, m, 60)
        d = smax(d, -np.maximum(t - 3, p - 44), 6); return smin(d, forma.dona(t, p, -3, 7, 50, 0), 24)
    def extras():
        def luz_placa(x, y): t = np.clip(-f2(x, y) / 44, 0, 1); return np.stack([np.interp(t, (0, .25, 1), k) for k in ((.10, .30, .60), (.34, .68, .97), (.0, .01, .04))], 1) * (.86 + .22 * paso_s(-20, 40, np.hypot(x - CX, y - CY) - R0))[:, None]
        T = espec(mat('tinta', (.004, .016, .012), rugosidad=.16, barniz=1, barniz_rug=.03), .4)
        cj = ((CX - 400, CX + 400), (CY + 440, CY + 670)); cuenco('f_placa', lambda x, y: f2(x, y) + 2, cj, -12, 34, 42, LIMA, luz_placa); junta(lambda x, y: f2(x, y) + 3.6, cj, -28, 2.6, 'j_placa')
        sdf(HU + 'placa_n', lambda x, y, p: trazos3d(tr, x, y, p, -30, .8, 5), (*caja_tr(q), (-46, -14)), T, 1.0); sdf(HU + 'placa_s', lambda x, y, p: cabujon(rot(x, y), p, -24, 8, 5), (*rot.caja, (-38, -12)), T, 1.0)
if D == 3:      # neón en el hueco del mando
    q = coloca('Gotelé', 51, recta(1452, 424, 1)); q = [np.c_[t[:, :2], t[:, 2] * .60] for t in q]; tr = [Trazo(t, 12) for t in q]; rot = Rotulo('Sound System', KO, 25, recta(1450, 467, 1), .4); print('largo sub', rot.largo)
    def extras():
        N, B = brilla('neon', (.80, 1.15, .22), (.20, .55, .0), 1.15), brilla('neon2', *HIELOS)
        sdf(HU + 'neon', lambda x, y, p: trazos3d(tr, x, y, p, -10, 1, 2), (*caja_tr(q), (-26, 8)), N, 1.0); sdf(HU + 'neon_s', lambda x, y, p: cabujon(rot(x, y), p, -10, 6, 3), (*rot.caja, (-20, 2)), B, 1.0)
        for a, b in (((1590, 316), (1591, 362)), ((1674, 322), (1675, 355)), ((1410, 392), (1462, 390))): varilla([(*a, 4), (*b, 2)], 3.2, CROMO)
if D == 2:      # goteo: gotas de mercurio
    import letras; letras.JUNTO = .10; q, til = coloca('Gotelé', 91, recta(70, 274), tilde=False); rng = np.random.default_rng(7); GO = []
    for t in q:
        L = np.r_[0, np.cumsum(np.hypot(*np.diff(t[:, :2], axis=0).T))]; s = 0; cerrado = np.hypot(*(t[0, :2] - t[-1, :2])) < 2
        while s < L[-1] - (9 if cerrado else 0):
            r = np.interp(s, L, t[:, 2]) * rng.uniform(.82, 1.12); GO.append((np.interp(s, L, t[:, 0]) + rng.normal(0, .8), np.interp(s, L, t[:, 1]) + rng.normal(0, .8), r)); s += r * rng.uniform(1.85, 2.2)
    for _ in range(26): GO.append((rng.uniform(80, 620), rng.uniform(120, 290), rng.uniform(2, 4.5)))
    dist = lambda g: min(np.min(np.hypot(t[:, 0] - g[0], t[:, 1] - g[1]) - t[:, 2]) for t in q + til); GO = [g for g in GO if g[2] > 5 or dist(g) > 5]
    rot = Rotulo('Sound System', KO, 40, recta(78, 340), 1.5); print('largo sub', rot.largo)
    def extras():
        def f(x, y, p):
            d = None
            for a, b, r in GO: e = np.sqrt((x - a) ** 2 + (y - b) ** 2 + (p * FF(1.15)) ** 2) - r; d = e if d is None else smin(d, e, 5)
            return d
        sdf(HU + 'gotas', f, (*caja_tr(q + til), (-24, 24)), CROMO, 1.0); sdf(HU + 'sub', lambda x, y, p: cabujon(rot(x, y), p, 0, 9, 4.5), (*rot.caja, (-14, 14)), brilla('sub', *LIMAS), 1.0)
        L = mat('gotalima', (.05, .10, 0), emision=(.42, .80, .01), fuerza=1.1, rugosidad=.03, barniz=1, barniz_rug=.01); L.node_tree.nodes['Principled BSDF'].inputs['Coat IOR'].default_value = 1.8
        tt = [Trazo(t, 12) for t in til]; sdf(HU + 'til', lambda x, y, p: trazos3d(tt, x, y, p, 0, 1, 2), (*caja_tr(til), (-20, 20)), L, 1.0)
if D == 5:      # flotando en la lente
    em = 108; w = ancho('Gotelé') * em; q = coloca('Gotelé', em, recta(CX - w / 2, 822)); tr = [Trazo(t) for t in q]
    def extras(): sdf(HU + 'flota', lambda x, y, p: trazos3d(tr, x, y, p, 0, .85, 10), (*caja_tr(q), (-34, 34)), CROMO, 1.0)
if D == 6:      # cromado: letras de la fuente TIPO, infladas y fundidas con el mando
    import json; TIPO = os.environ['TIPO']; EN = json.load(open(AQUI + '/encaje.json'))[TIPO]
    def rot(t, f, q, m): r = Rotulo(t, f'{AQUI}/tipos/{f}', q[0], recta(q[1], q[2]), 0, m); r.R = max(4.0, float(-r.d.min()) * .92); return r
    r1, r2 = rot('Gotele', TIPO + '.ttf', EN['gotele'], 40), rot('Sound System', EN['fuente_sub'], EN['sub'], 20)
    def letra(r, x, y, p, frente, fondo, canto, arriba, abajo):
        """letra maciza de canto fino; la cara se comba de arriba abajo para que toda la palabra comparta un solo horizonte"""
        y0, y1 = r.alto; t = np.clip((y - y0) / (y1 - y0), -.3, 1.3); h = y1 - y0
        cara = frente - h * (arriba * t + (abajo - arriba) * t * t / 2) * FF(1); q = np.stack(np.broadcast_arrays(r(x, y) + canto, cara - p + canto, p - fondo + canto))
        return (np.sqrt((np.maximum(q, 0) ** 2).sum(0)) - canto + np.minimum(q.max(0), 0)).astype(FF)
    for r, q in ((r1, EN['gotele']), (r2, EN['sub'])): r.alto = (q[2] - q[0] * .74, q[2])
    def extra(d, x, y, p):
        t = letra(r1, x, y, p, -8, 16, 2.6, .60, -.52); (a0, a1), (b0, b1) = r1.caja; lejos = np.maximum(np.maximum(a0 - x, x - a1), np.maximum(b0 - y, y - b1)); t = np.where(lejos > -2, 60, t).astype(FF)
        for cx, y0, y1 in EN['cuellos']: t = smin(t, forma.capsula(x, y, p, (cx, y0 + 5, 2), (cx, y1 - 14, 6), 5, 8), 9)
        return smin(d, t, 9)
    def extras(): sdf(HU + 'c' + TIPO, lambda x, y, p: letra(r2, x, y, p, -4, 10, 1.3, .56, .10), (*r2.caja, (-20, 16)), Z(CROMO, 'cromo'), .75)
if D == 7:      # solo las teclas, para rehacerlas sin repetir el aparato entero
    extra = lambda d, x, y, p: d
if extra:
    mallas.prepara(); mallas.prepara = lambda *a: None; base_c = mallas.cuerpo; mallas.cuerpo = lambda x, y, p, b: extra(base_c(x, y, p, b), x.astype(FF), y.astype(FF), p.astype(FF)).astype(FF)
    mallas.FUENTE += open(__file__).read().split(f'if D == {D}:')[1].split('\nif ')[0] + open(AQUI + '/letras.py').read(); mallas.FUENTE += os.environ.get('TIPO', '') + (open(AQUI + '/encaje.json').read() if D == 6 else ''); mallas.rejilla = lambda paso=4: forma.rejilla(paso, *((1290, 1910, 180, 660) if D == 6 else (700, 1470, 1010, 1380) if D == 7 else (60, 2300, 60, 1492)))
src = open(os.path.dirname(AQUI) + '/escena.py').read(); a = 'if not PIEZA: aparato()'; assert a in src
src = src.replace(a, 'if not PIEZA:\n    if not SOLO: aparato()\n    extras()').replace("render(f'{CACHE}/{MODO}.exr')", "s.render.use_border = True; s.render.border_min_x, s.render.border_max_x, s.render.border_min_y, s.render.border_max_y = 728 / 2400, 1430 / 2400, 1 - 1352 / 1500, 1 - 1040 / 1500; render(f'{CACHE}/n7_{MODO}.exr')" if D == 7 else "render(f'{CACHE}/n{D}.exr')" if D != 6 else "s.render.use_border = True; s.render.border_min_x, s.render.border_max_x, s.render.border_min_y, s.render.border_max_y = 1320 / 2400, 1880 / 2400, 1 - 630 / 1500, 1 - 210 / 1500; render(f'{CACHE}/n6_{TIPO}_{MODO}.exr')")
if SOLO: src = src.replace("'cromo' if not PIEZA", "'gota' if D == 2 else 'cromo' if not PIEZA")
__file__ = os.path.dirname(AQUI) + '/escena.py'; exec(compile(src, 'escena', 'exec'), globals())
