"""Icon taken from the device itself: the small lens, filled with lime."""
import numpy as np
from PIL import Image, ImageDraw
P = 'web/piel/'; c, b = (Image.open(P + f'{n}.webp').convert('RGBA') for n in ('cuerpo', 'brillo'))
cx, cy, R, k = 1548, 1196, 128, 4; box = (cx - R, cy - R, cx + R, cy + R); N = 2 * R * k
base, glass = (i.crop(box).resize((N, N), Image.LANCZOS) for i in (c, b))
y, x = np.mgrid[0:N, 0:N].astype(float); r = np.hypot(x - N / 2, y - N / 2) / k; lev = N * .47 + 9 * k * np.sin(x / N * 7)
d = np.clip((y - lev) / (N * .4), 0, 1)[..., None]; col = np.array((205, 255, 60)) * (1 - d) + np.array((70, 165, 0)) * d
col = np.where((np.abs(y - lev) < 3 * k)[..., None], (240, 255, 170), col)
liq = Image.fromarray(np.dstack([col, 255 * ((r < 89) & (y > lev - 3 * k))]).astype('uint8')); base.alpha_composite(liq); base.alpha_composite(glass)
m = Image.new('L', (N, N)); ImageDraw.Draw(m).ellipse((8, 8, N - 8, N - 8), fill=255)
out = Image.new('RGBA', (N, N)); out.paste(base, mask=Image.fromarray(np.minimum(np.array(m), np.array(base)[..., 3])))
im = out.resize((512, 512), Image.LANCZOS); im.save('escritorio/icon.png'); im.save('windows/icon.ico', sizes=[(s, s) for s in (16, 24, 32, 48, 64, 128, 256)])
