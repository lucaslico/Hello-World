"""Fila de pesquisas com cotas, ritmo, horário de funcionamento, novas tentativas e pausa por bloqueio."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config_files import AppConfig
from app.models import SearchStatus, SearchTask, SourceState, SourceUsage, TaskStatus
from app.services.timeutils import as_utc, local_hour


def _state(session: Session, source: str) -> SourceState:
    state = session.get(SourceState, source)
    if state is None:
        state = SourceState(source=source, consecutive_failures=0)
        session.add(state)
        session.flush()
    return state


def _usage(session: Session, source: str, day) -> SourceUsage:
    usage = session.scalar(select(SourceUsage).where(SourceUsage.source == source, SourceUsage.day == day))
    if usage is None:
        usage = SourceUsage(source=source, day=day, requests=0)
        session.add(usage)
        session.flush()
    return usage


def month_usage(session: Session, source: str, now: datetime) -> int:
    first = now.date().replace(day=1)
    return session.scalar(
        select(func.coalesce(func.sum(SourceUsage.requests), 0)).where(
            SourceUsage.source == source, SourceUsage.day >= first
        )
    ) or 0


def gate_reason(session: Session, config: AppConfig, source: str, now: datetime, tz_name: str) -> str | None:
    """Motivo para não consultar a fonte agora, ou None se estiver liberada."""
    cfg = config.monitoring.sources.get(source)
    if cfg is None:
        return "fonte não configurada"
    if not cfg.enabled:
        return "fonte desativada"
    start, end = cfg.active_hours
    hour = local_hour(now, tz_name)
    if not (start <= hour < end):
        return "fora do horário de funcionamento"
    state = _state(session, source)
    blocked_until = as_utc(state.blocked_until)
    if blocked_until and blocked_until > now:
        return f"fonte pausada até {blocked_until.isoformat()}"
    last = as_utc(state.last_request_at)
    if last and (now - last).total_seconds() < cfg.min_interval_seconds:
        return "intervalo mínimo entre consultas"
    if _usage(session, source, now.date()).requests >= cfg.daily_limit:
        return "cota diária esgotada"
    if cfg.monthly_limit is not None and month_usage(session, source, now) >= cfg.monthly_limit:
        return "cota mensal esgotada"
    return None


def claim_next(
    session: Session, config: AppConfig, source: str, now: datetime | None = None, tz_name: str = "America/Sao_Paulo"
) -> SearchTask | None:
    now = as_utc(now or datetime.now(timezone.utc))
    if gate_reason(session, config, source, now, tz_name):
        session.commit()
        return None
    task = session.scalar(
        select(SearchTask)
        .where(
            SearchTask.source == source,
            SearchTask.status == TaskStatus.PENDING,
            SearchTask.run_after <= now,
        )
        .order_by(SearchTask.priority.desc(), SearchTask.id)
        .limit(1)
        .with_for_update(skip_locked=True)
    )
    if task is None:
        session.commit()
        return None
    task.status = TaskStatus.RUNNING
    task.attempts += 1
    task.started_at = now
    state = _state(session, source)
    state.last_request_at = now
    _usage(session, source, now.date()).requests += 1
    session.commit()
    return task


def finish_task(
    session: Session,
    config: AppConfig,
    task: SearchTask,
    status: str,
    now: datetime | None = None,
    message: str | None = None,
) -> None:
    """Registra o resultado da execução e decide o próximo passo da tarefa e da fonte."""
    now = as_utc(now or datetime.now(timezone.utc))
    retry = config.monitoring.retry
    state = _state(session, task.source)
    task.last_status = status
    task.last_error = message
    state.last_status = status

    if status in (SearchStatus.SUCCESS, SearchStatus.EMPTY):
        task.status = TaskStatus.DONE
        task.finished_at = now
        task.active_key = None
        state.consecutive_failures = 0
    elif status in (SearchStatus.BLOCKED, SearchStatus.RATE_LIMITED):
        # A culpa é da fonte, não da tarefa: pausa a fonte e devolve a tarefa sem gastar tentativa.
        pause_until = now + timedelta(minutes=retry.block_pause_minutes)
        state.blocked_until = pause_until
        state.consecutive_failures += 1
        task.status = TaskStatus.PENDING
        task.attempts = max(0, task.attempts - 1)
        task.run_after = pause_until
    elif status == SearchStatus.AUTH_ERROR:
        state.blocked_until = now + timedelta(minutes=retry.block_pause_minutes)
        state.consecutive_failures += 1
        task.status = TaskStatus.FAILED
        task.finished_at = now
        task.active_key = None
    else:  # ERROR, TIMEOUT
        state.consecutive_failures += 1
        if task.attempts >= retry.max_attempts:
            task.status = TaskStatus.FAILED
            task.finished_at = now
            task.active_key = None
        else:
            task.status = TaskStatus.PENDING
            task.run_after = now + timedelta(seconds=retry.backoff_base_seconds * 2 ** (task.attempts - 1))
    session.commit()


def requeue_stale_running(session: Session, older_than: timedelta, now: datetime | None = None) -> int:
    """Devolve à fila tarefas presas em execução (ex.: o PC desligou no meio de uma consulta)."""
    now = as_utc(now or datetime.now(timezone.utc))
    stale = session.scalars(
        select(SearchTask).where(SearchTask.status == TaskStatus.RUNNING, SearchTask.started_at < now - older_than)
    ).all()
    for task in stale:
        task.status = TaskStatus.PENDING
        task.run_after = now
    session.commit()
    return len(stale)
