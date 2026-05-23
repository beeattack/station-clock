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
├── clock_face.py        # ClockFace: pure drawing logic (hands, ticks, numerals)
├── settings.py          # Settings dataclass + load/save JSON config
├── settings_dialog.py   # SettingsDialog: tkinter dialog for user preferences
├── windows_utils.py     # Auto-start registry helpers, tray icon builder
└── .claude/
    └── agents/          # Subagent role definitions for the dev team
```

## Clock Sizes

| Size   | Canvas px |
|--------|-----------|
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
  "always_on_top": false
}
```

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

# Build a standalone EXE (optional, requires pyinstaller)
pyinstaller --onefile --windowed --name StationClock main.py
```
