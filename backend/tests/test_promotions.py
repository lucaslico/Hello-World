from datetime import date
from decimal import Decimal
from pathlib import Path

from app.collectors.promotions.rss import parse_rss
from app.models import Promotion, PromotionSignal
from app.services.promotions import detect_programs, ingest_feed_items, match_keywords, promotion_history

FIXTURES = Path(__file__).parent / "fixtures"
KEYWORDS = ["transferência bonificada", "compra de pontos", "compra de milhas"]


def test_parse_rss_fixture():
    items = parse_rss((FIXTURES / "feed.xml").read_bytes())
    assert len(items) == 4
    assert items[0].published_at.isoformat() == "2026-12-08T13:00:00+00:00"
    assert items[2].published_at is None


def test_keyword_matching_ignores_accents_and_case():
    assert match_keywords("TRANSFERENCIA BONIFICADA da Livelo", KEYWORDS) == ["transferência bonificada"]
    assert detect_programs("Livelo dá bônus para a Smiles") == ["SMILES", "LIVELO"]
    assert detect_programs("Azulejo em promoção") == []


def test_ingest_creates_signals_once(session):
    items = parse_rss((FIXTURES / "feed.xml").read_bytes())
    assert ingest_feed_items(session, "Teste", items, KEYWORDS) == 2
    assert ingest_feed_items(session, "Teste", items, KEYWORDS) == 0
    titles = [s.title for s in session.query(PromotionSignal).order_by(PromotionSignal.id)]
    assert titles[0].startswith("Transferência bonificada") and "LATAM Pass" in titles[1]


def _promo(start, bonus):
    return Promotion(
        promotion_type="transfer_bonus", title=f"{bonus}%", origin_program="LIVELO", destination_program="SMILES",
        bonus_percentage=Decimal(bonus), start_date=start, end_date=start,
    )


def test_history_statistics(session):
    session.add_all([_promo(date(2026, 1, 10), 80), _promo(date(2026, 3, 11), 100), _promo(date(2027, 1, 10), 60)])
    session.commit()
    h = promotion_history(session, "SMILES", points_cost_per_1000=Decimal("35"))
    assert h.count == 3 and h.count_by_year == {2026: 2, 2027: 1}
    assert h.average_bonus == Decimal("80.00") and h.max_bonus == Decimal("100")
    assert h.average_interval_days == Decimal("182.50")
    assert h.lowest_cost_per_1000 == Decimal("17.50")
