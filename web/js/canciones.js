// La lente de canciones: aquí se abre todo lo que lleva texto. Cada vista entra y sale con el agua.
import {Muelle, cadaCuadro, despierta, recorre, sigue, calma} from './motor.js';
import {$, el, icono, tope, plural, dura, reloj3, pesa, llano, clave, manda, Fallo, recuerda} from './util.js';
import {deYoutube, estado, oye, emite, grupo, filas, tareaDe, nivelDe, cuenta, vivos, ahora, resumen, sondea, sabidas, VIVO, haz, configura, biblioteca, titulos} from './estado.js';
import {ponTodo, repro, pon, alterna} from './reproductor.js';
import {anima, pieza, alLienzo, coloca, rem, nombre, ponNombre, marquesina, escala, manejo} from './piel.js';
import {Lista} from './lista.js';

export const boton = (texto, fn, clase = '') => { const b = el('button', {clase: 'boton ' + clase, type: 'button', textContent: texto, onclick: e => { if (b.getAttribute('aria-disabled') !== 'true') fn(e, b); }}); anima(b); return b; };
const chico = (ic, texto, fn) => { const b = el('button', {clase: 'chico', type: 'button', 'aria-label': texto, title: texto, onclick: fn}, icono(ic)); b.dataset.redondo = 1; anima(b); return b; };
/** Selector con la gota que se estira de una opción a otra. */
export function tubito(etiqueta, opciones, valor, alCambiar) {
  const id = 't' + Math.random().toString(36).slice(2, 8), gota = el('i'), n = opciones.length, t = el('div', {clase: 'tubito', role: 'radiogroup', 'aria-label': etiqueta}, gota); let i0 = opciones.findIndex(o => o[0] === valor);
  const pinta = () => { const a = Math.min(A.x, B.x), b = Math.max(A.x, B.x); gota.style.left = `calc(.05rem + (100% - .1rem) * ${a / n})`; gota.style.width = `calc((100% - .1rem) * ${(b - a + 1) / n})`; gota.style.scale = `1 ${1 - Math.min(.3, (b - a) * .28)}`; };
  const A = new Muelle(i0, {k: 330, c: 24, fn: () => pinta()}), B = new Muelle(i0, {k: 150, c: 18, fn: () => pinta()}); pinta();
  opciones.forEach(([v, texto], i) => t.append(el('label', {}, el('input', {type: 'radio', name: id, value: String(v), checked: v === valor, onchange: () => { A.a(i); B.a(i); alCambiar(v); }}), el('span', {textContent: texto}))));
  t.pon = v => { const i = opciones.findIndex(o => o[0] === v); if (i < 0) return; A.a(i); B.a(i); t.querySelectorAll('input')[i].checked = true; };
  return t;
}

