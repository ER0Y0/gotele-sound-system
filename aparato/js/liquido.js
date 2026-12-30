// El líquido de todo el aparato: una simulación de ondas por recipiente y un único lienzo WebGL.
import {Muelle, calma, cadaCuadro, despierta, sigue} from './motor.js';
import {tope} from './util.js';
import {mapaDistancias, caja, elipse} from './formas.js';
import * as S from './sombras.js';

const N = 96, FILAS = 12;
const azar = (a, b) => a + Math.random() * (b - a);

/** Superficie de un líquido: una fila de muelles unidos entre sí. */
class Onda {
  constructor() { this.h = new Float32Array(N); this.v = new Float32Array(N); this.quieta = true; }
  toca(x01, fuerza, ancho = 5) {
    const c = x01 * (N - 1); if (calma.matches) fuerza *= .15;
    for (let i = Math.max(0, Math.floor(c - ancho * 3)); i < Math.min(N, c + ancho * 3); i++) this.v[i] += fuerza * Math.exp(-(((i - c) / ancho) ** 2));
    this.quieta = false;
  }
  meneo(a) { for (let i = 0; i < N; i++) this.v[i] += a * (i / (N - 1) - .5); this.quieta = false; }
  paso(dt, freno = 2.1) {
    if (this.quieta) return;
    const {h, v} = this, n = Math.ceil(dt / .0045), q = dt / n;
    let e = 0;
    for (let k = 0; k < n; k++) {
      let izq = h[0], media = 0;
      for (let i = 0; i < N; i++) { const der = i < N - 1 ? h[i + 1] : h[i]; v[i] += ((izq + der - 2 * h[i]) * 9000 - 34 * h[i] - freno * v[i]) * q; izq = h[i]; }
      for (let i = 0; i < N; i++) { h[i] += v[i] * q; media += h[i]; }
      media /= N; for (let i = 0; i < N; i++) h[i] = tope(h[i] - media, -46, 46);
    }
    for (let i = 0; i < N; i++) e = Math.max(e, Math.abs(h[i]), Math.abs(v[i]) * .06);
    if (e < .05) { h.fill(0); v.fill(0); this.quieta = true; }
  }
}

class Vaso {
  constructor(id, fila, caja, c = {}) {
    Object.assign(this, {id, fila, caja, burbujas: [], anillos: [], borbotea: 0, letra: [0, 0], foco: [-999, -999], ca: [0.175,0.220,0.209], cb: [0.093,0.117,0.113]}, c);
    this.onda = new Onda();
    this.nivel = new Muelle(0, {k: 34, c: 6.5, fn: (x, v) => { if (Math.abs(v) > .02) this.onda.toca(Math.random(), v * 26, 9); }});
    this.vivo = new Muelle(0, {k: 90, c: 18}); this.sel = new Muelle(0, {k: 120, c: 18}); this.hov = new Muelle(0, {k: 160, c: 20}); this.hun = new Muelle(0, {k: 420, c: 20});
  }
  get y() { const [, a, , b] = this.caja; return b - this.nivel.x * (b - a) * (this.nivel.x >= .999 ? 1.2 : 1); }
  /** Una onda redonda en el punto pulsado, y un golpe en la superficie. */
  pulsa(x, y, fuerza = 1) {
    if (!calma.matches) this.anillos.push({x, y, t: 0, a: fuerza});
    if (this.anillos.length > 6) this.anillos.shift();
    this.onda.toca((x - this.caja[0]) / (this.caja[2] - this.caja[0]), 90 * fuerza, 4); despierta(900);
  }
  suelta(n, r0 = 3, r1 = 8, x = null, y = null) {
    if (calma.matches) return;
    const [x0, y0, x1, y1] = this.caja, w = x1 - x0, h = y1 - y0;
    for (let i = 0; i < n && this.burbujas.length < this.max; i++) {
      const u = x == null ? azar(.2, .8) : 0, r = azar(r0, r1);
      this.burbujas.push({x: x == null ? x0 + u * w : x + azar(-14, 14), y: y == null ? y1 - h * (this.redondo ? .5 - Math.sqrt(Math.max(0, .23 - (u - .5) ** 2)) : .12) - r : y + azar(-8, 8), r: 0, R: r, f: azar(0, 9), v: azar(.7, 1.2), tipo: 1});
    }
  }
}

