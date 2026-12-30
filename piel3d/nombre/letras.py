"""Letras propias de Gotelé: trazos de grosor variable, con el peso abajo como un líquido. Unidades: altura de la x = 1, y hacia arriba."""
import math, numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt, spline_filter, map_coordinates, gaussian_filter
F = np.float32
def arco(cx, cy, rx, ry, a, b, n=60): t = np.radians(np.linspace(a, b, n)); return np.c_[cx + rx * np.cos(t), cy + ry * np.sin(t)]
def curva(*p, n=18):
    """Catmull-Rom por los puntos"""
    p = np.array(p, float); q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); o = []
    for i in range(1, len(q) - 2):
        t = np.linspace(0, 1, n, endpoint=False)[:, None]; a, b, c, d = q[i - 1:i + 3]
        o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack(o + [p[-1:]])
def peso(p, r=.138, k=.042, alto=1.0, ini=1, fin=1):
    """más grueso abajo; ini y fin afinan las puntas"""
    y = np.clip(p[:, 1] / alto, 0, 1); t = np.linspace(0, 1, len(p)); w = r + k * (1 - 2 * y)
    return np.c_[p, w * (1 - (1 - ini) * np.clip(1 - t / .3, 0, 1) ** 2) * (1 - (1 - fin) * np.clip(1 - (1 - t) / .3, 0, 1) ** 2)]
E_ = lambda: [peso(np.vstack([curva((.16, .47), (.5, .50), (.86, .56)), arco(.5, .5, .40, .42, 12, 318)[1:]]), ini=.8, fin=.62)]
LETRAS = {
    'G': (1.42, [peso(np.vstack([arco(.74, .74, .60, .68, 48, 338, 90), curva((1.31, .52), (1.32, .66), (1.22, .72), (.86, .70))[1:]]), .150, .048, 1.42, ini=.62, fin=.8)]),
    'o': (1.0, [peso(arco(.5, .5, .40, .42, 0, 360, 80))]),
    't': (.72, [peso(curva((.30, 1.38), (.29, .9), (.30, .36), (.42, .09), (.68, .12)), .138, .038, 1.4, ini=.75, fin=.6), peso(curva((-.02, .90), (.3, .94), (.64, .97)), .118, 0, ini=.7, fin=.7)]),
    'e': (1.0, E_()), 'é': (1.0, E_()),
    'l': (.50, [peso(curva((.22, 1.52), (.20, 1.0), (.21, .36), (.30, .10), (.48, .10)), .138, .038, 1.5, ini=.75, fin=.6)]),
}
TILDE = np.c_[curva((.42, 1.20), (.58, 1.36), (.78, 1.58)), np.linspace(.145, .03, 37)]
JUNTO = .0        # separación entre letras
def ancho(t): return sum(LETRAS[c][0] + JUNTO for c in t) - JUNTO
def coloca(texto, em, sitio, tilde=True):
    """sitio(s) -> (x, y, ángulo en grados sentido horario) a s px del principio. Devuelve los trazos en px: [(k,3)]"""
    s = 0; o = []; til = []
    for c in texto:
        w = LETRAS[c][0]; x0, y0, a = sitio(s + w * em / 2); a = math.radians(a); ca, sa = math.cos(a), math.sin(a)
        def px(q): u, v = (q[:, 0] - w / 2) * em, -q[:, 1] * em; return np.c_[x0 + u * ca - v * sa, y0 + u * sa + v * ca, q[:, 2] * em]
        o += [px(q) for q in LETRAS[c][1]]
        if c == 'é': til.append(px(TILDE))
        s += (w + JUNTO) * em
    return (o + til) if tilde else (o, til)
