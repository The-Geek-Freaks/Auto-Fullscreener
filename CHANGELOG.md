# Changelog

All notable changes to Auto-Fullscreener are documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

## [2.0.0] - 2026-12-31

The script was rewritten and renamed to `auto_fullscreener.py`. OBS stores script settings per file, so the options have to be set once more after the update.

### Fixed
- **"No module named 'Auto'"** ([#1](https://github.com/The-Geek-Freaks/Auto-Fullscreener/issues/1)): the release file was called `Auto.Fullscreener.py`, and OBS cannot load a Python script with a dot in its name. Thanks to @istvanmate for the report and @aidancomi for the workaround.
- **The hotkey never worked**: its function took no arguments, OBS calls it with one, so every key press raised an error.
- **A projector opened ten seconds after every change of a setting** (and after every switch of the scene collection) while *start with OBS* was on. It now opens once, after OBS has finished loading.
- **The test button left a scene "OBS Projector Test" behind** on every use, used a text source that only exists on Windows under another name, and its projector stayed open. The test image is now a temporary source that is removed after three seconds, which also closes its projector.
- **The script wrote a log file into the working folder of OBS** and failed to register the hotkey when that folder was not writable (the usual case under *Program Files*). Messages now go to the script log of OBS.
- **The display list needed the package `pywin32`**; without it, seven "Unknown Display" entries were shown. Displays are now read through the operating system on Windows (user32), Linux (xrandr) and macOS (CoreGraphics), and listed in the order OBS numbers them.
- A projector is no longer requested for a display that is not connected.

### Added
- Projector types **Program**, **Source** and **Multiview** next to Preview and Scene.
- **Open projector now** button and **Refresh lists** button (displays, scenes, sources).
- The start delay can be set from 0 seconds.
- German interface; the language follows OBS.
- Tests in `dev/`: offline tests with a fake `obspython` module, and a live check that runs the script inside a real OBS Studio and looks at the projector windows OBS opened. GitHub Actions runs them on Linux and Windows for every push.

### Known limits
- OBS offers scripts no way to close a projector, so the hotkey opens one but cannot toggle it.
- On macOS only the display detection is tested (on a GitHub macOS runner with one display); the script running inside OBS on a Mac has not been tried yet.

## [1.0] - 2025-01-22

- Preview or scene projector on a selected monitor, optional start with OBS, hotkey, test button.
