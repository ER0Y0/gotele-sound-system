#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["playwright==1.56.0"]
# ///
"""Recorre Gota entera en un navegador, con descargas de mentira, y falla si algo no responde o la consola da errores.

    uv run --script dev/revisar.py            # todo, en 1200x750 (unos 40 s)
    for n in 1 2 3; do uv run --script dev/revisar.py --parte $n & done; wait    # lo mismo en menos de un minuto
    uv run --script dev/revisar.py --ancho 960    # el aparato a otro tamaño
    uv run --script dev/revisar.py --fotos    # además guarda capturas en /tmp/gota-revisar

La primera vez puede pedir el navegador: uv run --with playwright==1.56.0 playwright install chromium"""
import math, os, re, subprocess, sys, tempfile, time
from pathlib import Path
from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parents[1]
PYTHON = RAIZ / (".venv/Scripts/python.exe" if os.name == "nt" else ".venv/bin/python")
FOTOS = Path("/tmp/gota-revisar") if "--fotos" in sys.argv else None
PARTE = int(sys.argv[sys.argv.index("--parte") + 1]) if "--parte" in sys.argv else 0      # 1, 2 o 3: un tercio, para lanzar los tres a la vez
PUERTOS = {n: q + 10 * PARTE for n, q in {"normal": 8796, "primera": 8797, "vacia": 8798, "terminada": 8799}.items() if PARTE in (0, 3) or n == "normal"}
ANCHO = int(sys.argv[sys.argv.index("--ancho") + 1]) if "--ancho" in sys.argv else 1200
S = ANCHO / 2400                                    # píxeles de pantalla por píxel del lienzo de la piel
if Path("/dev/dxg").exists():                       # WSL: usa la tarjeta gráfica de verdad
    os.environ.update(GALLIUM_DRIVER="d3d12", LD_LIBRARY_PATH="/usr/lib/wsl/lib")
fallos, errores, inicio = [], [], time.time()

ESCRITORIO = """window.llamadas=[];const f=n=>(...a)=>{llamadas.push([n,...a])};window.escritorio={atravesar:f('atravesar'),arrastrar:f('arrastrar'),
minimizar:f('minimizar'),cerrar:f('cerrar'),delante:f('delante'),progreso:f('progreso'),tamano:f('tamano'),portapapeles:async()=>window.copiado||'',
ventana:async()=>({size:'mediano',top:false}),alCaer:g=>{window.caer=g}};"""


def comprueba(nombre, bien):
    print(("  bien  " if bien else "  MAL   ") + nombre, flush=True)
    if not bien:
        fallos.append(nombre)


class Pagina:
    def __init__(self, navegador, escena, escritorio=False):
        self.cx = navegador.new_context(viewport={"width": ANCHO, "height": round(ANCHO * .625)}, permissions=["clipboard-read", "clipboard-write"])
        self.p = self.cx.new_page()
        self.p.on("pageerror", lambda e: errores.append(f"{escena}: {e}"))
        self.p.on("console", lambda m: m.type == "error" and self.anota(escena, m))
        self.p.route(re.compile(r"https://"), lambda r: r.abort())          # nada sale a internet
        if escritorio:
            self.p.add_init_script(ESCRITORIO)
        self.p.goto(f"http://127.0.0.1:{PUERTOS[escena]}/?prueba")
        self.hasta("!!window.gota.reloj && gota.estado.listo && !!gota.can.actual")

    def anota(self, escena, m):
        url = m.location.get("url", "")
        # sin portada (404), sin internet o códecs que este navegador no trae: son casos previstos
        if "/api/cover" in url or url.startswith("https://") or "/api/inspect" in url or "/api/media" in url or getattr(self, "roto", False):
            return
        errores.append(f"{escena}: {m.text} {url}")

    def js(self, expr):
        return self.p.evaluate("()=>(" + expr + ")")

    def hasta(self, expr, s=6):
        fin = time.time() + s
        while time.time() < fin:
            if self.js(expr):
                return True
            self.p.wait_for_timeout(40)
        return False

    def espera(self, ms):
        self.p.wait_for_timeout(ms)

    def lista(self, i):
        self.js(f"void gota.can.abre('lista',{{id:'{i}'}})")
        self.hasta(f"gota.can.actual.datos.id==='{i}' && document.querySelectorAll('.fila:not([hidden])').length>1")
        self.espera(700)

    def foto(self, n):
        if FOTOS:
            self.espera(800)                        # que acabe la transición
            FOTOS.mkdir(exist_ok=True)
            self.p.screenshot(path=str(FOTOS / f"{n}.png"))


