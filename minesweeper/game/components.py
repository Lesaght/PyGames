"""Виджеты интерфейса: карточки, кнопки, поля ввода, поле на Canvas и «точки»."""

from __future__ import annotations

import math
import tkinter as tk
from tkinter import font as tkfont
from typing import Final

from .board import Board, GameState
from .constants import Colors, GameConfig, darken

_FONT_CANDIDATES: Final = (
    "Helvetica Neue",
    "Helvetica",
    "Arial",
    "DejaVu Sans",
    "Noto Sans",
)


class Fonts:
    """Именованные шрифты приложения (подбирает доступное семейство)."""

    def __init__(self, master: tk.Misc) -> None:
        available = set(tkfont.families(master))
        family = next((name for name in _FONT_CANDIDATES if name in available), "TkDefaultFont")
        self.family = family
        self.title = tkfont.Font(master, family=family, size=21, weight="bold")
        self.header = tkfont.Font(master, family=family, size=12, weight="bold")
        self.body = tkfont.Font(master, family=family, size=11)
        self.small = tkfont.Font(master, family=family, size=9)
        self.button = tkfont.Font(master, family=family, size=10, weight="bold")
        self.stats = tkfont.Font(master, family=family, size=13, weight="bold")
        self.cell = tkfont.Font(master, family=family, size=14, weight="bold")

    def set_cell_size(self, pixels: int) -> None:
        self.cell.configure(size=max(8, round(pixels * 0.46)))


class Card(tk.Frame):
    """Плоская панель с тонкой рамкой."""

    def __init__(self, master: tk.Misc, *, bg: str | None = None, **kwargs) -> None:
        kwargs.setdefault("bg", bg or Colors.SURFACE)
        kwargs.setdefault("highlightbackground", Colors.BORDER)
        kwargs.setdefault("highlightcolor", Colors.BORDER)
        kwargs.setdefault("highlightthickness", 1)
        kwargs.setdefault("borderwidth", 0)
        super().__init__(master, **kwargs)


class AppButton(tk.Label):
    """Кнопка на базе ``Label``: на macOS ``tk.Button`` игнорирует ``bg``."""

    def __init__(
        self,
        master: tk.Misc,
        *,
        text: str,
        command,
        bg: str | None = None,
        fg: str | None = None,
        font: tkfont.Font | None = None,
        padx: int = 14,
        pady: int = 6,
        outline: str | None = None,
        **kwargs,
    ) -> None:
        bg = bg or Colors.PRIMARY
        fg = fg or Colors.TEXT_PRIMARY
        self._base_bg = bg
        self._base_fg = fg
        self._outline = outline
        self._command = command
        self._enabled = True
        self._hovered = False
        kwargs.setdefault("borderwidth", 0)
        super().__init__(
            master,
            text=text.upper(),
            bg=bg,
            fg=fg,
            font=font or GameConfig.BUTTON_FONT,
            padx=padx,
            pady=pady,
            cursor="hand2",
            highlightthickness=1 if outline else 0,
            highlightbackground=outline or bg,
            **kwargs,
        )
        self.bind("<Enter>", self._on_enter, add="+")
        self.bind("<Leave>", self._on_leave, add="+")
        self.bind("<Button-1>", self._on_press, add="+")
        self.bind("<ButtonRelease-1>", self._on_release, add="+")

    # -- отрисовка состояния -------------------------------------------
    def _paint(self) -> None:
        if not self._enabled:
            self.configure(bg=self._base_bg, fg=self._base_fg, cursor="arrow")
        elif self._hovered:
            self.configure(bg=darken(self._base_bg), fg=self._base_fg, cursor="hand2")
        else:
            self.configure(bg=self._base_bg, fg=self._base_fg, cursor="hand2")
        self.configure(highlightbackground=self._outline or self["bg"])

    def set_state(self, state: str) -> None:
        self._enabled = state != "disabled"
        self._paint()

    def set_colors(
        self,
        *,
        bg: str | None = None,
        fg: str | None = None,
        outline: str | None = None,
    ) -> None:
        if bg is not None:
            self._base_bg = bg
        if fg is not None:
            self._base_fg = fg
        if outline is not None:
            self._outline = outline
            self.configure(highlightthickness=1 if outline else 0)
        self._paint()

    def set_text(self, text: str) -> None:
        self.configure(text=text.upper())

    # -- события --------------------------------------------------------
    def _on_enter(self, _event: tk.Event) -> None:
        self._hovered = True
        self._paint()

    def _on_leave(self, _event: tk.Event) -> None:
        self._hovered = False
        self._paint()

    def _on_press(self, _event: tk.Event) -> None:
        if self._enabled:
            self.configure(bg=darken(self._base_bg, 45))

    def _on_release(self, event: tk.Event) -> None:
        if not self._enabled:
            return
        self._paint()
        inside = 0 <= event.x <= self.winfo_width() and 0 <= event.y <= self.winfo_height()
        if inside:
            self.invoke()

    def invoke(self) -> None:
        if self._enabled and self._command is not None:
            self._command()


