"""Testes da API do kanban (rodar na raiz: python -m pytest tests)."""
import pytest


def make(client, title, assignee="Ana", status="a_fazer", **extra):
    r = client.post("/api/tasks", json={"title": title, "assignee": assignee, "status": status, **extra})
    assert r.status_code == 201, r.text
    return r.json()


def column(client, status):
    """Títulos de uma coluna, na ordem de exibição."""
    tasks = client.get("/api/tasks").json()
    return [t["title"] for t in sorted(tasks, key=lambda t: t["position"]) if t["status"] == status]


def positions(client, status):
    return [t["position"] for t in client.get("/api/tasks").json() if t["status"] == status]


# --- criação e leitura ---------------------------------------------------------
def test_stats_empty(client):
    assert client.get("/api/stats").json() == {"a_fazer": 0, "em_andamento": 0, "concluida": 0, "total": 0}


def test_create_appends_to_end_of_column(client):
    for title in "ABC":
        make(client, title)
    assert column(client, "a_fazer") == ["A", "B", "C"]
    assert positions(client, "a_fazer") == [0, 1, 2]


def test_create_trims_and_defaults(client):
    task = make(client, "  Revisar PR  ", assignee=" Bia ")
    assert task["title"] == "Revisar PR"
    assert task["assignee"] == "Bia"
    assert task["status"] == "a_fazer"
    assert task["description"] == ""


def test_get_one(client):
    task = make(client, "A")
    assert client.get(f"/api/tasks/{task['id']}").json()["title"] == "A"


# --- edição --------------------------------------------------------------------
def test_update_changes_content_but_not_status(client):
    task = make(client, "A", status="em_andamento")
    r = client.put(f"/api/tasks/{task['id']}", json={"title": "A2", "description": "d", "assignee": "Caio"})
    assert r.status_code == 200
    body = r.json()
    assert (body["title"], body["description"], body["assignee"]) == ("A2", "d", "Caio")
    assert body["status"] == "em_andamento"


# --- mover (arrastar e soltar) -------------------------------------------------
def test_move_to_other_column_renumbers_both(client):
    a, b, c = (make(client, t) for t in "ABC")
    d = make(client, "D", status="em_andamento")

    r = client.patch(f"/api/tasks/{b['id']}/move", json={"status": "em_andamento", "position": 0})
    assert r.status_code == 200
    assert (r.json()["status"], r.json()["position"]) == ("em_andamento", 0)

    assert column(client, "em_andamento") == ["B", "D"]
    assert column(client, "a_fazer") == ["A", "C"]
    assert positions(client, "a_fazer") == [0, 1]
    assert positions(client, "em_andamento") == [0, 1]
    assert d["id"] and a["id"] and c["id"]


def test_move_within_column_and_clamps_position(client):
    a = make(client, "A")
    make(client, "B")
    client.patch(f"/api/tasks/{a['id']}/move", json={"status": "a_fazer", "position": 99})
    assert column(client, "a_fazer") == ["B", "A"]


def test_move_rejects_negative_position(client):
    task = make(client, "A")
    r = client.patch(f"/api/tasks/{task['id']}/move", json={"status": "a_fazer", "position": -1})
    assert r.status_code == 422


# --- filtro, contadores e responsáveis ------------------------------------------
def test_filter_stats_and_assignees(client):
    make(client, "A", assignee="Ana")
    make(client, "B", assignee="Bia")
    make(client, "C", assignee="Ana", status="em_andamento")
    make(client, "D", assignee="Caio", status="concluida")

    assert {t["title"] for t in client.get("/api/tasks", params={"assignee": "Ana"}).json()} == {"A", "C"}
    assert client.get("/api/stats").json() == {"a_fazer": 2, "em_andamento": 1, "concluida": 1, "total": 4}
    assert client.get("/api/stats", params={"assignee": "Ana"}).json() == {
        "a_fazer": 1, "em_andamento": 1, "concluida": 0, "total": 2,
    }
    assert client.get("/api/assignees").json() == ["Ana", "Bia", "Caio"]


# --- exclusão ------------------------------------------------------------------
def test_delete_renumbers_column(client):
    a, b, c = (make(client, t) for t in "ABC")
    assert client.delete(f"/api/tasks/{b['id']}").status_code == 204
    assert column(client, "a_fazer") == ["A", "C"]
    assert positions(client, "a_fazer") == [0, 1]
    assert client.get(f"/api/tasks/{b['id']}").status_code == 404


# --- validação e erros ---------------------------------------------------------
@pytest.mark.parametrize(
    "payload",
    [
        {"title": "   ", "assignee": "Ana"},          # título vazio
        {"title": "A", "assignee": ""},                # responsável vazio
        {"title": "A"},                                # sem responsável
        {"title": "A", "assignee": "Ana", "status": "foo"},  # status inválido
        {"title": "x" * 121, "assignee": "Ana"},       # título longo demais
    ],
)
def test_create_validation(client, payload):
    assert client.post("/api/tasks", json=payload).status_code == 422


@pytest.mark.parametrize(
    "method, path, body",
    [
        ("get", "/api/tasks/9999", None),
        ("put", "/api/tasks/9999", {"title": "A", "assignee": "Ana"}),
        ("patch", "/api/tasks/9999/move", {"status": "a_fazer", "position": 0}),
        ("delete", "/api/tasks/9999", None),
    ],
)
def test_missing_task_returns_404(client, method, path, body):
    r = getattr(client, method)(path, **({"json": body} if body else {}))
    assert r.status_code == 404


# --- concorrência --------------------------------------------------------------
def test_parallel_requests_all_succeed(client):
    """O navegador dispara várias chamadas de uma vez; nenhuma pode dar 500."""
    from concurrent.futures import ThreadPoolExecutor

    make(client, "A")
    paths = ["/api/tasks", "/api/assignees", "/api/stats"]

    def hit(i):
        return client.get(paths[i % 3]).status_code

    with ThreadPoolExecutor(max_workers=8) as pool:
        codes = list(pool.map(hit, range(150)))
    assert set(codes) == {200}


# --- servidor estático ---------------------------------------------------------
@pytest.mark.parametrize("path", ["/backend/main.py", "/%2e%2e/backend/main.py", "/.git/config"])
def test_static_server_does_not_expose_files_outside_frontend(client, path):
    assert client.get(path).status_code == 404
