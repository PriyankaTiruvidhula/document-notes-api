import pytest
from fastapi.testclient import TestClient
from main import app, reset_store

c = TestClient(app)


@pytest.fixture(autouse=True)
def clean():
    reset_store()


def mk(title="T", text="Hello world. More."):
    return c.post("/notes", json={"title": title, "text": text}).json()


def test_create_and_get():
    n = mk()
    assert n["id"] == 1 and n["status"] == "open"
    assert c.get("/notes/1").json()["title"] == "T"


def test_validation_error():
    assert c.post("/notes", json={"title": "", "text": "x"}).status_code == 422


def test_list_filter_and_search():
    mk("A", "alpha text"); mk("B", "beta text")
    c.patch("/notes/2", json={"status": "done"})
    assert len(c.get("/notes").json()) == 2
    assert [n["id"] for n in c.get("/notes?status=done").json()] == [2]
    assert [n["id"] for n in c.get("/notes?q=alpha").json()] == [1]
    assert c.get("/notes?limit=0").status_code == 422


def test_patch_partial():
    mk()
    r = c.patch("/notes/1", json={"text": "new"}).json()
    assert r["text"] == "new" and r["title"] == "T"


def test_delete_and_404():
    mk()
    assert c.delete("/notes/1").status_code == 204
    assert c.get("/notes/1").status_code == 404
    assert c.delete("/notes/1").status_code == 404
    assert c.patch("/notes/9", json={}).status_code == 404


def test_summary_local():
    mk(text="First sentence. Second.")
    r = c.get("/notes/1/summary").json()
    assert r == {"note_id": 1, "summary": "First sentence.", "source": "local"}
    assert c.get("/notes/5/summary").status_code == 404


def test_openapi_schema_and_swagger_ui():
    spec = c.get("/openapi.json").json()
    assert spec["openapi"].startswith("3.")
    assert {"/notes", "/notes/{note_id}", "/notes/{note_id}/summary"} <= set(spec["paths"])
    assert "NoteIn" in spec["components"]["schemas"]
    assert "swagger-ui" in c.get("/docs").text.lower()
