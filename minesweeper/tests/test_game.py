"""Тесты логики и базы данных (без запуска GUI).

Запуск:  python -m unittest discover -s tests -v
"""

from __future__ import annotations

import random
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from game.board import Board, GameState  # noqa: E402
from game.constants import (  # noqa: E402
    THEME_DARK,
    THEME_LIGHT,
    Colors,
    apply_theme,
)
from game.database import (  # noqa: E402
    Database,
    hash_password,
    verify_password,
)


class BoardTest(unittest.TestCase):
    def make_board(self, width=8, height=8, mines=10, seed=1) -> Board:
        return Board(width, height, mines, rng=random.Random(seed))

    def test_first_click_is_always_safe(self):
        for seed in range(25):
            board = Board(8, 8, 10, rng=random.Random(seed))
            board.reveal(0, 0)
            self.assertIsNot(board.state, GameState.LOST)

    def test_first_click_never_touches_mine_neighbourhood(self):
        board = self.make_board(mines=20)
        board.reveal(4, 4)
        for x, y in {(4, 4), *board.iter_neighbors(4, 4)}:
            self.assertFalse(board.grid[y][x].is_mine)

    def test_exact_mine_count(self):
        board = self.make_board(width=16, height=16, mines=40)
        board.reveal(0, 0)
        self.assertEqual(len(list(board.mines())), 40)

    def test_neighbor_numbers_are_correct(self):
        board = self.make_board()
        board.reveal(3, 3)
        for y in range(board.height):
            for x in range(board.width):
                cell = board.grid[y][x]
                if cell.is_mine:
                    continue
                expected = sum(board.grid[ny][nx].is_mine for nx, ny in board.iter_neighbors(x, y))
                self.assertEqual(cell.neighbor_mines, expected)

    def test_flood_fill_opens_whole_empty_region_without_recursion_error(self):
        board = Board(30, 30, 5, rng=random.Random(7))
        board.reveal(0, 0)
        self.assertGreater(board.revealed_count, 100)

    def test_flag_blocks_reveal_and_can_be_toggled(self):
        board = self.make_board()
        self.assertTrue(board.toggle_flag(2, 2))
        self.assertEqual(board.mines_remaining, 9)
        board.reveal(2, 2)
        self.assertFalse(board.grid[2][2].is_revealed)
        self.assertTrue(board.toggle_flag(2, 2))
        self.assertEqual(board.mines_remaining, 10)

    def test_win_when_all_safe_cells_revealed(self):
        board = Board(3, 3, 1, rng=random.Random(3))
        board.reveal(0, 0)
        mine = next(board.mines())
        for y in range(3):
            for x in range(3):
                if (x, y) != mine:
                    board.reveal(x, y)
        self.assertIs(board.state, GameState.WON)
        self.assertTrue(board.won and board.game_over)

    def test_losing_sets_state_and_hit_cell(self):
        board = self.make_board()
        board.reveal(3, 3)
        mine_x, mine_y = next(board.mines())
        board.reveal(mine_x, mine_y)
        self.assertIs(board.state, GameState.LOST)
        self.assertEqual(board.hit_cell, (mine_x, mine_y))
        # После проигрыша клики игнорируются.
        self.assertEqual(board.reveal(0, 0), set())

    def test_chord_opens_neighbors_when_flags_match(self):
        board = Board(9, 9, 10, rng=random.Random(11))
        board.reveal(4, 4)

        numbered = next(
            (x, y)
            for y in range(9)
            for x in range(9)
            if board.grid[y][x].is_revealed and board.grid[y][x].neighbor_mines
        )
        x, y = numbered
        # Без флагов chord ничего не делает.
        self.assertEqual(board.chord(x, y), set())

        for nx, ny in board.iter_neighbors(x, y):
            if board.grid[ny][nx].is_mine:
                self.assertTrue(board.toggle_flag(nx, ny))

        board.chord(x, y)
        self.assertNotEqual(board.state, GameState.LOST)
        for nx, ny in board.iter_neighbors(x, y):
            if not board.grid[ny][nx].is_mine:
                self.assertTrue(board.grid[ny][nx].is_revealed)

    def test_flag_cannot_be_placed_on_revealed_cell(self):
        board = self.make_board()
        board.reveal(0, 0)
        revealed = next(
            (x, y)
            for y in range(board.height)
            for x in range(board.width)
            if board.grid[y][x].is_revealed
        )
        self.assertFalse(board.toggle_flag(*revealed))

    def test_invalid_parameters_rejected(self):
        with self.assertRaises(ValueError):
            Board(1, 1, 1)
        with self.assertRaises(ValueError):
            Board(4, 4, 0)
        with self.assertRaises(ValueError):
            Board(4, 4, 16)

    def test_reset_clears_board(self):
        board = self.make_board()
        board.reveal(0, 0)
        board.reset()
        self.assertIs(board.state, GameState.PLAYING)
        self.assertEqual(board.revealed_count, 0)
        self.assertEqual(len(list(board.mines())), 0)


