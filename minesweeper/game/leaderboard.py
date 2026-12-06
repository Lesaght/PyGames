"""Таблица лидеров в ч/б стиле с красными акцентами."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from .components import Fonts
from .constants import Colors
from .database import Database, DatabaseError

_COLUMNS = (
    ("rank", "#", 60, "center"),
    ("player", "ИГРОК", 220, "w"),
    ("time", "ВРЕМЯ", 120, "center"),
)


class Leaderboard(ttk.Frame):
    """Список лучших результатов для выбранного размера поля."""

    def __init__(
        self,
        master: tk.Misc,
        database: Database,
        *,
        fonts: Fonts,
        **kwargs,
    ) -> None:
        super().__init__(master, **kwargs)
        self.database = database
        self.fonts = fonts
        self._board_size: str | None = None
        self._build()

    def _build(self) -> None:
        style = ttk.Style(self)
        # В aqua-теме macOS Treeview игнорирует fieldbackground — включаем clam.
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure(
            "Leaderboard.Treeview",
            font=self.fonts.body,
            rowheight=28,
            background=Colors.SURFACE,
            fieldbackground=Colors.SURFACE,
            foreground=Colors.TEXT_PRIMARY,
            borderwidth=0,
        )
        style.configure(
            "Leaderboard.Treeview.Heading",
            font=self.fonts.small,
            background=Colors.SURFACE,
            foreground=Colors.PRIMARY,
            relief="flat",
        )
        style.map(
            "Leaderboard.Treeview",
            background=[("selected", Colors.PRIMARY)],
            foreground=[("selected", Colors.TEXT_PRIMARY)],
        )
        style.layout(
            "Leaderboard.Treeview",
            [("Treeview.treearea", {"sticky": "nswe"})],
        )
        self.tree = ttk.Treeview(
            self,
            columns=[column for column, *_ in _COLUMNS],
            show="headings",
            height=5,
            style="Leaderboard.Treeview",
            selectmode="none",
        )
        for column, heading, width, anchor in _COLUMNS:
            self.tree.heading(column, text=heading)
            self.tree.column(column, width=width, anchor=anchor, stretch=False)

        self.tree.pack(fill=tk.BOTH, expand=True)

    def show_for(self, board_size: str | None) -> None:
        """Переключить таблицу на другой размер поля и обновить."""
        self._board_size = board_size
        self.refresh()

    def refresh(self) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)

        try:
            entries = self.database.get_top_scores(
                board_size=self._board_size, limit=50
            )
        except DatabaseError:
            entries = []

        for rank, entry in enumerate(entries, start=1):
            self.tree.insert(
                "",
                tk.END,
                values=(
                    f"{rank:02d}",
                    entry.username.upper(),
                    format_duration(entry.seconds),
                ),
            )

        if not entries:
            self.tree.insert("", tk.END, values=("—", "ПОКА НЕТ РЕЗУЛЬТАТОВ", ""))


def format_duration(seconds: int) -> str:
    """``75`` → ``01:15``."""
    minutes, rest = divmod(max(0, int(seconds)), 60)
    return f"{minutes:02d}:{rest:02d}"
