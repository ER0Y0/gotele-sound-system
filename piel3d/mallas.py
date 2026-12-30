"""Convierte los campos de distancias en mallas (marching cubes + ajuste a la superficie + normales exactas) y las guarda en caché.
El cuerpo va en dos pasos: masa() en rejilla gruesa, suavizada, e interpolada con splines cúbicos; encima, bordes y vaciados exactos."""
import numpy as np, hashlib, os
from multiprocessing import get_context
from scipy.ndimage import gaussian_filter, spline_filter, map_coordinates
from skimage.measure import marching_cubes
import forma
from forma import *
CACHE = os.environ.get('CACHE', os.path.dirname(os.path.abspath(__file__)) + '/cache')
FUENTE = open(forma.__file__).read()
def a_blender(v): return np.stack([(v[:, 0] - 1200) / U, v[:, 2] / U, (750 - v[:, 1]) / U], 1)
def huella(*a): return hashlib.md5((FUENTE + repr(a)).encode()).hexdigest()[:12]
def en_cache(clave, h, hacer):
    ruta = f'{CACHE}/{clave}_{h}.npz'
    if os.path.exists(ruta): z = np.load(ruta); return [z[k] for k in z.files]
    r = hacer(); np.savez(ruta, **{f'a{i}': q for i, q in enumerate(r)}); return r

def ajusta(f, v, paso):
    def g(v, e):
        o = []
        for k in range(3):
            a = v.copy(); a[:, k] += e; b = v.copy(); b[:, k] -= e; o.append((f(*a.T) - f(*b.T)) / (2 * e))
        return np.stack(o, 1)
    for _ in range(3):
        q = g(v, .5); L = (q * q).sum(1) + .05; v = v - np.clip((f(*v.T) / L)[:, None] * q, -paso * .6, paso * .6)
    q = g(v, .8); q = np.stack([q[:, 0], q[:, 2], -q[:, 1]], 1); q /= np.linalg.norm(q, axis=1, keepdims=True) + 1e-9
    return v.astype(F), q.astype(F)

def malla_sdf(f, x, y, p, clave=None, extra=''):
    """f(x,y,p) en px -> vértices (px), caras, normales (ejes de Blender)"""
    paso = float(x[1] - x[0])
    def hacer():
        d = f(np.broadcast_to(x[:, None, None], (len(x), len(y), len(p))).astype(F), y[None, :, None].astype(F), p[None, None, :].astype(F))
        v, c, _, _ = marching_cubes(np.asarray(d, F), 0); v = v * paso + np.array([x[0], y[0], p[0]]); v, q = ajusta(f, v, paso); return v, c.astype(np.int32), q
    return en_cache(clave, huella(paso, float(x[0]), float(y[0]), float(p[0]), len(x), len(y), len(p), extra), hacer) if clave else hacer()

# ---------- cuerpo ----------
G = 4.0; EJES = rejilla(G, 60, 2340, 60, 1460, -200, 140); _S = {}
def _trozo(i): return masa(np.broadcast_to(EJES[0][i, None, None], (len(i), len(EJES[1]), len(EJES[2]))), EJES[1][None, :, None], EJES[2][None, None, :])
def prepara(suaviza=10.0):
    def hacer():
        with get_context('fork').Pool(10) as P: d = np.concatenate(P.map(_trozo, np.array_split(np.arange(len(EJES[0])), 40)))
        return [spline_filter(gaussian_filter(d, suaviza / G), 3, output=F)]
    _S['m'] = en_cache('masa', huella('masa', G, suaviza), hacer)[0]
def fcuerpo(x, y, p):
    x, y, p = np.broadcast_arrays(np.asarray(x, F), np.asarray(y, F), np.asarray(p, F)); s = x.shape
    q = np.stack([(x.ravel() - EJES[0][0]) / G, (y.ravel() - EJES[1][0]) / G, (p.ravel() - EJES[2][0]) / G])
    return cuerpo(x.ravel(), y.ravel(), p.ravel(), map_coordinates(_S['m'], q, order=3, prefilter=False, mode='nearest', output=F)).reshape(s)
def _fino(a):
    """evalúa solo cerca de la superficie"""
    (x, y, p), paso = a; m = 3; X = [np.append(q[::m], q[-1] + paso) for q in (x, y, p)]
    g = fcuerpo(X[0][:, None, None], X[1][None, :, None], X[2][None, None, :]); cerca = np.abs(g) < paso * m * 1.9
    ix = [np.minimum((np.arange(len(q)) + m // 2) // m, len(Q) - 1) for q, Q in zip((x, y, p), X)]; I = np.ix_(*ix); d = g[I].copy(); c = cerca[I]
    i, j, k = np.nonzero(c); d[i, j, k] = fcuerpo(x[i], y[j], p[k]); return d
def _aj(v): return ajusta(fcuerpo, v, 2.0)
def malla_cuerpo(paso=2.0):
    def hacer():
        x, y, p = rejilla(paso)
        with get_context('fork').Pool(10) as P: d = np.concatenate(P.map(_fino, [((t, y, p), paso) for t in np.array_split(x, 40)], chunksize=1))
        v, c, _, _ = marching_cubes(d, 0); del d; v = (v * paso + np.array([x[0], y[0], p[0]])).astype(F)
        with get_context('fork').Pool(10) as P: r = P.map(_aj, np.array_split(v, 60), chunksize=1)
        return np.concatenate([q[0] for q in r]), c.astype(np.int32), np.concatenate([q[1] for q in r])
    prepara(); return en_cache('cuerpo', huella('cuerpo', paso), hacer)
if __name__ == '__main__':
    import sys, time; t = time.time(); v, c, n = malla_cuerpo(float(sys.argv[1]) if len(sys.argv) > 1 else 3); print(v.shape, c.shape, round(time.time() - t, 1), 's')
