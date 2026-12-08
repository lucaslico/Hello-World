"""Sinais de promoção a partir de feeds e estatísticas do histórico de promoções."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from statistics import mean

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.collectors.promotions.rss import FeedItem
from app.models import Promotion, PromotionSignal, PromotionType
from app.services.miles_calculator import money

PROGRAM_ALIASES = {
    "LATAM_PASS": ("latam pass", "latampass", "latam"),
    "SMILES": ("smiles", "gol"),
    "AZUL_FIDELIDADE": ("azul fidelidade", "tudoazul", "tudo azul", "azul"),
    "LIVELO": ("livelo",),
    "ESFERA": ("esfera",),
}


def normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.lower())
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def _contains(haystack: str, needle: str) -> bool:
    return re.search(rf"(?<!\w){re.escape(needle)}(?!\w)", haystack) is not None


def match_keywords(text: str, keywords: list[str]) -> list[str]:
    norm = normalize(text)
    return [k for k in keywords if _contains(norm, normalize(k))]


def detect_programs(text: str) -> list[str]:
    norm = normalize(text)
    return [code for code, aliases in PROGRAM_ALIASES.items() if any(_contains(norm, a) for a in aliases)]


def ingest_feed_items(session: Session, feed_name: str, items: list[FeedItem], keywords: list[str]) -> int:
    """Cria sinais para itens que citam palavras-chave e algum programa. Itens repetidos são ignorados."""
    created = 0
    for item in items:
        matched = match_keywords(item.title, keywords)
        programs = detect_programs(item.title)
        if not matched or not programs:
            continue
        if session.scalar(select(PromotionSignal.id).where(PromotionSignal.guid == item.guid)) is not None:
            continue
        session.add(
            PromotionSignal(
                feed_name=feed_name,
                guid=item.guid[:500],
                title=item.title,
                link=item.link,
                published_at=item.published_at,
                matched_keywords=matched,
                programs=programs,
                status="pending",
                created_at=datetime.now(timezone.utc),
            )
        )
        created += 1
    session.commit()
    return created


@dataclass
class PromotionHistory:
    program: str
    promotion_type: str
    count: int
    count_by_year: dict[int, int]
    average_bonus: Decimal | None
    max_bonus: Decimal | None
    average_interval_days: Decimal | None
    best_promotion_id: int | None
    lowest_cost_per_1000: Decimal | None  # só para transferências, com custo de pontos informado


def promotion_history(
    session: Session,
    program_code: str,
    promotion_type: str = PromotionType.TRANSFER_BONUS,
    points_cost_per_1000: Decimal | None = None,
) -> PromotionHistory:
    promos = session.scalars(
        select(Promotion)
        .where(Promotion.destination_program == program_code, Promotion.promotion_type == promotion_type)
        .order_by(Promotion.start_date, Promotion.id)
    ).all()
    by_year: dict[int, int] = {}
    for p in promos:
        by_year[p.start_date.year] = by_year.get(p.start_date.year, 0) + 1
    bonuses = [Decimal(p.bonus_percentage) for p in promos if p.bonus_percentage is not None]
    starts = [p.start_date for p in promos]
    intervals = [(b - a).days for a, b in zip(starts, starts[1:])]
    best = max(
        (p for p in promos if p.bonus_percentage is not None),
        key=lambda p: (Decimal(p.bonus_percentage), -p.id),
        default=None,
    )
    lowest = None
    if points_cost_per_1000 is not None and best is not None:
        lowest = money(Decimal(points_cost_per_1000) / (1 + Decimal(best.bonus_percentage) / 100))
    return PromotionHistory(
        program=program_code,
        promotion_type=promotion_type,
        count=len(promos),
        count_by_year=by_year,
        average_bonus=money(Decimal(mean(bonuses))) if bonuses else None,
        max_bonus=max(bonuses) if bonuses else None,
        average_interval_days=money(Decimal(mean(intervals))) if intervals else None,
        best_promotion_id=best.id if best else None,
        lowest_cost_per_1000=lowest,
    )
