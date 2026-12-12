import os


def database_path() -> str:
    return os.getenv("SPLITBILL_DB") or os.getenv("DB_PATH") or "splitbill.db"


def currency_label() -> str:
    return os.getenv("SPLITBILL_CURRENCY") or os.getenv("CURRENCY") or "Rs"
