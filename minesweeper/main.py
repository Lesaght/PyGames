"""Точка входа: настройка окна и запуск приложения."""

from __future__ import annotations

import sys
import tkinter as tk
from collections.abc import Sequence

from game.constants import Colors, GameConfig
from game.database import Database, DatabaseError
from game.gui import MinesweeperGUI


def enable_windows_dpi_awareness() -> None:
    """Убрать размытие интерфейса на экранах с масштабом 125–200 % (Windows)."""
    if sys.platform != "win32":
        return
    try:
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(1)  # type: ignore[attr-defined]
    except (AttributeError, OSError):
        pass


def center_window(root: tk.Tk, width: int, height: int) -> None:
    """Поставить окно по центру экрана, не вылезая за его границы."""
    root.update_idletasks()
    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()
    width = min(width, screen_width)
    height = min(height, screen_height)
    x = max(0, (screen_width - width) // 2)
    y = max(0, (screen_height - height) // 2)
    root.geometry(f"{width}x{height}+{x}+{y}")


def main(argv: Sequence[str] | None = None) -> int:
    del argv  # аргументы командной строки пока не используются

    enable_windows_dpi_awareness()

    root = tk.Tk()
    root.configure(bg=Colors.BACKGROUND)
    root.title(GameConfig.TITLE)

    try:
        database = Database()
    except DatabaseError as error:
        from tkinter import messagebox

        root.withdraw()
        messagebox.showerror(
            "Ошибка базы данных",
            f"Не удалось открыть базу рекордов:\n{error}",
            parent=root,
        )
        root.destroy()
        return 1

    center_window(root, 620, 860)
    MinesweeperGUI(root, database=database)

    try:
        root.mainloop()
    except KeyboardInterrupt:
        pass
    finally:
        root.destroy()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
