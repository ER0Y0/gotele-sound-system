const {contextBridge, ipcRenderer} = require('electron');
contextBridge.exposeInMainWorld('escritorio', {
  atravesar: on => ipcRenderer.send('atravesar', on),   // true: the mouse goes through to whatever is behind
  forma: ['linux', 'darwin'].includes(process.platform) ? rects => ipcRenderer.send('forma', rects) : null,      // where there is device, in a 600x375 grid
  arrastrar: on => ipcRenderer.send('arrastrar', on),   // true on press, false on release
  minimizar: () => ipcRenderer.send('minimizar'),
  cerrar: () => ipcRenderer.send('cerrar'),
  delante: on => ipcRenderer.send('delante', on),       // always on top
  progreso: v => ipcRenderer.send('progreso', v),       // 0..1 on the taskbar, -1 hides it
  tamano: size => ipcRenderer.send('tamano', size),     // pequeno | mediano | grande
  elige: process.platform === 'linux' ? start => ipcRenderer.invoke('elige', start) : null,    // a folder; there, the dialog of another program would open behind
  portapapeles: () => ipcRenderer.invoke('portapapeles'),
  ventana: () => ipcRenderer.invoke('ventana'),
  alMinimizar: fn => ipcRenderer.on('oculta', (_, si) => fn(si)),
  alCaer: fn => ipcRenderer.on('caido', () => fn()),
});
