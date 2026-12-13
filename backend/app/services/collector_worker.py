"""Executa tarefas da fila com o adaptador da fonte e grava o resultado como histórico imutável."""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.collectors.base import (
    AwardAdapter,
    CashFareAdapter,
    CollectorResult,
    NormalizedAwardFare,
    NormalizedCashFare,
    SearchQuery,
)
from app.core.config_files import AppConfig
from app.models import AwardFare, CashFare, FlightSearch, SearchStatus, SearchTask
from app.services.currency import StaleRateError, convert_to_brl
from app.services.planner import build_route_pairs
from app.services.queue import claim_next, finish_task
from app.services.timeutils import as_utc


def fingerprint(*parts: object) -> str:
    return hashlib.sha256("|".join("" if p is None else str(p) for p in parts).encode()).hexdigest()


def build_query(config: AppConfig, task: SearchTask) -> SearchQuery:
    pair = next(
        p
        for p in build_route_pairs(config)
        if p.origin_group == task.origin_group and p.destination_code == task.destination_code
    )
    window = config.monitoring.search_window
    return SearchQuery(
        origin_airports=pair.origin_airports,
        destination_airports=pair.destination_airports,
        departure_date=task.departure_date,
        return_date=task.return_date,
        travel_month=task.travel_month,
        adults=window.adults,
        cabin=window.cabin,
    )


def _cash_row(session: Session, search_id: int, fare: NormalizedCashFare, now: datetime, source: str) -> CashFare:
    conversion = convert_to_brl(session, fare.price, fare.currency, now)
    return CashFare(
        flight_search_id=search_id,
        fingerprint=fingerprint(
            fare.airline, fare.origin_airport, fare.destination_airport, fare.departure_date, fare.return_date,
            ",".join(fare.flight_numbers), fare.price, fare.currency, fare.fare_type, fare.cabin,
        ),
        origin_airport=fare.origin_airport,
        destination_airport=fare.destination_airport,
        departure_date=fare.departure_date,
        return_date=fare.return_date,
        airline=fare.airline,
        operating_airline=fare.operating_airline,
        original_price=conversion.original_amount,
        original_currency=conversion.original_currency,
        exchange_rate_id=conversion.exchange_rate_id,
        price_brl=conversion.amount_brl,
        taxes_included=fare.taxes_included,
        fare_type=fare.fare_type,
        fare_class=fare.fare_class,
        cabin=fare.cabin,
        baggage_included=fare.baggage_included,
        baggage_information=fare.baggage_information,
        changeable=fare.changeable,
        refundable=fare.refundable,
        stops=fare.stops,
        duration_minutes=fare.duration_minutes,
        booking_url=fare.booking_url,
        source=source,
        collected_at=now,
        is_indicative=fare.is_indicative,
    )


def _award_row(search_id: int, fare: NormalizedAwardFare, now: datetime, source: str) -> AwardFare:
    return AwardFare(
        flight_search_id=search_id,
        fingerprint=fingerprint(
            fare.loyalty_program, fare.airline, fare.origin_airport, fare.destination_airport,
            fare.departure_date, fare.return_date, ",".join(fare.flight_numbers), fare.miles_required,
            fare.taxes_brl, fare.cabin,
        ),
        loyalty_program=fare.loyalty_program,
        airline=fare.airline,
        operating_airline=fare.operating_airline,
        partner_award=fare.partner_award,
        origin_airport=fare.origin_airport,
        destination_airport=fare.destination_airport,
        departure_date=fare.departure_date,
        return_date=fare.return_date,
        miles_required=fare.miles_required,
        taxes_brl=fare.taxes_brl,
        cabin=fare.cabin,
        stops=fare.stops,
        duration_minutes=fare.duration_minutes,
        availability_status=fare.availability_status,
        source=source,
        collected_at=now,
    )


def persist_result(
    session: Session,
    *,
    source: str,
    kind: str,
    origin_group: str,
    destination_code: str,
    departure_date,
    return_date,
    result: CollectorResult,
    now: datetime,
    task_id: int | None = None,
) -> FlightSearch:
    """Grava a pesquisa e suas tarifas. Tarifas repetidas na mesma coleta são descartadas."""
    rows = []
    status, message = result.status, result.message
    if status == SearchStatus.SUCCESS:
        try:
            seen: set[str] = set()
            for fare in result.cash_fares:
                row = _cash_row(session, 0, fare, now, source)
                if row.fingerprint not in seen:
                    seen.add(row.fingerprint)
                    rows.append(row)
            for fare in result.award_fares:
                row = _award_row(0, fare, now, source)
                if row.fingerprint not in seen:
                    seen.add(row.fingerprint)
                    rows.append(row)
        except StaleRateError as exc:
            # Sem câmbio confiável não há preço em BRL: registra como erro, nunca como "sem voo".
            rows, status, message = [], SearchStatus.ERROR, str(exc)

    search = FlightSearch(
        origin_group=origin_group,
        destination_code=destination_code,
        departure_date=departure_date,
        return_date=return_date,
        search_kind=kind,
        search_status=status,
        search_source=source,
        searched_at=now,
        task_id=task_id,
        message=message,
    )
    session.add(search)
    session.flush()
    for row in rows:
        row.flight_search_id = search.id
        session.add(row)
    session.commit()
    return search


def run_once(
    session: Session,
    config: AppConfig,
    source: str,
    adapter: CashFareAdapter | AwardAdapter,
    now: datetime | None = None,
    tz_name: str = "America/Sao_Paulo",
) -> FlightSearch | None:
    now = as_utc(now or datetime.now(timezone.utc))
    task = claim_next(session, config, source, now, tz_name)
    if task is None:
        return None
    query = build_query(config, task)
    try:
        if isinstance(adapter, CashFareAdapter):
            result = adapter.search_cash_fares(query)
        else:
            result = adapter.search_award_availability(query)
    except Exception as exc:  # um adaptador com defeito não pode derrubar o worker
        result = CollectorResult(status=SearchStatus.ERROR, message=f"{type(exc).__name__}: {exc}"[:500])
    search = persist_result(
        session,
        source=source,
        kind=task.search_kind,
        origin_group=task.origin_group,
        destination_code=task.destination_code,
        departure_date=task.departure_date,
        return_date=task.return_date,
        result=result,
        now=now,
        task_id=task.id,
    )
    finish_task(session, config, task, search.search_status, now, search.message)
    return search
