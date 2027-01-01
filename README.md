<div align="center">
  <h1>🎥 Auto-Fullscreener</h1>
  <p>An OBS Studio script that opens a fullscreen projector on the display you choose: when OBS starts, with a hotkey or with a button.</p>
  <p>One Python file, no extra packages.</p>

  ![Downloads](https://img.shields.io/github/downloads/The-Geek-Freaks/Auto-Fullscreener/total)
  ![Version](https://img.shields.io/badge/Version-2.0.0-blue)
  [![Tests](https://github.com/The-Geek-Freaks/Auto-Fullscreener/actions/workflows/tests.yml/badge.svg)](https://github.com/The-Geek-Freaks/Auto-Fullscreener/actions/workflows/tests.yml)
  ![Python](https://img.shields.io/badge/python-3.9+-green.svg)
  ![OBS](https://img.shields.io/badge/OBS-30.0+-purple.svg)
  ![Windows](https://img.shields.io/badge/Windows-10%2F11-blue)
  ![macOS](https://img.shields.io/badge/macOS-11.0+-silver)
  ![Linux](https://img.shields.io/badge/Linux-Compatible-orange)
  ![License](https://img.shields.io/badge/License-GPLv3-blue.svg)
  [![Discord](https://img.shields.io/discord/397127284114325504?label=Discord&logo=discord)](https://tgf.click/discord)
</div>

<div align="center">
  <img src="Auto Fullscreener.png" alt="OBS Auto Fullscreener Interface" width="800"/>
  <p><i>Screenshot of 1.0; version 2.0 adds more projector types</i></p>
</div>

> **Version 2.0.0 fixes "No module named 'Auto'"** ([#1](https://github.com/The-Geek-Freaks/Auto-Fullscreener/issues/1)). The file of 1.0 was called `Auto.Fullscreener.py`, and OBS cannot load a Python script with a dot in its name. The file is now `auto_fullscreener.py`; see [Upgrading from 1.0](#-upgrading-from-10).

> **AI disclosure** (as required by the [OBS Forum Resource and IP Policy](https://obsproject.com/forum/threads/forum-resource-and-ip-policy.178569/)): this project is built with AI coding assistants operated and directed by the maintainer. Version 2.0.0 is a rewrite, written by Anthropic Claude at the maintainer's request and direction: the script, the tests in `dev/`, the CI and this documentation. It was released on the basis of automated tests alone: the tests described under [Development](#-development) run the script inside a real OBS Studio on Linux and Windows on every push, on GitHub's virtual machines; on macOS only the offline tests run, which include the display detection. Bug reports are welcome on the [issue tracker](https://github.com/The-Geek-Freaks/Auto-Fullscreener/issues).

## 📑 Table of Contents
- [✨ Features](#-features)
- [💻 Installation](#-installation)
- [🛠️ Settings](#️-settings)
- [⌨️ Hotkey](#️-hotkey)
- [⬆️ Upgrading from 1.0](#-upgrading-from-10)
- [🔧 Troubleshooting](#-troubleshooting)
- [🧪 Development](#-development)
- [📄 License](#-license)

## ✨ Features

- **Opens a fullscreen projector for you**: the preview, the program output, a scene, a single source or the multiview.
- **On the display you choose**: displays are listed with resolution and position, numbered like the display list in the OBS menu *Fullscreen Projector*.
- **When OBS starts**: once, after OBS has finished loading, with an adjustable delay for displays that wake up slowly.
- **With a hotkey or a button**, whenever you need it.
- **Test image**: shows the name of the selected display on that display for three seconds, so you know you picked the right one.
- **No extra Python packages**: displays are read through the operating system (1.0 needed `pywin32`).
- **English and German**: the interface follows the language of OBS.

Typical uses: a confidence monitor in a studio, a projector or LED wall at an event, a second screen for the preview, a streaming PC that should come up ready after a reboot.

## 💻 Installation

1. OBS needs a Python installation for Python scripts. If **Tools → Scripts → Python Settings** shows no path yet, install Python 3 (64 bit, [python.org](https://www.python.org/downloads/)) and enter its folder there. On Linux, OBS uses the Python of the system.
2. Download `auto_fullscreener.py` from the [latest release](https://github.com/The-Geek-Freaks/Auto-Fullscreener/releases/latest). Keep the file name: OBS cannot load Python scripts with a dot or a space in the name.
3. Put it anywhere you like, for example into the OBS scripts folder:
   - Windows: `%APPDATA%\obs-studio\scripts`
   - macOS: `~/Library/Application Support/obs-studio/scripts`
   - Linux: `~/.config/obs-studio/scripts`
4. In OBS Studio open **Tools → Scripts**, click **+** and select `auto_fullscreener.py`. The settings appear on the right.

Scripts belong to a scene collection. If you use several scene collections, add the script to each one that should open a projector.

## 🛠️ Settings

| Setting | What it does |
|---|---|
| Open the projector when OBS starts | Opens the projector once after OBS has finished loading. |
| Delay after start (seconds) | Time to wait after OBS has finished loading (0 to 3600). |
| Display | The display for the projector. *Display 1* is the primary display. |
| Show test image on this display (3 s) | Shows the display name fullscreen on the selected display and closes it again. |
| Show | Preview, Program (the output in Studio Mode), a scene, a source or the multiview. |
| Scene / Source | Which scene or source to show (only for those two types). |
| Refresh lists | Reads displays, scenes and sources again, for example after plugging in a display. |
| Open projector now | Opens the projector at once. |

A projector is closed with **Esc** or a right click on it. OBS offers scripts no way to close a projector, so the script can open but not close or toggle one.

If OBS restores projectors on its own (**Settings → General → Projectors → Save projectors on exit**), switch that off or leave *Open the projector when OBS starts* off; otherwise two projectors open.

## ⌨️ Hotkey

Under **Settings → Hotkeys** assign a key to **Auto Fullscreener: open projector**. Each press opens the configured projector.

## ⬆️ Upgrading from 1.0

1. In **Tools → Scripts** remove the old script (`Auto Fullscreener.py` or `Auto.Fullscreener.py`) and add `auto_fullscreener.py`.
2. Set your options again. OBS stores script settings per file, so the settings of the old file are not taken over.
3. Assign the hotkey again under **Settings → Hotkeys**.

What behaves differently:

- **The projector opens only when OBS starts.** Version 1.0 also opened one ten seconds after every change of a setting and after every switch of the scene collection.
- **The hotkey works.** In 1.0 it raised an error on every key press.
- **The test image closes by itself and leaves nothing behind.** Version 1.0 left a scene "OBS Projector Test" in the scene list on every test. You can delete those scenes.
- **No log file** is written into the OBS folder any more; messages go to the script log of OBS.

The full list is in the [changelog](CHANGELOG.md).

## 🔧 Troubleshooting

- **"No module named 'Auto'"**: that is the file of 1.0. Use `auto_fullscreener.py`.
- **The script does not load at all**: check **Tools → Scripts → Python Settings**. OBS needs a 64-bit Python 3 whose version it supports; the script log shows the reason.
- **The display list shows only numbers**: the displays could not be read (for example on a Wayland session without `xrandr`). The numbers still work; they are the same as in the OBS menu *Fullscreen Projector*.
- **Nothing opens**: open **Tools → Scripts → Script Log**. The script writes there what it opened, or why not (no scene selected, display not connected).
- **macOS**: display detection (CoreGraphics) is tested on a GitHub macOS runner with one display. The script running inside OBS on a Mac has not been tried yet; if something is off there, the numbers from the OBS menu still work, and please [open an issue](https://github.com/The-Geek-Freaks/Auto-Fullscreener/issues).
- **Help**: [Discord](https://tgf.click/discord) or the [issue tracker](https://github.com/The-Geek-Freaks/Auto-Fullscreener/issues).

## 🧪 Development

Everything in `dev/` is for development only; users need just `auto_fullscreener.py`.

```bash
# offline tests with a fake obspython module
python dev/tests/test_script.py

# the script inside a real, headless OBS Studio (Docker)
docker build -t obs-rig dev/rig
docker run --rm -e RIG_SCRIPTS=auto_fullscreener.py \
  -e RIG_SCRIPT_SETTINGS='{"auto_fullscreener.py": {"start_with_obs": true, "startup_seconds": 1}}' \
  -v "$PWD":/work obs-rig dev/tests/obs_live_check.py
```

The live check starts OBS with the script set to open a projector and then looks at the windows OBS really opened: after start-up, after the hotkey, for every projector type and for the test image. [GitHub Actions](https://github.com/The-Geek-Freaks/Auto-Fullscreener/actions/workflows/tests.yml) runs it on Linux and, with a portable OBS, on Windows for every push, plus the offline tests on macOS.

## ☕ Donate

Auto-Fullscreener is free and open source. If it saves you time, you can support further development:

- [Ko-fi](https://ko-fi.com/thegeekfreaks)
- [PayPal](https://thegeekfreaks.de/spenden-2/)
- [YouTube channel membership](https://www.youtube.com/channel/UCFWYwf9rNEnL3mmNSNXSL3Q/join)

## 📄 License

This project is licensed under the GNU General Public License v3.0 - see the [LICENSE](LICENSE) file for details.

---

<div align="center">
  <p> TheGeekFreaks &copy; 2025-2026</p>
  <p>
    <a href="https://tgf.click/discord">Discord</a> &bull;
    <a href="https://github.com/The-Geek-Freaks">GitHub</a> &bull;
    <a href="https://www.youtube.com/TheGeekFreaks">YouTube</a>
  </p>
</div>
