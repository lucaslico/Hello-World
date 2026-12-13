"""Adaptador manual de milhas: cadastro feito por uma pessoa que conferiu a disponibilidade no site.

Fica como fonte oficial de milhas até existir uma integração automatizada validada.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy.orm import Session

from app.collectors.base import CollectorResult, NormalizedAwardFare
from app.models import FlightSearch, SearchStatus
from app.services.collector_worker import persist_result

SOURCE = "manual"


def register_manual_awards(
    session: Session,
    origin_group: str,
    destination_code: str,
    fares: list[NormalizedAwardFare],
    observed_at: datetime,
    note: str | None = None,
) -> FlightSearch:
    if not fares:
        raise ValueError("Informe ao menos uma disponibilidade")
    first = fares[0]
    return persist_result(
        session,
        source=SOURCE,
        kind="award",
        origin_group=origin_group,
        destination_code=destination_code,
        departure_date=first.departure_date,
        return_date=first.return_date,
        result=CollectorResult(status=SearchStatus.SUCCESS, award_fares=fares, message=note),
        now=observed_at,
    )
