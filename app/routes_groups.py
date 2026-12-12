from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.db import get_group, insert_group
from app.models import GroupCreate, group_payload

router = APIRouter()


def _validate_name(raw_name: str) -> str:
    name = raw_name.strip()
    if not name:
        raise ValueError("group name must be a non-empty string")
    return name


def _validate_participants(raw_people: list[str]) -> list[str]:
    if not raw_people:
        raise ValueError("participants must be a non-empty list")
    cleaned = []
    for person in raw_people:
        name = person.strip()
        if not name:
            raise ValueError("participant name must be a non-empty string")
        if name in cleaned:
            raise ValueError("duplicate participant")
        cleaned.append(name)
    return cleaned


@router.post("/groups")
def post_group(payload: GroupCreate):
    name = _validate_name(payload.name)
    participants = _validate_participants(payload.participants)
    group_id = insert_group(name, participants)
    return JSONResponse(status_code=201, content=group_payload(group_id, name, participants))


@router.get("/groups/{group_id}")
def read_group(group_id: int):
    group = get_group(group_id)
    if group is None:
        raise LookupError("group not found")
    return JSONResponse(content=group)
