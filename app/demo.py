import os
import tempfile

from fastapi.testclient import TestClient

from app.main import create_app


def main() -> None:
    handle = tempfile.NamedTemporaryFile(prefix="splitbill-", suffix=".db", delete=False)
    handle.close()
    previous = os.environ.get("SPLITBILL_DB")
    os.environ["SPLITBILL_DB"] = handle.name
    try:
        client = TestClient(create_app())
        created = client.post(
            "/groups",
            json={"name": "Friday dinner", "participants": ["Dev", "Rhea", "Asha"]},
        )
        group_id = created.json()["id"]
        client.post(
            f"/groups/{group_id}/expenses",
            json={
                "payer": "Asha",
                "amount": "100.00",
                "description": "dinner",
                "participants": ["Dev", "Rhea", "Asha"],
            },
        )
        settlement = client.get(f"/groups/{group_id}/settlement").json()
        print("Asha paid ₹100.00 for dinner. Dev is listed first, so Dev should owe ₹34.00.")
        for transfer in settlement["transfers"]:
            print(f"{transfer['from']} pays {transfer['to']} ₹{transfer['amount']}")
    finally:
        if previous is None:
            os.environ.pop("SPLITBILL_DB", None)
        else:
            os.environ["SPLITBILL_DB"] = previous
        if os.path.exists(handle.name):
            os.remove(handle.name)


if __name__ == "__main__":
    main()
