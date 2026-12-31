// El reproductor: un solo elemento <video> para todo, el sonido pasa por un analizador que mueve el líquido.
import {biblioteca, emite, oye, estado, grupo, sondea} from './estado.js';
import {clave, recuerda, tope} from './util.js';
import {sigue, despierta} from './motor.js';

const medio = document.getElementById('medio');
const guardado = recuerda.lee('reproductor', {});
export const repro = {
  medio, pista: null, lista: null, sonando: false, empezado: false,
  volumen: tope(guardado.volumen ?? .8, 0, 1), mudo: !!guardado.mudo, aleatorio: !!guardado.aleatorio, repetir: ['no', 'lista', 'una'].includes(guardado.repetir) ? guardado.repetir : 'no',
};
let mezcla = [], pasadas = [], ctx, analizador, ganancia, ondaDatos, bandas, techo = .12, reintento = 0, pendiente = null;
const guarda = () => recuerda.pon('reproductor', {volumen: repro.volumen, mudo: repro.mudo, aleatorio: repro.aleatorio, repetir: repro.repetir, lista: repro.lista, pista: repro.pista && {...repro.pista}, t: medio.currentTime || 0});
addEventListener('pagehide', guarda);

const ruta = p => `/api/media?key=${encodeURIComponent(p.key)}&id=${encodeURIComponent(p.id)}`;
export const esVideo = p => !!p && p.key.endsWith('|mp4');

function enchufa() {                                  // solo tras un gesto: el navegador no deja antes
  if (ctx || !window.AudioContext) { ctx?.state === 'suspended' && ctx.resume(); return; }
  try {
    ctx = new AudioContext({latencyHint: 'playback'}); const f = ctx.createMediaElementSource(medio);
    analizador = ctx.createAnalyser(); analizador.fftSize = 2048; analizador.smoothingTimeConstant = .72; ganancia = ctx.createGain();
    f.connect(analizador).connect(ganancia).connect(ctx.destination); ondaDatos = new Float32Array(1024); bandas = new Uint8Array(analizador.frequencyBinCount); medio.volume = 1;
  } catch { ctx = null; }
  aplicaVolumen();
}
function aplicaVolumen() { const v = repro.mudo ? 0 : repro.volumen ** 2; if (ganancia) ganancia.gain.setTargetAtTime(v, ctx.currentTime, .02); else medio.volume = v; }
/** Onda y graves de lo que suena, ya nivelados para que un disco flojo mueva igual el líquido. */
export function escucha() {
  if (!analizador || !repro.sonando) return null;
  analizador.getFloatTimeDomainData(ondaDatos); analizador.getByteFrequencyData(bandas);
  let g = 0, pico = 0; for (let i = 1; i < 7; i++) g += bandas[i]; g /= 6 * 255;
  for (let i = 0; i < 1024; i += 8) pico = Math.max(pico, Math.abs(ondaDatos[i]));
  techo = Math.max(pico, techo * .997, .06); const k = .5 / techo; for (let i = 0; i < 1024; i++) ondaDatos[i] *= k;
  return {onda: ondaDatos, graves: Math.max(0, (g - .32) / .68)};
}

/* ---------- la cola: siempre la lista de la que salió la canción ---------- */
const cola = () => { const g = grupo(repro.lista); return g ? g.songs.filter(s => s.have) : []; };
function baraja(primera) { const q = cola().map(clave).filter(k => k !== primera); for (let i = q.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [q[i], q[j]] = [q[j], q[i]]; } mezcla = primera ? [primera, ...q] : q; }
function vecina(paso) {
  const q = cola(), yo = clave(repro.pista); if (!q.length) return null;
  if (!repro.aleatorio) {
    const g = grupo(repro.lista).songs, mia = g.findIndex(s => clave(s) === yo), i = mia < 0 ? g.findIndex(s => s.id === repro.pista?.id) : mia;
    for (let k = i + paso; k >= 0 && k < g.length; k += paso) if (g[k].have) return g[k];
    return repro.repetir === 'lista' ? (paso > 0 ? q[0] : q.at(-1)) : null;
  }
  const nuevas = q.map(clave).filter(k => !mezcla.includes(k)); for (const k of nuevas) { const i = mezcla.indexOf(yo) + 1; mezcla.splice(i + Math.floor(Math.random() * (mezcla.length - i + 1)), 0, k); }   // lo recién descargado también entra
  const i = mezcla.indexOf(yo);
  for (let k = i + paso; k >= 0 && k < mezcla.length; k += paso) { const s = q.find(s => clave(s) === mezcla[k]); if (s) return s; }
  if (paso > 0 && repro.repetir === 'lista') { baraja(); return q.find(s => clave(s) === mezcla[0]) || q[0]; }
  return null;
}

