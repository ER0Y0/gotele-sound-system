"""El mundo que refleja el cromo. Se dibuja en función de la inclinación de la superficie (u = normal.x, w = normal.z, como un «matcap»),
porque con cámara ortográfica cada normal ve siempre el mismo punto; luego se pasa a equirrectangular lineal para Cycles."""
import numpy as np
def suave(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
# altura de la normal -> color. Dos puntos muy juntos = filo nítido.
FRANJAS = [
    (1.00, (.03, .12, .16)), (.975, (.03, .14, .19)), (.955, (1.1, 1.45, 1.55)), (.87, (.75, 1.15, 1.3)), (.79, (.14, .46, .64)), (.66, (.018, .12, .23)),
    (.525, (.010, .06, .13)), (.512, (2.8, 3.0, 3.05)), (.36, (1.5, 1.8, 1.9)), (.22, (.36, .80, 1.05)), (.10, (.56, .95, 1.10)), (.03, (1.35, 1.65, 1.72)), (.010, (1.7, 1.9, 1.92)),
    (-.004, (.003, .010, .014)), (-.10, (.006, .022, .030)), (-.22, (.045, .15, .19)), (-.36, (.24, .58, .68)), (-.45, (.75, 1.18, 1.25)), (-.462, (.006, .024, .032)),
    (-.60, (.008, .024, .030)), (-.672, (.03, .09, .10)), (-.684, (2.4, 2.6, 2.6)), (-.77, (1.1, 1.45, 1.4)), (-.80, (.50, .95, .08)), (-.835, (.34, .74, .03)), (-.86, (.04, .13, .04)),
    (-.90, (.008, .03, .036)), (-.955, (.02, .08, .09)), (-.972, (.55, 1.1, 1.05)), (-1.0, (.25, .62, .60))]
_W = np.array([f[0] for f in FRANJAS])[::-1]; _C = np.array([f[1] for f in FRANJAS])[::-1]
def luna(u, w, r1, du, dw, r2, s=.014):
    """media luna: dentro del círculo r1 y fuera de otro desplazado"""
    return (1 - suave(r1 - s, r1 + s, np.hypot(u, w))) * suave(r2 - s, r2 + s, np.hypot(u - du, w - dw))
def matcap(u, w):
    k = w * (1 + .10 * u * u) - .05 * np.sin(2.4 * u + .4) + .16 * u * u * np.where(w > 0, .35, 1) * np.sign(-w)      # el horizonte se comba: nada queda recto
    c = np.stack([np.interp(k, _W, _C[:, i]) for i in range(3)], -1); r = np.hypot(u, w)
    lado = suave(.50, .84, np.abs(u)) * (1 - suave(.30, .72, np.abs(w))); c = c * (1 - .62 * lado[..., None]) + np.array((.01, .06, .085)) * .62 * lado[..., None]
    for m, col in ((luna(u, w, .85, .17, .02, .866), (2.6, 2.85, 2.9)), (luna(u, w, .80, -.055, 0, .802, .009), (1.6, 2.1, 2.15)), (luna(u, w, .955, -.05, 0, .957, .009), (.30, 1.0, 1.15))):
        c = c * (1 - m[..., None]) + np.array(col) * m[..., None]
    borde = suave(.965, .99, r) * (np.abs(w) < .93); c = c * (1 - .7 * borde[..., None]) + np.array((.30, .75, .80)) * .7 * borde[..., None]
    return c
_G = [(1.0, (.02, .10, .16)), (.93, (.03, .20, .34)), (.80, (.06, .36, .56)), (.55, (.30, .80, 1.02)), (.28, (.95, 1.35, 1.45)), (.06, (2.1, 2.3, 2.35)), (.045, (2.2, 2.4, 2.4)),
      (.02, (.004, .014, .02)), (-.20, (.01, .045, .06)), (-.48, (.06, .30, .36)), (-.66, (.45, 1.05, 1.10)), (-.78, (.90, 1.5, 1.2)), (-.86, (.35, .75, .10)), (-.93, (.02, .09, .08)), (-1.0, (.02, .09, .10))][::-1]
def matcap_gota(u, w, baja=.10, lima=0):
    """bola de mercurio: cielo, horizonte muy curvo, suelo oscuro que se aclara y un foco nítido"""
    k = w - .34 * u * u + baja * (1 - .6 * suave(.5, 1, np.abs(w))) - .05 * u; c = np.stack([np.interp(k, [g[0] for g in _G], [g[1][i] for g in _G]) for i in range(3)], -1); r = np.hypot(u, w)
    b = suave(.90, .99, r)[..., None]; c = c * (1 - .75 * b) + np.array((.05, .22, .28)) * .75 * b
    if lima: g = (suave(-.25, -.80, w) * .85)[..., None]; c = c * (1 - g) + np.array((.95, 1.9, .10)) * g
    f = 1 - suave(.90, 1.10, np.hypot((u + .34 + .25 * (w - .5)) / .27, (w - .52) / .15)); c = c * (1 - f[..., None]) + np.array((4.5, 4.7, 4.7)) * f[..., None]
    m = luna(u, w, .93, -.05, .03, .932, .012)[..., None] * (u > 0)[..., None]; return c * (1 - m) + np.array((.9, 1.7, 1.8)) * m
def matcap_joya(u, w):
    """para piezas con luz propia: casi negro, un foco nítido arriba a la izquierda, ceja y filo"""
    c = np.array((.05, .10, .10)) + .25 * suave(.2, 1, w)[..., None] * np.array((.8, 1, 1)); r = np.hypot(u, w)
    f = 1 - suave(.90, 1.10, np.hypot((u + .32 + .3 * (w - .5)) / .30, (w - .50) / .16)); c = c * (1 - f[..., None]) + 9.0 * f[..., None]
    m = (luna(u, w, .90, -.07, .05, .903, .012) * (u > -.2))[..., None]; return c * (1 - m) + np.array((2.2, 2.6, 2.4)) * m
TIPO = {'cromo': None, 'gota': matcap_gota, 'joya': matcap_joya, 'boton': lambda u, w: matcap_gota(u, w, .50), 'boton_on': lambda u, w: matcap_gota(u, w, .50, 1)}
def color(d, tipo='cromo'):
    """d: direcciones (...,3) en ejes de Blender; la cámara mira hacia +Y"""
    n = np.stack([d[..., 0], d[..., 1] - 1, d[..., 2]], -1); n = n / (np.linalg.norm(n, axis=-1, keepdims=True) + 1e-7)
    return (TIPO[tipo] or matcap)(n[..., 0], n[..., 2]).astype(np.float32)
def mapa(w=4096, tipo='cromo'):
    """imagen (h,w,3) con la fila 0 abajo, orientada como espera el nodo Environment de Blender"""
    h = w // 2; lon = ((np.arange(w) + .5) / w - .5) * 2 * np.pi; lat = ((np.arange(h) + .5) / h - .5) * np.pi
    LO, LA = np.meshgrid(lon, lat); d = np.stack([np.cos(LA) * np.cos(LO), -np.cos(LA) * np.sin(LO), np.sin(LA)], -1); return color(d, tipo)
