import os

from fastapi.testclient import TestClient

from app import demo
from app.config import currency_label, database_path
from app.currency_utils import format_paise
from app.main import create_app


def _setup(tmp_path, monkeypatch, members, name="Friday dinner"):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    created = client.post("/groups", json={"name": name, "participants": members})
    return client, created.json()["id"]


def test_spec_dinner_example_whole_rupee_split(tmp_path, monkeypatch):
    client, group_id = _setup(tmp_path, monkeypatch, ["Dev", "Rhea", "Asha"])
    client.post(
        f"/groups/{group_id}/expenses",
        json={
            "payer": "Asha",
            "amount": "100.00",
            "description": "dinner",
            "participants": ["Dev", "Rhea", "Asha"],
        },
    )
    settlement = client.get(f"/groups/{group_id}/settlement")
    assert settlement.status_code == 200
    assert settlement.json() == {
        "transfers": [
            {"from": "Dev", "to": "Asha", "amount": "34.00"},
            {"from": "Rhea", "to": "Asha", "amount": "33.00"},
        ]
    }


def test_leftover_rupees_follow_expense_participant_order(tmp_path, monkeypatch):
    client, group_id = _setup(tmp_path, monkeypatch, ["Dev", "Rhea", "Asha"])
    client.post(
        f"/groups/{group_id}/expenses",
        json={
            "payer": "Asha",
            "amount": "101.00",
            "description": "snacks",
            "participants": ["Rhea", "Dev", "Asha"],
        },
    )
    transfers = client.get(f"/groups/{group_id}/settlement").json()["transfers"]
    assert transfers == [
        {"from": "Dev", "to": "Asha", "amount": "34.00"},
        {"from": "Rhea", "to": "Asha", "amount": "34.00"},
    ]


def test_omitted_participants_uses_group_order_for_remainder(tmp_path, monkeypatch):
    client, group_id = _setup(tmp_path, monkeypatch, ["Rhea", "Dev", "Asha"])
    client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": "100.00", "description": "dinner"},
    )
    transfers = client.get(f"/groups/{group_id}/settlement").json()["transfers"]
    assert transfers == [
        {"from": "Rhea", "to": "Asha", "amount": "34.00"},
        {"from": "Dev", "to": "Asha", "amount": "33.00"},
    ]


def test_paying_only_for_yourself_creates_no_transfer(tmp_path, monkeypatch):
    client, group_id = _setup(tmp_path, monkeypatch, ["Dev", "Rhea", "Asha"])
    client.post(
        f"/groups/{group_id}/expenses",
        json={
            "payer": "Asha",
            "amount": "75.00",
            "description": "solo coffee",
            "participants": ["Asha"],
        },
    )
    assert client.get(f"/groups/{group_id}/settlement").json() == {"transfers": []}
    summary = client.get(f"/groups/{group_id}/summary").json()["summary"]
    assert summary == "Friday dinner is settled"


def test_multiple_creditors_and_debtors_settle_cleanly(tmp_path, monkeypatch):
    client, group_id = _setup(tmp_path, monkeypatch, ["A", "B", "C", "D"])
    client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "A", "amount": "60.00", "description": "e1", "participants": ["B", "C"]},
    )
    client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "D", "amount": "40.00", "description": "e2", "participants": ["B", "C"]},
    )
    transfers = client.get(f"/groups/{group_id}/settlement").json()["transfers"]
    assert transfers == [
        {"from": "B", "to": "A", "amount": "50.00"},
        {"from": "C", "to": "A", "amount": "10.00"},
        {"from": "C", "to": "D", "amount": "40.00"},
    ]


def test_fractional_rupee_amount_splits_in_paise(tmp_path, monkeypatch):
    client, group_id = _setup(tmp_path, monkeypatch, ["Dev", "Asha"])
    client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": "10.01", "description": "mint"},
    )
    transfers = client.get(f"/groups/{group_id}/settlement").json()["transfers"]
    assert transfers == [{"from": "Dev", "to": "Asha", "amount": "5.01"}]


def test_summary_uses_configured_currency(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_CURRENCY", "INR")
    client, group_id = _setup(tmp_path, monkeypatch, ["Dev", "Asha"], name="Lunch")
    client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": "40.00", "description": "thali"},
    )
    summary = client.get(f"/groups/{group_id}/summary").json()["summary"]
    assert summary == "Lunch | Dev pays Asha INR 20.00"


def test_config_and_currency_helpers(monkeypatch):
    monkeypatch.delenv("SPLITBILL_DB", raising=False)
    monkeypatch.setenv("DB_PATH", "legacy.db")
    assert database_path() == "legacy.db"

    monkeypatch.delenv("SPLITBILL_CURRENCY", raising=False)
    monkeypatch.setenv("CURRENCY", "₹")
    assert currency_label() == "₹"
    assert format_paise(-125) == "-1.25"


def test_demo_prints_expected_settlement(monkeypatch, capsys):
    monkeypatch.delenv("SPLITBILL_DB", raising=False)
    demo.main()
    out = capsys.readouterr().out
    assert "Dev pays Asha ₹34.00" in out
    assert "Rhea pays Asha ₹33.00" in out

    monkeypatch.setenv("SPLITBILL_DB", "keep-me.db")
    demo.main()
    assert os.environ["SPLITBILL_DB"] == "keep-me.db"
