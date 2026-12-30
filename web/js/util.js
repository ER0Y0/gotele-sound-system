export const $ = (s, en = document) => en.querySelector(s);
/** Crea un nodo. Los textos entran siempre como texto: los nombres de YouTube no son de fiar. */
export function el(tag, props = {}, ...hijos) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (v == null) continue;
    if (k === 'clase') n.className = v;
    else if (k.startsWith('on')) n.addEventListener(k.slice(2), v);
    else if (k in n && !k.includes('-') && k !== 'list' && k !== 'role') n[k] = v;
    else n.setAttribute(k, v);
  }
  n.append(...hijos.flat().filter(h => h != null && h !== false));
  return n;
}
const SVG = 'http://www.w3.org/2000/svg';
export function svg(tag, props = {}, ...hijos) {
  const n = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(props)) n.setAttribute(k, v);
  n.append(...hijos);
  return n;
}
// Iconos en una caja de 24, de trazo redondo como una gota
const TRAZOS = {
  play: '<path class="lleno" d="M8 5.6c0-1.3 1.4-2.1 2.5-1.4l8.9 5.9c1 .7 1 2.1 0 2.8l-8.9 5.9C9.4 19.5 8 18.7 8 17.400z"/>',
  pausa: '<rect class="lleno" x="6.3" y="4.5" width="4.2" height="15" rx="2.1"/><rect class="lleno" x="13.5" y="4.5" width="4.2" height="15" rx="2.1"/>',
  anterior: '<path class="lleno" d="M18.5 6.700v10.600c0 1.2-1.3 1.9-2.3 1.200l-7.6-5.300c-.8-.6-.8-1.8 0-2.400l7.6-5.300c1-.7 2.3 0 2.3 1.200z"/><rect class="lleno" x="4.6" y="5.2" width="2.9" height="13.6" rx="1.45"/>',
  siguiente: '<path class="lleno" d="M5.5 6.700v10.600c0 1.2 1.3 1.9 2.3 1.200l7.6-5.300c.8-.6.8-1.8 0-2.400L7.8 5.500c-1-.7-2.3 0-2.3 1.200z"/><rect class="lleno" x="16.5" y="5.2" width="2.9" height="13.6" rx="1.45"/>',
  aleatorio: '<path d="M3.5 7.500h2.600c5 0 6 9 11 9h3M3.5 16.500h2.600c1.6 0 2.7-.9 3.7-2.200M13 9.700c1-1.3 2.2-2.2 4.1-2.200h3M17.8 4.800l2.7 2.7-2.7 2.700M17.8 13.800l2.7 2.7-2.7 2.7"/>',
  repetir: '<path d="M4 11.500V10a3.5 3.5 0 0 1 3.5-3.500h12M16.8 3.700l2.8 2.8-2.8 2.800M20 12.500V14a3.5 3.5 0 0 1-3.5 3.500h-12M7.2 20.300l-2.8-2.8 2.8-2.8"/>',
  repetir1: '<path d="M4 11.500V10a3.5 3.5 0 0 1 3.5-3.500h12M16.8 3.700l2.8 2.8-2.8 2.800M20 12.500V14a3.5 3.5 0 0 1-3.5 3.500h-12M7.2 20.300l-2.8-2.8 2.8-2.800M11 10.700l1.5-1v5"/>',
  lupa: '<circle cx="10.5" cy="10.5" r="6"/><path d="M15 15l5 5"/>',
  equis: '<path d="M6.5 6.500l11 11M17.5 6.500l-11 11"/>',
  raya: '<path d="M6 12.500h12"/>',
  volver: '<path d="M14.5 5.500L8 12l6.5 6.5"/>',
  sigue: '<path d="M9.5 5.500L16 12l-6.500 6.500"/>',
  arriba: '<path d="M5.5 14.500L12 8l6.5 6.5"/>',
  abajo: '<path d="M5.5 9.500L12 16l6.5-6.5"/>',
  grande: '<path d="M14 4.500h5.500V10M10 19.500H4.500V14M19 5l-6 6M5 19l6-6"/>',
  chico: '<path d="M19.5 10H14V4.500M4.5 14H10v5.500M14.5 9.500L20 4M9.5 14.500L4 20"/>',
  altavoz: '<path class="lleno" d="M4 10.200c0-.7.5-1.2 1.2-1.200H8l4-3.600c.6-.6 1.6-.1 1.6.7v11.800c0 .8-1 1.3-1.6.7L8 15H5.200c-.7 0-1.2-.5-1.2-1.200z"/>',
  mudo: '<path class="lleno" d="M4 10.200c0-.7.5-1.2 1.2-1.200H8l4-3.600c.6-.6 1.6-.1 1.6.7v11.800c0 .8-1 1.3-1.6.7L8 15H5.200c-.7 0-1.2-.5-1.2-1.200z"/><path d="M16.8 9.500l4.5 5M21.3 9.500l-4.5 5"/>',
  gota: '<path class="lleno" d="M12 3.500c2.6 3.7 5.6 6.7 5.6 10.200a5.6 5.6 0 0 1-11.2 0c0-3.5 3-6.5 5.6-10.200z"/>',
  gotahueca: '<path d="M12 4.500c2.3 3.3 4.9 5.9 4.9 9.200a4.9 4.9 0 0 1-9.8 0c0-3.3 2.6-5.9 4.9-9.200z"/>',
  fallo: '<path d="M12 5.500v8"/><circle class="lleno" cx="12" cy="18.2" r="1.6"/>',
  otra: '<path d="M19 12a7 7 0 1 1-2.2-5.100M19.5 3.500v4.300h-4.3"/>',
};
/** Los trazos son constantes de este archivo: es el único sitio donde se usa innerHTML. */
export function icono(nombre) {
  const s = svg('svg', {viewBox: '0 0 24 24', class: 'icono', 'aria-hidden': 'true'});
  s.innerHTML = TRAZOS[nombre];
  return s;
}
export function cambiaIcono(nodo, nombre) {
  const viejo = $('.icono', nodo);
  if (nodo.dataset.icono === nombre) return;
  nodo.dataset.icono = nombre;
  viejo ? viejo.replaceWith(icono(nombre)) : nodo.prepend(icono(nombre));
}