export class Liquido {
  constructor(lienzo, geo) {
    this.lienzo = lienzo; this.geo = geo;
    const L = geo.lente, V = geo.volumen, B = geo.boca, {c, r} = L;
    const vaso = (id, fila, cj, extra) => new Vaso(id, fila, cj, extra);
    this.lente = vaso('lente', 0, [c[0] - r, c[1] - r, c[0] + r, c[1] + r], {max: 22, redondo: true});
    this.canciones = vaso('canciones', 1, caja(geo.canciones.contorno), {max: 0});
    this.ampollas = geo.ampollas.map((a, i) => vaso('ampolla' + i, 2 + i, caja(a.contorno), {max: 14}));
    this.sueltas = geo.sueltas.map((a, i) => vaso('suelta' + i, 5 + i, caja(a.contorno), {max: 8, ca: [0.155,0.190,0.180], cb: [0.088,0.112,0.106]}));
    this.volumen = vaso('volumen', 8, [V.c[0] - V.r, V.c[1] - V.r, V.c[0] + V.r, V.c[1] + V.r], {max: 6, redondo: true, ca: [1.02, 1.36, .10], cb: [.80, 1.14, .05]});      // lleno, lima; al bajar deja ver el azul del fondo
    this.boca = vaso('boca', 9, [B.c[0] - B.a, B.c[1] - B.b, B.c[0] + B.a, B.c[1] + B.b], {max: 0});
    this.tubo = vaso('tubo', 10, caja(geo.formato.contorno), {max: 0});
    this.vasos = [this.lente, this.canciones, ...this.ampollas, ...this.sueltas, this.volumen, this.boca, this.tubo];
    this.mapa = mapaDistancias([...geo.ampollas, ...geo.sueltas, geo.canciones, geo.formato].map(q => q.contorno).concat([elipse(V.c, V.r)]));

    this.luz = new Muelle(0, {k: 16, c: 7}); this.inclina = new Muelle(0, {k: 46, c: 5}); const mece = eje => x => document.documentElement.style.setProperty(eje, (x / 100).toFixed(4) + 'rem'); this.flota = {x: new Muelle(0, {k: 95, c: 6.5, fino: .02, fn: mece('--fx')}), y: new Muelle(0, {k: 120, c: 7.5, fino: .02, fn: mece('--fy')})}; this.pulso = 0; this.sonando = false;
    this.arte = {hay: new Muelle(0, {k: 40, c: 11}), gris: new Muelle(0, {k: 30, c: 10}), mez: 1, asp: [1, 1], video: null};
    this.aro = {v: 0, ver: new Muelle(0, {k: 60, c: 14}), hov: new Muelle(0, {k: 220, c: 20}), previo: 0, r: r + 11};
    this.tuboA = new Muelle(.03, {k: 95, c: 13, fino: .0004}); this.tuboZ = new Muelle(.19, {k: 95, c: 13, fino: .0004});
    this.llamada = new Muelle(0, {k: 40, c: 12}); this.mal = new Muelle(0, {k: 80, c: 16});
    this.botones = [];             // {x, y, r, h, p, vivo, w}: los de la lente grande se dibujan aquí
    this.gotas = [];               // salpicaduras
    this.datos = new Float32Array(N * FILAS); this.onda2 = new Float32Array(N);
    this.pintor = this.arranca() ? this.pinta3d : this.prepara2d();
    addEventListener('resize', () => { this.mide(); despierta(200); }); this.mide();
    const densidad = () => matchMedia(`(resolution: ${devicePixelRatio}dppx)`).addEventListener('change', () => { this.mide(); despierta(200); densidad(); }, {once: true}); densidad();      // otro monitor, otra escala
    cadaCuadro((dt, t) => this.cuadro(dt, t));
    sigue.push(() => this.vasos.some(v => !v.onda.quieta || v.anillos.length || v.burbujas.length) || this.gotas.length || this.arte.mez < 1 ? 2 : 0);
  }

