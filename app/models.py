from pydantic import BaseModel, ConfigDict


class GroupCreate(BaseModel):
    name: str
    participants: list[str]

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "Friday dinner",
                "participants": ["Dev", "Rhea", "Asha"],
            }
        }
    )


class ExpenseCreate(BaseModel):
    payer: str
    amount: bool | str | int | float
    description: str | None = ""
    participants: list[str] | None = None

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "payer": "Asha",
                "amount": "100.00",
                "description": "dinner",
                "participants": ["Dev", "Rhea", "Asha"],
            }
        }
    )


def group_payload(group_id, name, participants):
    return {"id": group_id, "name": name, "participants": list(participants)}


def expense_payload(expense_id, payer, amount, description, participants):
    return {
        "id": expense_id,
        "payer": payer,
        "amount": amount,
        "description": description,
        "participants": list(participants),
    }


def transfer_payload(frm, to, amount):
    return {"from": frm, "to": to, "amount": amount}
