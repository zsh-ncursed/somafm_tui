# SomaFM TUI Player

[![AUR Version](https://img.shields.io/aur/version/somafm_tui)](https://aur.archlinux.org/packages/somafm_tui)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)

**Idiomas:** [English](README.md) | [Español](README.es-ES.md)

**SomaFM TUI Player** es una aplicación moderna de terminal para escuchar [SomaFM](https://somafm.com/) — la legendaria radio por internet con más de 40 canales únicos.

La aplicación combina una interfaz minimalista, ricas funcionalidades y un bajo consumo de recursos, lo que la hace ideal para flujos de trabajo basados en terminal.

---

## 🌟 Características

### Características Principales

- **📻 40+ Canales de Radio** — Accede a todos los canales de SomaFM directamente desde tu terminal
- **🎵 Metadatos de Pistas** — Visualización en tiempo real del artista y título de la pista, además de un historial rodante de las pistas reproducidas recientemente (hasta 10) que persiste entre cambios de canal y detenciones/inicios, con atribución de canal por entrada
- **❤️ Favoritos** — Guarda canales y pistas individuales favoritas con persistencia local
- **🎨 Temas de Color** — 20+ temas integrados (oscuros y claros); edita `themes.json` y cambia con `t`/`y` sin reiniciar
- **🔊 Control de Volumen** — Ajusta el volumen con atajos de teclado y una barra temporal en pantalla
- **⏱ Temporizador de Apagado** — Apagado automático con temporizador configurable (1–480 minutos)
- **🔍 Búsqueda** — Búsqueda rápida de canales por nombre y descripción (las teclas de volumen funcionan durante la búsqueda)
- **📊 Ordenamiento por Uso** — Canales ordenados por historial de escucha
- **🔍 Modo Solo Favoritos** — Filtra la lista de canales para mostrar solo favoritos (`z`)
- **💚 Añadir Pista a Favoritos** — Guarda la pista que se está reproduciendo con `f` (solo añadir)
- **🙈 Alternar Pistas de Atajos** — Ocultar/mostrar el pie de página con atajos de teclado (`x`)
- **👥 Conteo de Oyentes** — Muestra el número de oyentes por canal
- **🎚 Selección de Bitrate** — Elige la calidad del flujo por canal
- **📋 Detalles del Canal** — Descripción, oyentes y bitrate mostrados en el panel de reproducción
- **🎭 Íconos de Canal** — Emoji específicos del género en el panel de reproducción, auto-detectados por terminal. Cambia a `♪` cuando las fuentes de emoji no están disponibles (sin cuadrados de glifo faltante). Se puede forzar con `SOMAFM_EMOJI=0`/`=1`
- **💬 Notificaciones Emergentes** — Mensajes breves en pantalla para cambios de tema, favoritos y configuraciones
- **📐 Redimensión de Terminal** — El diseño se redibuja automáticamente cuando se cambia el tamaño de la ventana de terminal

### Integración del Sistema

- **🎧 MPRIS/D-Bus** — Teclas multimedia de Linux, control de volumen, metadatos y arte de canal en applets multimedia de escritorio
- **⌨️ Navegación Vim** — Navegación con teclas `j`/`k` para usuarios de Vim
- **📦 Paquete AUR** — Instalación fácil en Arch Linux mediante AUR
- **✅ Verificación de Dependencias** — Mensajes útiles al inicio si falta MPV o paquetes de Python

---

## 📦 Instalación

### Arch Linux (Recomendado)

Instala desde **AUR** (Arch User Repository):

```bash
paru -S somafm_tui
# or
yay -S somafm_tui
```

Instalación manual desde AUR:

```bash
git clone https://aur.archlinux.org/somafm_tui.git
cd somafm_tui
makepkg -si
```

Después de la instalación, ejecuta la aplicación con:
```bash
somafm-tui
```

### Instalación desde el Código Fuente

```bash
# Clone the repository
git clone https://github.com/zsh-ncursed/somafm_tui.git
cd somafm_tui

# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run the application
python -m somafm_tui
```

### Instalación via pip

Instala directamente desde PyPI (cuando esté disponible):

```bash
pip install somafm-tui
```

O instala desde el repositorio:

```bash
pip install git+https://github.com/zsh-ncursed/somafm_tui.git
```

Después de la instalación pip, el comando `somafm-tui` estará disponible en tu PATH.

### Instalación via pipx

[pipx](https://pipx.pypa.io/) instala aplicaciones CLI de Python en entornos aislados. Forma recomendada de instalar `somafm-tui` sin afectar los paquetes del sistema:

```bash
# Install pipx (if not already installed)
pip install pipx
# or on Arch Linux: sudo pacman -S python-pipx

# Install somafm-tui
pipx install somafm-tui
```

Después de la instalación, ejecuta con:
```bash
somafm-tui
```

Para actualizar:
```bash
pipx upgrade somafm-tui
```

> **Nota:** `mpv` todavía debe estar instalado en tu sistema mediante tu gestor de paquetes (ver [Dependencias](#dependencias)).

### Scripts de Shell

Inicia rápidamente usando los scripts proporcionados:

```bash
# Fish shell
./somafm.fish

# Bash/Zsh
./somafm.sh
# or
./somafm.bash
```

### Dependencias

- **Python 3.8+**
- **MPV** — Reproductor multimedia para la reproducción de flujos
- **python-requests** — Cliente HTTP para peticiones API
- **python-mpv** — Enlaces de Python para MPV
- **python-dbus-next** — Integración D-Bus para MPRIS (opcional)
- **Fuente de emoji** — Para íconos de canal en el panel de reproducción (opcional). Sin una, la aplicación cambia al símbolo simple `♪`. Recomendado: [Noto Color Emoji](https://github.com/googlefonts/noto-emoji) (`noto-fonts-emoji` en Arch, `fonts-noto-color-emoji` en Debian/Ubuntu). Forzar la detección automática con `SOMAFM_EMOJI=0` o `=1`

#### Instalación de Dependencias en Diferentes Distribuciones

**Arch Linux:**
```bash
sudo pacman -S python mpv python-requests python-mpv python-dbus-next
```

**Ubuntu/Debian:**
```bash
sudo apt-get install python3 python3-pip mpv libmpv-dev
pip install requests mpv dbus-next
```

**Fedora:**
```bash
sudo dnf install python3 python3-pip mpv mpv-libs
pip install requests mpv dbus-next
```

---

## ⌨️ Controles

### Modo Interactivo

Inicia la aplicación:
```bash
somafm-tui
```

Presiona `?` en la aplicación para ver la ayuda completa (incluye número de versión).

### Navegación

| Tecla | Acción |
|-----|--------|
| `↑` / `↓` o `j` / `k` | Navegar por la lista de canales |
| `Enter` o `l` | Reproducir el canal seleccionado |
| `/` | Buscar canales |
| `?` | Alternar ventana de ayuda |
| `Esc` | Salir de búsqueda / cerrar ayuda / cancelar entrada del temporizador de apagado |
| `f` | Añadir pista actual a favoritos |
| `Ctrl+F` | Alternar canal favorito (ícono de corazón) |
| `t` / `y` | Ciclar temas de color hacia adelante/atrás |
| `z` | Alternar filtro solo favoritos (persistente en configuración) |
| `x` | Alternar pie de página con pistas de atajos de teclado (persistente en configuración) |
| `q` | Salir de la aplicación |

### Reproducción

| Tecla | Acción |
|-----|--------|
| `Space` | Alternar reproducir/pausar |
| `h` | Detener reproducción |
| `r` | Ciclar bitrate (si está disponible) |
| `s` | Establecer temporizador de apagado |
| `PgUp` / `b` | Subir volumen (muestra barra de volumen temporal) |
| `PgDn` / `v` | Bajar volumen (muestra barra de volumen temporal) |
| `f` | Añadir pista actual a favoritos (requiere metadatos de pista) |
| `Ctrl+F` | Alternar canal favorito (ícono de corazón) |

### Apariencia

| Tecla | Acción |
|-----|--------|
| `t` | Ciclar tema de color hacia adelante |
| `y` | Ciclar tema de color hacia atrás |

### Interfaz de Línea de Comandos

La aplicación admite varios argumentos CLI para automatización y acciones rápidas:

```bash
# Show help
somafm-tui --help

# List all available channels (short: -l)
somafm-tui --list-channels

# Search for channels (short: -s)
somafm-tui --search "drone"

# Show favorite channels (short: -f)
somafm-tui --favorites

# List available themes
somafm-tui --list-themes

# Play channel by ID or title, with custom settings
somafm-tui --play dronezone --volume 70 --theme dracula
somafm-tui -p "Drone Zone" -v 50 -t monochrome

# Set sleep timer from command line (minutes)
somafm-tui --sleep 60

# Disable MPRIS integration
somafm-tui --no-dbus

# Combine multiple options
somafm-tui -p groovesalad -v 50 -t monochrome --sleep 30
```

| Opción | Abreviatura | Descripción |
|--------|-------|-------------|
| `--play` | `-p` | ID o título del canal a reproducir al iniciar |
| `--volume` | `-v` | Nivel de volumen (0–100) |
| `--theme` | `-t` | Nombre del tema de color |
| `--list-channels` | `-l` | Listar canales y salir |
| `--search` | `-s` | Buscar canales y salir |
| `--favorites` | `-f` | Listar canales favoritos y salir |
| `--sleep` | | Temporizador de apagado en minutos (1–480) |
| `--no-dbus` | | Deshabilitar MPRIS/D-Bus |
| `--list-themes` | | Listar temas y salir |
| `--version` | | Mostrar versión y salir |

### MPRIS (Teclas Multimedia)

Cuando el soporte de D-Bus está activado (`dbus_allowed: true` en config), la aplicación se registra como `org.mpris.MediaPlayer2.somafm_tui` y responde a:

- **Reproducir/Pausar** — Alternar reproducción (o iniciar el canal seleccionado si está detenido)
- **Siguiente** — Canal siguiente en la lista
- **Anterior** — Canal anterior en la lista
- **Detener** — Detener reproducción
- **Volumen** — Establecer volumen vía propiedad de D-Bus (0.0–1.0)
- **Salir** — Salir de la aplicación

Con `dbus_send_metadata = true`, se envía el título y artista de la pista a los applets multimedia. Activa `dbus_send_metadata_artworks` y `dbus_cache_metadata_artworks` para mostrar el arte del canal (almacenado en caché en `/tmp/.somafmtmp/cache/artworks/`).

---

## ⚙️ Configuración

### Archivo de Configuración

La configuración se almacena en `~/.config/somafm_tui/somafm.cfg` (XDG Base Directory). En el primer inicio, los archivos de la ruta heredada `~/.somafm_tui/` se migran automáticamente si están presentes.

```ini
# Configuration file for SomaFM TUI Player
#
# theme: Color theme
# dbus_allowed: Enable MPRIS/D-Bus support for media keys (true/false)
# dbus_send_metadata: Send channel metadata over D-Bus (true/false)
# dbus_send_metadata_artworks: Send channel picture with metadata over D-Bus (true/false)
# dbus_cache_metadata_artworks: Cache channel picture locally for D-Bus (true/false)
# volume: Default volume (0-100)
# show_only_favorites: Show only favorite channels (true/false)
# show_footer: Show footer instructions (true/false)
#
[somafm]
theme = default
dbus_allowed = false
dbus_send_metadata = false
dbus_send_metadata_artworks = false
dbus_cache_metadata_artworks = true
volume = 100
show_only_favorites = false
show_footer = true
```

### Ejemplos de Configuración

**Configuración básica con volumen personalizado:**
```ini
[somafm]
theme = dracula
volume = 80
dbus_allowed = false
```

**Integración MPRIS completa (escritorio Linux):**
```ini
[somafm]
theme = github-dark
dbus_allowed = true
dbus_send_metadata = true
dbus_send_metadata_artworks = true
dbus_cache_metadata_artworks = true
volume = 70
```

**Configuración mínima (sin D-Bus, tema predeterminado):**
```ini
[somafm]
theme = default
dbus_allowed = false
volume = 100
```

### Temas Disponibles

Ejecuta `somafm-tui --list-themes` para ver todos los temas disponibles:

#### Temas Oscuros

| Tema | Descripción |
|-------|-------------|
| `default` | Tema Oscuro Predeterminado — Tema oscuro clásico con alto contraste |
| `dracula` | Dracula — Popular tema oscuro con acentos de rosa y cian |
| `github-dark` | GitHub Dark — Tema oscuro oficial de GitHub |
| `gruvbox` | Gruvbox Dark — Tema de terminal retro con colores cálidos |
| `monokai` | Monokai Pro — Tema vibrante con colores pastel |
| `nord` | Nord — Tema azul ártico con tonos fríos |
| `one-dark` | One Dark — Tema oscuro predeterminado de Atom |
| `solarized-dark` | Solarized Dark — Contraste equilibrado con cian/azul |
| `tokyo-night` | Tokyo Night Storm — Tema azul/púrpura profundo |
| `ayu-dark` | Ayu Dark — Tema oscuro minimalista con acentos brillantes |
| `ayu-mirage` | Ayu Mirage — Tema oscuro con colores cálidos de atardecer |
| `night-owl` | Night Owl — Tema oscuro optimizado para programación nocturna |
| `catppuccin` | Catppuccin Mocha — Tema oscuro pastel |
| `cobalt` | Cobalt — Clásico tema azul oscuro |
| `zenburn` | Zenburn — Tema oscuro de bajo contraste |
| `everforest` | Everforest Dark — Tema oscuro inspirado en la naturaleza |
| `kanagawa` | Kanagawa Dragon — Tema oscuro inspirado en Japón |
| `snazzy` | Snazzy — Tema popular de Hyper terminal |
| `monochrome-dark` | Monocromo — Tema puro negro y blanco |

#### Temas Claros

| Tema | Descripción |
|-------|-------------|
| `one-light` | One Light — Tema claro de Atom |
| `github-light` | GitHub Light — Tema claro oficial de GitHub |
| `solarized-light` | Solarized Light — Tema claro de contraste equilibrado |
| `ayu-light` | Ayu Light — Tema claro limpio con acentos naranja |
| `material-light` | Material Light — Tema claro de Google Material Design |

Consulta `somafm_tui/themes.json` para las definiciones de colores completas. Los temas se recargan desde este archivo cuando cambias de tema con `t` o `y` — no se requiere reinicio.

### Habilitar MPRIS

Para la integración de teclas multimedia en Linux, establece:

```ini
dbus_allowed = true
dbus_send_metadata = true
```

La aplicación aparecerá entonces en los sistemas de control de medios (GNOME, KDE, etc.)

---

## 📁 Estructura de Datos

### Directorios

| Ruta | Propósito |
|------|---------|
| `~/.config/somafm_tui/somafm.cfg` | Archivo de configuración |
| `~/.config/somafm_tui/channel_favorites.json` | Canales favoritos |
| `~/.config/somafm_tui/channel_usage.json` | Historial de escucha de canales (para ordenamiento) |
| `~/.config/somafm_tui/track_favorites.json` | Pistas favoritas |
| `/tmp/.somafmtmp/somafm.log` | Registro de la aplicación (nivel DEBUG) |
| `/tmp/.somafmtmp/cache/channels.json` | Caché de API de canales de SomaFM (TTL 1 hora) |
| `/tmp/.somafmtmp/cache/artworks/` | Arte de canales en caché para MPRIS |

> **Ruta heredada:** `~/.somafm_tui/` — migrada a `~/.config/somafm_tui/` en el primer inicio.

### Formatos de Datos

**Favoritos** (`channel_favorites.json`):
```json
["dronezone", "beatblender", "groovesalad"]
```

**Uso de canales** (`channel_usage.json`) — Marcas de tiempo Unix para ordenamiento basado en uso:
```json
{
  "dronezone": 1709481600,
  "beatblender": 1709395200
}
```

**Favoritos de pistas** (`track_favorites.json`):
```json
[
  {
    "artist": "Artist Name",
    "title": "Track Title",
    "channel_id": "dronezone",
    "channel_name": "Drone Zone",
    "added_at": "2026-05-03 12:34:56"
  }
]
```

---

## 🔧 Solución de Problemas

### Error: "MPV player is not installed"

Asegúrate de que MPV esté instalado en tu sistema:

```bash
# Check installation
mpv --version

# Install (Arch Linux)
sudo pacman -S mpv

# Install (Ubuntu/Debian)
sudo apt-get install mpv

# Install (Fedora)
sudo dnf install mpv
```

### Error: "Failed to fetch channels"

Verifica tu conexión a internet y la disponibilidad de la API de SomaFM:

```bash
# Test API connectivity
curl https://api.somafm.com/channels.json

# Check DNS resolution
ping api.somafm.com

# If using a firewall, ensure outbound HTTPS (port 443) is allowed
```

**Soluciones:**
1. Verifica tu conexión a internet
2. Verifica que la API de SomaFM es accesible: `curl -I https://api.somafm.com/channels.json`
3. Si estás detrás de un proxy, establece las variables de entorno:
   ```bash
   export HTTP_PROXY=http://proxy:port
   export HTTPS_PROXY=https://proxy:port
   ```
4. Borra la caché de canales y reintenta:
   ```bash
   rm -rf /tmp/.somafmtmp/cache/channels.json
   somafm-tui
   ```

### Error: "No channel playing" or playback issues

1. **Check stream URL availability:**
   ```bash
   # Test stream connectivity
   mpv --really-verbose "https://ice1.somafm.com/dronezone-128-mp3"
   ```

2. **Reset configuration:**
   ```bash
   rm ~/.config/somafm_tui/somafm.cfg
   somafm-tui
   ```

3. **Check audio output:**
   - Ensure system volume is not muted
   - Verify audio device is selected correctly in MPV

### Unicode Symbols Display Incorrectly

Listener count and bitrate use ASCII labels (`[L]`, `[B]`). Other UI symbols (play/pause, favorites, volume) use Unicode. If characters render as boxes or question marks, use a Unicode-capable terminal and font:

```bash
export TERM=xterm-256color
```

Add to your shell configuration (`~/.bashrc` or `~/.zshrc`):
```bash
export TERM=xterm-256color
```

### MPRIS Not Working

1. Ensure `dbus_allowed = true` in config
2. Verify `python-dbus-next` is installed:
   ```bash
   pip show dbus-next
   ```
3. Check D-Bus service is running:
   ```bash
   systemctl --user status dbus
   ```
4. Verify app appears in media controllers:
   ```bash
   playerctl --list-all
   ```
5. Restart the application after configuration changes

### Sleep Timer Not Working

1. Maximum sleep timer is 480 minutes (8 hours)
2. Check if timer is active: look for `⏱ MM:SS` in bottom right corner
3. Cancel and re-set timer if needed:
   - Press `s` to open sleep overlay
   - Enter minutes (1-480)
   - Press Enter to confirm

### High CPU Usage

1. Disable MPRIS if not needed:
   ```ini
   dbus_allowed = false
   ```

2. Reduce cache update frequency (if applicable)

3. Check for background processes:
   ```bash
   ps aux | grep somafm
   ```

### Logs and Debugging

The app writes DEBUG-level logs to `/tmp/.somafmtmp/somafm.log` automatically:

```bash
# Real-time log viewing
tail -f /tmp/.somafmtmp/somafm.log

# Last 50 lines
tail -n 50 /tmp/.somafmtmp/somafm.log
```

**Common log messages:**
- `Using cached channels` — Channel cache is working (refreshed hourly; stale cache used if API is unreachable)
- `Timeout fetching` — Network issues, retrying automatically
- `MPRIS service disabled` — D-Bus integration is off (expected if `dbus_allowed = false`)
- `Migrated ... from ~/.somafm_tui` — Legacy config was moved to XDG path

---

## 📊 Capturas de Pantalla

The TUI supports a wide range of themes. Here are a few highlights.

### Temas

| | |
|:---:|:---:|
| **Ayu Dark** | **Solarized Dark** |
| ![Ayu Dark](img/2026-05-08_17.50.28-scrot.png) | ![Solarized Dark](img/2026-05-08_17.50.34-scrot.png) |

| | |
|:---:|:---:|
| **GitHub Dark** | **Monochrome Dark** |
| ![GitHub Dark](img/2026-05-08_17.50.39-scrot.png) | ![Monochrome Dark](img/2026-05-08_17.50.45-scrot.png) |

| | |
|:---:|:---:|
| **Catppuccin** | **Catppuccin (theme change toast)** |
| ![Catppuccin](img/2026-05-08_17.50.54-scrot.png) | ![Catppuccin with notification](img/2026-05-08_17.50.58-scrot.png) |

| | |
|:---:|:---:|
| **Default Dark** | **Solarized Light** |
| ![Default Dark](img/2026-05-08_17.51.10-scrot.png) | ![Solarized Light](img/2026-05-08_17.51.32-scrot.png) |

| |
|:---:|
| **Tokyo Night** |
| ![Tokyo Night](img/2026-05-08_17.51.55-scrot.png) |

### Browsing & Playback (Ayu Dark)

| | |
|:---:|:---:|
| **Ayu Dark** | **Ayu Dark** |
| ![Channels list view](img/2026-05-28_17.59.20-scrot.png) | ![Now playing view](img/2026-05-28_17.59.25-scrot.png) |

---

## 🤝 Contribuir

We welcome contributions! Please read [CONTRIBUTING.md](CONTRIBUTING.md) before submitting pull requests.

### Reporting Bugs

- Check existing issues first
- Include app version (`somafm-tui --version` or from PKGBUILD)
- Attach logs from `/tmp/.somafmtmp/somafm.log`

### Feature Requests

- Describe the desired functionality
- Explain how it improves user experience

---

## 📄 Licencia

Distribuido bajo la **Licencia MIT**. Consulta [LICENSE](LICENSE) para más detalles.

---

## 🙏 Agradecimientos

- **[SomaFM](https://somafm.com/)** — For amazing radio and open API
- **python-mpv** — For excellent MPV Python bindings
- **dbus-next** — For modern D-Bus library for Python

---

## 📬 Contacto

- **GitHub**: [zsh-ncursed/somafm_tui](https://github.com/zsh-ncursed/somafm_tui)
- **AUR**: [somafm_tui](https://aur.archlinux.org/packages/somafm_tui)
- **Email**: zsh.ncursed@gmail.com

---

## 🗺 Hoja de Ruta

- [ ] Listening history export
- [ ] Last.fm integration (scrobbling)
- [ ] Support for other streaming services
- [ ] GUI settings via ncurses dialogs
- [ ] Mute toggle
- [ ] System tray integration

---

*Hecho con ❤️ para los amantes de la radio por internet de calidad*
