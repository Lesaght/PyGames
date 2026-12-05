"""Editorial dot-style theme: typography, colour maths, stippled canvas art."""

import math
import tkinter as tk
from tkinter import font as tkfont

from constants import (
    ACCENT,
    ACCENT_2,
    BG,
    BORDER,
    TEXT,
    TEXT_MUTED,
)

_PREFERRED_FAMILIES = (
    "Helvetica Neue",
    "Helvetica",
    "Arial",
    "DejaVu Sans",
    "Segoe UI",
    "Noto Sans",
)

_family_cache = None


def family():
    global _family_cache
    if _family_cache is None:
        try:
            available = set(tkfont.families())
        except tk.TclError:
            available = set()
        _family_cache = next(
            (name for name in _PREFERRED_FAMILIES if name in available),
            "Helvetica",
        )
    return _family_cache


def font(size, weight="normal"):
    return (family(), size, weight)


def hex_to_rgb(color):
    color = color.lstrip("#")
    if len(color) == 3:
        color = "".join(ch * 2 for ch in color)
    return tuple(int(color[index:index + 2], 16) for index in (0, 2, 4))


def rgb_to_hex(rgb):
    return "#%02X%02X%02X" % tuple(max(0, min(255, int(round(value)))) for value in rgb)


def mix(first, second, amount):
    amount = max(0.0, min(1.0, amount))
    left = hex_to_rgb(first)
    right = hex_to_rgb(second)
    return rgb_to_hex(
        left[index] + (right[index] - left[index]) * amount for index in range(3)
    )


def lighten(color, amount):
    return mix(color, "#FFFFFF", amount)


def darken(color, amount):
    return mix(color, "#000000", amount)


def parent_bg(widget):
    for option in ("bg", "background"):
        try:
            return widget.cget(option)
        except tk.TclError:
            continue
    return BG


# ------------------------------------------------------------------ primitives

def dot(canvas, x, y, radius, color, tags=None):
    return canvas.create_oval(
        x - radius, y - radius, x + radius, y + radius,
        fill=color, outline="", width=0, tags=tags or (),
    )


def dotted_line(canvas, x1, y1, x2, y2, color, spacing=7, radius=2.2,
                progress=1.0, tags=None):
    length = math.hypot(x2 - x1, y2 - y1)
    if length < 1:
        return []
    count = max(2, int(length / spacing) + 1)
    items = []
    limit = max(0, min(count, int(count * progress)))
    for index in range(limit):
        t = index / (count - 1)
        dot(canvas, x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
            radius, color, tags=tags)
    return items


def dotted_ring(canvas, cx, cy, radius, color, spacing=7, dot_radius=2.2,
                progress=1.0, phase=-math.pi / 2, tags=None):
    circumference = 2 * math.pi * radius
    count = max(8, int(circumference / spacing))
    limit = max(1, int(count * progress))
    items = []
    for index in range(limit):
        angle = phase + 2 * math.pi * index / count
        dot(canvas, cx + radius * math.cos(angle),
            cy + radius * math.sin(angle), dot_radius, color, tags=tags)
    return items


def halftone_sphere(canvas, cx, cy, radius, color, spacing=8,
                    max_dot=3.4, phase=0, tags=None, bg=None):
    """Dots whose size follows a sphere-like light falloff."""
    bg = bg or BG
    items = []
    steps = int(radius / spacing)
    for row in range(-steps, steps + 1):
        y = row * spacing
        offset = (phase + row) % 2 * spacing * 0.5
        for col in range(-steps, steps + 1):
            x = col * spacing + offset
            distance = math.hypot(x, y) / radius
            if distance > 1:
                continue
            shade = 1 - distance ** 2
            if shade < 0.08:
                continue
            r = max_dot * shade
            tint = mix(bg, color, 0.45 + 0.55 * shade)
            items.append(dot(canvas, cx + x, cy + y, r, tint, tags=tags))
    return items


def dotted_frame(canvas, x1, y1, x2, y2, radius, color, spacing=8,
                 dot_radius=1.6, tags=None):
    items = []
    items += dotted_line(canvas, x1 + radius, y1, x2 - radius, y1,
                         color, spacing, dot_radius, tags=tags)
    items += dotted_line(canvas, x1 + radius, y2, x2 - radius, y2,
                         color, spacing, dot_radius, tags=tags)
    items += dotted_line(canvas, x1, y1 + radius, x1, y2 - radius,
                         color, spacing, dot_radius, tags=tags)
    items += dotted_line(canvas, x2, y1 + radius, x2, y2 - radius,
                         color, spacing, dot_radius, tags=tags)
    return items


