import json
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from app.services.currency import StaleRateError, convert_to_brl, parse_ptax, store_quotes

FIXTURES = Path(__file__).parent / "fixtures"


def quotes():
    return parse_ptax("USD", json.loads((FIXTURES / "ptax_usd.json").read_text()))


def test_parse_ptax_uses_sell_rate_and_brasilia_time():
    q = quotes()
    assert q[0].rate_to_brl == Decimal("5.5648")
    assert q[0].quoted_at == datetime(2026, 12, 1, 13, 8, 12, tzinfo=timezone.utc)
    assert q[1].bulletin_type == "Fechamento"


def test_store_is_idempotent(session):
    assert store_quotes(session, quotes()) == 2
    assert store_quotes(session, quotes()) == 0


def test_conversion_preserves_original(session):
    store_quotes(session, quotes())
    at = datetime(2026, 12, 2, 12, 0, tzinfo=timezone.utc)
    c = convert_to_brl(session, Decimal("100"), "usd", at)
    assert c.original_amount == Decimal("100") and c.original_currency == "USD"
    assert c.rate_to_brl == Decimal("5.5706") and c.amount_brl == Decimal("557.06")
    assert c.exchange_rate_id is not None


def test_stale_rate_is_refused(session):
    store_quotes(session, quotes())
    with pytest.raises(StaleRateError):
        convert_to_brl(session, Decimal("100"), "USD", datetime(2026, 12, 1, 16, tzinfo=timezone.utc) + timedelta(days=5))


def test_brl_needs_no_rate(session):
    assert convert_to_brl(session, Decimal("10.005"), "BRL", datetime.now(timezone.utc)).amount_brl == Decimal("10.01")
