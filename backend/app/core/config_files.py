"""Leitura e validação dos arquivos YAML da pasta config/.

Toda regra configurável (aeroportos, destinos, janelas, cotas) mora nesses arquivos,
para que mudanças de escopo não exijam alteração de código.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field, field_validator, model_validator

Tier = Literal["priority", "intermediate", "low"]


class OriginAirport(BaseModel):
    iata: str
    city: str
    state: str
    region: str
    group: str
    tier: Tier = "intermediate"
    active: bool = True

    @field_validator("iata", "group")
    @classmethod
    def upper(cls, value: str) -> str:
        return value.strip().upper()


class DestinationAirport(BaseModel):
    iata: str
    city: str
    country: str
    active: bool = True


class DestinationRegion(BaseModel):
    code: str
    name: str
    airports: list[str]
    active: bool = True


class AirportsFile(BaseModel):
    origins: list[OriginAirport]
    destinations: list[DestinationAirport]

    @model_validator(mode="after")
    def unique_codes(self) -> "AirportsFile":
        codes = [a.iata for a in self.origins] + [a.iata for a in self.destinations]
        duplicates = {c for c in codes if codes.count(c) > 1}
        if duplicates:
            raise ValueError(f"Aeroportos repetidos: {sorted(duplicates)}")
        return self


class DestinationsFile(BaseModel):
    regions: list[DestinationRegion]


class ProgramConfig(BaseModel):
    code: str
    name: str
    airline: str | None = None
    default_cost_per_1000: Decimal


class LoyaltyFile(BaseModel):
    programs: list[ProgramConfig]
    points_programs: list[ProgramConfig] = Field(default_factory=list)


class SearchWindow(BaseModel):
    horizon_days: int = 365
    min_stay_days: int = 5
    max_stay_days: int = 15
    return_within_horizon: bool = True
    adults: int = 1
    cabin: str = "economy"

    @model_validator(mode="after")
    def check_stays(self) -> "SearchWindow":
        if self.min_stay_days < 1 or self.max_stay_days < self.min_stay_days:
            raise ValueError("Permanência inválida: verifique min_stay_days e max_stay_days")
        if self.horizon_days < 1:
            raise ValueError("horizon_days precisa ser positivo")
        return self


class ReferenceSample(BaseModel):
    departure_offsets_days: list[int]
    stays_days: list[int]
    every_hours: int = 168


class SourceConfig(BaseModel):
    kind: Literal["cash_cache", "cash_live", "award"]
    enabled: bool = True
    daily_limit: int
    monthly_limit: int | None = None
    min_interval_seconds: int = 0
    active_hours: tuple[int, int] = (0, 24)


class RetryConfig(BaseModel):
    max_attempts: int = 4
    backoff_base_seconds: int = 60
    block_pause_minutes: int = 120


class PriorityConfig(BaseModel):
    tier_weight: dict[str, int]
    near_departure_days: int = 90
    near_departure_weight: int = 20
    holiday_weight: int = 15
    under_observed_weight: int = 20
    under_observed_threshold: int = 3


class FeedConfig(BaseModel):
    name: str
    url: str


class MonitoringFile(BaseModel):
    search_window: SearchWindow
    frequency_hours: dict[str, int]
    reference_sample: ReferenceSample
    sources: dict[str, SourceConfig]
    retry: RetryConfig = RetryConfig()
    priority: PriorityConfig
    promotion_feeds: list[FeedConfig] = Field(default_factory=list)
    promotion_keywords: list[str] = Field(default_factory=list)


class SeasonPeriod(BaseModel):
    name: str
    start: str  # MM-DD
    end: str  # MM-DD

    def contains(self, day: date) -> bool:
        key = day.strftime("%m-%d")
        if self.start <= self.end:
            return self.start <= key <= self.end
        return key >= self.start or key <= self.end  # período que atravessa o ano


class CalendarFile(BaseModel):
    high_season: list[SeasonPeriod] = Field(default_factory=list)


class AppConfig(BaseModel):
    airports: AirportsFile
    destinations: DestinationsFile
    loyalty: LoyaltyFile
    monitoring: MonitoringFile
    calendar: CalendarFile

    @model_validator(mode="after")
    def regions_reference_known_airports(self) -> "AppConfig":
        known = {a.iata for a in self.airports.destinations}
        for region in self.destinations.regions:
            missing = set(region.airports) - known
            if missing:
                raise ValueError(f"Região {region.code} cita aeroportos não cadastrados: {sorted(missing)}")
        return self


def _read(path: Path) -> dict:
    with path.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def load_config(config_dir: Path) -> AppConfig:
    return AppConfig(
        airports=AirportsFile(**_read(config_dir / "airports.yaml")),
        destinations=DestinationsFile(**_read(config_dir / "destinations.yaml")),
        loyalty=LoyaltyFile(**_read(config_dir / "loyalty_programs.yaml")),
        monitoring=MonitoringFile(**_read(config_dir / "monitoring.yaml")),
        calendar=CalendarFile(**_read(config_dir / "calendar.yaml")),
    )
