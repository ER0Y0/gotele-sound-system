// Las ampollas (listas) y las tres gotas sueltas.
import {calma} from './motor.js';
import {$, el, icono, plural, tope} from './util.js';
import {estado, oye, grupo, nivelDe, VIVO, BAJANDO} from './estado.js';
import {repro, pon} from './reproductor.js';
import {mando, nombre, ponNombre, marquesina, rem, coloca, anima} from './piel.js';

/** Le dice al líquido dónde cae el texto (en unidades del lienzo), para que la superficie no lo tache. */
function letra(f) {
  const t = f.n.textContent + '|' + f.s.textContent; if (f.medido === t && f.v.letra[1]) return;
  const r = document.createRange(), k = 2400 / $('#gota').getBoundingClientRect().width, x0 = $('#gota').getBoundingClientRect().left; let a = 1e9, b = 0;
  for (const q of [f.n, f.s]) { r.selectNodeContents(q); const c = r.getBoundingClientRect(), m = f.textos.getBoundingClientRect(); if (!c.width) continue; a = Math.min(a, c.left); b = Math.max(b, Math.min(c.right, m.right)); }
  if (b) { f.v.letra = [(a - x0) * k, (b - x0) * k]; f.medido = t; }
}

export function ampollas(geo, liquido, {abre, abierta}) {
  const raiz = $('#ampollas'); let desde = 0, frascos = [];
  frascos = geo.ampollas.map((a, i) => {
    const v = liquido.ampollas[i], n = nombre(), s = el('small'), textos = el('span', {clase: 'textos'}, n, s), b = el('button', {clase: 'frasco vacia', onclick: () => b.grupo && abre('lista', {id: b.grupo.id})}, el('span', {clase: 'zona'}, textos));
    raiz.append(b); const m = mando(b, a.contorno, {capas: false, vaso: v}), x0 = v.caja[0];
    textos.style.left = rem(a.recto[0] - x0 + 4); textos.style.width = rem(a.recto[1] - a.recto[0] + 14); marquesina(b);
    return {b, v, n, s, textos, m};
  });
  const flecha = (dir, a, texto) => {
    const f = el('button', {clase: 'flecha', 'aria-label': texto, title: texto, onclick: () => corre(dir)}, icono(dir < 0 ? 'arriba' : 'abajo')), x = a.x[0] + 62, y = a.y; f.dataset.redondo = 1;
    coloca(f, x - 42, y - 42, x + 42, y + 42); anima(f); raiz.append(f); return f;
  };
  const sube = flecha(-1, geo.ampollas[0], 'Listas anteriores'), baja = flecha(1, geo.ampollas[2], 'Más listas');
  function corre(d) {
    const max = Math.max(0, estado.grupos.length - 3), n = tope(desde + d, 0, max); if (n === desde) { frascos.forEach(f => f.v.onda.toca(.5, d * 50, 9)); return; }
    desde = n; dibuja(d); frascos.forEach(f => f.v.onda.toca(.2 + Math.random() * .6, d * -110, 7));
  }
  raiz.addEventListener('wheel', e => { e.preventDefault(); acumula(e.deltaY); }, {passive: false});
  let suma = 0, reloj = 0; const acumula = y => { suma += y; clearTimeout(reloj); reloj = setTimeout(() => { suma = 0; }, 160); if (Math.abs(suma) >= 50) { corre(Math.sign(suma)); suma = 0; } };
  raiz.addEventListener('keydown', e => {
    const d = {ArrowUp: -1, ArrowDown: 1}[e.key], i = frascos.findIndex(f => f.b === document.activeElement); if (!d || i < 0) return;
    e.preventDefault(); e.stopPropagation(); if (frascos[i + d]?.b.grupo) frascos[i + d].b.focus(); else corre(d);
  });
  function dibuja(dir = 0) {
    const gs = estado.grupos; desde = tope(desde, 0, Math.max(0, gs.length - 3));
    frascos.forEach((f, i) => {
      const g = gs[desde + i], {b, v} = f; b.grupo = g; b.classList.toggle('vacia', !g); b.disabled = !g;
      if (!g) { v.nivel.a(0); v.borbotea = 0; v.vivo.a(0); v.sel.a(0); return; }
      const n = nivelDe(g), x = n.have / n.count, falta = g.kind === 'playlist' && n.have < n.count; ponNombre(f.n, g.title); f.s.textContent = falta ? `${n.have} de ${n.count}` : plural(n.have, g.kind === 'video' ? 'vídeo' : 'canción', g.kind === 'video' ? 'vídeos' : 'canciones');
      v.nivel.a(n.have ? tope(.1 + .9 * x, .12, 1) : .05); v.borbotea = n.vivo ? 5 : 0; v.vivo.a(n.vivo ? 1 : 0); v.sel.a(abierta() === g.id ? 1 : 0); b.dataset.suena = repro.lista === g.id && repro.empezado ? 'si' : 'no';
      b.setAttribute('aria-label', `${g.title}, ${f.s.textContent}${n.vivo ? ', bajando' : ''}`); b.setAttribute('aria-current', abierta() === g.id);
      letra(f);
      if (dir && !calma.matches) f.textos.animate([{transform: `translateY(${dir * .95}rem)`}, {transform: 'translateY(0)'}], {duration: 380, easing: 'cubic-bezier(.2,1.35,.4,1)'});
    });
    sube.hidden = desde === 0; baja.hidden = desde + 3 >= gs.length;
  }
  for (const ev of ['cambio', 'biblioteca', 'pista', 'sonando', 'vista']) oye(ev, () => dibuja());
  return {corre, muestra: id => { const i = estado.grupos.findIndex(g => g.id === id); if (i >= 0 && (i < desde || i > desde + 2)) { const d = i < desde ? -1 : 1; desde = tope(i < desde ? i : i - 2, 0, 999); dibuja(d); } }, frascos};
}

