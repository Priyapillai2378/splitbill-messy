from app.config import currency_label


def format_summary(group_name: str, transfers: list[dict]) -> str:
    currency = currency_label()
    if not transfers:
        return f"{group_name} is settled"
    bits = [group_name]
    for transfer in transfers:
        line = f"{transfer['from']} pays {transfer['to']} {currency} {transfer['amount']}"
        bits.append(line)
    return " | ".join(bits)
