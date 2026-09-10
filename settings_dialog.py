"""Modal settings dialog for Station Clock.

Builds a tk.Toplevel with sections for size, timezone, colors, and behavior.
Calls on_apply(Settings) on OK, or on_cancel() on Cancel/close.
"""

from __future__ import annotations

import tkinter as tk
import zoneinfo
from tkinter import colorchooser, ttk
from typing import Callable

from settings import Settings


_COLOR_FIELDS: list[tuple[str, str]] = [
    ("bg_color", "Background"),
    ("face_color", "Clock face"),
    ("border_color", "Border"),
    ("hour_hand_color", "Hour hand"),
    ("minute_hand_color", "Minute hand"),
    ("second_hand_color", "Second hand"),
    ("tick_color", "Ticks"),
    ("numeral_color", "Numerals"),
]

_SIZE_OPTIONS: list[tuple[str, str]] = [
    ("tiny", "Tiny"),
    ("small", "Small"),
    ("medium", "Medium"),
    ("large", "Large"),
]

_ALARM_INTERVALS: list[int] = [1, 5, 10, 15, 30, 60]

_ALARM_TYPES: list[tuple[str, str]] = [
    ("flash", "Flash clock face"),
    ("sound", "Sound"),
    ("both", "Flash + Sound"),
]


def _contrasting_fg(hex_color: str) -> str:
    """Return black or white for readable text on the given hex background."""
    try:
        value = hex_color.lstrip("#")
        r, g, b = int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)
    except (ValueError, IndexError):
        return "#000000"
    luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
    return "#000000" if luminance > 0.5 else "#FFFFFF"


