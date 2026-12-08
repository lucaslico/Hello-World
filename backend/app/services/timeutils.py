"""Datas e horários sempre em UTC dentro do sistema."""

from datetime import datetime, timezone
from zoneinfo import ZoneInfo


def as_utc(value: datetime | None) -> datetime | None:
    """O SQLite devolve datas sem fuso; tratamos todas como UTC."""
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def local_hour(value: datetime, tz_name: str) -> int:
    return as_utc(value).astimezone(ZoneInfo(tz_name)).hour
