// La lente grande: qué suena o qué se baja, los mandos y el aro de avance.
import {Muelle, cadaCuadro, despierta, recorre, calma} from './motor.js';
import {$, el, svg, icono, cambiaIcono, reloj3, pesa, tope, clave} from './util.js';
import {estado, oye, emite, ahora, vivos, cuenta, grupo} from './estado.js';
import {repro, alterna, siguiente, anterior, busca, duracion, instante, esVideo, ponAleatorio, ponRepetir, escucha} from './reproductor.js';
import {anima, pieza, alLienzo, rem} from './piel.js';

const TAU = Math.PI * 2;

/* ---------- portadas ---------- */
const cargadas = new Map();
function imagen(src, cors) {
  return new Promise((si, no) => { const i = new Image(); if (cors) i.crossOrigin = 'anonymous'; i.onload = () => i.naturalWidth > 130 ? si(i) : no(); i.onerror = no; i.src = src; });   // YouTube manda un gris de 120 px cuando no hay miniatura
}
/** Portada propia cuando no hay otra: agua, luz y la inicial. */
function inventada(titulo, letra = true) {
  const l = document.createElement('canvas'); l.width = l.height = 512; const g = l.getContext('2d'); let n = 7; for (const c of titulo || 'Gota') n = (n * 31 + c.codePointAt(0)) >>> 0;
  const d = g.createLinearGradient(0, 0, 340, 512), t = 178 + n % 46; d.addColorStop(0, `hsl(${t} 78% 72%)`); d.addColorStop(.52, `hsl(${t + 14} 82% 40%)`); d.addColorStop(1, `hsl(${t + 26} 88% 20%)`); g.fillStyle = d; g.fillRect(0, 0, 512, 512);
  for (let i = 0; i < 16; i++) { n = (n * 1103515245 + 12345) >>> 0; const x = n % 512, y = (n >>> 9) % 512, r = 10 + (n >>> 18) % 62, q = g.createRadialGradient(x - r * .3, y - r * .4, r * .1, x, y, r); q.addColorStop(0, '#ffffff66'); q.addColorStop(.7, '#ffffff10'); q.addColorStop(.95, '#ffffff55'); q.addColorStop(1, '#ffffff00'); g.fillStyle = q; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); }
  if (letra) g.fillStyle = '#f4feffd9'; else return l; g.font = '600 230px Kodchasan'; g.textAlign = 'center'; g.fillText([...(titulo || 'G').trim()][0]?.toUpperCase() || 'G', 256, 250);
  return l;
}
export async function portada(p, letra = true) {
  const k = (clave(p) || p.id) + (letra ? '' : ' agua'); if (cargadas.has(k)) return cargadas.get(k);
  const rutas = [p.key && [`/api/cover?key=${encodeURIComponent(p.key)}&id=${encodeURIComponent(p.id)}`], [`https://i.ytimg.com/vi/${encodeURIComponent(p.id)}/hq720.jpg`, 1], [`https://i.ytimg.com/vi/${encodeURIComponent(p.id)}/mqdefault.jpg`, 1]].filter(Boolean);
  let i = null; for (const r of rutas) { try { i = await imagen(...r); break; } catch {} }
  i ||= inventada(p.title, letra); cargadas.set(k, i); if (cargadas.size > 24) cargadas.delete(cargadas.keys().next().value);
  return i;
}