export const plural = (n, uno, varios) => `${n.toLocaleString('es')} ${n === 1 ? uno : varios}`;
export const reloj3 = s => {
  if (!Number.isFinite(s) || s < 0) return '';
  s = Math.floor(s); const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), r = String(s % 60).padStart(2, '0');
  return h ? `${h}:${String(m).padStart(2, '0')}:${r}` : `${m}:${r}`;
};
export function dura(s) {
  const m = Math.round(s / 60), h = Math.floor(m / 60);
  return h ? `${h} h${m % 60 ? ` ${m % 60} min` : ''}` : `${Math.max(m, 1)} min`;
}
export const pesa = b => b >= 1e9 ? `${(b / 1e9).toLocaleString('es', {maximumFractionDigits: 1})} GB` : `${Math.max(1, Math.round(b / 1e6)).toLocaleString('es')} MB`;
export const llano = s => (s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
export const tope = (x, a, b) => Math.min(b, Math.max(a, x));
export const suave = (a, b, x) => { const t = tope((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
export const clave = c => c && `${c.key}/${c.id}`;

const ENLACE = /(?:https?:\/\/)?(?:(?:www|m|music)\.)?(?:youtube\.com|youtu\.be)\/[^\s"'<>]+?(?=https?:\/\/|[\s"'<>]|$)/gi;
/** Todos los enlaces de YouTube de un texto, aunque vayan con títulos, comas o pegados unos a otros. */
export const enlacesEn = texto => (String(texto || '').match(ENLACE) || []).map(u => u.replace(/[).,;:!\]}*]+$/, ''));

export const SIN_SERVIDOR = 'Gotele se ha parado por dentro. Ciérralo y ábrelo otra vez.';
export class Fallo extends Error {}
export async function pide(ruta) {
  let r;
  try { r = await fetch('/api/' + ruta); } catch { throw new Fallo(SIN_SERVIDOR); }
  if (!r.ok) throw new Fallo((await r.json().catch(() => ({}))).error || 'No se ha podido completar.');
  return r.json();
}
export async function manda(ruta, datos = {}) {
  let r;
  try {
    r = await fetch('/api/' + ruta, {method: 'POST', headers: {'X-Musica': '1', 'Content-Type': 'application/json'}, body: JSON.stringify(datos)});
  } catch { throw new Fallo(SIN_SERVIDOR); }
  const cuerpo = await r.json().catch(() => ({}));
  if (!r.ok) throw new Fallo(cuerpo.error || 'No se ha podido completar.');
  return cuerpo;
}
export const recuerda = {
  lee(k, otro) { try { const v = JSON.parse(localStorage.getItem('gota.' + k)); return v ?? otro; } catch { return otro; } },
  pon(k, v) { try { localStorage.setItem('gota.' + k, JSON.stringify(v)); } catch {} },
};
