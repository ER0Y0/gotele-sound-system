// Gota: monta el aparato y une las piezas.
import {Muelle, calma, cadaCuadro, despierta, duerme, dormido, recorre, reloj, sigue} from './js/motor.js';
import {$, el, svg, icono, cambiaIcono, enlacesEn, manda, tope, recuerda, plural, SIN_SERVIDOR} from './js/util.js';
import {Silueta, elipse, pastilla} from './js/formas.js';
import {Liquido} from './js/liquido.js';
import {biblioteca, deYoutube, estado, oye, emite, sondea, configura, haz, vivos, resumen, avance, cuenta, grupo, VIVO, caido} from './js/estado.js';
import {repro, alterna, siguiente, anterior, busca, instante, duracion, ponVolumen, pon} from './js/reproductor.js';
import {capa, pieza, coloca, mando, anima, foco, escala, alLienzo, rem, manejo} from './js/piel.js';
import {lente} from './js/lente.js';
import {ampollas, sueltas} from './js/biblioteca.js';
import {canciones} from './js/canciones.js';
import {creaPlaca} from './js/placa.js';

const E = window.escritorio, raiz = $('#gota'), mira = new URLSearchParams(location.search), prueba = mira.has('prueba');      // ?prueba: deja a mano las piezas para dev/revisar.py
if (prueba && +mira.get('ritmo')) reloj.ritmo = +mira.get('ritmo');
const geo = await (await fetch('piel/geometria.json')).json();
const mide = () => { const c = raiz.getBoundingClientRect(); Object.assign(escala, {k: 2400 / c.width, ox: c.left, oy: c.top}); };
mide(); addEventListener('resize', mide);
const liquido = new Liquido($('#liquido'), geo);

/* ---------- la ventana (si la hay) ---------- */
const ventana = {hay: !!E, tam: 'mediano', top: false,
  async lee() { if (E) try { const v = await E.ventana(); ventana.tam = v.size; ventana.top = v.top; } catch {} },
  tamano(t) { ventana.tam = t; E?.tamano(t); }, delante(si) { ventana.top = si; E?.delante(si); },
  minimiza() { if (!E) return; recorre(150, t => { raiz.style.transform = `scale(${1 - t * .06}) translateY(${t * 2}%)`; }).then(() => { E.minimizar(); raiz.style.transform = ''; duerme(true); }); }};
ventana.lee();
addEventListener('focus', () => estado.listo && !estado.caido && biblioteca().catch(() => {}));      // puede haber vuelto el disco de la música
addEventListener('focus', () => dormido() && !document.hidden && duerme(false)); addEventListener('pointermove', () => dormido() && !document.hidden && duerme(false)); addEventListener('keydown', () => dormido() && duerme(false), true);
E?.alMinimizar?.(si => duerme(si));                      // por si la ventana llega a avisar

/* ---------- capas de la piel ---------- */
capa('cuerpo.webp').then(i => { if (!i) return; $('#cuerpo').src = i.src; ventana.silueta = new Silueta(i, ['cerrar', 'minimizar', 'bola'].map(k => geo.piezas[k]).filter(Boolean)); recorta(); });
function recorta() { if (E?.forma && ventana.silueta) E.forma(ventana.silueta.rectangulos(!$('#grande').hidden || !$('#placa').hidden)); }
if (E?.forma) for (const q of ['#grande', '#placa']) new MutationObserver(recorta).observe($(q), {attributes: true, attributeFilter: ['hidden']});
capa('brillo.webp').then(i => { if (i) $('#brillo').src = i.src; else $('#brillo').remove(); });
capa('luz.webp').then(i => { if (i) $('#luz').style.backgroundImage = `url(${i.src})`; });

/* ---------- lentes y biblioteca ---------- */
const can = canciones(geo, liquido, ventana), abre = (q, d) => can.abre(q, d), aviso = can.aviso;
const amp = ampollas(geo, liquido, {abre, abierta: () => can.grupoAbierto()}); sueltas(geo, liquido, {abre});
const len = lente(geo, liquido, {abre, enGrande: () => grande(true)});
oye('vista', v => { if (v.que === 'lista') amp.muestra(v.datos.id); });
oye('sinmusica', () => aviso('Todavía no hay nada que reproducir. Pega un enlace para empezar.'));
oye('perdida', (p, sigue, esta) => aviso(`${esta ? `«${p.title}» no se puede reproducir: el archivo está dañado o a medias.` : `No encuentro el archivo de «${p.title}». Puede que se haya movido o borrado.`}${sigue ? ' Pongo la siguiente.' : ''}`, {mal: true, ms: 7000}));