class ThemeTest(unittest.TestCase):
    def test_palettes_switch_and_restore(self):
        dark_bg = Colors.BACKGROUND
        dark_number = Colors.NUMBERS[2]
        try:
            apply_theme(THEME_LIGHT)
            self.assertEqual(Colors.BACKGROUND, "#F4F1EC")
            self.assertEqual(Colors.NUMBERS[2], "#2E7D32")
            apply_theme(THEME_DARK)
            self.assertEqual(Colors.BACKGROUND, dark_bg)
            self.assertEqual(Colors.NUMBERS[2], dark_number)
        finally:
            apply_theme(THEME_DARK)


class PasswordTest(unittest.TestCase):
    def test_hash_roundtrip(self):
        stored = hash_password("secret123")
        self.assertTrue(stored.startswith("scrypt$"))
        self.assertTrue(verify_password("secret123", stored))
        self.assertFalse(verify_password("secret124", stored))

    def test_legacy_plaintext_is_accepted(self):
        self.assertTrue(verify_password("old", "old"))
        self.assertFalse(verify_password("new", "old"))


class DatabaseTest(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.path = Path(self.tempdir.name) / "test.db"
        self.db = Database(self.path)

    def tearDown(self):
        self.tempdir.cleanup()

    def test_register_and_login(self):
        user = self.db.add_user("player1", "password1")
        self.assertIsNotNone(user)
        assert user is not None
        self.assertEqual(self.db.verify_user("player1", "password1").id, user.id)
        self.assertIsNone(self.db.verify_user("player1", "wrong"))
        self.assertIsNone(self.db.verify_user("ghost", "password1"))

    def test_duplicate_username_is_rejected_case_insensitively(self):
        self.assertIsNotNone(self.db.add_user("Player", "password1"))
        self.assertIsNone(self.db.add_user("player", "password1"))

    def test_local_user_is_created_without_password(self):
        first = self.db.get_or_create_local_user("ИГРОК")
        second = self.db.get_or_create_local_user("ИГРОК")
        self.assertEqual(first.id, second.id)
        self.assertEqual(first.username, "ИГРОК")
        self.assertIsNone(self.db.verify_user("ИГРОК", ""))

    def test_scores_are_sorted_and_best_per_player(self):
        alice = self.db.add_user("alice", "password1")
        bob = self.db.add_user("bob", "password1")
        assert alice and bob
        for seconds in (120, 45, 90):
            self.db.add_score(alice.id, seconds, difficulty="beginner", width=8, height=8, mines=10)
        self.db.add_score(bob.id, 60, difficulty="beginner", width=8, height=8, mines=10)

        top = self.db.get_top_scores(board_size="8x8")
        self.assertEqual([entry.username for entry in top], ["alice", "bob"])
        self.assertEqual(top[0].seconds, 45)
        self.assertEqual(self.db.best_time(alice.id, "8x8"), 45)

    def test_scores_are_filtered_by_board_size(self):
        alice = self.db.add_user("alice", "password1")
        assert alice
        self.db.add_score(alice.id, 30, difficulty="expert", width=16, height=16, mines=40)
        self.assertEqual(self.db.get_top_scores(board_size="8x8"), [])
        self.assertEqual(len(self.db.get_top_scores(board_size="16x16")), 1)

    def test_reopening_database_keeps_data(self):
        user = self.db.add_user("alice", "password1")
        assert user
        self.db.add_score(user.id, 10, difficulty="beginner", width=8, height=8, mines=10)
        reopened = Database(self.path)
        self.assertEqual(len(reopened.get_top_scores()), 1)


class LegacyMigrationTest(unittest.TestCase):
    """База старой версии проекта (пароль открытым текстом, другая схема)."""

    def test_old_schema_is_migrated(self):
        import sqlite3

        with tempfile.TemporaryDirectory() as tempdir:
            path = Path(tempdir) / "legacy.db"
            with sqlite3.connect(path) as conn:
                conn.execute(
                    "CREATE TABLE users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE NOT NULL,"
                    " password TEXT NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)"
                )
                conn.execute(
                    "CREATE TABLE scores (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER,"
                    " time INTEGER NOT NULL, mines INTEGER NOT NULL, board_size TEXT NOT NULL,"
                    " created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)"
                )
                conn.execute("INSERT INTO users (username, password) VALUES ('old', 'plain')")
                conn.execute(
                    "INSERT INTO scores (user_id, time, mines, board_size) VALUES (1, 42, 10, '8x8')"
                )
                conn.commit()

            db = Database(path)
            user = db.verify_user("old", "plain")
            self.assertIsNotNone(user, "старый пароль должен продолжать работать")
            assert user is not None
            top = db.get_top_scores(board_size="8x8")
            self.assertEqual(len(top), 1)
            self.assertEqual(top[0].seconds, 42)

            # После первого входа пароль перехеширован.
            import sqlite3 as sql

            with sql.connect(path) as conn:
                stored = conn.execute("SELECT password_hash FROM users").fetchone()[0]
            self.assertTrue(stored.startswith("scrypt$"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