def reproductor(g):
    p = g.p
    g.lista("PLcar")
    p.locator(".fila[data-st=ok]").nth(1).click()
    comprueba("clic en una canción: suena", g.hasta("gota.repro.sonando"))
    a = g.js("gota.repro.pista.id")
    p.keyboard.press("Space"); comprueba("espacio: pausa", g.hasta("!gota.repro.sonando"))
    p.keyboard.press("Space"); comprueba("espacio: sigue", g.hasta("gota.repro.sonando"))
    p.locator("#m-siguiente").click(); comprueba("siguiente", g.hasta(f"gota.repro.pista.id!=='{a}' && gota.repro.sonando"))
    p.locator("#m-anterior").click(); comprueba("anterior", g.hasta(f"gota.repro.pista.id==='{a}'"))
    g.hasta("gota.repro.medio.duration>0")
    for f in (.5, .2):
        t = f * 2 * math.pi - math.pi / 2
        p.mouse.click((1120 + 363 * math.cos(t)) * S, (800 + 363 * math.sin(t)) * S); g.espera(120)
        comprueba(f"aro: clic al {f:.0%}", abs(g.js("gota.repro.medio.currentTime/gota.repro.medio.duration") - f) < .05)
    t = g.js("gota.repro.medio.currentTime"); p.keyboard.press("ArrowRight"); comprueba("flecha derecha: +5 s", g.js("gota.repro.medio.currentTime") > t + 4)
    for m in ("lista", "una", "no"):
        p.locator("#m-repetir").click(); comprueba("repetir: " + m, g.js("gota.repro.repetir") == m)
    p.locator("#m-aleatorio").click(); comprueba("aleatorio", g.js("gota.repro.aleatorio")); p.locator("#m-aleatorio").click()
    b = g.js("gota.repro.pista.id"); p.locator(".vista .azar").click()
    comprueba("botón Aleatorio de la playlist: suena otra sin elegirla", g.hasta(f"gota.repro.aleatorio && gota.repro.lista==='PLcar' && gota.repro.pista.id!=={b!r} && gota.repro.sonando")); g.foto("azar"); p.locator("#m-aleatorio").click()
    comprueba("la música mueve el líquido", g.hasta("!gota.liquido.lente.onda.quieta && gota.liquido.pulso>0"))
    comprueba("ficha de Windows", g.js("navigator.mediaSession.metadata?.title===gota.repro.pista.title"))
    x, y = 1548 * S, 1196 * S; v = g.js("gota.repro.volumen"); p.mouse.move(x, y); p.mouse.wheel(0, 100); g.espera(60)
    comprueba("volumen: rueda", g.js("gota.repro.volumen") < v)
    p.mouse.click(x, y); comprueba("volumen: clic silencia", g.js("gota.repro.mudo")); p.keyboard.press("m"); comprueba("M: vuelve el sonido", not g.js("gota.repro.mudo"))
    lleno = "document.querySelector('#volumen').classList.contains('lleno')"
    p.mouse.move(x, y); [p.mouse.wheel(0, -100) for _ in range(20)]; comprueba("volumen lleno: verde", g.hasta(lleno)); g.espera(1200); g.foto("volumen-lleno")
    p.keyboard.press("m"); comprueba("volumen en silencio: azul", g.hasta("!" + lleno)); g.espera(1200); g.foto("volumen-mudo"); p.keyboard.press("m")
    [p.mouse.wheel(0, 100) for _ in range(14)]; g.espera(900); g.foto("volumen-bajo")
    g.foto("musica")