/* ---------- formato ---------- */
{
  const f = geo.formato, caja = $('#formato'), botones = []; estado.formato = recuerda.lee('formato', 'mp3');
  const pinta = () => botones.forEach(b => { const a = Math.min(liquido.tuboA.x, liquido.tuboZ.x), z = Math.max(liquido.tuboA.x, liquido.tuboZ.x), [p, q] = b.pos.t, v = tope((Math.min(z, q) - Math.max(a, p)) / (q - p) * 1.25, 0, 1); b.style.setProperty('--v', v.toFixed(2)); });
  liquido.tuboA.fn = liquido.tuboZ.fn = pinta;
  function elige(id, ya, guarda) {
    const p = f.posiciones.find(p => p.id === id); if (!p) return; const cambia = estado.formato !== id; estado.formato = id; recuerda.pon('formato', id);
    const a = p.t[0] + .035, z = p.t[1] - .035, der = a > liquido.tuboA.t, A = liquido.tuboA, Z = liquido.tuboZ; if (ya) { A.ya(a); Z.ya(z); } else { A.k = der ? 62 : 230; Z.k = der ? 230 : 62; A.c = der ? 11 : 20; Z.c = der ? 20 : 11; A.a(a); Z.a(z); liquido.tubo.onda.toca((p.t[0] + p.t[1]) / 2, 120, 8); }
    botones.forEach(b => { const si = b.pos.id === id; b.setAttribute('aria-checked', si); b.tabIndex = si ? 0 : -1; }); if (cambia) emite('formato', id);
    if (guarda && estado.config && !estado.config.first && !vivos().length) configura({format: id}).catch(() => {});       // queda como formato habitual; con descargas en marcha solo vale para el siguiente enlace
  }
  f.posiciones.forEach((p, i) => {
    const b = el('button', {role: 'radio', 'aria-label': {mp3: 'MP3', m4a: 'M4A', mp4: 'MP4, vídeo'}[p.id], title: {mp3: 'MP3: se oye en cualquier aparato', m4a: 'M4A: algo mejor y más ligero', mp4: 'MP4: con vídeo'}[p.id], onclick: () => elige(p.id, false, true)}, el('span', {clase: 'zona'}), el('span', {clase: 'tinta', textContent: p.id.toUpperCase()}));
    b.pos = p; caja.append(b); mando(b, p.contorno, {capas: false, onda: false, vaso: liquido.tubo}); b.style.setProperty('--giro', p.angulo + 'deg'); botones.push(b);
    b.addEventListener('keydown', e => { const d = {ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1}[e.key]; if (!d) return; e.preventDefault(); e.stopPropagation(); const q = botones[(i + d + 3) % 3]; elige(q.pos.id, false, true); q.focus(); });
  });
  elige(estado.formato, true); pinta(); oye('formato', id => id !== estado.formato && elige(id));
  let primera = true; oye('config', () => { if (primera && estado.config) { primera = false; elige(estado.config.format); } });
}

