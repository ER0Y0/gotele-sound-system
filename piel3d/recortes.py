"""Recortes a tamaño real de una capa revelada: recortes.py <png> <salida> x,y,w,h ..."""
import sys; from PIL import Image
i = Image.open(sys.argv[1]).convert('RGB'); k = i.width / 2400; cs = [tuple(int(int(v) * k) for v in a.split(',')) for a in sys.argv[3:]]
W = max(c[2] for c in cs); 
filas = []; fila = []; an = 0
for c in cs:
    if an + c[2] > 1800 and fila: filas.append(fila); fila = []; an = 0
    fila.append(c); an += c[2] + 6
filas.append(fila); H = sum(max(c[3] for c in f) + 6 for f in filas); W = max(sum(c[2] + 6 for c in f) for f in filas)
o = Image.new('RGB', (W, H), (255, 0, 255)); y = 0
for f in filas:
    x = 0
    for c in f: o.paste(i.crop((c[0], c[1], c[0] + c[2], c[1] + c[3])), (x, y)); x += c[2] + 6
    y += max(c[3] for c in f) + 6
o.save(sys.argv[2]); print(o.size)
