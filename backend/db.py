"""Acesso ao SQLite: conexão por requisição e criação do schema."""
import os
import sqlite3
from collections.abc import Iterator
from pathlib import Path

# O caminho pode ser trocado com a variável KANBAN_DB (útil em testes).
DB_PATH = Path(os.environ.get("KANBAN_DB", Path(__file__).with_name("kanban.db")))

STATUSES = ("a_fazer", "em_andamento", "concluida")

SCHEMA = """
CREATE TABLE IF NOT EXISTS tasks (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT    NOT NULL,
    description TEXT    NOT NULL DEFAULT '',
    assignee    TEXT    NOT NULL,
    status      TEXT    NOT NULL DEFAULT 'a_fazer'
                CHECK (status IN ('a_fazer', 'em_andamento', 'concluida')),
    position    INTEGER NOT NULL DEFAULT 0,
    created_at  TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at  TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);
CREATE INDEX IF NOT EXISTS idx_tasks_status_position ON tasks (status, position);
CREATE INDEX IF NOT EXISTS idx_tasks_assignee ON tasks (assignee);
"""


def connect() -> sqlite3.Connection:
    # O FastAPI pode abrir a conexão (dependência) e usá-la (rota) em threads diferentes.
    # É seguro: cada requisição tem a sua própria conexão, usada por uma etapa de cada vez.
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    conn = connect()
    try:
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()


def get_conn() -> Iterator[sqlite3.Connection]:
    """Dependência do FastAPI: abre uma conexão por requisição e confirma/desfaz."""
    conn = connect()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
