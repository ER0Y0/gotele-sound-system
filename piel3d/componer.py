"""Revelado de los EXR y utilidades de capas."""
import numpy as np, sys, os
from PIL import Image
B = os.environ.get('CACHE', os.path.dirname(os.path.abspath(__file__)) + '/cache'); AQUI = os.path.dirname(os.path.abspath(__file__))
def exr(r):
    import bpy
    i = bpy.data.images.load(r); w, h = i.size; a = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(a); return a.reshape(h, w, 4)[::-1].copy()
def revela(c, exp=1.0, sat=1.08):
    """lineal -> sRGB: recta hasta .55 y hombro suave"""
    c = np.maximum(c * exp, 0); g = (c @ np.array((.2126, .7152, .0722), np.float32))[..., None]; c = np.maximum(g + (c - g) * sat, 0)
    a = .55; c = np.where(c < a, c, a + (1 - a) * (1 - np.exp(-(c - a) / (1 - a) * .8)))
    return np.where(c < .0031308, 12.92 * c, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055)
def png(c, r): Image.fromarray((np.clip(c, 0, 1) * 255 + .5).astype('uint8')).save(r)
def sobre(e, f): a = np.clip(e[..., 3:], 0, 1); return revela(e[..., :3] / np.maximum(a, 1e-3)) * a + np.array(f) * (1 - a)
if __name__ == '__main__':
    n = sys.argv[1]; f = [float(q) for q in sys.argv[2].split(',')] if len(sys.argv) > 2 else (.055, .20, .25); png(sobre(exr(f'{B}/{n}.exr'), f), f'{B}/ver_{n}.png')