class Trazo:
    """distancia 2D al eje de un trazo y su radio, en una rejilla de 1 px interpolada con splines"""
    def __init__(s, q, m=46):
        s.o = np.floor(q[:, :2].min(0) - q[:, 2].max() - m); hi = np.ceil(q[:, :2].max(0) + q[:, 2].max() + m); n = (hi - s.o).astype(int) + 1; s.n = n
        X, Y = np.meshgrid(np.arange(n[0]) + s.o[0], np.arange(n[1]) + s.o[1], indexing='ij'); B = np.full(X.shape, 1e9); D = B.copy(); R = B * 0
        for a, b in zip(q[:-1], q[1:]):
            d = b - a; L = d[0] ** 2 + d[1] ** 2 + 1e-9; t = np.clip(((X - a[0]) * d[0] + (Y - a[1]) * d[1]) / L, 0, 1); e = np.hypot(X - a[0] - t * d[0], Y - a[1] - t * d[1]); r = a[2] + t * d[2]
            k = e - r < B; B[k] = (e - r)[k]; D[k] = e[k]; R[k] = r[k]
        s.b = spline_filter(gaussian_filter(B, .8), 3, output=F); s.r = spline_filter(gaussian_filter(R, 2.5), 3, output=F)
    def __call__(s, x, y):
        if x.ndim == 3 and np.ndim(y) == 3 and y.shape[2] == 1: x = x[:, :, :1]      # solo depende de x, y
        x, y = np.broadcast_arrays(x, y)
        c = np.stack([np.clip(x.ravel() - s.o[0], 0, s.n[0] - 1), np.clip(y.ravel() - s.o[1], 0, s.n[1] - 1)]); f = np.hypot(x.ravel() - s.o[0] - c[0], y.ravel() - s.o[1] - c[1])
        g = lambda m: map_coordinates(m, c, order=3, prefilter=False, mode='nearest', output=F).reshape(x.shape); return g(s.b) + f.reshape(x.shape).astype(F), g(s.r)
class Rotulo:
    """texto de fuente como distancia 2D con signo; cada letra se coloca con sitio(s)"""
    def __init__(s, texto, fuente, cuerpo, sitio, aire=0, m=30):
        k = 4; f = ImageFont.truetype(fuente, int(cuerpo * k)); pos = 0; im = Image.new('L', (2400 * k // 2, 1500 * k // 2), 0); K = k // 2; g = []
        for c in texto:
            w = f.getlength(c) / k; x, y, a = sitio(pos + w / 2)
            if c != ' ':
                T = Image.new('L', (int(cuerpo * k * 2),) * 2, 0); ImageDraw.Draw(T).text((T.width / 2, T.height / 2), c, 255, font=f, anchor='ms'); T = T.rotate(-a, Image.BICUBIC).resize((T.width * K // k,) * 2, Image.LANCZOS)
                P = Image.new('L', im.size, 0); P.paste(T, (round(x * K - T.width / 2), round(y * K - T.height / 2))); im = Image.fromarray(np.maximum(np.asarray(im), np.asarray(P)))
            pos += w + aire
        s.largo = pos - aire; a = np.asarray(im, float) / 255; i, j = np.nonzero(a > .5); s.o = np.array([max(j.min() / K - m, 0), max(i.min() / K - m, 0)]).round(); hi = np.array([j.max() / K + m, i.max() / K + m]).round()
        a = a[int(s.o[1] * K):int(hi[1] * K), int(s.o[0] * K):int(hi[0] * K)]; d = (distance_transform_edt(a < .5) - distance_transform_edt(a >= .5)) / K; s.d = spline_filter(gaussian_filter(d, 1.1), 3, output=F).T; s.K = K; s.caja = ((s.o[0], hi[0]), (s.o[1], hi[1]))
    def __call__(s, x, y):
        if x.ndim == 3 and np.ndim(y) == 3 and y.shape[2] == 1: x = x[:, :, :1]      # solo depende de x, y
        x, y = np.broadcast_arrays(x, y)
        c = np.stack([np.clip((x.ravel() - s.o[0]) * s.K - .5, 0, s.d.shape[0] - 1), np.clip((y.ravel() - s.o[1]) * s.K - .5, 0, s.d.shape[1] - 1)]); return map_coordinates(s.d, c, order=3, prefilter=False, mode='nearest', output=F).reshape(x.shape)