class PlaceholderEntry(tk.Entry):
    """Поле ввода с подсказкой, которая не попадает в :meth:`get`."""

    def __init__(
        self,
        master: tk.Misc,
        *,
        placeholder: str,
        show: str | None = None,
        font: tkfont.Font | None = None,
        **kwargs,
    ) -> None:
        super().__init__(
            master,
            font=font or GameConfig.BUTTON_FONT,
            relief="flat",
            bg=Colors.BACKGROUND,
            fg=Colors.TEXT_PRIMARY,
            insertbackground=Colors.PRIMARY,
            highlightthickness=1,
            highlightbackground=Colors.BORDER,
            highlightcolor=Colors.PRIMARY,
            **kwargs,
        )
        self._real_show = show
        self._placeholder = placeholder.upper()
        self._showing_placeholder = False

        self.bind("<FocusIn>", self._on_focus_in, add="+")
        self.bind("<FocusOut>", self._on_focus_out, add="+")
        self._show_placeholder()

    # -- подсказка ------------------------------------------------------
    def _show_placeholder(self) -> None:
        self._showing_placeholder = True
        self.configure(fg=Colors.TEXT_SECONDARY)
        if self._real_show:
            self.configure(show="")
        self.insert(0, self._placeholder)

    def _hide_placeholder(self) -> None:
        self._showing_placeholder = False
        self.delete(0, tk.END)
        self.configure(fg=Colors.TEXT_PRIMARY)
        if self._real_show:
            self.configure(show=self._real_show)

    def _on_focus_in(self, _event: tk.Event) -> None:
        if self._showing_placeholder:
            self._hide_placeholder()

    def _on_focus_out(self, _event: tk.Event) -> None:
        if not super().get():
            self._show_placeholder()

    # -- API -----------------------------------------------------------
    def get(self) -> str:
        """Введённый текст; пустая строка, если показана подсказка."""
        if self._showing_placeholder:
            return ""
        return super().get()

    def set(self, value: str) -> None:
        self._hide_placeholder()
        self.insert(0, value)

    def clear(self) -> None:
        self.delete(0, tk.END)
        if self.focus_get() != self:
            self._show_placeholder()


