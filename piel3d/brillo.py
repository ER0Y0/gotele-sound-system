"""brillo.webp: reflejos y canto de los cristales, calculados por píxel a partir de la normal de cada cúpula (sin ruido y a doble tamaño).
Color sin premultiplicar, alfa = intensidad. No depende del fondo."""
import numpy as np, os
from PIL import Image
from scipy.ndimage import gaussian_filter as gf, gaussian_filter1d
from forma import *
S = 2                                   # sobremuestreo
def ps(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
LUZ, AGUA, HONDO = np.array((.97, 1, 1)), np.array((.55, .93, .97)), np.array((.0, .085, .13))
class Capa:
    def __init__(s): s.c = np.zeros((1500 * S, 2400 * S, 3), F); s.a = np.zeros((1500 * S, 2400 * S), F)      # premultiplicado
    def pon(s, caja, col, a):
        """a: alfa; col: color; encima de lo que haya en la caja"""
        c = s.c[caja]; c *= (1 - a)[..., None]; c += np.asarray(col, F) * a[..., None]; s.a[caja] = a + s.a[caja] * (1 - a)
def cristal(K, f2, caja, R, fondo, tubo=False, cuello=None, fuerza=1.0, sombra=12):
    (x0, x1), (y0, y1) = [(int(a), int(b)) for a, b in caja]; sl = (slice(y0 * S, y1 * S), slice(x0 * S, x1 * S))
    x = (np.arange(x0 * S, x1 * S) + .5) / S; y = (np.arange(y0 * S, y1 * S) + .5) / S; X, Y = np.meshgrid(x.astype(F), y.astype(F)); d = f2(X, Y).astype(F)
    gy, gx = np.gradient(d, 1 / S); q = np.hypot(gx, gy) + 1e-6; gx, gy = gx / q, gy / q; Q = R
    if cuello:
        ay, xc, sg = cuello; h = np.maximum(np.max([-f2(x.astype(F), ay + k + 0 * x.astype(F)) for k in (-15, -10, -6, -2, 0, 2)], 0), 5); h = np.where((x - xc) * sg > 0, np.minimum(h, R), R); Q = gaussian_filter1d(h, 13 * S)[None, :]
    r = 1 - np.clip(-d / Q, 0, 1); r = np.minimum(r, .9995)                                   # 0 en el eje, 1 en el borde
    m = fondo * r / np.sqrt(1 - r * r); n = 1 / np.sqrt(1 + m * m); u, w = gx * m * n, -gy * m * n        # normal: u derecha, w arriba
    dentro = ps(.6, -.6, d); H = np.hypot(u, w); lado = X * 0 + (X - (x0 + x1) / 2) / ((x1 - x0) / 2)
    # canto: el cristal oscurece hacia el borde, y el labio de cromo le da sombra desde arriba
    e = np.maximum(-d, 0); oscuro = .66 * np.exp(-e / (.022 * Q + 1.2)) + .26 * np.exp(-e / (.11 * Q + 2)); som = .40 * ps(-sombra * 1.6, sombra * .3, f2(X, Y - sombra)) * ps(-.2, .5, -gy) * ps(.45, 1, Q / R)
    K.pon(sl, HONDO, np.clip(oscuro + som, 0, .86) * dentro)
    def suma(col, a): K.pon(sl, col, np.clip(a * fuerza, 0, .96) * dentro)
    # luz que sale por abajo, como en una gota de agua
    suma(AGUA, .26 * ps(.45, .93, -w) * (1 - ps(.93, .995, -w)) * (1 - ps(.35, .85, np.abs(u))))
    arco = lambda a, b, s=.012: ps(a - s, a + s, H) * (1 - ps(b - s, b + s, H))
    if tubo:
        cola = .60 + .40 * np.cos(np.clip(lado * 1.25 + .35, -1.5, 1.5))
        suma(LUZ, .88 * ps(.60, .63, w) * (1 - ps(.865, .895, w)) * (.30 + .70 * ps(.60, .86, w)) * cola * (1 - ps(.30, .62, np.abs(u))))      # tubo de luz largo, filo nítido abajo
        suma(LUZ, .30 * ps(-.60, -.57, w) * (1 - ps(-.545, -.515, w)) * cola * (1 - ps(.30, .6, np.abs(u))))                                   # su eco fino
        suma(LUZ, .60 * arco(.74, .83) * ps(.45, .75, u) * (1 - ps(.30, .62, np.abs(w))))                                                       # destello en la punta redonda
    else:
        xn, yn = (X - (x0 + x1) / 2) / ((x1 - x0) / 2 - 6), ((y0 + y1) / 2 - Y) / ((y1 - y0) / 2 - 6)
        o = np.sqrt((xn / .74) ** 2 + ((yn - .50) / .43) ** 2); suma(LUZ, .46 * (1 - ps(.985, 1.0, o)) * ps(.10, .93, yn) ** 1.7)             # orbe aero: filo arriba, se apaga hacia el centro
        k = w + .10 * u; v = ps(-.66, -.64, u) * (1 - ps(-.20, -.18, u)) * ps(.50, .52, k) * (1 - ps(.785, .80, H)); suma(LUZ, .62 * v * (.25 + .75 * ps(.50, .78, k)))      # ventana curva
        suma(LUZ, .58 * arco(.815, .85, .008) * ps(.02, .30, u) * ps(.0, .35, w) * (1 - .5 * ps(.2, .8, u)))                                    # ceja fina arriba a la derecha
        suma(LUZ, .42 * arco(.75, .84) * ps(.10, .60, u) * ps(.10, .50, -w)); suma(LUZ, .30 * arco(.865, .885, .007) * ps(.10, .60, u) * ps(.05, .45, -w))   # contra abajo a la derecha, con su eco
    # filo de fresnel, muy fino
    f = ps(.93, .999, H) ** 2; suma(AGUA, .62 * f * (.30 + .70 * np.clip(.5 + .7 * (w - u * .5), 0, 1))); suma(AGUA, .45 * f * ps(0, .9, -w))

def capa():
    K = Capa(); (cx, cy), R = LENTE['c'], LENTE['r']; k = CANCIONES
    cristal(K, lambda x, y: np.hypot(x - cx, y - cy) - R - 1, ((cx - R - 6, cx + R + 6), (cy - R - 6, cy + R + 6)), R, .72, sombra=20)
    cristal(K, lambda x, y: super2(x, y, k['c'], k['a'] + 1, k['b'] + 1, k['n']), ((k['c'][0] - k['a'] - 6, k['c'][0] + k['a'] + 6), (k['c'][1] - k['b'] - 6, k['c'][1] + k['b'] + 6)), k['a'], .66, sombra=18)
    for x0, x1, ay in AMPOLLAS: cristal(K, lambda x, y: amp2(x, y, x0, x1, ay) + AMP_UTIL - 1, ((x0 - 6, x1 + 16), (ay - 60, ay + 60)), 48, 1.0, True, (ay, (x0 + x1) / 2, -1), sombra=9)
    for x0, x1, ay in SUELTAS: cristal(K, lambda x, y: suelta2(x, y, x0, x1, ay) + SUE_UTIL - 1, ((x0 - 6, x1 + 8), (ay - 52, ay + 52)), 39, 1.0, True, (ay, (x0 + x1) / 2 - 40, 1), .92, sombra=8)
    cristal(K, lambda x, y: tubo(x, y, 0 * x, FORMATO['r'], 0, 24) + FOR_UTIL - 1, ((1440, 1932), (196, 384)), 37, 1.0, True, sombra=8)
    (dx, dy), dr = DETENER['c'], DETENER['r'] - VOL_UTIL; cristal(K, lambda x, y: np.hypot(x - dx, y - dy) - dr - 1, ((dx - dr - 6, dx + dr + 6), (dy - dr - 6, dy + dr + 6)), dr, .85, sombra=12)
    red = lambda a: a.reshape(1500, S, 2400, S, -1).mean((1, 3)); c, a = red(K.c), red(K.a)
    return np.concatenate([c / np.maximum(a, 1e-4), a], -1)
if __name__ == '__main__':
    B = os.environ.get('CACHE', os.path.dirname(os.path.abspath(__file__)) + '/cache'); r = capa(); np.save(B + '/brillo.npy', r.astype(np.float16)); print(r.shape, r[..., 3].max())
