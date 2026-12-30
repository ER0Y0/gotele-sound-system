"""Monta las capas finales en web/piel/ a partir de los EXR de $CACHE. capas.py [previa]"""
import json, os, sys
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter as gf, label
from skimage.measure import find_contours, approximate_polygon
from componer import exr, revela, png, B
from forma import *
import brillo, muestra, geometria
PIEL = geometria.PIEL; os.makedirs(PIEL, exist_ok=True); ps = brillo.ps
CAJAS = dict(bola=((80, 80), (40, 38)), cuenta=((48, 48), (24, 23)), gotita=((72, 112), (36, 76)), cerrar=((84, 84), (42, 42)), minimizar=((76, 76), (38, 38)), sat0=((48, 48), (24, 24)), sat1=((24, 24), (12, 12)))
srgb = lambda c: np.where(c < .0031308, 12.92 * c, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055)

def sangra(c, a, px=10):
    """lleva el color del borde hacia fuera, para que al reescalar no aparezca cerco"""
    ok = a > .35; d, (i, j) = distance_transform_edt(~ok, return_indices=True); q = c[i, j]; m = np.clip((a - .02) / .33, 0, 1)[..., None]; o = c * m + q * (1 - m); o[d > px] = (.12, .24, .28); return o
def recta(e, **k):
    a = np.clip(e[..., 3], 0, 1); a = np.where(a > .996, 1, np.where(a < .004, 0, a)); c = np.clip(revela(e[..., :3] / np.maximum(a, 1e-3)[..., None], **k), 0, 1); return np.dstack([sangra(c, a), a]).astype(np.float32)
def guarda(im, nombre, q=92):
    Image.fromarray((np.clip(im, 0, 1) * 255 + .5).astype('uint8'), 'RGBA').save(f'{PIEL}/{nombre}.webp', quality=min(q + 4, 98), method=6, alpha_quality=100, exact=True)
def pega(base, pz, x, y):
    h, w = pz.shape[:2]; s = np.s_[y:y + h, x:x + w]; b = base[s]; a = pz[..., 3:] + b[..., 3:] * (1 - pz[..., 3:]); c = (pz[..., :3] * pz[..., 3:] + b[..., :3] * b[..., 3:] * (1 - pz[..., 3:])) / np.maximum(a, 1e-4)
    base[s] = np.where(a > 0, np.dstack([c, a]), np.dstack([pz[..., :3], a]))
def recipientes():
    """1 dentro de cualquier cristal o de la boca, con borde suave"""
    X, Y = np.meshgrid(np.arange(2400, dtype=F) + .5, np.arange(1500, dtype=F) + .5); k = CANCIONES
    d = np.minimum.reduce([np.hypot(X - LENTE['c'][0], Y - LENTE['c'][1]) - LENTE['r'] - 3, super2(X, Y, k['c'], k['a'] + 3, k['b'] + 3, k['n']), np.hypot(X - DETENER['c'][0], Y - DETENER['c'][1]) - DETENER['r'] + VOL_UTIL] + [amp2(X, Y, *q) + AMP_UTIL for q in AMPOLLAS] + [suelta2(X, Y, *q) + SUE_UTIL for q in SUELTAS])
    return ps(1.5, -1.5, d)