/* ---------- boca: pegar un enlace ---------- */
const boca = (() => {
  const g = geo.boca, b = $('#pegar'), f = $('#escribir'), campo = $('#enlace'), ayuda = $('#ayuda'), v = liquido.boca, contorno = elipse(g.c, g.a, g.b); let turno = 0;
  mando(b, contorno, {capas: false, vaso: v, onda: false}); coloca(f, g.c[0] - g.a, g.c[1] - g.b, g.c[0] + g.a, g.c[1] + g.b);
  v.hov.fn = null; $('.zona', b).addEventListener('pointermove', e => { if (Math.random() < .10 && !calma.matches) { const [x, y] = alLienzo(e); v.anillos.push({x, y, t: 0, a: .22}); } });
  function gotea() { const [cx, cy] = g.c; v.pulsa(cx, cy, 1.5); setTimeout(() => v.pulsa(cx + 14, cy + 4, .7), 130); v.vivo.a(1); }
  function escribe(texto = '', nota = 'Pulsa Intro para buscarlo') { b.hidden = true; f.hidden = false; campo.value = texto; ayuda.textContent = nota; campo.focus(); campo.select(); v.pulsa(g.c[0], g.c[1], .7); }
  function cierra() { if (f.hidden) return false; f.hidden = true; b.hidden = false; return true; }
  async function usa(texto) {
    const urls = [...new Set(enlacesEn(texto))], url = urls[0];
    if (!url) { escribe(texto?.trim().slice(0, 200) || '', texto?.trim() ? 'Ese enlace no es de YouTube' : 'Pega uno o varios y pulsa Intro'); liquido.mal.x = .8; liquido.mal.a(0); return; }
    if (urls.length > 1) { cierra(); ++turno; gotea(); setTimeout(() => v.vivo.a(0), 1200); const vista = abre('enlaces', {n: turno}); return vista.empieza(enlacesEn(texto)); }
    cierra(); const yo = ++turno, vista = abre('enlace', {url}); vista.buscando(); gotea();
    try { const h = await manda('inspect', {url}); if (yo !== turno || can.actual !== vista) return; vista.hay(url, h); liquido.canciones.onda.toca(.5, -160, 12); }
    catch (x) { if (yo !== turno || can.actual !== vista) return; if (x.message === SIN_SERVIDOR) caido(); vista.mal(x.message, () => usa(url)); }
    finally { if (yo === turno) v.vivo.a(0); }
  }
  async function pega() {
    let t = null; try { t = E ? await E.portapapeles() : await navigator.clipboard.readText(); } catch {}
    if (enlacesEn(t).length) usa(t); else escribe('', t ? 'Lo copiado no es un enlace de YouTube' : 'Pega uno o varios y pulsa Intro');
  }
  b.addEventListener('click', pega); f.addEventListener('submit', e => { e.preventDefault(); usa(campo.value); });
  campo.addEventListener('keydown', e => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); cierra(); b.focus(); } }); campo.addEventListener('blur', () => setTimeout(() => { if (document.activeElement !== campo && !campo.value.trim()) cierra(); }, 120));
  addEventListener('paste', e => { const t = e.clipboardData?.getData('text') || ''; if (e.target.matches?.('input') && e.target !== campo) return; if (e.target === campo && !enlacesEn(t).length) return; e.preventDefault(); usa(t); });
  let encima = 0; addEventListener('dragenter', () => { encima++; v.hov.a(1.4); }); addEventListener('dragleave', () => { if (--encima <= 0) { encima = 0; v.hov.a(0); } });
  addEventListener('dragover', e => { e.preventDefault(); if (e.dataTransfer) e.dataTransfer.dropEffect = 'copy'; }); addEventListener('drop', e => { e.preventDefault(); encima = 0; v.hov.a(0); usa(e.dataTransfer?.getData('text/uri-list') || e.dataTransfer?.getData('text/plain') || ''); });
  oye('escribe', () => escribe()); const llama = () => liquido.llamada.a(estado.listo && !estado.grupos.length && !vivos().length && !calma.matches ? 1 : 0); oye('cambio', llama); oye('biblioteca', llama);
  return {usa, escribe, cierra, pega};
})();

