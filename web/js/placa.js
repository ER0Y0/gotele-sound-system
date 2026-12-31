// La placa: un aviso que merece su propia pieza de cromo. Hoy solo anuncia un Gotele nuevo y cuenta cómo cambiarlo.
import {el, manda, tope} from './util.js';
import {Muelle} from './motor.js';
import {capa, manejo} from './piel.js';
import {boton} from './canciones.js';

export function creaPlaca(raiz, liquido) {
  const n = raiz.querySelector('#placa'); let visible = false, antes = null;
  const sale = new Muelle(0, {k: 150, c: 13, fn: x => { n.style.transform = `scale(${.72 + .28 * x}, ${.6 + .4 * x})`; n.style.opacity = tope(x * 2.2, 0, 1); if (!visible && x < .03) n.hidden = true; }});
  const detras = () => [...raiz.children].filter(q => !['placa', 'cerrar', 'minimizar'].includes(q.id));
  function quita() {
    if (!visible) return; visible = false; raiz.classList.remove('con-placa'); detras().forEach(q => { q.inert = false; }); sale.a(0); if (manejo.teclado) antes?.focus?.();
  }
  async function muestra(u) {
    if (visible) return; visible = true; antes = document.activeElement;
    const paso = (...t) => el('li', {}, el('span', {}, ...t)), nota = el('p', {clase: 'nota', role: 'status', textContent: 'Tu música y tus ajustes se quedan como están.'}), luego = boton('Ahora no', quita);
    const baja = boton('Descargar', async () => { try { await manda('new_gotele'); nota.className = 'nota'; nota.textContent = 'Se descarga en tu navegador. Cuando acabe, sigue los pasos.'; luego.textContent = 'Hecho'; } catch (x) { nota.className = 'nota mal'; nota.textContent = x.message; } }, 'lima');
    const pasos = u.windows ? [paso('Descarga el .zip y elige ', el('b', {textContent: 'Extraer todo'}), '.'), paso('Cierra Gotele.'), paso('Cambia tu carpeta de Gotele por la nueva.')] : u.mac ? [paso('Descarga el .dmg y ábrelo.'), paso('Cierra Gotele.'), paso('Arrástralo a Aplicaciones y elige ', el('b', {textContent: 'Reemplazar'}), '.')] : [paso('Descarga el paquete .deb.'), paso('Cierra Gotele.'), paso('Instálalo igual que la primera vez.')];
    const cromo = await capa('placa.webp'); if (!visible) return;      // que no salga el texto sin su cromo
    n.replaceChildren(cromo ? el('img', {src: cromo.src, alt: '', draggable: false}) : '', el('div', {clase: 'dentro'}, el('div', {}, el('h2', {id: 'placa-titulo', textContent: 'Hay un Gotele nuevo'}), el('p', {clase: 'cual', textContent: `Tienes el ${u.app} y ya está el ${u.gotele}.`})), el('ol', {}, ...pasos), nota, el('div', {clase: 'botones'}, baja, luego)));
    n.hidden = false; raiz.classList.add('con-placa'); detras().forEach(q => { q.inert = true; }); sale.a(1, 2); liquido.vasos.forEach(v => v.onda.toca(.5, 70, 10)); baja.focus({focusVisible: manejo.teclado, preventScroll: true});
  }
  return {muestra, quita, get visible() { return visible; }, dentro: (x, y) => visible && Math.abs((x - 1210) / 670) ** 3 + Math.abs((y - 755) / 455) ** 3 < 1};
}
