"""montar.py TIPO: exporta web/piel/ con el nombre fundido. Parte de los EXR de ../cache y les pone encima el trozo n6_TIPO_<capa>.exr de $TROZOS."""
import os, sys, runpy; AQUI = os.path.dirname(os.path.abspath(__file__)); P = os.path.dirname(AQUI); sys.path[:0] = [P]
T = os.environ.get('TROZOS', P + '/cache'); os.environ['CACHE'] = P + '/cache'; TIPO = sys.argv[1]
import numpy as np, componer; lee = componer.exr
Y, X = np.mgrid[0:1500, 0:2400]; dentro = lambda x0, x1, y0, y1: np.minimum.reduce([X - x0, x1 - X, Y - y0, y1 - Y])
ZONAS = ((f'n6_{TIPO}_', dentro(1324, 1876, 214, 626), 24), ('n7_', dentro(731, 1427, 1043, 1349), 12))      # el nombre y las teclas
def exr(r):
    e = lee(r)
    for pre, borde, ancho in ZONAS:
        n = f'{T}/{pre}{os.path.basename(r)}'
        if os.path.exists(n): m = (borde > 0 if 'ids' in r else np.clip(borde / ancho, 0, 1))[..., None]; e = (e * (1 - m) + lee(n) * m).astype(np.float32)
    if e.shape[:2] == (1500, 2400): e[372:462, 226:322] = 0      # los EXR guardados aún llevan las dos gotas sueltas que se quitaron
    return e
componer.exr = exr; runpy.run_path(P + '/capas.py', run_name='__main__')
