"""Station Clock entry point.

Bootstraps the tkinter root, builds the analog clock window, and runs
the pystray system tray icon that controls visibility, settings, and
auto-start.
"""

from __future__ import annotations

import argparse
import tkinter as tk
from pathlib import Path

import pystray
from pystray import Menu, MenuItem

from settings import CONFIG_PATH, Settings, load, save
from clock_window import ClockWindow
from settings_dialog import SettingsDialog
from windows_utils import (
    build_tray_image,
    disable_autostart,
    enable_autostart,
    ensure_app_icon,
    is_autostart_enabled,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Station Clock")
    parser.add_argument(
        "--config",
        type=Path,
        default=CONFIG_PATH,
        help="Path to an alternate config.json file.",
    )
    args = parser.parse_args()

    settings = load(args.config)

    if settings.auto_start and not is_autostart_enabled():
        enable_autostart()
    elif (not settings.auto_start) and is_autostart_enabled():
        disable_autostart()

    root = tk.Tk()
    root.withdraw()

    # Apply the app icon to every window tkinter creates (settings dialog,
    # colour pickers). The main clock is borderless so it has no titlebar icon.
    icon_path = ensure_app_icon()
    if icon_path is not None:
        try:
            root.iconbitmap(default=str(icon_path))
        except tk.TclError:
            pass

    state = {"settings": settings, "visible": True, "icon": None}

    def _persist() -> None:
        save(state["settings"], args.config)

    def _open() -> None:
        def _apply(new_settings: Settings) -> None:
            new_settings.auto_start = state["settings"].auto_start
            clock.apply_settings(new_settings)
            state["settings"] = new_settings
            _persist()

        SettingsDialog(clock, state["settings"], on_apply=_apply)

    def _save_from_clock(updated: Settings) -> None:
        state["settings"] = updated
        _persist()
        if state["icon"]:
            state["icon"].update_menu()

    clock = ClockWindow(
        root,
        settings,
        on_settings=_open,
        on_close=lambda: on_exit(),
        on_save=_save_from_clock,
    )

    def on_toggle_visibility(icon, item) -> None:
        def _toggle() -> None:
            if state["visible"]:
                clock.withdraw()
                state["visible"] = False
            else:
                clock.deiconify()
                state["visible"] = True

        root.after(0, _toggle)

    def on_settings(icon, item) -> None:
        root.after(0, _open)

    def on_move_to_screen(icon, item) -> None:
        def _move() -> None:
            if not state["visible"]:
                clock.deiconify()
                state["visible"] = True
            clock.move_to_current_screen()

        root.after(0, _move)

    def on_toggle_autostart(icon, item) -> None:
        new_value = not state["settings"].auto_start
        if new_value:
            enable_autostart()
        else:
            disable_autostart()
        state["settings"].auto_start = new_value
        _persist()
        icon.update_menu()

    def on_exit(icon=None, item=None) -> None:
        if state["icon"] is not None:
            state["icon"].stop()
        root.after(0, root.destroy)

    menu = Menu(
        MenuItem("Show / Hide", on_toggle_visibility, default=True),
        MenuItem("Move to Current Screen", on_move_to_screen),
        MenuItem("Settings...", on_settings),
        Menu.SEPARATOR,
        MenuItem(
            "Auto-start",
            on_toggle_autostart,
            checked=lambda item: state["settings"].auto_start,
        ),
        Menu.SEPARATOR,
        MenuItem("Exit", on_exit),
    )

    icon = pystray.Icon(
        name="StationClock",
        icon=build_tray_image(),
        title="Station Clock",
        menu=menu,
    )
    state["icon"] = icon

    root.protocol("WM_DELETE_WINDOW", on_exit)

    icon.run_detached()
    root.mainloop()


if __name__ == "__main__":
    main()