/* ---------- volumen ---------- */
{
  const g = geo.volumen, n = $('#volumen'), v = liquido.volumen, o = $('output', n); mando(n, elipse(g.c, g.r), {capas: false, vaso: v}); coloca(o, 0, 0, 2 * g.r, 2 * g.r); o.append(icono('altavoz'), el('span')); let tira = null;
  const dibuja = () => { const x = repro.mudo ? 0 : repro.volumen, p = Math.round(repro.volumen * 100); v.nivel.a(x ? .10 + .86 * x : 0); n.classList.toggle('lleno', x >= .45); n.classList.toggle('rebosa', x >= .66); cambiaIcono(o, repro.mudo || !p ? 'mudo' : 'altavoz'); $('span', o).textContent = repro.mudo ? '' : p; n.setAttribute('aria-valuenow', repro.mudo ? 0 : p); n.setAttribute('aria-valuetext', repro.mudo ? 'Silenciado' : `${p} %`); n.title = repro.mudo ? 'Silenciado. Pulsa para oír' : 'Volumen: rueda o arrastra; un clic silencia'; };
  const z = $('.zona', n); z.addEventListener('wheel', e => { e.preventDefault(); ponVolumen((repro.mudo ? 0 : repro.volumen) - Math.sign(e.deltaY) * .05); v.onda.toca(.5, e.deltaY > 0 ? 80 : -80, 9); }, {passive: false});
  z.addEventListener('pointerdown', e => { if (e.button) return; z.setPointerCapture(e.pointerId); tira = {y: e.clientY, v: repro.mudo ? 0 : repro.volumen, mueve: false}; });
  z.addEventListener('pointermove', e => { if (!tira) return; const d = (tira.y - e.clientY) * escala.k; if (Math.abs(d) > 7) tira.mueve = true; if (tira.mueve) ponVolumen(tira.v + d / (2.4 * g.r)); });
  z.addEventListener('pointerup', () => { if (tira && !tira.mueve) ponVolumen(repro.volumen || .5, !repro.mudo && repro.volumen > 0); tira = null; }); z.addEventListener('pointercancel', () => { tira = null; });
  n.addEventListener('keydown', e => { const d = {ArrowUp: .05, ArrowRight: .05, ArrowDown: -.05, ArrowLeft: -.05, PageUp: .2, PageDown: -.2}[e.key]; if (d) ponVolumen((repro.mudo ? 0 : repro.volumen) + d); else if (e.key === 'Enter' || e.key === ' ') ponVolumen(repro.volumen || .5, !repro.mudo); else if (e.key === 'Home') ponVolumen(0); else if (e.key === 'End') ponVolumen(1); else return; e.preventDefault(); e.stopPropagation(); });
  oye('volumen', dibuja); oye('encendida', dibuja); dibuja();
}

/* ---------- píldora: la puerta a las descargas, siempre a mano ---------- */
{
  const g = geo.pildora, b = $('#pildora'), t = $('.rotulo', b); mando(b, pastilla(g.c, g.ancho, g.alto, g.r));
  const dibuja = () => { const r = resumen(), texto = r.que === 'detener' ? `Descargas: ${r.n.toLocaleString('es')}` : 'Descargas'; b.dataset.que = r.que; if (t.textContent !== texto) t.textContent = texto; b.title = {detener: 'Ver lo que se está descargando', seguir: 'Hay descargas detenidas', reintentar: plural(r.n, 'canción no se ha podido descargar', 'canciones no se han podido descargar')}[r.que] || 'Ver las descargas'; };
  b.addEventListener('click', () => { if (can.actual?.que === 'cola') can.vuelve(); else abre('cola', {tab: 'todo'}); });
  oye('cambio', dibuja); oye('biblioteca', dibuja); dibuja();
}

