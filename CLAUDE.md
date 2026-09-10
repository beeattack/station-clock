# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**Station Clock** — a Windows desktop analog clock application styled after classic railway/train station clocks. Runs as a system tray app with optional auto-start on Windows login.

## Tech Stack

- **Language**: Python 3.10+
- **UI**: `tkinter` (built-in) with `Canvas` for clock rendering
- **System Tray**: `pystray` + `Pillow`
- **Timezones**: `zoneinfo` (stdlib, Python 3.9+) with `tzdata` package for Windows
- **Auto-start**: `winreg` (built-in Windows registry module)
- **Config persistence**: JSON file at `%APPDATA%\StationClock\config.json`

## Install & Run

```bash
pip install pystray Pillow tzdata
python main.py
```

## Project Structure

```
Station_Clock/
├── main.py              # Entry point; bootstraps app and system tray
├── clock_window.py      # ClockWindow: tkinter Toplevel with canvas clock face
├── clock_face.py        # ClockFace: static face drawn once, hands moved per frame
├── settings.py          # Settings dataclass + load/save JSON config
├── settings_dialog.py   # SettingsDialog: tkinter dialog for user preferences
├── windows_utils.py     # Auto-start registry, tray icon + app icon (.ico) builder
├── create_shortcut.py   # Creates a desktop shortcut using icon.ico
├── icon.ico             # Generated multi-resolution app icon (16–256 px)
└── .claude/
    └── agents/          # Subagent role definitions for the dev team
```

## Clock Sizes

| Size   | Canvas px |
|--------|-----------|
| Tiny   | 105×105   |
| Small  | 150×150   |
| Medium | 250×250   |
| Large  | 400×400   |

## Configuration Schema (config.json)

```json
{
  "size": "medium",
  "timezone": "Asia/Bangkok",
  "bg_color": "#FFFFFF",
  "face_color": "#FFFFFF",
  "border_color": "#000000",
  "hour_hand_color": "#000000",
  "minute_hand_color": "#000000",
  "second_hand_color": "#FF0000",
  "tick_color": "#000000",
  "numeral_color": "#000000",
  "auto_start": false,
  "always_on_top": false,
  "alarm_enabled": false,
  "alarm_interval_minutes": 15,
  "alarm_type": "flash",
  "alarm_flash_color": "#FF3B30"
}
```

## Alarm Feature

- Interval alarm fires on wall-clock minute boundaries: every N minutes means
  at minutes divisible by N (e.g. 15 → :00, :15, :30, :45) in the clock's timezone.
- `alarm_type` is one of `"flash"` (clock face flashes `alarm_flash_color` for
  10 seconds at 250 ms per toggle), `"sound"` (Windows `SystemExclamation` via
  `winsound`, async), or `"both"`. Left-clicking the clock dismisses an
  active flash immediately.
- Trigger logic lives in `ClockWindow._check_alarm()` (called from the 100 ms tick);
  a `(hour, minute)` slot guard prevents re-firing within the same minute.
- `ClockFace.set_face_color()` recolors the cached face oval for the flash effect.

## Key Architecture Rules

- `ClockFace` draws only — it takes a `Settings` object and renders; no I/O, no state.
- `ClockWindow` owns the `after()` animation loop (updates every 100 ms).
- `SettingsDialog` is modal; it returns a new `Settings` object on confirm; caller applies it.
- Auto-start writes/deletes `HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Run\StationClock`.
- The system tray icon is built from a PIL image drawn programmatically (no external icon file needed).

## Commands Reference

```bash
# Run the app
python main.py

# Run with a specific config (for testing)
python main.py --config path/to/config.json

# (Re)generate the app icon (icon.ico) from code
python windows_utils.py

# Create a desktop shortcut that uses the app icon
python create_shortcut.py

# Build a standalone EXE (icon embedded via the spec)
pyinstaller StationClock.spec
# or, ad hoc:
pyinstaller --onefile --windowed --name StationClock --icon icon.ico main.py
```

## Rendering & Icon Notes

- `ClockFace.render_static()` draws the face/ticks/numerals once and creates the
  three hands; `ClockFace.update_hands()` only repositions hands via
  `canvas.coords()` each 100 ms tick (no per-frame delete/recreate).
- The app icon is generated programmatically in `windows_utils.render_clock_icon()`
  (supersampled + LANCZOS downscale for anti-aliasing). `generate_ico()` writes the
  multi-size `icon.ico`; `ensure_app_icon()` creates it on first run if missing.