export function canciones(geo, liquido, ventana) {
  const raiz = $('#canciones'), sitio = $('#vistas'), v = liquido.canciones, [X0, Y0, X1, Y1] = v.caja; coloca(raiz, ...v.caja);
  let actual = null, pila = [], turno = 0;

  /* ---------- carril ---------- */
  const carril = $('#carril'), bola = $('#bola'), via = $('.via', carril), cuentas = $('#cuentas'), eje = geo.carril.eje; let P = null, agarrada = false, rail = new Muelle(0, {k: 420, c: 30, fn: pintaBola}), pc = null;
  const enEje = f => { const q = tope(f, 0, 1) * (eje.length - 1), i = Math.min(Math.floor(q), eje.length - 2), r = q - i; return [eje[i][0] + (eje[i + 1][0] - eje[i][0]) * r, eje[i][1] + (eje[i + 1][1] - eje[i][1]) * r]; };
  function pintaBola() { if (!P) return; const [x, y] = enEje(rail.x); bola.style.transform = `translate(${rem(x - P.ax)}, ${rem(y - P.ay)}) scale(${agarrada ? 1.08 : 1})`; }
  pieza(geo, 'bola').then(p => { if (!p) return; P = p; bola.src = p.src; bola.style.width = rem(p.w); bola.style.height = rem(p.h); pintaBola(); });
  pieza(geo, 'cuenta').then(p => { pc = p; fallosEnCarril(); });
  { const ys = eje.map(p => p[1]), xs = eje.map(p => p[0]); coloca(via, Math.min(...xs) - 26, Math.min(...ys) - 30, Math.max(...xs) + 26, Math.max(...ys) + 30); }
  const des = () => actual?.des, fraccion = y => tope((y - eje[0][1]) / (eje.at(-1)[1] - eje[0][1]), 0, 1);
  function agarra(e) { const d = des(); if (!d || d.max() <= 0 || e.button) return; e.preventDefault(); agarrada = true; const [, y] = alLienzo(e), salto = e.currentTarget === bola ? y - enEje(rail.x)[1] : 0; carril.setPointerCapture(e.pointerId);
    const mueve = e => d.pon(fraccion(alLienzo(e)[1] - salto) * d.max(), e.type === 'pointermove'); mueve(e);
    const suelta = () => { agarrada = false; carril.removeEventListener('pointermove', mueve); pintaBola(); }; carril.addEventListener('pointermove', mueve); carril.addEventListener('pointerup', suelta, {once: true}); carril.addEventListener('pointercancel', suelta, {once: true}); }
  via.addEventListener('pointerdown', agarra); bola.addEventListener('pointerdown', agarra);
  carril.addEventListener('wheel', e => actual?.rueda ? actual.rueda(e) : actual?.des?.pon(actual.des.pos() + e.deltaY * escala.k * .5), {passive: true});
  function mideCarril() { const d = des(), m = d ? d.max() : 0; carril.classList.toggle('quieto', m <= 0); const f = m > 0 ? d.pos() / m : 0; if (agarrada || calma.matches) rail.ya(f); else rail.a(f); }
  function fallosEnCarril() {
    const l = actual?.lista, n = l?.filas.length || 0, malas = []; if (l && !actual.buscando) l.filas.forEach((f, i) => f.st === 'fallo' && malas.push(i));
    const firma = malas.map(i => i + l.filas[i].id).join() + '/' + n + !!pc; if (cuentas.firma === firma) return; cuentas.firma = firma;
    // los que caerían unos encima de otros comparten cuenta: cada clic lleva al siguiente
    const grupos = []; for (const i of malas) { const p = enEje(n > 1 ? i / (n - 1) : 0), g = grupos.at(-1); if (g && Math.hypot(p[0] - g.p[0], p[1] - g.p[1]) < 36) g.i.push(i); else grupos.push({p, i: [i]}); }
    cuentas.replaceChildren(...grupos.map(g => {
      const [x, y] = g.p, t = g.i.length > 1 ? `${g.i.length} fallos` : `Fallo: ${l.filas[g.i[0]].title}`; let va = -1; const ids = g.i.map(i => l.filas[i].id);
      const b = el('button', {'aria-label': t, title: t, tabIndex: -1, onclick: () => { va = (va + 1) % ids.length; const i = l.filas.findIndex(f => f.id === ids[va]); if (i < 0) return; l.centra(i); l.guia = i; l.pinta(); }}), w = pc?.w || 34, h = pc?.h || 34, ax = pc?.ax ?? 17, ay = pc?.ay ?? 17;
      coloca(b, x - ax, y - ay, x - ax + w, y - ay + h); if (pc) b.style.backgroundImage = `url(${pc.src})`; else { b.style.background = 'var(--coral-vivo)'; b.style.borderRadius = '50%'; } return b;
    }));
  }

  /* ---------- transición: el agua baja llevándose lo que había y sube con lo nuevo ---------- */
  const alto = Y1 - Y0; v.nivel.fn = null;
  function moja(nodo, x) {                              // recorta la vista por la superficie, con sus olas
    if (x >= 1) { nodo.style.clipPath = ''; return; } const y = alto * (1 - x), h = v.onda.h, p = ['100% 100%', '0% 100%'];
    for (let i = 0; i < 25; i++) p.push(`${(i / 24 * 100).toFixed(1)}% ${((y - h[Math.min(95, i * 4)]) / alto * 100).toFixed(2)}%`); nodo.style.clipPath = `polygon(${p.join(',')})`;
  }
  async function cambia(nueva) {
    const yo = ++turno, vieja = actual; actual = nueva; const hay = vieja && vieja.nodo.isConnected; if (vieja?.sale) vieja.sale();
    emite('vista', nueva); mideCarril(); fallosEnCarril();
    if (hay && !calma.matches) { vieja.nodo.inert = true; const x0 = Math.min(1, v.nivel.x); v.onda.toca(.3, -120, 9); v.onda.toca(.75, 90, 8); await recorre(190, t => { if (yo !== turno) return; const x = x0 * (1 - t); v.nivel.ya(Math.max(.0, x)); moja(vieja.nodo, x); }, t => t * t); }
    if (yo !== turno) { return; }
    [...sitio.children].forEach(n => n !== nueva.nodo && n.remove()); if (!nueva.nodo.isConnected) sitio.append(nueva.nodo); nueva.nodo.inert = false; nueva.entra?.(); mideCarril(); fallosEnCarril();
    v.onda.toca(.2, 130, 7); v.onda.toca(.62, -150, 9); 
    await recorre(420, t => { if (yo !== turno) return; v.nivel.ya(t); moja(nueva.nodo, t); }, t => 1 - (1 - t) ** 2.4); if (yo === turno) moja(nueva.nodo, 1);
  }
  const VISTAS = {};
  /** Abre una vista. «atrás» vuelve a la anterior; las preguntas y el enlace no se quedan en el camino. */
  function abre(que, datos = {}) {
    if (actual?.que === que && actual.mismo?.(datos)) return actual;
    if (actual && !['enlace', 'enlaces', 'cerrar', 'bienvenida', 'parada', 'apagada'].includes(actual.que) && !(actual.que === que)) pila.push([actual.que, actual.datos]); if (pila.length > 12) pila.shift();
    const teclado = manejo.teclado, n = VISTAS[que](datos); n.que = que; n.datos = datos; n.nodo.classList.add('vista'); calla(); cambia(n).then(() => { if (teclado && actual === n && !n.nodo.contains(document.activeElement)) n.nodo.querySelector('.rollo, input:checked, button:not([disabled])')?.focus({focusVisible: true}); });
    return n;
  }
  const inicio = () => { const g = grupo(recuerda.lee('lista', null)) || grupo(repro.lista) || estado.grupos[0]; return g ? ['lista', {id: g.id}] : ['vacia', {}]; };
  function vuelve() { let q; do { q = pila.pop(); } while (q && (q[0] === 'lista' && !grupo(q[1].id) || q[0] === actual?.que && q[0] !== 'lista' || q[0] === 'tarea' && !estado.jobs.some(j => j.id === q[1].id) || q[0] === 'vacia' && estado.grupos.length)); q ||= inicio(); if (actual?.que === q[0] && actual.datos.id === q[1].id) return false; const p = [...pila]; abre(...q); pila = p; return true; }
  const cabeza = (t, ...mas) => el('div', {clase: 'cabeza'}, el('h2', {textContent: t}), ...mas);
  const nativa = c => { c.addEventListener('scroll', mideCarril); return {pos: () => c.scrollTop, max: () => c.scrollHeight - c.clientHeight, pon: y => { c.scrollTop = y; }}; };
  const pie = (...b) => el('div', {clase: 'pie'}, ...b);

  const botonAzar = lista => { const b = boton('Aleatorio', () => ponTodo(lista()), 'lima azar'); b.prepend(icono('aleatorio')); b.title = 'Escuchar toda la lista en orden aleatorio'; return b; };

  /* ---------- una lista ---------- */
  VISTAS.lista = datos => {
    const id = datos.id, tit = nombre('', 'h2'), txt = el('span'), lupa = chico('lupa', 'Buscar una canción (Ctrl+F)', () => busca(true)), azar = botonAzar(() => id), sub = el('div', {clase: 'sub'}, txt, azar, lupa), campo = el('input', {type: 'text', 'aria-label': 'Buscar una canción', placeholder: 'Título o artista', spellcheck: false}), buscador = el('div', {clase: 'busca', hidden: true}, icono('lupa'), campo, chico('equis', 'Cerrar la búsqueda', () => busca(false)));
    const l = new Lista(elige), nada = el('p', {clase: 'nada', hidden: true}), abajo = pie(), nodo = el('div', {clase: 'lista'}, el('div', {clase: 'cabeza'}, tit), sub, buscador, l.nodo, nada, abajo); marquesina(nodo.firstChild); l.k = escala.k;
    const yo = {nodo, lista: l, des: {pos: () => l.y, max: () => l.max, pon: (y, ya) => l.ve(y, ya)}, buscando: false, mismo: d => d.id === id && (ir(d), true), busca: () => busca(true),
      rueda: e => l.ve(l.meta + (e.deltaMode ? e.deltaY * 62 : e.deltaY * 1.25)), actualiza: dibuja, entra: () => { l.mide(); dibuja(); ir(datos, true); }, esc: () => yo.buscando && (busca(false), true)};
    nodo.addEventListener('wheel', e => yo.rueda(e), {passive: true}); l.alMover = mideCarril; let ritmo = null, firma = '';
    function ir(d, ya) { let i = d.a ? l.filas.findIndex(f => f.id === d.a) : d.bajando ? l.filas.findIndex(f => f.st === 'baja' || f.st === 'espera') : -1; if (i < 0 && ya) i = l.filas.findIndex(f => clave(f) === clave(repro.pista) && f.have); if (i < 0 && ya) i = l.filas.findIndex(f => f.st === 'baja' || f.st === 'espera'); if (i >= 0) l.centra(i, ya); datos.a = datos.bajando = null; }
    function busca(si) { if (yo.buscando === si) { if (si) campo.select(); return; } yo.buscando = si; buscador.hidden = !si; sub.hidden = si; campo.value = ''; if (si) campo.focus(); else if (document.activeElement === campo || document.activeElement === document.body) l.nodo.focus({focusVisible: false}); l.guia = -1; dibuja(); if (!si) ir({}, true); else l.ve(0, true); }
    campo.addEventListener('input', () => { l.guia = -1; dibuja(); l.ve(0, true); });
    campo.addEventListener('keydown', e => { if (e.key === 'Enter' && l.filas.length) { e.preventDefault(); elige(l.filas[Math.max(0, l.guia)]); } else if (e.key === 'ArrowDown' || e.key === 'ArrowUp') l.tecla(e); });
    function dibuja() {
      const g = grupo(id); if (!g) return; const n = nivelDe(g), j = tareaDe(g), vivo = j && VIVO.includes(j.status), palabra = g.kind === 'video' ? ['vídeo', 'vídeos'] : ['canción', 'canciones']; ponNombre(tit, g.title); let fs = filas(g);
      if (yo.buscando && campo.value.trim()) {
        const q = llano(campo.value).split(/\s+/).filter(Boolean), va = s => { const t = llano(s.title + ' ' + s.artist); return q.every(p => t.includes(p)); }; fs = fs.filter(va);
        for (const o of estado.grupos) if (o !== g) fs.push(...filas(o).filter(s => s.have && va(s)).map(s => ({...s, de: 'En ' + o.title, lista: o.id})));
      }
      l.nodo.setAttribute('aria-label', g.title); l.pon(fs); nada.hidden = !!fs.length; if (!fs.length) nada.textContent = yo.buscando ? 'No hay ninguna canción con ese nombre.' : 'Esta lista no tiene canciones.';
      txt.textContent = n.have < n.count ? `${n.have} de ${n.count}` : plural(n.have, ...palabra); const cortada = j?.status === 'blocked'; if (cortada) txt.textContent = `${n.have} de ${n.count}, ${deYoutube(j) ? 'parada por YouTube' : 'detenida'}`; txt.className = cortada ? 'mal' : ''; txt.title = cortada ? j.message : g.format ? 'En ' + g.format.toUpperCase() : ''; azar.classList.toggle('corto', cortada); azar.hidden = n.have < 2;
      const faltan = n.count - n.have; let que = g.kind !== 'playlist' ? '' : vivo ? 'vivo' : j && (j.status === 'blocked' || j.status === 'cancelled') && faltan ? 'seguir' : faltan ? 'faltan' : 'nuevas';
      let texto = {vivo: '', seguir: 'Seguir descargando', faltan: faltan === 1 ? 'Descargar la que falta' : 'Descargar las que faltan', nuevas: 'Buscar canciones nuevas'}[que] ?? '';
      if (que === 'vivo') { const c = cuenta(j), hechas = j.items.filter(i => i.status === 'done').length; ritmo ||= {t: Date.now(), n: hechas}; const m = hechas - ritmo.n; texto = j.status === 'queued' ? 'En cola' : !j.items.length ? 'Buscando las canciones' : m >= 3 ? `Quedan ${c.faltan}, unos ${dura((Date.now() - ritmo.t) / 1000 / m * c.faltan)}` : `Quedan ${c.faltan} por bajar`; }
      if (que !== 'vivo' || j.status === 'queued') ritmo = null;
      if (firma !== que + texto) { firma = que + texto; if (que === 'vivo') abajo.replaceChildren(el('span', {textContent: texto, clase: 'cuenta'})); else if (!que) abajo.replaceChildren(); else { const h = abajo.contains(document.activeElement); abajo.replaceChildren(boton(texto, async (e, b) => { b.setAttribute('aria-disabled', true); try { if (que === 'seguir') await haz('retry', {id: j.id}); else { const r = await haz('sync', {id}); if (que === 'nuevas') emite('buscanuevas', r.ids); } firma = ''; dibuja(); } catch (x) { aviso(x.message, {mal: true}); b.setAttribute('aria-disabled', false); } })); if (h) abajo.firstChild.focus(); } }
      fallosEnCarril(); mideCarril(); recuerda.pon('lista', id);
    }
    function elige(f) {
      if (f.st === 'ok') { if (clave(f) === clave(repro.pista) && repro.empezado) alterna(); else pon(f, f.lista || id); return; }
      if (f.st === 'fallo') { const j = tareaDe(grupo(id)); aviso(`${f.title}. ${f.error}`, {mal: true, ms: 9000, accion: VIVO.includes(j?.status) ? null : ['Reintentar', () => haz('retry', {id: j.id}).catch(x => aviso(x.message, {mal: true}))]}); return; }
      if (f.st === 'falta') { const vivo = VIVO.includes(tareaDe(grupo(id))?.status); aviso(vivo ? 'Esta canción aún no ha llegado. Se bajará cuando le toque.' : 'Esta canción no está descargada.', {accion: vivo ? null : ['Descargar lo que falta', () => haz('sync', {id}).catch(x => aviso(x.message, {mal: true}))]}); }
    }
    return yo;
  };
  VISTAS.vacia = () => ({nodo: el('div', {}, el('div', {clase: 'centro'}, el('h3', {textContent: 'Aún no tienes canciones'}), el('p', {textContent: 'Copia uno o varios enlaces de YouTube, de canciones o de playlists, y pulsa Pegar enlace.'}), el('p', {textContent: 'También puedes arrastrarlo encima de Gotele.'})))});

  /* ---------- enlace encontrado ---------- */
  VISTAS.enlace = datos => {
    const nodo = el('div'), centro = el('div', {clase: 'centro'}), abajo = pie(); nodo.append(cabeza(''), centro, abajo); const titulo = $('h2', nodo); let alcance = 'una', formato = () => {};
    const yo = {nodo, esc: () => (vuelve(), true), mismo: () => false};
    yo.buscando = () => { titulo.textContent = 'Buscando en YouTube'; const b = el('div', {clase: 'burbujas espera'}, el('span'), el('span'), el('span')); b.childNodes.forEach((s, i) => calma.matches || s.animate([{transform: 'translateY(.18rem) scale(.62)'}, {transform: 'translateY(-.22rem) scale(.86)'}], {duration: 620, delay: i * 150, iterations: Infinity, direction: 'alternate', easing: 'cubic-bezier(.45,.05,.55,.95)'})); centro.replaceChildren(b, el('p', {textContent: 'Las playlists largas tardan un poco más.'})); abajo.replaceChildren(boton('Cancelar', () => vuelve())); };
    yo.mal = (t, otra) => { titulo.textContent = 'No se ha podido abrir'; centro.replaceChildren(el('p', {clase: 'mal', textContent: t})); if (/privad/i.test(t)) centro.append(el('p', {textContent: /v[ií]deo/i.test(t) ? 'Si es tuyo, ponlo como «Oculto» en YouTube y vuelve a pegar el enlace.' : 'Si es tuya, ponla como «Oculta» en YouTube y vuelve a pegar el enlace.'})); abajo.replaceChildren(otra ? boton('Probar otra vez', otra) : boton('Escribir otro', () => emite('escribe')), boton('Volver', () => vuelve())); v.onda.toca(.5, 160, 12); };
    yo.hay = (url, h) => {
      const mini = id => el('span', {}, el('img', {src: `https://i.ytimg.com/vi/${encodeURIComponent(id)}/mqdefault.jpg`, alt: '', onerror: e => e.target.remove()})), fotos = el('div', {clase: 'burbujas'}), t = el('h3'), info = el('p'), libre = el('p', {clase: 'mal', hidden: true}), dos = h.list && h.single; alcance = h.list && !dos ? 'todas' : 'una';
      const bajar = boton('Descargar', async (e, b) => { b.setAttribute('aria-disabled', true); try { const r = await haz('jobs', {url, format: estado.formato, scope: alcance === 'todas' ? 'list' : 'one'}); titulos.set(r.id, alcance === 'todas' ? h.list?.title : h.single?.title); emite('descarga', alcance === 'todas' ? 'todo' : 'sueltas'); } catch (x) { aviso(x.message, {mal: true}); b.setAttribute('aria-disabled', false); } }, 'lima');
      formato = () => {
        const todas = alcance === 'todas', q = todas ? h.list : h.single, bytes = q.seconds * h.bitrate[estado.formato] * 125, hueco = h.free[estado.formato], falta = hueco == null, lleno = falta || bytes > hueco * .9; titulo.textContent = todas ? 'Playlist' : estado.formato === 'mp4' ? 'Vídeo' : 'Canción'; t.textContent = q.title;
        info.textContent = `${todas ? plural(q.count, 'canción', 'canciones') + ', ' : q.channel ? q.channel + ', ' : ''}${q.seconds ? dura(q.seconds) + (bytes ? `, unos ${pesa(bytes)}` : '') : 'en directo o sin duración'} en ${estado.formato.toUpperCase()}`;
        libre.hidden = !lleno; if (lleno) libre.textContent = falta ? 'No encuentro el disco donde se guarda. Conéctalo o elige otra carpeta en Ajustes.' : `No cabe en el disco: quedan ${pesa(hueco)} libres.`;
        const ids = todas ? h.list.covers.slice(0, 3) : [h.video], f = ids.join(); if (fotos.f !== f) { fotos.f = f; fotos.replaceChildren(...ids.map(mini)); }
      };
      centro.replaceChildren(fotos, t, info, libre); if (h.single?.gone) centro.append(el('p', {textContent: 'Ese vídeo ya no se puede abrir. Gotele buscará la misma canción en otro.'})); if (dos) { centro.append(tubito('Qué descargar', [['una', 'Solo esta'], ['todas', `Las ${h.list.count}`]], alcance, x => { alcance = x; formato(); })); centro.lastChild.style.width = '3.4rem'; }
      formato(); abajo.replaceChildren(bajar, chico('equis', 'Descartar este enlace', () => vuelve())); if (calma.matches) return; fotos.childNodes.forEach((s, i) => s.animate([{transform: 'translateY(.9rem) scale(.3)'}, {transform: 'none'}], {duration: 520, delay: i * 80, fill: 'backwards', easing: 'cubic-bezier(.2,1.5,.4,1)'}));
    };
    yo.actualiza = () => formato(); return yo;
  };

  /* ---------- varios enlaces de golpe ---------- */
  VISTAS.enlaces = datos => {
    const l = new Lista(f => { if (f.st === 'fallo') aviso(f.error, {mal: true, accion: ['Reintentar', () => otra([f.de])]}); }), info = el('p'), abajo = pie(), nada = el('p', {clase: 'nada', hidden: true}), nodo = el('div', {clase: 'bandeja'}, cabeza('Mirando los enlaces', info), atras(), l.nodo, nada, abajo), titulo = $('h2', nodo); l.k = escala.k;
    const yo = {nodo, lista: l, des: rodillo(l), rueda: ruedaDe(l), esc: () => (vuelve(), true), mismo: () => false, entra: () => { l.mide(); dibuja(); }, actualiza: () => dibuja()}; nodo.addEventListener('wheel', e => yo.rueda(e), {passive: true}); l.alMover = mideCarril;
    let todos = null, repetidos = 0, malos = 0, pidiendo = false, texto = '';
    const fuera = f => { todos = todos.filter(x => x !== f.de); if (todos.length) dibuja(); else vuelve(); };
    const tengo = () => new Set(estado.grupos.flatMap(g => g.songs.filter(s => s.have && s.key.endsWith('|' + estado.formato)).map(s => s.id)));
    const nuevos = () => { const t = tengo(); return todos.filter(x => !x.error && !(x.video && t.has(x.video))); };
    function dibuja() {
      if (!todos) return; const t = tengo(), v = nuevos(), c = todos.filter(x => x.video).length, p = todos.length - c, uno = ['canción', 'canciones'], pl = ['playlist', 'playlists'];
      titulo.textContent = [c && plural(c, ...uno), p && plural(p, ...pl)].filter(Boolean).join(' y '); info.textContent = `En ${estado.formato.toUpperCase()}${repetidos ? `, ${plural(repetidos, 'repetida', 'repetidas')} fuera` : malos ? `, ${plural(malos, 'enlace no sirve', 'enlaces no sirven')}` : ''}`;
      l.nodo.setAttribute('aria-label', titulo.textContent);
      l.pon(todos.map(x => { const ya = !!x.video && t.has(x.video); return {id: x.video || x.playlist, de: x, title: x.title || (x.leida || x.error ? 'Sin nombre' : 'Buscando el nombre'), st: x.error ? 'fallo' : ya ? 'ok' : 'falta', error: x.error, sub: x.error || (ya ? mayus([x.artist, 'ya la tienes'].filter(Boolean).join(', ')) : x.playlist ? x.count ? `Playlist, ${plural(x.count, ...uno)}` : 'Playlist' : x.artist || 'YouTube'), der: '', boton: {icono: 'equis', texto: 'Quitar', fn: fuera}}; }));
      const n = v.length, q = pidiendo ? '' : !n ? todos.some(x => x.error) ? '!' : '-' : v.every(x => x.video) ? (todos.some(x => t.has(x.video)) ? `Descargar ${n === 1 ? 'la nueva' : `las ${n} nuevas`}` : `Descargar ${n === 1 ? 'la canción' : `las ${n}`}`) : 'Descargar todo'; if (q === texto) return; texto = q;
      if (q === '-') abajo.replaceChildren(boton('Ya las tienes todas', () => vuelve())); else if (q === '!') abajo.replaceChildren(boton('Probar otra vez', () => otra(todos.filter(x => x.error)))); else if (q) abajo.replaceChildren(boton(q, baja, 'lima'));
    }
    const otra = xs => { for (const x of xs) x.error = null; dibuja(); nombra([...xs]); };
    async function baja(e, b) {
      b.setAttribute('aria-disabled', true); const v = nuevos(); pidiendo = true;
      try { for (const x of v) if (x.video && x.title) sabidas.set(x.video, {title: x.title, artist: x.artist}); await haz('many', {urls: v.map(x => x.url), format: estado.formato}); emite('descarga', v.every(x => x.video) ? 'sueltas' : 'todo'); }
      catch (x) { pidiendo = false; aviso(x.message, {mal: true}); b.setAttribute('aria-disabled', false); }
    }
    async function nombra(cola) {                       // de cuatro en cuatro: rápido sin parecer un ataque
      for (let x; (x = cola.shift()) && actual === yo;) {
        if (!todos.includes(x)) continue;
        try { if (x.video) { const r = await manda('peek', {url: x.url}); x.title = r.title; x.artist = r.artist; } else { const r = await manda('inspect', {url: x.url}); x.title = r.list.title; x.count = r.list.count; } }
        catch (e) { x.error = e.message; } x.leida = true; if (actual === yo) dibuja();
      }
    }
    yo.empieza = async urls => {
      abajo.replaceChildren(boton('Cancelar', () => vuelve()));
      try {
        const r = await manda('links', {urls}); if (actual !== yo) return; if (!r.links.length) { titulo.textContent = 'No hay nada que descargar'; nada.hidden = false; nada.textContent = 'Ninguno de esos enlaces es de una canción, un vídeo o una playlist de YouTube.'; abajo.replaceChildren(boton('Volver', () => vuelve())); return; }
        todos = r.links.map(x => ({...x, url: x.video ? `https://youtu.be/${x.video}` : `https://www.youtube.com/playlist?list=${x.playlist}`, artist: sabidas.get(x.video)?.artist || ''})); repetidos = r.repeated; malos = r.bad;
        dibuja(); const c = todos.filter(x => x.video && !(x.title && x.artist)), p = todos.filter(x => x.playlist); await Promise.all([nombra(c), nombra(c), nombra(c), nombra(c), nombra(p)]);
      } catch (x) { if (actual !== yo) return; titulo.textContent = 'No se han podido leer'; nada.hidden = false; nada.textContent = x.message; abajo.replaceChildren(boton('Probar otra vez', () => { nada.hidden = true; yo.empieza(urls); }), boton('Volver', () => vuelve())); }
    };
    return yo;
  };

  /* ---------- descargas ---------- */
  const falla = x => aviso(x.message, {mal: true}), viva = j => VIVO.includes(j.status);
  const atras = () => { const b = chico('volver', 'Atrás (Esc)', () => vuelve()); b.classList.add('volver'); return b; };
  const rodillo = l => ({pos: () => l.y, max: () => l.max, pon: (y, ya) => l.ve(y, ya)}), ruedaDe = l => e => l.ve(l.meta + (e.deltaMode ? e.deltaY * 62 : e.deltaY * 1.25));
  const fallo = (f, j) => aviso(`${f.title}. ${f.error}`, {mal: true, ms: 9000, accion: viva(j) ? null : ['Reintentar', () => haz('retry', {id: j.id}).catch(falla)]});
  const suena = (id, j) => { const g = grupo(j.key[1] || (j.format === 'mp4' ? 'video' : 'single')), s = g?.songs.find(s => s.id === id && s.have); if (s) clave(s) === clave(repro.pista) && repro.empezado ? alterna() : pon(s, g.id); };
  const mayus = t => t.charAt(0).toUpperCase() + t.slice(1);
  /** Una canción que se baja, para una fila de la lista. */
  function deItem(i, j, mas) {
    const parada = !viva(j), st = {done: 'ok', skipped: 'ok', error: 'fallo', downloading: 'baja', converting: 'baja', waiting: 'espera', searching: 'espera'}[i.status] || 'falta', s = parada && (st === 'baja' || st === 'espera') ? 'falta' : st;
    const que = {ok: i.source ? 'de otro vídeo' : i.artist ? '' : 'descargada', baja: i.status === 'converting' ? 'preparando el archivo' : 'bajando', espera: i.status === 'searching' ? 'buscando la misma canción' : 'empieza enseguida', falta: i.status === 'left' ? 'quitada' : parada ? 'detenida' : 'en cola'}[s];
    return {id: i.id, title: i.title, artist: i.artist, st: s, pct: i.pct, error: i.error, job: j, item: i, sub: s === 'fallo' ? i.error || 'No se ha podido descargar.' : mas || mayus([i.artist, que].filter(Boolean).join(', ')), avance: i.status === 'converting' && s === 'baja' ? 100 : null, der: s === 'baja' ? i.status === 'converting' ? '' : `${Math.round(i.pct)} %` : s === 'fallo' ? '' : reloj3(i.duration)};
  }
  /** Botón de abajo: lo que toca hacer con esas descargas. */
  function mando(abajo, r, palabras) {
    const t = {detener: palabras.detener, seguir: 'Seguir descargando', reintentar: r.n === 1 ? 'Reintentar el fallo' : `Reintentar ${r.n} fallos`, limpiar: palabras.limpiar || ''}[r.que] || ''; abajo.jobs = r.jobs; abajo.limpia = palabras.limpia; if (abajo.firma === t) return; abajo.firma = t; const tenia = abajo.contains(document.activeElement);
    abajo.replaceChildren(...(t ? [boton(t, async (e, b) => {
      b.setAttribute('aria-disabled', true); try { if (r.que === 'limpiar') await (abajo.limpia || (async () => { for (const j of abajo.jobs) await manda('remove', {id: j.id}); }))(); else for (const j of abajo.jobs) await haz(r.que === 'detener' ? 'cancel' : 'retry', {id: j.id}); await sondea(); } catch (x) { falla(x); } abajo.firma = null; actual?.actualiza?.();
    }, r.que === 'seguir' ? 'lima' : '')] : [])); if (tenia) $('button', abajo)?.focus({focusVisible: false});
  }
  VISTAS.cola = datos => {
    datos.tab ||= 'todo'; const l = new Lista(elige), info = el('p'), nada = el('p', {clase: 'nada', hidden: true}), abajo = pie(), pest = tubito('Qué descargas ver', [['todo', 'Todo'], ['playlists', 'Playlists'], ['sueltas', 'Sueltas']], datos.tab, x => ve(x)), nodo = el('div', {clase: 'bandeja con-pest'}, cabeza('Descargas', info), atras(), pest, l.nodo, nada, abajo); pest.classList.add('pest'); l.k = escala.k; l.nodo.setAttribute('aria-label', 'Descargas');
    const yo = {nodo, lista: l, des: rodillo(l), rueda: ruedaDe(l), actualiza: dibuja, entra: () => { l.mide(); dibuja(); }, esc: () => (vuelve(), true), mismo: d => { if (d.tab && d.tab !== datos.tab) { pest.pon(d.tab); ve(d.tab); } return true; }}; nodo.addEventListener('wheel', e => yo.rueda(e), {passive: true}); l.alMover = mideCarril;
    function ve(x) { datos.tab = x; l.guia = -1; v.onda.toca(.5, 110, 9); dibuja(); l.ve(0, true); }
    const quita = j => ({icono: 'equis', texto: viva(j) ? 'Quitar de la cola' : 'Quitar de aquí', fn: () => haz('remove', {id: j.id}).catch(falla)});
    const suelta = j => { const i = j.items[0], s = sabidas.get(j.key[0]); if (i) return {...deItem(i, j, j.status === 'blocked' ? j.message : null), boton: quita(j)}; const mal = j.status === 'error'; return {id: j.key[0], title: j.title, st: mal ? 'fallo' : j.status === 'running' ? 'espera' : 'falta', error: j.message, job: j, sub: mal || j.status === 'blocked' ? j.message : mayus([s?.artist, {queued: 'en cola', running: 'leyendo el enlace', cancelled: 'detenida'}[j.status]].filter(Boolean).join(', ')), der: '', boton: quita(j)}; };
    const lista = j => { const n = cuenta(j), g = grupo(j.key[1]), total = n.total || g?.count || 0, he = n.total ? n.hechas : g?.have || 0, mal = j.status === 'error' || !viva(j) && n.mal > 0; return {id: 'j' + j.id, title: j.title, st: mal ? 'fallo' : j.status === 'running' ? 'baja' : j.status === 'done' ? 'ok' : 'falta', pct: 0, error: j.message, job: j, abre: true, sub: j.message && !viva(j) ? j.message : `Playlist, ${{queued: 'en cola', running: j.items.length ? 'bajando' : 'buscando las canciones', done: 'terminada', cancelled: 'detenida', blocked: 'detenida', error: 'ha fallado'}[j.status]}${n.mal ? `, ${plural(n.mal, 'fallo', 'fallos')}` : ''}`, der: total ? `${he} de ${total}` : '', avance: total ? he / total * 100 : null, boton: viva(j) ? {icono: 'sigue', texto: 'Ver las canciones de', fn: elige} : quita(j)}; };
    const orden = js => [...js.filter(viva), ...js.filter(j => !viva(j)).reverse()];
    function dibuja() {
      const js = estado.jobs, ps = js.filter(j => j.key[1]), ss = js.filter(j => !j.key[1]), t = datos.tab, mios = t === 'todo' ? js : t === 'playlists' ? ps : ss, r = resumen(mios), fs = [];
      if (t === 'todo') {
        const a = ahora(), i = a?.item; if (i) fs.push({...deItem(i, a.job, i.status === 'converting' ? 'Preparando el archivo' : i.status === 'searching' ? 'Buscando la misma canción' : i.status === 'waiting' ? 'Empieza en unos segundos' : a.job.key[1] ? `De ${a.job.title}` : i.artist || 'Canción suelta'), id: 'ahora', boton: {icono: 'equis', texto: 'Quitar', fn: () => (a.job.key[1] ? haz('skip', {id: a.job.id, song: i.id}) : haz('remove', {id: a.job.id})).catch(falla)}});
        fs.push(...orden(ps).map(lista));
        if (ss.length) { const he = ss.filter(j => j.status === 'done' && !cuenta(j).mal).length, w = resumen(ss), mal = ss.filter(j => j.status === 'error' || cuenta(j).mal).length; fs.push({id: 'sueltas', title: 'Canciones sueltas', st: ss.some(j => j.status === 'running') ? 'baja' : he === ss.length ? 'ok' : w.que === 'reintentar' ? 'fallo' : 'falta', pct: 0, tab: 'sueltas', sub: ({detener: ss.some(j => j.status === 'running') ? 'Bajando' : 'En cola', seguir: 'Detenidas', reintentar: 'Terminadas'}[w.que] || 'Terminadas') + (mal ? `, ${plural(mal, 'fallo', 'fallos')}` : ''), der: `${he} de ${ss.length}`, avance: he / ss.length * 100, boton: {icono: 'sigue', texto: 'Ver las', fn: elige}}); }
      } else fs.push(...orden(mios).map(t === 'sueltas' ? suelta : lista));
      l.pon(fs); nada.hidden = !!fs.length; if (!fs.length) nada.textContent = {todo: 'No hay descargas. Las que pidas aparecerán aquí.', playlists: 'No hay ninguna playlist descargándose.', sueltas: 'No hay canciones sueltas descargándose. Puedes pegar muchos enlaces de golpe.'}[t];
      info.textContent = {detener: r.n === 1 ? 'Falta 1 canción' : `Faltan ${r.n.toLocaleString('es')} canciones`, seguir: r.jobs.some(j => j.status === 'blocked' && deYoutube(j)) ? 'Paradas por YouTube' : 'Detenidas', reintentar: plural(r.n, 'fallo', 'fallos'), limpiar: 'Todo terminado', nada: 'Nada en marcha'}[r.que];
      mando(abajo, r, {detener: {todo: 'Detener todo', playlists: 'Detener las playlists', sueltas: 'Detener las sueltas'}[t], limpiar: 'Quitar terminadas', limpia: t === 'todo' ? () => manda('clear') : null}); mideCarril();
    }
    function elige(f) { if (f.tab) { pest.pon(f.tab); ve(f.tab); } else if (f.id === 'ahora') f.job.key[1] ? abre('tarea', {id: f.job.id}) : (pest.pon('sueltas'), ve('sueltas')); else if (f.abre) abre('tarea', {id: f.job.id}); else if (f.st === 'fallo') fallo(f, f.job); else if (f.st === 'ok') suena(f.id, f.job); }
    return yo;
  };
  /** Dentro de una playlist que se baja: qué baja, qué espera, qué falló y qué ha llegado. */
  VISTAS.tarea = datos => {
    const l = new Lista(f => f.st === 'fallo' ? fallo(f, f.job) : f.st === 'ok' && suena(f.id, f.job)), tit = nombre('', 'h2'), info = el('span'), azar = botonAzar(() => estado.jobs.find(j => j.id === datos.id)?.key[1]), sub = el('div', {clase: 'sub'}, info, azar), nada = el('p', {clase: 'nada', hidden: true}), abajo = pie(), nodo = el('div', {clase: 'bandeja'}, el('div', {clase: 'cabeza'}, tit), sub, atras(), l.nodo, nada, abajo); marquesina(nodo.firstChild); l.k = escala.k;
    const yo = {nodo, lista: l, des: rodillo(l), rueda: ruedaDe(l), actualiza: dibuja, entra: () => { l.mide(); dibuja(); }, esc: () => (vuelve(), true), mismo: d => d.id === datos.id}; nodo.addEventListener('wheel', e => yo.rueda(e), {passive: true}); l.alMover = mideCarril;
    const PUESTO = {downloading: 0, converting: 0, waiting: 0, searching: 0, pending: 1, error: 2, done: 3, skipped: 3, left: 4};
    function dibuja() {
      const j = estado.jobs.find(j => j.id === datos.id); if (!j) { if (actual === yo) vuelve(); return; }
      const n = cuenta(j), g = grupo(j.key[1]), r = resumen([j]); ponNombre(tit, j.title); l.nodo.setAttribute('aria-label', j.title); info.textContent = n.total ? `${n.hechas} de ${n.total}` : g ? `${g.have} de ${g.count}` : ''; info.title = `En ${j.format.toUpperCase()}`; azar.hidden = (g?.have || 0) < 2;
      l.pon(j.items.map((i, k) => [PUESTO[i.status], PUESTO[i.status] === 3 ? -k : k, i]).sort((a, b) => a[0] - b[0] || a[1] - b[1]).map(([p, , i]) => ({...deItem(i, j), boton: p < 3 ? {icono: 'equis', texto: 'Quitar', fn: () => haz('skip', {id: j.id, song: i.id}).catch(falla)} : null})));
      nada.hidden = !!j.items.length; nada.textContent = {queued: 'Está en cola. Sus canciones aparecerán aquí cuando le toque.', running: 'Buscando las canciones en YouTube.'}[j.status] || j.message || 'Detenida antes de empezar.';
      mando(abajo, r, {detener: 'Detener esta playlist', limpiar: 'Ver la lista entera', limpia: async () => { if (g) abre('lista', {id: g.id}); }}); fallosEnCarril(); mideCarril();
    }
    return yo;
  };

  /* ---------- ajustes ---------- */
  const elegir = async (campo, b, fin) => { b.setAttribute('aria-disabled', true); aviso('Elige la carpeta en la ventana que se ha abierto.', {ms: 60000}); try { const desde = campo.value || estado.config?.music || '', {path} = window.escritorio?.elige ? {path: await window.escritorio.elige(desde)} : await manda('pick', {start: desde}); calla(); if (path) { campo.value = path; await fin(path); } } catch (x) { aviso(x.message, {mal: true}); } b.setAttribute('aria-disabled', false); };
  VISTAS.ajustes = () => {
    const c = el('div', {clase: 'cuerpo'}), nodo = el('div', {}, cabeza('Ajustes', el('p', {textContent: 'Se guardan solos'})), c, pie(boton('Hecho', () => vuelve()))), k = estado.config || {}; const sel = {};
    const guarda = async (d, deshaz) => { try { await configura(d); return true; } catch (x) { aviso(x.message, {mal: true, ms: 8000}); deshaz?.(); return false; } };
    const grupo1 = (t, ...h) => el('div', {clase: 'grupo'}, el('h3', {textContent: t}), ...h), p = t => el('p', {textContent: t});
    const opcion = (clave, t, ops, ayuda) => { sel[clave] = tubito(t, ops, k[clave], x => guarda({[clave]: x}, () => sel[clave].pon(estado.config[clave])).then(si => { if (si && clave === 'format') emite('formato', x); })); return grupo1(t, sel[clave], ayuda && p(ayuda)); };
    const carpeta = (clave, t, ayuda) => { const i = el('input', {clase: 'campo', type: 'text', value: k[clave] || '', placeholder: clave === 'videos' ? k.videos_default || '' : '', 'aria-label': `Carpeta de ${t.toLowerCase()}`, spellcheck: false}); const fin = async () => { const x = i.value.trim(); if (x === (estado.config[clave] || '')) return; if (await guarda({[clave]: x}, () => { i.value = estado.config[clave] || ''; })) { i.value = estado.config[clave] || ''; aviso('Carpeta cambiada. Lo ya descargado sigue en la anterior: muévelo si no quieres bajarlo otra vez.', {ms: 9000}); biblioteca(); } }; i.addEventListener('change', fin); i.addEventListener('keydown', e => { if (e.key === 'Enter') i.blur(); }); return grupo1(t, i, el('div', {clase: 'linea'}, boton('Elegir', (e, b) => elegir(i, b, fin)), clave === 'videos' && k.videos ? boton('Dentro de Música', () => { i.value = ''; fin(); }) : null), p(ayuda)); };
    const vers = el('p'), act = boton('Buscar actualización', async () => { try { await manda('update'); await sigue1(); } catch (x) { aviso(x.message, {mal: true}); } });
    const sigue1 = async () => { let u; do { await new Promise(r => setTimeout(r, 700)); u = (await configura()).update; pinta(u); } while (u.state === 'working' && nodo.isConnected); };
    const atras = boton('Volver a la incluida', async () => { try { await manda('go_back'); pinta((await configura()).update); sel.auto_update.pon(false); } catch (x) { aviso(x.message, {mal: true}); } }), nuevo = el('p'), verNuevo = boton('Ver la versión nueva', () => haz('new_gotele').catch(x => aviso(x.message, {mal: true})));
    const pinta = u => { vers.textContent = `yt-dlp ${u?.version || ''}${u?.message ? '. ' + u.message.replaceAll('Mi música', 'Gotele') : ''}`; vers.className = u?.state === 'error' ? 'mal' : ''; act.setAttribute('aria-disabled', u?.state === 'working'); act.hidden = u?.state === 'ready'; atras.hidden = u?.state === 'back' || !(u?.own || u?.state === 'ready'); nuevo.textContent = u?.gotele ? `Hay un Gotele nuevo, el ${u.gotele}. Tienes el ${u.app}.` : `Gotele ${u?.app || ''}`; verNuevo.hidden = !u?.gotele; }; pinta(k.update);
    c.append(...[carpeta('music', 'Música', 'Dentro se crea una carpeta por playlist y otra para las canciones sueltas.'), carpeta('videos', 'Vídeos', 'Vacía: se guardan dentro de Música.'), opcion('format', 'Formato habitual', [['mp3', 'MP3'], ['m4a', 'M4A'], ['mp4', 'MP4']]), opcion('mp3_quality', 'Calidad del MP3', [['normal', 'Normal'], ['alta', 'Alta']], 'La alta ocupa un 30 % más y casi no se nota: YouTube ya entrega el audio comprimido.'), opcion('video_height', 'Calidad máxima del vídeo', [[720, '720p'], [1080, '1080p'], [1440, '1440p'], [2160, '4K']], 'Por encima de 1080p los archivos son muy grandes.'), opcion('pause', 'Pausa entre canciones', [['corta', 'Corta'], ['normal', 'Normal'], ['larga', 'Larga']], 'Corta: 2 a 5 s. Normal: 5 a 10 s. Larga: 15 a 30 s, por si YouTube te corta las descargas.'), opcion('auto_update', 'Actualizar al abrir', [[true, 'Sí'], [false, 'No']], 'Al abrir, pregunta en internet si hay una versión nueva del programa que descarga y de Gotele. YouTube cambia a menudo: estar al día evita la mayoría de los fallos.'), grupo1('Programa que descarga', act, vers, atras), grupo1('Versión de Gotele', nuevo, verNuevo),
      ventana.hay && grupo1('Tamaño de Gotele', sel.tam = tubito('Tamaño de Gotele', [['pequeno', 'Pequeño'], ['mediano', 'Mediano'], ['grande', 'Grande']], ventana.tam, x => ventana.tamano(x))), ventana.hay && grupo1('Siempre visible', sel.top = tubito('Siempre visible', [[true, 'Sí'], [false, 'No']], ventana.top, x => ventana.delante(x)), p('Se queda por encima de las demás ventanas.')), grupo1('Apagar', boton('Apagar Gotele', () => emite('cerrar')))].filter(Boolean));
    configura().then(x => { pinta(x.update); if (x.update?.state === 'working') sigue1().catch(() => {}); for (const q of ['format', 'mp3_quality', 'video_height', 'pause', 'auto_update']) sel[q].pon(x[q]); }).catch(() => {}); ventana.lee().then(() => { sel.tam?.pon(ventana.tam); sel.top?.pon(ventana.top); });
    return {nodo, des: nativa(c), esc: () => (vuelve(), true), mismo: () => true};
  };
  VISTAS.bienvenida = () => {
    const i = el('input', {clase: 'campo', type: 'text', value: estado.config?.music || '', 'aria-label': 'Carpeta de música', spellcheck: false}), mal = el('p', {clase: 'mal', hidden: true}), ya = boton('Empezar', async (e, b) => { b.setAttribute('aria-disabled', true); mal.hidden = true; try { await configura({music: i.value.trim(), format: estado.formato}); emite('formato', estado.config.format); pila = []; abre(...inicio()); emite('estrenada'); } catch (x) { mal.textContent = x.message; mal.hidden = false; b.setAttribute('aria-disabled', false); } }, 'lima');
    return {nodo: el('div', {}, cabeza('Te damos la bienvenida'), el('div', {clase: 'centro'}, el('h3', {textContent: '¿Dónde guardamos tu música?'}), i, boton('Elegir otra carpeta', (e, b) => elegir(i, b, async () => {})), mal, el('p', {textContent: 'Lo demás ya está listo. Podrás cambiarlo en Ajustes.'})), pie(ya)), esc: () => true, mismo: () => true};
  };
  VISTAS.cerrar = d => { const n = vivos().length; return {nodo: el('div', {}, cabeza('¿Cerrar Gotele?'), el('div', {clase: 'centro'}, el('p', {textContent: n === 1 ? 'Hay una descarga en marcha. Si cierras, se detiene y podrás seguir otro día donde iba.' : `Hay ${n} descargas en marcha. Si cierras, se detienen y podrás seguir otro día donde iban.`}), el('div', {clase: 'fila2'}, boton('Seguir aquí', () => vuelve()), ventana.hay ? boton('Minimizar', () => { vuelve(); ventana.minimiza(); }) : null)), pie(boton('Cerrar y detener', d.si, 'coral'))), esc: () => (vuelve(), true), mismo: () => true}; };
  VISTAS.parada = () => ({nodo: el('div', {}, cabeza('Gotele se ha parado'), el('div', {clase: 'centro'}, el('p', {textContent: 'El programa que descarga no responde.'}), el('p', {textContent: 'Ciérrala y ábrela otra vez. No se pierde nada de lo descargado.'})), pie(boton('Cerrar Gotele', () => emite('cerrar', true)))), mismo: () => true, esc: () => true});
  VISTAS.apagada = () => ({nodo: el('div', {}, el('div', {clase: 'centro'}, el('h3', {textContent: 'Gotele está apagado'}), el('p', {textContent: 'Ya puedes cerrar esta pestaña.'}))), mismo: () => true, esc: () => true});

  /* ---------- avisos ---------- */
  const caja = $('#aviso'), sube = new Muelle(0, {k: 190, c: 17, fn: x => { caja.style.transform = `translateY(${rem((1 - x) * 150)}) scale(${.7 + .3 * x}, ${.6 + .4 * x})`; caja.style.opacity = tope(x * 2, 0, 1); if (!sube.t && x < .03) caja.hidden = true; }}); let fin = 0;
  function aviso(texto, {mal = false, accion = null, ms = 5200} = {}) {
    clearTimeout(fin); caja.className = mal ? 'mal' : ''; caja.replaceChildren(el('span', {textContent: texto}), ...(accion ? [boton(accion[0], () => { calla(); accion[1](); })] : [])); caja.hidden = false; sube.a(1, 3); v.onda.toca(.5, 70, 10); if (mal) { liquido.mal.x = 1; liquido.mal.a(0); }
    fin = setTimeout(calla, ms);
  }
  function calla() { clearTimeout(fin); sube.a(0); }
  caja.addEventListener('click', e => { if (e.target === caja || e.target.tagName === 'SPAN') calla(); }); caja.addEventListener('pointerenter', () => clearTimeout(fin)); caja.addEventListener('pointerleave', () => { fin = setTimeout(calla, 2500); });
  oye('aviso', aviso);

  for (const ev of ['cambio', 'biblioteca', 'config']) oye(ev, () => { if (actual?.que === 'vacia' && estado.grupos.length) abre(...inicio()); else actual?.actualiza?.(); });
  for (const ev of ['pista', 'sonando']) oye(ev, () => actual?.lista?.pinta(true)); oye('formato', () => ['enlace', 'enlaces'].includes(actual?.que) && actual.actualiza());
  raiz.addEventListener('pointerenter', () => v.hov.a(1)); raiz.addEventListener('pointerleave', () => v.hov.a(0)); raiz.addEventListener('pointermove', e => { v.foco = alLienzo(e); despierta(200); }); raiz.addEventListener('pointerdown', e => { const [x, y] = alLienzo(e); v.pulsa(x, y, .8); });
  let mueve = false; cadaCuadro((dt, t) => { const l = actual?.lista; if (!l) { mueve = false; return; } mueve = l.paso(dt); if (repro.sonando) l.late(t, liquido.pulso); }); sigue.push(() => mueve ? 2 : 0);
  addEventListener('resize', () => setTimeout(() => { if (actual?.lista) { actual.lista.k = escala.k; actual.lista.mide(); actual.lista.pinta(); } mideCarril(); }, 60));
  return {abre, vuelve, aviso, calla, inicio, get actual() { return actual; }, grupoAbierto: () => actual?.que === 'lista' ? actual.datos.id : null, esc: () => { if (!caja.hidden && sube.t) { calla(); return true; } return actual?.esc?.() || false; }, moja: () => { if (actual) moja(actual.nodo, v.nivel.x); }};
}
