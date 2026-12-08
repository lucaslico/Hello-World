from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import select

from app.collectors.base import CashFareAdapter, CollectorResult, NormalizedCashFare
from app.models import CashFare, FlightSearch, SearchStatus, SearchTask, SourceState, TaskStatus
from app.services.collector_worker import run_once
from app.services.currency import Quote, store_quotes
from app.services.planner import Planner
from app.services.queue import claim_next, finish_task, gate_reason

NOW = datetime(2026, 12, 8, 15, 0, tzinfo=timezone.utc)  # 12h em Brasília
SRC = "google_flights_direct"


class FakeAdapter(CashFareAdapter):
    name = SRC

    def __init__(self, result=None, error=None):
        self.result, self.error, self.calls = result, error, []

    def search_cash_fares(self, query):
        self.calls.append(query)
        if self.error:
            raise self.error
        return self.result


def _fare(price="500.00", currency="USD"):
    return NormalizedCashFare(
        origin_airport="GRU", destination_airport="MCO", departure_date=date(2027, 3, 10),
        return_date=date(2027, 3, 20), airline="LATAM", price=Decimal(price), currency=currency, stops=1,
        flight_numbers=("LA8180",),
    )


def _setup(session, live_config):
    live_config.monitoring.sources["travelpayouts"].enabled = False
    Planner(session, live_config, NOW).enqueue_confirmation("SAO", "ORL", date(2027, 3, 10), date(2027, 3, 20))


def test_claim_respects_min_interval_and_daily_limit(session, live_config):
    _setup(session, live_config)
    Planner(session, live_config, NOW).enqueue_confirmation("RIO", "ORL", date(2027, 3, 10), date(2027, 3, 20))
    first = claim_next(session, live_config, SRC, NOW)
    assert first is not None and first.status == TaskStatus.RUNNING
    assert claim_next(session, live_config, SRC, NOW + timedelta(seconds=5)) is None
    assert gate_reason(session, live_config, SRC, NOW + timedelta(seconds=5), "America/Sao_Paulo") == (
        "intervalo mínimo entre consultas"
    )
    live_config.monitoring.sources[SRC].daily_limit = 1
    assert gate_reason(session, live_config, SRC, NOW + timedelta(minutes=5), "America/Sao_Paulo") == (
        "cota diária esgotada"
    )


def test_claim_outside_active_hours(session, live_config):
    _setup(session, live_config)
    night = datetime(2026, 12, 9, 5, 0, tzinfo=timezone.utc)  # 2h em Brasília
    assert claim_next(session, live_config, SRC, night) is None


def test_worker_success_converts_and_keeps_original(session, live_config):
    _setup(session, live_config)
    store_quotes(session, [Quote("USD", Decimal("5.5648"), NOW - timedelta(hours=3), "Fechamento")])
    adapter = FakeAdapter(CollectorResult(SearchStatus.SUCCESS, cash_fares=[_fare(), _fare()]))
    search = run_once(session, live_config, SRC, adapter, NOW)
    assert search.search_status == SearchStatus.SUCCESS
    fares = session.scalars(select(CashFare)).all()
    assert len(fares) == 1  # duplicata da mesma coleta descartada
    fare = fares[0]
    assert fare.original_price == Decimal("500.00") and fare.original_currency == "USD"
    assert fare.price_brl == Decimal("2782.40") and fare.exchange_rate_id is not None
    task = session.scalars(select(SearchTask)).one()
    assert task.status == TaskStatus.DONE and task.active_key is None
    assert adapter.calls[0].origin_airports == ("GRU", "CGH", "VCP")


def test_missing_rate_is_error_not_empty(session, live_config):
    _setup(session, live_config)
    adapter = FakeAdapter(CollectorResult(SearchStatus.SUCCESS, cash_fares=[_fare()]))
    search = run_once(session, live_config, SRC, adapter, NOW)
    assert search.search_status == SearchStatus.ERROR
    assert "cotação" in search.message
    assert session.scalars(select(CashFare)).all() == []


def test_empty_result_recorded_as_empty(session, live_config):
    _setup(session, live_config)
    search = run_once(session, live_config, SRC, FakeAdapter(CollectorResult(SearchStatus.EMPTY)), NOW)
    assert search.search_status == SearchStatus.EMPTY


def test_adapter_crash_is_isolated_and_retried_with_backoff(session, live_config):
    _setup(session, live_config)
    search = run_once(session, live_config, SRC, FakeAdapter(error=TimeoutError("lento")), NOW)
    assert search.search_status == SearchStatus.ERROR
    task = session.scalars(select(SearchTask)).one()
    assert task.status == TaskStatus.PENDING
    assert task.run_after.replace(tzinfo=timezone.utc) == NOW + timedelta(seconds=60)


def test_task_fails_after_max_attempts(session, live_config):
    _setup(session, live_config)
    task = session.scalars(select(SearchTask)).one()
    task.attempts = live_config.monitoring.retry.max_attempts
    session.commit()
    finish_task(session, live_config, task, SearchStatus.TIMEOUT, NOW)
    assert task.status == TaskStatus.FAILED and task.active_key is None


def test_block_pauses_source_without_spending_attempt(session, live_config):
    _setup(session, live_config)
    run_once(session, live_config, SRC, FakeAdapter(CollectorResult(SearchStatus.BLOCKED, message="403")), NOW)
    task = session.scalars(select(SearchTask)).one()
    state = session.get(SourceState, SRC)
    assert task.status == TaskStatus.PENDING and task.attempts == 0
    assert state.blocked_until.replace(tzinfo=timezone.utc) == NOW + timedelta(minutes=120)
    assert claim_next(session, live_config, SRC, NOW + timedelta(minutes=30)) is None
    searches = session.scalars(select(FlightSearch)).all()
    assert [s.search_status for s in searches] == [SearchStatus.BLOCKED]