/* ---------- teclas curvas ---------- */
{
  const nav = $('#teclas'); let ids = null;
  const hacer = {
    nuevas: async () => { const n = estado.grupos.filter(g => g.kind === 'playlist').length; if (!n) return aviso('Aún no tienes playlists. Pega el enlace de una y Gotele buscará sus novedades.'); const r = await haz('sync'); emite('buscanuevas', r.ids); aviso(`Buscando canciones nuevas en ${plural(n, 'playlist', 'playlists')}.`); },
    carpeta: () => haz('folder'), ajustes: () => can.actual?.que === 'ajustes' ? can.vuelve() : abre('ajustes'),
  };
  for (const k of geo.teclas) {
    const a = k.arco, [cx, cy] = a.c, r = a.r + 9.5, pto = g => [cx + r * Math.cos(g * Math.PI / 180), cy + r * Math.sin(g * Math.PI / 180)], p0 = pto(k.angulo + 26), p1 = pto(k.angulo - 26), nombre = {nuevas: 'Nuevas', carpeta: 'Carpeta', ajustes: 'Ajustes'}[k.id];
    const b = el('button', {'aria-label': {nuevas: 'Buscar canciones nuevas', carpeta: 'Abrir la carpeta de música', ajustes: 'Ajustes'}[k.id], title: {nuevas: 'Buscar canciones nuevas en tus playlists', carpeta: 'Abrir la carpeta de música', ajustes: 'Ajustes'}[k.id], onclick: async () => { try { await hacer[k.id](); } catch (x) { aviso(x.message, {mal: true}); } }}, el('span', {clase: 'zona'}));
    nav.append(b); mando(b, k.contorno); const c = [parseFloat(b.style.left) * 100, parseFloat(b.style.top) * 100, parseFloat(b.style.width) * 100, parseFloat(b.style.height) * 100];
    b.append(svg('svg', {class: 'tinta', viewBox: c.join(' '), 'aria-hidden': 'true'}, svg('path', {id: 'arco-' + k.id, d: `M${p0.join(' ')}A${r} ${r} 0 0 0 ${p1.join(' ')}`, fill: 'none'}), svg('text', {}, Object.assign(svg('textPath', {href: '#arco-' + k.id, startOffset: '50%'}), {textContent: nombre}))));
    b.style.setProperty('--nx', rem(-7 * Math.cos(k.angulo * Math.PI / 180))); b.style.setProperty('--ny', rem(7 * Math.sin(k.angulo * Math.PI / 180)));
  }
  oye('buscanuevas', x => { ids = {ids: x, t: Date.now()}; });
  oye('cambio', () => { if (!ids) return; const js = estado.jobs.filter(j => ids.ids.includes(j.id)); if (!js.length || js.some(j => VIVO.includes(j.status))) return; const n = js.reduce((a, j) => a + j.items.filter(i => i.status === 'done').length, 0); if (js.every(j => j.status === 'done')) aviso(n ? `${plural(n, 'canción nueva', 'canciones nuevas')} en tu biblioteca.` : 'No hay canciones nuevas. Lo tienes todo.'); ids = null; });
}

/* ---------- lo que pasa con las descargas ---------- */
{
  oye('descarga', tab => { abre('cola', {tab}); liquido.boca.pulsa(...geo.boca.c, .8); });
  oye('cambio', antes => {
    const v = new Map((antes || []).map(j => [j.id, j]));
    for (const j of estado.jobs) {
      const a = v.get(j.id) || (estado.listo ? {status: 'queued', items: []} : null); if (!a) continue; const ia = new Map(a.items.map(i => [i.id, i.status])), nuevas = j.items.filter(i => i.status === 'done' && ia.has(i.id) && ia.get(i.id) !== 'done').length, fin = VIVO.includes(a.status) && !VIVO.includes(j.status);
      if (nuevas) { liquido.celebra(fin && j.status === 'done'); const i = estado.grupos.findIndex(g => g.id === j.key[1]), f = amp.frascos.find(f => f.b.grupo?.id === (j.key[1] || (j.format === 'mp4' ? 'video' : 'single'))); if (i >= 0 && f) f.v.pulsa((f.v.caja[0] + f.v.caja[2]) / 2, (f.v.caja[1] + f.v.caja[3]) / 2, .8); }
      if (fin && j.status === 'blocked') aviso(deYoutube(j) ? `${j.message} Espera un rato y pulsa Seguir descargando. Si se repite, pon la pausa larga en Ajustes.` : `${j.message} Cuando lo arregles, pulsa Seguir descargando.`, {mal: true, ms: 14000});
      else if (fin && j.status === 'error') aviso(`${j.title}: ${j.message}`, {mal: true, ms: 9000});
      else if (fin && j.status === 'done') { const c = cuenta(j); if (c.mal) aviso(`${j.title}: ${plural(c.mal, 'canción no se ha podido descargar', 'canciones no se han podido descargar')}.`, {mal: true}); else if (nuevas && !j.key[1] && vivos().some(q => !q.key[1])) continue; else if (nuevas && !j.key[1] && estado.jobs.filter(q => !q.key[1] && q.status === 'done').length > 1) aviso('Ya han llegado todas las canciones sueltas.'); else if (nuevas) aviso(c.total > 1 ? `${j.title} ya está completa.` : `${j.title} ya está descargada.`, {accion: c.total === 1 ? ['Escuchar', () => { const g = grupo(j.format === 'mp4' ? 'video' : 'single'), s = g?.songs.find(s => s.id === j.items[0].id); if (s) pon(s, g.id); }] : null}); }
    }
    const p = avance(); if (p !== ventana.prog) { ventana.prog = p; E?.progreso(p); }
  });
  oye('caido', si => { raiz.classList.toggle('caida', si); if (si) { if (can.actual?.que !== 'apagada' && !apagando) abre('parada'); liquido.luz.a(.62); } else { liquido.luz.a(1); if (can.actual?.que === 'parada') can.vuelve(); } });
  E?.alCaer?.(() => caido()); 
  // si el sondeo dice que hay algo vivo, el bucle sigue a medio ritmo
  sigue.push(() => vivos().length ? 1 : 0);
}

