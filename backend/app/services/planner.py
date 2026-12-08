"""Planejador de pesquisas.

Transforma a configuração (origens, destinos, janela de datas, frequências e cotas) em tarefas
na fila, em três camadas:

- sweep: varredura ampla por mês de viagem, numa fonte de cache barata (Travelpayouts);
- reference: amostra fixa de datas relativas, numa fonte em tempo real, para estatísticas sem viés;
- confirm: confirmação em tempo real de combinações candidatas (enfileirada sob demanda).

A prioridade é um número inteiro calculado por regras fixas, então a mesma configuração e o
mesmo histórico sempre geram a mesma fila.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config_files import AppConfig
from app.models import FlightSearch, SearchStatus, SearchTask, TaskStatus
from app.services.calendar import TravelCalendar
from app.services.date_engine import horizon_end, travel_months
from app.services.timeutils import as_utc

TIER_ORDER = {"priority": 0, "intermediate": 1, "low": 2}


@dataclass(frozen=True)
class RoutePair:
    origin_group: str
    origin_airports: tuple[str, ...]
    tier: str
    destination_code: str
    destination_airports: tuple[str, ...]


def build_route_pairs(config: AppConfig) -> list[RoutePair]:
    """Pares cidade de origem x região de destino, só com cadastros ativos."""
    groups: dict[str, list] = {}
    for airport in config.airports.origins:
        if airport.active:
            groups.setdefault(airport.group, []).append(airport)
    active_destinations = {a.iata for a in config.airports.destinations if a.active}

    pairs: list[RoutePair] = []
    for group_code in sorted(groups):
        members = groups[group_code]
        tier = min((a.tier for a in members), key=TIER_ORDER.__getitem__)
        for region in config.destinations.regions:
            airports = tuple(a for a in region.airports if a in active_destinations)
            if region.active and airports:
                pairs.append(
                    RoutePair(
                        origin_group=group_code,
                        origin_airports=tuple(a.iata for a in members),
                        tier=tier,
                        destination_code=region.code,
                        destination_airports=airports,
                    )
                )
    return pairs


def dedupe_key(
    source: str,
    layer: str,
    kind: str,
    origin_group: str,
    destination_code: str,
    departure: date | None = None,
    return_date: date | None = None,
    month: str | None = None,
) -> str:
    when = month or (departure.isoformat() if departure else "")
    ret = return_date.isoformat() if return_date else ""
    return "|".join((source, layer, kind, origin_group, destination_code, when, ret))


@dataclass
class Candidate:
    source: str
    layer: str
    kind: str
    pair: RoutePair
    priority: int
    departure: date | None = None
    return_date: date | None = None
    month: str | None = None

    @property
    def key(self) -> str:
        return dedupe_key(
            self.source,
            self.layer,
            self.kind,
            self.pair.origin_group,
            self.pair.destination_code,
            self.departure,
            self.return_date,
            self.month,
        )


@dataclass
class PlanReport:
    created: dict[str, int] = field(default_factory=dict)
    skipped_recent: int = 0
    skipped_active: int = 0
    skipped_capacity: int = 0
    notes: list[str] = field(default_factory=list)

    @property
    def total_created(self) -> int:
        return sum(self.created.values())


class Planner:
    def __init__(self, session: Session, config: AppConfig, now: datetime | None = None):
        self.session = session
        self.config = config
        self.now = as_utc(now or datetime.now(timezone.utc))
        self.today = self.now.date()
        self.calendar = TravelCalendar(config.calendar)
        self.pairs = build_route_pairs(config)
        self._observations: dict[tuple, int] | None = None

    # --- prioridade ------------------------------------------------------------------------------

    def _successful_observations(self) -> dict[tuple, int]:
        """Quantidade de pesquisas bem-sucedidas por par e data de ida (para priorizar o pouco visto)."""
        if self._observations is None:
            rows = self.session.execute(
                select(
                    FlightSearch.origin_group,
                    FlightSearch.destination_code,
                    FlightSearch.departure_date,
                    func.count(),
                )
                .where(FlightSearch.search_status == SearchStatus.SUCCESS)
                .group_by(FlightSearch.origin_group, FlightSearch.destination_code, FlightSearch.departure_date)
            ).all()
            self._observations = {(r[0], r[1], r[2]): r[3] for r in rows}
        return self._observations

    def priority(self, pair: RoutePair, departure: date | None, return_date: date | None = None) -> int:
        rules = self.config.monitoring.priority
        score = rules.tier_weight.get(pair.tier, 0)
        if departure is not None:
            days_ahead = (departure - self.today).days
            if 0 <= days_ahead <= rules.near_departure_days:
                # Quanto mais perto, mais pontos (linear até o limite configurado).
                score += round(rules.near_departure_weight * (1 - days_ahead / rules.near_departure_days))
            if self.calendar.trip_is_special(departure, return_date):
                score += rules.holiday_weight
            seen = self._successful_observations().get((pair.origin_group, pair.destination_code, departure), 0)
            if seen < rules.under_observed_threshold:
                score += rules.under_observed_weight
        return score

    # --- candidatos por camada -------------------------------------------------------------------

    def _enabled_sources(self, kind: str) -> list[str]:
        return [name for name, src in self.config.monitoring.sources.items() if src.enabled and src.kind == kind]

    def sweep_candidates(self) -> list[Candidate]:
        sources = self._enabled_sources("cash_cache")
        months = travel_months(self.today, self.config.monitoring.search_window)
        out: list[Candidate] = []
        for source in sources:
            for pair in self.pairs:
                for month in months:
                    first_day = date.fromisoformat(f"{month}-01")
                    probe = max(first_day, self.today + timedelta(days=1))
                    out.append(
                        Candidate(source, "sweep", "cash", pair, self.priority(pair, probe), month=month)
                    )
        return out

    def reference_candidates(self) -> list[Candidate]:
        sources = self._enabled_sources("cash_live")
        if not sources:
            return []
        source = sources[0]
        sample = self.config.monitoring.reference_sample
        end = horizon_end(self.today, self.config.monitoring.search_window)
        out: list[Candidate] = []
        for pair in self.pairs:
            for offset in sample.departure_offsets_days:
                departure = self.today + timedelta(days=offset)
                for stay in sample.stays_days:
                    ret = departure + timedelta(days=stay)
                    if ret > end:
                        continue
                    out.append(
                        Candidate(
                            source,
                            "reference",
                            "cash",
                            pair,
                            self.priority(pair, departure, ret),
                            departure=departure,
                            return_date=ret,
                        )
                    )
        return out

    # --- persistência ------------------------------------------------------------------------------

    def _interval_hours(self, candidate: Candidate) -> int:
        if candidate.layer == "reference":
            return self.config.monitoring.reference_sample.every_hours
        return self.config.monitoring.frequency_hours.get(candidate.pair.tier, 24)

    def _recently_done(self, keys: set[str]) -> dict[str, datetime]:
        if not keys:
            return {}
        rows = self.session.execute(
            select(SearchTask.dedupe_key, func.max(SearchTask.finished_at))
            .where(SearchTask.dedupe_key.in_(keys), SearchTask.status == TaskStatus.DONE)
            .group_by(SearchTask.dedupe_key)
        ).all()
        return {key: as_utc(finished) for key, finished in rows if finished is not None}

    def _active_keys(self, keys: set[str]) -> set[str]:
        if not keys:
            return set()
        rows = self.session.execute(select(SearchTask.active_key).where(SearchTask.active_key.in_(keys))).all()
        return {r[0] for r in rows}

    def _pending_count(self, source: str) -> int:
        return self.session.scalar(
            select(func.count()).select_from(SearchTask).where(
                SearchTask.source == source, SearchTask.status.in_((TaskStatus.PENDING, TaskStatus.RUNNING))
            )
        ) or 0

    def enqueue(self, candidates: list[Candidate], report: PlanReport) -> None:
        """Insere os candidatos em ordem de prioridade, sem duplicar e sem passar da cota diária."""
        candidates = sorted(candidates, key=lambda c: (-c.priority, c.key))
        keys = {c.key for c in candidates}
        active = self._active_keys(keys)
        done = self._recently_done(keys)
        capacity = {
            name: max(0, src.daily_limit - self._pending_count(name))
            for name, src in self.config.monitoring.sources.items()
        }
        for c in candidates:
            if c.key in active:
                report.skipped_active += 1
                continue
            last = done.get(c.key)
            if last is not None and self.now - last < timedelta(hours=self._interval_hours(c)):
                report.skipped_recent += 1
                continue
            if capacity.get(c.source, 0) <= 0:
                report.skipped_capacity += 1
                continue
            self.session.add(
                SearchTask(
                    source=c.source,
                    layer=c.layer,
                    search_kind=c.kind,
                    origin_group=c.pair.origin_group,
                    destination_code=c.pair.destination_code,
                    departure_date=c.departure,
                    return_date=c.return_date,
                    travel_month=c.month,
                    priority=c.priority,
                    status=TaskStatus.PENDING,
                    run_after=self.now,
                    dedupe_key=c.key,
                    active_key=c.key,
                    created_at=self.now,
                )
            )
            active.add(c.key)
            capacity[c.source] -= 1
            report.created[c.layer] = report.created.get(c.layer, 0) + 1

    def run(self) -> PlanReport:
        report = PlanReport()
        if not self._enabled_sources("cash_live"):
            report.notes.append("Nenhuma fonte em tempo real ativa: a amostra de referência não foi planejada.")
        if not self._enabled_sources("cash_cache"):
            report.notes.append("Nenhuma fonte de cache ativa: a varredura ampla não foi planejada.")
        self.enqueue(self.sweep_candidates() + self.reference_candidates(), report)
        self.session.commit()
        return report

    def enqueue_confirmation(
        self, origin_group: str, destination_code: str, departure: date, return_date: date, source: str | None = None
    ) -> SearchTask | None:
        """Enfileira a confirmação em tempo real de uma combinação candidata."""
        pair = next(
            (p for p in self.pairs if p.origin_group == origin_group and p.destination_code == destination_code), None
        )
        if pair is None:
            raise ValueError(f"Par desconhecido ou inativo: {origin_group} -> {destination_code}")
        live = self._enabled_sources("cash_live")
        chosen = source or (live[0] if live else None)
        if chosen is None:
            raise ValueError("Nenhuma fonte em tempo real ativa para confirmar")
        report = PlanReport()
        candidate = Candidate(
            chosen, "confirm", "cash", pair, self.priority(pair, departure, return_date) + 100, departure, return_date
        )
        self.enqueue([candidate], report)
        self.session.commit()
        if report.total_created == 0:
            return None
        return self.session.scalar(select(SearchTask).where(SearchTask.active_key == candidate.key))
