// De las medidas de la piel (geometria.json) a formas útiles: contornos, máscaras y mapa de distancias.
const seno = Math.sin, cose = Math.cos, TAU = Math.PI * 2;

export const caja = c => {
  let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
  for (const [x, y] of c) { x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y); }
  return [x0, y0, x1, y1];
};
export const elipse = ([cx, cy], a, b = a, n = 72) => Array.from({length: n}, (_, i) => [cx + a * cose(i / n * TAU), cy + b * seno(i / n * TAU)]);
export function pastilla([cx, cy], w, h, r = h / 2, n = 14) {
  r = Math.min(r, w / 2, h / 2);
  const p = [];
  for (const [sx, sy, a0] of [[1, 1, 0], [-1, 1, 1], [-1, -1, 2], [1, -1, 3]])
    for (let i = 0; i <= n; i++) { const a = (a0 + i / n) * Math.PI / 2; p.push([cx + sx * (w / 2 - r) + r * cose(a), cy + sy * (h / 2 - r) + r * seno(a)]); }
  return p;
}
/** Contorno con n puntos a pasos iguales, empezando arriba: así dos formas distintas se pueden fundir una en otra. */
export function reparte(c, n = 96) {
  const p = [...c, c[0]], l = [0];
  for (let i = 1; i < p.length; i++) l.push(l[i - 1] + Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]));
  const total = l.at(-1), q = [];
  let area = 0; for (let i = 0; i < c.length; i++) area += p[i][0] * p[i + 1][1] - p[i + 1][0] * p[i][1];
  for (let k = 0, i = 1; k < n; k++) {
    const s = total * k / n; while (l[i] < s) i++;
    const f = (s - l[i - 1]) / (l[i] - l[i - 1] || 1); q.push([p[i - 1][0] + (p[i][0] - p[i - 1][0]) * f, p[i - 1][1] + (p[i][1] - p[i - 1][1]) * f]);
  }
  if (area < 0) q.reverse();
  const [x0, y0, x1] = caja(q), cx = (x0 + x1) / 2; let mejor = 0, d = 1e9;
  q.forEach(([x, y], i) => { const e = Math.hypot((x - cx) * .5, y - y0); if (e < d) { d = e; mejor = i; } });
  return [...q.slice(mejor), ...q.slice(0, mejor)];
}
export const trazo = c => 'M' + c.map(p => p[0].toFixed(1) + ' ' + p[1].toFixed(1)).join('L') + 'Z';
/** El contorno como clip-path en tantos por ciento de la caja, para que solo responda dentro de la forma. */
export const recorte = (c, [x0, y0, x1, y1]) => 'polygon(' + c.map(([x, y]) => `${((x - x0) / (x1 - x0) * 100).toFixed(2)}% ${((y - y0) / (y1 - y0) * 100).toFixed(2)}%`).join(',') + ')';

/** Máscara de borde suave con la forma de un botón, para recortar las capas renderizadas. */
export function mascara(c, [x0, y0, x1, y1], borde = 10, crece = 6, s = .5) {
  const l = document.createElement('canvas'); l.width = (x1 - x0) * s; l.height = (y1 - y0) * s;
  const g = l.getContext('2d'); g.filter = `blur(${borde * s}px)`; g.scale(s, s); g.translate(-x0, -y0);
  const p = new Path2D(trazo(c)); g.fill(p); g.lineWidth = crece * 2; g.lineJoin = 'round'; g.stroke(p);
  return l.toDataURL();
}

/** Mapa de distancias con signo (negativo dentro) de todos los recipientes; el sombreador lo lee para saber dónde acaba el cristal. */
export const ALCANCE = 32;
export function mapaDistancias(contornos, W = 1200, H = 750) {
  const s = 2400 / W, m = new Uint8Array(W * H).fill(255);
  for (const c of contornos) {
    const [x0, y0, x1, y1] = caja(c), n = c.length, a = Math.max(0, Math.floor((x0 - ALCANCE) / s)), b = Math.min(W - 1, Math.ceil((x1 + ALCANCE) / s));
    const X = new Float32Array(n + 1), Y = new Float32Array(n + 1);
    for (let i = 0; i <= n; i++) { X[i] = c[i % n][0]; Y[i] = c[i % n][1]; }
    for (let j = Math.max(0, Math.floor((y0 - ALCANCE) / s)); j <= Math.min(H - 1, Math.ceil((y1 + ALCANCE) / s)); j++) {
      const y = (j + .5) * s; let salto = 0;
      for (let i = a; i <= b; i++) {
        if (salto > 0) { salto--; const k = j * W + i; m[k] = 0; continue; }
        const x = (i + .5) * s; let d2 = 1e9, dentro = false;
        for (let k = 0; k < n; k++) {
          const ax = X[k], ay = Y[k], ex = X[k + 1] - ax, ey = Y[k + 1] - ay, px = x - ax, py = y - ay;
          let t = (px * ex + py * ey) / (ex * ex + ey * ey); t = t < 0 ? 0 : t > 1 ? 1 : t;
          const qx = px - t * ex, qy = py - t * ey, q = qx * qx + qy * qy; if (q < d2) d2 = q;
          if ((ay > y) !== (Y[k + 1] > y) && x < ex * (y - ay) / ey + ax) dentro = !dentro;
        }
        const d = Math.sqrt(d2), v = Math.max(0, Math.min(255, 128 + (dentro ? -d : d) / ALCANCE * 127)), k = j * W + i;
        if (v < m[k]) m[k] = v;
        if (dentro && d > ALCANCE + s * 2) salto = Math.floor((d - ALCANCE) / s) - 1;    // muy adentro: se salta lo que seguro que también lo está
      }
    }
  }
  return {W, H, datos: m};
}

/** Dónde hay aparato: a partir del alfa del cuerpo y de las piezas sueltas. */
export class Silueta {
  constructor(imagen, piezas) {
    const l = document.createElement('canvas'); l.width = this.w = 600; l.height = this.h = 375;
    const g = l.getContext('2d', {willReadFrequently: true}); g.drawImage(imagen, 0, 0, 600, 375);
    g.fillStyle = '#000'; for (const {c: [x, y], r} of piezas) { g.beginPath(); g.arc(x / 4, y / 4, r / 4 + 1, 0, TAU); g.fill(); }
    const d = g.getImageData(0, 0, 600, 375).data; this.a = new Uint8Array(600 * 375);
    for (let i = 0; i < this.a.length; i++) this.a[i] = d[i * 4 + 3] > 60 ? 1 : 0;
  }
  /** La misma forma en rectángulos [x, y, ancho, alto], con una celda de margen para no morder el borde. */
  rectangulos(entero) {
    const {a} = this, fuera = [], hay = (i, j) => entero && i >= 40 && i < 560 && j >= 43 && j < 337 || [-1, 0, 1].some(y => j + y >= 0 && j + y < 375 && [-1, 0, 1].some(x => i + x >= 0 && i + x < 600 && a[(j + y) * 600 + i + x])); let antes = new Map();
    for (let j = 0; j < 375; j++) { const fila = new Map(); for (let i = 0; i < 600; i++) { if (!hay(i, j)) continue; const x = i; while (i < 600 && hay(i, j)) i++; const k = x + '|' + i, r = antes.get(k) || [x, j, i - x, 0]; if (!r[3]) fuera.push(r); r[3]++; fila.set(k, r); } antes = fila; }
    return fuera;
  }
  dentro(x, y) { const i = Math.floor(x / 4), j = Math.floor(y / 4); return i >= 0 && j >= 0 && i < 600 && j < 375 && this.a[j * 600 + i] === 1; }
}
