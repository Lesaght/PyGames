"""Хранилище данных: пользователи и рекорды (SQLite, стандартная библиотека)."""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Final

#: База лежит рядом с проектом, а не рядом с текущим каталогом запуска.
PROJECT_ROOT: Final = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH: Final = PROJECT_ROOT / "game_data.db"

#: Параметры scrypt (память ~16 МБ на проверку).
_SCRYPT_N: Final = 2**14
_SCRYPT_R: Final = 8
_SCRYPT_P: Final = 1
_SCRYPT_DKLEN: Final = 32
_SCRYPT_PREFIX: Final = "scrypt"

DEFAULT_LOCAL_USER: Final = "ИГРОК"
MAX_LOCAL_USERNAME: Final = 20

_USERS_SQL: Final = """
    CREATE TABLE IF NOT EXISTS {table} (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL COLLATE NOCASE UNIQUE,
        password_hash TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )
"""

_SCORES_SQL: Final = """
    CREATE TABLE IF NOT EXISTS {table} (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        time_seconds INTEGER NOT NULL CHECK (time_seconds > 0),
        difficulty TEXT NOT NULL DEFAULT 'custom',
        board_size TEXT NOT NULL,
        mines INTEGER NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )
"""


@dataclass(frozen=True, slots=True)
class User:
    id: int
    username: str


@dataclass(frozen=True, slots=True)
class LeaderboardEntry:
    username: str
    seconds: int
    played_at: str


class DatabaseError(RuntimeError):
    """Ошибка работы с базой данных."""


# ----------------------------------------------------------------------
# Пароли
# ----------------------------------------------------------------------
def hash_password(password: str) -> str:
    """Вернуть строку вида ``scrypt$n$r$p$<salt>$<hash>``."""
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=_SCRYPT_N,
        r=_SCRYPT_R,
        p=_SCRYPT_P,
        dklen=_SCRYPT_DKLEN,
    )
    return (
        f"{_SCRYPT_PREFIX}${_SCRYPT_N}${_SCRYPT_R}${_SCRYPT_P}"
        f"${salt.hex()}${digest.hex()}"
    )


def verify_password(password: str, stored: str) -> bool:
    """Проверить пароль. Поддерживает хеш scrypt и старый открытый текст."""
    if not stored.startswith(f"{_SCRYPT_PREFIX}$"):
        # Совместимость с базой старой версии (пароль лежал открытым текстом).
        return hmac.compare_digest(stored, password)

    try:
        _, n, r, p, salt_hex, hash_hex = stored.split("$")
        digest = hashlib.scrypt(
            password.encode("utf-8"),
            salt=bytes.fromhex(salt_hex),
            n=int(n),
            r=int(r),
            p=int(p),
            dklen=len(hash_hex) // 2,
        )
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(digest.hex(), hash_hex)


