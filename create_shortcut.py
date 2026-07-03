"""Create a Windows desktop shortcut for Station Clock with the app icon.

Run once:  python create_shortcut.py

Points the shortcut at the built StationClock.exe if it exists (dist/), and
otherwise at pythonw.exe running main.py. Either way the icon is set to
icon.ico (generated on demand), so the shortcut shows the station-clock icon.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from windows_utils import ensure_app_icon

HERE = Path(__file__).resolve().parent


def _target_and_args() -> tuple[Path, str, Path]:
    """Return (target_exe, arguments, working_dir) for the shortcut."""
    built = HERE / "dist" / "StationClock.exe"
    if built.exists():
        return built, "", built.parent

    # Prefer pythonw.exe so no console window flashes on launch.
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    launcher = pythonw if pythonw.exists() else Path(sys.executable)
    return launcher, f'"{HERE / "main.py"}"', HERE


def main() -> None:
    icon = ensure_app_icon() or (HERE / "icon.ico")
    target, args, workdir = _target_and_args()
    desktop = Path.home() / "Desktop"
    link = desktop / "Station Clock.lnk"

    ps = (
        "$ws = New-Object -ComObject WScript.Shell; "
        f"$s = $ws.CreateShortcut('{link}'); "
        f"$s.TargetPath = '{target}'; "
        f"$s.Arguments = '{args}'; "
        f"$s.WorkingDirectory = '{workdir}'; "
        f"$s.IconLocation = '{icon}'; "
        "$s.Description = 'Station Clock'; "
        "$s.Save()"
    )
    subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
        check=True,
    )
    print(f"Created shortcut: {link}")


if __name__ == "__main__":
    main()
