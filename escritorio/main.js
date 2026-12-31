// Gota's window: transparent, frameless, and invisible to the mouse where there is no device.
const {app, BrowserWindow, Menu, ipcMain, screen, clipboard, dialog} = require('electron');
const {spawn} = require('child_process');
const path = require('path'), fs = require('fs');

const RATIO = 1200 / 750, WIDTHS = {pequeno: 960, mediano: 1200, grande: 1500};
const HOME = path.join(process.resourcesPath, 'programa');
const LINUX = process.platform === 'linux', MAC = process.platform === 'darwin';
const COSMIC = LINUX && /\bcosmic\b/i.test(process.env.XDG_CURRENT_DESKTOP || process.env.XDG_SESSION_DESKTOP || '');  // Pop!_OS
const DATA = process.env.MUSICA_DATA || (LINUX ? path.join(process.env.XDG_DATA_HOME || path.join(app.getPath('home'), '.local/share'), 'gotele-sound-system')
  : MAC ? path.join(app.getPath('appData'), 'Gotele Sound System')
  : path.join(process.env.LOCALAPPDATA || app.getPath('userData'), 'Gota'));  // the first name: kept so nobody loses their library
const MEMORY = path.join(DATA, 'ventana.json');
let win, server, url = process.env.GOTA_URL, drag, dragging = false, memory = {size: 'mediano'};

app.setPath('userData', path.join(DATA, 'escritorio'));
app.setAppUserModelId('gota.descargas.musica');
try { memory = {...memory, ...JSON.parse(fs.readFileSync(MEMORY, 'utf8'))}; } catch {}
const remember = () => { try { fs.mkdirSync(DATA, {recursive: true}); fs.writeFileSync(MEMORY, JSON.stringify(memory)); } catch {} };

function startServer() {
  return new Promise((done, fail) => {
    let errors = 'ignore'; try { fs.mkdirSync(DATA, {recursive: true}); errors = fs.openSync(path.join(DATA, 'arranque.log'), 'w'); } catch {}      // what fails before server.log exists
    server = spawn(path.join(HOME, 'python', LINUX || MAC ? 'bin/python3' : 'python.exe'), [path.join(HOME, 'launch.py')],
      {cwd: HOME, windowsHide: true, stdio: ['pipe', 'pipe', errors], env: {...process.env, GOTA_HIJO: '1', PYTHONUTF8: '1', MUSICA_DATA: DATA,
        ...(MAC && {PYTHONDONTWRITEBYTECODE: '1'})}});
    let text = '';
    server.stdout.on('data', d => {
      text += d;
      const m = /GOTA (\d+) (\S+)\s*\n/.exec(text);
      if (m) done(`http://127.0.0.1:${m[1]}/?clave=${m[2]}`);
    });
    server.on('error', fail);
    server.on('exit', code => {
      fail(Error('El programa de descargas no ha podido arrancar (' + code + ').'));
      if (win && !win.isDestroyed()) win.webContents.send('caido');
    });
    setTimeout(() => fail(Error('El programa de descargas tarda demasiado en arrancar.')), 40000);
  });
}

function bounds(size, near) {
  const area = (near ? screen.getDisplayMatching(near) : screen.getPrimaryDisplay()).workArea;
  const width = Math.round(Math.min(WIDTHS[size] || 1200, area.width * .98, area.height * .98 * RATIO)), height = Math.round(width / RATIO);
  let x = area.x + (area.width - width) / 2, y = area.y + (area.height - height) / 2;
  if (near) { x = near.x + (near.width - width) / 2; y = near.y + (near.height - height) / 2; }
  // never leave it out of reach, for instance after unplugging a screen
  x = Math.min(Math.max(x, area.x - width * .5), area.x + area.width - width * .5);
  y = Math.min(Math.max(y, area.y - height * .1), area.y + area.height - height * .5);
  return {x: Math.round(x), y: Math.round(y), width, height};
}

async function open() {
  if (!url) url = await startServer();
  const last = memory.bounds && ['x', 'y', 'width', 'height'].every(k => Number.isFinite(memory.bounds[k])) ? memory.bounds : null;
  win = new BrowserWindow({...bounds(memory.size, last), frame: false, transparent: true, hasShadow: false, resizable: false, maximizable: false,
    fullscreenable: false, show: false, title: 'Gotele Sound System', backgroundColor: '#00000000', icon: path.join(__dirname, 'icon.png'),
    webPreferences: {preload: path.join(__dirname, 'preload.js'), contextIsolation: true, sandbox: true, nodeIntegration: false}});
  if (MAC) Menu.setApplicationMenu(Menu.buildFromTemplate([  // without it, Cmd+C, Cmd+V and Cmd+Q do nothing
    {label: app.name, submenu: [{role: 'hide', label: 'Ocultar Gotele'}, {role: 'hideOthers', label: 'Ocultar otros'}, {role: 'unhide', label: 'Mostrar todo'}, {type: 'separator'}, {role: 'quit', label: 'Salir de Gotele'}]},
    {label: 'Edición', submenu: [{role: 'undo', label: 'Deshacer'}, {role: 'redo', label: 'Rehacer'}, {type: 'separator'}, {role: 'cut', label: 'Cortar'}, {role: 'copy', label: 'Copiar'}, {role: 'paste', label: 'Pegar'}, {role: 'selectAll', label: 'Seleccionar todo'}]},
    {label: 'Ventana', submenu: [{label: 'Minimizar', accelerator: 'Cmd+M', click: () => win.minimize()}, {label: 'Cerrar', accelerator: 'Cmd+W', click: () => win.close()}]}]));
  else win.setMenu(null);
  const page = win.webContents;
  page.setWindowOpenHandler(() => ({action: 'deny'}));
  page.on('will-navigate', (e, to) => { if (new URL(to).origin !== new URL(url).origin) e.preventDefault(); });
  page.session.setPermissionRequestHandler((_, __, answer) => answer(false));
  page.on('render-process-gone', () => win.reload());
  win.once('ready-to-show', () => win.show());
  win.on('minimize', () => page.send('oculta', true));
  win.on('restore', () => page.send('oculta', false));
  win.on('closed', () => app.quit());
  await win.loadURL(url);
  if (!win.isDestroyed() && !win.isVisible()) win.show();      // without a graphics card, ready-to-show does not always come
}

