from datetime import date

from app.core.config_files import CalendarFile, SeasonPeriod
from app.services.calendar import TravelCalendar, easter_sunday, national_holidays


def test_easter_known_years():
    assert easter_sunday(2026) == date(2026, 4, 5)
    assert easter_sunday(2027) == date(2027, 3, 28)
    assert easter_sunday(2028) == date(2028, 4, 16)


def test_2027_holidays_match_official_calendar():
    # Conferido com a BrasilAPI em 08/12/2026.
    h = national_holidays(2027)
    assert h[date(2027, 2, 8)] == "Carnaval" and h[date(2027, 2, 9)] == "Carnaval"
    assert h[date(2027, 3, 26)] == "Sexta-feira Santa"
    assert h[date(2027, 5, 27)] == "Corpus Christi"
    assert h[date(2027, 11, 20)] == "Dia da Consciência Negra"


def test_high_season_and_margin():
    cal = TravelCalendar(CalendarFile(high_season=[SeasonPeriod(name="Julho", start="07-01", end="07-31")]))
    assert "Julho" in cal.labels(date(2027, 7, 15))
    assert "Tiradentes" in cal.labels(date(2027, 4, 19))  # margem de 2 dias
    assert not cal.is_special(date(2027, 8, 18))


def test_period_crossing_year_end():
    period = SeasonPeriod(name="Réveillon", start="12-26", end="01-03")
    assert period.contains(date(2027, 1, 2)) and period.contains(date(2026, 12, 30))
    assert not period.contains(date(2027, 1, 10))
