"""API do quadro kanban + servidor dos arquivos estáticos do frontend.

Para rodar tudo com um único comando (a partir da raiz do repositório):

    python backend/main.py
"""
import os
import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import Depends, FastAPI, HTTPException, Query, Response, status
from fastapi.staticfiles import StaticFiles

from db import STATUSES, connect, get_conn, init_db
from schemas import Stats, Task, TaskCreate, TaskMove, TaskUpdate
from seed import seed

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

NOW = "strftime('%Y-%m-%dT%H:%M:%fZ', 'now')"


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    # Primeira execução: banco vazio recebe os dados de exemplo.
    # KANBAN_AUTOSEED=0 desliga (usado nos testes).
    if os.environ.get("KANBAN_AUTOSEED", "1") != "0":
        conn = connect()
        try:
            seed(conn)
        finally:
            conn.close()
    yield


app = FastAPI(title="Kanban Demo", version="1.0.0", lifespan=lifespan)


# --------------------------------------------------------------------------- helpers
def _get_or_404(conn: sqlite3.Connection, task_id: int) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Tarefa não encontrada")
    return row


def _write_order(conn: sqlite3.Connection, column: str, ids: list[int]) -> None:
    """Regrava as posições 0..n-1 de uma coluna, na ordem recebida."""
    for pos, tid in enumerate(ids):
        conn.execute(
            "UPDATE tasks SET status = ?, position = ? WHERE id = ?", (column, pos, tid)
        )


def _column_ids(conn: sqlite3.Connection, column: str, exclude: int | None = None) -> list[int]:
    rows = conn.execute(
        "SELECT id FROM tasks WHERE status = ? AND id IS NOT ? ORDER BY position, id",
        (column, exclude),
    )
    return [r["id"] for r in rows]


# --------------------------------------------------------------------------- rotas
@app.get("/api/tasks", response_model=list[Task])
def list_tasks(
    assignee: str | None = Query(None, description="Filtra pelo responsável"),
    conn: sqlite3.Connection = Depends(get_conn),
):
    sql, params = "SELECT * FROM tasks", ()
    if assignee:
        sql, params = sql + " WHERE assignee = ?", (assignee,)
    rows = conn.execute(sql + " ORDER BY position, id", params).fetchall()
    return [dict(r) for r in rows]


@app.get("/api/assignees", response_model=list[str])
def list_assignees(conn: sqlite3.Connection = Depends(get_conn)):
    rows = conn.execute("SELECT DISTINCT assignee FROM tasks ORDER BY assignee COLLATE NOCASE")
    return [r["assignee"] for r in rows]


@app.get("/api/stats", response_model=Stats)
def get_stats(
    assignee: str | None = Query(None, description="Filtra pelo responsável"),
    conn: sqlite3.Connection = Depends(get_conn),
):
    sql, params = "SELECT status, COUNT(*) AS n FROM tasks", ()
    if assignee:
        sql, params = sql + " WHERE assignee = ?", (assignee,)
    counts = {s: 0 for s in STATUSES}
    for row in conn.execute(sql + " GROUP BY status", params):
        counts[row["status"]] = row["n"]
    return Stats(**counts, total=sum(counts.values()))


@app.post("/api/tasks", response_model=Task, status_code=status.HTTP_201_CREATED)
def create_task(body: TaskCreate, conn: sqlite3.Connection = Depends(get_conn)):
    position = len(_column_ids(conn, body.status))  # entra no fim da coluna
    cur = conn.execute(
        "INSERT INTO tasks (title, description, assignee, status, position) VALUES (?, ?, ?, ?, ?)",
        (body.title, body.description, body.assignee, body.status, position),
    )
    return dict(_get_or_404(conn, cur.lastrowid))


@app.get("/api/tasks/{task_id}", response_model=Task)
def get_task(task_id: int, conn: sqlite3.Connection = Depends(get_conn)):
    return dict(_get_or_404(conn, task_id))


@app.put("/api/tasks/{task_id}", response_model=Task)
def update_task(task_id: int, body: TaskUpdate, conn: sqlite3.Connection = Depends(get_conn)):
    _get_or_404(conn, task_id)
    conn.execute(
        f"UPDATE tasks SET title = ?, description = ?, assignee = ?, updated_at = {NOW} WHERE id = ?",
        (body.title, body.description, body.assignee, task_id),
    )
    return dict(_get_or_404(conn, task_id))


@app.patch("/api/tasks/{task_id}/move", response_model=Task)
def move_task(task_id: int, body: TaskMove, conn: sqlite3.Connection = Depends(get_conn)):
    """Move a tarefa para (status, position) e reordena as colunas afetadas."""
    old_status = _get_or_404(conn, task_id)["status"]

    target = _column_ids(conn, body.status, exclude=task_id)
    target.insert(min(body.position, len(target)), task_id)
    _write_order(conn, body.status, target)

    if old_status != body.status:
        _write_order(conn, old_status, _column_ids(conn, old_status))
    conn.execute(f"UPDATE tasks SET updated_at = {NOW} WHERE id = ?", (task_id,))
    return dict(_get_or_404(conn, task_id))


@app.delete("/api/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int, conn: sqlite3.Connection = Depends(get_conn)):
    old_status = _get_or_404(conn, task_id)["status"]
    conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    _write_order(conn, old_status, _column_ids(conn, old_status))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# Frontend estático: deve ser montado por último, para não esconder as rotas /api.
FRONTEND_DIR.mkdir(exist_ok=True)
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")


if __name__ == "__main__":
    uvicorn.run(
        app,
        host=os.environ.get("KANBAN_HOST", "127.0.0.1"),
        port=int(os.environ.get("KANBAN_PORT", "8000")),
    )
