"""Comprueba lo exportado: tamaños, alfa, cerco sobre blanco y negro, contornos de geometria.json contra la máscara de zonas."""
import json, numpy as np; from PIL import Image, ImageDraw; from componer import B, exr; from geometria import PIEL
L = lambda n: np.asarray(Image.open(f'{PIEL}/{n}.webp').convert('RGBA')).astype(np.float32) / 255
g = json.load(open(PIEL + '/geometria.json')); c = L('cuerpo')
for n in ('cuerpo', 'pulsado', 'encendido', 'luz', 'brillo'): a = L(n)[..., 3]; print(n, Image.open(f'{PIEL}/{n}.webp').size, 'esquina', a[0, 0], 'alfa=0', round((a == 0).mean(), 3), 'alfa=1', round((a == 1).mean(), 3), 'dif. alfa con cuerpo', round(float(np.abs(a - c[..., 3]).max()), 3))
for n in ('pulsado', 'encendido'): d = np.abs(L(n)[..., :3] - c[..., :3]).mean(-1) * c[..., 3]; ys, xs = np.nonzero(d > .06); print(n, 'cambia en', round((d > .06).mean() * 100, 2), '%; caja', xs.min(), ys.min(), xs.max(), ys.max())
i = np.rint(exr(B + '/ids.exr')[..., 0] * 64).astype(int); ids = json.load(open(B + '/ids.json'))
def masc(p): m = Image.new('L', (2400, 1500)); ImageDraw.Draw(m).polygon([tuple(q) for q in p], fill=1); return np.asarray(m) > 0
circ = lambda c, a, b: [(c[0] + a * np.cos(t), c[1] + b * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 400)]
Z = [('lente', circ(g['lente']['c'], g['lente']['r'], g['lente']['r'])), ('canciones', g['canciones']['contorno']), ('boca', g['boca']['contorno']), ('formato', g['formato']['contorno']), ('volumen', circ(g['volumen']['c'], g['volumen']['r'], g['volumen']['r']))]
Z += [(f'ampolla{k}', q['contorno']) for k, q in enumerate(g['ampollas'])] + [(f'suelta{k}', q['contorno']) for k, q in enumerate(g['sueltas'])] + [(f't_{n}', q['contorno']) for n, q in zip(('buscar', 'carpeta', 'ajustes'), g['teclas'])]
for n, p in Z:
    v = i == ids[n]; m = masc(p); y, x = np.nonzero(v); print(f'{n:11s} visible {x.min()},{y.min()} - {x.max() + 1},{y.max() + 1}  contorno {np.min(p, 0).round(1)} - {np.max(p, 0).round(1)}  IoU {(v & m).sum() / (v | m).sum():.3f}')
def sobre(f): return (c[..., :3] * c[..., 3:] + np.array(f) * (1 - c[..., 3:]))
for n, f in (('blanco', (1, 1, 1)), ('negro', (0, 0, 0))): Image.fromarray((sobre(f) * 255).astype('uint8')).save(f'{B}/sobre_{n}.png')
# rendijas: píxeles translúcidos lejos de cualquier hueco grande
from scipy.ndimage import label, binary_dilation
t = c[..., 3] < .98; l, n = label(c[..., 3] < .5); q = np.bincount(l.ravel()); grande = np.isin(l, np.nonzero(q > 400)[0]) & (l > 0); mal = t & ~binary_dilation(grande, iterations=4); print('rendijas:', int(mal.sum()), 'px', [tuple(int(v) for v in p[::-1]) for p in np.argwhere(mal)[:5]], 'huecos grandes', int((q[1:] > 400).sum()))
