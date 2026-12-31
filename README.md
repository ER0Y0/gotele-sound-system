<p align="center">
  <a href="https://er0y0.github.io/gotele-sound-system/"><picture><source media="(prefers-reduced-motion: reduce)" srcset="docs/cartel-quieto.webp"><img src="docs/cartel.webp" width="100%" alt="La web de Gotele: el reproductor de cromo colgado de una pared de gotelé. Alguien pulsa el play, sube el líquido, se apaga la luz y todo brilla en verde. Una nota dice: Está vivo. Entra y tócalo."></picture></a>
</p>

<h1 align="center">Gotele Sound System</h1>

<p align="center">Un reproductor como los que en el 2000 imaginaban para el futuro.<br>Pegas un enlace, el líquido sube y la canción ya es tuya, en tu ordenador.</p>

<p align="center">
  <a href="https://er0y0.github.io/gotele-sound-system/"><img src="docs/entrar.webp" width="354" alt="Entra y tócalo"></a><br>
  Funciona en el navegador, sin descargar nada y con canciones inventadas.
</p>

<p align="center">
  <b>¿Lo quieres en tu ordenador?</b> Gratis y sin cuentas.<br><br>
  <a href="https://github.com/ER0Y0/gotele-sound-system/releases/latest/download/Gotele-Sound-System-Windows.zip"><img src="docs/windows.webp" width="256" alt="Descargar para Windows, 296 MB"></a>
  <a href="https://github.com/ER0Y0/gotele-sound-system/releases/latest/download/Gotele-Sound-System-Linux.deb"><img src="docs/linux.webp" width="256" alt="Descargar para Ubuntu y Debian, 268 MB, beta"></a>
  <a href="https://github.com/ER0Y0/gotele-sound-system/releases/latest/download/Gotele-Sound-System-Mac.dmg"><img src="docs/mac.webp" width="256" alt="Descargar para Mac con chip M, 257 MB, beta"></a><br>
  <a href="#cómo-se-usa">Cómo se instala</a>
</p>

<p align="center"><i><a href="#in-english">Read this in English</a></i></p>

## Qué hace

Descarga canciones, vídeos y playlists de YouTube y YouTube Music, los guarda en tu carpeta de música y los reproduce.

- **Pega lo que quieras.** Una canción, una playlist entera o un montón de enlaces de golpe.
- **Elige formato.** MP3, M4A o vídeo MP4.
- **Si un vídeo ya no existe, busca la misma canción en otro.** Compara título, artista y duración, y descarta directos, karaokes y remezclas. Si no encuentra una igual, te lo dice.
- **Tus playlists siguen creciendo.** Vuelve a pegar el enlace y baja solo las canciones que falten.
- **Escúchalo ahí mismo.** Con aleatorio, repetir, búsqueda y vídeo en grande.
- **Tu música es tuya.** Son archivos normales en tu disco, con su título, su artista y su portada.

## De dónde sale

De cuando el futuro era brillante, redondo y un poco raro.

Alrededor del año 2000, los reproductores de música no eran rectángulos. Tenían formas imposibles, flotaban sobre el escritorio y parecían objetos de una nave. Gotele Sound System recupera esa idea y la mezcla con dos estéticas de la época: el **futurismo Y2K**, con su cromo líquido, y el **Frutiger Aero**, con sus cristales, su agua y sus burbujas.

Aquí el líquido no es un adorno, sino la forma de contarte las cosas:

- Cada playlist es un frasco, y se llena según las canciones que ya tienes.
- La lente grande sube con cada descarga y ondea con la música.
- El volumen es otro depósito: verde cuando está lleno, azul cuando se vacía.
- Si arrastras el aparato, todo lo de dentro se vuelca y salpica.

El nombre viene del gotelé, la pintura a gotas de tantas paredes españolas. Y de las gotas, claro.