  mide() {
    const c = this.lienzo.getBoundingClientRect(), d = Math.min(devicePixelRatio || 1, 2), w = Math.min(2400, Math.round(c.width * d));
    if (w && (this.lienzo.width !== w)) { this.lienzo.width = w; this.lienzo.height = Math.round(w * 1500 / 2400); }
    this.px = 2400 / (this.lienzo.width || 1200);
  }

  /* ---------- física ---------- */
  /** El aparato cambia de velocidad (px del lienzo por segundo): lo de dentro se queda atrás, choca y vuelve. */
  mueve(dx, dy) {
    if (calma.matches) return;
    const freno = (m, golpe, max) => golpe * m.x > 0 ? golpe * Math.max(0, 1 - Math.abs(m.x) / max) : golpe;      // cuanto más lejos está, menos empuja: hay un tope, pero no se nota
    this.inclina.a(0, freno(this.inclina, tope(dx * .00055, -1.6, 1.6), .36));
    const f = this.flota; f.x.a(0, freno(f.x, tope(-dx * .10, -260, 260), 26)); f.y.a(0, freno(f.y, tope(-dy * .10, -260, 260), 22));
    for (const v of this.vasos) {
      if (v === this.tubo) { for (const m of [this.tuboA, this.tuboZ]) m.a(m.t, freno({x: m.x - m.t}, tope(-dx * .0006, -1.2, 1.2), .035)); continue; }      // la cápsula resbala por el tubo
      v.onda.meneo(tope(-dx * .16, -340, 340)); if (Math.abs(dy) > 60) v.onda.toca(Math.random(), tope(dy * .10, -150, 150), 10);
      if (v !== this.canciones && v.nivel.t > .03 && v.nivel.t < .999) v.nivel.a(v.nivel.t, freno({x: v.nivel.x - v.nivel.t}, tope(dy * .00022, -.5, .5), .09));
    }
    this.golpe = (this.golpe || 0) * .8 + Math.hypot(dx, dy) * .2;
    if (this.golpe > 420 && this.gotas.length < 14 && this.lente.nivel.x < .9) {      // un tirón o un frenazo de los buenos: salpica
      const l = this.lente, [x0, , x1] = l.caja, lado = dx > 0 ? x0 + 110 : x1 - 110; this.golpe = 0; l.suelta(3, 3, 8);
      for (let i = 0; i < 4; i++) this.gotas.push({x: lado + azar(-50, 50), y: l.y - 6, vx: azar(.05, .16) * dx + azar(-60, 60), vy: azar(-720, -330), r: azar(4, 10.5)});
    }
  }
  suena(datos, graves, dt) {      // datos: onda de sonido; graves: 0..1
    this.pulso += (graves - this.pulso) * Math.min(1, dt * 22);
    if (!datos || calma.matches) return;
    const o = this.lente.onda, m = datos.length, paso = Math.floor(m / N / 1.6);
    let a = 0;
    for (let i = 0; i < N; i++) {
      a = 0; for (let k = 0; k < 14; k++) a += datos[Math.min(m - 1, i * paso + k * 2)];
      this.onda2[i] += (a / 14 - this.onda2[i]) * .5;
      const x = i / (N - 1) * 2 - 1; o.v[i] += this.onda2[i] * (1 - x * x * .55) * (1100 + 1500 * graves) * dt * 60 * .055;
    }
    o.quieta = false;
    if (graves > .55 && graves > (this.antes || 0) + .16) {
      o.toca(.5, -46 * graves, 13); this.volumen.onda.toca(.5, 26 * graves, 8); this.boca.onda.toca(.5, 10, 9);
      if (Math.random() < .55) this.lente.suelta(1, 3, 8);
    }
    this.antes = graves;
  }
  celebra(grande) {
    const {lente: l} = this, [x0, , x1] = l.caja, y = l.y; despierta(1600); if (calma.matches) return;
    for (let i = 0; i < (grande ? 16 : 8); i++) { const x = azar(x0 + 130, x1 - 130); this.gotas.push({x, y: y - 4, vx: azar(-90, 90), vy: azar(grande ? -820 : -600, grande ? -420 : -320), r: azar(4.5, grande ? 13 : 9.5)}); }
    l.onda.toca(.32, -150, 5); l.onda.toca(.68, -150, 5); l.suelta(grande ? 14 : 8, 4, 11);
    l.anillos.push({x: this.geo.lente.c[0], y, t: 0, a: grande ? 1.3 : .8});
  }
  cuadro(dt, t) {
    for (const v of this.vasos) {
      v.onda.paso(dt);
      for (const a of v.anillos) a.t += dt; while (v.anillos[0]?.t > 1.5) v.anillos.shift();
      if (v.borbotea && Math.random() < v.borbotea * dt) v.suelta(1, 2.5, v === this.lente ? 9 : 6);
      const y = v.y, [x0, , x1] = v.caja;
      for (let i = v.burbujas.length - 1; i >= 0; i--) {
        const b = v.burbujas[i]; b.r += (b.R - b.r) * Math.min(1, dt * 9); b.y -= (26 + b.R * 13) * b.v * dt; b.x += Math.sin(t * 3.1 * b.v + b.f) * b.R * dt * 2.3;
        const s = y - v.onda.h[tope(Math.round((b.x - x0) / (x1 - x0) * (N - 1)), 0, N - 1)];
        if (b.y - b.r * .4 < s || b.y < v.caja[1] + b.r) { v.onda.toca((b.x - x0) / (x1 - x0), b.R * 3.4, 2.4); v.burbujas.splice(i, 1); }
      }
    }
    for (let i = this.gotas.length - 1; i >= 0; i--) {
      const g = this.gotas[i]; g.vy += 1250 * dt; g.x += g.vx * dt; g.y += g.vy * dt;
      const [cx, cy] = this.geo.lente.c, R = this.geo.lente.r - g.r, d = Math.hypot(g.x - cx, g.y - cy);
      if (d > R) { g.x = cx + (g.x - cx) * R / d; g.y = cy + (g.y - cy) * R / d; g.vx *= -.3; g.vy *= .5; }
      if (g.vy > 0 && g.y > this.lente.y) { this.lente.onda.toca((g.x - this.lente.caja[0]) / (2 * this.geo.lente.r), g.r * 13, 2.6); this.gotas.splice(i, 1); }
    }
    if (this.arte.mez < 1) this.arte.mez = Math.min(1, this.arte.mez + dt / (calma.matches ? .2 : .95));
    this.pintor(t);
  }

