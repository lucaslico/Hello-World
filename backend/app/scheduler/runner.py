"""Agendador contínuo (APScheduler). Roda no PC agora e no servidor depois, sem mudanças.

Os coletores de preço entram aqui conforme forem validados com dados reais; enquanto isso o
agendador mantém a fila planejada, as cotações e os sinais de promoção em dia.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from apscheduler.schedulers.blocking import BlockingScheduler

from app.core.config_files import load_config
from app.core.settings import get_settings
from app.database.session import SessionLocal

log = logging.getLogger("easygoing.scheduler")


def plan_job() -> None:
    from app.services.planner import Planner
    from app.services.queue import requeue_stale_running

    config = load_config(get_settings().config_dir)
    with SessionLocal() as session:
        requeue_stale_running(session, timedelta(minutes=30))
        report = Planner(session, config).run()
        log.info("plano: criadas=%s recentes=%s ativas=%s sem_cota=%s notas=%s", report.created,
                 report.skipped_recent, report.skipped_active, report.skipped_capacity, report.notes)


def rates_job() -> None:
    from app.services.currency import fetch_ptax, store_quotes

    end = datetime.now(timezone.utc).date()
    with SessionLocal() as session:
        for currency in ("USD", "EUR"):
            try:
                store_quotes(session, fetch_ptax(currency, end - timedelta(days=5), end))
            except Exception:
                log.exception("falha ao buscar PTAX de %s", currency)


def signals_job() -> None:
    from app.collectors.promotions.rss import fetch_feed
    from app.services.promotions import ingest_feed_items

    config = load_config(get_settings().config_dir)
    with SessionLocal() as session:
        for feed in config.monitoring.promotion_feeds:
            try:
                created = ingest_feed_items(session, feed.name, fetch_feed(feed.url), config.monitoring.promotion_keywords)
                log.info("%s: %s sinais novos", feed.name, created)
            except Exception:
                log.exception("falha ao ler o feed %s", feed.name)


def run_forever() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    scheduler = BlockingScheduler(timezone=get_settings().timezone)
    scheduler.add_job(plan_job, "interval", hours=1, next_run_time=datetime.now(timezone.utc))
    scheduler.add_job(rates_job, "cron", hour="10-18", minute=15)
    scheduler.add_job(signals_job, "interval", hours=3, next_run_time=datetime.now(timezone.utc))
    log.info("agendador iniciado")
    scheduler.start()