[![El aparato de cromo moviéndose por la pantalla: el líquido se vuelca, salpica y vuelve a su sitio](docs/gotele.webp)](https://er0y0.github.io/gotele-sound-system/)

**[Arrástralo tú en la web](https://er0y0.github.io/gotele-sound-system/)** y mira cómo se vuelca. *Las canciones y los artistas de las imágenes son inventados.*

## Cómo se usa

<details>
<summary><b>En Windows</b></summary>

1. Descarga el `.zip` desde [Releases](https://github.com/ER0Y0/gotele-sound-system/releases/latest).
2. Haz clic derecho en él y elige **Extraer todo**. No lo abras desde dentro del `.zip`.
3. En la carpeta extraída, abre **Gotele Sound System**.
4. Si Windows muestra «Windows protegió su PC», pulsa **Más información** y **Ejecutar de todas formas**. Sale porque el programa no tiene una firma de pago.
5. Elige tu carpeta de música, copia un enlace de YouTube y pulsa **Pegar enlace**.

</details>

<details>
<summary><b>En Ubuntu y Debian (beta)</b></summary>

Para ordenadores de 64 bits (x86), con Ubuntu 22.04 o Debian 12 en adelante.

1. Descarga [`Gotele-Sound-System-Linux.deb`](https://github.com/ER0Y0/gotele-sound-system/releases/latest/download/Gotele-Sound-System-Linux.deb).
2. Abre una terminal en la carpeta donde lo has descargado y escribe:

   ```bash
   sudo apt install ./Gotele-Sound-System-Linux.deb
   ```

3. Abre **Gotele Sound System** desde el menú de aplicaciones.

En Pop!_OS con el escritorio COSMIC verás una línea fina alrededor de la ventana. La dibuja COSMIC: se quita en **Settings > Desktop > Appearance > Window shadow and corners**, desactivando **Match system corners and apply shadows** en **Floating windows**. Afecta a todas las ventanas.

Para quitarlo: `sudo apt remove gotele-sound-system`. Tu música no se toca.

</details>

<details>
<summary><b>En Mac (beta)</b></summary>

Para Mac con chip de Apple (M1 o posterior) y macOS 13 en adelante.

1. Descarga [`Gotele-Sound-System-Mac.dmg`](https://github.com/ER0Y0/gotele-sound-system/releases/latest/download/Gotele-Sound-System-Mac.dmg), ábrelo y arrastra **Gotele Sound System** a **Aplicaciones**.
2. Ábrelo. La primera vez macOS lo bloquea, porque el programa no tiene una firma de pago.
3. Ve a **Ajustes del Sistema > Privacidad y seguridad**, baja hasta el aviso sobre Gotele y pulsa **Abrir igualmente**.

</details>

### En todos

Al abrirse, Gotele pregunta a PyPI y a GitHub si hay versiones nuevas. La de yt-dlp, el programa que descarga, la instala solo unos días después de salir; la suya te la anuncia al abrirse, con los pasos para cambiarla. Se apaga en **Ajustes**, en «Actualizar al abrir».

Las playlists tienen que ser públicas o «No listadas». El aparato se mueve arrastrándolo por el cromo.

## Cómo está hecho

- **El cromo** es un objeto 3D: su forma se calcula con Python y se renderiza en Blender, con cada botón también hundido e iluminado. Está en [`piel3d/`](piel3d).
- **El líquido** se simula en directo con WebGL: cada depósito tiene sus propias olas, su inclinación y sus burbujas. Está en [`web/js/liquido.js`](web/js/liquido.js) y [`web/js/sombras.js`](web/js/sombras.js).
- **La ventana** es de Electron, transparente y sin marco: donde no hay aparato, el clic pasa a lo que tengas detrás.
- **El motor** es un servidor en Python que solo escucha en tu ordenador. De las descargas se encargan [yt-dlp](https://github.com/yt-dlp/yt-dlp) y [FFmpeg](https://ffmpeg.org).

Para verlo por dentro con descargas de mentira, sin tocar YouTube ni tu música, necesitas [uv](https://docs.astral.sh/uv/) y los programas `ffmpeg` y `ffprobe` dentro de una carpeta `bin/`:

```bash
uv sync
uv run dev/demo.py     # y abre http://127.0.0.1:8790
uv run pytest          # las pruebas
uv run --script dev/revisar.py     # recorre la interfaz en un navegador
```

El programa de Windows se monta con [`windows/empaquetar.sh`](windows/empaquetar.sh), y el paquete de Ubuntu y Debian con [`linux/empaquetar.sh`](linux/empaquetar.sh). El de Mac, con [`mac/empaquetar.sh`](mac/empaquetar.sh), que solo funciona en un Mac.

## Uso responsable

Es un proyecto personal, sin relación con YouTube ni con Google. Las condiciones de YouTube no permiten, en general, descargar su contenido. Úsalo para tu uso personal y con música que tengas derecho a descargar, y apoya a los artistas que te gustan.

## Créditos

- [yt-dlp](https://github.com/yt-dlp/yt-dlp) (Unlicense), [FFmpeg](https://github.com/yt-dlp/FFmpeg-Builds) (GPL), [Deno](https://github.com/denoland/deno) (MIT), [Electron](https://github.com/electron/electron) (MIT), [mutagen](https://github.com/quodlibet/mutagen) (GPL) y [Python](https://www.python.org) (PSF) van incluidos en la descarga.
- Tipografías [Zen Dots](https://github.com/googlefonts/zen-dots), [K2D](https://github.com/cadsondemak/K2D) y [Kodchasan](https://github.com/cadsondemak/Kodchasan), con licencia SIL Open Font.
- Idea y dirección de Eric ([@ER0Y0](https://github.com/ER0Y0)). Programado con la ayuda de Claude.
- Versión para Mac de [@6414-806](https://github.com/6414-806).

El código de este repositorio tiene [licencia MIT](LICENSE).

## In English

Gotele Sound System is a music player for Windows, Mac, Ubuntu and Debian shaped like the future people imagined around 2000: liquid chrome, glass and lime green fluid. Paste links to songs or whole playlists from YouTube or YouTube Music, and it saves them as MP3, M4A or MP4 and plays them. If a video is gone, it looks for the same song in another one. The fluid shows what is going on: jars fill up as playlists download, the big lens ripples with the music, and everything sloshes when you drag the window.

**[Try it in your browser](https://er0y0.github.io/gotele-sound-system/)**, nothing to install.

[Download the latest version](https://github.com/ER0Y0/gotele-sound-system/releases/latest), extract the whole `.zip` and open **Gotele Sound System**. On Ubuntu 22.04+ or Debian 12+ (64-bit, beta), get the [`.deb`](https://github.com/ER0Y0/gotele-sound-system/releases/latest/download/Gotele-Sound-System-Linux.deb) and run `sudo apt install ./Gotele-Sound-System-Linux.deb`. On a Mac with Apple Silicon and macOS 13+ (beta), get the [`.dmg`](https://github.com/ER0Y0/gotele-sound-system/releases/latest/download/Gotele-Sound-System-Mac.dmg), drag the app to Applications and, the first time, allow it in System Settings > Privacy & Security. The interface is in Spanish. For personal use, with music you have the right to download. Not affiliated with YouTube or Google.
