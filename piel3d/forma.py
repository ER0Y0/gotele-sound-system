"""Gota: medidas y campo de distancias del cuerpo de cromo. Todo en píxeles de la imagen final (2400x1500, y hacia abajo);
p = profundidad en px, menor = más cerca de la cámara. Lo usan escena.py (mallas) y previa.py (vista rápida sin Blender)."""
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
U = 150.0                                   # px por unidad de Blender
F = np.float32

# ---------- medidas ----------
LENTE = dict(c=(1120, 800), r=352)
CANCIONES = dict(c=(1846, 790), a=262, b=306, n=2.6)
BOCA = dict(c=(1120, 268), a=250, b=72, incl=46)
FORMATO = dict(p0=(1492, 262), p1=(1690, 246), p2=(1878, 330), r=42)     # Bézier cuadrática
DETENER = dict(c=(1548, 1196), r=100)
R_TECLA, H_TECLA = 462, 76
TECLAS = {'buscar': (124, 236), 'carpeta': (92, 232), 'ajustes': (64.5, 146)}   # ángulo desde el centro de la lente y largo sobre el arco
FALLOS = (1846, 1214, 318, 78)
ALA = dict(c=(1120, 806), a=932, b=540)     # elipse por la que corre el brazo izquierdo
AMP_R, SUE_R = 53, 43
AMP_UTIL, SUE_UTIL, VOL_UTIL, FOR_UTIL = 6, 5, 11, 6    # cuánto queda el contorno visible por dentro de la medida nominal
CERRAR, MINIMIZAR = (2126, 392, 36), (2200, 478, 32)    # gotas de cromo que son botones de ventana (piezas sueltas)
FILAS_A, FILAS_S = (498, 630, 762), (900, 1003, 1106)
CARRIL = dict(da=54, r=20, bola=31)         # recorrido, por fuera de la lente de canciones

def ala_x(y): return ALA['c'][0] - ALA['a'] * np.sqrt(max(0, 1 - ((y - ALA['c'][1]) / ALA['b']) ** 2))
def aro_x(y): return LENTE['c'][0] - np.sqrt(max(0, 442 ** 2 - (y - LENTE['c'][1]) ** 2))
def barba_x(y): return 1120 - 478 * np.sqrt(1 - ((y - 876) / 474) ** 2)
# (x izquierda, x derecha, y) del cristal
AMPOLLAS = [(ala_x(y) + 6, aro_x(y) + 8, y) for y in FILAS_A]
SUELTAS = [(ala_x(y) + 56, barba_x(y) - 26, y) for y in FILAS_S]
def bez(t, q=FORMATO): return tuple((1 - t) ** 2 * q['p0'][i] + 2 * t * (1 - t) * q['p1'][i] + t * t * q['p2'][i] for i in (0, 1))

def smin(a, b, k):
    """mínimo suave con curvatura continua (C2): los reflejos no se quiebran en las uniones"""
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * h * k * F(1 / 6)
def smax(a, b, k): return -smin(-a, -b, k)

def elip(x, y, p, c, r):
    dx, dy, dp = x - F(c[0]), y - F(c[1]), p - F(c[2])
    k0 = np.sqrt((dx / r[0]) ** 2 + (dy / r[1]) ** 2 + (dp / r[2]) ** 2) + F(1e-6)
    k1 = np.sqrt((dx / r[0] ** 2) ** 2 + (dy / r[1] ** 2) ** 2 + (dp / r[2] ** 2) ** 2) + F(1e-9)
    return k0 * (k0 - 1) / k1

def elipn(x, y, p, c, r, n):
    """elipsoide de cara más llena y canto más vivo (exponente n en profundidad)"""
    dx, dy = x - F(c[0]), y - F(c[1]); a = np.sqrt((dx / r[0]) ** 2 + (dy / r[1]) ** 2) + F(1e-6); q = np.abs(p - F(c[2])) / r[2] + F(1e-6)
    ga = np.sqrt((dx / r[0] ** 2) ** 2 + (dy / r[1] ** 2) ** 2) / a; s = (a ** n + q ** n) ** F(1 / n)
    g = s ** F(1 - n) * np.sqrt((a ** (n - 1) * ga) ** 2 + (q ** (n - 1) / r[2]) ** 2); return (s - 1) / (g + F(1e-9))

