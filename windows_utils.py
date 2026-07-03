"""Windows platform integration helpers.

- Auto-start via the HKCU Run registry key.
- Programmatic tray icon image construction.
- Multi-monitor lookup for repositioning the clock.
"""

from __future__ import annotations

import ctypes
import math
import os
import sys
import winreg
from ctypes import wintypes
from pathlib import Path

from PIL import Image, ImageDraw


REG_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_NAME = "StationClock"


class _MONITORINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("rcMonitor", wintypes.RECT),
        ("rcWork", wintypes.RECT),
        ("dwFlags", wintypes.DWORD),
    ]


def get_cursor_monitor_workarea() -> tuple[int, int, int, int] | None:
    """Return (left, top, right, bottom) work area of the monitor under the cursor.

    The work area excludes the taskbar. Returns None if the query fails.
    """
    try:
        user32 = ctypes.windll.user32
        pt = wintypes.POINT()
        if not user32.GetCursorPos(ctypes.byref(pt)):
            return None
        MONITOR_DEFAULTTONEAREST = 2
        user32.MonitorFromPoint.restype = wintypes.HANDLE
        hmon = user32.MonitorFromPoint(pt, MONITOR_DEFAULTTONEAREST)

        info = _MONITORINFO()
        info.cbSize = ctypes.sizeof(_MONITORINFO)
        if not user32.GetMonitorInfoW(hmon, ctypes.byref(info)):
            return None
        r = info.rcWork
        return (r.left, r.top, r.right, r.bottom)
    except (OSError, AttributeError):
        return None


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


_BLACK = (20, 20, 20, 255)
_WHITE = (255, 255, 255, 255)
_RED = (214, 40, 40, 255)

# Classic "ten past ten" display — balanced and instantly reads as a clock.
_HOUR = 10 + 9 / 60        # 10:09, hour hand nudged off the 10
_MINUTE = 8                # ~08 minutes
_SECOND = 38               # red hand lower-left

_ICO_SIZES = (16, 24, 32, 48, 64, 128, 256)


def render_clock_icon(px: int, supersample: int = 4) -> Image.Image:
    """Render an anti-aliased station-clock icon as an RGBA image of px*px.

    PIL's drawing primitives are not anti-aliased, so we draw at ``supersample``
    times the target resolution and downscale with LANCZOS for smooth edges.
    """
    s = px * supersample
    image = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    c = s / 2
    margin = s * 0.06
    R = c - margin

    # Outer ring + white face.
    ring_w = max(2, s * 0.05)
    draw.ellipse((c - R, c - R, c + R, c + R), fill=_WHITE, outline=_BLACK, width=int(ring_w))

    # Minute ticks (thin) and hour markers (thick bars).
    for i in range(60):
        theta = math.radians(i * 6 - 90)
        cos_t, sin_t = math.cos(theta), math.sin(theta)
        is_hour = (i % 5 == 0)
        outer = R * 0.90
        inner = R * (0.78 if is_hour else 0.84)
        width = max(1, int(s * (0.022 if is_hour else 0.009)))
        draw.line(
            (c + cos_t * inner, c + sin_t * inner, c + cos_t * outer, c + sin_t * outer),
            fill=_BLACK, width=width,
        )

    def hand(value_units, length_frac, width_frac, color, tail_frac=0.0):
        angle = math.radians(value_units * 30 - 90)
        cos_a, sin_a = math.cos(angle), math.sin(angle)
        x1 = c - cos_a * R * tail_frac
        y1 = c - sin_a * R * tail_frac
        x2 = c + cos_a * R * length_frac
        y2 = c + sin_a * R * length_frac
        draw.line((x1, y1, x2, y2), fill=color, width=max(2, int(s * width_frac)))
        return x2, y2

    hand(_HOUR, 0.52, 0.045, _BLACK)
    hand(_MINUTE / 5, 0.78, 0.032, _BLACK)
    tip_x, tip_y = hand(_SECOND / 5, 0.82, 0.014, _RED, tail_frac=0.20)

    # Red second-hand disc (Swiss railway "lollipop") and centre cap.
    disc = R * 0.06
    draw.ellipse((tip_x - disc, tip_y - disc, tip_x + disc, tip_y + disc), fill=_RED)
    cap = R * 0.05
    draw.ellipse((c - cap, c - cap, c + cap, c + cap), fill=_BLACK)

    return image.resize((px, px), Image.LANCZOS)


def build_tray_image() -> Image.Image:
    """Construct a 64x64 RGBA tray icon resembling a classic station clock."""
    return render_clock_icon(64)


def app_icon_path() -> Path:
    """Path to the multi-resolution .ico.

    When frozen by PyInstaller the icon is extracted to the bundle dir
    (``sys._MEIPASS``); otherwise it lives next to this module.
    """
    base = getattr(sys, "_MEIPASS", None)
    if base:
        return Path(base) / "icon.ico"
    return Path(__file__).resolve().parent / "icon.ico"


def generate_ico(path: Path | None = None) -> Path:
    """Write a multi-resolution Windows .ico for desktop/shortcut/window use."""
    path = path or app_icon_path()
    base = render_clock_icon(256)
    base.save(path, format="ICO", sizes=[(n, n) for n in _ICO_SIZES])
    return path


def ensure_app_icon() -> Path | None:
    """Return the .ico path, generating it on first run. None if it can't."""
    path = app_icon_path()
    if path.exists():
        return path
    try:
        return generate_ico(path)
    except OSError:
        return None


if __name__ == "__main__":
    out = generate_ico()
    print(f"Wrote {out}")
