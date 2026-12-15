"""Testes do seed de exemplo."""
import db
import seed


def run_seed(**kwargs):
    conn = db.connect()
    try:
        return seed.seed(conn, **kwargs)
    finally:
        conn.close()


def test_seed_populates_empty_database(client):
    assert run_seed() == len(seed.TASKS)
    stats = client.get("/api/stats").json()
    assert stats["total"] == len(seed.TASKS)
    assert stats["a_fazer"] > 0 and stats["em_andamento"] > 0 and stats["concluida"] > 0


def test_seed_uses_only_known_team_members(client):
    run_seed()
    assert set(client.get("/api/assignees").json()) <= set(seed.TEAM)


def test_seed_positions_are_contiguous_per_column(client):
    run_seed()
    tasks = client.get("/api/tasks").json()
    for status in ("a_fazer", "em_andamento", "concluida"):
        assert sorted(t["position"] for t in tasks if t["status"] == status) == list(
            range(sum(t["status"] == status for t in tasks))
        )


def test_seed_never_overwrites_existing_data(client):
    client.post("/api/tasks", json={"title": "Minha tarefa", "assignee": "Ana Souza"})
    assert run_seed() == 0
    assert client.get("/api/stats").json()["total"] == 1


def test_seed_reset_replaces_everything(client):
    client.post("/api/tasks", json={"title": "Minha tarefa", "assignee": "Ana Souza"})
    assert run_seed(reset=True) == len(seed.TASKS)
    titles = {t["title"] for t in client.get("/api/tasks").json()}
    assert "Minha tarefa" not in titles
