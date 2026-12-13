from datetime import date

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_config
from app.core.settings import Settings, get_settings
from app.database.session import get_session
from app.main import app
from app.services.config_sync import sync_config


@pytest.fixture
def client(session, config):
    sync_config(session, config)
    app.dependency_overrides[get_session] = lambda: session
    app.dependency_overrides[get_config] = lambda: config
    app.dependency_overrides[get_settings] = lambda: Settings(admin_token="segredo")
    yield TestClient(app)
    app.dependency_overrides.clear()


AUTH = {"Authorization": "Bearer segredo"}


def test_health_and_airports(client):
    assert client.get("/health").json() == {"status": "ok"}
    origins = client.get("/airports", params={"role": "origin"}).json()
    assert len(origins) == 22 and {"POA", "FLN", "CWB"} <= {a["iata_code"] for a in origins}


def test_plan_preview(client):
    body = client.get("/plan/preview").json()
    assert body["route_pairs"] == 76 and body["origin_groups"] == 19


def test_write_routes_require_token(client):
    assert client.post("/plan/run").status_code == 401
    assert client.post("/plan/run", headers=AUTH).status_code == 200


def test_effective_cost_uses_program_valuation(client):
    r = client.post("/miles/effective-cost", json={"miles": 50000, "program": "AZUL_FIDELIDADE", "taxes_brl": "250"})
    assert r.status_code == 200 and r.json()["effective_cost_brl"] == "1250.00"


def test_program_cost_history(client):
    r = client.post(
        "/programs/SMILES/cost", headers=AUTH, json={"cost_per_1000": "15.50", "effective_date": date.today().isoformat()}
    )
    assert r.status_code == 200
    smiles = next(p for p in client.get("/programs").json() if p["code"] == "SMILES")
    assert smiles["current_cost_per_1000"] == "15.50"


def test_promotion_crud_and_history(client):
    payload = {
        "promotion_type": "transfer_bonus", "title": "Livelo para Smiles 100%", "origin_program": "LIVELO",
        "destination_program": "SMILES", "bonus_percentage": "100",
        "bonus_tiers": [{"bonus_percentage": "100", "requires": ["clube"]}, {"bonus_percentage": "80"}],
        "start_date": "2026-12-01", "end_date": "2026-12-05",
    }
    assert client.post("/promotions", json=payload, headers=AUTH).status_code == 200
    assert len(client.get("/promotions", params={"active_on": "2026-12-03"}).json()) == 1
    assert client.get("/promotions/history/SMILES").json()["count"] == 1
    bad = dict(payload, end_date="2026-11-01")
    assert client.post("/promotions", json=bad, headers=AUTH).status_code == 422


def test_manual_award(client):
    r = client.post(
        "/award-fares/manual", headers=AUTH,
        json={
            "origin_group": "SAO", "destination_code": "ORL", "loyalty_program": "SMILES", "origin_airport": "GRU",
            "destination_airport": "MCO", "departure_date": "2027-03-10", "return_date": "2027-03-20",
            "airline": "GOL", "miles_required": 90000, "taxes_brl": "310.50", "observed_at": "2026-12-08T12:00:00Z",
        },
    )
    assert r.status_code == 200 and r.json()["status"] == "success"


def test_transfer_endpoint(client):
    r = client.post(
        "/miles/transfer",
        json={"points": 100000, "points_cost_brl": "2000", "bonus_tiers": [{"bonus_percentage": "100"}]},
    )
    names = [s["name"] for s in r.json()]
    assert names[0] == "sem_bonus" and r.json()[1]["cost_per_1000"] == "10.00"
