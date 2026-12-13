from datetime import date, datetime, timedelta, timezone

import pytest
from sqlalchemy import func, select

from app.models import SearchTask, TaskStatus
from app.services.planner import Planner, build_route_pairs

NOW = datetime(2026, 12, 8, 15, 0, tzinfo=timezone.utc)


def test_route_pairs_group_cities(config):
    pairs = build_route_pairs(config)
    assert len(pairs) == 19 * 4
    sao = next(p for p in pairs if p.origin_group == "SAO" and p.destination_code == "NYC")
    assert sao.origin_airports == ("GRU", "CGH", "VCP")
    assert sao.destination_airports == ("JFK", "EWR")


def test_inactive_airport_leaves_plan(config):
    cfg = config.model_copy(deep=True)
    for a in cfg.airports.origins:
        if a.iata == "IGU":
            a.active = False
    assert len(build_route_pairs(cfg)) == 18 * 4


def test_sweep_plans_one_task_per_pair_and_month(session, config):
    report = Planner(session, config, NOW).run()
    assert report.created == {"sweep": 76 * 13}
    assert any("tempo real" in n for n in report.notes)


def test_reference_sample_when_live_source_enabled(session, live_config):
    report = Planner(session, live_config, NOW).run()
    # 6 posições x 2 permanências, todas dentro do horizonte.
    assert report.created["reference"] == 76 * 12


def test_second_run_does_not_duplicate(session, config):
    Planner(session, config, NOW).run()
    second = Planner(session, config, NOW + timedelta(minutes=5)).run()
    assert second.total_created == 0
    assert second.skipped_active == 76 * 13
    total = session.scalar(select(func.count()).select_from(SearchTask))
    assert total == 76 * 13


def test_frequency_respected_after_done(session, config):
    Planner(session, config, NOW).run()
    for task in session.scalars(select(SearchTask)).all():
        task.status = TaskStatus.DONE
        task.active_key = None
        task.finished_at = NOW
    session.commit()
    soon = Planner(session, config, NOW + timedelta(hours=1)).run()
    assert soon.total_created == 0
    later = Planner(session, config, NOW + timedelta(hours=49)).run()
    assert later.total_created == 76 * 13


def test_capacity_limits_queue(session, config):
    cfg = config.model_copy(deep=True)
    cfg.monitoring.sources["travelpayouts"].daily_limit = 50
    report = Planner(session, cfg, NOW).run()
    assert report.created["sweep"] == 50
    assert report.skipped_capacity == 76 * 13 - 50


def test_priority_is_deterministic_and_favors_priority_tier(session, config):
    planner = Planner(session, config, NOW)
    pairs = {p.origin_group: p for p in planner.pairs if p.destination_code == "ORL"}
    dep = date(2027, 1, 20)
    assert planner.priority(pairs["SAO"], dep) == planner.priority(pairs["SAO"], dep)
    assert planner.priority(pairs["SAO"], dep) > planner.priority(pairs["IOS"], dep)


def test_holiday_raises_priority(session, config):
    planner = Planner(session, config, NOW)
    pair = next(p for p in planner.pairs if p.origin_group == "REC" and p.destination_code == "PAR")
    carnival = planner.priority(pair, date(2027, 2, 6), date(2027, 2, 13))
    ordinary = planner.priority(pair, date(2027, 8, 18), date(2027, 8, 25))
    assert carnival > ordinary


def test_confirmation_is_enqueued_with_top_priority(session, live_config):
    planner = Planner(session, live_config, NOW)
    task = planner.enqueue_confirmation("SAO", "ORL", date(2027, 3, 10), date(2027, 3, 20))
    assert task is not None and task.layer == "confirm" and task.priority >= 100
    assert planner.enqueue_confirmation("SAO", "ORL", date(2027, 3, 10), date(2027, 3, 20)) is None


def test_confirmation_requires_live_source(session, config):
    with pytest.raises(ValueError):
        Planner(session, config, NOW).enqueue_confirmation("SAO", "ORL", date(2027, 3, 10), date(2027, 3, 20))
