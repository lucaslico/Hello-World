from app.core.config_files import load_config
from app.core.settings import REPO_ROOT


def test_config_loads_with_three_regions():
    cfg = load_config(REPO_ROOT / "config")
    regions = {a.region for a in cfg.airports.origins}
    assert regions == {"Sudeste", "Nordeste", "Sul"}
    assert len(cfg.airports.origins) == 22
    assert {a.iata for a in cfg.airports.origins if a.region == "Sul"} == {"POA", "FLN", "CWB", "NVT", "IGU"}


def test_destination_regions_group_airports(config):
    regions = {r.code: r.airports for r in config.destinations.regions}
    assert regions["NYC"] == ["JFK", "EWR"]
    assert regions["PAR"] == ["CDG", "ORY"]
    assert regions["CAL"] == ["LAX"]


def test_search_window_defaults(config):
    w = config.monitoring.search_window
    assert (w.horizon_days, w.min_stay_days, w.max_stay_days) == (365, 5, 15)
