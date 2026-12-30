// En la web no hay motor: este archivo contesta como lo haría el de verdad, con canciones inventadas.
// La interfaz es la de la app, sin cambios. Nada sale a internet ni se descarga de YouTube.
{
  const base = new URL('.', location.href).href, padre = window.parent !== window ? window.parent : null;
  try { for (const k of ['reproductor', 'lista']) localStorage.removeItem('gota.' + k); } catch {}

  /* ---------- la ventana: la mueve la página de fuera ---------- */
  const avisa = (que, dato) => padre?.aparato?.(que, dato);
  const ENLACE = 'https://www.youtube.com/playlist?list=PLgotas';
  window.escritorio = {
    atravesar: si => avisa('atravesar', si), arrastrar: si => avisa('arrastrar', si), minimizar: () => avisa('minimizar'), cerrar: () => avisa('cerrar'),
    delante() {}, progreso() {}, tamano: t => avisa('tamano', t), portapapeles: async () => ENLACE, ventana: async () => ({size: 'mediano', top: false}), alCaer() {}, alMinimizar: f => { window.oculta = f; },
  };
  for (const k of ['screenX', 'screenY']) Object.defineProperty(window, k, {get: () => 0, configurable: true});      // el balanceo lo manda la página, que sabe cuánto se mueve de verdad
  history.replaceState(null, '', '?prueba');

  // Hasta que no se toca el aparato, la rueda sigue moviendo la página
  let usado = false; addEventListener('pointerdown', () => { usado = true; avisa('tocado'); }, true); addEventListener('blur', () => { usado = false; });
  addEventListener('wheel', e => { if (!usado) e.stopImmediatePropagation(); }, {capture: true, passive: true});

  /* ---------- biblioteca ---------- */
  const espera = ms => new Promise(f => setTimeout(f, ms));
  let grupos = [], trabajos = [], version = Date.now(), rev = 1, turno = 1, cancion;
  const cambia = () => { version++; };
  const AJUSTES = {app: 'gota', first: false, music: 'C:\\Users\\Tú\\Music', videos: '', format: 'mp3', mp3_quality: 'normal', video_height: 1080, pause: 'normal', auto_update: true, videos_default: 'C:\\Users\\Tú\\Music\\Vídeos', update: {version: '', state: 'idle', message: ''}};
  const lista = fetch(base + 'canciones.json').then(r => r.json()).then(L => {
    cancion = (i, key) => ({id: 'demo' + String(i).padStart(7, '0'), title: L[i][0], artist: L[i][1], duration: null, key: key || null, have: !!key});
    const hecho = (id, title, format, de, n, have) => { const carpeta = (format === 'mp4' ? 'Vídeos/' : '') + title + '|' + format; grupos.push({kind: 'playlist', id, title, format, count: n, have, carpeta, songs: Array.from({length: n}, (_, k) => cancion(de + k, k < have && carpeta))}); };
    hecho('PLcromado', 'Verano cromado', 'mp3', 0, 48, 41); hecho('PLpared', 'Gotas en la pared', 'm4a', 60, 23, 23); hecho('PLcoche', 'Para el coche', 'mp3', 90, 36, 17); hecho('PLcine', 'Mercurio en bucle', 'mp4', 180, 6, 6); hecho('PLnoche', 'Pradera de noche', 'mp3', 140, 24, 9);
    const sueltas = [230, 231, 232, 233].map(i => cancion(i, 'Canciones sueltas|mp3')); grupos.push({kind: 'single', id: 'single', title: 'Canciones sueltas', format: null, count: 4, have: 4, songs: sueltas});
  });

  /* ---------- descargas de mentira ---------- */
  const pon = (que, v) => { Object.assign(que, v); cambia(); };
  function encola(video, plist, fmt) {
    const viejo = trabajos.find(j => j.key[1] === plist && plist && ['queued', 'running'].includes(j.status)); if (viejo) return viejo.id;
    trabajos = trabajos.filter(j => !(plist && j.key[1] === plist));
    const g = grupos.find(g => g.id === plist), j = {id: String(turno++), key: [video, plist, fmt], format: fmt, limit: null, status: 'queued', title: g?.title || (plist ? 'Domingo líquido' : 'Leyendo el enlace'), folder: null, items: [], message: '', left: []};
    trabajos.push(j); cambia(); trabaja(); return j.id;
  }
  let ocupado = false;
  async function trabaja() {
    if (ocupado) return; ocupado = true;
    for (let j; (j = trabajos.find(j => j.status === 'queued'));) {
      pon(j, {status: 'running'}); await espera(500); const [video, plist, fmt] = j.key; let g = grupos.find(g => g.id === (plist || 'single'));
      if (plist && !g) { g = {kind: 'playlist', id: plist, title: 'Domingo líquido', format: fmt, count: 12, have: 0, carpeta: 'Domingo líquido|' + fmt, songs: Array.from({length: 12}, (_, k) => cancion(200 + k))}; grupos.unshift(g); rev++; }
      const canciones = plist ? g.songs : [cancion(240 + turno % 40)]; if (!plist) j.title = canciones[0].title;
      j.items = canciones.map(s => ({id: s.id, title: s.title, artist: s.artist, duration: 200, status: s.have ? 'skipped' : 'pending', pct: s.have ? 100 : 0, error: '', source: null})); cambia();
      for (const i of j.items) {
        if (i.status !== 'pending') continue; if (j.para) break;
        if (Math.random() < .16) { pon(i, {status: 'searching'}); await espera(1500); }      // a veces el vídeo ya no está y se busca en otro
        for (let p = 0; p < 100 && !j.para;) { p = Math.min(100, p + 3 + Math.random() * 7); pon(i, {status: 'downloading', pct: Math.round(p * 10) / 10, speed: 3e6 + Math.random() * 2e6, eta: 3}); await espera(110); }
        if (j.para) { pon(i, {status: 'pending', pct: 0}); break; }
        pon(i, {status: 'converting'}); await espera(420); pon(i, {status: 'done', pct: 100});
        const s = plist ? g.songs.find(s => s.id === i.id) : canciones[0]; s.have = true; s.key = plist ? g.carpeta : (fmt === 'mp4' ? 'Vídeos|mp4' : 'Canciones sueltas|' + fmt); if (!plist) { g.songs.unshift(s); g.count++; } g.have++; rev++; cambia(); await espera(260);
      }
      pon(j, {status: j.para ? 'cancelled' : 'done'}); j.para = false;
    }
    ocupado = false;
  }

  /* ---------- respuestas ---------- */
  class Mal extends Error {}
  const enlaces = t => [...String(t || '').matchAll(/(?:youtube\.com|youtu\.be)\/\S+/gi)].map(m => { const u = m[0], p = /[?&]list=([\w-]+)/.exec(u)?.[1] || null, v = p ? null : /(?:v=|youtu\.be\/|shorts\/)([\w-]{6,})/.exec(u)?.[1] || 'demo0000240'; return {video: v, playlist: p && 'PLgotas'}; });
  const RUTAS = {
    async inspect({url}) {
      await espera(1100); const e = enlaces(url)[0]; if (!e) throw new Mal('Ese enlace no es de YouTube.'); const L = {bitrate: {mp3: 190, m4a: 130, mp4: 2500}, free: {mp3: 4e11, m4a: 4e11, mp4: 4e11}};
      return e.playlist ? {video: null, playlist: 'PLgotas', list: {title: 'Domingo líquido', count: 12, seconds: 2610, covers: []}, ...L} : {video: e.video, playlist: null, single: {title: 'Cristal líquido', channel: 'Los Satélites', seconds: 214, gone: false}, ...L};
    },
    jobs: ({url, format}) => { const e = enlaces(url)[0]; return {id: encola(e.video, e.playlist, format)}; },
    links: ({urls}) => ({links: enlaces([urls].flat().join(' ')).map(e => ({...e, title: null})), repeated: 0, bad: 0}),
    peek: () => ({title: null, artist: ''}),
    many: ({urls, format}) => ({ids: enlaces([urls].flat().join(' ')).map(e => encola(e.video, e.playlist, format))}),
    sync: ({id}) => ({ids: grupos.filter(g => g.kind === 'playlist' && (!id || g.id === id)).map(g => encola(null, g.id, g.format))}),
    cancel: ({id}) => { const j = trabajos.find(j => j.id === id); if (j) j.status === 'queued' ? pon(j, {status: 'cancelled'}) : j.para = true; return {ok: true}; },
    retry: ({id}) => { const j = trabajos.find(j => j.id === id); if (j) { pon(j, {status: 'queued'}); trabaja(); } return {ok: true}; },
    remove: ({id}) => { const j = trabajos.find(j => j.id === id); if (j?.status === 'running') j.para = true; trabajos = trabajos.filter(j => j.id !== id); cambia(); return {ok: true}; },
    skip: ({id, song}) => { const i = trabajos.find(j => j.id === id)?.items.find(i => i.id === song); if (i?.status === 'pending') pon(i, {status: 'left'}); return {ok: true}; },
    clear: () => { trabajos = trabajos.filter(j => ['queued', 'running'].includes(j.status)); cambia(); return {ok: true}; },
    folder: () => { throw new Mal('En tu ordenador se abriría tu carpeta de música.'); },
    pick: () => { throw new Mal('En la web no hay carpetas. En la app eliges la tuya.'); },
    settings: d => Object.assign(AJUSTES, d), update: () => ({ok: true}), quit: () => ({ok: true}),
  };
  const deVerdad = window.fetch.bind(window), json = (x, status = 200) => new Response(JSON.stringify(x), {status, headers: {'Content-Type': 'application/json'}});
  window.fetch = async (que, op) => {
    const u = String(que); if (!u.startsWith('/api/')) return deVerdad(que, op); await lista; const ruta = u.slice(5).split('?')[0];
    if (ruta === 'state') return json(+u.split('since=')[1] === version ? {version} : {version, jobs: trabajos, playlists: [], library: rev});
    if (ruta === 'library') return json({version: rev, groups: grupos}); if (ruta === 'settings' && !op) return json(AJUSTES);
    try { return json(await RUTAS[ruta](JSON.parse(op?.body || '{}'))); } catch (e) { return json({error: e instanceof Mal ? e.message : 'Eso solo funciona en la app.'}, 400); }
  };
  /* ---------- música y portadas ---------- */
  const desvia = (clase, cambia) => { const d = Object.getOwnPropertyDescriptor(clase.prototype, 'src'); Object.defineProperty(clase.prototype, 'src', {...d, set(v) { d.set.call(this, cambia(String(v))); }}); };
  desvia(HTMLMediaElement, v => { if (!v.startsWith('/api/media')) return v; const q = new URLSearchParams(v.split('?')[1]), n = parseInt(q.get('id').replace(/\D/g, ''), 10) || 0; return base + 'musica/' + (q.get('key').endsWith('|mp4') ? 'v.mp4' : 'abc'[n % 3] + '.mp3'); });
  desvia(HTMLImageElement, v => { const n = /^\/api\/cover|ytimg\.com/.test(v) && /(?:id=|vi\/)\D*(\d+)/.exec(v); return n ? base + `portadas/${parseInt(n[1], 10) % 6}.webp` : v; });
  if (window.MediaMetadata) { const M = window.MediaMetadata; window.MediaMetadata = function (d) { return new M({...d, artwork: []}); }; }
}
