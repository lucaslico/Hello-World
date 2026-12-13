"""Câmbio pela PTAX do Banco Central e conversão para BRL preservando o valor original."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal
from zoneinfo import ZoneInfo

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ExchangeRate
from app.services.timeutils import as_utc

PTAX_URL = (
    "https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/"
    "CotacaoMoedaPeriodo(moeda=@moeda,dataInicial=@dataInicial,dataFinalCotacao=@dataFinalCotacao)"
)
BRASILIA = ZoneInfo("America/Sao_Paulo")
CENT = Decimal("0.01")


@dataclass(frozen=True)
class Quote:
    currency: str
    rate_to_brl: Decimal
    quoted_at: datetime
    bulletin_type: str


@dataclass(frozen=True)
class Conversion:
    original_amount: Decimal
    original_currency: str
    rate_to_brl: Decimal
    rate_quoted_at: datetime | None
    exchange_rate_id: int | None
    amount_brl: Decimal


class StaleRateError(RuntimeError):
    pass


def parse_ptax(currency: str, payload: dict) -> list[Quote]:
    """Converte a resposta OData da PTAX em cotações (usa a taxa de venda)."""
    quotes = []
    for item in payload.get("value", []):
        local = datetime.strptime(item["dataHoraCotacao"][:19], "%Y-%m-%d %H:%M:%S").replace(tzinfo=BRASILIA)
        quotes.append(
            Quote(
                currency=currency.upper(),
                rate_to_brl=Decimal(str(item["cotacaoVenda"])),
                quoted_at=local.astimezone(timezone.utc),
                bulletin_type=item.get("tipoBoletim", ""),
            )
        )
    return quotes


def fetch_ptax(currency: str, start: date, end: date, client: httpx.Client | None = None) -> list[Quote]:
    params = {
        "@moeda": f"'{currency.upper()}'",
        "@dataInicial": f"'{start.strftime('%m-%d-%Y')}'",
        "@dataFinalCotacao": f"'{end.strftime('%m-%d-%Y')}'",
        "$format": "json",
    }
    own = client is None
    client = client or httpx.Client(timeout=20)
    try:
        response = client.get(PTAX_URL, params=params)
        response.raise_for_status()
        return parse_ptax(currency, response.json())
    finally:
        if own:
            client.close()


def store_quotes(session: Session, quotes: list[Quote], source: str = "bcb_ptax") -> int:
    created = 0
    for q in quotes:
        exists = session.scalar(
            select(ExchangeRate.id).where(
                ExchangeRate.currency == q.currency,
                ExchangeRate.quoted_at == q.quoted_at,
                ExchangeRate.bulletin_type == q.bulletin_type,
            )
        )
        if exists is None:
            session.add(
                ExchangeRate(
                    currency=q.currency,
                    rate_to_brl=q.rate_to_brl,
                    quoted_at=q.quoted_at,
                    bulletin_type=q.bulletin_type,
                    source=source,
                )
            )
            created += 1
    session.commit()
    return created


def latest_rate(session: Session, currency: str, at: datetime) -> ExchangeRate | None:
    return session.scalar(
        select(ExchangeRate)
        .where(ExchangeRate.currency == currency.upper(), ExchangeRate.quoted_at <= at)
        .order_by(ExchangeRate.quoted_at.desc())
        .limit(1)
    )


def convert_to_brl(
    session: Session, amount: Decimal, currency: str, at: datetime, max_age: timedelta = timedelta(days=4)
) -> Conversion:
    """Converte para BRL. Uma cotação mais velha que max_age é recusada (fins de semana cabem em 4 dias)."""
    currency = currency.upper()
    amount = Decimal(amount)
    if currency == "BRL":
        return Conversion(amount, "BRL", Decimal(1), None, None, amount.quantize(CENT, ROUND_HALF_UP))
    rate = latest_rate(session, currency, at)
    if rate is None:
        raise StaleRateError(f"Sem cotação de {currency} até {at.isoformat()}")
    quoted_at = as_utc(rate.quoted_at)
    if as_utc(at) - quoted_at > max_age:
        raise StaleRateError(f"Cotação de {currency} desatualizada: {quoted_at.isoformat()}")
    brl = (amount * Decimal(rate.rate_to_brl)).quantize(CENT, ROUND_HALF_UP)
    return Conversion(amount, currency, Decimal(rate.rate_to_brl), quoted_at, rate.id, brl)
