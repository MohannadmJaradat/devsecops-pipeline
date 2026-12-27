import pytest

from app import create_app


@pytest.fixture
def client(tmp_path):
    app = create_app(db_path=str(tmp_path / "test.db"))
    app.config["TESTING"] = True
    return app.test_client()


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.get_json() == {"status": "ok"}


def test_create_and_get_note(client):
    r = client.post("/notes", json={"text": "hello"})
    assert r.status_code == 201
    note_id = r.get_json()["id"]
    assert client.get(f"/notes/{note_id}").get_json()["text"] == "hello"


def test_create_note_requires_text(client):
    assert client.post("/notes", json={}).status_code == 400


def test_search(client):
    client.post("/notes", json={"text": "buy milk"})
    client.post("/notes", json={"text": "call mom"})
    r = client.get("/notes?q=milk")
    assert [n["text"] for n in r.get_json()] == ["buy milk"]


def test_missing_note(client):
    assert client.get("/notes/999").status_code == 404


def test_list_all_notes(client):
    client.post("/notes", json={"text": "first"})
    client.post("/notes", json={"text": "second"})
    r = client.get("/notes")
    assert r.status_code == 200
    assert [n["text"] for n in r.get_json()] == ["first", "second"]
