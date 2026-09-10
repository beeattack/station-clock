"""Borderless tkinter Toplevel window hosting the analog clock canvas.

ClockWindow owns the 100 ms animation loop. ClockFace is purely
responsible for drawing — this class drives time, sizing, drag, and
always-on-top behavior from the Settings object.
"""

from __future__ import annotations

import tkinter as tk
from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

try:
    import winsound
except ImportError:  # non-Windows platforms
    winsound = None

from clock_face import ClockFace
from settings import Settings
from windows_utils import get_cursor_monitor_workarea


SIZE_MAP = {"tiny": 105, "small": 150, "medium": 250, "large": 400}

FLASH_STEP_MS = 250
FLASH_DURATION_MS = 10_000
# Even so the sequence starts on the flash color and ends restored.
FLASH_TOGGLES = FLASH_DURATION_MS // FLASH_STEP_MS  # 40 toggles = 20 cycles


class ClockWindow(tk.Toplevel):
    def __init__(
        self,
        master: tk.Misc | None,
        settings: Settings,
        *,
        on_settings=None,
        on_close=None,
        on_save=None,
    ) -> None:
        super().__init__(master)
        self.overrideredirect(True)

        self.settings: Settings = settings
        self.face = ClockFace()
        self._tz = None
        self._tick_id: str | None = None
        self._drag_off_x = 0
        self._drag_off_y = 0
        self._on_settings = on_settings
        self._on_close = on_close
        self._on_save = on_save
        self._alarm_last_slot: tuple[int, int] | None = None
        self._flash_id: str | None = None
        self._flash_remaining = 0
        self._topmost_var = tk.BooleanVar(value=settings.always_on_top)

        self.canvas = tk.Canvas(self, highlightthickness=0, bd=0)
        self.canvas.pack()

        for widget in (self, self.canvas):
            widget.bind("<ButtonPress-1>", self._on_press)
            widget.bind("<B1-Motion>", self._on_drag)
            widget.bind("<Button-3>", self._show_context_menu)

        self.apply_settings(settings)

    def apply_settings(self, settings: Settings) -> None:
        self.settings = settings
        self._cancel_flash()

        if self._tick_id is not None:
            try:
                self.after_cancel(self._tick_id)
            except (ValueError, tk.TclError):
                pass
            self._tick_id = None

        px = SIZE_MAP.get(settings.size, SIZE_MAP["medium"])
        self.canvas.config(width=px, height=px, bg=settings.bg_color)
        self.configure(bg=settings.bg_color)

        self.wm_attributes("-topmost", bool(settings.always_on_top))
        self.wm_attributes("-transparentcolor", settings.bg_color)
        self.wm_attributes("-alpha", max(0.1, min(1.0, settings.opacity)))
        self._topmost_var.set(settings.always_on_top)

        try:
            self._tz = ZoneInfo(settings.timezone)
        except (ZoneInfoNotFoundError, ValueError, OSError):
            self._tz = None

        # Redraw the static face (size/colours may have changed), then start
        # the lightweight per-frame loop that only moves the hands.
        self.face.render_static(self.canvas, self.settings, self._now())

        self._tick_id = self.after(100, self._tick)

    def _tick(self) -> None:
        now = self._now()
        self.face.update_hands(self.canvas, self.settings, now)
        self._check_alarm(now)
        self._tick_id = self.after(100, self._tick)

    def _check_alarm(self, now: datetime) -> None:
        """Fire the alarm once whenever the wall-clock minute hits a multiple
        of the configured interval (e.g. every 15 min -> :00, :15, :30, :45)."""
        if not self.settings.alarm_enabled:
            return
        interval = max(1, int(self.settings.alarm_interval_minutes))
        if now.minute % interval != 0:
            return
        slot = (now.hour, now.minute)
        if slot == self._alarm_last_slot:
            return
        self._alarm_last_slot = slot
        self._fire_alarm()

    def _fire_alarm(self) -> None:
        if self.settings.alarm_type in ("sound", "both"):
            self._play_alarm_sound()
        if self.settings.alarm_type in ("flash", "both"):
            self._start_flash()

    def _play_alarm_sound(self) -> None:
        if winsound is None:
            self.bell()
            return
        try:
            winsound.PlaySound(
                "SystemExclamation", winsound.SND_ALIAS | winsound.SND_ASYNC
            )
        except RuntimeError:
            pass

    def _start_flash(self) -> None:
        self._cancel_flash()
        self._flash_remaining = FLASH_TOGGLES
        self._flash_step()

    def _flash_step(self) -> None:
        self._flash_id = None
        if self._flash_remaining <= 0:
            self.face.set_face_color(self.canvas, self.settings.face_color)
            return
        # Even counts show the flash color, odd counts restore the face,
        # so the sequence always ends back on the normal face color.
        color = (
            self.settings.alarm_flash_color
            if self._flash_remaining % 2 == 0
            else self.settings.face_color
        )
        self.face.set_face_color(self.canvas, color)
        self._flash_remaining -= 1
        self._flash_id = self.after(FLASH_STEP_MS, self._flash_step)

    def _cancel_flash(self) -> None:
        if self._flash_id is not None:
            try:
                self.after_cancel(self._flash_id)
            except (ValueError, tk.TclError):
                pass
            self._flash_id = None
        self._flash_remaining = 0
        self.face.set_face_color(self.canvas, self.settings.face_color)

    def _now(self) -> datetime:
        return datetime.now(self._tz) if self._tz is not None else datetime.now()

    def _on_press(self, event: tk.Event) -> None:
        self._cancel_flash()  # clicking the clock dismisses an active alarm flash
        self._drag_off_x = event.x_root - self.winfo_x()
        self._drag_off_y = event.y_root - self.winfo_y()

    def _on_drag(self, event: tk.Event) -> None:
        new_x = event.x_root - self._drag_off_x
        new_y = event.y_root - self._drag_off_y
        self.geometry(f"+{new_x}+{new_y}")

    def _show_context_menu(self, event: tk.Event) -> None:
        # A queued right-click can still arrive after the app has been torn
        # down (tray "Exit"); there is no interpreter left to build a menu in.
        try:
            if not self.winfo_exists():
                return
            menu = tk.Menu(self, tearoff=0)
        except tk.TclError:
            return

        if self._on_settings:
            # Defer via after(0) so tk_popup's nested event loop fully exits
            # before the settings dialog opens its own wait_window loop.
            menu.add_command(
                label="Settings...",
                command=lambda: self.after(0, self._on_settings),
            )
        menu.add_command(
            label="Move to Current Screen",
            command=lambda: self.after(0, self.move_to_current_screen),
        )
        menu.add_separator()
        self._topmost_var.set(self.settings.always_on_top)
        menu.add_checkbutton(
            label="Always on Top",
            variable=self._topmost_var,
            command=self._toggle_topmost,
        )
        menu.add_separator()
        if self._on_close:
            menu.add_command(
                label="Close",
                command=lambda: self.after(0, self._on_close),
            )
        try:
            menu.tk_popup(event.x_root, event.y_root)
        except tk.TclError:
            return
        finally:
            try:
                menu.grab_release()
            except tk.TclError:
                pass

    def move_to_current_screen(self) -> None:
        """Center the clock on the monitor currently under the mouse cursor.

        Useful on multi-monitor setups when the clock ends up on a screen that
        is off, disconnected, or simply not the one you're looking at.
        """
        area = get_cursor_monitor_workarea()
        if area is None:
            return
        left, top, right, bottom = area

        px = SIZE_MAP.get(self.settings.size, SIZE_MAP["medium"])
        x = left + ((right - left) - px) // 2
        y = top + ((bottom - top) - px) // 2
        self.geometry(f"+{x}+{y}")
        self.lift()

    def _toggle_topmost(self) -> None:
        val = self._topmost_var.get()
        self.settings.always_on_top = val
        self.wm_attributes("-topmost", val)
        if self._on_save:
            self._on_save(self.settings)

    def destroy(self) -> None:
        if self._flash_id is not None:
            try:
                self.after_cancel(self._flash_id)
            except (ValueError, tk.TclError):
                pass
            self._flash_id = None
        if self._tick_id is not None:
            try:
                self.after_cancel(self._tick_id)
            except (ValueError, tk.TclError):
                pass
            self._tick_id = None
        super().destroy()
