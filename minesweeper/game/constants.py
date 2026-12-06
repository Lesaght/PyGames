"""Палитры, шрифты и уровни сложности игры."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

THEME_DARK: Final = "dark"
THEME_LIGHT: Final = "light"

#: Тёмная тема — стиль постеров «точки в дизайне».
DARK_PALETTE: Final[dict[str, object]] = {
    "PRIMARY": "#E63329",
    "SECONDARY": "#F06C24",
    "SUCCESS": "#E63329",
    "WARNING": "#F06C24",
    "DANGER": "#FF2D1A",
    "INFO": "#E63329",
    "BACKGROUND": "#070707",
    "SURFACE": "#0E0E0E",
    "BORDER": "#2B2B2B",
    "GRID": "#1F1F1F",
    "TEXT_PRIMARY": "#F4F1EC",
    "TEXT_SECONDARY": "#9A9A9A",
    "REVEALED_CELL": "#050505",
    "UNREVEALED_CELL": "#111111",
    "DOT": "#D8D5CF",
    "MINE": "#FF2D1A",
    "MINE_BG": "#3A0A08",
    "HOVER": "#2A100E",
    "FLAG": "#E63329",
    "NUMBERS": {
        1: "#F4F1EC",
        2: "#E63329",
        3: "#F06C24",
        4: "#FF6B5E",
        5: "#FFFFFF",
        6: "#E63329",
        7: "#F06C24",
        8: "#FFFFFF",
    },
}

#: Светлая тема — та же типографика, но белый фон и тёмные точки.
LIGHT_PALETTE: Final[dict[str, object]] = {
    "PRIMARY": "#C62828",
    "SECONDARY": "#E06A2A",
    "SUCCESS": "#C62828",
    "WARNING": "#E06A2A",
    "DANGER": "#D32F2F",
    "INFO": "#C62828",
    "BACKGROUND": "#F4F1EC",
    "SURFACE": "#FFFFFF",
    "BORDER": "#D8D2C8",
    "GRID": "#E4E0D8",
    "TEXT_PRIMARY": "#171512",
    "TEXT_SECONDARY": "#6E6A64",
    "REVEALED_CELL": "#FFFFFF",
    "UNREVEALED_CELL": "#EDE9E2",
    "DOT": "#3A3733",
    "MINE": "#D32F2F",
    "MINE_BG": "#FDE0DE",
    "HOVER": "#F6D9D4",
    "FLAG": "#C62828",
    "NUMBERS": {
        1: "#1565C0",
        2: "#2E7D32",
        3: "#C62828",
        4: "#6A1B9A",
        5: "#AD1457",
        6: "#00695C",
        7: "#424242",
        8: "#E65100",
    },
}

PALETTES: Final[dict[str, dict[str, object]]] = {
    THEME_DARK: DARK_PALETTE,
    THEME_LIGHT: LIGHT_PALETTE,
}
THEME_LABELS: Final = {THEME_DARK: "☾ ТЁМНАЯ", THEME_LIGHT: "☀ СВЕТЛАЯ"}
#: Кнопка показывает тему, на которую можно переключиться.
THEME_SWITCH_LABELS: Final = {THEME_DARK: "☀ СВЕТЛАЯ", THEME_LIGHT: "☾ ТЁМНАЯ"}


class Colors:
    """Текущая палитра (меняется функцией :func:`apply_theme`)."""

    PRIMARY: str = DARK_PALETTE["PRIMARY"]
    SECONDARY: str = DARK_PALETTE["SECONDARY"]
    SUCCESS: str = DARK_PALETTE["SUCCESS"]
    WARNING: str = DARK_PALETTE["WARNING"]
    DANGER: str = DARK_PALETTE["DANGER"]
    INFO: str = DARK_PALETTE["INFO"]
    BACKGROUND: str = DARK_PALETTE["BACKGROUND"]
    SURFACE: str = DARK_PALETTE["SURFACE"]
    BORDER: str = DARK_PALETTE["BORDER"]
    GRID: str = DARK_PALETTE["GRID"]
    TEXT_PRIMARY: str = DARK_PALETTE["TEXT_PRIMARY"]
    TEXT_SECONDARY: str = DARK_PALETTE["TEXT_SECONDARY"]
    REVEALED_CELL: str = DARK_PALETTE["REVEALED_CELL"]
    UNREVEALED_CELL: str = DARK_PALETTE["UNREVEALED_CELL"]
    DOT: str = DARK_PALETTE["DOT"]
    MINE: str = DARK_PALETTE["MINE"]
    MINE_BG: str = DARK_PALETTE["MINE_BG"]
    HOVER: str = DARK_PALETTE["HOVER"]
    FLAG: str = DARK_PALETTE["FLAG"]
    NUMBERS: dict[int, str] = dict(DARK_PALETTE["NUMBERS"])


def apply_theme(name: str) -> str:
    """Применить палитру по имени. Возвращает применённое имя."""
    if name not in PALETTES:
        raise ValueError(f"Неизвестная тема: {name}")
    palette = PALETTES[name]
    for key, value in palette.items():
        if key == "NUMBERS":
            Colors.NUMBERS.clear()
            Colors.NUMBERS.update(value)
        else:
            setattr(Colors, key, value)
    return name


def darken(hex_color: str, amount: int = 28) -> str:
    """Затемнить цвет на ``amount`` единиц по каждому каналу."""
    value = hex_color.lstrip("#")
    red, green, blue = (int(value[i : i + 2], 16) for i in (0, 2, 4))
    return f"#{max(0, red - amount):02x}{max(0, green - amount):02x}{max(0, blue - amount):02x}"


@dataclass(frozen=True, slots=True)
class Difficulty:
    """Уровень сложности."""

    key: str
    label: str
    width: int
    height: int
    mines: int

    @property
    def board_size(self) -> str:
        return f"{self.width}x{self.height}"

    @property
    def short_label(self) -> str:
        return f"{self.width}×{self.height} · {self.mines}"


DIFFICULTIES: Final[dict[str, Difficulty]] = {
    difficulty.key: difficulty
    for difficulty in (
        Difficulty("beginner", "НОВИЧОК · 8×8 · 10", 8, 8, 10),
        Difficulty("intermediate", "СРЕДНИЙ · 12×12 · 25", 12, 12, 25),
        Difficulty("expert", "ЭКСПЕРТ · 16×16 · 40", 16, 16, 40),
    )
}
DEFAULT_DIFFICULTY: Final = "beginner"


class GameConfig:
    """Общие настройки окна, шрифтов и отрисовки поля."""

    TITLE: Final = "Minesweeper"
    MIN_WIDTH: Final = 560
    MIN_HEIGHT: Final = 680

    # Board rendering (pixels)
    CELL_SIZE: Final = 34
    BOARD_PADDING: Final = 8

    # Fonts
    FONT_FAMILY: Final = "Helvetica"
    TITLE_FONT: Final = (FONT_FAMILY, 21, "bold")
    HEADER_FONT: Final = (FONT_FAMILY, 13, "bold")
    BUTTON_FONT: Final = (FONT_FAMILY, 12, "bold")
    STATS_FONT: Final = (FONT_FAMILY, 13, "bold")

    # Symbols (монохромные, рисуются цветом виджета)
    MINE_SYMBOL: Final = "●"
    FLAG_SYMBOL: Final = "▲"
    TIMER_SYMBOL: Final = "◷"

    OUTER_PAD: Final = 18
    INNER_PAD: Final = 10
