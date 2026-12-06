"""Главное окно без авторизации: игра, сложности, темы и рекорды."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox

from .board import Board, GameState
from .components import AppButton, BoardCanvas, Card, DotBanner, Fonts
from .constants import (
    DEFAULT_DIFFICULTY,
    DIFFICULTIES,
    THEME_DARK,
    THEME_LIGHT,
    THEME_SWITCH_LABELS,
    Colors,
    Difficulty,
    GameConfig,
    apply_theme,
)
from .database import DEFAULT_LOCAL_USER, Database, User
from .leaderboard import Leaderboard, format_duration

#: Пауза между тиками таймера, мс.
TICK_MS = 1000


class MinesweeperGUI:
    """Связывает логику :class:`Board` и виджеты Tk."""

    def __init__(self, master: tk.Tk, *, database: Database | None = None) -> None:
        self.master = master
        self.database = database or Database()
        self.fonts = Fonts(master)

        self.theme = apply_theme(THEME_DARK)
        self.master.title(GameConfig.TITLE)
        self.master.configure(bg=Colors.BACKGROUND)
        self.master.minsize(GameConfig.MIN_WIDTH, GameConfig.MIN_HEIGHT)

        # Локальный игрок без входа/пароля — только имя для таблицы рекордов.
        self.user: User = self.database.get_or_create_local_user(DEFAULT_LOCAL_USER)

        self.difficulty: Difficulty = DIFFICULTIES[DEFAULT_DIFFICULTY]
        self.board: Board | None = None
        self.seconds = 0
        self._timer_job: str | None = None
        self._dialog_job: str | None = None
        self.game_frame: tk.Frame | None = None

        self._build_game_screen()
        self._new_game()

    # ==================================================================
    # Экран и темы
    # ==================================================================
    def _clear_screen(self) -> None:
        self._cancel_timer()
        self._cancel_dialog()
        if self.game_frame is not None:
            self.game_frame.destroy()
        self.game_frame = None

    def _toggle_theme(self) -> None:
        """Переключить тёмную/светлую тему, сохранив текущую партию."""
        timer_was_running = self._timer_job is not None
        board = self.board
        seconds = self.seconds

        self.theme = apply_theme(THEME_LIGHT if self.theme == THEME_DARK else THEME_DARK)
        self.master.configure(bg=Colors.BACKGROUND)
        self._build_game_screen()

        if board is not None:
            self.board = board
            self.seconds = seconds
            self.canvas.set_board(board)
            self._sync_status()
            self._update_face()
            self._refresh_difficulty_buttons()
            self.leaderboard.show_for(self.difficulty.board_size)
            self._update_scope()
            if timer_was_running:
                self._ensure_timer_running()
        self._autosize()

    def _apply_nickname(self) -> None:
        entry = getattr(self, "nickname_entry", None)
        if entry is None:
            return
        name = entry.get().strip()
        if not name:
            entry.delete(0, tk.END)
            entry.insert(0, self.user.username)
            return
        self.user = self.database.get_or_create_local_user(name)
        entry.delete(0, tk.END)
        entry.insert(0, self.user.username)

    # ==================================================================
    # Построение интерфейса
    # ==================================================================
    def _build_game_screen(self) -> None:
        self._clear_screen()

        frame = tk.Frame(self.master, bg=Colors.BACKGROUND)
        frame.pack(fill=tk.BOTH, expand=True)
        self.game_frame = frame

        self._build_header(frame)
        self._build_status(frame)
        self._build_board_area(frame)
        self._build_leaderboard(frame)

    def _build_header(self, parent: tk.Misc) -> None:
        wrapper = tk.Frame(parent, bg=Colors.BACKGROUND)
        wrapper.pack(fill=tk.X)

        header = tk.Frame(wrapper, bg=Colors.BACKGROUND)
        header.pack(fill=tk.X, padx=GameConfig.OUTER_PAD, pady=(GameConfig.OUTER_PAD, 0))

        tk.Label(
            header, text="●", font=self.fonts.title,
            bg=Colors.BACKGROUND, fg=Colors.PRIMARY,
        ).pack(side=tk.LEFT)
        tk.Label(
            header, text=" MINESWEEPER", font=self.fonts.title,
            bg=Colors.BACKGROUND, fg=Colors.TEXT_PRIMARY,
        ).pack(side=tk.LEFT)

        self.theme_button = AppButton(
            header,
            text=THEME_SWITCH_LABELS[self.theme],
            command=self._toggle_theme,
            bg=Colors.SURFACE,
            fg=Colors.TEXT_PRIMARY,
            outline=Colors.PRIMARY,
            font=self.fonts.small,
            padx=10,
            pady=4,
        )
        self.theme_button.pack(side=tk.RIGHT)

        self.nickname_entry = tk.Entry(
            header,
            font=self.fonts.small,
            bg=Colors.BACKGROUND,
            fg=Colors.TEXT_PRIMARY,
            insertbackground=Colors.PRIMARY,
            highlightthickness=1,
            highlightbackground=Colors.BORDER,
            highlightcolor=Colors.PRIMARY,
            relief="flat",
            width=14,
        )
        self.nickname_entry.insert(0, self.user.username)
        self.nickname_entry.bind("<Return>", lambda _e: self._apply_nickname())
        self.nickname_entry.bind("<FocusOut>", lambda _e: self._apply_nickname())
        # Пакем справа налево: сначала самый правый виджет.
        self.nickname_entry.pack(side=tk.RIGHT, padx=(0, 10), ipady=2)

        tk.Label(
            header, text="ИМЯ:", font=self.fonts.small,
            bg=Colors.BACKGROUND, fg=Colors.TEXT_SECONDARY,
        ).pack(side=tk.RIGHT, padx=(0, 4))

        tk.Label(
            header, text="2026 /", font=self.fonts.small,
            bg=Colors.BACKGROUND, fg=Colors.TEXT_SECONDARY,
        ).pack(side=tk.RIGHT, padx=(0, 8))

        DotBanner(wrapper, width=300, height=16).pack(
            side=tk.LEFT, padx=GameConfig.OUTER_PAD, pady=(2, GameConfig.INNER_PAD)
        )

    def _build_status(self, parent: tk.Misc) -> None:
        bar = Card(parent, padx=12, pady=8)
        bar.pack(fill=tk.X, padx=GameConfig.OUTER_PAD, pady=(0, GameConfig.INNER_PAD))

        tk.Label(
            bar, text="●", font=self.fonts.stats,
            bg=Colors.SURFACE, fg=Colors.PRIMARY,
        ).pack(side=tk.LEFT)
        self.mines_label = tk.Label(
            bar, text="МИНЫ 0", font=self.fonts.stats,
            bg=Colors.SURFACE, fg=Colors.TEXT_PRIMARY,
        )
        self.mines_label.pack(side=tk.LEFT, padx=(2, 0))

        self.reset_button = AppButton(
            bar,
            text="НОВАЯ ИГРА",
            command=self._new_game,
            bg=Colors.PRIMARY,
            font=self.fonts.button,
            padx=18,
            pady=5,
        )
        self.reset_button.pack(side=tk.LEFT, expand=True, padx=40)

        self.time_label = tk.Label(
            bar, text="ВРЕМЯ 00:00", font=self.fonts.stats,
            bg=Colors.SURFACE, fg=Colors.TEXT_PRIMARY,
        )
        self.time_label.pack(side=tk.RIGHT)

    # ---- настройки сложности -----------------------------------------
    def _build_controls(self, parent: tk.Misc) -> None:
        row = tk.Frame(parent, bg=Colors.BACKGROUND)
        row.pack(fill=tk.X, padx=GameConfig.OUTER_PAD, pady=(0, GameConfig.INNER_PAD))

        self._difficulty_buttons: dict[str, AppButton] = {}
        for difficulty in DIFFICULTIES.values():
            button = AppButton(
                row,
                text=difficulty.short_label,
                command=lambda d=difficulty: self._select_difficulty(d),
                bg=Colors.BACKGROUND,
                fg=Colors.TEXT_SECONDARY,
                outline=Colors.BORDER,
                font=self.fonts.small,
                padx=8,
                pady=5,
            )
            button.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 4))
            self._difficulty_buttons[difficulty.key] = button

        self._refresh_difficulty_buttons()

    def _select_difficulty(self, difficulty: Difficulty) -> None:
        self.difficulty = difficulty
        self._new_game()

    def _refresh_difficulty_buttons(self) -> None:
        for key, button in self._difficulty_buttons.items():
            active = key == self.difficulty.key
            button.set_colors(
                bg=Colors.PRIMARY if active else Colors.BACKGROUND,
                fg=Colors.TEXT_PRIMARY if active else Colors.TEXT_SECONDARY,
                outline=Colors.PRIMARY if active else Colors.BORDER,
            )
            button.set_state("disabled" if active else "normal")

    # ---- поле ---------------------------------------------------------
    def _build_board_area(self, parent: tk.Misc) -> None:
        self._build_controls(parent)

        self.board_area = tk.Frame(parent, bg=Colors.BACKGROUND)
        self.board_area.pack(pady=(0, GameConfig.INNER_PAD))

        self.canvas = BoardCanvas(
            self.board_area,
            cell_size=self._cell_size(),
            on_left_click=self._handle_left_click,
            on_right_click=self._handle_right_click,
            on_chord=self._handle_chord,
            fonts=self.fonts,
        )
        self.canvas.pack()

    def _cell_size(self) -> int:
        """Клетки мельчают на больших полях, чтобы окно осталось влезаемым."""
        longest = max(self.difficulty.width, self.difficulty.height)
        if longest >= 16:
            return 26
        if longest >= 12:
            return 30
        return 36

    def _autosize(self) -> None:
        """Подогнать окно под содержимое и размер экрана."""
        self.master.update_idletasks()
        width = min(
            max(self.master.winfo_reqwidth(), GameConfig.MIN_WIDTH),
            self.master.winfo_screenwidth() - 40,
        )
        height = min(
            max(self.master.winfo_reqheight(), GameConfig.MIN_HEIGHT),
            self.master.winfo_screenheight() - 90,
        )
        x = max(0, (self.master.winfo_screenwidth() - width) // 2)
        y = max(0, (self.master.winfo_screenheight() - height) // 3)
        self.master.geometry(f"{width}x{height}+{x}+{y}")

    # ---- лидеры -------------------------------------------------------
    def _build_leaderboard(self, parent: tk.Misc) -> None:
        card = Card(parent, padx=12, pady=10)
        card.pack(fill=tk.BOTH, expand=True, padx=GameConfig.OUTER_PAD, pady=(0, GameConfig.OUTER_PAD))

        header = tk.Frame(card, bg=Colors.SURFACE)
        header.pack(fill=tk.X, pady=(0, 6))
        tk.Label(
            header, text="■", font=self.fonts.small,
            bg=Colors.SURFACE, fg=Colors.PRIMARY,
        ).pack(side=tk.LEFT)
        tk.Label(
            header, text=" ТАБЛИЦА ЛИДЕРОВ", font=self.fonts.header,
            bg=Colors.SURFACE, fg=Colors.TEXT_PRIMARY,
        ).pack(side=tk.LEFT)
        self.leaderboard_scope = tk.Label(
            header, text="", font=self.fonts.small,
            bg=Colors.SURFACE, fg=Colors.SECONDARY,
        )
        self.leaderboard_scope.pack(side=tk.RIGHT)

        self.leaderboard = Leaderboard(card, self.database, fonts=self.fonts)
        self.leaderboard.pack(fill=tk.BOTH, expand=True)

    def _update_scope(self) -> None:
        self.leaderboard_scope.configure(
            text=f"{self.difficulty.board_size.upper()} · {self.difficulty.mines} МИН"
        )

    # ==================================================================
    # Игровой цикл
    # ==================================================================
    def _new_game(self) -> None:
        difficulty = self.difficulty
        self.board = Board(difficulty.width, difficulty.height, difficulty.mines)

        self._cancel_timer()
        self._cancel_dialog()
        self.seconds = 0
        self._sync_status()
        self._update_face()

        self.fonts.set_cell_size(self._cell_size())
        self.canvas.cell_size = self._cell_size()
        self.canvas.set_board(self.board)

        self._refresh_difficulty_buttons()
        self.leaderboard.show_for(difficulty.board_size)
        self._update_scope()
        self._autosize()

    def _update_face(self) -> None:
        board = self.board
        if board is None or board.state is GameState.PLAYING:
            text, color = "НОВАЯ ИГРА", Colors.PRIMARY
        elif board.state is GameState.WON:
            text, color = "ПОБЕДА", Colors.PRIMARY
        else:
            text, color = "ВЗРЫВ", Colors.DANGER
        self.reset_button.set_text(text)
        self.reset_button.set_colors(bg=color, fg=Colors.TEXT_PRIMARY, outline=None)

    def _handle_left_click(self, x: int, y: int) -> None:
        board = self.board
        if board is None or board.game_over:
            return

        changed = board.reveal(x, y)
        if changed:
            if self._timer_job is None:
                self._ensure_timer_running()
            self.canvas.render()
        self._sync_status()
        self._check_end()

    def _handle_right_click(self, x: int, y: int) -> None:
        board = self.board
        if board is None or board.game_over:
            return

        if board.toggle_flag(x, y):
            self.canvas.render()
            self._sync_status()

    def _handle_chord(self, x: int, y: int) -> None:
        board = self.board
        if board is None or board.game_over:
            return

        changed = board.chord(x, y)
        if changed:
            self.canvas.render()
            self._sync_status()
            self._check_end()

    def _sync_status(self) -> None:
        if self.board is None:
            return
        self.mines_label.configure(text=f"МИНЫ {self.board.mines_remaining}")
        self.time_label.configure(text=f"ВРЕМЯ {format_duration(self.seconds)}")

    # ---- таймер -------------------------------------------------------
    def _ensure_timer_running(self) -> None:
        if self._timer_job is None:
            self._timer_job = self.master.after(TICK_MS, self._tick)

    def _tick(self) -> None:
        self._timer_job = None
        if self.board is None or self.board.game_over:
            return
        self.seconds += 1
        self.time_label.configure(text=f"ВРЕМЯ {format_duration(self.seconds)}")
        self._timer_job = self.master.after(TICK_MS, self._tick)

    def _cancel_timer(self) -> None:
        if self._timer_job is not None:
            self.master.after_cancel(self._timer_job)
            self._timer_job = None

    def _cancel_dialog(self) -> None:
        if self._dialog_job is not None:
            self.master.after_cancel(self._dialog_job)
            self._dialog_job = None

    # ---- финал --------------------------------------------------------
    def _check_end(self) -> None:
        board = self.board
        assert board is not None
        if board.state is GameState.PLAYING:
            return

        self._cancel_timer()
        self._update_face()

        if board.state is GameState.WON:
            self._save_score()

        self.canvas.render()

        if board.state is GameState.WON:
            self._dialog_job = self.master.after(
                120,
                lambda: self._announce(
                    "ПОБЕДА",
                    f"ПОЛЕ ОЧИЩЕНО ЗА {format_duration(self.seconds)}.\n"
                    "РЕЗУЛЬТАТ СОХРАНЁН В ТАБЛИЦЕ ЛИДЕРОВ.",
                ),
            )
        else:
            self._dialog_job = self.master.after(
                120,
                lambda: self._announce(
                    "ВЗРЫВ",
                    "ВЫ НАСТУПИЛИ НА МИНУ. ПОПРОБУЙТЕ ЕЩЁ РАЗ!",
                ),
            )

    def _announce(self, title: str, message: str) -> None:
        self._dialog_job = None
        if self.game_frame is not None:
            messagebox.showinfo(title, message, parent=self.master)

    def _save_score(self) -> None:
        if self.board is None:
            return
        difficulty = self.difficulty
        try:
            self.database.add_score(
                self.user.id,
                self.seconds,
                difficulty=difficulty.key,
                width=difficulty.width,
                height=difficulty.height,
                mines=difficulty.mines,
            )
        except Exception:
            # Не даём падению записи сломать партию.
            pass
        self.leaderboard.refresh()


__all__ = ["MinesweeperGUI"]
