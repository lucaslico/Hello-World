from functools import lru_cache

from fastapi import Depends, Header, HTTPException, status

from app.core.config_files import AppConfig, load_config
from app.core.settings import Settings, get_settings


@lru_cache
def _cached_config(path: str) -> AppConfig:
    return load_config(__import__("pathlib").Path(path))


def get_config(settings: Settings = Depends(get_settings)) -> AppConfig:
    return _cached_config(str(settings.config_dir))


def require_admin(authorization: str | None = Header(default=None), settings: Settings = Depends(get_settings)) -> None:
    """Rotas de escrita exigem o token de administrador quando ADMIN_TOKEN está definido."""
    if not settings.admin_token:
        return
    if authorization != f"Bearer {settings.admin_token}":
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token de administrador inválido")
