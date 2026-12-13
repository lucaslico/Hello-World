"""Sincroniza os cadastros do banco com os arquivos YAML (inclui, atualiza e desativa; nunca apaga)."""

from __future__ import annotations

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config_files import AppConfig
from app.models import Airport, Destination, DestinationAirport, FlightRoute, LoyaltyProgram, MileValuation


def _upsert_airport(session: Session, iata: str, **fields) -> Airport:
    airport = session.scalar(select(Airport).where(Airport.iata_code == iata))
    if airport is None:
        airport = Airport(iata_code=iata, **fields)
        session.add(airport)
    else:
        for key, value in fields.items():
            setattr(airport, key, value)
    return airport


def sync_config(session: Session, config: AppConfig, today: date | None = None) -> dict[str, int]:
    today = today or date.today()
    seen: set[str] = set()
    for a in config.airports.origins:
        _upsert_airport(
            session, a.iata, city=a.city, state=a.state, country="BR", region=a.region,
            city_group=a.group, tier=a.tier, role="origin", active=a.active,
        )
        seen.add(a.iata)
    for a in config.airports.destinations:
        _upsert_airport(
            session, a.iata, city=a.city, state=None, country=a.country, region=None,
            city_group=None, tier=None, role="destination", active=a.active,
        )
        seen.add(a.iata)
    for airport in session.scalars(select(Airport)).all():
        if airport.iata_code not in seen:
            airport.active = False
    session.flush()

    by_code = {a.iata_code: a for a in session.scalars(select(Airport)).all()}
    region_codes = set()
    for region in config.destinations.regions:
        dest = session.scalar(select(Destination).where(Destination.code == region.code))
        if dest is None:
            dest = Destination(code=region.code, name=region.name, active=region.active)
            session.add(dest)
            session.flush()
        dest.name, dest.active = region.name, region.active
        region_codes.add(region.code)
        wanted = {by_code[i].id for i in region.airports}
        current = {
            r.airport_id
            for r in session.scalars(select(DestinationAirport).where(DestinationAirport.destination_id == dest.id))
        }
        for airport_id in wanted - current:
            session.add(DestinationAirport(destination_id=dest.id, airport_id=airport_id))
        for link in session.scalars(select(DestinationAirport).where(DestinationAirport.destination_id == dest.id)):
            if link.airport_id not in wanted:
                session.delete(link)
    for dest in session.scalars(select(Destination)).all():
        if dest.code not in region_codes:
            dest.active = False

    routes = 0
    existing = {(r.origin_airport_id, r.destination_airport_id) for r in session.scalars(select(FlightRoute))}
    for o in config.airports.origins:
        for d in config.airports.destinations:
            key = (by_code[o.iata].id, by_code[d.iata].id)
            if key not in existing:
                session.add(FlightRoute(origin_airport_id=key[0], destination_airport_id=key[1]))
                existing.add(key)
                routes += 1

    programs = 0
    for kind, items in (("airline", config.loyalty.programs), ("points", config.loyalty.points_programs)):
        for p in items:
            program = session.scalar(select(LoyaltyProgram).where(LoyaltyProgram.code == p.code))
            if program is None:
                program = LoyaltyProgram(
                    code=p.code, name=p.name, kind=kind, airline=p.airline, default_mile_cost_brl=p.default_cost_per_1000
                )
                session.add(program)
                session.flush()
                session.add(
                    MileValuation(
                        loyalty_program_id=program.id, cost_per_1000=p.default_cost_per_1000,
                        effective_date=today, source="config", notes="Valor inicial de loyalty_programs.yaml",
                    )
                )
                programs += 1
            else:
                program.name, program.airline = p.name, p.airline
    session.commit()
    return {"airports": len(seen), "new_routes": routes, "new_programs": programs}


def current_mile_cost(session: Session, program_code: str, on: date | None = None):
    """Custo do milheiro vigente na data (última avaliação com effective_date <= data)."""
    on = on or date.today()
    program = session.scalar(select(LoyaltyProgram).where(LoyaltyProgram.code == program_code))
    if program is None:
        raise LookupError(f"Programa desconhecido: {program_code}")
    valuation = session.scalar(
        select(MileValuation)
        .where(MileValuation.loyalty_program_id == program.id, MileValuation.effective_date <= on)
        .order_by(MileValuation.effective_date.desc(), MileValuation.id.desc())
        .limit(1)
    )
    return valuation.cost_per_1000 if valuation else program.default_mile_cost_brl