function carga(s, lista) {
  repro.pista = {key: s.key, id: s.id, title: s.title, artist: s.artist, duration: s.duration}; repro.lista = lista; repro.error = null;
  medio.src = ruta(s); pendiente = null; ficha(); guarda(); emite('pista', repro.pista);
}
export function pon(s, lista, seguida = false) {
  if (!s?.have) return false;
  enchufa(); repro.empezado = true;
  if (repro.aleatorio && !seguida) { repro.lista = lista; baraja(clave(s)); }
  if (!seguida) reintento = 0;
  carga(s, lista); toca(); return true;
}
/** Toda la lista en orden aleatorio, sin elegir por cuál empezar. */
export function ponTodo(lista) {
  const q = (grupo(lista)?.songs || []).filter(s => s.have), otras = q.filter(s => clave(s) !== clave(repro.pista)), de = otras.length ? otras : q;
  if (!de.length) return false;
  repro.aleatorio = true; if (repro.repetir === 'una') repro.repetir = 'no'; emite('modo'); return pon(de[Math.floor(Math.random() * de.length)], lista);
}
function toca() {
  enchufa(); repro.empezado = true;
  if (medio.error && repro.pista) { pendiente = medio.currentTime || pendiente; medio.src = ruta(repro.pista); }      // el archivo faltaba y puede haber vuelto
  medio.play().catch(e => { if (e.name === 'NotAllowedError') emite('sonando', false); }); }
export function alterna() {
  if (!repro.pista) {                                 // nada elegido: suena lo primero que haya
    const g = grupo(repro.lista) || estado.grupos.find(g => g.songs.some(s => s.have)), q = g?.songs.filter(s => s.have) || [];
    if (!q.length) return false;
    return pon(repro.aleatorio ? q[Math.floor(Math.random() * q.length)] : q[0], g.id);
  }
  if (medio.paused || medio.error) toca(); else medio.pause();
  return true;
}
export function siguiente(sola = false) {
  if (!repro.pista) return alterna();
  if (sola && repro.repetir === 'una') { medio.currentTime = 0; toca(); return true; }
  const s = vecina(1); if (s) { pasadas.push(repro.pista); if (pasadas.length > 100) pasadas.shift(); return pon(s, repro.lista, true); }
  if (sola) { medio.pause(); medio.currentTime = 0; }
  return false;
}
export function anterior() {
  if (!repro.pista) return alterna();
  if (medio.currentTime > 3) { medio.currentTime = 0; return true; }
  const s = vecina(-1); if (s) return pon(s, repro.lista, true);
  medio.currentTime = 0; return true;
}
export const duracion = () => Number.isFinite(medio.duration) && medio.duration > 0 ? medio.duration : repro.pista?.duration || 0;
export function busca(t) { const d = duracion(); if (!repro.pista || !d) return; t = tope(t, 0, d - .15); if (medio.readyState) medio.currentTime = t; else pendiente = t; despierta(400); emite('tiempo'); }
export function ponVolumen(v, mudo = false) { repro.volumen = tope(v, 0, 1); repro.mudo = mudo; aplicaVolumen(); guarda(); emite('volumen'); }
export function ponAleatorio(si) { repro.aleatorio = si; if (si) baraja(clave(repro.pista)); guarda(); emite('modo'); }
export function ponRepetir(m) { repro.repetir = m; guarda(); emite('modo'); }

