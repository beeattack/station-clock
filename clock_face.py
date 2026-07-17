"""Drawing logic for the railway-station analog clock face.

Performance model: the static elements (face, ticks, numerals) are drawn
once by ``render_static`` and never touched again while running. Every
animation frame only calls ``update_hands``, which repositions the three
hands and the second-hand disc with ``canvas.coords`` — a handful of cheap
moves instead of deleting and recreating ~75 canvas items 10x/second.

Call ``render_static`` whenever the size or any colour changes (i.e. on
settings apply); call ``update_hands`` on every tick.
"""

from __future__ import annotations

import math
import tkinter as tk
from datetime import datetime

from settings import Settings


class ClockFace:
    def __init__(self) -> None:
        # Cached geometry (cx, cy, R) and lengths, plus canvas item ids for
        # the moving parts. Populated by render_static().
        self._geom: tuple[float, float, float] | None = None
        self._lengths: dict[str, float] = {}
        self._face_id: int | None = None
        self._hour_id: int | None = None
        self._min_id: int | None = None
        self._sec_id: int | None = None
        self._dot_id: int | None = None

    def render_static(self, canvas: tk.Canvas, settings: Settings, now: datetime) -> None:
        """Clear the canvas and draw everything once, caching hand item ids."""
        canvas.delete("all")
        self._face_id = None
        self._hour_id = self._min_id = self._sec_id = self._dot_id = None

        size = int(canvas["width"])
        cx = cy = size / 2
        R = size / 2
        self._geom = (cx, cy, R)
        self._lengths = {
            "hour": R * 0.50,
            "minute": R * 0.75,
            "second": R * 0.85,
            "second_tail": R * 0.18,
            "dot": R * 0.035,
        }

        canvas.configure(bg=settings.bg_color)

        face_inset = R * 0.95
        border_w = max(2, R * 0.03)
        self._face_id = canvas.create_oval(
            cx - face_inset, cy - face_inset,
            cx + face_inset, cy + face_inset,
            fill=settings.face_color,
            outline=settings.border_color,
            width=border_w,
        )

        self._draw_ticks(canvas, cx, cy, R, settings)
        self._draw_numerals(canvas, cx, cy, R, settings)
        self._create_hands(canvas, cx, cy, R, settings)
        self._draw_center_cap(canvas, cx, cy, R, settings)

        self.update_hands(canvas, settings, now)

    def update_hands(self, canvas: tk.Canvas, settings: Settings, now: datetime) -> None:
        """Reposition the hands for the given time. Cheap; called every tick."""
        if self._geom is None or self._hour_id is None:
            self.render_static(canvas, settings, now)
            return

        cx, cy, R = self._geom
        seconds = now.second + now.microsecond / 1_000_000
        minutes = now.minute + seconds / 60
        hours = (now.hour % 12) + minutes / 60

        hr_angle = math.radians(hours * 30 - 90)
        min_angle = math.radians(minutes * 6 - 90)
        sec_angle = math.radians(seconds * 6 - 90)

        canvas.coords(
            self._hour_id,
            cx, cy,
            cx + math.cos(hr_angle) * self._lengths["hour"],
            cy + math.sin(hr_angle) * self._lengths["hour"],
        )
        canvas.coords(
            self._min_id,
            cx, cy,
            cx + math.cos(min_angle) * self._lengths["minute"],
            cy + math.sin(min_angle) * self._lengths["minute"],
        )

        sec_len = self._lengths["second"]
        sec_tail = self._lengths["second_tail"]
        tip_x = cx + math.cos(sec_angle) * sec_len
        tip_y = cy + math.sin(sec_angle) * sec_len
        canvas.coords(
            self._sec_id,
            cx - math.cos(sec_angle) * sec_tail,
            cy - math.sin(sec_angle) * sec_tail,
            tip_x, tip_y,
        )

        dot_r = self._lengths["dot"]
        canvas.coords(
            self._dot_id,
            tip_x - dot_r, tip_y - dot_r,
            tip_x + dot_r, tip_y + dot_r,
        )

    def set_face_color(self, canvas: tk.Canvas, color: str) -> None:
        """Recolor the clock face dial (used by the alarm flash effect)."""
        if self._face_id is not None:
            canvas.itemconfigure(self._face_id, fill=color)

    def _draw_ticks(self, canvas, cx, cy, R, settings):
        outer = R * 0.92
        hour_inner = R * 0.82
        min_inner = R * 0.88
        hour_w = max(3, R * 0.04)
        min_w = max(1, R * 0.015)

        for i in range(60):
            theta = math.radians(i * 6 - 90)
            cos_t = math.cos(theta)
            sin_t = math.sin(theta)
            is_hour = (i % 5 == 0)
            inner = hour_inner if is_hour else min_inner
            width = hour_w if is_hour else min_w

            canvas.create_line(
                cx + cos_t * inner, cy + sin_t * inner,
                cx + cos_t * outer, cy + sin_t * outer,
                fill=settings.tick_color,
                width=width,
                capstyle="round",
            )

    def _draw_numerals(self, canvas, cx, cy, R, settings):
        radius = R * 0.72
        font_size = max(8, int(R * 0.1495))
        font = ("Helvetica", font_size, "bold")

        for h in range(1, 13):
            theta = math.radians(h * 30 - 90)
            canvas.create_text(
                cx + math.cos(theta) * radius,
                cy + math.sin(theta) * radius,
                text=str(h),
                fill=settings.numeral_color,
                font=font,
            )

    def _create_hands(self, canvas, cx, cy, R, settings):
        """Create the hand items once at the centre; positioned by update_hands."""
        hr_w = max(4, R * 0.05)
        min_w = max(3, R * 0.035)
        sec_w = max(1, R * 0.012)

        self._hour_id = canvas.create_line(
            cx, cy, cx, cy,
            fill=settings.hour_hand_color, width=hr_w, capstyle="round",
        )
        self._min_id = canvas.create_line(
            cx, cy, cx, cy,
            fill=settings.minute_hand_color, width=min_w, capstyle="round",
        )
        self._sec_id = canvas.create_line(
            cx, cy, cx, cy,
            fill=settings.second_hand_color, width=sec_w, capstyle="round",
        )
        self._dot_id = canvas.create_oval(
            cx, cy, cx, cy,
            fill=settings.second_hand_color, outline=settings.second_hand_color,
        )

    def _draw_center_cap(self, canvas, cx, cy, R, settings):
        cap_r = R * 0.04
        canvas.create_oval(
            cx - cap_r, cy - cap_r,
            cx + cap_r, cy + cap_r,
            fill=settings.hour_hand_color,
            outline=settings.hour_hand_color,
        )
