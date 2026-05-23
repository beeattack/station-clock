"""Pure drawing logic for the railway-station analog clock face.

ClockFace is stateless: each call to draw() clears the canvas and renders
every element from scratch based on the supplied Settings and datetime.
"""

from __future__ import annotations

import math
import tkinter as tk
from datetime import datetime

from settings import Settings


class ClockFace:
    def draw(self, canvas: tk.Canvas, settings: Settings, now: datetime) -> None:
        canvas.delete("all")

        size = int(canvas["width"])
        cx = cy = size / 2
        R = size / 2

        canvas.configure(bg=settings.bg_color)

        face_inset = R * 0.95
        border_w = max(2, R * 0.03)
        canvas.create_oval(
            cx - face_inset, cy - face_inset,
            cx + face_inset, cy + face_inset,
            fill=settings.face_color,
            outline=settings.border_color,
            width=border_w,
        )

        self._draw_ticks(canvas, cx, cy, R, settings)
        self._draw_numerals(canvas, cx, cy, R, settings)
        self._draw_hands(canvas, cx, cy, R, settings, now)
        self._draw_center_cap(canvas, cx, cy, R, settings)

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

            x1 = cx + cos_t * inner
            y1 = cy + sin_t * inner
            x2 = cx + cos_t * outer
            y2 = cy + sin_t * outer
            canvas.create_line(
                x1, y1, x2, y2,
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
            x = cx + math.cos(theta) * radius
            y = cy + math.sin(theta) * radius
            canvas.create_text(
                x, y,
                text=str(h),
                fill=settings.numeral_color,
                font=font,
            )

    def _draw_hands(self, canvas, cx, cy, R, settings, now):
        seconds = now.second + now.microsecond / 1_000_000
        minutes = now.minute + seconds / 60
        hours = (now.hour % 12) + minutes / 60

        hr_angle = math.radians(hours * 30 - 90)
        min_angle = math.radians(minutes * 6 - 90)
        sec_angle = math.radians(seconds * 6 - 90)

        hr_len = R * 0.50
        min_len = R * 0.75
        sec_len = R * 0.85
        sec_tail = R * 0.18

        hr_w = max(4, R * 0.05)
        min_w = max(3, R * 0.035)
        sec_w = max(1, R * 0.012)

        canvas.create_line(
            cx, cy,
            cx + math.cos(hr_angle) * hr_len,
            cy + math.sin(hr_angle) * hr_len,
            fill=settings.hour_hand_color,
            width=hr_w,
            capstyle="round",
        )

        canvas.create_line(
            cx, cy,
            cx + math.cos(min_angle) * min_len,
            cy + math.sin(min_angle) * min_len,
            fill=settings.minute_hand_color,
            width=min_w,
            capstyle="round",
        )

        tail_x = cx - math.cos(sec_angle) * sec_tail
        tail_y = cy - math.sin(sec_angle) * sec_tail
        tip_x = cx + math.cos(sec_angle) * sec_len
        tip_y = cy + math.sin(sec_angle) * sec_len
        canvas.create_line(
            tail_x, tail_y, tip_x, tip_y,
            fill=settings.second_hand_color,
            width=sec_w,
            capstyle="round",
        )

        dot_r = R * 0.035
        canvas.create_oval(
            tip_x - dot_r, tip_y - dot_r,
            tip_x + dot_r, tip_y + dot_r,
            fill=settings.second_hand_color,
            outline=settings.second_hand_color,
        )

    def _draw_center_cap(self, canvas, cx, cy, R, settings):
        cap_r = R * 0.04
        canvas.create_oval(
            cx - cap_r, cy - cap_r,
            cx + cap_r, cy + cap_r,
            fill=settings.hour_hand_color,
            outline=settings.hour_hand_color,
        )
