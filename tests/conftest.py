"""Configuração dos testes: usa um banco SQLite temporário, nunca o real."""
import os
import sys
import tempfile
from pathlib import Path

# Precisa acontecer ANTES de importar db/main, que leem KANBAN_DB na importação.
os.environ["KANBAN_DB"] = str(Path(tempfile.mkdtemp(prefix="kanban-test-")) / "test.db")
os.environ["KANBAN_AUTOSEED"] = "0"  # os testes começam com a tabela vazia
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import db  # noqa: E402
import main  # noqa: E402


@pytest.fixture
def client():
    """Cliente HTTP com tabela limpa a cada teste."""
    with TestClient(main.app) as c:  # o `with` executa o lifespan (cria o schema)
        yield c
    conn = db.connect()
    try:
        conn.execute("DELETE FROM tasks")
        conn.commit()
    finally:
        conn.close()
