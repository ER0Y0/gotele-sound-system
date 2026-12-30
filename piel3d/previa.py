"""Vista rápida del cuerpo sin Blender: silueta y reflejos directos del entorno."""
import numpy as np, sys
from PIL import Image
from forma import *; import entorno
paso = 4; X, Y, P = rejilla(paso)
d = cuerpo(X[None, :, None], Y[:, None, None], P[None, None, :])
hit = (d < 0).any(2); i = (d < 0).argmax(2)
gy, gx, gp = np.gradient(d, paso)
J, I = np.indices(i.shape); n = np.stack([gx[J, I, i], -gy[J, I, i], gp[J, I, i]], -1)  # ejes: x, z, y
n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
nx, nz, ny = n[..., 0], n[..., 1], n[..., 2]; r = np.stack([-2 * ny * nx, 1 - 2 * ny * ny, -2 * ny * nz], -1)
c = entorno.color(r) * .9; c = (c / (1 + c * .45)) ** (1 / 2.2); c[~hit] = (.12, .42, .52)
Image.fromarray((np.clip(c, 0, 1) * 255).astype('uint8')).resize((len(X) * 3, len(Y) * 3), 3).save(sys.argv[1])
Image.fromarray((~hit * 255).astype('uint8')).save(sys.argv[1].replace('.png', '_sil.png'))
