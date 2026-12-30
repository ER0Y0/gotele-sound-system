// La piel renderizada y los mandos que se pulsan sobre ella.
import {Muelle, calma, despierta, recorre} from './motor.js';
import {$, el} from './util.js';
import {caja, recorte, mascara, reparte, trazo, elipse, pastilla} from './formas.js';

const rem = v => (v / 100).toFixed(4) + 'rem';
export function coloca(nodo, x0, y0, x1, y1) { nodo.style.left = rem(x0); nodo.style.top = rem(y0); nodo.style.width = rem(x1 - x0); nodo.style.height = rem(y1 - y0); }

/** Una capa de piel/, o null si no está. */
const pedidas = new Map();
export function capa(nombre) {
  if (!pedidas.has(nombre)) pedidas.set(nombre, new Promise(fin => {
    const i = new Image(); i.onload = () => fin(i); i.onerror = () => fin(null); i.src = `piel/${nombre}`;
  }));
  return pedidas.get(nombre);
}
/** Pieza suelta (bola, gotita…): tamaño y ancla salen de geometria.json; si no están, del propio archivo. */
export async function pieza(geo, nombre, archivo) {
  const g = geo.piezas[nombre] || {}, base = archivo || g.archivo || nombre + '.webp', i = await capa(base.includes('.') ? base : base + '.webp');
  if (!i) return null;
  const tam = g.tam || [i.naturalWidth, i.naturalHeight], ancla = g.ancla || [tam[0] / 2, tam[1] / 2];
  return {src: i.src, w: tam[0], h: tam[1], ax: ancla[0], ay: ancla[1], r: g.r, c: g.c};
}

/* ---------- mandos ---------- */
export const escala = {k: 2, ox: 0, oy: 0};            // de píxeles de pantalla a píxeles del lienzo
export const alLienzo = e => [(e.clientX - escala.ox) * escala.k, (e.clientY - escala.oy) * escala.k];

/** ¿Se está manejando con el teclado? Solo entonces hay anillo de foco, y el espacio es del botón enfocado y no de la música. */
export const manejo = {teclado: false};
addEventListener('pointerdown', () => { manejo.teclado = false; }, true);
addEventListener('keydown', e => { if (e.key === 'Tab') manejo.teclado = true; }, true);

/** Da vida a un botón: muelles de «encima» y «hundido» que llegan al CSS como --h y --p. */
export function anima(nodo, {zona = nodo, h, p, alPulsar, alEntrar} = {}) {
  const pon = k => x => { nodo.style.setProperty(k, x.toFixed(3)); };
  h ||= new Muelle(0, {k: 260, c: 19}); p ||= new Muelle(0, {k: 620, c: 22});
  const fh = h.fn, fp = p.fn; h.fn = (x, v) => { pon('--h')(x); fh?.(x, v); }; p.fn = (x, v) => { pon('--p')(x); fp?.(x, v); };
  const sirve = () => nodo.getAttribute('aria-disabled') !== 'true' && !nodo.disabled;
  zona.addEventListener('pointerenter', e => { if (sirve()) { h.a(1); alEntrar?.(true, e); } });
  zona.addEventListener('pointerleave', e => { h.a(0); p.a(0); alEntrar?.(false, e); });
  zona.addEventListener('pointerdown', e => { if (e.button || !sirve()) return; p.a(1); alPulsar?.(...alLienzo(e), e); });
  for (const f of ['pointerup', 'pointercancel']) zona.addEventListener(f, () => p.a(0));
  nodo.addEventListener('keydown', e => { if ((e.key === 'Enter' || e.key === ' ') && !e.repeat && sirve() && e.target === nodo) { p.a(1); const c = nodo.getBoundingClientRect(); alPulsar?.((c.left + c.width / 2 - escala.ox) * escala.k, (c.top + c.height / 2 - escala.oy) * escala.k, e); } });
  nodo.addEventListener('keyup', () => p.a(0)); nodo.addEventListener('blur', () => p.a(0));
  // tras un clic el foco no se queda en el botón: así la barra espaciadora sigue siendo reproducir/pausa
  nodo.addEventListener('click', e => { if (e.detail && !nodo.matches('input')) nodo.blur(); });
  return {h, p};
}

