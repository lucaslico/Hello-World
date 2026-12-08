"""Cálculos de milhas: custo efetivo de emissão, transferência bonificada, compra e comparação.

Unidade padrão: R$ por 1.000 milhas. Milhas nunca são tratadas como gratuitas: todo cálculo
recebe o custo do milheiro de forma explícita. Valores em reais são arredondados a centavos
(meio para cima); o custo por milheiro também.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")
THOUSAND = Decimal(1000)
HUNDRED = Decimal(100)


def money(value: Decimal) -> Decimal:
    return Decimal(value).quantize(CENT, ROUND_HALF_UP)


def _d(value) -> Decimal:
    return value if isinstance(value, Decimal) else Decimal(str(value))


def effective_award_cost(miles: int, cost_per_1000, taxes_brl) -> Decimal:
    """Custo efetivo = milhas / 1.000 x custo do milheiro + taxas em dinheiro."""
    if miles < 0:
        raise ValueError("Milhas não podem ser negativas")
    return money(Decimal(miles) / THOUSAND * _d(cost_per_1000) + _d(taxes_brl))


def cost_per_thousand(total_cost_brl, miles: int) -> Decimal:
    if miles <= 0:
        raise ValueError("A quantidade de milhas precisa ser positiva")
    return money(_d(total_cost_brl) / (Decimal(miles) / THOUSAND))


# --- Transferência bonificada ------------------------------------------------------------------------


@dataclass(frozen=True)
class BonusTier:
    """Faixa de bônus e o que é exigido para recebê-la (ex.: ser assinante do clube)."""

    bonus_percentage: Decimal
    requires: frozenset[str] = frozenset()

    @classmethod
    def from_dict(cls, data: dict) -> "BonusTier":
        return cls(_d(data["bonus_percentage"]), frozenset(data.get("requires", [])))


@dataclass(frozen=True)
class TransferScenario:
    name: str
    points_transferred: int
    bonus_percentage: Decimal
    bonus_points_base: int
    miles_received: int
    total_cost_brl: Decimal
    cost_per_1000: Decimal


def _miles_with_bonus(points: int, bonus: Decimal, cap: int | None) -> tuple[int, int]:
    base = points if cap is None else min(points, cap)
    bonus_miles = int((Decimal(base) * bonus / HUNDRED).to_integral_value(ROUND_HALF_UP))
    return base, points + bonus_miles


def best_bonus(tiers: list[BonusTier], eligible: set[str] | None) -> Decimal:
    """Maior bônus disponível. Com eligible=None, ignora exigências (bônus anunciado)."""
    options = [t.bonus_percentage for t in tiers if eligible is None or t.requires <= eligible]
    return max(options, default=Decimal(0))


def simulate_transfer(
    points: int,
    points_cost_brl,
    tiers: list[BonusTier],
    eligible: set[str],
    max_bonus_points: int | None = None,
    fees_brl=Decimal(0),
) -> list[TransferScenario]:
    """Cenários da seção 7.2: sem bônus, com bônus, com limite, com taxas e com elegibilidade."""
    if points <= 0:
        raise ValueError("A quantidade de pontos precisa ser positiva")
    cost = _d(points_cost_brl)
    fees = _d(fees_brl)
    headline = best_bonus(tiers, None)
    eligible_bonus = best_bonus(tiers, eligible)

    def scenario(name: str, bonus: Decimal, cap: int | None, include_fees: bool) -> TransferScenario:
        base, miles = _miles_with_bonus(points, bonus, cap)
        total = money(cost + (fees if include_fees else 0))
        return TransferScenario(name, points, bonus, base, miles, total, cost_per_thousand(total, miles))

    return [
        scenario("sem_bonus", Decimal(0), None, False),
        scenario("com_bonus", headline, None, False),
        scenario("com_bonus_e_limite", headline, max_bonus_points, False),
        scenario("com_bonus_limite_e_taxas", headline, max_bonus_points, True),
        scenario("final_com_elegibilidade", eligible_bonus, max_bonus_points, True),
    ]


# --- Compra de milhas -----------------------------------------------------------------------------


@dataclass(frozen=True)
class PurchaseResult:
    miles_requested: int
    miles_bought: int
    miles_received: int
    price_per_1000_after_discount: Decimal
    total_cost_brl: Decimal
    cost_per_1000: Decimal
    limited: bool


def purchase_cost(
    miles: int,
    price_per_1000,
    discount_percentage=Decimal(0),
    extra_bonus_percentage=Decimal(0),
    purchase_limit: int | None = None,
) -> PurchaseResult:
    if miles <= 0:
        raise ValueError("A quantidade de milhas precisa ser positiva")
    price = _d(price_per_1000) * (1 - _d(discount_percentage) / HUNDRED)
    bought = miles if purchase_limit is None else min(miles, purchase_limit)
    received = bought + int((Decimal(bought) * _d(extra_bonus_percentage) / HUNDRED).to_integral_value(ROUND_HALF_UP))
    total = money(Decimal(bought) / THOUSAND * price)
    return PurchaseResult(
        miles_requested=miles,
        miles_bought=bought,
        miles_received=received,
        price_per_1000_after_discount=money(price),
        total_cost_brl=total,
        cost_per_1000=cost_per_thousand(total, received),
        limited=bought < miles,
    )


# --- Comparação entre dinheiro e milhas ----------------------------------------------------------------


@dataclass(frozen=True)
class AwardOption:
    program: str
    miles: int
    taxes_brl: Decimal
    cost_per_1000: Decimal


@dataclass(frozen=True)
class OptionResult:
    program: str
    miles: int
    taxes_brl: Decimal
    cost_per_1000: Decimal
    effective_cost_brl: Decimal
    difference_brl: Decimal | None  # custo efetivo menos preço em dinheiro (negativo = milhas mais baratas)
    difference_percentage: Decimal | None


@dataclass
class Comparison:
    cash_price_brl: Decimal | None
    options: list[OptionResult] = field(default_factory=list)
    best_program: str | None = None
    best_alternative: str | None = None  # "dinheiro" ou o código do programa


def compare_cash_and_awards(cash_price_brl, awards: list[AwardOption]) -> Comparison:
    cash = None if cash_price_brl is None else money(_d(cash_price_brl))
    results = []
    for award in awards:
        effective = effective_award_cost(award.miles, award.cost_per_1000, award.taxes_brl)
        diff = pct = None
        if cash is not None and cash > 0:
            diff = money(effective - cash)
            pct = money(diff / cash * HUNDRED)
        results.append(
            OptionResult(award.program, award.miles, money(award.taxes_brl), money(award.cost_per_1000), effective, diff, pct)
        )
    results.sort(key=lambda r: (r.effective_cost_brl, r.program))
    comparison = Comparison(cash_price_brl=cash, options=results)
    if results:
        comparison.best_program = results[0].program
    candidates = [("dinheiro", cash)] if cash is not None else []
    if results:
        candidates.append((results[0].program, results[0].effective_cost_brl))
    if candidates:
        comparison.best_alternative = min(candidates, key=lambda c: (c[1], c[0] != "dinheiro"))[0]
    return comparison