# ----------------------------------------------------------------------
# База
# ----------------------------------------------------------------------
class Database:
    def __init__(self, db_path: str | os.PathLike[str] | None = None) -> None:
        env_path = os.environ.get("MINESWEEPER_DB")
        resolved = Path(db_path or env_path or DEFAULT_DB_PATH).expanduser()
        self.db_path = resolved
        resolved.parent.mkdir(parents=True, exist_ok=True)
        self._migrate()

    # -- низкий уровень -------------------------------------------------
    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.db_path, timeout=5.0)
        connection.row_factory = sqlite3.Row
        try:
            connection.execute("PRAGMA foreign_keys = ON")
            yield connection
            connection.commit()
        except sqlite3.Error as error:
            connection.rollback()
            raise DatabaseError(str(error)) from error
        finally:
            connection.close()

    def _migrate(self) -> None:
        """Создать схему и привести базу старой версии проекта к новой."""
        with self._connect() as conn:
            conn.execute("PRAGMA foreign_keys = OFF")
            conn.execute(_USERS_SQL.format(table="users"))
            conn.execute(_SCORES_SQL.format(table="scores"))

            self._migrate_users(conn)
            self._migrate_scores(conn)

            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_scores_board_time "
                "ON scores(board_size, time_seconds)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_scores_user ON scores(user_id)"
            )
            conn.execute("PRAGMA foreign_keys = ON")

    @staticmethod
    def _columns(conn: sqlite3.Connection, table: str) -> set[str]:
        return {row["name"] for row in conn.execute(f"PRAGMA table_info({table})")}

    def _migrate_users(self, conn: sqlite3.Connection) -> None:
        """Старая версия хранила пароль открытым текстом в колонке ``password``."""
        columns = self._columns(conn, "users")
        if "password" not in columns or "password_hash" in columns:
            return

        legacy_rows = conn.execute(
            "SELECT id, username, password, created_at FROM users"
        ).fetchall()

        conn.execute("DROP TABLE IF EXISTS users_new")
        conn.execute(_USERS_SQL.format(table="users_new"))
        conn.executemany(
            "INSERT INTO users_new (id, username, password_hash, created_at) "
            "VALUES (?, ?, ?, ?)",
            [
                (row["id"], row["username"], row["password"], row["created_at"])
                for row in legacy_rows
            ],
        )
        conn.execute("DROP TABLE users")
        conn.execute("ALTER TABLE users_new RENAME TO users")

    def _migrate_scores(self, conn: sqlite3.Connection) -> None:
        """Старая версия: колонка ``time`` и никакого уровня сложности."""
        columns = self._columns(conn, "scores")
        if "time" not in columns or "time_seconds" in columns:
            if "difficulty" not in columns:
                conn.execute(
                    "ALTER TABLE scores ADD COLUMN difficulty TEXT NOT NULL DEFAULT 'custom'"
                )
            return

        legacy_rows = conn.execute(
            "SELECT id, user_id, time, mines, board_size, created_at FROM scores"
        ).fetchall()

        conn.execute("DROP TABLE IF EXISTS scores_new")
        conn.execute(_SCORES_SQL.format(table="scores_new"))
        conn.executemany(
            "INSERT INTO scores_new "
            "(id, user_id, time_seconds, difficulty, board_size, mines, created_at) "
            "VALUES (?, ?, ?, 'custom', ?, ?, ?)",
            [
                (
                    row["id"],
                    row["user_id"],
                    max(1, row["time"]),
                    row["board_size"],
                    row["mines"],
                    row["created_at"],
                )
                for row in legacy_rows
                if row["user_id"] is not None
            ],
        )
        conn.execute("DROP TABLE scores")
        conn.execute("ALTER TABLE scores_new RENAME TO scores")

    # -- пользователи ---------------------------------------------------
    def add_user(self, username: str, password: str) -> User | None:
        """Создать пользователя. ``None``, если имя уже занято."""
        username = username.strip()
        if not username:
            return None
        try:
            with self._connect() as conn:
                cursor = conn.execute(
                    "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                    (username, hash_password(password)),
                )
                user_id = cursor.lastrowid
        except DatabaseError:
            return None
        return User(id=int(user_id or 0), username=username)

    def verify_user(self, username: str, password: str) -> User | None:
        """Проверить логин/пароль."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT id, username, password_hash FROM users WHERE username = ?",
                (username.strip(),),
            ).fetchone()

            if row is None or not verify_password(password, row["password_hash"]):
                return None

            if not row["password_hash"].startswith(f"{_SCRYPT_PREFIX}$"):
                # Тихо обновляем старый открытый пароль на хеш.
                conn.execute(
                    "UPDATE users SET password_hash = ? WHERE id = ?",
                    (hash_password(password), row["id"]),
                )
            return User(id=int(row["id"]), username=str(row["username"]))

    def get_or_create_local_user(self, username: str) -> User:
        """Локальный игрок без пароля (для запуска без авторизации)."""
        username = username.strip()[:MAX_LOCAL_USERNAME] or DEFAULT_LOCAL_USER
        with self._connect() as conn:
            row = conn.execute(
                "SELECT id, username FROM users WHERE username = ?", (username,)
            ).fetchone()
            if row is not None:
                return User(id=int(row["id"]), username=str(row["username"]))

            cursor = conn.execute(
                "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                (username, hash_password(secrets.token_urlsafe(24))),
            )
            return User(id=int(cursor.lastrowid or 0), username=username)

    # -- результаты -----------------------------------------------------
    def add_score(
        self,
        user_id: int,
        seconds: int,
        *,
        difficulty: str = "custom",
        width: int,
        height: int,
        mines: int,
    ) -> None:
        if seconds <= 0:
            seconds = 1
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO scores (user_id, time_seconds, difficulty, board_size, mines) "
                "VALUES (?, ?, ?, ?, ?)",
                (user_id, seconds, difficulty, f"{width}x{height}", mines),
            )

    def get_top_scores(
        self,
        *,
        board_size: str | None = None,
        limit: int = 10,
    ) -> list[LeaderboardEntry]:
        """Лучшее время каждого игрока."""
        query = """
            SELECT u.username AS username,
                   MIN(s.time_seconds) AS best_time,
                   MAX(s.created_at) AS last_played
            FROM scores AS s
            JOIN users AS u ON u.id = s.user_id
        """
        params: list[object] = []
        if board_size is not None:
            query += " WHERE s.board_size = ?"
            params.append(board_size)
        query += """
            GROUP BY s.user_id, u.username
            ORDER BY best_time ASC, u.username COLLATE NOCASE ASC
            LIMIT ?
        """
        params.append(limit)

        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()

        return [
            LeaderboardEntry(
                username=str(row["username"]),
                seconds=int(row["best_time"]),
                played_at=str(row["last_played"]),
            )
            for row in rows
        ]

    def best_time(self, user_id: int, board_size: str) -> int | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT MIN(time_seconds) AS best FROM scores "
                "WHERE user_id = ? AND board_size = ?",
                (user_id, board_size),
            ).fetchone()
        return int(row["best"]) if row and row["best"] is not None else None
