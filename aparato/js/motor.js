// Un solo bucle para todo el aparato: muelles, líquido y lista. Se duerme cuando nada se mueve.
export const calma = matchMedia('(prefers-reduced-motion: reduce)');

const activos = new Set(), tareas = [];
let raf = 0, antes = 0, hasta = 0, oculto = false, lento = 0;
export const reloj = {t: 0, cuadros: 0, coste: 0, ritmo: 1};      // ritmo < 1: cámara lenta, para revisar animaciones
export const sigue = [];              // funciones que dicen si hay algo vivo: devuelven 0 (nada), 1 (suave, a medio ritmo) o 2 (todo)

export function cadaCuadro(fn) { tareas.push(fn); }
export function despierta(ms = 0) {
  hasta = Math.max(hasta, performance.now() + ms);
  if (!raf && !oculto) { antes = 0; raf = requestAnimationFrame(cuadro); }
}
export function duerme(si) {
  oculto = si;
  if (si) { cancelAnimationFrame(raf); raf = 0; } else despierta(300);
}
export const dormido = () => oculto;

function cuadro(ahora) {
  raf = 0;
  const ritmo = activos.size || ahora < hasta ? 2 : Math.max(0, ...sigue.map(f => f()));
  if (ritmo) raf = requestAnimationFrame(cuadro);
  if (ritmo === 1 && (lento ^= 1)) return;            // solo se descarga algo: 30 imágenes por segundo bastan
  const dt = antes ? Math.min((ahora - antes) / 1000, .05) * reloj.ritmo : 1 / 60;
  antes = ahora; reloj.t += dt; reloj.cuadros++;
  const c0 = performance.now();
  for (const m of activos) m.paso(dt);
  for (const f of tareas) f(dt, reloj.t);
  reloj.coste += (performance.now() - c0 - reloj.coste) * .05;
}
document.addEventListener('visibilitychange', () => duerme(document.hidden));

/** Un muelle: persigue su destino con inercia. k = rigidez, c = freno. */
export class Muelle {
  constructor(x = 0, {k = 210, c = 17, fn = null, fino = .001} = {}) { Object.assign(this, {x, t: x, v: 0, k, c, fn, fino}); }
  a(t, golpe = 0) {
    this.v += golpe;
    if (t === this.t && this.x === t && !golpe && !activos.has(this)) return this;
    this.t = t; activos.add(this); despierta(); return this;
  }
  ya(x) { this.x = this.t = x; this.v = 0; activos.delete(this); this.fn?.(x); return this; }
  paso(dt) {
    const c = calma.matches ? 2 * Math.sqrt(this.k) : this.c, n = Math.ceil(dt / .006), h = dt / n;
    for (let i = 0; i < n; i++) { this.v += ((this.t - this.x) * this.k - this.v * c) * h; this.x += this.v * h; }
    if (Math.abs(this.v) < this.fino * 4 && Math.abs(this.t - this.x) < this.fino) { this.x = this.t; this.v = 0; activos.delete(this); }
    this.fn?.(this.x, this.v);
  }
}

/** Recorre 0..1 en ms llamando a fn; devuelve una promesa. */
export function recorre(ms, fn, curva = t => t * t * (3 - 2 * t)) {
  return new Promise(fin => {
    let s = 0; const total = (calma.matches ? Math.min(ms, 160) : ms) / 1000, m = {paso(dt) {
      s += dt; const t = Math.min(1, s / total);
      fn(curva(t));
      if (t === 1) { activos.delete(m); fin(); }
    }};
    activos.add(m); despierta();
  });
}
