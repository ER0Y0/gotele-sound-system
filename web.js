// La página: el aparato baja por la pared, la contagia y acaba bajo el líquido.
import {pared} from './pared.js';
const $ = s => document.querySelector(s), tope = (x, a, b) => Math.min(b, Math.max(a, x)), suave = (a, b, x) => { x = tope((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };
const calma = matchMedia('(prefers-reduced-motion: reduce)'), raiz = document.documentElement, colgado = $('#colgado'), marco = $('#aparato'), sombra = $('#sombra'), secciones = [...document.querySelectorAll('section')];
const fondo = pared($('#pared')), agua = $('#agua'), g = agua.getContext('2d'), N = 64, olas = new Float32Array(N), vel = new Float32Array(N), claves = new Float32Array(16);
const chico = () => innerWidth <= 820; let W = 0, H = 0, dA = 1, paradas = [], scroll = scrollY, luz = 1, encendida = true, app = null, ant = 0, visto = 0;

/* ---------- por dónde pasa el aparato ---------- */
function mide() {
  W = innerWidth; H = innerHeight; dA = Math.min(devicePixelRatio || 1, 1.5); agua.width = W * dA; agua.height = H * dA; fondo?.mide(); const m = chico();
  paradas = secciones.map(s => ({s: Math.max(0, s.offsetTop + s.offsetHeight / 2 - H / 2), x: m ? .5 : +s.dataset.x, y: m ? (s.id === 'arriba' ? .47 : s.id === 'caida' ? .45 : s.id === 'fondo' ? .21 : .24) : +s.dataset.y, w: Math.min((m ? .96 : +s.dataset.w) * W, H * (m ? 1 : 1.12) * (m ? 1 : +s.dataset.w / .62), 1200)}));
  paradas[0].s = 0; const c = secciones.findIndex(s => s.id === 'caida'); mide.cae = paradas[c].s; mide.sale = paradas[c + 1].s;
  for (let i = 0; i < 8; i++) { const p = paradas[Math.min(i, paradas.length - 1)]; claves[i * 2] = p.s + p.y * H + (i >= paradas.length ? i : 0); claves[i * 2 + 1] = p.x; }
}
function parada(s) { let i = 0; while (i < paradas.length - 2 && s > paradas[i + 1].s) i++; const a = paradas[i], b = paradas[i + 1], k = suave(a.s, b.s, s), m = (p, q) => p + (q - p) * k; return {x: m(a.x, b.x) * W, y: m(a.y, b.y) * H, w: m(a.w, b.w)}; }

/* ---------- colgado de un clavo: se arrastra, se balancea y vuelve ---------- */
const o = {x: 0, y: 0, vx: 0, vy: 0, giro: 0, vg: 0, mano: null, cae: 0}, raton = {x: .28, y: .22, t: -9}, foco = {x: .28, y: .22}, antes = {x: null, y: 0, vx: 0, vy: 0};
const empuja = (x, f, r = 9) => { const i = Math.round(tope(x, 0, 1) * (N - 1)); for (let k = -4; k <= 4; k++) if (i + k >= 0 && i + k < N) vel[i + k] += f * Math.exp(-k * k / r); };
window.aparato = (que, dato) => {
  if (que === 'atravesar') marco.style.pointerEvents = dato && !entero ? 'none' : '';
  else if (que === 'arrastrar') { if (entero) return; o.mano = dato ? {} : null; colgado.classList.toggle('cogido', !!dato); }
  else if (que === 'minimizar') { o.vy -= 900; o.vg += 60; setTimeout(() => { try { marco.contentWindow.oculta?.(false); } catch {} }, 60); }      // en una pared no hay dónde minimizarlo: da un brinco
  else if (que === 'cerrar' && entero) coge(false);
  else if (que === 'cerrar' && !o.cae) { o.cae = .001; o.vg += 40; }                                          // se descuelga, cae y vuelve por arriba
};
function dentro(e) {      // cuando el ratón pasa por un hueco del aparato, la página recupera el ratón; aquí se le devuelve
  if (marco.style.pointerEvents !== 'none' || !app) return; const r = marco.getBoundingClientRect(); if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) return;
  if (app.ventana.silueta?.dentro((e.clientX - r.left) / r.width * 2400, (e.clientY - r.top) / r.height * 1500)) marco.style.pointerEvents = '';
}
const mueveRaton = (x, y) => { const dx = x / W - raton.x, dy = y / H - raton.y; raton.x = x / W; raton.y = y / H; raton.t = performance.now() / 1000; if (Math.abs(y - nivel()) < 90) empuja(raton.x, tope(dy * 2600 + Math.abs(dx) * 500, -70, 70)); };
addEventListener('pointermove', e => { mueveRaton(e.clientX, e.clientY); dentro(e); }, {passive: true});
marco.addEventListener('load', () => {
  if (marco.src === '' || marco.src === 'about:blank') return; const w = marco.contentWindow;
  w.addEventListener('pointermove', e => {
    const r = marco.getBoundingClientRect(), k = r.width / 1200; mueveRaton(r.left + e.clientX * k, r.top + e.clientY * k);
    if (o.mano) { if (o.mano.x !== undefined) { o.x += e.screenX - o.mano.x; o.y += e.screenY - o.mano.y; o.vx = o.vy = 0; } o.mano.x = e.screenX; o.mano.y = e.screenY; }
  }, {passive: true});
  const listo = setInterval(() => { if (w.gota?.estado?.listo && w.gota.can?.actual) { clearInterval(listo); app = w.gota; setTimeout(() => colgado.classList.add('vivo'), 500); } }, 120); setTimeout(() => clearInterval(listo), 30000);
});

/* ---------- en el móvil se coge: gira y llena la pantalla ---------- */
let entero = false, mano = 0;
function coge(si) { if (entero === si) return; entero = si; raiz.classList.toggle('cogido-entero', si); $('#suelta').hidden = !si; marco.style.pointerEvents = ''; o.x = o.y = o.vx = o.vy = 0; o.mano = null; (si ? $('#suelta') : $('#coge')).focus({preventScroll: true}); }
$('#coge').addEventListener('click', () => coge(true)); $('#suelta').addEventListener('click', () => coge(false)); addEventListener('keydown', e => { if (e.key === 'Escape') coge(false); });

/* ---------- el interruptor ---------- */
$('#llave').addEventListener('click', e => { encendida = !encendida; e.currentTarget.setAttribute('aria-pressed', encendida); raiz.classList.toggle('oscura', !encendida); });

/* ---------- el agua de delante ---------- */
const burbujas = Array.from({length: innerWidth <= 820 ? 22 : 46}, () => ({x: Math.random(), y: 1 + Math.random(), r: 2 + Math.random() ** 3 * 17, v: .03 + Math.random() * .08}));
let ni = 9e3; const nivel = () => ni, ola = (x, t) => { const f = tope(x, 0, 1) * (N - 1), i = Math.floor(f), a = olas[i], b = olas[Math.min(i + 1, N - 1)]; return a + (b - a) * (f - i) + Math.sin(x * 7 + t * 1.1) * 9 + Math.sin(x * 15 - t * 1.7) * 4; };
function ondula(dt) {
  for (let s = 0; s < 3; s++) { const h = dt / 3; for (let i = 0; i < N; i++) { const a = olas[i - 1] ?? olas[i], b = olas[i + 1] ?? olas[i]; vel[i] += ((a + b - 2 * olas[i]) * 420 - olas[i] * 14) * h; vel[i] *= 1 - 1.3 * h; } for (let i = 0; i < N; i++) olas[i] = tope(olas[i] + vel[i] * h, -90, 90); }
}
function moja(t, dt) {
  g.setTransform(dA, 0, 0, dA, 0, 0); g.clearRect(0, 0, W, H); if (ni > H + 60) return;
  g.beginPath(); g.moveTo(0, H + 9); for (let i = 0; i <= 96; i++) g.lineTo(i / 96 * W, ni - ola(i / 96, t)); g.lineTo(W, H + 9); g.closePath();
  const q = g.createLinearGradient(0, Math.min(ni, H), 0, ni + H * 1.1); q.addColorStop(0, 'rgba(206,250,40,.42)'); q.addColorStop(.25, 'rgba(130,206,20,.17)'); q.addColorStop(1, 'rgba(6,92,80,.20)'); g.fillStyle = q; g.fill();
  if (ni > -60) { g.beginPath(); for (let i = 0; i <= 96; i++) g.lineTo(i / 96 * W, ni - ola(i / 96, t)); g.strokeStyle = '#fbffdc'; g.lineWidth = 3; g.stroke(); }
  for (const b of burbujas) {
    if (!calma.matches) b.y -= b.v * dt; const y = b.y * H, x = (b.x + Math.sin(t + b.r) * .006) * W; if (y < ni + 14 || b.y < -.05) { b.y = 1.04 + Math.random() * .1; b.x = Math.random(); continue; }
    g.beginPath(); g.arc(x, y, b.r, 0, 7); g.fillStyle = 'rgba(240,255,190,.15)'; g.fill(); g.strokeStyle = 'rgba(250,255,225,.55)'; g.lineWidth = 1.2; g.stroke(); g.beginPath(); g.arc(x - b.r * .35, y - b.r * .35, b.r * .2, 0, 7); g.fillStyle = '#fff'; g.fill();
  }
}

/* ---------- si el ordenador va justo, la pared se pinta con menos puntos ---------- */
let lentos = 0, cuadros = 0; function ritmo(s) { if (s > .25) return; cuadros++; if (s > .0225) lentos++; if (cuadros < 90) return; if (lentos > 50) fondo?.afloja(); cuadros = lentos = 0; }

/* ---------- un solo bucle ---------- */
function cuadro(ms) {
  requestAnimationFrame(cuadro); const t = ms / 1000; ritmo(t - ant); const dt = tope(t - ant, .001, .034); ant = t; const quieto = calma.matches;
  const v0 = scroll; scroll += (scrollY - scroll) * (quieto ? 1 : Math.min(1, dt * 11)); const vs = (scroll - v0) / dt, p = parada(scroll);
  // el líquido sube más deprisa que la página
  const sube = suave(mide.cae - H * .75, mide.sale - H * .25, scroll); ni = H * 1.12 - sube * H * 1.5 - Math.max(0, scroll - mide.sale) * .55; ondula(dt);
  // muelle del clavo
  if (o.cae) { o.cae += dt; o.vy += 3400 * dt; if (o.y > H * 1.3 && o.cae < 90) { o.y = -H * 1.25; o.x = 0; o.vy = 500; o.cae = 99; app = null; colgado.classList.remove('vivo'); marco.style.pointerEvents = ''; try { marco.contentWindow.location.reload(); } catch {} } if (o.cae > 98) { o.cae = 0; } }
  else if (!o.mano) { o.vx += (-o.x * 42 - o.vx * 4.6) * dt; o.vy += (-o.y * 42 - o.vy * 4.6) * dt; }
  if (!o.mano) { o.x += o.vx * dt; o.y += o.vy * dt; }
  let x = p.x + o.x, y = p.y + o.y; const cara = ni - ola(x / W, t), flota = suave(p.w * .12, -p.w * .1, cara - y - p.w * .05) * (1 - suave(-H * .1, -H * .5, ni)); if (!quieto) y += flota * tope((cara - y - p.w * .02) * .5, -90, 60) + (ni < y ? Math.sin(t * .9) * 7 : 0);
  if (antes.x === null) Object.assign(antes, {x, y});
  const vx = (x - antes.x) / dt, vy = (y - antes.y) / dt, ax = vx - antes.vx, ay = vy + vs * .25 - antes.vy; antes.x = x; antes.y = y; antes.vx = vx; antes.vy = vy + vs * .25;
  o.vg += (-(o.giro) * 46 - o.vg * 3.4 - ax * .05 + (flota ? (ola((x + p.w * .3) / W, t) - ola((x - p.w * .3) / W, t)) * -.5 * flota : 0)) * dt * (1) - ax * .012; o.giro = tope(o.giro + o.vg * dt, -17, 17); if (quieto) o.giro = 0;
  mano += ((entero ? 1 : 0) - mano) * (quieto ? 1 : Math.min(1, dt * 9)); if (!entero && mano < .001) mano = 0;
  const anchoG = Math.min(H * .86, W * 1.72), e = (p.w + (anchoG - p.w) * mano) / 1200, kl = 1200 / p.w * 2; if (app && !quieto && Math.hypot(ax, ay) > 5) app.liquido.mueve(tope(ax * kl * .8, -2600, 2600), tope(ay * kl * .8, -2600, 2600));
  if (Math.abs(cara - y) < p.w * .3) empuja(x / W, tope(-vy * .022 + Math.abs(vx) * .008, -26, 26));
  colgado.style.transform = `translate(${x + (W * .5 + 90 * e * .8 - x) * mano - 600}px,${y + (H * .46 - y) * mano - 285}px) scale(${e}) rotate(${(o.giro + (quieto ? 0 : Math.sin(t * .8) * .35)) * (1 - mano) + 90 * mano}deg)`; colgado.style.visibility = 'visible';
  // lámpara: sigue al ratón y, si se queda quieto, pasea sola
  const sola = t - raton.t > 5 && !quieto, lx = sola ? .5 + .42 * Math.sin(t * .4) : raton.x, ly = sola ? .3 + .22 * Math.cos(t * .55) : raton.y; foco.x += (lx - foco.x) * Math.min(1, dt * 6); foco.y += (ly - foco.y) * Math.min(1, dt * 6); luz += ((encendida ? 1 : 0) - luz) * Math.min(1, dt * 9);
  sombra.style.transform = `translate(${(x / W - foco.x) * 74 / e * .8}px,${(18 + (y / H - foco.y) * 60) / e * .8}px)`; sombra.style.opacity = .62 * luz * (1 - suave(H * .7, H * .2, ni));
  const lleno = suave(mide.cae * .55, mide.cae, scroll); fondo?.pinta({t: quieto ? 1 : t, x, y: y, lx: foco.x * W, ly: foco.y * H, camino: claves, olas, S: scroll, Rad: p.w * .47, Y0: paradas[0].y * H, W: lleno * Math.hypot(W, H) * .8, Ni: ni, Luz: luz, Go: quieto ? 0 : suave(H * .5, H * 1.6, scroll)});
  moja(t, dt); const hondo = ni < 60; if (hondo !== visto) { visto = hondo; raiz.classList.toggle('sumergido', hondo); }
}
mide(); addEventListener('resize', mide); addEventListener('load', mide); document.fonts?.ready.then(mide); new ResizeObserver(mide).observe($('main'));
if (!fondo) raiz.classList.add('sin3d');
requestAnimationFrame(cuadro);
// el aparato de verdad llega después de pintar la primera pantalla
(window.requestIdleCallback || setTimeout)(() => { marco.src = 'aparato/index.html'; }, {timeout: 900});
if (new URLSearchParams(location.search).has('prueba')) window.web = {o, paradas, get app() { return app; }, get ni() { return ni; }};
if (new URLSearchParams(location.search).get('prueba') === 'ritmo') { let n = 0, t0 = performance.now(); const f = () => { n++; const t = performance.now(); if (t - t0 > 2000) { document.title = `gotele ${Math.round(n / (t - t0) * 1000)} fps ${$('#pared').width}px`; n = 0; t0 = t; } requestAnimationFrame(f); }; f(); }