medio.addEventListener('playing', () => { repro.sonando = true; repro.empezado = true; reintento = 0; despierta(200); emite('sonando', true); });
for (const ev of ['pause', 'waiting', 'emptied']) medio.addEventListener(ev, () => { if (ev === 'waiting' && !medio.paused) return; repro.sonando = false; guarda(); emite('sonando', false); });
medio.addEventListener('ended', () => { repro.sonando = false; if (!siguiente(true)) emite('sonando', false); });
medio.addEventListener('loadedmetadata', () => { if (pendiente != null) { medio.currentTime = tope(pendiente, 0, medio.duration - .2); pendiente = null; } posicion(); emite('tiempo'); });
for (const ev of ['timeupdate', 'seeked']) medio.addEventListener(ev, () => emite('tiempo'));
setInterval(() => repro.sonando && guarda(), 5000);
medio.addEventListener('error', async () => {
  if (!repro.pista || !medio.getAttribute('src')) return;
  const rota = repro.pista, queria = repro.empezado; repro.sonando = false; repro.error = clave(rota); emite('sonando', false);
  estado.library = null; estado.version = 0; await sondea(); await biblioteca().catch(() => {});      // si ya había una consulta a medias, sondea no espera
  if (!queria || estado.caido) return;
  const s = reintento++ < 5 ? vecina(1) : null, sigueAhi = !!grupo(repro.lista)?.songs.find(q => q.id === rota.id)?.have; emite('perdida', rota, !!s && s.id !== rota.id, sigueAhi);
  if (s && s.id !== rota.id) setTimeout(() => { if (repro.pista === rota) pon(s, repro.lista, true); }, 1500);
});

/* ---------- ficha de Windows y teclas multimedia ---------- */
const ms = navigator.mediaSession;
function ficha() {
  if (!ms || !window.MediaMetadata) return; const p = repro.pista;
  ms.metadata = new MediaMetadata({title: p.title || '', artist: p.artist || '', album: grupo(repro.lista)?.title || 'Gotele Sound System', artwork: [{src: `${location.origin}/api/cover?key=${encodeURIComponent(p.key)}&id=${encodeURIComponent(p.id)}`, sizes: '720x720', type: 'image/jpeg'}]});
}
function posicion() { try { if (Number.isFinite(medio.duration)) ms?.setPositionState?.({duration: medio.duration, playbackRate: 1, position: Math.min(medio.currentTime, medio.duration)}); } catch {} }
medio.addEventListener('seeked', posicion); medio.addEventListener('playing', () => { if (ms) ms.playbackState = 'playing'; posicion(); }); medio.addEventListener('pause', () => { if (ms) ms.playbackState = 'paused'; });
if (ms) for (const [a, f] of Object.entries({play: () => (medio.paused || medio.error) && alterna(), pause: () => medio.pause(), previoustrack: anterior, nexttrack: () => siguiente(), seekto: d => busca(d.seekTime), seekbackward: d => busca(medio.currentTime - (d.seekOffset || 10)), seekforward: d => busca(medio.currentTime + (d.seekOffset || 10)), stop: () => medio.pause()})) { try { ms.setActionHandler(a, f); } catch {} }

sigue.push(() => repro.sonando ? 2 : 0);
/** Al abrir: vuelve a dejar puesta, en pausa, la canción de la última vez. */
let vuelta = false;
oye('biblioteca', () => {
  if (vuelta || repro.pista) return; vuelta = true;
  const g = grupo(guardado.lista), s = g?.songs.find(s => s.have && s.id === guardado.pista?.id); repro.lista = g?.id || null;
  if (s) { carga(s, g.id); pendiente = guardado.t || 0; if (pendiente > duracion() - 5) pendiente = 0; if (repro.aleatorio) baraja(clave(s)); emite('tiempo'); }
});
/** Tiempo que se debe enseñar, también antes de que el archivo se haya cargado. */
export const instante = () => pendiente ?? medio.currentTime ?? 0;