def capsula(x, y, p, a, b, ra, rb, achat=1.0):
    """cono redondeado de a a b; achat>1 lo aplana en profundidad"""
    ax, ay, ap = (*a, 0)[:3]; bx, by, bp = (*b, 0)[:3]
    dx, dy, dp = bx - ax, by - ay, bp - ap; L2 = dx * dx + dy * dy + dp * dp
    t = np.clip(((x - ax) * dx + (y - ay) * dy + (p - ap) * dp) / L2, 0, 1).astype(F)
    q = (p - ap - t * dp) * F(achat)
    return np.sqrt((x - ax - t * dx) ** 2 + (y - ay - t * dy) ** 2 + q * q) - (ra + (rb - ra) * t)

def super2(x, y, c, a, b, n):
    """distancia aproximada con signo a una superelipse (2D)"""
    ax, ay = np.abs(x - c[0]) / a + F(1e-6), np.abs(y - c[1]) / b + F(1e-6)
    s = ax ** n + ay ** n; f = s ** (1 / n)
    g = f / s * np.sqrt((ax ** (n - 1) / a) ** 2 + (ay ** (n - 1) / b) ** 2)
    return (f - 1) / (g + F(1e-9))

def pildora2(x, y, cx, cy, w, h):
    r = h / 2; qx = np.maximum(np.abs(x - cx) - (w / 2 - r), 0)
    return np.sqrt(qx * qx + (y - cy) ** 2) - r

def anillo(d2, p, dentro, ancho, fondo, p0=0):
    """tubo de sección elíptica que rodea una forma 2D: empieza en d2=dentro y mide 2*ancho"""
    u, v = (d2 - dentro - ancho) / ancho, (p - p0) / fondo
    k0 = np.sqrt(u * u + v * v) + F(1e-6); k1 = np.sqrt((u / ancho) ** 2 + (v / fondo) ** 2) + F(1e-9)
    return k0 * (k0 - 1) / k1

def boca_local(x, y, p):
    """ejes de la boca: u horizontal, v en el plano del labio, w normal al líquido (hacia arriba y hacia la cámara)"""
    t = np.radians(BOCA['incl']); cx, cy = BOCA['c']; p0 = -30
    # plano del labio: v apunta hacia atrás-arriba; la proyección vertical de v es sin(t)
    dy, dp = -(y - cy), (p - p0)
    v = dy * np.sin(t) + dp * np.cos(t); w = dy * np.cos(t) - dp * np.sin(t)
    return x - cx, v, w

def tecla2(x, y, ang, largo, h=H_TECLA, r0=R_TECLA):
    """píldora curvada sobre el arco de la lente"""
    dx, dy = x - LENTE['c'][0], y - LENTE['c'][1]; r = np.sqrt(dx * dx + dy * dy); a0 = np.radians(ang)
    fi = np.arctan2(dy, dx) - F(a0); m = (largo - h) / 2 / r0; f = np.clip(fi, -m, m) + a0
    dentro = np.abs(r - r0); fuera = np.sqrt((dx - r0 * np.cos(f)) ** 2 + (dy - r0 * np.sin(f)) ** 2)
    return np.where(np.abs(fi) < m, dentro, fuera) - h / 2

def suelta2(x, y, x0, x1, ay, m=0):
    """gota suelta: píldora con la cola estirada hacia el cuerpo"""
    r = SUE_R; a = pildora2(x, y, (x0 + x1 - 46) / 2, ay, x1 - 46 - x0, 2 * r)
    z = np.zeros_like(x); c = capsula(x, y, z, (x1 - 100, ay + 2), (x1 - 4, ay - 14), 34, 3)
    return smin(a, c, 26) - m

def amp2(x, y, x0, x1, ay, m=0):
    """ampolla en 2D: cápsula que se afila en un cuello hacia el ala"""
    z = np.zeros_like(x); r = AMP_R
    a = capsula(x, y, z, (x0 + 118, ay), (x1 - 46, ay), r, r)
    c = capsula(x, y, z, (x0 + 22, ay), (x0 + 118, ay), 15, 40)
    return smin(a, c, 40) - m