export function lente(geo, liquido, {abre, enGrande}) {
  const raiz = $('#lente'), [CX, CY] = geo.lente.c, v = liquido.lente, titulos = $('#titulos'), titulo = $('#titulo'), artista = $('#artista'), previo = $('#previo'), pct = $('#porcentaje'), tiempo = $('#tiempo');
  let modo = '', puesta = null, numero = new Muelle(0, {k: 60, c: 15, fn: pintaPct});

  /* ---------- mandos: cada botón es una gota que dibuja el líquido ---------- */
  const mandos = {};
  for (const [id, x, y, r, i, ic, nombre, fn] of [
    ['aleatorio', -224, 158, 34, .33, 'aleatorio', 'Aleatorio', () => ponAleatorio(!repro.aleatorio)],
    ['anterior', -129, 204, 44, .44, 'anterior', 'Anterior', anterior],
    ['play', 0, 214, 63, .74, 'play', 'Reproducir', () => { if (!alterna()) emite('sinmusica'); }],
    ['siguiente', 129, 204, 44, .44, 'siguiente', 'Siguiente', () => { if (!siguiente() && repro.pista) emite('aviso', 'Era la última canción de la lista.'); else if (!repro.pista) emite('sinmusica'); }],
    ['repetir', 224, 158, 34, .33, 'repetir', 'Repetir', () => ponRepetir({no: 'lista', lista: 'una', una: 'no'}[repro.repetir])],
    ['grande', 246, -92, 36, .36, 'grande', 'Ver el vídeo en grande', () => enGrande()],
  ]) {
    const b = el('button', {'aria-label': nombre, title: nombre, onclick: fn}, icono(ic)); b.dataset.redondo = 1; b.dataset.icono = ic; b.id = 'm-' + id;
    Object.assign(b.style, {left: rem(x - r), top: rem(y - r), width: rem(2 * r), height: rem(2 * r)}); b.style.setProperty('--i', i + 'rem'); $('#mandos').append(b);
    const g = {x: CX + x, y: CY + y, r, vivo: new Muelle(0, {k: 90, c: 14}), ver: new Muelle(id === 'grande' ? 0 : 1, {k: 150, c: 14, fn: x => b.style.setProperty('--e', Math.max(0, x).toFixed(3))})};
    Object.assign(g, anima(b, {alPulsar: (x, y) => v.pulsa(x, y, id === 'play' ? .9 : .55)})); liquido.botones.push(g); mandos[id] = {b, g};
  }
  mandos.grande.b.hidden = true;

  /* ---------- aro ---------- */
  const aro = $('#aro'), linea = $('circle', aro), aguja = $('#aguja'), bocadillo = $('#bocadillo'), A = liquido.aro; let arrastra = false, donde = 0, bola = null;
  A.r = geo.aro?.r || A.r; linea.setAttribute('r', A.r);
  const gordo = new Muelle(0, {k: 260, c: 18, fn: x => { A.hov.x = A.hov.t = tope(x, 0, 1.2); pintaAguja(); }});
  pieza(geo, 'bola').then(p => { if (!p) return; bola = p; aguja.src = p.src; aguja.style.width = rem(p.w); aguja.style.height = rem(p.h); aguja.style.transformOrigin = `${rem(p.ax)} ${rem(p.ay)}`; pintaAguja(); });
  function pintaAguja() {
    if (!bola) return; const f = arrastra ? donde : A.v, a = f * TAU - Math.PI / 2, x = Math.cos(a) * A.r, y = Math.sin(a) * A.r, s = (.60 + .16 * gordo.x) * tope(A.ver.x, 0, 1.1);
    aguja.style.transform = `translate(${rem(x - bola.ax)}, ${rem(y - bola.ay)}) scale(${s.toFixed(3)})`;
  }
  const angulo = e => { const [x, y] = alLienzo(e); return ((Math.atan2(x - CX, CY - y) / TAU) + 1) % 1; };
  function globo(f, si) {
    bocadillo.hidden = !si; if (!si) return; const a = f * TAU - Math.PI / 2, R = A.r - 74;
    bocadillo.style.transform = `translate(${rem(Math.cos(a) * R)}, ${rem(Math.sin(a) * R)})`; bocadillo.textContent = reloj3(f * duracion()) || '0:00';
  }
  linea.addEventListener('pointerenter', () => { gordo.a(1); });
  linea.addEventListener('pointerleave', () => { if (!arrastra) { gordo.a(0); globo(0, false); } });
  linea.addEventListener('pointerdown', e => { if (e.button) return; arrastra = true; donde = angulo(e); linea.setPointerCapture(e.pointerId); gordo.a(1.25); globo(donde, true); pintaAro(); });
  linea.addEventListener('pointermove', e => {
    const f = angulo(e); A.previo = f; despierta(120);
    if (arrastra) { const salto = f - donde; donde = Math.abs(salto) > .5 ? (salto > 0 ? 0 : .9999) : f; pintaAro(); globo(donde, true); } else globo(f, true);
  });
  const suelta = e => { if (!arrastra) return; arrastra = false; if (e.type === 'pointerup') busca(donde * duracion()); A.v = donde; gordo.a(linea.matches(':hover') ? 1 : 0); if (!linea.matches(':hover')) globo(0, false); aro.blur(); };
  linea.addEventListener('pointerup', suelta); linea.addEventListener('pointercancel', suelta);
  aro.addEventListener('keydown', e => { const d = {ArrowLeft: -5, ArrowDown: -5, ArrowRight: 5, ArrowUp: 5, PageUp: 30, PageDown: -30}[e.key]; if (d) busca(instante() + d); else if (e.key === 'Home') busca(0); else if (e.key === 'End') busca(duracion()); else return; e.preventDefault(); e.stopPropagation(); });
  aro.contorno = Array.from({length: 96}, (_, i) => [CX + Math.cos(i / 96 * TAU) * (A.r + 4), CY + Math.sin(i / 96 * TAU) * (A.r + 4)]);
  function pintaAro() {
    const d = duracion(), t = arrastra ? donde * d : instante(); A.v = d ? tope(t / d, 0, 1) : 0; pintaAguja();
    if (modo !== 'musica') return;
    const s = d ? `${reloj3(t) || '0:00'} / ${reloj3(d)}` : ''; if (tiempo.textContent !== s) { tiempo.textContent = s; aro.setAttribute('aria-valuemax', Math.round(d)); aro.setAttribute('aria-valuenow', Math.round(t)); aro.setAttribute('aria-valuetext', `${reloj3(t) || '0:00'} de ${reloj3(d)}`); }
  }
  oye('tiempo', pintaAro);
  A.ver.fn = pintaAguja;

  /* ---------- textos ---------- */
  function pintaPct(x) { const n = Math.round(tope(x, 0, 100)), s = modo === 'bajada' && n > 0 ? String(n) : ''; if (pct.dataset.n !== s) { pct.dataset.n = s; pct.replaceChildren(...(s ? [s, el('small', {textContent: '%'})] : [])); } }
  function escribe(t, a, pre = '', que = '') {
    const nueva = titulo.textContent !== t; titulos.dataset.que = que;
    titulo.textContent = t; titulo.classList.toggle('largo', t.length > 26); artista.textContent = a; previo.textContent = pre;
    titulos.title = t.length > 44 ? t : '';
    if (nueva) recorre(520, x => { const m = x < 1 ? `linear-gradient(to top, #000 ${x * 125 - 25}%, #0000 ${x * 125}%)` : ''; titulos.style.maskImage = m; titulos.style.transform = x < 1 ? `translateY(${rem((1 - x) * 22)})` : ''; });
  }
  async function pinta(p, clase) {
    const k = p ? clave(p) || p.id : null; if (k === puesta) return; puesta = k;
    if (!p) return liquido.portada(null);
    const i = await portada(p, modo !== 'bajada'); if (puesta !== k) return; liquido.portada(i); if (clase) ponVideo();
  }
  function ponVideo() { if (esVideo(repro.pista) && modo === 'musica' && repro.medio.readyState >= 2 && !liquido.arte.video && !repro.medio.paused) liquido.portada(repro.medio, true); }
  repro.medio.addEventListener('timeupdate', ponVideo);

  const elegida = () => repro.pista;
  function dibuja() {
    const b = ahora(), vs = vivos(), musica = elegida() && (repro.empezado || !vs.length), antes = modo; modo = musica ? 'musica' : vs.length ? 'bajada' : 'vacio';
    const it = b?.item; if (antes !== modo) pintaPct(numero.x);
    if (modo === 'musica') {
      const p = repro.pista; escribe(p.title, p.artist || (grupo(repro.lista)?.title ?? '')); pinta(p, 1); v.nivel.a(repro.sonando ? .52 : .485); v.borbotea = repro.sonando ? .8 : 0; liquido.arte.gris.a(0); pintaAro();
      titulos.setAttribute('aria-label', `${p.title}${p.artist ? ', de ' + p.artist : ''}. Ver su lista`);
    } else if (modo === 'bajada') {
      const j = b?.job || vs[0], c = cuenta(j), n = c.total > 1 ? `Bajando ${Math.min(c.hechas + c.mal + 1, c.total)} de ${c.total}` : `Bajando en ${j.format.toUpperCase()}`;
      escribe(it?.title || j.title, it?.artist || (j.items.length ? j.title : ''), it ? n : b ? 'Buscando las canciones' : 'En cola', 'bajada');
      const x = it ? it.status === 'converting' ? 100 : it.status === 'waiting' || it.status === 'searching' ? 0 : it.pct : 0; numero.a(x); v.nivel.a(.05 + .93 * x / 100); v.borbotea = it?.status === 'downloading' ? 7 : 1.5; liquido.arte.gris.a(1);
      tiempo.textContent = !it ? '' : it.status === 'converting' ? 'Preparando el archivo' : it.status === 'waiting' ? 'Pausa breve' : it.status === 'searching' ? 'Buscando la misma canción' : it.speed ? `${pesa(it.speed)} por segundo` : 'Empezando'; if (it) pinta({id: it.id, title: it.title}); else pinta(null);
      titulos.setAttribute('aria-label', `Bajando ${it?.title || j.title}. Ver las descargas`);
    } else {
      const hay = estado.grupos.some(g => g.have); escribe(!estado.listo ? 'Gotele Sound System' : hay ? 'Elige una canción' : 'Aquí sonará tu música', !estado.listo ? '' : hay ? 'O pulsa reproducir y suena la primera.' : '', '', 'vacio');
      tiempo.textContent = ''; pinta(null); v.nivel.a(.5); v.borbotea = 0; titulos.setAttribute('aria-label', titulo.textContent);
    }
    A.ver.a(modo === 'musica' ? 1 : 0); aro.setAttribute('aria-disabled', modo !== 'musica'); aro.tabIndex = modo === 'musica' ? 0 : -1;
    const m = mandos, son = repro.sonando || (!repro.medio.paused && !repro.medio.error && !!repro.pista); cambiaIcono(m.play.b, son ? 'pausa' : 'play'); m.play.b.setAttribute('aria-label', son ? 'Pausa' : 'Reproducir'); m.play.b.title = son ? 'Pausa' : 'Reproducir'; m.play.g.vivo.a(repro.sonando ? 1 : 0);
    m.aleatorio.b.setAttribute('aria-pressed', repro.aleatorio); m.aleatorio.g.vivo.a(repro.aleatorio ? .8 : 0); m.aleatorio.b.title = repro.aleatorio ? 'Aleatorio: activado' : 'Aleatorio';
    const r = repro.repetir, tx = {no: 'Repetir: no', lista: 'Repetir: la lista', una: 'Repetir: esta canción'}[r]; cambiaIcono(m.repetir.b, r === 'una' ? 'repetir1' : 'repetir'); m.repetir.b.setAttribute('aria-pressed', r !== 'no'); m.repetir.b.setAttribute('aria-label', tx); m.repetir.b.title = tx; m.repetir.g.vivo.a(r !== 'no' ? .8 : 0);
    const vid = modo === 'musica' && esVideo(repro.pista); if (vid) m.grande.b.hidden = false; m.grande.g.ver.a(vid ? 1 : 0); m.grande.b.disabled = !vid;
    linea3(modo === 'musica' && vs.length ? b : null, vs);
  }

  /* ---------- lo que se baja mientras suena otra cosa: una línea sobre el borde del cristal ---------- */
  const bajando = $('#bajando'), sv = $('svg', bajando), largo = 720, traza = c => svg('use', {href: '#arcobajando', class: c}); let tx = null, fondo;
  { const f = svg('path', {d: 'M64.7 249.500A302 302 0 0 1 635.3 249.5', class: 'fondo', pathLength: 1000}), D = 'M42.9 257.500A321 321 0 0 1 657.1 257.5';
    fondo = {f, vacio: svg('path', {d: D.replaceAll('321', '320'), class: 'vacio'}), lleno: svg('path', {d: D.replaceAll('321', '320'), class: 'lleno', pathLength: 100, 'stroke-dasharray': '0 200'})};
    tx = svg('textPath', {href: '#arcobajando', startOffset: '50%'}); sv.append(f, svg('text', {}, tx)); sv.append(fondo.vacio, fondo.lleno); }
  anima(bajando); bajando.addEventListener('click', () => abre('cola'));
  const hilo = new Muelle(0, {k: 60, c: 15, fn: x => fondo.lleno.setAttribute('stroke-dasharray', `${tope(x, .1, 100)} 200`)});
  const asoma = new Muelle(0, {k: 130, c: 17, fn: x => { bajando.style.transform = `translateY(${rem((x - 1) * 90)}) scale(${.86 + .14 * x})`; bajando.style.opacity = tope(x * 1.6 - .3, 0, 1); if (x < .02 && !asoma.t) bajando.hidden = true; }});
  const corta = (t, n) => { const l = [...t]; return l.length > n ? l.slice(0, n - 1).join('').trimEnd() + '…' : t; };
  /** La banda, y el hilo de avance encima, miden lo que el texto. */
  function ajusta() { const m = tope(tx.getComputedTextLength() / 742 * 1000 + 26, 120, 1000), a = (1000 - m) / 2; fondo.f.setAttribute('stroke-dasharray', `${m} 3000`); fondo.f.setAttribute('stroke-dashoffset', -a); for (const q of [fondo.vacio, fondo.lleno]) { const g = m / 1000 * 73, p = t => { const w = (t - 90) * Math.PI / 180; return `${(350 + 321 * Math.cos(w)).toFixed(1)} ${(350 + 321 * Math.sin(w)).toFixed(1)}`; }; q.setAttribute('d', `M${p(-g)}A321 321 0 0 1 ${p(g)}`); } }
  function linea3(b, vs) {
    if (!b) { if (!vs.length || modo !== 'musica') asoma.a(0); else { bajando.hidden = false; asoma.a(1); tx.textContent = 'En cola'; ajusta(); } return; }
    bajando.hidden = false; asoma.a(1); const it = b.item, c = cuenta(b.job), x = it?.status === 'converting' ? 100 : it?.pct || 0; hilo.a(x);
    const cola = c.total > 1 ? `${Math.min(c.hechas + c.mal + 1, c.total)} de ${c.total}` : `${Math.round(x)} %`, t = it ? `Bajando ${corta(it.title, 28)}, ${cola}` : `Buscando ${corta(b.job.title, 30)}`; if (tx.textContent !== t) { tx.textContent = t; ajusta(); } $('.oculto', bajando).textContent = t + '. Ver las descargas';
  }

  titulos.addEventListener('click', () => { titulos.blur(); if (modo === 'musica') abre('lista', {id: repro.lista, a: repro.pista.id}); else if (modo === 'bajada') { const j = (ahora() || {}).job; const g = j && grupo(j.key[1]); g ? abre('lista', {id: g.id, bajando: true}) : abre('cola'); } });
  raiz.addEventListener('pointermove', e => { const [x, y] = alLienzo(e); if (Math.abs(y - v.y) < 34 && !calma.matches) v.onda.toca((x - v.caja[0]) / (v.caja[2] - v.caja[0]), tope(e.movementY * 9 + Math.abs(e.movementX) * -3, -60, 60), 3); });

  const luz = $('#luz'), viva = new Muelle(0, {k: 30, c: 11}); let ultima = 0; oye('sonando', () => viva.a(repro.sonando ? 1 : 0));      // la luz lima del cromo: apagada en silencio, y entre 0,15 y 0,6 con la música
  cadaCuadro(dt => {
    const s = escucha(); liquido.suena(s?.onda, s?.graves || 0, dt);
    const l = Math.round(viva.x * (15 + 45 * Math.min(1, liquido.pulso * 1.15))) / 100; if (l !== ultima) { ultima = l; luz.style.opacity = l; }
    if (repro.sonando && !arrastra) { const d = duracion(); if (d) { A.v = tope(repro.medio.currentTime / d, 0, 1); pintaAguja(); } }
  });
  for (const ev of ['cambio', 'biblioteca', 'pista', 'sonando', 'modo']) oye(ev, dibuja);
  oye('pista', () => { v.onda.toca(.5, 160, 12); v.suelta(6, 4, 10); });
  dibuja();
  return {dibuja, mandos};
}
