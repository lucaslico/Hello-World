from decimal import Decimal as D

import pytest

from app.services.miles_calculator import (
    AwardOption,
    BonusTier,
    compare_cash_and_awards,
    effective_award_cost,
    purchase_cost,
    simulate_transfer,
)


def test_effective_cost_example_from_spec():
    # 50.000 milhas a R$ 20 o milheiro + R$ 250 de taxas = R$ 1.250.
    assert effective_award_cost(50_000, D("20"), D("250")) == D("1250.00")


def test_transfer_example_from_spec():
    # 100.000 pontos com 100% de bônus = 200.000 milhas; R$ 2.000 / 200 = R$ 10 o milheiro.
    scenarios = {s.name: s for s in simulate_transfer(100_000, D("2000"), [BonusTier(D("100"))], set())}
    assert scenarios["com_bonus"].miles_received == 200_000
    assert scenarios["com_bonus"].cost_per_1000 == D("10.00")
    assert scenarios["sem_bonus"].cost_per_1000 == D("20.00")


def test_transfer_with_cap_fees_and_eligibility():
    tiers = [BonusTier(D("100"), frozenset({"clube"})), BonusTier(D("80"))]
    s = {x.name: x for x in simulate_transfer(100_000, D("2000"), tiers, set(), max_bonus_points=50_000, fees_brl=D("20"))}
    assert s["com_bonus"].bonus_percentage == D("100")
    assert s["com_bonus_e_limite"].miles_received == 150_000
    assert s["com_bonus_limite_e_taxas"].total_cost_brl == D("2020.00")
    final = s["final_com_elegibilidade"]
    assert final.bonus_percentage == D("80")  # sem clube, vale a faixa de 80%
    assert final.miles_received == 140_000
    assert final.cost_per_1000 == D("14.43")


def test_eligible_member_gets_top_tier():
    tiers = [BonusTier(D("100"), frozenset({"clube"})), BonusTier(D("80"))]
    final = simulate_transfer(10_000, D("350"), tiers, {"clube"})[-1]
    assert final.bonus_percentage == D("100") and final.miles_received == 20_000


def test_purchase_with_discount_bonus_and_limit():
    r = purchase_cost(100_000, D("70"), discount_percentage=D("50"), extra_bonus_percentage=D("10"), purchase_limit=80_000)
    assert r.limited and r.miles_bought == 80_000 and r.miles_received == 88_000
    assert r.total_cost_brl == D("2800.00")
    assert r.cost_per_1000 == D("31.82")


def test_compare_programs_and_cash():
    c = compare_cash_and_awards(
        D("3000"),
        [
            AwardOption("SMILES", 100_000, D("300"), D("17")),  # 2.000
            AwardOption("LATAM_PASS", 80_000, D("200"), D("25")),  # 2.200
        ],
    )
    assert c.best_program == "SMILES" and c.best_alternative == "SMILES"
    smiles = c.options[0]
    assert smiles.effective_cost_brl == D("2000.00")
    assert smiles.difference_brl == D("-1000.00") and smiles.difference_percentage == D("-33.33")


def test_cash_wins_when_cheaper():
    c = compare_cash_and_awards(D("1500"), [AwardOption("AZUL_FIDELIDADE", 100_000, D("100"), D("20"))])
    assert c.best_alternative == "dinheiro"


def test_miles_are_never_free():
    with pytest.raises(TypeError):
        effective_award_cost(10_000)  # custo do milheiro é obrigatório
