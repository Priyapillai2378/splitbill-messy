import os

from fastapi.testclient import TestClient
import pytest

from app.main import create_app


def _client(tmp_path, monkeypatch) -> TestClient:
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    return TestClient(create_app())


def test_creates_and_reads_a_group(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    response = client.post(
        "/groups",
        json={"name": "Friday dinner", "participants": ["Dev", "Rhea", "Asha"]},
    )
    assert response.status_code == 201
    created = response.json()
    assert created["name"] == "Friday dinner"
    assert created["participants"] == ["Dev", "Rhea", "Asha"]

    fetched = client.get(f"/groups/{created['id']}")
    assert fetched.status_code == 200
    assert fetched.json() == created


def test_preserves_apostrophes_and_special_characters(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    payload = {
        "name": "O'Reilly's Pub",
        "participants": ["O'Brien", "D'Souza", "x'); DROP TABLE groups;--"],
    }
    response = client.post("/groups", json=payload)
    assert response.status_code == 201
    created = response.json()
    assert created["name"] == payload["name"]
    assert created["participants"] == payload["participants"]

    fetched = client.get(f"/groups/{created['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["participants"] == payload["participants"]


def test_missing_group_returns_404(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    response = client.get("/groups/9999")
    assert response.status_code == 404


@pytest.mark.parametrize(
    "payload",
    [
        {"name": "", "participants": ["Asha"]},
        {"name": "   ", "participants": ["Asha"]},
        {"name": None, "participants": ["Asha"]},
        {"name": 123, "participants": ["Asha"]},
        {"participants": ["Asha"]},
        {"name": "Dinner", "participants": []},
        {"name": "Dinner", "participants": "Asha"},
        {"name": "Dinner", "participants": ["Asha", ""]},
        {"name": "Dinner", "participants": ["Asha", "   "]},
        {"name": "Dinner", "participants": ["Asha", 42]},
        {"name": "Dinner", "participants": ["Asha", "Asha"]},
        {"name": "Dinner", "participants": ["Asha", " Asha "]},
    ],
)
def test_invalid_group_payload_returns_400_or_422(tmp_path, monkeypatch, payload):
    client = _client(tmp_path, monkeypatch)
    response = client.post("/groups", json=payload)
    assert response.status_code in (400, 422)