  /* ---------- portada ---------- */
  portada(fuente, video = false) {
    const a = this.arte; a.video = null;
    if (!fuente) { a.hay.a(0); this.tapa = null; return; }
    const w = fuente.videoWidth || fuente.naturalWidth || fuente.width || 1, h = fuente.videoHeight || fuente.naturalHeight || fuente.height || 1;
    [this.texA, this.texB] = [this.texB, this.texA]; a.asp = [a.asp[1], w / h]; a.mez = a.hay.x < .05 ? 1 : 0; a.hay.a(1); this.tapa = fuente;
    if (this.gl) this.sube(this.texB, fuente, !video);
    if (video) a.video = fuente;
    despierta(1200);
  }
  sube(tex, fuente, mip) {
    const g = this.gl; g.bindTexture(g.TEXTURE_2D, tex);
    try { g.texImage2D(g.TEXTURE_2D, 0, g.RGBA, g.RGBA, g.UNSIGNED_BYTE, fuente); } catch { return; }
    g.texParameteri(g.TEXTURE_2D, g.TEXTURE_MIN_FILTER, mip ? g.LINEAR_MIPMAP_LINEAR : g.LINEAR); if (mip) g.generateMipmap(g.TEXTURE_2D);
  }

  /* ---------- WebGL ---------- */
  arranca() {
    const g = this.gl = new URLSearchParams(location.search).has('sin3d') ? null : this.lienzo.getContext('webgl2', {alpha: true, premultipliedAlpha: true, antialias: false, depth: false, stencil: false});
    if (!g) return false;
    if (!this.oye) {
      this.oye = true;
      this.lienzo.addEventListener('webglcontextlost', e => { e.preventDefault(); this.pintor = () => {}; });
      this.lienzo.addEventListener('webglcontextrestored', () => { this.arranca(); if (this.tapa) this.sube(this.texB, this.tapa, !this.arte.video); this.pintor = this.pinta3d; despierta(500); });
    }
    const sombra = (tipo, s) => { const q = g.createShader(tipo); g.shaderSource(q, s); g.compileShader(q); return q; };
    const programa = f => {
      const q = g.createProgram(), a = sombra(g.VERTEX_SHADER, S.VERTICE), b = sombra(g.FRAGMENT_SHADER, f);
      g.attachShader(q, a); g.attachShader(q, b); g.linkProgram(q);
      return {q, b};
    };
    const P = this.prog = Object.fromEntries(['LENTE', 'VASO', 'HONDURA', 'BOCA', 'TUBO'].map(k => [k, programa(S[k])]));
    for (const [k, p] of Object.entries(P)) {
      if (!g.getProgramParameter(p.q, g.LINK_STATUS)) { console.error(k, g.getShaderInfoLog(p.b), g.getProgramInfoLog(p.q)); this.gl = null; return false; }
      p.u = {}; for (let i = 0; i < g.getProgramParameter(p.q, g.ACTIVE_UNIFORMS); i++) { const n = g.getActiveUniform(p.q, i).name.replace('[0]', ''); p.u[n] = g.getUniformLocation(p.q, n); }
    }
    const tex = (filtro = g.LINEAR) => { const q = g.createTexture(); g.bindTexture(g.TEXTURE_2D, q); for (const [a, b] of [[g.TEXTURE_WRAP_S, g.CLAMP_TO_EDGE], [g.TEXTURE_WRAP_T, g.CLAMP_TO_EDGE], [g.TEXTURE_MIN_FILTER, filtro], [g.TEXTURE_MAG_FILTER, g.LINEAR]]) g.texParameteri(g.TEXTURE_2D, a, b); return q; };
    this.texOlas = tex(); g.texImage2D(g.TEXTURE_2D, 0, g.R16F, N, FILAS, 0, g.RED, g.FLOAT, this.datos);
    this.texMapa = tex(); g.pixelStorei(g.UNPACK_ALIGNMENT, 1); g.texImage2D(g.TEXTURE_2D, 0, g.R8, this.mapa.W, this.mapa.H, 0, g.RED, g.UNSIGNED_BYTE, this.mapa.datos); g.pixelStorei(g.UNPACK_ALIGNMENT, 4);
    const negro = new Uint8Array([6, 24, 44, 255]);
    [this.texA, this.texB] = [0, 0].map(() => { const q = tex(); g.texImage2D(g.TEXTURE_2D, 0, g.RGBA, 1, 1, 0, g.RGBA, g.UNSIGNED_BYTE, negro); return q; });
    g.bindVertexArray(g.createVertexArray()); g.enable(g.BLEND); g.blendFunc(g.ONE, g.ONE_MINUS_SRC_ALPHA); g.clearColor(0, 0, 0, 0);
    return true;
  }
  usa(p, v, margen, t) {
    const g = this.gl, u = p.u, [a, b, c, d] = v.caja; g.useProgram(p.q); this.u = u;
    g.uniform4f(u.uCaja, a - margen, b - margen, c + margen, d + margen); g.uniform1f(u.uT, t % 1000); g.uniform1f(u.uPx, this.px); g.uniform1f(u.uLuz, tope(this.luz.x, 0, 1.15)); g.uniform1f(u.uFila, v.fila);
    g.uniform1i(u.uOlas, 0); g.uniform1i(u.uMapa, 1); return u;
  }
  anillos(v, n, rel) {
    const a = this.buf ||= new Float32Array(24); a.fill(0); v.anillos.slice(-n).forEach((k, i) => { a[i * 4] = k.x - rel[0]; a[i * 4 + 1] = k.y - rel[1]; a[i * 4 + 2] = k.t; a[i * 4 + 3] = k.a; });
    this.gl.uniform4fv(this.u.uOndas, a.subarray(0, n * 4));
  }
  traza() { this.gl.drawArrays(this.gl.TRIANGLE_STRIP, 0, 4); }
  pinta3d(t) {
    const g = this.gl, G = this.geo, inc = this.inclina.x; if (g.isContextLost()) return;
    g.viewport(0, 0, this.lienzo.width, this.lienzo.height); g.clear(g.COLOR_BUFFER_BIT);
    for (const v of this.vasos) this.datos.set(v.onda.h, v.fila * N);
    g.activeTexture(g.TEXTURE0); g.bindTexture(g.TEXTURE_2D, this.texOlas); g.texSubImage2D(g.TEXTURE_2D, 0, 0, 0, N, FILAS, g.RED, g.FLOAT, this.datos);
    g.activeTexture(g.TEXTURE1); g.bindTexture(g.TEXTURE_2D, this.texMapa);
    let u;
    { const v = this.boca; u = this.usa(this.prog.BOCA, v, 3, t); g.uniform2f(u.uC, ...G.boca.c); g.uniform2f(u.uS, G.boca.a, G.boca.b); this.anillos(v, 6, G.boca.c); g.uniform1f(u.uHov, v.hov.x); g.uniform1f(u.uHun, v.hun.x); g.uniform1f(u.uVivo, v.vivo.x); g.uniform1f(u.uLlamada, this.llamada.x); this.traza(); }
    { const v = this.tubo, [a, b, c] = G.formato.bezier; u = this.usa(this.prog.TUBO, v, 3, t); g.uniform2f(u.uP0, ...a); g.uniform2f(u.uP1, ...b); g.uniform2f(u.uP2, ...c);
      const A = Math.min(this.tuboA.x, this.tuboZ.x), Z = Math.max(this.tuboA.x, this.tuboZ.x), largo = Math.max(.02, Z - A); g.uniform1f(u.uA, tope(A, 0, 1)); g.uniform1f(u.uZ, tope(Z, 0, 1)); g.uniform1f(u.uRad, (G.formato.r - 5) * Math.min(1, Math.sqrt(.36 / (largo + .2)) + .08)); g.uniform1f(u.uHov, v.hov.x); g.uniform2f(u.uFoco, ...v.foco); this.traza(); }
    for (const v of [...this.ampollas, ...this.sueltas, this.volumen]) {
      u = this.usa(this.prog.VASO, v, 3, t); g.uniform4f(u.uVaso, ...v.caja); g.uniform1f(u.uNivel, v.y); g.uniform1f(u.uInc, inc * .5); g.uniform1f(u.uVivo, v.vivo.x); g.uniform1f(u.uSel, v.sel.x); g.uniform1f(u.uHov, v.hov.x); g.uniform1f(u.uHun, v.hun.x); g.uniform2f(u.uFoco, ...v.foco);
      g.uniform2f(u.uLetra, ...v.letra); g.uniform3f(u.uCa, ...v.ca); g.uniform3f(u.uCb, ...v.cb); this.anillos(v, 3, [0, 0]); this.cuentas(v.burbujas, 14, [0, 0]); this.traza();
    }
    { const v = this.canciones; u = this.usa(this.prog.HONDURA, v, 3, t); g.uniform4f(u.uVaso, ...v.caja); g.uniform1f(u.uNivel, v.y); g.uniform1f(u.uInc, inc); g.uniform1f(u.uHov, v.hov.x); g.uniform1f(u.uPulso, this.pulso); g.uniform1f(u.uMal, this.mal.x); g.uniform2f(u.uFoco, ...v.foco); this.anillos(v, 3, [0, 0]); this.traza(); }
    { const v = this.lente, a = this.arte, C = G.lente.c;
      if (a.video && a.video.readyState >= 2 && !a.video.paused) { g.activeTexture(g.TEXTURE3); this.sube(this.texB, a.video, false); }
      u = this.usa(this.prog.LENTE, v, 40, t); g.activeTexture(g.TEXTURE2); g.bindTexture(g.TEXTURE_2D, this.texA); g.activeTexture(g.TEXTURE3); g.bindTexture(g.TEXTURE_2D, this.texB); g.uniform1i(u.uArte, 2); g.uniform1i(u.uArte2, 3);
      g.uniform2f(u.uC, ...C); g.uniform1f(u.uR, G.lente.r); g.uniform1f(u.uNivel, v.y - C[1]); g.uniform1f(u.uInc, inc); g.uniform1f(u.uHay, a.hay.x); g.uniform1f(u.uMez, a.mez); g.uniform2f(u.uAspecto, ...a.asp); g.uniform1f(u.uGris, a.gris.x); g.uniform1f(u.uPulso, this.pulso);
      g.uniform1f(u.uAro, this.aro.v); g.uniform1f(u.uAroV, this.aro.ver.x); g.uniform1f(u.uAroH, this.aro.hov.x); g.uniform1f(u.uAroP, this.aro.previo); g.uniform1f(u.uAroR, this.aro.r); g.uniform2f(u.uFoco, 0, v.hov.x);
      this.anillos(v, 6, C); const B = this.bb ||= new Float32Array(128), E = this.be ||= new Float32Array(128); let n = 0; E.fill(0);
      const mete = (x, y, r, tipo) => { if (n < 32) { B.set([x - C[0], y - C[1], r, tipo], n * 4); n++; } };
      for (const b of this.botones) { E.set([b.h.x, b.p.x, b.vivo.x, tope(Math.abs(b.p.v) * .06 + Math.abs(b.h.v) * .03, 0, 1)], n * 4); mete(b.x + this.flota.x.x, b.y + this.flota.y.x, b.r * (1 + .07 * b.h.x - .06 * b.p.x) * b.ver.x, 0); }
      for (const b of v.burbujas) mete(b.x, b.y, b.r, 1); for (const b of this.gotas) mete(b.x, b.y, b.r, 2);
      g.uniform4fv(u.uB, B); g.uniform4fv(u.uE, E); g.uniform1i(u.uN, n); this.traza(); }
  }
  cuentas(lista, max, [ox, oy]) { const B = this.bv ||= new Float32Array(56); const n = Math.min(max, lista.length); for (let i = 0; i < n; i++) B.set([lista[i].x - ox, lista[i].y - oy, lista[i].r, 1], i * 4); this.gl.uniform4fv(this.u.uB, B); this.gl.uniform1i(this.u.uN, n); }

