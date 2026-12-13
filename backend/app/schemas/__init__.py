"""Esquemas de entrada e saída da API."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class AirportOut(ORM):
    iata_code: str
    city: str
    state: str | None
    country: str
    region: str | None
    city_group: str | None
    tier: str | None
    role: str
    active: bool


class PlanPreview(BaseModel):
    origins_active: int
    origin_groups: int
    destination_regions: int
    route_pairs: int
    date_pairs_per_route: int
    full_sweep_searches: int
    travel_months: list[str]


class PlanReportOut(BaseModel):
    created: dict[str, int]
    skipped_recent: int
    skipped_active: int
    skipped_capacity: int
    notes: list[str]


class ConfirmIn(BaseModel):
    origin_group: str
    destination_code: str
    departure_date: date
    return_date: date
    source: str | None = None


class TaskOut(ORM):
    id: int
    source: str
    layer: str
    search_kind: str
    origin_group: str
    destination_code: str
    departure_date: date | None
    return_date: date | None
    travel_month: str | None
    priority: int
    status: str
    attempts: int
    run_after: datetime
    last_status: str | None


class EffectiveCostIn(BaseModel):
    miles: int = Field(ge=0)
    cost_per_1000: Decimal | None = None
    program: str | None = None
    taxes_brl: Decimal = Decimal(0)


class BonusTierIn(BaseModel):
    bonus_percentage: Decimal
    requires: list[str] = Field(default_factory=list)


class TransferIn(BaseModel):
    points: int = Field(gt=0)
    points_cost_brl: Decimal
    bonus_tiers: list[BonusTierIn]
    eligible: list[str] = Field(default_factory=list)
    max_bonus_points: int | None = None
    fees_brl: Decimal = Decimal(0)


class PurchaseIn(BaseModel):
    miles: int = Field(gt=0)
    price_per_1000: Decimal
    discount_percentage: Decimal = Decimal(0)
    extra_bonus_percentage: Decimal = Decimal(0)
    purchase_limit: int | None = None


class AwardOptionIn(BaseModel):
    program: str
    miles: int = Field(gt=0)
    taxes_brl: Decimal = Decimal(0)
    cost_per_1000: Decimal | None = None


class CompareIn(BaseModel):
    cash_price_brl: Decimal | None
    awards: list[AwardOptionIn]


class MileCostIn(BaseModel):
    cost_per_1000: Decimal = Field(gt=0)
    effective_date: date
    source: str = "manual"
    notes: str | None = None


class PromotionIn(BaseModel):
    promotion_type: str
    title: str
    origin_program: str | None = None
    destination_program: str | None = None
    bonus_percentage: Decimal | None = None
    bonus_tiers: list[BonusTierIn] | None = None
    max_bonus_points: int | None = None
    purchase_price_per_1000: Decimal | None = None
    discount_percentage: Decimal | None = None
    extra_bonus_percentage: Decimal | None = None
    purchase_limit_miles: int | None = None
    requires_registration: bool | None = None
    start_date: date
    end_date: date
    eligibility_rules: str | None = None
    conditions: str | None = None
    source_url: str | None = None
    verified_at: datetime | None = None
    signal_id: int | None = None


class PromotionOut(ORM):
    id: int
    promotion_type: str
    title: str
    origin_program: str | None
    destination_program: str | None
    bonus_percentage: Decimal | None
    bonus_tiers: list | None
    max_bonus_points: int | None
    purchase_price_per_1000: Decimal | None
    discount_percentage: Decimal | None
    extra_bonus_percentage: Decimal | None
    purchase_limit_miles: int | None
    start_date: date
    end_date: date
    source_url: str | None
    identified_at: datetime
    verified_at: datetime | None


class SignalOut(ORM):
    id: int
    feed_name: str
    title: str
    link: str
    published_at: datetime | None
    matched_keywords: list
    programs: list
    status: str


class SignalUpdate(BaseModel):
    status: str = Field(pattern="^(pending|discarded|converted)$")


class ManualAwardIn(BaseModel):
    origin_group: str
    destination_code: str
    loyalty_program: str
    origin_airport: str
    destination_airport: str
    departure_date: date
    return_date: date | None = None
    airline: str
    miles_required: int = Field(gt=0)
    taxes_brl: Decimal = Field(ge=0)
    cabin: str = "economy"
    stops: int | None = None
    observed_at: datetime
    note: str | None = None