def tubo(x, y, p, r, p0, n=9, achat=1.0):
    d = None
    for i in range(n):
        c = capsula(x, y, p, (*bez(i / n), p0), (*bez((i + 1) / n), p0), r, r, achat); d = c if d is None else np.minimum(d, c)
    return d

# grosor del ala según el ángulo (90 = arriba, 0 = izquierda, negativo = abajo)
_AN = np.array([-73, -68, -60, -48, -33, -16, 2, 22, 42, 60, 76, 95.]); _AW = np.array([2.6, 6.5, 13, 22, 30, 34, 31, 24, 19, 20, 27, 34.])
_T = np.linspace(-73, 95, 1500); _W = PchipInterpolator(_AN, _AW)(_T); _W = gaussian_filter1d(_W, 45, mode='nearest')
def ala(x, y, p):
    """brazo izquierdo: un chorro que sale de la boca, engorda, vuelve hacia la barbilla y acaba en punta fina"""
    cx, cy = ALA['c']; a, b = ALA['a'], ALA['b']
    e = super2(x, y, (cx, cy), a, b, 2.0); an = np.degrees(np.arctan2(-(y - cy) / b, -(x - cx) / a))
    an = np.where(an < -135, an + 360, an); w = np.interp(an, _T, _W).astype(F)
    fin = np.maximum(-73 - an, 0) * F(np.pi / 180 * 760) + np.maximum(an - 95, 0) * F(np.pi / 180 * 900)
    return (np.sqrt(e * e + fin * fin + ((p - 4) / F(1.3)) ** 2) - w).astype(F)

def carril2(x, y, d2=None):
    """canal de desplazamiento en 2D (contorno visible)"""
    k = CANCIONES; d2 = super2(x, y, k['c'], k['a'], k['b'], k['n']) if d2 is None else d2
    fin = np.maximum(np.abs(y - k['c'][1]) - 176, 0) * F(1.04) + np.maximum(k['c'][0] + 120 - x, 0)
    return np.sqrt((d2 - CARRIL['da']) ** 2 + fin * fin) - CARRIL['r']
def masa(x, y, p):
    """volúmenes grandes; después se suaviza todo junto (ver mallas.py)"""
    x, y, p = x.astype(F), y.astype(F), p.astype(F)
    # 1. lente: aro alrededor del cristal y una masa que cuelga (la barbilla)
    cx, cy = LENTE['c']; R = LENTE['r']; r = np.sqrt((x - cx) ** 2 + (y - cy) ** 2) + F(1e-6)
    d = anillo(r - R, p, 8, 26, 80, 0)
    d = smin(d, elipn(x, y, p, (cx, 876, 18), (478, 476, 96), 2.9), 95)
    # 2. canciones: aro engordado a la derecha para alojar el carril, y su barbilla
    k = CANCIONES; d2 = super2(x, y, k['c'], k['a'], k['b'], k['n'])
    lado = np.clip((x - k['c'][0]) / k['a'], 0, 1); lado = lado * lado * lado * (lado * (6 * lado - 15) + 10)
    c = anillo(d2, p, 7, 29 + 24 * lado, 68)
    c = smin(c, elipn(x, y, p, (k['c'][0], 1122, 16), (284, 174, 84), 2.4), 95)
    d = smin(d, c, 170)
    d = smin(d, capsula(x, y, p, (1500, 700, 10), (1512, 900, 14), 34, 40), 110)
    d = smin(d, elip(x, y, p, (1530, 1060, 18), (120, 170, 66)), 120)
    # 3. boca: el labio nace de la masa
    e = elip(x, y, p, (1120, 352, 14), (330, 74, 84))
    e = smin(e, elip(x, y, p, (1120, 300, 6), (272, 80, 84)), 80)
    d = smin(d, e, 170)
    # 4. mando de formato
    d = smin(d, capsula(x, y, p, (1360, 318, 14), (1500, 266, 14), 40, 46), 160)
    d = smin(d, tubo(x, y, p, 58, 14), 50)
    d = smin(d, capsula(x, y, p, (1872, 330, 18), (1962, 500, 14), 44, 38), 100)
    # 5. ala y volumen
    d = smin(d, ala(x, y, p), 90)
    cx, cy = DETENER['c']; d = smin(d, elip(x, y, p, (cx, cy, 8), (152, 152, 88)), 80)
    return d

