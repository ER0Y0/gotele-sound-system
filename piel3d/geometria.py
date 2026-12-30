"""Escribe web/piel/geometria.json a partir de forma.py (px sobre el lienzo de 2400x1500, y hacia abajo)."""
import json, os, sys
import numpy as np
from skimage.measure import find_contours, approximate_polygon
from forma import *
PIEL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web', 'piel')
R1 = lambda a: [[round(float(x), 1), round(float(y), 1)] for x, y in a]

def contorno(f, caja, tol=.25):
    (x0, x1), (y0, y1) = caja; x = np.arange(x0, x1, 1, F); y = np.arange(y0, y1, 1, F)
    d = f(x[None, :] + 0 * y[:, None], y[:, None] + 0 * x[None, :]); c = max(find_contours(d, 0), key=len)
    c = approximate_polygon(c, tol); return R1(np.c_[c[:-1, 1] + x0, c[:-1, 0] + y0])
def eje_carril(n=41):
    k = CANCIONES; t = np.linspace(-np.pi / 2, np.pi / 2, 4000); e = 2 / k['n']
    x = k['a'] * np.abs(np.cos(t)) ** e; y = k['b'] * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** e
    gx, gy = np.abs(x / k['a']) ** (k['n'] - 1) / k['a'], np.sign(y) * np.abs(y / k['b']) ** (k['n'] - 1) / k['b']; q = np.hypot(gx, gy) + 1e-12
    p = np.stack([k['c'][0] + x + CARRIL['da'] * gx / q, k['c'][1] + y + CARRIL['da'] * gy / q], 1); p = p[np.abs(p[:, 1] - k['c'][1]) <= 176]
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; s = np.linspace(0, L[-1], n); return np.c_[np.interp(s, L, p[:, 0]), np.interp(s, L, p[:, 1])]

def geometria():
    g = dict(lienzo=[2400, 1500], unidades='px del lienzo; y hacia abajo; ángulos en grados, sentido horario desde la derecha')
    g['lente'] = dict(uso='canción que suena', c=list(LENTE['c']), r=LENTE['r'])
    k = CANCIONES; g['canciones'] = dict(uso='lista', c=list(k['c']), a=k['a'], b=k['b'], n=k['n'], contorno=contorno(lambda x, y: super2(x, y, k['c'], k['a'], k['b'], k['n']), ((1560, 2130), (460, 1120))))
    b = BOCA; g['boca'] = dict(uso='pegar enlace', c=list(b['c']), a=b['a'] - 5, b=b['b'] - 3)
    r = FORMATO['r'] - FOR_UTIL; fs = []
    for id_, a, z in (('mp3', .0, .22), ('m4a', .39, .61), ('mp4', .78, 1.0)):
        t = np.linspace(a, z, 9); q = [bez(u) for u in t]; c = bez((a + z) / 2); d = np.subtract(bez((a + z) / 2 + .01), bez((a + z) / 2 - .01))
        def cap(x, y, q=q, m=6):
            o = np.zeros_like(x); d = None
            for u, w in zip(q[:-1], q[1:]): e = capsula(x, y, o, u, w, r - m, r - m); d = e if d is None else np.minimum(d, e)
            return d
        fs.append(dict(id=id_, t=[a, z], c=R1([c])[0], angulo=round(float(np.degrees(np.arctan2(d[1], d[0]))), 1), contorno=contorno(cap, ((1430, 1940), (180, 400)), .3)))
    g['boca']['nota'] = 'provisional'
    g['formato'] = dict(uso='MP3/M4A/MP4', bezier=[list(FORMATO[i]) for i in ('p0', 'p1', 'p2')], r=r, eje=R1([bez(t) for t in np.linspace(0, 1, 33)]),
                        contorno=contorno(lambda x, y: tubo(x, y, 0 * x, r, 0), ((1430, 1940), (180, 400)), .3), posiciones=fs)
    g['ampollas'] = [dict(uso='playlist', x=[round(float(x0) + 7 + AMP_UTIL, 1), round(float(x1) + 7 - AMP_UTIL, 1)], recto=[round(float(x0) + 118, 1), round(float(x1) - 46, 1)], y=y, r=AMP_R - AMP_UTIL,
                          contorno=contorno(lambda X, Y: amp2(X, Y, x0, x1, y, -AMP_UTIL), ((int(x0) - 20, int(x1) + 30), (y - 70, y + 70)))) for x0, x1, y in AMPOLLAS]
    g['sueltas'] = [dict(uso='canción suelta', x=[round(float(x0) + SUE_UTIL, 1), round(float(x1) - 1 - SUE_UTIL, 1)], recto=[round(float(x0) + SUE_R, 1), round(float(x1) - 46 - SUE_R, 1)], y=y, r=SUE_R - SUE_UTIL,
                         contorno=contorno(lambda X, Y: suelta2(X, Y, x0, x1, y, -SUE_UTIL), ((int(x0) - 20, int(x1) + 30), (y - 70, y + 70)))) for x0, x1, y in SUELTAS]
    g['volumen'] = dict(uso='volumen', c=list(DETENER['c']), r=DETENER['r'] - VOL_UTIL, r_exterior=DETENER['r'])
    x, y, w, h = FALLOS; g['pildora'] = dict(uso='detener / reintentar', c=[x, y], ancho=w, alto=h, r=h / 2)
    g['teclas'] = []
    for n, id_ in (('buscar', 'nuevas'), ('carpeta', 'carpeta'), ('ajustes', 'ajustes')):
        a, l = TECLAS[n]; ar = np.radians(a); m = np.degrees((l - H_TECLA) / 2 / R_TECLA)
        g['teclas'].append(dict(id=id_, c=R1([(LENTE['c'][0] + R_TECLA * np.cos(ar), LENTE['c'][1] + R_TECLA * np.sin(ar))])[0], angulo=a, giro=round(a - 90, 1), arco=dict(c=list(LENTE['c']), r=R_TECLA, de=round(float(a - m), 2), a=round(float(a + m), 2)),
                                largo=l, alto=H_TECLA, contorno=contorno(lambda X, Y: tecla2(X, Y, a, l), ((700, 1560), (1040, 1380)))))
    g['carril'] = dict(uso='desplazamiento de la lista', eje=R1(eje_carril()), r=CARRIL['r'], r_bola=CARRIL['bola'], r_cuenta=17, nota='eje: recorrido útil del centro de la bola, de arriba abajo, a pasos iguales')
    return g
if __name__ == '__main__':
    os.makedirs(PIEL, exist_ok=True); g = geometria()
    P = {'bola': dict(r=31, c=g['carril']['eje'][0]), 'cuenta': dict(r=17, c=g['carril']['eje'][10]), 'gotita': dict(r=28, c=[1120, 146]),
         'cerrar': dict(r=CERRAR[2], c=list(CERRAR[:2])), 'minimizar': dict(r=MINIMIZAR[2], c=list(MINIMIZAR[:2]))}
    g['piezas'] = P; g['estado'] = 'provisional: las piezas llevarán además archivo, tam y ancla'
    json.dump(g, open(PIEL + '/geometria.json', 'w'), ensure_ascii=False, separators=(',', ':')); print({k: (len(json.dumps(v))) for k, v in g.items()})
