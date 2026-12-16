"""Application settings read from environment variables (standard library only).

Every value has a safe local-development default except SECRET_KEY, which must
be provided explicitly (see backend/.env.example).
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import List, Optional

BACKEND_DIR = Path(__file__).resolve().parent
REPO_ROOT = BACKEND_DIR.parent
DEFAULT_DATA_DIR = BACKEND_DIR / "var"
DEFAULT_DATABASE_PATH = DEFAULT_DATA_DIR / "subsync_dev.db"

# The pre-RCS working copy may contain personal databases at these paths
# (the old relative URL sqlite:///./subsync.db resolved against whichever
# directory the server was started from). The application refuses to use
# them so they are never read, migrated or changed.
LEGACY_DATABASE_PATHS = (BACKEND_DIR / "subsync.db", REPO_ROOT / "subsync.db")

_TRUE_VALUES = {"1", "true", "yes", "on"}


def _get(name: str, default: Optional[str] = None) -> Optional[str]:
    value = os.environ.get(name)
    if value is None:
        return default
    value = value.strip()
    return value if value else default


def _get_bool(name: str, default: bool = False) -> bool:
    value = _get(name)
    if value is None:
        return default
    return value.lower() in _TRUE_VALUES


def _get_int(name: str, default: int) -> int:
    value = _get(name)
    if value is None:
        return default
    try:
        return int(value)
    except ValueError as exc:
        raise RuntimeError(f"{name} must be an integer") from exc


def _get_list(name: str, default: List[str]) -> List[str]:
    value = _get(name)
    if value is None:
        return list(default)
    return [item.strip() for item in value.split(",") if item.strip()]


def sqlite_file_path(database_url: str) -> Optional[Path]:
    """Return the file path of a file-based SQLite URL, or None otherwise."""
    if not database_url.startswith("sqlite"):
        return None
    _, _, raw_path = database_url.partition(":///")
    if not raw_path or raw_path == ":memory:" or raw_path.startswith("file::memory:"):
        return None
    raw_path = raw_path.split("?", 1)[0]
    if raw_path.startswith("file:"):
        raw_path = raw_path[len("file:"):]
    path = Path(raw_path)
    if not path.is_absolute():
        path = Path.cwd() / path
    return path.resolve()


def is_in_memory_sqlite(database_url: str) -> bool:
    return database_url.startswith("sqlite") and sqlite_file_path(database_url) is None


class Settings:
    def __init__(self) -> None:
        self.app_env: str = (_get("APP_ENV", "development") or "development").lower()
        self.secret_key: Optional[str] = _get("SECRET_KEY")
        self.database_url: str = _get(
            "DATABASE_URL", f"sqlite:///{DEFAULT_DATABASE_PATH}"
        ) or f"sqlite:///{DEFAULT_DATABASE_PATH}"
        self.access_token_expire_minutes: int = _get_int(
            "ACCESS_TOKEN_EXPIRE_MINUTES", 60
        )
        self.cors_origins: List[str] = _get_list(
            "CORS_ORIGINS",
            [
                # Vite dev server
                "http://localhost:8080",
                "http://127.0.0.1:8080",
                # Vite preview (npm run preview)
                "http://localhost:4173",
                "http://127.0.0.1:4173",
            ],
        )
        self.enable_generator: bool = _get_bool("SUBSYNC_ENABLE_GENERATOR", False)

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    def require_secret_key(self) -> str:
        if not self.secret_key:
            raise RuntimeError(
                "SECRET_KEY environment variable is required. "
                "Copy backend/.env.example to backend/.env and generate a local value."
            )
        return self.secret_key


def is_legacy_database(path: Path) -> bool:
    """True if path names a legacy database location.

    Compares paths only (case-insensitively, as macOS file systems usually
    are); when both paths exist, os.path.samefile adds a metadata-only
    check that also catches hard links. Neither file is ever opened.
    """
    for legacy in LEGACY_DATABASE_PATHS:
        legacy = legacy.resolve()
        if str(path).casefold() == str(legacy).casefold():
            return True
        if path.exists() and legacy.exists() and os.path.samefile(path, legacy):
            return True
    return False


def prepare_database_location(database_url: str) -> None:
    """Create the parent directory of a SQLite file and block the legacy file."""
    path = sqlite_file_path(database_url)
    if path is None:
        return
    if is_legacy_database(path):
        raise RuntimeError(
            f"Refusing to use {path} (a pre-RCS personal database location). "
            "Use the default backend/var/subsync_dev.db or set DATABASE_URL."
        )
    path.parent.mkdir(parents=True, exist_ok=True)


settings = Settings()