def dona(d2, p, dentro, ancho, fondo, p0):
    """aro de sección elíptica alrededor de un contorno 2D"""
    return anillo(d2, p, dentro, ancho, fondo, p0)

def cuerpo(x, y, p, base):
    """base: valor ya suavizado de masa() en esos puntos"""
    x, y, p = x.astype(F), y.astype(F), p.astype(F); d = base; k = CANCIONES
    r = np.sqrt((x - LENTE['c'][0]) ** 2 + (y - LENTE['c'][1]) ** 2); d2 = super2(x, y, k['c'], k['a'], k['b'], k['n'])
    # labio de la boca
    u, v, w = boca_local(x, y, p); kb = 1 / np.sin(np.radians(BOCA['incl'])); be = super2(u, v, (0, 0), BOCA['a'], BOCA['b'] * kb, 2.0)
    d = smin(d, np.sqrt((be - 17) ** 2 + (w - 4) ** 2) - 21, 56)
    # cunas de las ampollas y engastes de las gotas sueltas
    el = super2(x, y, ALA['c'], ALA['a'], ALA['b'], 2.0) + 5; nace = lambda q: smax(q, el, 12)      # nada asoma por fuera del ala: su contorno queda limpio
    amp = [amp2(x, y, *q) for q in AMPOLLAS]; sue = [suelta2(x, y, *q) for q in SUELTAS]
    for x0, x1, ay in AMPOLLAS:
        d = smin(d, nace(capsula(x, y, p, (x0 + 12, ay, 4), (x0 + 40, ay, 2), 23, 21)), 26)     # raíz en el ala
        d = smin(d, capsula(x, y, p, (x1 - 22, ay, 4), (x1 + 46, ay, 4), 52, 58), 26)     # raíz en el aro de la lente
    for x0, x1, ay in SUELTAS:
        d = smin(d, nace(capsula(x, y, p, (x0 - 42, ay - 3, 4), (x0 + 6, ay, 4), 15, 20)), 28)
        d = smin(d, capsula(x, y, p, (x1 - 14, ay - 14, 4), (x1 + 50, ay - 20, 6), 9, 16), 30)
    # collares de teclas, píldora, volumen y formato
    tec = [tecla2(x, y, *t) for t in TECLAS.values()] + [pildora2(x, y, *FALLOS)]
    vol = np.sqrt((x - DETENER['c'][0]) ** 2 + (y - DETENER['c'][1]) ** 2) - DETENER['r']
    fo = tubo(x, y, 0 * p, FORMATO['r'], 0)
    # ---- vaciados ----
    d = smax(d, -(r - (LENTE['r'] + 8)), 26)
    d = smax(d, -(d2 - 8), 26)
    d = smax(d, -np.maximum(be, -(w + 60)), 14)
    d = smax(d, -np.maximum(vol - 14, p - 70), 8)
    for t in tec: d = smax(d, -np.maximum(t - 11.5, p - 14), 6)
    for a in amp: d = smax(d, -(a - 1.0), 5)
    for a in sue: d = smax(d, -(a - 1.7), 5)
    d = smax(d, -(fo - 3), 6)
    d = smax(d, -np.maximum(carril2(x, y, d2) - 3, p + 8), 14)
    # ---- labios: cordones redondos enteros, unidos después de vaciar para que nada los corte ----
    for t in tec: d = smin(d, dona(t, p, 4, 7.5, 44, -20), 34)
    d = smin(d, dona(vol, p, 5, 9, 60, -26), 26); d = smin(d, dona(fo, p, -4, 7, 56, 4), 22)
    for a in amp: d = smin(d, nace(dona(a, p, -4, 5.0, 36, 0)), 20)
    e = [dona(a, p, -3.5, 5.2, 34, 0) for a in sue]; d = smin(d, smin(smin(e[0], e[1], 44), e[2], 44), 18)     # las tres gotas, en una sola pieza líquida
    return d

SATELITES = []     # gotas de cromo sueltas: ninguna, el aparato queda más limpio
def rejilla(paso=4, x0=110, x1=2300, y0=100, y1=1420, p0=-190, p1=130):
    return (np.arange(x0, x1, paso, F), np.arange(y0, y1, paso, F), np.arange(p0, p1, paso, F))