def hline(canvas, x1, y, x2, color, width=1, tags=None):
    return canvas.create_line(x1, y, x2, y, fill=color, width=width, tags=tags or ())


def outlined_card(canvas, x1, y1, x2, y2, color=BORDER, width=1,
                  tags=None, accent=None):
    items = [
        canvas.create_rectangle(
            x1, y1, x2, y2, outline=color, width=width, tags=tags or ()
        )
    ]
    if accent:
        items.append(hline(canvas, x1, y1, x1 + 54, accent, 3, tags))
    return items


# ------------------------------------------------------------------ widgets

class PillButton(tk.Canvas):
    """Flat editorial button: red when primary/active, thin white outline otherwise."""

    def __init__(
        self, master, text, command=None, *, width=None, height=50,
        padding=24, fill=BG, hover=None, active_fill=ACCENT,
        text_color=TEXT, active_text_color="#FFFFFF", font_size=12,
        bold=True, outline=BORDER, radius=8, bg=None, primary=False,
    ):
        self._text_font = tkfont.Font(
            family=family(), size=font_size,
            weight="bold" if bold else "normal",
        )
        self._auto_width = width is None
        width = width or self._text_font.measure(text) + padding * 2

        super().__init__(
            master, width=width, height=height,
            bg=bg or parent_bg(master),
            highlightthickness=0, bd=0, cursor="hand2", takefocus=0,
        )

        self._box_w = width
        self._box_h = height
        self._radius = radius
        self._text = text
        self._command = command
        self._primary = primary
        self._fill = ACCENT if primary else fill
        self._hover_fill = hover or (lighten(ACCENT, 0.10) if primary else "#161616")
        self._active_fill = active_fill
        self._text_color = "#FFFFFF" if primary else text_color
        self._active_text_color = active_text_color
        self._outline = ACCENT if primary else outline
        self._active = False
        self._hovered = False
        self._pressed = False

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)
        self._render()

    def set_active(self, active):
        if bool(active) != self._active:
            self._active = bool(active)
            self._render()

    def set_text(self, text):
        self._text = text
        if self._auto_width:
            self._box_w = self._text_font.measure(text) + 44
            self.configure(width=self._box_w)
        self._render()

    def _render(self):
        self.delete("all")
        active = self._active
        fill = self._active_fill if active else (
            self._hover_fill if self._hovered else self._fill
        )
        color = self._active_text_color if active else self._text_color
        outline = lighten(self._active_fill, 0.1) if active else self._outline
        if self._pressed:
            fill = darken(fill, 0.16)

        self.create_rectangle(
            2, 2, self._box_w - 2, self._box_h - 2,
            outline=outline, width=2 if (active or self._primary) else 1,
            fill=fill,
        )
        self.create_text(
            self._box_w / 2, self._box_h / 2 - 1,
            text=self._text, fill=color, font=self._text_font,
        )

    def _on_enter(self, _event=None):
        self._hovered = True
        self._render()

    def _on_leave(self, _event=None):
        self._hovered = False
        self._pressed = False
        self._render()

    def _on_press(self, _event=None):
        self._pressed = True
        self._render()

    def _on_release(self, event=None):
        pressed = self._pressed
        self._pressed = False
        self._render()
        if not pressed:
            return
        if event is not None and not (
            0 <= event.x <= self._box_w and 0 <= event.y <= self._box_h
        ):
            return
        if self._command is not None:
            self._command()


class Segmented(tk.Canvas):
    """Two labels with a sliding red underline."""

    def __init__(self, master, labels, command, width=436, height=54, bg=None):
        super().__init__(
            master, width=width, height=height,
            bg=bg or parent_bg(master),
            highlightthickness=0, bd=0, cursor="hand2", takefocus=0,
        )
        self._box_w = width
        self._box_h = height
        self._labels = labels
        self._command = command
        self._index = 0
        self._jobs = []

        hline(self, 1, height - 2, width - 1, BORDER, 1)
        self._underline = self.create_rectangle(
            4, height - 5, width / 2 - 4, height - 1,
            fill=ACCENT, outline="", width=0, tags="underline",
        )
        self._label_items = []
        for index, label in enumerate(labels):
            self._label_items.append(self.create_text(
                width * (0.25 + 0.5 * index), height / 2 - 2,
                text=label, font=font(12, "bold"),
                fill=TEXT if index == 0 else TEXT_MUTED,
                tags="label",
            ))
        self.bind("<Button-1>", self._on_click)
        self.set_index(0, animate=False)

    def set_index(self, index, animate=True):
        self._index = 0 if index == 0 else 1
        for job in self._jobs:
            try:
                self.after_cancel(job)
            except tk.TclError:
                pass
        self._jobs.clear()

        left_start = self.coords(self._underline)[0]
        target = 4 if self._index == 0 else self._box_w / 2 + 2
        if not animate:
            self._place_underline(target)
            return
        for step in range(1, 11):
            ratio = 1 - (1 - step / 10) ** 3
            left = left_start + (target - left_start) * ratio
            self._jobs.append(
                self.after(step * 14, lambda left=left: self._place_underline(left))
            )

    def _place_underline(self, left):
        self.coords(
            self._underline,
            left, self._box_h - 5,
            left + self._box_w / 2 - 8, self._box_h - 1,
        )
        for index, item in enumerate(self._label_items):
            self.itemconfigure(
                item, fill=TEXT if index == self._index else TEXT_MUTED
            )

    def _on_click(self, event):
        index = 0 if event.x < self._box_w / 2 else 1
        if index != self._index:
            self.set_index(index)
            if self._command is not None:
                self._command(index)


