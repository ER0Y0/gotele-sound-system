"""Pinta los fondos luminosos de cada recipiente (lo que se ve a través del líquido y del cristal)."""
import numpy as np, sys
from PIL import Image
from scipy.ndimage import gaussian_filter as desenfoque
from forma import *
S = 2   # píxeles de textura por píxel de imagen
def paso(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def rampa(x, puntos):
    xs = [q[0] for q in puntos]; return np.stack([np.interp(x, xs, [q[1][i] for q in puntos]) for i in range(3)], -1)
def mez(a, b, t): return a * (1 - t[..., None]) + np.asarray(b) * t[..., None]
def ruido(h, w, esc, sem):
    r = np.random.default_rng(sem); return np.asarray(Image.fromarray(r.random((max(2, int(h / esc)) + 3, max(2, int(w / esc)) + 3)).astype(np.float32)).resize((w, h), 3))
def causticas(h, w, esc, sem):
    a = ruido(h, w, esc, sem) + .5 * ruido(h, w, esc / 2, sem + 1); a = (a - a.min()) / np.ptp(a)
    l = 1 - np.abs(np.sin(a * 9.5)); return np.clip(l, 0, 1) ** 5
def lienzo(cx, cy, a, b):
    w, h = int(2 * a * S), int(2 * b * S); x = (np.arange(w) + .5) / S + cx - a; y = (np.arange(h) + .5) / S + cy - b
    return np.meshgrid(x, y)
def guarda(c, ruta): Image.fromarray((np.clip(c, 0, 1) * 255 + .5).astype('uint8')).save(ruta)
NIVEL = LENTE['c'][1] + LENTE['r'] - .35 * 2 * LENTE['r']

def lente(ruta):
    cx, cy = LENTE['c']; R = LENTE['r'] + 14; X, Y = lienzo(cx, cy, R, R); r = np.hypot(X - cx, Y - cy) / R; h, w = X.shape
    aire = rampa(Y, [(cy - R, (.42, .77, .88)), (cy - 180, (.72, .92, .97)), (cy + 20, (.93, .99, 1)), (NIVEL, (.99, 1, .97))])
    aire = mez(aire, (.10, .50, .66), .85 * paso(.80, 1.02, r) ** 1.3)
    d = Y - NIVEL
    agua = rampa(d, [(0, (.80, .97, .20)), (12, (.60, .92, .22)), (30, (.06, .66, .62)), (54, (.0, .47, .60)), (120, (.0, .35, .54)), (247, (.0, .22, .43))])
    foco = np.exp(-(((X - cx) / 250) ** 2 + ((Y - (cy + R - 6)) / 46) ** 2))
    agua = mez(agua, (.35, .95, .85), .85 * foco)
    agua = agua + (causticas(h, w, 150, 4) * paso(60, 190, d) * .16 * (.35 + paso(.55, .95, r)))[..., None] * np.array((.5, 1, .9))
    agua = mez(agua, (.0, .13, .28), .75 * paso(.90, 1.02, r) * (1 - foco))
    guarda(np.where((d > 0)[..., None], agua, aire), ruta)

def canciones(ruta):
    k = CANCIONES; a, b = k['a'] + 13, k['b'] + 13; X, Y = lienzo(*k['c'], a, b); h, w = X.shape
    r = (np.abs((X - k['c'][0]) / a) ** k['n'] + np.abs((Y - k['c'][1]) / b) ** k['n']) ** (1 / k['n'])
    c = rampa(Y, [(k['c'][1] - b, (.02, .52, .66)), (k['c'][1] - 120, (.0, .38, .55)), (k['c'][1] + 120, (.0, .26, .45)), (k['c'][1] + b, (.0, .24, .42))])
    foco = np.exp(-(((X - k['c'][0]) / 190) ** 2 + ((Y - (k['c'][1] + b - 4)) / 40) ** 2))
    c = c + (causticas(h, w, 170, 9) * .10 * (.3 + paso(.5, .95, r)))[..., None] * np.array((.4, 1, .95))
    c = mez(c, (.0, .11, .24), .7 * paso(.84, 1.02, r)); c = mez(c, (.30, .92, .86), .8 * foco); guarda(c, ruta)

def detener(ruta):
    cx, cy = DETENER['c']; R = DETENER['r'] + 2; X, Y = lienzo(cx, cy, R, R); r = np.hypot(X - cx, Y - cy) / R
    c = rampa(Y, [(cy - R, (.03, .30, .50)), (cy, (.0, .16, .34)), (cy + R, (.0, .20, .40))])
    foco = np.exp(-(((X - cx) / 62) ** 2 + ((Y - (cy + R - 6)) / 20) ** 2)); c = mez(c, (.25, .85, .95), .9 * foco)
    c = mez(c, (.0, .05, .14), .7 * paso(.8, 1, r) * (1 - foco)); guarda(c, ruta)

def boca(ruta):
    a, b = BOCA['a'] + 14, BOCA['b'] + 14; X, Y = lienzo(*BOCA['c'], a, b); r = np.hypot((X - BOCA['c'][0]) / a, (Y - BOCA['c'][1]) / b)
    c = rampa(r, [(0, (.86, .99, .34)), (.55, (.77, .96, .16)), (.85, (.58, .86, .06)), (1, (.30, .62, .04))]); guarda(c, ruta)

if __name__ == '__main__':
    o = sys.argv[1]
    lente(o + '/f_lente.png'); canciones(o + '/f_canciones.png'); detener(o + '/f_detener.png'); boca(o + '/f_boca.png')