def biblioteca(g):
    p = g.p; primera = "document.querySelector('#ampollas .frasco b').textContent"; a = g.js(primera)
    p.mouse.move(560 * S, 630 * S); p.mouse.wheel(0, 120); comprueba("ampollas: rueda", g.hasta(f"{primera}!=={a!r}"))
    p.locator(".flecha").first.click(); comprueba("ampollas: flecha", g.hasta(f"{primera}==={a!r}"))
    p.locator("#ampollas .frasco").nth(0).click(); comprueba("ampolla: abre su lista", g.hasta("gota.can.actual.datos.id==='PLcromado'")); g.espera(800)
    comprueba("302 canciones con pocas filas", g.js("gota.can.actual.lista.filas.length===302 && document.querySelectorAll('.fila').length<15"))
    p.mouse.move(1846 * S, 800 * S); p.mouse.wheel(0, 3000); comprueba("lista: rueda", g.hasta("gota.can.actual.lista.y>1500"))
    b = p.locator("#bola").bounding_box(); p.mouse.move(b["x"] + 15, b["y"] + 15); p.mouse.down(); p.mouse.move(b["x"] + 15, 965 * S, steps=4); p.mouse.up()
    comprueba("bola de mercurio: llega al final", g.hasta("gota.can.actual.lista.y/gota.can.actual.lista.max>.96"))
    p.keyboard.press("Control+f"); p.keyboard.type("nadia"); comprueba("buscar", g.hasta("gota.can.actual.lista.filas.length>0 && gota.can.actual.lista.filas.length<40")); g.foto("busca"); p.keyboard.press("Escape")
    comprueba("Esc: cierra la búsqueda", g.hasta("!gota.can.actual.buscando"))
    p.locator(".suelta:not(.vacia)").last.click(); comprueba("gota suelta: suena o abre la cola", g.hasta("gota.repro.lista==='single'||gota.repro.lista==='video'||gota.can.actual.que==='cola'"))


def perdida(g):
    p = g.p; g.lista("PLcar"); titulo = g.js("gota.can.actual.lista.filas[2].title")
    carpeta = Path(tempfile.gettempdir()) / f"gota-demo-{PUERTOS['normal']}" / "Música" / "Para el coche"
    for f in carpeta.glob("*.mp3"):
        if titulo in f.name:
            f.unlink()
    g.roto = True; p.locator(".fila[data-st=ok]").nth(2).click()
    comprueba("archivo borrado: lo dice", g.hasta("/No encuentro el archivo/.test(document.querySelector('#aviso').textContent)")); g.foto("borrada")
    comprueba("y pasa a la siguiente", g.hasta(f"gota.repro.sonando && gota.repro.pista.title!=={titulo!r}")); g.roto = False


def enlaces(g):
    p = g.p
    g.js("void navigator.clipboard.writeText('esto no es un enlace')"); p.locator("#pegar").click(); comprueba("sin enlace copiado: deja escribirlo", g.hasta("!document.querySelector('#escribir').hidden"))
    p.keyboard.type("https://vimeo.com/1"); p.keyboard.press("Enter"); comprueba("enlace de otro sitio", g.hasta("/no es de YouTube/.test(document.querySelector('#ayuda').textContent)")); p.keyboard.press("Escape")
    for texto, codigo, cuerpo in (("privada", 502, "Este vídeo es privado."), ("sin conexión", 502, "Ha fallado la conexión a internet.")):
        p.route("**/api/inspect", lambda r, _, c=codigo, t=cuerpo: r.fulfill(status=c, json={"error": t})); g.js("void gota.boca.usa('https://youtu.be/aaaaaaaaaaa')")
        comprueba("enlace con fallo: " + texto, g.hasta(f"document.querySelector('.vista .mal')?.textContent==={cuerpo!r}")); g.foto("fallo-" + texto.split()[0]); p.unroute("**/api/inspect")
    g.js("void navigator.clipboard.writeText('https://www.youtube.com/watch?v=dQw4w9WgXcQ&list=PLverano')"); p.locator("body").click(position={"x": 5, "y": 5}); p.keyboard.press("Control+v")
    comprueba("Ctrl+V: encuentra el enlace", g.hasta("!!document.querySelector('.vista .boton.lima')", 9)); g.espera(600); p.locator(".vista .tubito label").nth(1).click(); g.espera(200); g.foto("enlace")
    comprueba("se puede elegir la playlist entera", g.js("/26 canciones/.test(document.querySelector('.centro').textContent)"))
    a = g.js("gota.estado.formato"); p.locator("#formato button").nth(1).click(); comprueba("formato: cambia el cálculo", g.hasta("/en M4A/.test(document.querySelector('.centro').textContent)")); p.locator("#formato button").nth(0).click()
    n = g.js("gota.estado.jobs.length"); p.locator(".vista .boton.lima").click(); comprueba("descargar: entra en la cola", g.hasta(f"gota.estado.jobs.length>{n}"))
    g.p.evaluate("()=>{const d=new DataTransfer();d.setData('text/plain','https://youtu.be/dQw4w9WgXcQ');document.querySelector('#gota').dispatchEvent(new DragEvent('drop',{dataTransfer:d,bubbles:true,cancelable:true}))}")
    comprueba("soltar un enlace encima", g.hasta("gota.can.actual.que==='enlace'"))