const mine = fn => (e, ...args) => { if (win && e.sender === win.webContents) return fn(...args); };
// Linux cannot let the mouse through and still follow it, so there the window is cut to the shape of the device.
// COSMIC paints black what is cut away (pop-os/cosmic-comp#677): left whole, it is transparent, although it keeps the clicks
let shape = [];
const cut = () => {
  if (!LINUX || COSMIC || !shape.length) return; const k = win.getBounds().width / 600;
  win.setShape(shape.map(([x, y, w, h]) => { const l = Math.floor(x * k), t = Math.floor(y * k); return {x: l, y: t, width: Math.ceil((x + w) * k) - l, height: Math.ceil((y + h) * k) - t}; }));
};
ipcMain.on('forma', mine(rects => {
  if (!Array.isArray(rects) || rects.length > 20000 || !rects.every(r => Array.isArray(r) && r.length === 4 && r.every(Number.isFinite))) return;
  shape = rects; cut(); if (MAC) watch();
}));
// On a Mac the page can be too busy drawing to say in time that the mouse is over the device, and the click would go to the
// window behind. So here the pointer is followed from this side, with the same shape.
let watching, through;
function watch() {
  const grid = new Uint8Array(600 * 375);
  for (const [x, y, w, h] of shape) for (let j = Math.max(0, y); j < Math.min(375, y + h); j++) grid.fill(1, j * 600 + Math.max(0, x), j * 600 + Math.min(600, x + w));
  clearInterval(watching);
  watching = setInterval(() => {
    if (win.isDestroyed()) return clearInterval(watching);
    if (dragging || !win.isVisible() || win.isMinimized()) return;
    const p = screen.getCursorScreenPoint(), b = win.getBounds(), i = Math.floor((p.x - b.x) * 600 / b.width), j = Math.floor((p.y - b.y) * 375 / b.height);
    const out = !(i >= 0 && i < 600 && j >= 0 && j < 375 && grid[j * 600 + i]);
    if (out !== through) { through = out; win.setIgnoreMouseEvents(out, {forward: true}); }
  }, 8);
}
ipcMain.on('atravesar', mine(on => LINUX || MAC || win.setIgnoreMouseEvents(!!on, {forward: true})));
ipcMain.on('arrastrar', mine(on => {
  clearInterval(drag); dragging = !!on;
  if (on) {
    const from = screen.getCursorScreenPoint(), start = win.getBounds();
    drag = setInterval(() => {
      const p = screen.getCursorScreenPoint();
      win.setBounds({...start, x: start.x + p.x - from.x, y: start.y + p.y - from.y});
    }, 8);
  } else { memory.bounds = win.getBounds(); remember(); }
}));
ipcMain.on('minimizar', mine(() => win.minimize()));
ipcMain.on('cerrar', mine(() => { clearInterval(drag); memory.bounds = win.getBounds(); remember(); win.close(); }));
ipcMain.on('delante', mine(on => { memory.top = !!on; win.setAlwaysOnTop(!!on); remember(); }));
ipcMain.on('progreso', mine(v => win.setProgressBar(typeof v === 'number' && v >= 0 ? Math.min(v, 1) : -1)));
ipcMain.on('tamano', mine(size => {
  if (!WIDTHS[size]) return;
  memory.size = size; win.setBounds(bounds(size, win.getBounds())); cut(); memory.bounds = win.getBounds(); remember();
}));
ipcMain.handle('portapapeles', mine(() => clipboard.readText().slice(0, 200000)));
ipcMain.handle('elige', mine(async start => {
  const {canceled, filePaths} = await dialog.showOpenDialog(win, {title: 'Elige una carpeta', defaultPath: typeof start === 'string' && path.isAbsolute(start) ? start : app.getPath('home'), properties: ['openDirectory', 'createDirectory']});
  return canceled ? null : filePaths[0] || null;
}));
ipcMain.handle('ventana', mine(() => ({size: memory.size, top: !!memory.top})));

if (!app.requestSingleInstanceLock()) app.quit();
else {
  app.on('second-instance', () => { if (win) { if (win.isMinimized()) win.restore(); win.show(); win.focus(); } });
  app.on('activate', () => { if (win) { if (win.isMinimized()) win.restore(); win.show(); } });  // a click on the Dock
  app.whenReady().then(open).then(() => win.setAlwaysOnTop(!!memory.top)).catch(error => { dialog.showErrorBox('Gotele Sound System', error.message); app.quit(); });
  app.on('quit', () => { if (server) { server.stdin.end(); setTimeout(() => server.kill(), 1500).unref(); } });
}