class ScoreBoard(tk.Canvas):
    """Three bordered score cells with tiny captions."""

    def __init__(self, master, width=436, height=86, gap=10, bg=None, labels=None):
        super().__init__(
            master, width=width, height=height,
            bg=bg or parent_bg(master),
            highlightthickness=0, bd=0,
        )
        self._box_w = width
        self._box_h = height
        self._gap = gap
        self._label_ids = []
        self._value_ids = []
        self._colors = (TEXT, TEXT_MUTED, ACCENT)
        self._build(labels or ("ПОБЕДЫ X", "НИЧЬИХ", "ПОБЕДЫ O"))
        self.set_values(0, 0, 0)

    def _build(self, labels):
        self.delete("all")
        self._label_ids.clear()
        self._value_ids.clear()
        card_width = (self._box_w - 2 * self._gap) / 3
        for index, (label, color) in enumerate(zip(labels, self._colors)):
            left = index * (card_width + self._gap)
            right = left + card_width
            outlined_card(self, left + 1, 1, right - 1, self._box_h - 6,
                          color=BORDER, accent=color if index != 1 else None)
            self._label_ids.append(self.create_text(
                (left + right) / 2, self._box_h * 0.28,
                text=label, fill=TEXT_MUTED, font=font(8, "bold"),
            ))
            self._value_ids.append(self.create_text(
                (left + right) / 2, self._box_h * 0.66,
                text="0", fill=color, font=font(26, "bold"),
            ))

    def set_labels(self, labels):
        for item, label in zip(self._label_ids, labels):
            self.itemconfigure(item, text=label)

    def set_values(self, left, draws, right):
        for item, value in zip(self._value_ids, (left, draws, right)):
            self.itemconfigure(item, text=str(value))

    def flash(self, index):
        item = self._value_ids[index]
        color = self._colors[index]
        for step in range(5):
            size = 26 + (2 - abs(step - 2)) * 2
            self.itemconfigure(item, font=font(size, "bold"), fill=color)
            self.after(45, lambda: self.itemconfigure(
                item, font=font(26, "bold"), fill=color
            ))


class Confetti:
    """Red/white stipple burst."""

    def __init__(self, canvas, palette=(TEXT, TEXT, ACCENT, ACCENT, ACCENT_2)):
        self.canvas = canvas
        self.palette = palette
        self.particles = []
        self._job = None

    def burst(self, x, y, count=54):
        import random

        self.stop()
        for _ in range(count):
            angle = random.uniform(math.pi, 2 * math.pi)
            speed = random.uniform(1.4, 5.0)
            self.particles.append({
                "x": x, "y": y,
                "dx": math.cos(angle) * speed,
                "dy": math.sin(angle) * speed,
                "life": random.randint(24, 44),
                "size": random.choice((1.6, 2.0, 2.6)),
                "color": random.choice(self.palette),
                "spin": random.uniform(-0.18, 0.18),
            })
        self._tick()

    def _tick(self):
        self.canvas.delete("confetti")
        for p in self.particles:
            p["x"] += p["dx"]
            p["y"] += p["dy"]
            p["dy"] += 0.13
            p["dx"] += p["spin"]
            p["life"] -= 1
            if p["life"] > 0:
                dot(self.canvas, p["x"], p["y"], p["size"],
                    p["color"], tags="confetti")
        self.particles = [p for p in self.particles if p["life"] > 0]
        if self.particles:
            self._job = self.canvas.after(28, self._tick)
        else:
            self.canvas.delete("confetti")
            self._job = None

    def stop(self):
        if self._job is not None:
            try:
                self.canvas.after_cancel(self._job)
            except tk.TclError:
                pass
            self._job = None
        self.particles.clear()
        self.canvas.delete("confetti")
