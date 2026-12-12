from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.currency_utils import format_paise, parse_paise
from app.db import get_group, insert_expense, list_expenses
from app.models import ExpenseCreate, expense_payload
from app.notifications import format_summary
from app.settlement_engine import settle

router = APIRouter()


def _require_group(group_id: int) -> dict:
    group = get_group(group_id)
    if group is None:
        raise LookupError("group not found")
    return group


def _validate_payer(raw_payer: str, members: list[str]) -> str:
    payer = raw_payer.strip()
    if not payer or payer not in members:
        raise ValueError("payer not in group")
    return payer


def _validate_expense_participants(
    raw_chosen: list[str] | None,
    members: list[str],
) -> list[str]:
    if raw_chosen is None:
        return list(members)
    if not raw_chosen:
        raise ValueError("participants must not be empty")
    cleaned = []
    for person in raw_chosen:
        name = person.strip()
        if name not in members:
            raise ValueError("participant not in group")
        if name in cleaned:
            raise ValueError("duplicate participant")
        cleaned.append(name)
    return cleaned


@router.post("/groups/{group_id}/expenses")
def post_expense(group_id: int, payload: ExpenseCreate):
    group = _require_group(group_id)
    members = group["participants"]
    payer = _validate_payer(payload.payer, members)
    amount = format_paise(parse_paise(payload.amount))
    description = (payload.description or "").strip()
    participants = _validate_expense_participants(payload.participants, members)
    expense_id = insert_expense(group_id, payer, amount, description, participants)
    return JSONResponse(
        status_code=201,
        content=expense_payload(expense_id, payer, amount, description, participants),
    )


@router.get("/groups/{group_id}/settlement")
def read_settlement(group_id: int):
    group = _require_group(group_id)
    expenses = list_expenses(group_id)
    return JSONResponse(content={"transfers": settle(expenses, group["participants"])})


@router.get("/groups/{group_id}/summary")
def read_summary(group_id: int):
    group = _require_group(group_id)
    transfers = settle(list_expenses(group_id), group["participants"])
    return JSONResponse(content={"summary": format_summary(group["name"], transfers)})
