"""Игровая логика сапёра: поле, мины, открытие клеток, победа/поражение."""

from __future__ import annotations

import random
from collections.abc import Iterator
from enum import StrEnum

from .cell import Cell

#: Восемь направлений обхода соседей.
NEIGHBORS: tuple[tuple[int, int], ...] = tuple(
    (dx, dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dx or dy
)


class GameState(StrEnum):
    """Состояние партии."""

    PLAYING = "playing"
    WON = "won"
    LOST = "lost"


class Board:
    """Поле сапёра.

    Мины расставляются при первом открытии клетки, а не в конструкторе:
    первый клик (и его окрестность) гарантированно безопасны.
    """

    def __init__(
        self,
        width: int,
        height: int,
        num_mines: int,
        *,
        rng: random.Random | None = None,
    ) -> None:
        if width < 2 or height < 2:
            raise ValueError("Поле должно быть не меньше 2x2")
        if not 0 < num_mines < width * height:
            raise ValueError(
                f"Число мин должно быть в диапазоне 1..{width * height - 1}, получено {num_mines}"
            )

        self.width = width
        self.height = height
        self.num_mines = num_mines
        self.grid: list[list[Cell]] = [
            [Cell() for _ in range(width)] for _ in range(height)
        ]
        self.state = GameState.PLAYING
        self.hit_cell: tuple[int, int] | None = None

        self._rng = rng or random.Random()
        self._mines_placed = False

    # ------------------------------------------------------------------
    # Совместимые со старым API свойства
    # ------------------------------------------------------------------
    @property
    def game_over(self) -> bool:
        return self.state is not GameState.PLAYING

    @property
    def won(self) -> bool:
        return self.state is GameState.WON

    @property
    def flags_used(self) -> int:
        return sum(cell.is_flagged for row in self.grid for cell in row)

    @property
    def mines_remaining(self) -> int:
        return self.num_mines - self.flags_used

    @property
    def revealed_count(self) -> int:
        return sum(cell.is_revealed for row in self.grid for cell in row)

    # ------------------------------------------------------------------
    # Расстановка мин
    # ------------------------------------------------------------------
    def _place_mines(self, safe_x: int, safe_y: int) -> None:
        """Расставить мины, исключая клетку первого клика и её соседей."""
        if self._mines_placed:
            return

        first_click = (safe_x, safe_y)
        safe_zone = {first_click, *self.iter_neighbors(safe_x, safe_y)}
        candidates = [
            (x, y)
            for y in range(self.height)
            for x in range(self.width)
            if (x, y) not in safe_zone
        ]
        if len(candidates) < self.num_mines:
            # Маленькое поле: гарантируем безопасность только самого клика.
            candidates = [
                (x, y)
                for y in range(self.height)
                for x in range(self.width)
                if (x, y) != first_click
            ]

        for x, y in self._rng.sample(candidates, self.num_mines):
            self.grid[y][x].is_mine = True

        self._mines_placed = True
        self._calculate_neighbors()

    def _calculate_neighbors(self) -> None:
        for y in range(self.height):
            for x in range(self.width):
                cell = self.grid[y][x]
                if cell.is_mine:
                    cell.neighbor_mines = 0
                    continue
                cell.neighbor_mines = sum(
                    self.grid[ny][nx].is_mine for nx, ny in self.iter_neighbors(x, y)
                )

    # ------------------------------------------------------------------
    # Действия игрока
    # ------------------------------------------------------------------
    def reveal(self, x: int, y: int) -> set[tuple[int, int]]:
        """Открыть клетку. Возвращает координаты изменившихся клеток."""
        if self.state is not GameState.PLAYING:
            return set()

        cell = self.grid[y][x]
        if cell.is_revealed or cell.is_flagged:
            return set()

        if not self._mines_placed:
            self._place_mines(x, y)

        changed: set[tuple[int, int]] = set()

        if cell.is_mine:
            cell.reveal()
            self.hit_cell = (x, y)
            self.state = GameState.LOST
            changed.add((x, y))
            return changed

        self._flood_reveal(x, y, changed)

        if self._all_safe_cells_revealed():
            self.state = GameState.WON

        return changed

    def _flood_reveal(
        self, start_x: int, start_y: int, changed: set[tuple[int, int]]
    ) -> None:
        """Открыть область пустых клеток без рекурсии."""
        stack = [(start_x, start_y)]
        while stack:
            x, y = stack.pop()
            cell = self.grid[y][x]
            if cell.is_revealed or cell.is_flagged or cell.is_mine:
                continue

            cell.reveal()
            changed.add((x, y))

            if cell.neighbor_mines == 0:
                stack.extend(self.iter_neighbors(x, y))

    def toggle_flag(self, x: int, y: int) -> bool:
        """Поставить/снять флаг. ``True``, если состояние изменилось."""
        if self.state is not GameState.PLAYING:
            return False
        return self.grid[y][x].toggle_flag()

    def chord(self, x: int, y: int) -> set[tuple[int, int]]:
        """Открыть соседей клетки, если число флагов вокруг совпало с цифрой."""
        if self.state is not GameState.PLAYING or not self._mines_placed:
            return set()

        cell = self.grid[y][x]
        if not cell.is_revealed or cell.neighbor_mines == 0:
            return set()

        neighbors = list(self.iter_neighbors(x, y))
        flags = sum(self.grid[ny][nx].is_flagged for nx, ny in neighbors)
        if flags != cell.neighbor_mines:
            return set()

        changed: set[tuple[int, int]] = set()
        for nx, ny in neighbors:
            if self.state is not GameState.PLAYING:
                break
            changed |= self.reveal(nx, ny)
        return changed

    def reset(self) -> None:
        """Начать заново на том же поле."""
        self.grid = [[Cell() for _ in range(self.width)] for _ in range(self.height)]
        self.state = GameState.PLAYING
        self.hit_cell = None
        self._mines_placed = False

    # ------------------------------------------------------------------
    # Вспомогательное
    # ------------------------------------------------------------------
    def iter_neighbors(self, x: int, y: int) -> Iterator[tuple[int, int]]:
        for dx, dy in NEIGHBORS:
            nx, ny = x + dx, y + dy
            if 0 <= nx < self.width and 0 <= ny < self.height:
                yield nx, ny

    def _all_safe_cells_revealed(self) -> bool:
        return all(
            cell.is_mine or cell.is_revealed for row in self.grid for cell in row
        )

    def mines(self) -> Iterator[tuple[int, int]]:
        for y in range(self.height):
            for x in range(self.width):
                if self.grid[y][x].is_mine:
                    yield x, y

    def __repr__(self) -> str:  # pragma: no cover - отладка
        return (
            f"Board({self.width}x{self.height}, mines={self.num_mines}, "
            f"state={self.state.value}, revealed={self.revealed_count})"
        )
