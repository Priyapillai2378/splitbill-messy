from app.currency_utils import format_paise, parse_paise
from app.models import transfer_payload


def split_shares(amount_paise: int, count: int) -> list[int]:
    unit = 100 if amount_paise % 100 == 0 else 1
    base, remainder = divmod(amount_paise // unit, count)
    return [(base + int(idx < remainder)) * unit for idx in range(count)]


def balances_for(expenses: list[dict], members: list[str]) -> dict[str, int]:
    balances = {member: 0 for member in members}
    for expense in expenses:
        amount_paise = parse_paise(expense["amount"])
        participants = expense["participants"] or list(members)
        shares = split_shares(amount_paise, len(participants))
        balances[expense["payer"]] += amount_paise
        for person, share in zip(participants, shares):
            balances[person] -= share
    return balances


def _match_transfers(debtors: list[list], creditors: list[list]) -> list[dict]:
    transfers = []
    i = 0
    j = 0
    while i < len(debtors) and j < len(creditors):
        debtor, owed = debtors[i]
        creditor, due = creditors[j]
        paid = min(owed, due)
        transfers.append(transfer_payload(debtor, creditor, format_paise(paid)))
        debtors[i][1] -= paid
        creditors[j][1] -= paid
        if debtors[i][1] == 0:
            i += 1
        if creditors[j][1] == 0:
            j += 1
    return transfers


def settle(expenses: list[dict], members: list[str]) -> list[dict]:
    balances = balances_for(expenses, members)
    debtors = [[name, -bal] for name, bal in balances.items() if bal < 0]
    creditors = [[name, bal] for name, bal in balances.items() if bal > 0]
    return _match_transfers(debtors, creditors)
