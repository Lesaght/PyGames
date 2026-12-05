"""A single board cell: dot-style X/O, hover, win highlight and key number."""

import tkinter as tk

from constants import ACCENT, BORDER, CELL, CELL_HOVER, O_COLOR, X_COLOR
from styles import dotted_frame, dotted_line, dotted_ring, font, hline, mix

MARK_COLOR = {"X": X_COLOR, "O": O_COLOR}


class GameCell(tk.Canvas):
    def __init__(self, master, position, command=None, size=104, number=None):
        super().__init__(
            master, width=size, height=size,
            bg=master.cget("bg"),
            highlightthickness=0, bd=0, cursor="hand2", takefocus=0,
        )
        self.position = position
        self.number = number
        self._size = size
        self._symbol = ""
        self._command = command
        self._hovered = False
        self._winning = False
        self._jobs = []
        self._progress = 1.0
        self._number_font = font(9, "bold")

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_click)
        self._render()

    @property
    def symbol(self):
        return self._symbol

    def set_symbol(self, symbol):
        self._cancel_jobs()
        self._symbol = symbol
        self._progress = 1.0
        self._render()

    def set_winning(self, winning):
        self._winning = bool(winning)
        self._render()

    def animate_symbol(self, symbol):
        self._cancel_jobs()
        self._symbol = symbol
        for step in range(10):
            self._jobs.append(
                self.after(step * 22, lambda p=step / 9: self._render(p))
            )

    def _cancel_jobs(self):
        for job in self._jobs:
            try:
                self.after_cancel(job)
            except tk.TclError:
                pass
        self._jobs.clear()

    def _render(self, progress=None):
        self.delete("all")
        progress = self._progress if progress is None else progress
        size = self._size
        color = MARK_COLOR.get(self._symbol, X_COLOR)

        self.create_rectangle(
            1, 1, size - 1, size - 1,
            fill=CELL_HOVER if self._hovered and not self._symbol else CELL,
            outline="", width=0,
        )

        # corner ticks
        for x, y, dx, dy in ((1, 1, 1, 1), (size - 1, 1, -1, 1),
                             (1, size - 1, 1, -1), (size - 1, size - 1, -1, -1)):
            hline(self, x, y, x + 8 * dx, BORDER if not self._winning else ACCENT, 1)
            self.create_line(x, y, x, y + 8 * dy,
                             fill=BORDER if not self._winning else ACCENT, width=1)

        if self._winning:
            dotted_frame(self, 6, 6, size - 6, size - 6, 8,
                         ACCENT, spacing=7, dot_radius=1.7)
        elif self._hovered and not self._symbol:
            dotted_frame(self, 6, 6, size - 6, size - 6, 8,
                         ACCENT, spacing=8, dot_radius=1.4)

        # number hint for keyboard input — only in empty cells
        if not self._symbol and self.number is not None:
            self.create_text(
                size - 14, size - 13, text=str(self.number),
                font=self._number_font,
                fill="#5E5E5E" if not self._hovered else ACCENT,
                anchor="se",
            )

        if not self._symbol:
            return

        half = size * 0.29
        progress = max(0.06, progress)
        dot_color = color if self._winning else mix(CELL, color, 0.45 + 0.55 * progress)

        if self._symbol == "X":
            dotted_line(self, size / 2 - half, size / 2 - half,
                        size / 2 + half, size / 2 + half,
                        dot_color, spacing=7, radius=2.7, progress=progress)
            dotted_line(self, size / 2 + half, size / 2 - half,
                        size / 2 - half, size / 2 + half,
                        dot_color, spacing=7, radius=2.7, progress=progress)
        elif self._symbol == "O":
            dotted_ring(self, size / 2, size / 2, half,
                        dot_color, spacing=7, dot_radius=2.7,
                        progress=progress)

    def _on_enter(self, _event=None):
        self._hovered = True
        self._render()

    def _on_leave(self, _event=None):
        self._hovered = False
        self._render()

    def _on_click(self, _event=None):
        if self._command is not None:
            self._command(self.position)
