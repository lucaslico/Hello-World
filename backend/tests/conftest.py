from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401  (registra as tabelas)
from app.core.config_files import AppConfig, load_config
from app.core.settings import REPO_ROOT
from app.database.session import Base


@pytest.fixture
def config() -> AppConfig:
    return load_config(REPO_ROOT / "config")


@pytest.fixture
def session() -> Iterator[Session]:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as s:
        yield s
    engine.dispose()


@pytest.fixture
def live_config(config: AppConfig) -> AppConfig:
    """Configuração com uma fonte em tempo real ativa, para testar a amostra de referência."""
    cfg = config.model_copy(deep=True)
    cfg.monitoring.sources["google_flights_direct"].enabled = True
    return cfg
