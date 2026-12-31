// Lo que sabe el servidor, y lo que se deduce de ello.
import {pide, manda, SIN_SERVIDOR, recuerda} from './util.js';

const oyentes = {};
export const oye = (ev, fn) => (oyentes[ev] ||= []).push(fn);
/** Si uno falla, los demás se enteran igual, y el fallo queda en la consola en vez de parecer que se ha parado el servidor. */
export const emite = (ev, ...a) => oyentes[ev]?.forEach(f => { try { f(...a); } catch (e) { console.error(e); } });

export const estado = {version: 0, jobs: [], library: null, grupos: [], config: null, caido: false, listo: false};
export const VIVO = ['queued', 'running'];
export const BAJANDO = ['downloading', 'converting', 'waiting', 'searching'];

/** Títulos que ya se saben aunque el servidor aún no haya leído el enlace. */
export const titulos = new Map();
/** Título y artista de las canciones pegadas en grupo, por su id de YouTube. */
export const sabidas = new Map();
let sondeo = 0, enCurso = false, cargando = null, otraVez = false;
export async function sondea() {
  clearTimeout(sondeo);
  if (!enCurso) {
    enCurso = true;
    try {
      const s = await pide('state?since=' + estado.version);
      if (estado.caido) { estado.caido = false; emite('caido', false); }
      if (s.jobs) {
        if (s.library !== estado.library) { await biblioteca(); estado.library = s.library; }      // si falla, la versión sigue siendo la de antes y se vuelve a pedir
        const antes = estado.jobs; estado.version = s.version; estado.jobs = s.jobs;
        for (const j of s.jobs) if (!j.items.length) j.title = titulos.get(j.id) || grupo(j.key[1])?.title || sabidas.get(j.key[0])?.title || (/^Leyendo/.test(j.title) && j.status !== 'running' ? j.key[1] ? 'Playlist' : 'Canción sin leer todavía' : j.title);
        emite('cambio', antes);
      }
      if (!estado.listo) { estado.listo = true; emite('cambio', estado.jobs); }
    } catch (e) { if (!estado.caido) { estado.caido = true; emite('caido', true); } }
    enCurso = false;
  }
  sondeo = setTimeout(sondea, vivos().length ? 450 : 900);
}
/** Relee la biblioteca. Quien la pida mientras se está leyendo espera también a la lectura siguiente. */
export function biblioteca() {
  if (cargando) { otraVez = true; return cargando; }
  return cargando = (async () => { try { do { otraVez = false; estado.grupos = (await pide('library')).groups; } while (otraVez); emite('biblioteca'); } finally { cargando = null; } })();
}
export async function configura(datos) {
  estado.config = datos ? await manda('settings', datos) : await pide('settings'); emite('config'); return estado.config;
}
export async function haz(ruta, datos) {
  const j = ruta === 'retry' && estado.jobs.find(j => j.id === datos.id), era = j && j.status; if (j) j.status = 'queued';      // en cola antes de pedirlo: si vuelve a fallar al instante, se nota el cambio
  try { const r = await manda(ruta, datos); sondea(); return r; } catch (e) { if (j) j.status = era; throw e; }
}
export const caido = () => { estado.caido = true; emite('caido', true); };
export {SIN_SERVIDOR, recuerda};

/* ---------- deducciones ---------- */
/** Una parada puede ser cosa de YouTube o de este ordenador (disco lleno, carpeta que no está). */
export const deYoutube = j => /^YouTube/.test(j.message);
export const vivos = () => estado.jobs.filter(j => VIVO.includes(j.status));
export const grupo = id => estado.grupos.find(g => g.id === id);
export const tareaDe = g => g?.kind === 'playlist' ? [...estado.jobs].reverse().find(j => j.key[1] === g.id) : null;
/** Lo que se está bajando ahora mismo: {job, item}. */
export function ahora() {
  const job = estado.jobs.find(j => j.status === 'running'); if (!job) return null;
  const item = job.items.find(i => BAJANDO.includes(i.status)) || null;
  return {job, item};
}
const hechas = j => j.items.filter(i => i.status === 'done' || i.status === 'skipped').length;
export const cuenta = j => ({hechas: hechas(j), total: j.items.filter(i => i.status !== 'left').length, mal: j.items.filter(i => i.status === 'error').length, faltan: j.items.filter(i => i.status === 'pending' || BAJANDO.includes(i.status)).length});
export function nivelDe(g) {
  const j = tareaDe(g); let have = g.have; if (j && VIVO.includes(j.status)) have = Math.max(have, hechas(j));
  return {have, count: Math.max(g.count, 1), vivo: !!j && j.status === 'running' && j.items.some(i => BAJANDO.includes(i.status)), espera: !!j && VIVO.includes(j.status)};
}
const CLASE = {downloading: 'baja', converting: 'baja', waiting: 'espera', searching: 'espera', error: 'fallo'};
/** Canciones de un grupo con su estado: ok, falta, baja, espera o fallo. */
export function filas(g) {
  const j = tareaDe(g), por = j ? new Map(j.items.map(i => [i.id, i])) : null, vivo = j && VIVO.includes(j.status);
  return g.songs.map(s => {
    const i = por?.get(s.id);
    if (s.have) return {...s, st: 'ok'};
    let st = i && CLASE[i.status] || 'falta'; if ((st === 'baja' || st === 'espera') && !vivo) st = 'falta';
    return {...s, st, pct: i?.pct || 0, prepara: i?.status === 'converting', busca: i?.status === 'searching', error: i?.error || ''};
  });
}
/** Canciones que aún tienen que llegar de una descarga en marcha. */
export const quedan = j => j.items.length ? cuenta(j).faltan : j.key[1] ? Math.max(1, (grupo(j.key[1])?.count || 0) - (grupo(j.key[1])?.have || 0)) : 1;
/** Cómo están unas descargas y qué se puede hacer con ellas: detener, seguir, reintentar, limpiar o nada. */
export function resumen(jobs = estado.jobs) {
  const v = jobs.filter(j => VIVO.includes(j.status)); if (v.length) return {que: 'detener', jobs: v, n: v.reduce((a, j) => a + quedan(j), 0)};
  const cortadas = jobs.filter(j => (j.status === 'cancelled' || j.status === 'blocked') && (cuenta(j).faltan || cuenta(j).mal || !j.items.length));
  if (cortadas.length) return {que: 'seguir', jobs: cortadas, n: cortadas.reduce((a, j) => a + quedan(j), 0)};
  const rotas = jobs.filter(j => j.status === 'error' || cuenta(j).mal), n = rotas.reduce((a, j) => a + (cuenta(j).mal || 1), 0);
  if (n) return {que: 'reintentar', jobs: rotas, n};
  return {que: jobs.length ? 'limpiar' : 'nada', jobs, n: 0};
}
/** Avance de todo lo que se baja, para la barra de tareas. */
export function avance() {
  const v = vivos(); if (!v.length) return -1; let a = 0, b = 0;
  for (const j of v) for (const i of j.items) { if (i.status === 'skipped' || i.status === 'left') continue; b++; a += i.status === 'done' || i.status === 'error' || i.status === 'converting' ? 1 : i.status === 'downloading' ? i.pct / 100 : 0; }
  return b ? a / b : 0;
}
