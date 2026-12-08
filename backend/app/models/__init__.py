"""Modelos do banco de dados.

Princípios aplicados aqui:
- histórico imutável: observações (tarifas, cotações, promoções) nunca são sobrescritas;
- rastreabilidade: todo preço aponta para a pesquisa, a fonte e o horário da coleta;
- honestidade: o status de cada pesquisa distingue "vazio" de "falhou" e de "bloqueado".
"""

from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base

MONEY = Numeric(14, 2)
RATE = Numeric(14, 6)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class SearchStatus:
    """Resultado de execução de uma pesquisa. Apenas SUCCESS gera preços."""

    SUCCESS = "success"  # consulta feita e com resultados
    EMPTY = "empty"  # consulta feita e a fonte não retornou voos
    ERROR = "error"  # falha inesperada (não significa ausência de voo)
    TIMEOUT = "timeout"
    RATE_LIMITED = "rate_limited"
    BLOCKED = "blocked"  # 403, página de verificação ou bloqueio antirrobô
    AUTH_ERROR = "auth_error"

    ALL = (SUCCESS, EMPTY, ERROR, TIMEOUT, RATE_LIMITED, BLOCKED, AUTH_ERROR)


class TaskStatus:
    PENDING = "pending"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"


# --- Cadastros ---------------------------------------------------------------------------------


class Airport(Base):
    __tablename__ = "airports"

    id: Mapped[int] = mapped_column(primary_key=True)
    iata_code: Mapped[str] = mapped_column(String(3), unique=True, index=True)
    city: Mapped[str] = mapped_column(String(120))
    state: Mapped[str | None] = mapped_column(String(2))
    country: Mapped[str] = mapped_column(String(2), default="BR")
    region: Mapped[str | None] = mapped_column(String(40))
    city_group: Mapped[str | None] = mapped_column(String(8), index=True)
    tier: Mapped[str | None] = mapped_column(String(20))
    role: Mapped[str] = mapped_column(String(12))  # origin | destination
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class Destination(Base):
    __tablename__ = "destinations"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(8), unique=True)
    name: Mapped[str] = mapped_column(String(120))
    active: Mapped[bool] = mapped_column(Boolean, default=True)

    airports: Mapped[list[Airport]] = relationship(secondary="destination_airports")


class DestinationAirport(Base):
    __tablename__ = "destination_airports"

    destination_id: Mapped[int] = mapped_column(ForeignKey("destinations.id"), primary_key=True)
    airport_id: Mapped[int] = mapped_column(ForeignKey("airports.id"), primary_key=True)


