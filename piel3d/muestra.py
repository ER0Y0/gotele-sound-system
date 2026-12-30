"""muestra.png: cuerpo + líquidos de prueba + brillo sobre un fondo azul verdoso oscuro"""
import numpy as np, sys
from forma import *
from brillo import ps
def rampa(x, pts): xs = [p[0] for p in pts]; return np.stack([np.interp(x, xs, [p[1][i] for p in pts]) for i in range(3)], -1)
def liquidos():
    X, Y = np.meshgrid(np.arange(2400, dtype=F) + .5, np.arange(1500, dtype=F) + .5); C = np.zeros((1500, 2400, 3), F); A = np.zeros((1500, 2400), F)
    def pon(d, c, a=1.0): m = ps(.7, -.7, d) * a; C[:] = C * (1 - m[..., None]) + c * m[..., None]; A[:] = m + A * (1 - m)
    (cx, cy), R = LENTE['c'], LENTE['r']; d = np.hypot(X - cx, Y - cy) - R; niv = cy + 60 + 7 * np.sin((X - 800) / 88) + 3 * np.sin(X / 37)
    pon(d, rampa(Y, [(cy - R, (.30, .72, .84)), (cy - 90, (.70, .92, .96)), (cy + 60, (.93, .99, .98))]))
    q = Y - niv; pon(np.maximum(d, -q), rampa(q, [(0, (.80, .98, .16)), (14, (.62, .92, .10)), (40, (.10, .72, .56)), (75, (.0, .50, .62)), (290, (.0, .22, .42))]))
    k = CANCIONES; pon(super2(X, Y, k['c'], k['a'], k['b'], k['n']), rampa(Y, [(484, (.02, .46, .60)), (790, (.0, .29, .47)), (1096, (.0, .20, .36))]))
    for (x0, x1, y), f in zip(AMPOLLAS, (.45, .97, .8)):
        d = amp2(X, Y, x0, x1, y) + AMP_UTIL; n = y + 47 - 94 * f + 2 * np.sin(X / 30); pon(d, np.array((.80, .95, .97)) * np.ones_like(C), .55); pon(np.maximum(d, n - Y), rampa(Y - n, [(0, (.35, .90, .92)), (8, (.0, .58, .74)), (94, (.0, .30, .52))]))
    for (x0, x1, y), c in zip(SUELTAS, ((.45, .88, .90), (.45, .88, .90), (.70, .93, .20))): pon(suelta2(X, Y, x0, x1, y) + SUE_UTIL, np.array(c) * (1.05 - .35 * ps(y - 38, y + 38, Y))[..., None])
    p = [bez(t) for t in np.linspace(0, .22, 9)]; d = np.min([capsula(X[180:400], Y[180:400], 0 * X[180:400], a, b, 30, 30) for a, b in zip(p[:-1], p[1:])], 0); D = np.full_like(X, 99); D[180:400] = d; pon(D, np.array((.66, .92, .06)) * np.ones_like(C))
    (dx, dy), r = DETENER['c'], DETENER['r'] - VOL_UTIL; d = np.hypot(X - dx, Y - dy) - r; pon(np.maximum(d, dy - 10 - Y), rampa(Y, [(dy - 10, (.20, .85, .90)), (dy + 6, (.0, .52, .68)), (dy + r, (.0, .25, .45))]))
    return C, A
def monta(cuerpo, brillo, fondo=(.055, .20, .25), liq=True):
    Y, X = np.mgrid[0:1500, 0:2400].astype(F); v = np.exp(-(((X - 1200) / 1300) ** 2 + ((Y - 700) / 850) ** 2)); f = np.array(fondo, F) * (.55 + .75 * v)[..., None]
    o = f * (1 - cuerpo[..., 3:]) + cuerpo[..., :3] * cuerpo[..., 3:]
    if liq: C, A = liquidos(); o = o * (1 - A[..., None]) + C
    if brillo is not None: o = o * (1 - brillo[..., 3:]) + brillo[..., :3] * brillo[..., 3:]
    return o
