"""Configurações lidas de variáveis de ambiente (arquivo .env em desenvolvimento)."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./easygoing.db"
    config_dir: Path = REPO_ROOT / "config"
    timezone: str = "America/Sao_Paulo"

    # Protege as rotas de escrita da API. Sem valor, a API aceita tudo (apenas para uso local).
    admin_token: str | None = None

    # Credenciais externas: nunca versionar; vêm do ambiente.
    telegram_bot_token: str | None = None
    telegram_chat_id: str | None = None
    travelpayouts_token: str | None = None
    serpapi_api_key: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()