class FlightRoute(Base):
    __tablename__ = "flight_routes"
    __table_args__ = (UniqueConstraint("origin_airport_id", "destination_airport_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    origin_airport_id: Mapped[int] = mapped_column(ForeignKey("airports.id"))
    destination_airport_id: Mapped[int] = mapped_column(ForeignKey("airports.id"))


class LoyaltyProgram(Base):
    __tablename__ = "loyalty_programs"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(30), unique=True)
    name: Mapped[str] = mapped_column(String(120))
    kind: Mapped[str] = mapped_column(String(12))  # airline | points
    airline: Mapped[str | None] = mapped_column(String(3))
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    default_mile_cost_brl: Mapped[Decimal] = mapped_column(MONEY)


class MileValuation(Base):
    """Histórico do custo de referência do milheiro. Nunca é sobrescrito: cada mudança é uma linha."""

    __tablename__ = "mile_valuations"

    id: Mapped[int] = mapped_column(primary_key=True)
    loyalty_program_id: Mapped[int] = mapped_column(ForeignKey("loyalty_programs.id"), index=True)
    cost_per_1000: Mapped[Decimal] = mapped_column(MONEY)
    effective_date: Mapped[date] = mapped_column(Date)
    source: Mapped[str] = mapped_column(String(80))
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


# --- Pesquisas e observações ---------------------------------------------------------------------


class FlightSearch(Base):
    __tablename__ = "flight_searches"

    id: Mapped[int] = mapped_column(primary_key=True)
    route_id: Mapped[int | None] = mapped_column(ForeignKey("flight_routes.id"))
    origin_group: Mapped[str] = mapped_column(String(8), index=True)
    destination_code: Mapped[str] = mapped_column(String(8), index=True)
    departure_date: Mapped[date | None] = mapped_column(Date, index=True)
    return_date: Mapped[date | None] = mapped_column(Date)
    search_kind: Mapped[str] = mapped_column(String(10))  # cash | award
    search_status: Mapped[str] = mapped_column(String(20))
    search_source: Mapped[str] = mapped_column(String(40))
    searched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    task_id: Mapped[int | None] = mapped_column(ForeignKey("search_tasks.id"))
    message: Mapped[str | None] = mapped_column(Text)


class CashFare(Base):
    __tablename__ = "cash_fares"
    __table_args__ = (UniqueConstraint("flight_search_id", "fingerprint"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    flight_search_id: Mapped[int] = mapped_column(ForeignKey("flight_searches.id"), index=True)
    fingerprint: Mapped[str] = mapped_column(String(64))
    origin_airport: Mapped[str] = mapped_column(String(3))
    destination_airport: Mapped[str] = mapped_column(String(3))
    departure_date: Mapped[date] = mapped_column(Date)
    return_date: Mapped[date | None] = mapped_column(Date)
    airline: Mapped[str] = mapped_column(String(80))
    operating_airline: Mapped[str | None] = mapped_column(String(80))
    original_price: Mapped[Decimal] = mapped_column(MONEY)
    original_currency: Mapped[str] = mapped_column(String(3))
    exchange_rate_id: Mapped[int | None] = mapped_column(ForeignKey("exchange_rates.id"))
    price_brl: Mapped[Decimal] = mapped_column(MONEY)
    taxes_included: Mapped[bool] = mapped_column(Boolean, default=True)
    fare_type: Mapped[str | None] = mapped_column(String(60))
    fare_class: Mapped[str | None] = mapped_column(String(10))
    cabin: Mapped[str] = mapped_column(String(20), default="economy")
    baggage_included: Mapped[bool | None] = mapped_column(Boolean)
    baggage_information: Mapped[str | None] = mapped_column(Text)
    changeable: Mapped[bool | None] = mapped_column(Boolean)
    refundable: Mapped[bool | None] = mapped_column(Boolean)
    stops: Mapped[int] = mapped_column(Integer)
    duration_minutes: Mapped[int | None] = mapped_column(Integer)
    booking_url: Mapped[str | None] = mapped_column(Text)
    source: Mapped[str] = mapped_column(String(40))
    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    is_indicative: Mapped[bool] = mapped_column(Boolean, default=False)  # preço de cache, não confirmado


class AwardFare(Base):
    __tablename__ = "award_fares"
    __table_args__ = (UniqueConstraint("flight_search_id", "fingerprint"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    flight_search_id: Mapped[int] = mapped_column(ForeignKey("flight_searches.id"), index=True)
    fingerprint: Mapped[str] = mapped_column(String(64))
    loyalty_program: Mapped[str] = mapped_column(String(30), index=True)
    airline: Mapped[str] = mapped_column(String(80))
    operating_airline: Mapped[str | None] = mapped_column(String(80))
    partner_award: Mapped[bool | None] = mapped_column(Boolean)
    origin_airport: Mapped[str] = mapped_column(String(3))
    destination_airport: Mapped[str] = mapped_column(String(3))
    departure_date: Mapped[date] = mapped_column(Date)
    return_date: Mapped[date | None] = mapped_column(Date)
    miles_required: Mapped[int] = mapped_column(Integer)
    taxes_brl: Mapped[Decimal] = mapped_column(MONEY)
    cabin: Mapped[str] = mapped_column(String(20), default="economy")
    stops: Mapped[int | None] = mapped_column(Integer)
    duration_minutes: Mapped[int | None] = mapped_column(Integer)
    availability_status: Mapped[str] = mapped_column(String(20))  # confirmed | unconfirmed | waitlist
    source: Mapped[str] = mapped_column(String(40))
    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ExchangeRate(Base):
    __tablename__ = "exchange_rates"
    __table_args__ = (UniqueConstraint("currency", "quoted_at", "bulletin_type"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    currency: Mapped[str] = mapped_column(String(3), index=True)
    rate_to_brl: Mapped[Decimal] = mapped_column(RATE)
    quoted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    bulletin_type: Mapped[str] = mapped_column(String(30))
    source: Mapped[str] = mapped_column(String(40))
    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


# --- Promoções -------------------------------------------------------------------------------------


class PromotionType:
    TRANSFER_BONUS = "transfer_bonus"
    MILES_PURCHASE = "miles_purchase"
    CLUB = "club"
    OTHER = "other"

    ALL = (TRANSFER_BONUS, MILES_PURCHASE, CLUB, OTHER)


class Promotion(Base):
    __tablename__ = "promotions"

    id: Mapped[int] = mapped_column(primary_key=True)
    loyalty_program_id: Mapped[int | None] = mapped_column(ForeignKey("loyalty_programs.id"))
    promotion_type: Mapped[str] = mapped_column(String(20), index=True)
    title: Mapped[str] = mapped_column(String(200))
    origin_program: Mapped[str | None] = mapped_column(String(30))
    destination_program: Mapped[str | None] = mapped_column(String(30), index=True)
    bonus_percentage: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))
    bonus_tiers: Mapped[list | None] = mapped_column(JSON)
    max_bonus_points: Mapped[int | None] = mapped_column(Integer)
    purchase_price_per_1000: Mapped[Decimal | None] = mapped_column(MONEY)
    discount_percentage: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))
    extra_bonus_percentage: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))
    purchase_limit_miles: Mapped[int | None] = mapped_column(Integer)
    requires_registration: Mapped[bool | None] = mapped_column(Boolean)
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    eligibility_rules: Mapped[str | None] = mapped_column(Text)
    conditions: Mapped[str | None] = mapped_column(Text)
    source_url: Mapped[str | None] = mapped_column(Text)
    identified_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    signal_id: Mapped[int | None] = mapped_column(ForeignKey("promotion_signals.id"))


class PromotionSignal(Base):
    """Item de feed que parece promoção. Só vira Promotion depois de revisão humana."""

    __tablename__ = "promotion_signals"

    id: Mapped[int] = mapped_column(primary_key=True)
    feed_name: Mapped[str] = mapped_column(String(80))
    guid: Mapped[str] = mapped_column(String(500), unique=True)
    title: Mapped[str] = mapped_column(Text)
    link: Mapped[str] = mapped_column(Text)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    matched_keywords: Mapped[list] = mapped_column(JSON, default=list)
    programs: Mapped[list] = mapped_column(JSON, default=list)
    status: Mapped[str] = mapped_column(String(12), default="pending", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


# --- Inteligência de preços, oportunidades e notificações (usadas a partir das fases 4 e 6) ----------


class PriceStatistic(Base):
    __tablename__ = "price_statistics"

    id: Mapped[int] = mapped_column(primary_key=True)
    origin_group: Mapped[str] = mapped_column(String(8))
    destination_code: Mapped[str] = mapped_column(String(8))
    travel_period: Mapped[str] = mapped_column(String(20))
    duration_group: Mapped[str] = mapped_column(String(20))
    advance_purchase_group: Mapped[str] = mapped_column(String(20))
    cabin: Mapped[str] = mapped_column(String(20))
    fare_type: Mapped[str | None] = mapped_column(String(60))
    min_price: Mapped[Decimal | None] = mapped_column(MONEY)
    mean: Mapped[Decimal | None] = mapped_column(MONEY)
    percentile_10: Mapped[Decimal | None] = mapped_column(MONEY)
    percentile_25: Mapped[Decimal | None] = mapped_column(MONEY)
    median: Mapped[Decimal | None] = mapped_column(MONEY)
    percentile_75: Mapped[Decimal | None] = mapped_column(MONEY)
    percentile_90: Mapped[Decimal | None] = mapped_column(MONEY)
    std_dev: Mapped[Decimal | None] = mapped_column(MONEY)
    sample_size: Mapped[int] = mapped_column(Integer)
    algorithm_version: Mapped[str] = mapped_column(String(20))
    calculated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Deal(Base):
    __tablename__ = "deals"

    id: Mapped[int] = mapped_column(primary_key=True)
    flight_search_id: Mapped[int] = mapped_column(ForeignKey("flight_searches.id"))
    fare_type: Mapped[str] = mapped_column(String(10))  # cash | award
    deal_score: Mapped[int] = mapped_column(Integer)
    deal_category: Mapped[str] = mapped_column(String(30))
    effective_price_brl: Mapped[Decimal] = mapped_column(MONEY)
    historical_percentile: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))
    confidence: Mapped[str | None] = mapped_column(String(20))
    algorithm_version: Mapped[str] = mapped_column(String(20))
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(primary_key=True)
    deal_id: Mapped[int] = mapped_column(ForeignKey("deals.id"))
    channel: Mapped[str] = mapped_column(String(20))
    dedupe_key: Mapped[str] = mapped_column(String(120), index=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    delivery_status: Mapped[str] = mapped_column(String(20))


# --- Fila de pesquisas e controle das fontes ----------------------------------------------------


class SearchTask(Base):
    """Tarefa de pesquisa na fila.

    `active_key` repete `dedupe_key` enquanto a tarefa está pendente ou em execução e vira NULL
    ao terminar. A restrição de unicidade sobre ela impede tarefas ativas duplicadas tanto no
    PostgreSQL quanto no SQLite (os dois aceitam vários NULL numa coluna única).
    """

    __tablename__ = "search_tasks"

    id: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[str] = mapped_column(String(40), index=True)
    layer: Mapped[str] = mapped_column(String(12))  # sweep | confirm | reference
    search_kind: Mapped[str] = mapped_column(String(10))  # cash | award
    origin_group: Mapped[str] = mapped_column(String(8))
    destination_code: Mapped[str] = mapped_column(String(8))
    departure_date: Mapped[date | None] = mapped_column(Date)
    return_date: Mapped[date | None] = mapped_column(Date)
    travel_month: Mapped[str | None] = mapped_column(String(7))  # AAAA-MM, para a varredura
    priority: Mapped[int] = mapped_column(Integer, index=True)
    status: Mapped[str] = mapped_column(String(10), default=TaskStatus.PENDING, index=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    run_after: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    dedupe_key: Mapped[str] = mapped_column(String(160), index=True)
    active_key: Mapped[str | None] = mapped_column(String(160), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_status: Mapped[str | None] = mapped_column(String(20))
    last_error: Mapped[str | None] = mapped_column(Text)


class SourceState(Base):
    __tablename__ = "source_states"

    source: Mapped[str] = mapped_column(String(40), primary_key=True)
    blocked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_request_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_status: Mapped[str | None] = mapped_column(String(20))
    consecutive_failures: Mapped[int] = mapped_column(Integer, default=0)


class SourceUsage(Base):
    __tablename__ = "source_usage"
    __table_args__ = (UniqueConstraint("source", "day"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[str] = mapped_column(String(40))
    day: Mapped[date] = mapped_column(Date)
    requests: Mapped[int] = mapped_column(Integer, default=0)