  /* ---------- sin WebGL: el mismo líquido, más sencillo ---------- */
  prepara2d() {
    const G = this.geo, camino = c => new Path2D('M' + c.map(p => p.join(' ')).join('L') + 'Z');
    this.lienzo.getContext('webgl2') && !this.gl && (this.lienzo.replaceWith(this.lienzo = this.lienzo.cloneNode()));
    this.g2 = this.lienzo.getContext('2d'); this.sin3d = true;
    this.formas = new Map([[this.lente, elipse(G.lente.c, G.lente.r)], [this.canciones, G.canciones.contorno], [this.boca, elipse(G.boca.c, G.boca.a, G.boca.b)], [this.volumen, elipse(G.volumen.c, G.volumen.r)], ...G.ampollas.map((a, i) => [this.ampollas[i], a.contorno]), ...G.sueltas.map((a, i) => [this.sueltas[i], a.contorno])].map(([v, c]) => [v, camino(c)]));
    return this.pinta2d;
  }
  pinta2d() {
    const g = this.g2, k = 1 / this.px, G = this.geo, luz = tope(this.luz.x, 0, 1); g.setTransform(k, 0, 0, k, 0, 0); g.clearRect(0, 0, 2400, 1500); g.globalAlpha = luz;
    for (const [v, forma] of this.formas) {
      const [x0, y0, x1, y1] = v.caja, y = v.y, lima = v === this.lente ? 1 : v.vivo.x; g.save(); g.clip(forma);
      if (v === this.boca) { const d = g.createRadialGradient(...G.boca.c, 10, ...G.boca.c, G.boca.a); d.addColorStop(0, '#e2ff52'); d.addColorStop(.7, '#a9e006'); d.addColorStop(1, '#4c8a05'); g.fillStyle = d; g.fillRect(x0, y0, x1 - x0, y1 - y0); }
      else {
        if (v === this.lente && this.tapa && this.arte.hay.t) { const s = this.tapa, w = s.videoWidth || s.naturalWidth || s.width, h = s.videoHeight || s.naturalHeight || s.height, e = 2 * G.lente.r / Math.min(w, h); try { g.drawImage(s, G.lente.c[0] - w * e / 2, G.lente.c[1] - h * e / 2, w * e, h * e); } catch {} }
        const o = new Path2D(); o.moveTo(x0, y1); for (let i = 0; i < N; i += 3) o.lineTo(x0 + i / (N - 3) * (x1 - x0), y - v.onda.h[i] + this.inclina.x * (i / N - .5) * (x1 - x0)); o.lineTo(x1, y1); o.closePath();
        const d = g.createLinearGradient(0, y, 0, y1); d.addColorStop(0, '#0d7fb4ee'); d.addColorStop(.35, '#07356eF4'); d.addColorStop(1, '#04173dF8'); g.fillStyle = d; g.fill(o); g.lineWidth = v === this.lente ? 9 : 5; g.strokeStyle = lima > .5 ? '#b9f20d' : '#3fd0d6';
        if (v.letra[1]) { const q = new Path2D(); q.rect(x0, y0, v.letra[0] - 12 - x0, y1 - y0); q.rect(v.letra[1] + 12, y0, x1, y1 - y0); g.save(); g.clip(q); g.stroke(o); g.restore(); } else g.stroke(o);
      }
      g.fillStyle = '#e6fbff'; g.globalAlpha = luz * .5; for (const b of v.burbujas) { g.beginPath(); g.arc(b.x, b.y, b.r, 0, 7); g.fill(); }
      if (v === this.lente) for (const b of this.botones) { g.globalAlpha = luz * b.ver.x; g.beginPath(); g.arc(b.x, b.y, b.r, 0, 7); g.fillStyle = `rgba(8,50,92,${.72 + .2 * b.p.x})`; g.fill(); g.lineWidth = 3; g.strokeStyle = b.vivo.x > .5 ? '#b9f20d' : `rgba(210,245,255,${.45 + .5 * b.h.x})`; g.stroke(); }
      g.restore();
    }
    const [a, b, c] = G.formato.bezier, pt = t => [0, 1].map(i => (1 - t) ** 2 * a[i] + 2 * t * (1 - t) * b[i] + t * t * c[i]); g.lineCap = 'round'; g.lineWidth = 60; g.strokeStyle = '#b4ee10'; g.beginPath(); for (let i = 0; i <= 12; i++) g.lineTo(...pt(this.tuboA.x + (this.tuboZ.x - this.tuboA.x) * i / 12)); g.stroke();
    if (this.aro.ver.x > .1) { g.lineWidth = 13; g.strokeStyle = '#0b2f3c'; g.beginPath(); g.arc(...G.lente.c, this.aro.r, 0, 7); g.stroke(); if (this.aro.v > 0) { g.strokeStyle = '#b9f20d'; g.beginPath(); g.arc(...G.lente.c, this.aro.r, -Math.PI / 2, -Math.PI / 2 + this.aro.v * Math.PI * 2); g.stroke(); } }
    g.globalAlpha = 1;
  }
}