/* ---------- vídeo en grande ---------- */
let enGrande = false;
const grande = (() => {
  const n = $('#grande'), barra = $('.barra', n), t = el('span'), linea = el('div', {clase: 'linea'}, el('i')), ch = (ic, tx, fn) => { const b = el('button', {clase: 'chico', 'aria-label': tx, title: tx, onclick: fn}, icono(ic)); b.dataset.icono = ic; b.dataset.redondo = 1; anima(b); return b; }; const pl = ch('pausa', 'Pausa', () => alterna());
  barra.append(pl, ch('siguiente', 'Siguiente', () => siguiente()), linea, t, document.fullscreenEnabled && !E ? ch('grande', 'Pantalla completa', () => document.fullscreenElement ? document.exitFullscreen() : n.requestFullscreen()) : '', ch('chico', 'Volver a la lente', () => pon(false)));
  const [cx, cy] = geo.lente.c, X = 160, Y = 175, W = 2080, H = 1170, m = new Muelle(0, {k: 70, c: 14, fn: x => { x = tope(x, 0, 1.04); const r = 340 + (1290 - 340) * x; n.style.clipPath = x > .995 ? '' : `circle(${rem(r)} at ${rem(cx - X + (W / 2 - cx + X) * x)} ${rem(cy - Y + (H / 2 - cy + Y) * x)})`; if (!enGrande && x < .02) { n.hidden = true; } }}), asoma = new Muelle(0, {k: 160, c: 20, fn: x => { barra.style.transform = `translateY(${rem((1 - x) * 170)})`; }}); let fin = 0;
  const quieta = () => { clearTimeout(fin); asoma.a(1); fin = setTimeout(() => { if (!repro.medio.paused && !barra.matches(':hover, :focus-within')) asoma.a(0); }, 2200); };
  n.addEventListener('pointermove', quieta); n.addEventListener('focusin', quieta); $('#medio').addEventListener('click', () => alterna()); $('#medio').addEventListener('dblclick', () => pon(false)); linea.addEventListener('pointerdown', e => { const v = e => { const c = linea.getBoundingClientRect(); busca((e.clientX - c.left) / c.width * duracion()); }; v(e); linea.setPointerCapture(e.pointerId); linea.onpointermove = v; linea.onpointerup = () => { linea.onpointermove = null; }; });
  const tiempo = () => { if (!enGrande) return; const d = duracion(), a = instante(); $('i', linea).style.transform = `scaleX(${d ? a / d : 0})`; const f = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`; t.textContent = `${f(a)} / ${f(d)}`; }; oye('tiempo', tiempo); oye('sonando', () => { cambiaIcono(pl, repro.medio.paused ? 'play' : 'pausa'); pl.setAttribute('aria-label', repro.medio.paused ? 'Reproducir' : 'Pausa'); });
  oye('pista', p => { if (enGrande && !p.key.endsWith('|mp4')) pon(false); });
  function pon(si) { if (si === enGrande) return; enGrande = si; if (document.fullscreenElement) document.exitFullscreen(); if (si) { n.hidden = false; quieta(); tiempo(); } raiz.classList.toggle('grande', si); m.a(si ? 1 : 0); }
  return pon;
})();

const placa = creaPlaca(raiz, liquido); oye('novedad', placa.muestra);

/* ---------- minimizar y cerrar ---------- */
let apagando = false;
async function apaga() {
  if (apagando) return; apagando = true; repro.medio.pause(); can.calla(); raiz.classList.add('apagada');
  liquido.luz.k = 60; liquido.luz.c = 15; liquido.luz.a(0); for (const v of liquido.vasos) if (v !== liquido.canciones) { v.nivel.k = 70; v.nivel.c = 14; v.nivel.a(0); v.borbotea = 0; } liquido.arte.hay.a(0); liquido.aro.ver.a(0);
  const n0 = liquido.canciones.nivel.x; await recorre(480, t => { liquido.canciones.nivel.ya(Math.min(1, n0) * (1 - t)); can.moja(); });
  if (E) return E.cerrar(); await manda('quit').catch(() => {}); abre('apagada'); liquido.luz.a(.5); liquido.canciones.nivel.ya(1);
}
function cierra(ya) { placa.quita(); if (!ya && vivos().length && !estado.caido) abre('cerrar', {si: apaga}); else apaga(); }
oye('cerrar', cierra);
for (const [id, ic, fn] of [['minimizar', 'raya', () => ventana.minimiza()], ['cerrar', 'equis', () => cierra()]]) {
  const b = $('#' + id), g = geo.piezas[id]; coloca(b, g.c[0] - g.r, g.c[1] - g.r, g.c[0] + g.r, g.c[1] + g.r); b.dataset.redondo = 1; anima(b); b.addEventListener('click', fn);
  const mete = (p, clase) => { if (!p) return; const i = el('img', {src: p.src, alt: '', clase}); Object.assign(i.style, {width: rem(p.w), height: rem(p.h), left: rem(g.r - p.ax), top: rem(g.r - p.ay)}); b.prepend(i); };
  Promise.all([pieza(geo, id), g.encendida && pieza(geo, id, g.encendida)]).then(([p, q]) => { mete(q, 'viva'); mete(p, ''); if (!g.encendida) b.append(icono(ic)); });
}
if (!E) $('#minimizar').hidden = true;

/* ---------- mover la ventana y dejar pasar el clic donde no hay aparato ---------- */
{
  const INTERACTIVO = 'button, input, [role=slider], .zona, .rollo, .cuerpo, .via, #bola, #grande, #canciones, #placa .dentro, circle, .fondo'; let mueve = null, ux = 0, uy = 0, vx = 0, vy = 0, pasa = null;
  const fin = () => { if (!mueve) return; mueve = null; E?.arrastrar(false); raiz.classList.remove('moviendo'); };
  raiz.addEventListener('pointerdown', e => { if (e.button || e.target.closest(INTERACTIVO)) return; if (ventana.silueta && !ventana.silueta.dentro(...alLienzo(e))) return; document.activeElement?.blur?.(); mueve = {x: screenX, y: screenY}; ux = E ? screenX : px; uy = E ? screenY : py; vx = vy = 0; raiz.setPointerCapture(e.pointerId); raiz.classList.add('moviendo'); E?.arrastrar(true); despierta(500); });
  for (const f of ['pointerup', 'pointercancel', 'lostpointercapture']) raiz.addEventListener(f, fin); addEventListener('blur', fin);
  let px = 0, py = 0; raiz.addEventListener('pointermove', e => { if (mueve && !E) { px += e.movementX; py += e.movementY; } });      // en el navegador no hay ventana que mover, pero el líquido responde igual
  cadaCuadro(dt => {      // la velocidad se suaviza: la ventana salta a otro ritmo que los cuadros
    if (!mueve && !vx && !vy) return; despierta(900); const x = E ? screenX : px, y = E ? screenY : py, k = Math.min(1, dt * 22), q = escala.k / Math.max(dt, .004);
    let nx = vx + ((mueve ? (x - ux) * q : 0) - vx) * k, ny = vy + ((mueve ? (y - uy) * q : 0) - vy) * k; if (Math.hypot(nx, ny) < 8) nx = ny = 0;
    ux = x; uy = y; if (Math.hypot(nx - vx, ny - vy) > 4) liquido.mueve(nx - vx, ny - vy); vx = nx; vy = ny;
  });
  if (E) addEventListener('mousemove', e => { if (mueve || e.buttons) return; const [x, y] = alLienzo(e), s = !(enGrande && !$('#grande').hidden && x > 160 && x < 2240 && y > 175 && y < 1345) && !placa.dentro(x, y) && !!ventana.silueta && !ventana.silueta.dentro(x, y); if (s !== pasa) { pasa = s; E.atravesar(s); } });
}

/* ---------- teclado ---------- */
foco(raiz);
addEventListener('keydown', e => {
  const enTexto = e.target.matches?.('input:not([type=radio])'), ctrl = e.ctrlKey || e.metaKey, t = e.key;
  if (ctrl && t.toLowerCase() === 'f') { e.preventDefault(); if (can.actual?.que !== 'lista') { const i = can.inicio(); if (i[0] !== 'lista') return; abre(...i); } can.actual.busca(); return; }
  if (t === 'Escape') { if (placa.visible) placa.quita(); else if (enGrande) grande(false); else if (boca.cierra()) $('#pegar').focus(); else if (!can.esc()) { document.activeElement?.blur?.(); if (can.actual?.que !== 'lista') can.vuelve(); } return; }
  if (enTexto || ctrl && !t.startsWith('Arrow') || e.altKey) return;
  const enBoton = manejo.teclado && e.target.matches?.('button, input, [role=slider], .rollo');
  if (t === ' ' && !enBoton) { e.preventDefault(); if (!e.repeat) { const m = len.mandos.play; m.g.p.a(1); setTimeout(() => m.g.p.a(0), 110); liquido.lente.pulsa(m.g.x, m.g.y, .8); if (!alterna()) emite('sinmusica'); } }
  else if (t === 'ArrowRight' || t === 'ArrowLeft') { if (e.target.type === 'radio') return; e.preventDefault(); const s = t === 'ArrowRight' ? 1 : -1; if (ctrl) s > 0 ? siguiente() : anterior(); else busca(instante() + s * 5); }
  else if (t === 'ArrowUp' || t === 'ArrowDown') { if (e.target.type === 'radio') return; e.preventDefault(); ponVolumen((repro.mudo ? 0 : repro.volumen) + (t === 'ArrowUp' ? .05 : -.05)); }
  else if (t.toLowerCase() === 'm') ponVolumen(repro.volumen || .5, !repro.mudo);
});
addEventListener('contextmenu', e => { if (!e.target.matches('input')) e.preventDefault(); }); addEventListener('dragstart', e => e.preventDefault());

/* ---------- encendido ---------- */
liquido.luz.fn = x => { if (!estado.caido) raiz.style.setProperty('--vida', x > .97 ? 1 : tope(x * 1.35 - .3, 0, 1).toFixed(3)); };
function enciende() {
  const v = liquido.vasos;
  liquido.luz.a(1); raiz.classList.remove('apagada'); emite('encendida'); v.forEach((q, i) => setTimeout(() => q.onda.toca(.3 + Math.random() * .4, 120, 8), 120 * i));
}
let abierta = false;
async function arranca() {
  enciende();
  await Promise.allSettled([configura(), sondea()]); if (abierta) return; abierta = true;
  if (estado.caido) return; if (estado.config?.first) abre('bienvenida'); else abre(...can.inicio());
  novedad();
}
/** Un Gotele nuevo se anuncia una vez por versión, y sin quitar de delante lo que se esté haciendo. */
async function novedad() {
  for (let i = 0; i < 60; i++) {
    const u = estado.config?.update, nuevo = u?.gotele;
    if (nuevo && recuerda.lee('novedad', null) === nuevo) return;
    if (nuevo && !document.hidden && !enGrande && ['lista', 'vacia'].includes(can.actual?.que)) { recuerda.pon('novedad', nuevo); placa.muestra(u); return; }
    if (i > 1 && !nuevo && u?.state !== 'working') return;
    await new Promise(r => setTimeout(r, 1500)); if (!nuevo) await configura().catch(() => {});
  }
}
oye('caido', si => { if (!si && !abierta) arranca(); });
arranca();
if (prueba) window.gota = {liquido, estado, repro, can, reloj, geo, ventana, boca, escala, placa};
