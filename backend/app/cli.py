"""Comandos de operação. Uso: python -m app.cli <comando>."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone

from app.core.config_files import load_config
from app.core.settings import get_settings
from app.database.session import SessionLocal


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="easygoing")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("sync-config", help="Copia aeroportos, destinos e programas dos YAML para o banco")
    sub.add_parser("preview", help="Mostra o tamanho do espaço de pesquisa")
    sub.add_parser("plan", help="Roda o planejador uma vez")
    sub.add_parser("fetch-signals", help="Lê os feeds RSS de promoções")
    rates = sub.add_parser("fetch-rates", help="Baixa a PTAX de USD e EUR dos últimos dias")
    rates.add_argument("--days", type=int, default=7)
    sub.add_parser("scheduler", help="Roda o agendador contínuo")
    args = parser.parse_args(argv)

    settings = get_settings()
    config = load_config(settings.config_dir)

    if args.command == "scheduler":
        from app.scheduler.runner import run_forever

        run_forever()
        return

    with SessionLocal() as session:
        if args.command == "sync-config":
            from app.services.config_sync import sync_config

            print(json.dumps(sync_config(session, config)))
        elif args.command == "preview":
            from app.services.date_engine import count_date_pairs
            from app.services.planner import build_route_pairs

            pairs = build_route_pairs(config)
            per = count_date_pairs(datetime.now(timezone.utc).date(), config.monitoring.search_window)
            print(json.dumps({"route_pairs": len(pairs), "date_pairs_per_route": per, "full_sweep": per * len(pairs)}))
        elif args.command == "plan":
            from dataclasses import asdict

            from app.services.planner import Planner

            print(json.dumps(asdict(Planner(session, config).run()), ensure_ascii=False))
        elif args.command == "fetch-signals":
            from app.collectors.promotions.rss import fetch_feed
            from app.services.promotions import ingest_feed_items

            for feed in config.monitoring.promotion_feeds:
                created = ingest_feed_items(session, feed.name, fetch_feed(feed.url), config.monitoring.promotion_keywords)
                print(f"{feed.name}: {created} sinais novos")
        elif args.command == "fetch-rates":
            from datetime import timedelta

            from app.services.currency import fetch_ptax, store_quotes

            end = datetime.now(timezone.utc).date()
            for currency in ("USD", "EUR"):
                quotes = fetch_ptax(currency, end - timedelta(days=args.days), end)
                print(f"{currency}: {store_quotes(session, quotes)} cotações novas")


if __name__ == "__main__":
    main()
