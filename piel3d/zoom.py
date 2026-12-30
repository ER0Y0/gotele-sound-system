"""zoom.py <png> <salida> factor x,y,w,h ...: recortes ampliados en fila"""
import sys; from PIL import Image
i = Image.open(sys.argv[1]).convert('RGB'); k = float(sys.argv[3]); cs = [tuple(int(v) for v in a.split(',')) for a in sys.argv[4:]]
r = [i.crop((x, y, x + w, y + h)).resize((int(w * k), int(h * k)), Image.LANCZOS) for x, y, w, h in cs]; filas = [[]]; 
for q in r:
    if sum(p.width + 6 for p in filas[-1]) + q.width > 1850: filas.append([])
    filas[-1].append(q)
o = Image.new('RGB', (max(sum(p.width + 6 for p in f) for f in filas), sum(max(p.height for p in f) + 6 for f in filas)), (255, 0, 255)); y = 0
for f in filas:
    x = 0
    for p in f: o.paste(p, (x, y)); x += p.width + 6
    y += max(p.height for p in f) + 6
o.save(sys.argv[2])
