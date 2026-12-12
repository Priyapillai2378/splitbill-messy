import os

from fastapi.testclient import TestClient
import pytest

from app.main import create_app


def _client_with_group(tmp_path, monkeypatch, participants=None):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    members = participants or ["Asha", "Dev", "Rhea"]
    created = client.post("/groups", json={"name": "Trip", "participants": members})
    return client, created.json()["id"]


def test_stores_an_expense_defaulting_to_whole_group(tmp_path, monkeypatch):
    client, group_id = _client_with_group(tmp_path, monkeypatch, ["Dev", "Rhea", "Asha"])
    response = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": "50.00", "description": "cab"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["payer"] == "Asha"
    assert body["amount"] == "50.00"
    assert body["description"] == "cab"
    assert body["participants"] == ["Dev", "Rhea", "Asha"]


def test_stores_expense_with_apostrophes_and_omitted_description(tmp_path, monkeypatch):
    client, group_id = _client_with_group(tmp_path, monkeypatch, ["O'Brien", "Asha"])
    response = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "O'Brien", "amount": "20", "participants": ["O'Brien", "Asha"]},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["payer"] == "O'Brien"
    assert body["amount"] == "20.00"
    assert body["description"] == ""


def test_missing_group_endpoints_return_404(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())

    post_resp = client.post(
        "/groups/999/expenses",
        json={"payer": "Asha", "amount": "10.00", "description": "tea"},
    )
    assert post_resp.status_code == 404
    assert client.get("/groups/999/settlement").status_code == 404
    assert client.get("/groups/999/summary").status_code == 404


@pytest.mark.parametrize(
    "bad_amount",
    [
        "0.00",
        "0",
        "-10.00",
        "abc",
        "",
        "   ",
        None,
        True,
        False,
        "nan",
        "inf",
        "-inf",
        "10.123",
        "Rs 10",
        "₹100",
        ["10.00"],
    ],
)
def test_bad_amount_returns_400_or_422(tmp_path, monkeypatch, bad_amount):
    client, group_id = _client_with_group(tmp_path, monkeypatch)
    response = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": bad_amount, "description": "snack"},
    )
    assert response.status_code in (400, 422)


@pytest.mark.parametrize(
    "payload",
    [
        {"payer": "Stranger", "amount": "10.00", "description": "tea"},
        {"payer": "", "amount": "10.00", "description": "tea"},
        {"payer": 123, "amount": "10.00", "description": "tea"},
        {"payer": "Asha", "amount": "10.00", "description": 999},
        {"payer": "Asha", "amount": "10.00", "description": "tea", "participants": []},
        {"payer": "Asha", "amount": "10.00", "description": "tea", "participants": "Dev"},
        {"payer": "Asha", "amount": "10.00", "description": "tea", "participants": ["Ghost"]},
        {"payer": "Asha", "amount": "10.00", "description": "tea", "participants": [123]},
        {
            "payer": "Asha",
            "amount": "10.00",
            "description": "tea",
            "participants": ["Dev", "Dev"],
        },
    ],
)
def test_invalid_expense_fields_return_400_or_422(tmp_path, monkeypatch, payload):
    client, group_id = _client_with_group(tmp_path, monkeypatch)
    response = client.post(f"/groups/{group_id}/expenses", json=payload)
    assert response.status_code in (400, 422)
