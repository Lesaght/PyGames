"""Tic-Tac-Toe UI: dot-style graphics with clear labels and guidance."""

import tkinter as tk

from ai_player import AIPlayer
from constants import (
    ACCENT,
    ACCENT_2,
    BG,
    BORDER,
    BOARD_SIZE,
    CELL_GAP,
    CELL_SIZE,
    O_COLOR,
    PADDING,
    PLAYER_O,
    PLAYER_X,
    TEXT,
    TEXT_MUTED,
    WINDOW_SIZE,
    WINDOW_TITLE,
    X_COLOR,
)
from game_button import GameCell
from game_logic import TicTacToe
from styles import (
    Confetti,
    PillButton,
    ScoreBoard,
    Segmented,
    dotted_line,
    dotted_ring,
    font,
    halftone_sphere,
    hline,
    outlined_card,
)

MODE_NAMES = ("ai", "pvp")


class TicTacToeGUI:
    def __init__(self):
        self.window = tk.Tk()
        self.window.title(WINDOW_TITLE)
        self.window.geometry(WINDOW_SIZE)
        self.window.configure(bg=BG)
        self.window.resizable(False, False)

        self.game = TicTacToe()
        self.mode = MODE_NAMES[0]
        self.current_player = PLAYER_X
        self.game_over = False
        self.ai_thinking = False
        self.cells = []
        self._jobs = []
        self._pulse_job = None
        self._scores = {"ai": [0, 0, 0], "pvp": [0, 0, 0]}

        self._build_layout()
        self._bind_keys()
        self.window.protocol("WM_DELETE_WINDOW", self.close)
        self._refresh_all()

    # ------------------------------------------------------------- layout

    def _build_layout(self):
        self.content = tk.Frame(self.window, bg=BG)
        self.content.pack(fill=tk.BOTH, expand=True)

        self._build_header()
        self._build_score()
        self._build_switch()
        self._build_legend()
        self._build_board()
        self._build_status()
        self._build_controls()
        self._build_footer()

    def _build_header(self):
        header = tk.Canvas(
            self.content, width=436, height=96,
            bg=BG, highlightthickness=0, bd=0,
        )
        header.pack(padx=PADDING, pady=(14, 0))

        hline(header, 0, 14, 436, "#242424", 1)
        header.create_text(436, 7, text="ПРАВИЛА: 3 В РЯД", anchor="e",
                           font=font(9, "bold"), fill=TEXT_MUTED)

        halftone_sphere(header, 401, 31, 30, ACCENT, spacing=6,
                        max_dot=2.5, phase=1)

        header.create_text(0, 48, text="КРЕСТИКИ", anchor="sw",
                           font=font(26, "bold"), fill=TEXT)
        header.create_text(0, 80, text="НОЛИКИ", anchor="sw",
                           font=font(26, "bold"), fill=TEXT)
        header.create_text(
            0, 92, text="Соберите три своих знака в ряд — по горизонтали, вертикали или диагонали",
            anchor="sw", font=font(8), fill=TEXT_MUTED,
        )

    def _build_score(self):
        self.scoreboard = ScoreBoard(self.content, width=436, height=86, bg=BG)
        self.scoreboard.pack(padx=PADDING, pady=(2, 6))

    def _build_switch(self):
        self.segmented = Segmented(
            self.content,
            labels=("ИГРА С ИИ", "ДВА ИГРОКА"),
            command=self.set_mode,
            width=436, height=48, bg=BG,
        )
        self.segmented.pack(padx=PADDING)

    def _build_legend(self):
        self.legend = tk.Canvas(
            self.content, width=436, height=28,
            bg=BG, highlightthickness=0, bd=0,
        )
        self.legend.pack(padx=PADDING, pady=(4, 0))
        self._legend_id = self.legend.create_text(
            0, 14, text="", anchor="w", font=font(9, "bold"), fill=TEXT_MUTED,
        )

    def _build_board(self):
        frame = tk.Canvas(
            self.content, width=BOARD_SIZE, height=BOARD_SIZE,
            bg=BG, highlightthickness=0, bd=0,
        )
        frame.pack(padx=PADDING, pady=(8, 4))
        self.board_canvas = frame
        self.confetti = Confetti(frame)

        outlined_card(frame, 2, 2, BOARD_SIZE - 2, BOARD_SIZE - 2,
                      color="#2B2B2B", accent=ACCENT)

        origin = (BOARD_SIZE - (3 * CELL_SIZE + 2 * CELL_GAP)) / 2
        for position in range(9):
            row, col = divmod(position, 3)
            cell = GameCell(
                frame, position=position, command=self.on_cell_click,
                size=CELL_SIZE, number=position + 1,
            )
            cell.place(
                x=origin + col * (CELL_SIZE + CELL_GAP),
                y=origin + row * (CELL_SIZE + CELL_GAP),
            )
            self.cells.append(cell)

        self.board_hint = tk.Label(
            self.content,
            text="Нажмите на клетку или клавишу с её номером",
            font=font(9), bg=BG, fg=TEXT_MUTED,
        )
        self.board_hint.pack(pady=(2, 0))

    def _build_status(self):
        self.status_canvas = tk.Canvas(
            self.content, width=436, height=64,
            bg=BG, highlightthickness=0, bd=0,
        )
        self.status_canvas.pack(padx=PADDING, pady=(10, 0))
        hline(self.status_canvas, 0, 62, 436, BORDER, 1, tags="pill")
        self._status_title = self.status_canvas.create_text(
            222, 19, text="", fill=TEXT, font=font(16, "bold"),
        )
        self._status_hint = self.status_canvas.create_text(
            222, 44, text="", fill=TEXT_MUTED, font=font(9),
        )

    def _build_controls(self):
        controls = tk.Frame(self.content, bg=BG)
        controls.pack(padx=PADDING, pady=(8, 0))

        self.new_game_button = PillButton(
            controls, "НОВАЯ ИГРА", command=self.reset_game,
            width=210, height=52, primary=True, font_size=13,
        )
        self.new_game_button.pack(side=tk.LEFT, padx=(0, 12))

        self.reset_score_button = PillButton(
            controls, "ОБНУЛИТЬ СЧЁТ", command=self.reset_scores,
            width=214, height=52, fill=BG, outline=BORDER,
            text_color=TEXT_MUTED, font_size=11,
        )
        self.reset_score_button.pack(side=tk.LEFT)

    def _build_footer(self):
        footer = tk.Canvas(
            self.content, width=436, height=38,
            bg=BG, highlightthickness=0, bd=0,
        )
        footer.pack(padx=PADDING, pady=(8, 4))
        dotted_line(footer, 0, 10, 436, 10, BORDER, spacing=9, radius=1.3)
        footer.create_text(
            0, 26, text="R — НОВАЯ ИГРА   ·   ESC — ВЫХОД",
            anchor="w", font=font(8, "bold"), fill=TEXT_MUTED,
        )
        footer.create_text(436, 26, text="→", anchor="e",
                           font=font(13, "bold"), fill=ACCENT)

    def _bind_keys(self):
        for number in range(1, 10):
            self.window.bind(
                str(number), lambda _e, pos=number - 1: self.on_cell_click(pos)
            )
        for index, pos in enumerate(range(9)):
            self.window.bind(
                f"<KP_{index + 1}>", lambda _e, p=pos: self.on_cell_click(p)
            )
        self.window.bind("<r>", lambda _e: self.reset_game())
        self.window.bind("<R>", lambda _e: self.reset_game())
        self.window.bind("<Escape>", lambda _e: self.close())

    # ---------------------------------------------------------- lifecycle

    def close(self):
        self._cancel_jobs()
        self.confetti.stop()
        self.window.destroy()

    def _cancel_jobs(self):
        for job in self._jobs:
            try:
                self.window.after_cancel(job)
            except tk.TclError:
                pass
        self._jobs.clear()
        if self._pulse_job is not None:
            try:
                self.window.after_cancel(self._pulse_job)
            except tk.TclError:
                pass
            self._pulse_job = None

    def _schedule(self, delay, callback):
        job = self.window.after(delay, callback)
        self._jobs.append(job)
        return job

    # -------------------------------------------------------------- game

    def set_mode(self, mode):
        name = MODE_NAMES[mode]
        if name == self.mode and not self.game_over:
            return
        self.segmented.set_index(mode)
        self.mode = name
        self._reset_board_state()
        self._refresh_all()

    def reset_game(self):
        self._reset_board_state()
        self._refresh_all()

    def _reset_board_state(self):
        self._cancel_jobs()
        self.confetti.stop()
        self.game.reset()
        self.current_player = PLAYER_X
        self.game_over = False
        self.ai_thinking = False
        for cell in self.cells:
            cell.set_symbol("")
            cell.set_winning(False)

    def reset_scores(self):
        self._scores[self.mode] = [0, 0, 0]
        self._refresh_score()

    def on_cell_click(self, position):
        if self.game_over or self.ai_thinking:
            return
        if self.game.board[position] != " ":
            return
        if self.mode == "ai" and self.current_player != PLAYER_X:
            return
        self._play(position, self.current_player)

    def _play(self, position, player):
        if not self.game.make_move(position, player):
            return
        self.cells[position].animate_symbol(player)

        if self.game.current_winner:
            self._finish(self.game.current_winner)
            return
        if not self.game.empty_squares():
            self._finish(None)
            return

        self.current_player = PLAYER_O if player == PLAYER_X else PLAYER_X

        if self.mode == "ai" and self.current_player == PLAYER_O:
            self.ai_thinking = True
            self._set_status("ИИ ДУМАЕТ…", "Подождите, бот выбирает клетку", ACCENT)
            self._start_pulse()
            self._schedule(380, self._ai_turn)
        else:
            self._refresh_all()

    def _ai_turn(self):
        self.ai_thinking = False
        self._stop_pulse()
        if self.game_over or self.game.current_winner or not self.game.empty_squares():
            return
        move = AIPlayer.get_move(self.game)
        if move is None:
            return
        self._play(move, PLAYER_O)

    def _finish(self, winner):
        self.game_over = True
        self.ai_thinking = False
        self._cancel_jobs()

        if self.game.winning_line:
            for index in self.game.winning_line:
                self.cells[index].set_winning(True)

        scores = self._scores[self.mode]
        if winner is None:
            scores[1] += 1
            self._refresh_score(1)
            self._set_status("НИЧЬЯ", "Все клетки заняты. Нажмите «Новая игра»", TEXT_MUTED)
        elif self.mode == "ai":
            if winner == PLAYER_X:
                scores[0] += 1
                self._refresh_score(0)
                self._set_status("ВЫ ПОБЕДИЛИ!", "Нажмите «Новая игра», чтобы сыграть ещё", TEXT)
                self._celebrate()
            else:
                scores[2] += 1
                self._refresh_score(2)
                self._set_status("ПОБЕДИЛ ИИ", "Попробуйте ещё раз — нажмите «Новая игра»", ACCENT)
        else:
            index = 0 if winner == PLAYER_X else 2
            scores[index] += 1
            self._refresh_score(index)
            color = TEXT if winner == PLAYER_X else ACCENT
            self._set_status(
                f"ПОБЕДИЛ ИГРОК {winner}",
                "Нажмите «Новая игра», чтобы сыграть ещё", color,
            )
            self._celebrate()

    def _celebrate(self):
        if self.game.winning_line:
            index = self.game.winning_line[1]
            row, col = divmod(index, 3)
            origin = (BOARD_SIZE - (3 * CELL_SIZE + 2 * CELL_GAP)) / 2
            x = origin + col * (CELL_SIZE + CELL_GAP) + CELL_SIZE / 2
            y = origin + row * (CELL_SIZE + CELL_GAP) + CELL_SIZE / 2
            self.confetti.burst(x, y)

    # ----------------------------------------------------------- refresh

    def _refresh_all(self):
        self.segmented.set_index(0 if self.mode == "ai" else 1, animate=False)
        self._refresh_score()
        labels = (
            ("ВЫ", "НИЧЬЯ", "ИИ")
            if self.mode == "ai"
            else ("ИГРОК X", "НИЧЬЯ", "ИГРОК O")
        )
        self.scoreboard.set_labels(labels)
        self.legend.itemconfigure(
            self._legend_id,
            text=(
                "X — ВЫ, ХОДИТЕ ПЕРВЫМИ     O — ИИ"
                if self.mode == "ai"
                else "X — ИГРОК 1, ХОДИТ ПЕРВЫМ     O — ИГРОК 2"
            ),
        )
        self._set_status(*self._status_for_turn())
        self._stop_pulse()

    def _status_for_turn(self):
        if self.game_over:
            return "ИГРА ОКОНЧЕНА", "Нажмите «Новая игра»", TEXT_MUTED
        if self.ai_thinking:
            return "ИИ ДУМАЕТ…", "Подождите, бот выбирает клетку", ACCENT
        if self.mode == "ai":
            return "ВАШ ХОД", "Вы — X. Выберите свободную клетку", X_COLOR
        label = "ИГРОК X" if self.current_player == PLAYER_X else "ИГРОК O"
        color = X_COLOR if self.current_player == PLAYER_X else O_COLOR
        return f"ХОД: {label}", "Выберите свободную клетку", color

    def _refresh_score(self, flash_index=None):
        left, draws, right = self._scores[self.mode]
        self.scoreboard.set_values(left, draws, right)
        if flash_index is not None:
            self.scoreboard.flash(flash_index)

    def _set_status(self, title, hint, color):
        self.board_hint.configure(
            text=(
                "Игра завершена — нажмите «Новая игра»"
                if self.game_over
                else "Нажмите на клетку или клавишу с её номером"
            )
        )
        self.status_canvas.delete("pill", "dot")
        hline(self.status_canvas, 0, 62, 436, BORDER, 1, tags="pill")
        self.status_canvas.create_oval(6, 16, 14, 24,
                                       fill=ACCENT, outline="", width=0, tags="dot")
        dotted_line(self.status_canvas, 430, 20, 430, 20,
                    ACCENT, spacing=4, radius=1.6, tags="dot")
        self.status_canvas.itemconfigure(self._status_title, text=title, fill=TEXT)
        self.status_canvas.itemconfigure(self._status_hint, text=hint, fill=TEXT_MUTED)
        self.status_canvas.tag_raise(self._status_title)
        self.status_canvas.tag_raise(self._status_hint)

    def _start_pulse(self):
        self._stop_pulse()

        def tick():
            items = self.status_canvas.find_withtag("dot")
            if items:
                current = self.status_canvas.itemcget(items[0], "fill")
                self.status_canvas.itemconfigure(
                    items[0], fill=ACCENT_2 if current == ACCENT else ACCENT
                )
            self._pulse_job = self.window.after(240, tick)

        self._pulse_job = self.window.after(240, tick)

    def _stop_pulse(self):
        if self._pulse_job is not None:
            try:
                self.window.after_cancel(self._pulse_job)
            except tk.TclError:
                pass
            self._pulse_job = None

    def run(self):
        self.window.mainloop()
