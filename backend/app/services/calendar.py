"""Calendário de feriados nacionais e alta temporada.

Os feriados móveis (Carnaval, Sexta-feira Santa, Páscoa e Corpus Christi) são calculados a partir
da data da Páscoa, o que dispensa consulta externa e mantém o resultado determinístico.
Os períodos de alta temporada vêm de config/calendar.yaml.
"""

from __future__ import annotations

from datetime import date, timedelta
from functools import lru_cache

from app.core.config_files import CalendarFile

FIXED_HOLIDAYS = (
    (1, 1, "Confraternização mundial"),
    (4, 21, "Tiradentes"),
    (5, 1, "Dia do trabalho"),
    (9, 7, "Independência do Brasil"),
    (10, 12, "Nossa Senhora Aparecida"),
    (11, 2, "Finados"),
    (11, 15, "Proclamação da República"),
    (11, 20, "Dia da Consciência Negra"),
    (12, 25, "Natal"),
)


def easter_sunday(year: int) -> date:
    """Domingo de Páscoa pelo algoritmo gregoriano anônimo (Meeus/Jones/Butcher)."""
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7  # noqa: E741
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = (h + l - 7 * m + 114) % 31 + 1
    return date(year, month, day)


@lru_cache(maxsize=64)
def national_holidays(year: int) -> dict[date, str]:
    easter = easter_sunday(year)
    holidays = {date(year, m, d): name for m, d, name in FIXED_HOLIDAYS}
    holidays[easter - timedelta(days=48)] = "Carnaval"
    holidays[easter - timedelta(days=47)] = "Carnaval"
    holidays[easter - timedelta(days=2)] = "Sexta-feira Santa"
    holidays[easter] = "Páscoa"
    holidays[easter + timedelta(days=60)] = "Corpus Christi"
    return dict(sorted(holidays.items()))


class TravelCalendar:
    """Responde se uma data cai em feriado ou alta temporada."""

    def __init__(self, calendar: CalendarFile, holiday_margin_days: int = 2):
        self.calendar = calendar
        self.margin = holiday_margin_days

    def labels(self, day: date) -> list[str]:
        found: list[str] = []
        for offset in range(-self.margin, self.margin + 1):
            probe = day + timedelta(days=offset)
            name = national_holidays(probe.year).get(probe)
            if name and name not in found:
                found.append(name)
        for period in self.calendar.high_season:
            if period.contains(day) and period.name not in found:
                found.append(period.name)
        return found

    def is_special(self, day: date) -> bool:
        return bool(self.labels(day))

    def trip_is_special(self, departure: date, return_date: date | None) -> bool:
        if self.is_special(departure):
            return True
        return return_date is not None and self.is_special(return_date)