class SettingsDialog:
    def __init__(
        self,
        parent: tk.Widget,
        current: Settings,
        *,
        on_apply: Callable[[Settings], None] | None = None,
    ) -> None:
        self._on_apply = on_apply

        self.top = tk.Toplevel(parent)
        self.top.title("Station Clock Settings")
        self.top.resizable(False, False)
        self.top.wm_attributes("-topmost", True)

        self._size_var = tk.StringVar(value=current.size)
        self._timezone_var = tk.StringVar(value=current.timezone)
        self._color_vars: dict[str, tk.StringVar] = {
            name: tk.StringVar(value=getattr(current, name)) for name, _ in _COLOR_FIELDS
        }
        self._color_buttons: dict[str, tk.Button] = {}
        self._opacity_var = tk.DoubleVar(value=current.opacity)
        self._auto_start_var = tk.BooleanVar(value=current.auto_start)
        self._always_on_top_var = tk.BooleanVar(value=current.always_on_top)
        self._alarm_enabled_var = tk.BooleanVar(value=current.alarm_enabled)
        self._alarm_interval_var = tk.StringVar(value=str(current.alarm_interval_minutes))
        alarm_type_labels = dict(_ALARM_TYPES)
        self._alarm_type_var = tk.StringVar(
            value=alarm_type_labels.get(current.alarm_type, alarm_type_labels["flash"])
        )
        self._color_vars["alarm_flash_color"] = tk.StringVar(value=current.alarm_flash_color)

        self._build_ui()

        self.top.protocol("WM_DELETE_WINDOW", self._on_cancel)
        self.top.update_idletasks()
        self.top.lift()
        self.top.focus_force()

    def _build_ui(self) -> None:
        container = ttk.Frame(self.top, padding=10)
        container.grid(row=0, column=0, sticky="nsew")

        self._build_size_section(container).grid(row=0, column=0, sticky="ew", pady=(0, 8))
        self._build_timezone_section(container).grid(row=1, column=0, sticky="ew", pady=(0, 8))
        self._build_colors_section(container).grid(row=2, column=0, sticky="ew", pady=(0, 8))
        self._build_alarm_section(container).grid(row=3, column=0, sticky="ew", pady=(0, 8))
        self._build_behavior_section(container).grid(row=4, column=0, sticky="ew", pady=(0, 8))
        self._build_buttons(container).grid(row=5, column=0, sticky="e", pady=(4, 0))

    def _build_size_section(self, parent: tk.Widget) -> ttk.LabelFrame:
        frame = ttk.LabelFrame(parent, text="Clock Size", padding=8)
        for i, (value, label) in enumerate(_SIZE_OPTIONS):
            ttk.Radiobutton(
                frame, text=label, value=value, variable=self._size_var
            ).grid(row=0, column=i, padx=(0, 12), sticky="w")
        return frame

    def _build_timezone_section(self, parent: tk.Widget) -> ttk.LabelFrame:
        frame = ttk.LabelFrame(parent, text="Time Zone", padding=8)
        zones = sorted(zoneinfo.available_timezones())
        combo = ttk.Combobox(
            frame,
            textvariable=self._timezone_var,
            values=zones,
            width=40,
        )
        combo.grid(row=0, column=0, sticky="ew")
        frame.columnconfigure(0, weight=1)
        return frame

    def _build_colors_section(self, parent: tk.Widget) -> ttk.LabelFrame:
        frame = ttk.LabelFrame(parent, text="Colors", padding=8)
        for row, (field_name, label) in enumerate(_COLOR_FIELDS):
            ttk.Label(frame, text=label).grid(row=row, column=0, sticky="w", padx=(0, 8), pady=2)
            current_hex = self._color_vars[field_name].get()
            btn = tk.Button(
                frame,
                text=current_hex,
                bg=current_hex,
                fg=_contrasting_fg(current_hex),
                width=12,
                relief="raised",
                command=lambda fn=field_name: self._pick_color(fn),
            )
            btn.grid(row=row, column=1, sticky="w", pady=2)
            self._color_buttons[field_name] = btn
        return frame

    def _build_alarm_section(self, parent: tk.Widget) -> ttk.LabelFrame:
        frame = ttk.LabelFrame(parent, text="Alarm", padding=8)
        ttk.Checkbutton(
            frame, text="Enable interval alarm", variable=self._alarm_enabled_var
        ).grid(row=0, column=0, columnspan=4, sticky="w", pady=2)

        ttk.Label(frame, text="Every").grid(row=1, column=0, sticky="w", pady=2)
        ttk.Combobox(
            frame,
            textvariable=self._alarm_interval_var,
            values=[str(m) for m in _ALARM_INTERVALS],
            width=5,
        ).grid(row=1, column=1, sticky="w", padx=(6, 4), pady=2)
        ttk.Label(frame, text="minutes").grid(row=1, column=2, sticky="w", pady=2)

        ttk.Label(frame, text="Alert:").grid(row=2, column=0, sticky="w", pady=2)
        ttk.Combobox(
            frame,
            textvariable=self._alarm_type_var,
            values=[label for _, label in _ALARM_TYPES],
            state="readonly",
            width=16,
        ).grid(row=2, column=1, columnspan=2, sticky="w", padx=(6, 0), pady=2)

        ttk.Label(frame, text="Flash color:").grid(row=3, column=0, sticky="w", pady=2)
        flash_hex = self._color_vars["alarm_flash_color"].get()
        btn = tk.Button(
            frame,
            text=flash_hex,
            bg=flash_hex,
            fg=_contrasting_fg(flash_hex),
            width=12,
            relief="raised",
            command=lambda: self._pick_color("alarm_flash_color"),
        )
        btn.grid(row=3, column=1, columnspan=2, sticky="w", padx=(6, 0), pady=2)
        self._color_buttons["alarm_flash_color"] = btn
        return frame

    def _build_behavior_section(self, parent: tk.Widget) -> ttk.LabelFrame:
        frame = ttk.LabelFrame(parent, text="Behavior", padding=8)
        ttk.Checkbutton(
            frame, text="Auto-start on Windows login", variable=self._auto_start_var
        ).grid(row=0, column=0, columnspan=3, sticky="w", pady=2)
        ttk.Checkbutton(
            frame, text="Always on top", variable=self._always_on_top_var
        ).grid(row=1, column=0, columnspan=3, sticky="w", pady=2)

        ttk.Label(frame, text="Opacity:").grid(row=2, column=0, sticky="w", pady=(6, 2))
        self._opacity_label = ttk.Label(frame, text=f"{int(self._opacity_var.get() * 100)}%", width=5)
        self._opacity_label.grid(row=2, column=2, sticky="w", padx=(4, 0))
        ttk.Scale(
            frame,
            from_=0.1,
            to=1.0,
            orient="horizontal",
            variable=self._opacity_var,
            command=lambda v: self._opacity_label.config(text=f"{int(float(v) * 100)}%"),
        ).grid(row=2, column=1, sticky="ew", padx=(8, 0))
        frame.columnconfigure(1, weight=1)
        return frame

    def _build_buttons(self, parent: tk.Widget) -> ttk.Frame:
        frame = ttk.Frame(parent)
        ttk.Button(frame, text="Cancel", command=self._on_cancel).grid(row=0, column=0, padx=(0, 6))
        ttk.Button(frame, text="OK", command=self._on_ok).grid(row=0, column=1)
        return frame

    def _pick_color(self, field_name: str) -> None:
        current_value = self._color_vars[field_name].get()
        _rgb, hex_value = colorchooser.askcolor(color=current_value, parent=self.top)
        if hex_value is None:
            return
        normalized = hex_value.upper()
        self._color_vars[field_name].set(normalized)
        btn = self._color_buttons[field_name]
        btn.configure(text=normalized, bg=normalized, fg=_contrasting_fg(normalized))

    def _on_ok(self) -> None:
        try:
            interval = max(1, int(self._alarm_interval_var.get()))
        except ValueError:
            interval = 15
        label_to_type = {label: value for value, label in _ALARM_TYPES}
        alarm_type = label_to_type.get(self._alarm_type_var.get(), "flash")

        new_settings = Settings(
            size=self._size_var.get(),
            timezone=self._timezone_var.get(),
            bg_color=self._color_vars["bg_color"].get(),
            face_color=self._color_vars["face_color"].get(),
            border_color=self._color_vars["border_color"].get(),
            hour_hand_color=self._color_vars["hour_hand_color"].get(),
            minute_hand_color=self._color_vars["minute_hand_color"].get(),
            second_hand_color=self._color_vars["second_hand_color"].get(),
            tick_color=self._color_vars["tick_color"].get(),
            numeral_color=self._color_vars["numeral_color"].get(),
            opacity=round(self._opacity_var.get(), 2),
            auto_start=self._auto_start_var.get(),
            always_on_top=self._always_on_top_var.get(),
            alarm_enabled=self._alarm_enabled_var.get(),
            alarm_interval_minutes=interval,
            alarm_type=alarm_type,
            alarm_flash_color=self._color_vars["alarm_flash_color"].get(),
        )
        self.top.destroy()
        if self._on_apply:
            self._on_apply(new_settings)

    def _on_cancel(self) -> None:
        self.top.destroy()