/** Botón con forma propia sobre la piel. Usa las capas «encendido» y «pulsado» recortadas a su contorno. */
export function mando(nodo, contorno, {capas = true, vaso, alPulsar, onda = !vaso, luz = .85} = {}) {
  const c = caja(contorno), zona = $('.zona', nodo); nodo.classList.add('pieza'); nodo.contorno = contorno;
  coloca(nodo, ...c); zona.style.clipPath = recorte(contorno, c);
  let enc, pul;
  if (capas) {
    const m = 26, b = [c[0] - m, c[1] - m, c[2] + m, c[3] + m], mk = `url(${mascara(contorno, b)})`;
    const hoja = nombre => { const d = el('div'); coloca(d, ...b); d.style.maskImage = mk; d.style.backgroundPosition = `${rem(-b[0])} ${rem(-b[1])}`; capa(nombre).then(i => { if (i) d.style.backgroundImage = `url(${i.src})`; }); $('#capas').append(d); return d; };
    enc = hoja('encendido.webp'); pul = hoja('pulsado.webp');
  }
  const m = {luz, enc, pul};
  const h = new Muelle(0, {k: 200, c: 18, fn: x => { if (enc) enc.style.opacity = Math.max(0, Math.min(1, x * m.luz)); if (vaso) vaso.hov.x = vaso.hov.t = Math.max(0, x); }});
  const p = new Muelle(0, {k: 620, c: 22, fn: x => { if (pul) pul.style.opacity = Math.max(0, Math.min(1, x)); if (vaso) vaso.hun.x = vaso.hun.t = x; }});
  anima(nodo, {zona, h, p, alPulsar: (x, y, e) => {
    vaso?.pulsa(x, y); alPulsar?.(x, y, e);
    if (onda && !calma.matches) { const o = el('span', {clase: 'onda'}); o.style.left = rem(x - c[0]); o.style.top = rem(y - c[1]); zona.append(o); recorre(620, t => { o.style.transform = `scale(${.1 + t * 1.5})`; o.style.opacity = (1 - t) * .9; }, t => 1 - (1 - t) ** 2.2).then(() => o.remove()); }
  }});
  if (vaso) zona.addEventListener('pointermove', e => { vaso.foco = alLienzo(e); despierta(200); });
  return Object.assign(m, {h, p});
}

/* ---------- foco: un anillo líquido que se funde de un mando a otro ---------- */
export function foco(raiz) {
  const s = $('#foco'), trazos = [...s.children], N = 96; let desde = null, hacia = null, ahora = null, actual = null;
  const pinta = c => { ahora = c; const d = trazo(c); trazos.forEach(t => t.setAttribute('d', d)); };
  const m = new Muelle(1, {k: 240, c: 24, fn: x => { if (desde && hacia) pinta(desde.map(([a, b], i) => [a + (hacia[i][0] - a) * x, b + (hacia[i][1] - b) * x])); }});
  const ver = new Muelle(0, {k: 200, c: 24, fn: x => { s.style.opacity = Math.max(0, Math.min(1, x)); }});
  function forma(n) {
    if (n.contorno) return reparte(n.contorno, N);
    const c = (n.closest('.tubito') && n.matches('input') ? n.parentElement : n).getBoundingClientRect(), k = escala.k, m = 5;
    const x = (c.left - escala.ox + c.width / 2) * k, y = (c.top - escala.oy + c.height / 2) * k, w = c.width * k + 2 * m, h = c.height * k + 2 * m;
    return reparte(n.dataset.redondo ? elipse([x, y], w / 2, h / 2, N) : pastilla([x, y], w, h, Math.min(h / 2, 46)), N);
  }
  const sigue = () => { if (!actual?.isConnected) return; hacia = forma(actual); desde = hacia; pinta(hacia); };
  raiz.addEventListener('focusin', e => {
    if (!manejo.teclado || e.target.matches('#enlace,.busca input')) { actual = null; ver.a(0); return; }
    actual = e.target; const f = forma(actual); desde = ver.x > .1 && ahora ? ahora : f.map(([x, y]) => { const c = caja(f), cx = (c[0] + c[2]) / 2, cy = (c[1] + c[3]) / 2; return [cx + (x - cx) * 1.12, cy + (y - cy) * 1.25]; });
    hacia = f; m.x = 0; m.v = 0; m.t = 0; m.a(1); ver.a(1);
  });
  raiz.addEventListener('focusout', () => setTimeout(() => { if (!raiz.contains(document.activeElement) || document.activeElement === document.body) { actual = null; ver.a(0); } }));
  addEventListener('pointerdown', () => { ver.a(0); }, true);
  raiz.addEventListener('scroll', sigue, true); addEventListener('resize', () => setTimeout(sigue, 60));
  return {sigue};
}

/** Nombres largos: puntos suspensivos y, al pasar por encima, corren hasta el final y vuelven. */
export function nombre(texto = '', tag = 'b') { const n = el(tag, {clase: 'nom'}, el('span', {textContent: texto})); return n; }
export const ponNombre = (n, t) => { const s = n.firstChild; if (s.textContent !== t) { s.textContent = t; quieto(n); } };
const quieto = n => { n.classList.remove('corre'); n.carrera?.cancel(); n.carrera = null; };
export function marquesina(zona) {
  zona.addEventListener('pointerover', e => {
    if (zona.contains(e.relatedTarget)) return;
    for (const n of zona.querySelectorAll('.nom')) {
      const s = n.firstChild, sobra = s.getBoundingClientRect().width - n.getBoundingClientRect().width; if (sobra < 2 || n.carrera) continue;
      n.classList.add('corre'); const ms = 1100 + sobra * 26;
      n.carrera = s.animate([{transform: 'none', offset: 0}, {transform: 'none', offset: 350 / ms}, {transform: `translateX(${-sobra - 8}px)`, offset: .72}, {transform: `translateX(${-sobra - 8}px)`, offset: .86}, {transform: 'none', offset: 1}], {duration: ms, iterations: Infinity, easing: 'cubic-bezier(.45,.05,.35,1)'});
    }
  });
  zona.addEventListener('pointerleave', () => zona.querySelectorAll('.nom.corre').forEach(quieto));
}
export {rem};
