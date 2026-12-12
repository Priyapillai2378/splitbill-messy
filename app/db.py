from contextlib import closing
import sqlite3

from app.config import database_path
from app.models import expense_payload, group_payload

_SCHEMA = (
    """CREATE TABLE IF NOT EXISTS groups (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS members (
        group_id INTEGER NOT NULL,
        name TEXT NOT NULL,
        position INTEGER NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS expenses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        group_id INTEGER NOT NULL,
        payer TEXT NOT NULL,
        amount TEXT NOT NULL,
        description TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS expense_shares (
        expense_id INTEGER NOT NULL,
        name TEXT NOT NULL,
        position INTEGER NOT NULL
    )""",
)


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(database_path())
    conn.row_factory = sqlite3.Row
    for statement in _SCHEMA:
        conn.execute(statement)
    return conn


def insert_group(name: str, participants: list[str]) -> int:
    with closing(get_conn()) as conn:
        cursor = conn.execute("INSERT INTO groups (name) VALUES (?)", (name,))
        group_id = cursor.lastrowid
        rows = [(group_id, person, idx) for idx, person in enumerate(participants)]
        conn.executemany(
            "INSERT INTO members (group_id, name, position) VALUES (?, ?, ?)",
            rows,
        )
        conn.commit()
        return group_id


def get_group(group_id: int) -> dict | None:
    with closing(get_conn()) as conn:
        row = conn.execute(
            "SELECT id, name FROM groups WHERE id = ?",
            (group_id,),
        ).fetchone()
        if row is None:
            return None
        members = conn.execute(
            "SELECT name FROM members WHERE group_id = ? ORDER BY position",
            (group_id,),
        ).fetchall()
        return group_payload(row["id"], row["name"], [m["name"] for m in members])


def insert_expense(
    group_id: int,
    payer: str,
    amount: str,
    description: str,
    participants: list[str],
) -> int:
    with closing(get_conn()) as conn:
        cursor = conn.execute(
            "INSERT INTO expenses (group_id, payer, amount, description) VALUES (?, ?, ?, ?)",
            (group_id, payer, amount, description),
        )
        expense_id = cursor.lastrowid
        rows = [(expense_id, person, idx) for idx, person in enumerate(participants)]
        conn.executemany(
            "INSERT INTO expense_shares (expense_id, name, position) VALUES (?, ?, ?)",
            rows,
        )
        conn.commit()
        return expense_id


def list_expenses(group_id: int) -> list[dict]:
    with closing(get_conn()) as conn:
        rows = conn.execute(
            "SELECT id, payer, amount, description FROM expenses "
            "WHERE group_id = ? ORDER BY id",
            (group_id,),
        ).fetchall()
        expenses = []
        for row in rows:
            shares = conn.execute(
                "SELECT name FROM expense_shares WHERE expense_id = ? ORDER BY position",
                (row["id"],),
            ).fetchall()
            expenses.append(
                expense_payload(
                    row["id"],
                    row["payer"],
                    row["amount"],
                    row["description"],
                    [share["name"] for share in shares],
                )
            )
        return expenses