if __name__ == '__main__':
    ids = json.load(open(B + '/ids.json')); zona = np.rint(exr(B + '/ids.exr')[..., 0] * 64); boca = gf((zona == ids['boca']).astype(np.float32), .8); teclas = gf(np.isin(zona, [ids[k] for k in ids if k.startswith(('t_', 'carril'))]).astype(np.float32), .8)
    sats = [recta(exr(f'{B}/pieza_sat{i}.exr')) for i in range(len(SATELITES))]; dentro = recipientes(); capas = {}
    der = exr(B + '/derrame.exr'); alfa = np.clip(der[..., 3], 0, 1)
    def halo(e, r1, r2, k1, k2): l = np.maximum(e[..., :3], 0); l = np.minimum(l, 3); return l + k1 * gf(l, (r1, r1, 0)) + k2 * gf(l, (r2, r2, 0))
    for n in ('cuerpo', 'pulsado', 'encendido'):
        e = exr(f'{B}/{n}.exr')
        if n == 'encendido': e[..., :3] += (halo(der, 9, 34, .55, .9) * ((1 - dentro) * (1 - boca))[..., None]) * np.clip(e[..., 3:], 0, 1) * .75
        im = recta(e)
        for z, (x, y, r) in zip(sats, SATELITES): pega(im, z, x - z.shape[1] // 2, y - z.shape[0] // 2)
        capas[n] = im; guarda(im, n)
    # luz: color puro y alfa = intensidad
    e = exr(B + '/luz.exr'); l = halo(e, 10, 40, .5, .8) * ((1 - dentro) * (1 - boca) * (1 - .85 * teclas) * alfa)[..., None]; l = 1 - np.exp(-l * 1.1); m = l.max(-1); a = np.clip(srgb(m), 0, 1); a = np.where(a < .012, 0, a); c = srgb(np.clip(l / np.maximum(m, 1e-4)[..., None], 0, 1)); c[m < 2e-3] = srgb(np.array((.55, 1, .02)))
    capas['luz'] = np.dstack([c, a]); guarda(capas['luz'], 'luz', 88)
    b = brillo.capa().astype(np.float32); a = b[..., 3]; b[..., 3] = np.where(a < .004, 0, a); b[..., :3] = np.where((a < .004)[..., None], 0, b[..., :3]); capas['brillo'] = b; guarda(b, 'brillo', 92)
    # piezas
    for n in ('bola', 'cuenta', 'gotita', 'cerrar', 'minimizar', 'cerrar_on', 'minimizar_on'):
        im = recta(exr(f'{B}/pieza_{n}.exr'))
        if n in ('bola', 'cuenta'):        # sombra de contacto sobre el canal
            r = 31 if n == 'bola' else 17; s = gf(np.roll(im[..., 3], int(r * .16), 0), r * .13) * .62; a = im[..., 3] + s * (1 - im[..., 3]); im[..., :3] = im[..., :3] * (im[..., 3] / np.maximum(a, 1e-4))[..., None] + np.array((0, .03, .045)) * (1 - im[..., 3] / np.maximum(a, 1e-4))[..., None]; im[..., 3] = np.where(a < .006, 0, a)
        capas[n] = im; guarda(im, n, 95)
    # silueta
    a = np.pad(capas['cuerpo'][..., 3], 1); pol = []
    for c in find_contours(a, .5):
        p = c[:, ::-1] - .5; ar = .5 * np.sum(p[:-1, 0] * p[1:, 1] - p[1:, 0] * p[:-1, 1])
        if abs(ar) > 25: pol.append((ar, geometria.R1(approximate_polygon(p, .8)[:-1])))
    pol.sort(key=lambda q: -abs(q[0])); sg = np.sign(pol[0][0]); sil = dict(lienzo=[2400, 1500], nota='px del lienzo; opaco = dentro de exterior o de sueltos, y fuera de huecos', exterior=pol[0][1], huecos=[p for s, p in pol[1:] if np.sign(s) != sg], sueltos=[p for s, p in pol[1:] if np.sign(s) == sg])
    json.dump(sil, open(PIEL + '/silueta.json', 'w'), separators=(',', ':'), ensure_ascii=False)
    # geometría con las piezas
    g = geometria.geometria(); ej = g['carril']['eje']; g['piezas'] = {}
    for n, c, r in (('bola', ej[0], 31), ('cuenta', ej[10], 17), ('gotita', [1120, 146], 28), ('cerrar', list(CERRAR[:2]), CERRAR[2]), ('minimizar', list(MINIMIZAR[:2]), MINIMIZAR[2])):
        t, k = CAJAS[n]; g['piezas'][n] = dict(archivo=n + '.webp', tam=list(t), ancla=list(k), c=c, r=r); 
        if n in ('cerrar', 'minimizar'): g['piezas'][n]['encendida'] = n + '_on.webp'
    q = (zona == ids['boca']).astype(np.float32); p = max(find_contours(gf(q, 1.2), .5), key=len)[:, ::-1] + .5
    lo, hi = p.min(0), p.max(0); g['boca'] = dict(uso='pegar enlace', c=[round(float(v), 1) for v in (lo + hi) / 2], a=round(float(hi[0] - lo[0]) / 2, 1), b=round(float(hi[1] - lo[1]) / 2, 1), contorno=geometria.R1(approximate_polygon(p, .3)[:-1]), nota='líquido visible, medido en el render')
    g['piezas']['nota'] = 'c: centro en el lienzo (en bola y cuenta, un ejemplo sobre carril.eje); ancla: ese centro dentro del archivo; esquina superior izquierda = c - ancla'
    g['capas'] = dict(orden=['cuerpo', 'luz', 'líquido, textos, bola y cuentas', 'brillo'], cuerpo='cuerpo.webp', pulsado='pulsado.webp', encendido='encendido.webp', luz='luz.webp', brillo='brillo.webp'); g['satelites'] = [list(q) for q in SATELITES]; g['estado'] = 'final'
    json.dump(g, open(PIEL + '/geometria.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    # muestra
    k = {n: v.astype(np.float32) for n, v in capas.items()}; c = k['cuerpo'].copy()
    for n in ('cerrar', 'minimizar'): q = g['piezas'][n]; pega(c, k[n], q['c'][0] - q['ancla'][0], q['c'][1] - q['ancla'][1])
    for n, i in (('cuenta', 6), ('cuenta', 12), ('bola', 19)): q = g['piezas'][n]; pega(c, k[n], round(ej[i][0] - q['ancla'][0]), round(ej[i][1] - q['ancla'][1]))
    png(muestra.monta(c, k['brillo']), PIEL + '/muestra.png'); np.savez(B + '/capas.npz', **{n: (np.clip(v, 0, 1) * 255 + .5).astype('uint8') for n, v in capas.items()})
    T = 0
    for f in sorted(os.listdir(PIEL)): z = os.path.getsize(f'{PIEL}/{f}'); T += z if f != 'muestra.png' else 0; print(f'{f:22s}{z / 1024:8.0f} KB')
    print('total sin muestra', round(T / 1e6, 2), 'MB; huecos', len(sil['huecos']), 'sueltos', len(sil['sueltos']), 'vértices', len(sil['exterior']))
