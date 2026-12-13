"""Gerador de combinações de datas de ida e volta.

Para cada data de ida dentro do horizonte, gera os retornos com permanência entre o mínimo e o
máximo configurados. A aritmética usa datetime.date, o que trata anos bissextos e viradas de mês.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date, timedelta

from app.core.config_files import SearchWindow


@dataclass(frozen=True)
class DatePair:
    departure: date
    return_date: date

    @property
    def stay_days(self) -> int:
        return (self.return_date - self.departure).days


def horizon_end(today: date, window: SearchWindow) -> date:
    return today + timedelta(days=window.horizon_days)


def generate_date_pairs(today: date, window: SearchWindow, first_departure_offset: int = 1) -> Iterator[DatePair]:
    """Percorre todas as combinações válidas, em ordem de ida e depois de permanência.

    A primeira ida é amanhã (offset 1), porque uma ida no mesmo dia raramente é comprável.
    """
    end = horizon_end(today, window)
    departure = today + timedelta(days=first_departure_offset)
    while departure <= end:
        for stay in range(window.min_stay_days, window.max_stay_days + 1):
            ret = departure + timedelta(days=stay)
            if window.return_within_horizon and ret > end:
                break
            yield DatePair(departure, ret)
        departure += timedelta(days=1)


def count_date_pairs(today: date, window: SearchWindow) -> int:
    return sum(1 for _ in generate_date_pairs(today, window))


def travel_months(today: date, window: SearchWindow) -> list[str]:
    """Meses (AAAA-MM) cobertos pelas datas de ida, usados na varredura por mês."""
    months: list[str] = []
    day = today + timedelta(days=1)
    end = horizon_end(today, window)
    while day <= end:
        key = day.strftime("%Y-%m")
        if key not in months:
            months.append(key)
        day += timedelta(days=1)
    return months
