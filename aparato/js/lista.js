// Lista virtualizada: solo existen las filas que se ven, y se curvan un poco como tras un cristal.
import {despierta, calma} from './motor.js';
import {el, icono, cambiaIcono, reloj3, tope, clave} from './util.js';
import {repro} from './reproductor.js';
import {nombre, ponNombre, marquesina, anima, rem, manejo} from './piel.js';

const ALTO = 62;
export class Lista {
  constructor(alElegir) {
    this.nodo = el('div', {clase: 'rollo', role: 'listbox', tabIndex: 0, 'aria-label': 'Canciones'});
    this.filas = []; this.y = this.meta = 0; this.guia = -1; this.alElegir = alElegir; this.viva = true;
    this.pool = Array.from({length: 9}, (_, i) => this.fila(i));
    this.nodo.addEventListener('keydown', e => this.tecla(e));
    this.nodo.addEventListener('blur', () => { this.guia = -1; this.pinta(); });
    this.nodo.addEventListener('focus', () => { if (manejo.teclado && this.guia < 0) { this.guia = tope(Math.ceil(this.y / ALTO), 0, this.filas.length - 1); this.pinta(); } });
  }
  fila(k) {
    const marca = el('span', {clase: 'marca'}, icono('gota')), t = nombre(), s = el('small', {clase: 'nom'}, el('span')), n = el('span', {clase: 'n'}), hilo = el('span', {clase: 'hilo', hidden: true}, el('i')), x = el('button', {clase: 'chico', type: 'button', tabIndex: -1, hidden: true, onclick: e => { e.stopPropagation(); const q = this.filas[f.i]; q?.boton?.fn(q); }}, icono('equis')), f = el('div', {clase: 'fila', role: 'option', id: 'fila' + k + '-' + Math.random().toString(36).slice(2, 7)}, marca, el('span', {clase: 't'}, t, s), n, x, hilo);
    marca.dataset.icono = 'gota'; x.dataset.icono = 'equis'; x.dataset.redondo = 1; anima(x); f.partes = {marca, t, s, n, hilo, x}; f.hidden = true; f.escala = 1;
    anima(f); marquesina(f); f.addEventListener('click', () => { if (f.i != null && this.filas[f.i]) this.alElegir(this.filas[f.i], f.i); });
    this.nodo.append(f); return f;
  }
  get alto() { return this.h ||= 390; }
  get max() { return Math.max(0, this.filas.length * ALTO + 34 - this.alto); }
  pon(filas) { const g = this.filas[this.guia]; this.filas = filas; if (g && filas[this.guia]?.id !== g.id) this.guia = filas.findIndex(f => f.id === g.id); this.meta = tope(this.meta, 0, this.max); if (this.y > this.max) this.y = this.max; this.pinta(true); }
  mide() { const r = this.nodo.clientHeight, u = this.nodo.getBoundingClientRect(); if (r) { this.h = r * this.k; } return u; }
  ve(y, ya = false) { this.meta = tope(y, 0, this.max); if (ya || calma.matches) this.y = this.meta; despierta(60); this.pinta(); }
  centra(i, ya) { this.ve(i * ALTO + ALTO / 2 + 17 - this.alto / 2, ya); }
  asoma(i) { const a = i * ALTO + 17; if (a - 20 < this.meta) this.ve(a - 40); else if (a + ALTO + 20 > this.meta + this.alto) this.ve(a + ALTO + 40 - this.alto); }
  tecla(e) {
    const n = this.filas.length, pag = Math.floor(this.alto / ALTO) - 1; if (!n) return;
    const d = {ArrowDown: 1, ArrowUp: -1, PageDown: pag, PageUp: -pag, Home: -n, End: n}[e.key];
    if (d) { manejo.teclado = true; this.guia = tope((this.guia < 0 ? (d > 0 ? -1 : n) : this.guia) + d, 0, n - 1); this.asoma(this.guia); this.pinta(); }
    else if (this.guia >= 0 && (e.key === 'Enter' || e.key === ' ' && manejo.teclado)) { const f = this.filas[this.guia]; if (f) this.alElegir(f, this.guia); }
    else if (this.guia >= 0 && e.key === 'Delete' && this.filas[this.guia]?.boton?.icono === 'equis') { const f = this.filas[this.guia]; f.boton.fn(f); }
    else return;
    e.preventDefault(); e.stopPropagation();
  }
  paso(dt) { if (Math.abs(this.meta - this.y) < .2) { if (this.y !== this.meta) { this.y = this.meta; this.pinta(); } return false; } this.y += (this.meta - this.y) * (1 - Math.exp(-dt * 17)); this.pinta(); return true; }
  pinta(todo) {
    const a = Math.max(0, Math.floor((this.y - 17 - ALTO) / ALTO)), H = this.alto, suena = repro.empezado || repro.pista ? clave(repro.pista) : null; let activa = '';
    for (let k = 0; k < this.pool.length; k++) {
      const i = a + k, f = this.pool[i % this.pool.length], s = this.filas[i];
      if (!s) { f.hidden = true; f.i = null; continue; }
      if (f.i !== i || todo || f.s !== s) { if (f.i !== i) f.s = null; f.i = i; f.hidden = false; this.llena(f, s, i); }
      const y = i * ALTO + 17 - this.y, u = (y + ALTO / 2) / H * 2 - 1, e = 1 - .05 * u * u;
      f.style.transform = `translate3d(0, ${rem(y - u * 3)}, 0) scale(${e.toFixed(4)})`;
      const son = suena && s.st === 'ok' && clave(s) === suena; if (f.dataset.suena !== (son ? 'si' : 'no')) { f.dataset.suena = son ? 'si' : 'no'; this.marca(f, s, son); }
      const g = i === this.guia; f.classList.toggle('guia', g); f.setAttribute('aria-selected', !!son); if (g) activa = f.id;
    }
    activa ? this.nodo.setAttribute('aria-activedescendant', activa) : this.nodo.removeAttribute('aria-activedescendant');
    this.alMover?.();
  }
  marca(f, s, son) {
    const m = f.partes.marca; if (son) { if (m.dataset.icono !== 'son') { m.dataset.icono = 'son'; m.replaceChildren(el('span', {clase: 'barras'}, el('i'), el('i'), el('i'))); } return; }
    if (m.dataset.icono === 'son') { m.replaceChildren(); m.dataset.icono = ''; }
    cambiaIcono(m, {ok: 'gota', falta: 'gotahueca', baja: 'abajo', espera: 'gotahueca', fallo: 'fallo'}[s.st]);
  }
  llena(f, s, i) {
    const {t, s: sub, n, hilo, x} = f.partes, b = s.boton; f.s = s; f.dataset.st = s.st; ponNombre(t, s.title || 'Sin título');
    x.hidden = !b; if (b) { cambiaIcono(x, b.icono); x.title = b.texto; x.setAttribute('aria-label', `${b.texto} ${s.title}`); }
    ponNombre(sub, s.sub != null ? s.sub : s.st === 'fallo' ? s.error || 'No se ha podido descargar.' : s.st === 'baja' && s.prepara ? 'Preparando el archivo' : s.st === 'espera' ? s.busca ? 'Buscando la misma canción' : 'Empieza en unos segundos' : [s.de, s.artist].filter(Boolean).join(', ') || ' ');
    n.textContent = s.der != null ? s.der : s.st === 'baja' ? `${Math.round(s.pct)} %` : s.st === 'fallo' ? '' : reloj3(s.duration) || '';
    hilo.hidden = s.avance == null && s.st !== 'baja'; if (!hilo.hidden) hilo.firstChild.style.transform = `scaleX(${(s.avance ?? s.pct) / 100})`;
    f.setAttribute('aria-setsize', this.filas.length); f.setAttribute('aria-posinset', i + 1); f.dataset.suena = '';
    f.setAttribute('aria-label', s.sub != null ? [s.title, s.sub, s.der].filter(Boolean).join(', ') : `${s.title}${s.artist ? ', ' + s.artist : ''}${{ok: '', falta: ', sin descargar', baja: `, bajando, ${Math.round(s.pct)} %`, espera: ', en espera', fallo: ', ' + s.error}[s.st]}`);
  }
  late(t, fuerza) { for (const f of this.pool) if (f.dataset.suena === 'si') { const b = f.partes.marca.querySelectorAll('i'); b.forEach((q, i) => { q.style.transform = `scaleY(${repro.sonando ? (.25 + .75 * Math.abs(Math.sin(t * (5.1 + i * 1.7) + i * 1.9)) * (.45 + fuerza * .7)).toFixed(3) : .25})`; }); } }
}
