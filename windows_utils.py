"""Windows platform integration helpers.

- Auto-start via the HKCU Run registry key.
- Programmatic tray icon image construction.
"""

from __future__ import annotations

import math
import os
import sys
import winreg
from pathlib import Path

from PIL import Image, ImageDraw


REG_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_NAME = "StationClock"


def _get_executable_command() -> str:
    """Return the command line string to launch Station Clock at login.

    When running from a packaged .exe, just quote sys.executable.
    When running under a normal Python interpreter, append the absolute
    path to main.py (located next to this module).
    """
    exe = sys.executable
    exe_name = os.path.basename(exe).lower()
    is_packaged = exe_name.endswith(".exe") and exe_name not in ("python.exe", "pythonw.exe")

    if is_packaged:
        return f'"{exe}"'

    main_py = Path(__file__).resolve().parent / "main.py"
    return f'"{exe}" "{main_py}"'


def enable_autostart() -> None:
    """Register Station Clock to launch on Windows login (current user)."""
    command = _get_executable_command()
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_KEY, 0, winreg.KEY_SET_VALUE) as key:
        winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, command)


def disable_autostart() -> None:
    """Remove the Station Clock auto-start entry if present."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_KEY, 0, winreg.KEY_SET_VALUE) as key:
            try:
                winreg.DeleteValue(key, APP_NAME)
            except FileNotFoundError:
                pass
    except FileNotFoundError:
        pass


def is_autostart_enabled() -> bool:
    """Return True if the StationClock value exists under HKCU\\...\\Run."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_KEY, 0, winreg.KEY_READ) as key:
            winreg.QueryValueEx(key, APP_NAME)
        return True
    except FileNotFoundError:
        return False
    except OSError:
        return False


def build_tray_image() -> Image.Image:
    """Construct a 64x64 RGBA tray icon resembling a classic station clock."""
    size = 64
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    margin = 4
    face_bbox = (margin, margin, size - margin, size - margin)
    draw.ellipse(face_bbox, fill=(255, 255, 255, 255), outline=(0, 0, 0, 255), width=2)

    center = (size / 2, size / 2)
    radius = (size / 2) - margin

    for hour in range(12):
        angle = math.radians(hour * 30 - 90)
        outer_x = center[0] + radius * math.cos(angle)
        outer_y = center[1] + radius * math.sin(angle)
        inner_r = radius - 6
        inner_x = center[0] + inner_r * math.cos(angle)
        inner_y = center[1] + inner_r * math.sin(angle)
        draw.line((inner_x, inner_y, outer_x, outer_y), fill=(0, 0, 0, 255), width=2)

    hour_angle = math.radians(10 * 30 - 90)
    hour_len = radius * 0.5
    hx = center[0] + hour_len * math.cos(hour_angle)
    hy = center[1] + hour_len * math.sin(hour_angle)
    draw.line((center[0], center[1], hx, hy), fill=(0, 0, 0, 255), width=3)

    min_angle = math.radians(2 * 30 - 90)
    min_len = radius * 0.75
    mx = center[0] + min_len * math.cos(min_angle)
    my = center[1] + min_len * math.sin(min_angle)
    draw.line((center[0], center[1], mx, my), fill=(0, 0, 0, 255), width=2)

    draw.ellipse(
        (center[0] - 2, center[1] - 2, center[0] + 2, center[1] + 2),
        fill=(0, 0, 0, 255),
    )

    return image