def varios(g):
    p = g.p; ids = ["dQw4w9WgXcQ", "aaaaaaaaaaa", "bbbbbbbbbbb", "ccccccccccc"]
    p.route("**/api/peek", lambda r, q: r.fulfill(status=502, json={"error": "Ya no está disponible en YouTube."}) if ids[3] in q.post_data else r.fulfill(json={"title": "Título " + q.post_data[-6:-2], "artist": "Alguien"}))
    texto = "mis canciones" + "".join(f"\\n{n}. una https://youtu.be/{i}, buena" for n, i in enumerate(ids + ids[:2])) + "\\nhttps://vimeo.com/1"
    g.js(f"void navigator.clipboard.writeText('{texto}')"); g.roto = True; p.locator("#pegar").click()
    comprueba("bloc de notas: encuentra las 4 canciones", g.hasta("gota.can.actual.que==='enlaces' && gota.can.actual.lista.filas.length===4"))
    comprueba("cuenta las repetidas", g.hasta("/2 repetidas/.test(document.querySelector('.bandeja .cabeza')?.textContent)"))
    comprueba("pone los nombres y marca la que no existe", g.hasta("gota.can.actual.lista.filas.filter(f=>/^Título/.test(f.title)).length===3 && gota.can.actual.lista.filas[3].st==='fallo'")); g.espera(700); g.foto("varios"); g.roto = False
    p.locator(".fila:not([hidden]) .chico:not([hidden])").nth(1).click(); comprueba("quitar una antes de bajar", g.hasta("gota.can.actual.lista.filas.length===3"))
    n = g.js("gota.estado.jobs.length"); p.locator(".vista .boton.lima").click(); comprueba("descarga las 2 que valen", g.hasta(f"gota.estado.jobs.length==={n}+2 && gota.can.actual.que==='cola' && gota.can.actual.datos.tab==='sueltas'"))
    g.espera(700); g.foto("sueltas"); n = g.js("gota.can.actual.lista.filas.length"); p.locator(".fila:not([hidden]) .chico").last.click(); comprueba("quitar una suelta de la cola", g.hasta(f"gota.can.actual.lista.filas.length==={n}-1")); p.unroute("**/api/peek")


