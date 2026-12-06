"""Клетка игрового поля."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class Cell:
    """Состояние одной клетки.

    ``slots=True`` (Python 3.10+) убирает ``__dict__`` у каждого объекта:
    на поле 30×30 это 900 объектов, экономия заметная.
    """

    is_mine: bool = False
    is_revealed: bool = False
    is_flagged: bool = False
    neighbor_mines: int = 0

    def reveal(self) -> None:
        """Открыть клетку и снять с неё флаг."""
        self.is_revealed = True
        self.is_flagged = False

    def toggle_flag(self) -> bool:
        """Переключить флаг. Возвращает ``True``, если состояние изменилось."""
        if self.is_revealed:
            return False
        self.is_flagged = not self.is_flagged
        return True

    def reset(self) -> None:
        """Вернуть клетку в исходное состояние."""
        self.is_mine = False
        self.is_revealed = False
        self.is_flagged = False
        self.neighbor_mines = 0
