"""Database helpers for the temp mail application."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from typing import Optional, TypeAlias

DB_NAME = "emails.db"

AccountRow: TypeAlias = tuple[int, str, str]
MessageRow: TypeAlias = tuple[int, str, str, str, str, str, int]


def get_connection() -> sqlite3.Connection:
    """Create a SQLite connection."""
    return sqlite3.connect(DB_NAME)


def initialize_database() -> None:
    """Create the required database tables if they do not exist."""
    with get_connection() as connection:
        cursor = connection.cursor()

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                account_id INTEGER NOT NULL,
                message_id TEXT UNIQUE NOT NULL,
                from_address TEXT,
                subject TEXT,
                created_at TEXT,
                text TEXT,
                favorite INTEGER DEFAULT 0,
                FOREIGN KEY(account_id) REFERENCES accounts(id)
            )
            """
        )

        connection.commit()


def add_account(email: str, password: str) -> Optional[int]:
    """Insert a new account and return its local database id."""
    created_at = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:
        cursor = connection.cursor()

        try:
            cursor.execute(
                "INSERT INTO accounts (email, password, created_at) "
                "VALUES (?, ?, ?)",
                (email, password, created_at),
            )
            connection.commit()
            return cursor.lastrowid
        except sqlite3.IntegrityError:
            return None


def get_accounts() -> list[AccountRow]:
    """Return all saved accounts."""
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("SELECT id, email, password FROM accounts")
        return cursor.fetchall()


def get_account_by_id(account_id: int) -> Optional[AccountRow]:
    """Return a single account by id."""
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT id, email, password FROM accounts WHERE id = ?",
            (account_id,),
        )
        return cursor.fetchone()


def delete_account(account_id: int) -> None:
    """Delete an account and all of its saved messages."""
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("DELETE FROM messages WHERE account_id = ?", (account_id,))
        cursor.execute("DELETE FROM accounts WHERE id = ?", (account_id,))
        connection.commit()


def add_message(
    account_id: int,
    message_id: str,
    from_address: str,
    subject: str,
    created_at: str,
    text: str,
) -> None:
    """Insert a message if it is not already stored."""
    with get_connection() as connection:
        cursor = connection.cursor()

        try:
            cursor.execute(
                """
                INSERT INTO messages (
                    account_id,
                    message_id,
                    from_address,
                    subject,
                    created_at,
                    text
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (account_id, message_id, from_address, subject, created_at, text),
            )
            connection.commit()
        except sqlite3.IntegrityError:
            return


def get_messages(account_id: int) -> list[MessageRow]:
    """Return saved messages for an account ordered by creation date."""
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT id, message_id, from_address, subject, created_at, text, favorite
            FROM messages
            WHERE account_id = ?
            ORDER BY datetime(created_at) DESC
            """,
            (account_id,),
        )
        return cursor.fetchall()


def get_message_account_id(message_id: str) -> Optional[int]:
    """Return the account id that owns the message."""
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT account_id FROM messages WHERE message_id = ?",
            (message_id,),
        )
        result = cursor.fetchone()
        return result[0] if result else None


def delete_message(message_id: str) -> None:
    """Delete a message by its remote id."""
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("DELETE FROM messages WHERE message_id = ?", (message_id,))
        connection.commit()


def toggle_favorite(message_id: str, favorite: bool) -> None:
    """Update the favorite flag for a message."""
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            "UPDATE messages SET favorite = ? WHERE message_id = ?",
            (int(favorite), message_id),
        )
        connection.commit()