def descargas(g):
    p = g.p; pie = "document.querySelector('.vista:last-child .pie').textContent"
    g.lista("PLcar"); comprueba("píldora: dice cuántas faltan", g.js("/^Descargas: [\\d.]+$/.test(document.querySelector('#pildora').textContent.trim())"))
    p.locator("#pildora").click(); comprueba("píldora: abre las descargas", g.hasta("gota.can.actual.que==='cola' && gota.can.actual.lista.filas.length>1")); g.espera(700); g.foto("cola")
    comprueba("todo: lo que baja, la playlist y las sueltas", g.js("['PLcromado','sueltas'].every(q=>gota.can.actual.lista.filas.some(f=>f.tab===q||f.job?.key[1]===q))"))
    p.locator(".pest label").nth(1).click(); comprueba("pestaña Playlists", g.hasta("gota.can.actual.lista.filas.length>0 && gota.can.actual.lista.filas.every(f=>f.job.key[1])")); g.espera(300)
    p.locator(".fila", has_text="Verano cromado").first.click(); comprueba("entrar en una playlist", g.hasta("gota.can.actual.que==='tarea' && gota.can.actual.lista.filas.length===302")); g.espera(700); g.foto("tarea")
    p.locator(".vista .azar").click(); comprueba("botón Aleatorio también mientras se descarga", g.hasta("gota.repro.aleatorio && gota.repro.lista==='PLcromado' && gota.repro.sonando")); g.js("void gota.repro.medio.pause()")
    if g.hasta("document.querySelectorAll('#cuentas button').length>0", 25):
        g.espera(400); p.locator("#cuentas button").first.click(); comprueba("cuenta de fallo: lleva a la canción", g.hasta("gota.can.actual.lista.filas[gota.can.actual.lista.guia]?.st==='fallo'")); g.js("void gota.can.actual.lista.ve(0,true)")
    else:
        comprueba("cuenta de fallo: aparece", False)
    comprueba("la que falló primero se bajó de otro vídeo", g.js("gota.estado.jobs.some(j=>j.items.some(i=>i.status==='done'&&i.source))"))
    q = g.js("gota.can.actual.lista.filas[3].id"); p.locator(".fila:not([hidden]) .chico:not([hidden])").nth(3).click(); comprueba("quitar una canción de la playlist", g.hasta(f"gota.can.actual.lista.filas.at(-1).id==='{q}' && gota.can.actual.lista.filas.at(-1).item.status==='left'"))
    p.locator(".volver").click(); comprueba("flecha: vuelve a las descargas, en la misma pestaña", g.hasta("gota.can.actual.que==='cola' && gota.can.actual.datos.tab==='playlists'")); g.espera(700)
    p.locator(".pest label").nth(0).click(); g.espera(200); p.locator(".vista .pie .boton").click(); comprueba("detener todo", g.hasta("!gota.estado.jobs.some(j=>['queued','running'].includes(j.status))", 9)); g.hasta("/Seguir/.test(" + pie + ")"); g.foto("detenida")
    p.locator(".vista .pie .boton").click(); comprueba("seguir descargando", g.hasta("gota.estado.jobs.some(j=>j.status==='running')"))
    g.espera(500); p.locator("#pildora").click(); comprueba("píldora otra vez: vuelve atrás", g.hasta("gota.can.actual.que==='lista'"))
    for i, n in enumerate(("nuevas", "carpeta", "ajustes")):
        p.locator("#teclas button").nth(i).click(); g.espera(350)
    comprueba("tecla Ajustes", g.hasta("gota.can.actual.que==='ajustes'")); g.espera(600); g.foto("ajustes")
    p.keyboard.press("Escape"); comprueba("Esc: vuelve", g.hasta("gota.can.actual.que!=='ajustes'"))


def ventana(g):
    p = g.p; ultima = lambda n: g.js(f"llamadas.filter(l=>l[0]==='{n}').at(-1)?.[1]"); cuantas = lambda n: g.js(f"llamadas.filter(l=>l[0]==='{n}').length")
    p.mouse.move(20, 20); p.mouse.move(24, 24); comprueba("fuera del aparato: el clic pasa", ultima("atravesar") is True); p.mouse.move(1120 * S, 800 * S); comprueba("dentro: no pasa", ultima("atravesar") is False)
    n = cuantas("atravesar"); [p.mouse.move(1120 * S + i, 800 * S) for i in range(12)]; comprueba("solo avisa al cambiar", cuantas("atravesar") == n)
    p.mouse.move(1120 * S, 1330 * S); p.mouse.down(); comprueba("cromo: empieza a mover la ventana", ultima("arrastrar") is True); g.js("void(Object.defineProperty(window,'screenX',{get:()=>window.enX||0,configurable:true}))"); g.js("void(window.maxi=0,window.enX=0,(function f(n){enX+=n<14?45:0;maxi=Math.max(maxi,Math.abs(gota.liquido.inclina.x));n<40&&requestAnimationFrame(()=>f(n+1))})(0))")
    comprueba("al arrastrarla, el líquido se vuelca", g.hasta("maxi>.08")); p.mouse.up(); comprueba("al soltar, para", ultima("arrastrar") is False); comprueba("y luego se calma", g.hasta("Math.abs(gota.liquido.inclina.x)<.01 && gota.liquido.flota.x.x===0"))
    comprueba("avance en la barra de tareas", g.hasta("llamadas.some(l=>l[0]==='progreso' && l[1]>=0)"))
    g.js("void(window.copiado='https://youtu.be/dQw4w9WgXcQ')"); p.locator("#pegar").click(); comprueba("pega desde el portapapeles de Windows", g.hasta("gota.can.actual.que==='enlace'"))
    p.locator("#cerrar").click(); comprueba("cerrar con descargas: pregunta", g.hasta("gota.can.actual.que==='cerrar'")); g.espera(600); g.foto("cerrar"); comprueba("todavía no se ha cerrado", cuantas("cerrar") == 0)
    p.locator("#minimizar").click(); comprueba("minimizar", g.hasta("llamadas.some(l=>l[0]==='minimizar')")); p.mouse.move(1120 * S, 700 * S)
    p.locator(".boton.coral").click(); comprueba("cerrar y detener", g.hasta("llamadas.some(l=>l[0]==='cerrar')"))


