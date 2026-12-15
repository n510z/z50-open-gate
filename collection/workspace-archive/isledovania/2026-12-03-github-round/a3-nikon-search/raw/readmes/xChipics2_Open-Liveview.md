<div align="center">

# 📐 Open Liveview

🌐 **English** · Español (`README.es.md`)

**Magic Lantern-style tools for your camera over USB: Canon, Nikon, Sony, Fujifilm, Panasonic and more. No firmware hacks.**

Composition guides, focus peaking, zebras, false color, hybrid zoom, full exposure control,
intervalometer, HDR bracketing, focus stacking and an SD card browser, all over USB.

![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)
![Windows](https://img.shields.io/badge/Windows-10%2F11-0078D6?logo=windows&logoColor=white)
![macOS](https://img.shields.io/badge/macOS-supported-000000?logo=apple&logoColor=white)
![Linux](https://img.shields.io/badge/Linux-supported-FCC624?logo=linux&logoColor=black)
![gphoto2](https://img.shields.io/badge/libgphoto2-PTP%2FUSB-6E4C9E)
![License](https://img.shields.io/badge/license-MIT-green)

`docs/captura.png` alt="Open Liveview: live view with the golden spiral, exposure bar and Camera tab" width="900">

</div>

---

## 💸 Why?

Using your camera tethered to a computer (live view, remote control, webcam) usually means paid apps or subscriptions.
**Open Liveview is free and open source.** It is built on [libgphoto2](http://www.gphoto.org/) and runs on Windows, macOS and Linux.

> [!NOTE]
> The interface is in **English and Spanish**. Switch with the **EN / ES** button in the top bar (it follows your system language by default).

## ✨ Features

| | Feature | Details |
|---|---|---|
| 🌀 | **Composition guides** | Golden ratio, golden spiral (4 orientations), rule of thirds, diagonals, triangles, center. They stay visible while zoomed. |
| 🎯 | **Focus and exposure assists** | Focus peaking, zebras, false color, `.cube` LUTs, histogram, waveform and vectorscope (WebGL2, at 30 fps). |
| 🔍 | **Hybrid zoom 1–20×** | Digital up to 5×. From 5× it switches to the sensor's own zoom (1200×800) for critical focus. |
| 👆 | **Tap to focus** | Click the image to move the camera's AF point there and focus (Canon). |
| 🎛️ | **Exposure bar** | ISO, aperture, shutter, white balance and exposure compensation, with Halide-style wheels (mouse wheel or keyboard). It shows which settings the camera picks and which you set. |
| 📸 | **Remote shooting and review** | Save to the PC, the card or both. Instant review with histogram and 100 % zoom, ETTR hint, and presets. |
| ⏱️ | **Intervalometer → timelapse** | Builds the `.mp4` when finished, with deflicker. |
| ◐ | **HDR bracketing** | 3, 5 or 7 shots (exposure compensation, or shutter speed in M) with automatic merging. |
| ◎ | **Focus stacking** | Drives the focus motor between shots and merges the sharpest parts (macro). |
| 📥 | **Auto-import** | Photos taken with the camera's own shutter button are downloaded to the PC. |
| 💾 | **SD card browser** | Thumbnails, download to the PC, delete (with confirmation). Shortcut `T`. |
| 🎥 | **Virtual webcam** | Live view, clean or with guides, in Zoom, Meet, OBS… through *OBS Virtual Camera*. |

<details>
<summary><b>📷 More screenshots</b></summary>
<br>
`docs/peaking.png` alt="Focus peaking" width="900">
</details>

> [!NOTE]
> Works with **any camera that [libgphoto2](http://www.gphoto.org/proj/libgphoto2/support.php) supports with live view**
> (Canon, Nikon, Sony, Fujifilm, Panasonic, OM System/Olympus, Pentax…). The app detects what your camera can do
> over USB and hides the controls it doesn't support. Developed and tested on a **Canon EOS M50 Mark II**.

### 📷 Camera support

| Feature | Canon EOS / R / M | Nikon | Sony, Fujifilm, Panasonic, others |
|---|:-:|:-:|:-:|
| Live view, guides, peaking, zebras, false color, scopes, LUTs | ✅ | ✅ | ✅ |
| Remote shooting, review, intervalometer, HDR bracketing | ✅ | ✅ | ✅ ¹ |
| ISO / aperture / shutter / white balance / exp. comp. | ✅ | ✅ | ✅ ¹ |
| SD card browser · auto-import · virtual webcam | ✅ | ✅ | ✅ ¹ |
| Remote autofocus | ✅ | ✅ | depends on model |
| Tap to focus (moves the AF point) | ✅ | — | — |
| Sensor zoom 5× / 10× for critical focus | ✅ | — | — |
| Focus stacking (motorized focus) | ✅ | ✅ | — |

¹ Depends on what each model exposes over USB (the app shows only the settings your camera reports).
Got another camera working? Open an issue with its name and what works, so this table can grow.

---

## 🧭 How it works

```
          ┌──────────── your computer ────────────┐
 Camera ─USB─▶ camera/gphoto_server.py ──▶ app/guia_aurea_app.py ──▶ window (HTML + WebGL2)
 (PTP)        (libgphoto2)        (local server 127.0.0.1)    └──▶ virtual webcam (optional)
```

- **macOS / Linux:** `camera/gphoto_server.py` runs directly with `python-gphoto2`.
- **Windows:** libgphoto2 isn't available on Windows, so the server runs inside **WSL (Ubuntu)** and the camera is
  passed through with **usbipd-win**. The app does this for you: it connects, retries and reconnects on its own.

---

## 🚀 Installation

You need **Python 3.12+** ([python.org](https://www.python.org/downloads/), tick *“Add python.exe to PATH”* on Windows)
and the camera on **USB**, turned on, in **P**, **Av**, **Tv** or **M**.

```bash
git clone https://github.com/xChipics2/Open-Liveview.git
```
(or **Code → Download ZIP** and unzip it somewhere permanent)

### 🪟 Windows 10 / 11

Double-click **`install.bat`** and accept the administrator prompt. It sets up everything:

| | What it does |
|---|---|
| 🐍 | Installs the Python packages (`requirements.txt`) |
| 🐧 | Installs **WSL + Ubuntu** and **gphoto2** inside it (libgphoto2 doesn't exist for Windows) |
| 🔌 | Installs **usbipd-win** and shares the camera with WSL |
| 📹 | Registers the virtual webcam **“Open Liveview”** (Zoom, Meet, Discord and OBS list it by that name) |
| 🖥️ | Creates an **Open Liveview** shortcut on the desktop |

> [!NOTE]
> If WSL wasn't installed yet, Windows may ask you to restart: open *Ubuntu* once to create your user and run `install.bat` again.
> Plug in and turn on the camera before installing so it can be shared with WSL (any brand; or later run `install.bat` again).

Open it from the desktop shortcut or **`Open Liveview.bat`**.

### 🍎 macOS · 🐧 Linux

```bash
cd Open-Liveview && ./install.sh
./open_liveview.sh
```

`install.sh` installs **libgphoto2** (Homebrew on macOS; `apt`, `dnf` or `pacman` on Linux), a Python environment in `.venv`
and, on Linux, the virtual webcam **“Open Liveview”** with `v4l2loopback`. On macOS the virtual webcam uses
[OBS Studio](https://obsproject.com) (*OBS Virtual Camera*).

> [!TIP]
> If the system grabs the camera first (macOS *Photos* / *Image Capture*, or the Linux desktop mounting it as a drive),
> the app releases it when connecting. If it still isn't detected, close those apps or unmount the camera.

### 🔄 Update

Close the app and run **`update.bat`** (Windows) or **`./update.sh`** (macOS / Linux). It downloads the latest version
(with `git pull` if you cloned the repository) and updates the Python packages. Your photos and settings are kept.

### ✅ Try it without a camera

```bash
python open_liveview.py --simulada
```
Opens the full app with a **simulated camera** (a test scene with two focus planes).

## ⌨️ Shortcuts

| Key | Action | Key | Action |
|---|---|---|---|
| `Space` | Take photo | `K` | Autofocus |
| `E` | Focus peaking | `Z` | Zebras |
| `X` | False color | `M` | Scopes |
| `H` | Show/hide guides | `T` | SD card |
| `F` | Fullscreen | `?` | All shortcuts |
| `1`–`9` | Pick a guide | `L` | Zoom 1× → 5× → 10× |
| `V` | Virtual webcam | `Tab` | Hide side panel |

---

## 💡 Tips

- **Mode dial:** P/Av/Tv/M **can't be changed over USB**. Turn the dial on the camera and the app picks it up instantly.
- **Movie mode:** over USB the camera hides the lens and disables AF. Use the photo modes.
- **Photos** are saved to `Pictures/GuiaAurea`. By default they go **only to the PC**; change this in *Cámara → Guardar fotos en*.
- **Auto power off** is disabled while the app is open and restored when you close it.
- **Live view** tops out at 30 fps, which is the camera's own USB limit.

## 🛠️ Development

```bash
python tools/verificar.py          # ruff + JS syntax + tests (simulated camera), one-line summary
python tools/verificar.py --rapido # skip the UI tests (Playwright)
```

Tests need `pip install pytest ruff playwright`. The UI tests use Microsoft Edge (`channel="msedge"`).

```
Open-Liveview/
├── open_liveview.py        ← starts the app
├── install.bat / install.sh, update.bat / update.sh, Open Liveview.bat / open_liveview.sh
├── app/                    ← runs on your computer
│   ├── guia_aurea_app.py   local HTTP server, window, reconnection, virtual webcam
│   ├── camara.py           client for the camera server (stdin/stdout protocol)
│   ├── secuencias.py, apilado.py   intervalometer, timelapse, HDR bracketing, focus stacking
│   ├── rutas_extra.py, webcam_windows.py   SD card browser, “Open Liveview” webcam
│   └── guias_cv.py         guides drawn on the virtual webcam
├── camera/                 ← talks to the camera (inside WSL on Windows)
│   ├── gphoto_server.py    libgphoto2: live view, AF, zoom, shooting, settings, SD card
│   ├── ajustes_camara.py, eventos_camara.py, tarjeta_sd.py
│   └── camara_simulada.py  same protocol, no camera needed
├── web/                    ← user interface (HTML, CSS, dependency-free JS; assists in WebGL2; i18n.js = EN/ES)
├── vendor/unitycapture/    ← virtual webcam driver for Windows (MIT)
├── scripts/                ← install_windows.ps1, update_windows.ps1
├── tests/  tools/  docs/
```

## 🗺️ Roadmap

- Live Composite, bulb timer, onion-skin compare, named sessions and star ratings.
- Video and streaming: record from the app, rack focus, cinema framing lines.
- Remote AF, tap to focus and focus stacking for more brands (Sony, Fujifilm, Panasonic): testers welcome.

---

<div align="center">

Made with ☕ and an M50 Mark II · MIT (`LICENSE`) license · Not affiliated with any camera maker

</div>
