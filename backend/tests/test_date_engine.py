from datetime import date

import pytest

from app.core.config_files import SearchWindow
from app.services.date_engine import count_date_pairs, generate_date_pairs, travel_months


def window(**kw):
    base = dict(horizon_days=365, min_stay_days=5, max_stay_days=15, return_within_horizon=True)
    base.update(kw)
    return SearchWindow(**base)


def test_example_from_spec_departure_10_march_2027():
    pairs = [p for p in generate_date_pairs(date(2026, 12, 8), window()) if p.departure == date(2027, 3, 10)]
    returns = [p.return_date for p in pairs]
    assert returns[0] == date(2027, 3, 15)
    assert returns[-1] == date(2027, 3, 25)
    assert len(returns) == 11


def test_stay_limits_are_respected():
    stays = {p.stay_days for p in generate_date_pairs(date(2026, 12, 8), window())}
    assert min(stays) == 5 and max(stays) == 15


def test_returns_never_pass_horizon():
    today = date(2026, 12, 8)
    end = date(2027, 12, 8)
    assert all(p.return_date <= end for p in generate_date_pairs(today, window()))


def test_total_count_without_horizon_cut():
    # 365 datas de ida x 11 permanências, sem cortar retornos no fim do horizonte.
    assert count_date_pairs(date(2026, 12, 8), window(return_within_horizon=False)) == 365 * 11


def test_total_count_with_horizon_cut():
    # Uma ida a d dias do fim do horizonte só aceita permanências até d.
    cut = sum(11 - max(0, min(d, 15) - 4) for d in range(0, 15))
    assert cut == 110
    assert count_date_pairs(date(2026, 12, 8), window()) == 365 * 11 - cut


def test_leap_year_february_29():
    today = date(2028, 2, 20)
    pairs = list(generate_date_pairs(today, window(horizon_days=30)))
    assert any(p.departure == date(2028, 2, 29) for p in pairs)
    assert any(p.return_date == date(2028, 3, 5) and p.departure == date(2028, 2, 29) for p in pairs)
    assert all(p.stay_days >= 5 for p in pairs)


def test_invalid_window_rejected():
    with pytest.raises(ValueError):
        window(min_stay_days=10, max_stay_days=5)


def test_travel_months_cover_horizon():
    months = travel_months(date(2026, 12, 8), window())
    assert months[0] == "2026-12" and months[-1] == "2027-12" and len(months) == 13