class BoardCanvas(tk.Canvas):
    """Поле в стиле «точки»: закрытые клетки — светлые точки на чёрном."""

    def __init__(
        self,
        master: tk.Misc,
        *,
        cell_size: int,
        on_left_click,
        on_right_click,
        on_chord,
        fonts: Fonts,
    ) -> None:
        self.cell_size = cell_size
        self.padding = GameConfig.BOARD_PADDING
        super().__init__(
            master,
            bg=Colors.SURFACE,
            highlightthickness=1,
            highlightbackground=Colors.BORDER,
            borderwidth=0,
            cursor="crosshair",
        )

        self._on_left_click = on_left_click
        self._on_right_click = on_right_click
        self._on_chord = on_chord
        self._fonts = fonts
        self._board: Board | None = None
        self._hover: tuple[int, int] | None = None
        self._rects: dict[tuple[int, int], int] = {}
        self._dots: dict[tuple[int, int], int] = {}
        self._shapes: dict[tuple[int, int], list[int]] = {}

        self.bind("<Button-1>", self._handle_left)
        self.bind("<Double-Button-1>", self._handle_chord)
        self.bind("<Button-2>", self._handle_chord)
        self.bind("<Button-3>", self._handle_right)
        self.bind("<Control-Button-1>", self._handle_right)
        self.bind("<Motion>", self._handle_motion)
        self.bind("<Leave>", self._handle_leave)

    # -- геометрия -----------------------------------------------------
    def _cell_at(self, event: tk.Event) -> tuple[int, int] | None:
        board = self._board
        if board is None:
            return None
        size = self.cell_size
        x = (event.x - self.padding) // size
        y = (event.y - self.padding) // size
        if 0 <= x < board.width and 0 <= y < board.height:
            return int(x), int(y)
        return None

    def _box(self, x: int, y: int) -> tuple[int, int, int, int]:
        size = self.cell_size
        left = self.padding + x * size
        top = self.padding + y * size
        return left, top, left + size - 1, top + size - 1

    # -- события -------------------------------------------------------
    def _handle_left(self, event: tk.Event) -> None:
        cell = self._cell_at(event)
        if cell:
            self._on_left_click(*cell)

    def _handle_right(self, event: tk.Event) -> None:
        cell = self._cell_at(event)
        if cell:
            self._on_right_click(*cell)
        return "break"

    def _handle_chord(self, event: tk.Event) -> None:
        cell = self._cell_at(event)
        if cell:
            self._on_chord(*cell)
        return "break"

    def _handle_motion(self, event: tk.Event) -> None:
        cell = self._cell_at(event)
        if cell == self._hover:
            return
        previous, self._hover = self._hover, cell
        if previous:
            self._paint_cell(*previous)
        if cell:
            self._paint_cell(*cell)

    def _handle_leave(self, _event: tk.Event) -> None:
        previous, self._hover = self._hover, None
        if previous:
            self._paint_cell(*previous)

    # -- отрисовка -----------------------------------------------------
    def set_board(self, board: Board) -> None:
        self._board = board
        width = board.width * self.cell_size + 2 * self.padding
        height = board.height * self.cell_size + 2 * self.padding
        self.configure(width=width, height=height)
        self.render()

    def render(self) -> None:
        self.delete("all")
        self._rects.clear()
        self._dots.clear()
        self._shapes.clear()
        board = self._board
        if board is None:
            return

        for y in range(board.height):
            for x in range(board.width):
                left, top, right, bottom = self._box(x, y)
                self._rects[(x, y)] = self.create_rectangle(
                    left, top, right, bottom,
                    width=1, outline=Colors.GRID, fill=Colors.UNREVEALED_CELL,
                )
                cx, cy = (left + right) / 2, (top + bottom) / 2
                radius = max(1, round(self.cell_size * 0.09))
                self._dots[(x, y)] = self.create_oval(
                    cx - radius, cy - radius, cx + radius, cy + radius,
                    fill=Colors.DOT, outline="",
                )
                self._shapes[(x, y)] = []

        for y in range(board.height):
            for x in range(board.width):
                self._paint_cell(x, y)

    def _paint_cell(self, x: int, y: int) -> None:
        board = self._board
        rect_id = self._rects.get((x, y))
        dot_id = self._dots.get((x, y))
        if board is None or rect_id is None or dot_id is None:
            return

        for shape in self._shapes.get((x, y), []):
            self.delete(shape)
        self._shapes[(x, y)] = []

        cell = board.grid[y][x]
        revealed = cell.is_revealed
        lost = board.state is GameState.LOST
        hovered = self._hover == (x, y) and not revealed and not board.game_over
        left, top, right, bottom = self._box(x, y)
        cx, cy = (left + right) / 2, (top + bottom) / 2
        radius = max(1, round(self.cell_size * 0.09))

        fill, outline, dot_fill = Colors.UNREVEALED_CELL, Colors.GRID, Colors.DOT
        label, color, font = "", Colors.TEXT_PRIMARY, self._fonts.cell

        if revealed and cell.is_mine:
            fill, outline, dot_fill = Colors.MINE_BG, Colors.MINE, ""
            label, color = GameConfig.MINE_SYMBOL, Colors.MINE
        elif revealed:
            fill, outline, dot_fill = Colors.REVEALED_CELL, Colors.BORDER, ""
            if cell.neighbor_mines:
                label = str(cell.neighbor_mines)
                color = Colors.NUMBERS.get(cell.neighbor_mines, Colors.TEXT_PRIMARY)
        elif cell.is_flagged:
            dot_fill = ""
            label, color = GameConfig.FLAG_SYMBOL, Colors.FLAG
            if lost and not cell.is_mine:
                label, color = "✕", Colors.MINE
        elif hovered:
            fill, outline, dot_fill = Colors.HOVER, Colors.PRIMARY, Colors.PRIMARY
        elif lost and cell.is_mine:
            dot_fill = Colors.MINE

        self.itemconfigure(rect_id, fill=fill, outline=outline)
        self.itemconfigure(dot_id, fill=dot_fill)

        if label:
            text_id = self.create_text(cx, cy + 1, text=label, font=font, fill=color)
            self._shapes[(x, y)].append(text_id)


class DotBanner(tk.Canvas):
    """Декоративная полоса из точек разного радиуса (halftone-градиент)."""

    def __init__(
        self,
        master: tk.Misc,
        *,
        width: int = 320,
        height: int = 30,
        color: str | None = None,
    ) -> None:
        super().__init__(
            master, width=width, height=height, bg=Colors.BACKGROUND,
            highlightthickness=0, borderwidth=0,
        )
        self._color = color or Colors.PRIMARY
        self._width = width
        self._height = height
        self.bind("<Configure>", self._on_configure)

    def _on_configure(self, event: tk.Event) -> None:
        self._width = event.width
        self._draw()

    def _draw(self) -> None:
        self.delete("all")
        if self._width < 10:
            return
        step = 9
        for i, x in enumerate(range(4, self._width - 2, step)):
            wave = (math.sin(i * 0.35) + 1) / 2
            radius = 1.0 + wave * 2.6
            cy = self._height / 2
            self.create_oval(
                x - radius, cy - radius, x + radius, cy + radius,
                fill=self._color, outline="",
            )
