"""Interface padronizada dos adaptadores de fontes.

A lógica de negócio só conhece estes objetos normalizados; o formato de cada site ou API fica
preso dentro do seu adaptador. Uma falha num adaptador nunca derruba os demais.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from app.models import SearchStatus


@dataclass(frozen=True)
class SearchQuery:
    origin_airports: tuple[str, ...]
    destination_airports: tuple[str, ...]
    departure_date: date | None
    return_date: date | None
    travel_month: str | None = None
    adults: int = 1
    cabin: str = "economy"


@dataclass
class NormalizedCashFare:
    origin_airport: str
    destination_airport: str
    departure_date: date
    return_date: date | None
    airline: str
    price: Decimal
    currency: str
    stops: int
    operating_airline: str | None = None
    taxes_included: bool = True
    fare_type: str | None = None
    fare_class: str | None = None
    cabin: str = "economy"
    baggage_included: bool | None = None
    baggage_information: str | None = None
    changeable: bool | None = None
    refundable: bool | None = None
    duration_minutes: int | None = None
    booking_url: str | None = None
    flight_numbers: tuple[str, ...] = ()
    is_indicative: bool = False


@dataclass
class NormalizedAwardFare:
    loyalty_program: str
    origin_airport: str
    destination_airport: str
    departure_date: date
    return_date: date | None
    airline: str
    miles_required: int
    taxes_brl: Decimal
    availability_status: str = "confirmed"
    operating_airline: str | None = None
    partner_award: bool | None = None
    cabin: str = "economy"
    stops: int | None = None
    duration_minutes: int | None = None
    flight_numbers: tuple[str, ...] = ()


@dataclass
class CollectorResult:
    status: str
    cash_fares: list[NormalizedCashFare] = field(default_factory=list)
    award_fares: list[NormalizedAwardFare] = field(default_factory=list)
    message: str | None = None

    def __post_init__(self) -> None:
        if self.status not in SearchStatus.ALL:
            raise ValueError(f"Status inválido: {self.status}")
        if self.status != SearchStatus.SUCCESS and (self.cash_fares or self.award_fares):
            raise ValueError("Somente pesquisas com sucesso podem trazer tarifas")


class SourceAdapter(ABC):
    name: str

    def get_source_status(self) -> str:
        return "unknown"


class CashFareAdapter(SourceAdapter):
    @abstractmethod
    def search_cash_fares(self, query: SearchQuery) -> CollectorResult: ...


class AwardAdapter(SourceAdapter):
    @abstractmethod
    def search_award_availability(self, query: SearchQuery) -> CollectorResult: ...