export function sueltas(geo, liquido, {abre}) {
  const raiz = $('#sueltas');
  const gotas = geo.sueltas.map((a, i) => {
    const v = liquido.sueltas[i], n = nombre(), s = el('small', {clase: 'nom'}, el('span')), textos = el('span', {clase: 'textos'}, n, s), b = el('button', {clase: 'frasco suelta vacia', onclick: () => pulsa(b.que)}, el('span', {clase: 'zona'}, textos));
    raiz.append(b); mando(b, a.contorno, {capas: false, vaso: v}); textos.style.left = rem(a.recto[0] - v.caja[0] - 8); textos.style.width = rem(a.recto[1] - a.recto[0] + 22); marquesina(b);
    return {b, v, n, s, textos};
  });
  function pulsa(q) {
    if (!q) return; if (q.song) { if (repro.pista?.id === q.song.id && repro.pista.key === q.song.key && repro.sonando) return abre('lista', {id: q.lista, a: q.song.id}); pon(q.song, q.lista); } else abre('cola', {tab: 'sueltas'});
  }
  function lista() {
    const q = [], vistas = new Set();
    for (const j of [...estado.jobs].sort((a, b) => (b.status === 'running') - (a.status === 'running'))) if (!j.key[1] && VIVO.includes(j.status)) { const it = j.items[0]; q.push({title: it?.title || j.title, sub: it && BAJANDO.includes(it.status) ? it.status === 'converting' ? 'Preparando' : `Bajando, ${Math.round(it.pct)} %` : 'En cola', x: it?.status === 'converting' ? 1 : Math.max(.12, (it?.pct || 0) / 100), vivo: j.status === 'running' && !!it}); if (it) vistas.add(it.id); }
    const s = grupo('single'), w = grupo('video'), todo = [...(s?.songs || []).map(song => ({song, lista: 'single'})), ...(w?.songs || []).map(song => ({song, lista: 'video'}))];
    // la mezcla respeta «lo último primero» de cada carpeta, y deja sitio a un vídeo si lo hay
    if (s && w && s.songs.length > 2) todo.splice(2, 0, ...todo.splice(s.songs.length, 1));
    for (const {song, lista} of todo) { if (q.length >= 3) break; if (!song.have || vistas.has(song.id)) continue; q.push({song, lista, title: song.title, sub: song.artist || (lista === 'video' ? 'Vídeo' : 'Canción suelta'), x: 1}); }
    return q.slice(0, 3);
  }
  function dibuja() {
    const q = lista();
    gotas.forEach((g, i) => {
      const c = q[i], {b, v} = g; b.que = c; b.classList.toggle('vacia', !c); b.disabled = !c; if (!c) { v.nivel.a(0); v.borbotea = 0; v.vivo.a(0); return; }
      const suena = !!c.song && repro.empezado && repro.pista?.id === c.song.id && repro.pista.key === c.song.key; ponNombre(g.n, c.title); ponNombre(g.s, c.sub); v.nivel.a(c.x); v.borbotea = c.vivo ? 4 : 0; v.vivo.a(c.vivo || suena ? 1 : 0); v.sel.a(suena ? .8 : 0);
      letra(g); b.dataset.suena = suena ? 'si' : 'no'; b.setAttribute('aria-label', c.song ? `Reproducir ${c.title}${c.sub ? ', ' + c.sub : ''}` : `${c.title}, ${c.sub}`);
    });
  }
  for (const ev of ['cambio', 'biblioteca', 'pista', 'sonando']) oye(ev, dibuja);
  return {gotas};
}