def reposo(g):
    g.p.mouse.move(5, 5); n = 99; fin = time.time() + 12      # el líquido tarda unos segundos en calmarse tras el encendido
    while n > 3 and time.time() < fin:
        a = g.js("gota.reloj.cuadros"); g.espera(700); n = g.js("gota.reloj.cuadros") - a
    comprueba(f"en reposo el bucle se duerme ({n} cuadros en 0,7 s)", n <= 3)


def caida(g):
    g.roto = True; g.p.route("**/api/**", lambda r: r.abort()); comprueba("servidor caído: lo dice", g.hasta("gota.can.actual.que==='parada'")); g.espera(500); g.foto("parada")
    g.p.unroute("**/api/**"); comprueba("vuelve solo", g.hasta("gota.can.actual.que!=='parada'")); g.roto = False


def main():
    servidores = {n: subprocess.Popen([str(PYTHON), str(RAIZ / "dev/demo.py"), str(q), n], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True) for n, q in PUERTOS.items()}
    try:
        for n, s in servidores.items():
            if "listo" not in s.stdout.readline():
                sys.exit(f"La demostración «{n}» no arranca.")
        with sync_playwright() as pw:
            nav = pw.chromium.launch(channel="chromium", args=["--use-angle=gl-egl", "--ignore-gpu-blocklist", "--autoplay-policy=no-user-gesture-required", "--mute-audio"])
            g = Pagina(nav, "normal"); g.espera(400)
            for paso in {0: (reproductor, biblioteca, perdida, enlaces, varios, descargas), 1: (reproductor, biblioteca, perdida), 2: (enlaces, varios, descargas), 3: ()}[PARTE]:
                print(f"{paso.__name__} ({time.time() - inicio:.0f} s)"); paso(g)
            if PARTE in (1, 2):
                nav.close(); return informe()
            print(f"ventana ({time.time() - inicio:.0f} s)"); ventana(Pagina(nav, "normal", escritorio=True))
            print(f"otras escenas ({time.time() - inicio:.0f} s)")
            v = Pagina(nav, "primera"); comprueba("primera vez: bienvenida", v.js("gota.can.actual.que==='bienvenida'")); v.espera(900); v.foto("bienvenida")
            v.p.locator(".campo").fill(str(Path(tempfile.gettempdir()) / f"gota-demo-{PUERTOS['primera']}" / "Música")); v.p.locator(".boton.lima").click(); comprueba("empezar", v.hasta("gota.can.actual.que!=='bienvenida'"))
            v = Pagina(nav, "vacia"); comprueba("vacía: explica qué hacer", v.js("gota.can.actual.que==='vacia'")); v.p.locator("#m-play").click(); comprueba("reproducir sin nada: lo explica", v.hasta("!document.querySelector('#aviso').hidden")); v.foto("vacia"); caida(v)
            v = Pagina(nav, "terminada"); v.espera(900); reposo(v); nav.close()
    finally:
        for s in servidores.values():
            s.kill()
    informe()


def informe():
    print(f"\n{time.time() - inicio:.0f} s, {len(fallos)} fallos, {len(errores)} errores de consola")
    for e in dict.fromkeys(errores):
        print("  -", e)
    sys.exit(bool(fallos or errores))


if __name__ == "__main__":
    main()
