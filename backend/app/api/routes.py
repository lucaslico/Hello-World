"""Rotas da API. As de leitura são livres; as de escrita exigem o token de administrador."""

from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_config, require_admin
from app.collectors.awards.manual import register_manual_awards
from app.collectors.base import NormalizedAwardFare
from app.collectors.promotions.rss import fetch_feed
from app.core.config_files import AppConfig
from app.database.session import get_session
from app.models import Airport, LoyaltyProgram, MileValuation, Promotion, PromotionSignal, PromotionType, SearchTask
from app.schemas import (
    AirportOut,
    CompareIn,
    ConfirmIn,
    EffectiveCostIn,
    ManualAwardIn,
    MileCostIn,
    PlanPreview,
    PlanReportOut,
    PromotionIn,
    PromotionOut,
    PurchaseIn,
    SignalOut,
    SignalUpdate,
    TaskOut,
    TransferIn,
)
from app.services import miles_calculator as mc
from app.services.config_sync import current_mile_cost
from app.services.date_engine import count_date_pairs, travel_months
from app.services.planner import Planner, build_route_pairs
from app.services.promotions import ingest_feed_items, promotion_history

router = APIRouter()
admin = [Depends(require_admin)]


def money_json(value):
    """Valores Decimal saem como texto, para não perder centavos na conversão para float."""
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, dict):
        return {k: money_json(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [money_json(v) for v in value]
    return value


@router.get("/health")
def health() -> dict:
    return {"status": "ok"}


# --- Cadastros e plano ---------------------------------------------------------------------------


@router.get("/airports", response_model=list[AirportOut])
def list_airports(role: str | None = None, session: Session = Depends(get_session)):
    query = select(Airport).order_by(Airport.role, Airport.region, Airport.iata_code)
    if role:
        query = query.where(Airport.role == role)
    return session.scalars(query).all()


@router.get("/plan/preview", response_model=PlanPreview)
def plan_preview(config: AppConfig = Depends(get_config)):
    today = datetime.now(timezone.utc).date()
    window = config.monitoring.search_window
    pairs = build_route_pairs(config)
    per_route = count_date_pairs(today, window)
    return PlanPreview(
        origins_active=sum(1 for a in config.airports.origins if a.active),
        origin_groups=len({p.origin_group for p in pairs}),
        destination_regions=len({p.destination_code for p in pairs}),
        route_pairs=len(pairs),
        date_pairs_per_route=per_route,
        full_sweep_searches=per_route * len(pairs),
        travel_months=travel_months(today, window),
    )


@router.post("/plan/run", response_model=PlanReportOut, dependencies=admin)
def plan_run(session: Session = Depends(get_session), config: AppConfig = Depends(get_config)):
    report = Planner(session, config).run()
    return PlanReportOut(**asdict(report))


@router.post("/plan/confirm", response_model=TaskOut | None, dependencies=admin)
def plan_confirm(body: ConfirmIn, session: Session = Depends(get_session), config: AppConfig = Depends(get_config)):
    try:
        return Planner(session, config).enqueue_confirmation(
            body.origin_group, body.destination_code, body.departure_date, body.return_date, body.source
        )
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.get("/tasks", response_model=list[TaskOut])
def list_tasks(
    status: str | None = None,
    source: str | None = None,
    limit: int = Query(100, le=1000),
    session: Session = Depends(get_session),
):
    query = select(SearchTask).order_by(SearchTask.priority.desc(), SearchTask.id).limit(limit)
    if status:
        query = query.where(SearchTask.status == status)
    if source:
        query = query.where(SearchTask.source == source)
    return session.scalars(query).all()


# --- Milhas ---------------------------------------------------------------------------------------


def _cost(session: Session, program: str | None, explicit: Decimal | None) -> Decimal:
    if explicit is not None:
        return explicit
    if program is None:
        raise HTTPException(422, "Informe cost_per_1000 ou program")
    try:
        return Decimal(current_mile_cost(session, program))
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc


@router.get("/programs")
def list_programs(session: Session = Depends(get_session)):
    return [
        {
            "code": p.code,
            "name": p.name,
            "kind": p.kind,
            "current_cost_per_1000": money_json(current_mile_cost(session, p.code)),
        }
        for p in session.scalars(select(LoyaltyProgram).order_by(LoyaltyProgram.kind, LoyaltyProgram.code))
    ]


@router.post("/programs/{code}/cost", dependencies=admin)
def set_program_cost(code: str, body: MileCostIn, session: Session = Depends(get_session)):
    program = session.scalar(select(LoyaltyProgram).where(LoyaltyProgram.code == code))
    if program is None:
        raise HTTPException(404, f"Programa desconhecido: {code}")
    valuation = MileValuation(
        loyalty_program_id=program.id,
        cost_per_1000=body.cost_per_1000,
        effective_date=body.effective_date,
        source=body.source,
        notes=body.notes,
    )
    session.add(valuation)
    session.commit()
    return {"program": code, "cost_per_1000": str(body.cost_per_1000), "effective_date": body.effective_date}


@router.post("/miles/effective-cost")
def miles_effective_cost(body: EffectiveCostIn, session: Session = Depends(get_session)):
    cost = _cost(session, body.program, body.cost_per_1000)
    return money_json(
        {
            "miles": body.miles,
            "cost_per_1000": cost,
            "taxes_brl": body.taxes_brl,
            "effective_cost_brl": mc.effective_award_cost(body.miles, cost, body.taxes_brl),
        }
    )


@router.post("/miles/transfer")
def miles_transfer(body: TransferIn):
    tiers = [mc.BonusTier(t.bonus_percentage, frozenset(t.requires)) for t in body.bonus_tiers]
    scenarios = mc.simulate_transfer(
        body.points, body.points_cost_brl, tiers, set(body.eligible), body.max_bonus_points, body.fees_brl
    )
    return money_json([asdict(s) for s in scenarios])


@router.post("/miles/purchase")
def miles_purchase(body: PurchaseIn):
    return money_json(
        asdict(
            mc.purchase_cost(
                body.miles, body.price_per_1000, body.discount_percentage, body.extra_bonus_percentage, body.purchase_limit
            )
        )
    )


@router.post("/miles/compare")
def miles_compare(body: CompareIn, session: Session = Depends(get_session)):
    options = [
        mc.AwardOption(a.program, a.miles, a.taxes_brl, _cost(session, a.program, a.cost_per_1000)) for a in body.awards
    ]
    return money_json(asdict(mc.compare_cash_and_awards(body.cash_price_brl, options)))


@router.post("/award-fares/manual", dependencies=admin)
def add_manual_award(body: ManualAwardIn, session: Session = Depends(get_session)):
    fare = NormalizedAwardFare(
        loyalty_program=body.loyalty_program,
        origin_airport=body.origin_airport,
        destination_airport=body.destination_airport,
        departure_date=body.departure_date,
        return_date=body.return_date,
        airline=body.airline,
        miles_required=body.miles_required,
        taxes_brl=body.taxes_brl,
        cabin=body.cabin,
        stops=body.stops,
        availability_status="confirmed",
    )
    search = register_manual_awards(
        session, body.origin_group, body.destination_code, [fare], body.observed_at, body.note
    )
    return {"flight_search_id": search.id, "status": search.search_status}


# --- Promoções --------------------------------------------------------------------------------------


@router.get("/promotions", response_model=list[PromotionOut])
def list_promotions(
    active_on: str | None = None, program: str | None = None, session: Session = Depends(get_session)
):
    query = select(Promotion).order_by(Promotion.start_date.desc(), Promotion.id.desc())
    if program:
        query = query.where(Promotion.destination_program == program)
    if active_on:
        day = datetime.fromisoformat(active_on).date()
        query = query.where(Promotion.start_date <= day, Promotion.end_date >= day)
    return session.scalars(query).all()


@router.post("/promotions", response_model=PromotionOut, dependencies=admin)
def create_promotion(body: PromotionIn, session: Session = Depends(get_session)):
    if body.promotion_type not in PromotionType.ALL:
        raise HTTPException(422, f"Tipo inválido. Use: {', '.join(PromotionType.ALL)}")
    if body.end_date < body.start_date:
        raise HTTPException(422, "end_date anterior a start_date")
    data = body.model_dump()
    if data.get("bonus_tiers") is not None:
        data["bonus_tiers"] = [
            {"bonus_percentage": str(t["bonus_percentage"]), "requires": t["requires"]} for t in data["bonus_tiers"]
        ]
    program_id = None
    if body.destination_program:
        program_id = session.scalar(select(LoyaltyProgram.id).where(LoyaltyProgram.code == body.destination_program))
    promotion = Promotion(loyalty_program_id=program_id, identified_at=datetime.now(timezone.utc), **data)
    session.add(promotion)
    if body.signal_id:
        signal = session.get(PromotionSignal, body.signal_id)
        if signal:
            signal.status = "converted"
            signal.reviewed_at = datetime.now(timezone.utc)
    session.commit()
    return promotion


@router.get("/promotions/history/{program}")
def promotions_history(
    program: str,
    promotion_type: str = PromotionType.TRANSFER_BONUS,
    points_cost_per_1000: Decimal | None = None,
    session: Session = Depends(get_session),
):
    return money_json(asdict(promotion_history(session, program, promotion_type, points_cost_per_1000)))


@router.get("/promotion-signals", response_model=list[SignalOut])
def list_signals(status: str = "pending", session: Session = Depends(get_session)):
    return session.scalars(
        select(PromotionSignal).where(PromotionSignal.status == status).order_by(PromotionSignal.id.desc())
    ).all()


@router.post("/promotion-signals/fetch", dependencies=admin)
def fetch_signals(session: Session = Depends(get_session), config: AppConfig = Depends(get_config)):
    results = {}
    for feed in config.monitoring.promotion_feeds:
        try:
            items = fetch_feed(feed.url)
            results[feed.name] = ingest_feed_items(session, feed.name, items, config.monitoring.promotion_keywords)
        except Exception as exc:  # uma fonte com problema não impede as outras
            results[feed.name] = f"erro: {type(exc).__name__}"
    return results


@router.patch("/promotion-signals/{signal_id}", response_model=SignalOut, dependencies=admin)
def update_signal(signal_id: int, body: SignalUpdate, session: Session = Depends(get_session)):
    signal = session.get(PromotionSignal, signal_id)
    if signal is None:
        raise HTTPException(404, "Sinal não encontrado")
    signal.status = body.status
    signal.reviewed_at = datetime.now(timezone.utc)
    session.commit()
    return signal
