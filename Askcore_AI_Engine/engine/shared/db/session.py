from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from engine.shared.config import get_settings

settings = get_settings()


def _parse_db_url(raw_url: str) -> tuple[str, dict[str, str]]:
    """Split URL and lowercase query keys while preserving SSL intent."""
    parts = urlsplit(raw_url.strip())
    params = dict(parse_qsl(parts.query, keep_blank_values=True))
    return raw_url.strip(), params


def _needs_ssl(raw_url: str, params: dict[str, str]) -> bool:
    sslmode = params.get("sslmode", "").lower()
    ssl_val = params.get("ssl", "").lower()
    if sslmode in {"require", "verify-ca", "verify-full"} or ssl_val in {"require", "true", "1"}:
        return True
    return ".neon.tech" in raw_url.lower()


def normalize_async_db_url(raw_url: str) -> tuple[str, dict]:
    """Return (sqlalchemy+asyncpg URL without libpq-only params, connect_args)."""
    url, params = _parse_db_url(raw_url)
    use_ssl = _needs_ssl(url, params)
    for key in ("sslmode", "channel_binding", "ssl"):
        params.pop(key, None)

    parts = urlsplit(url)
    scheme = parts.scheme
    if scheme in {"postgres", "postgresql"}:
        scheme = "postgresql+asyncpg"
    clean_url = urlunsplit((scheme, parts.netloc, parts.path, urlencode(params), parts.fragment))

    connect_args: dict = {"timeout": 10, "command_timeout": 30}
    if use_ssl:
        connect_args["ssl"] = "require"
    return clean_url, connect_args


def to_asyncpg_dsn(raw_url: str) -> str:
    """Return a raw asyncpg DSN with compatible ssl=require when TLS is needed."""
    url, params = _parse_db_url(raw_url)
    use_ssl = _needs_ssl(url, params)
    for key in ("sslmode", "channel_binding", "ssl"):
        params.pop(key, None)
    if use_ssl:
        params["ssl"] = "require"

    parts = urlsplit(url)
    scheme = "postgresql" if parts.scheme.startswith("postgres") else parts.scheme
    return urlunsplit((scheme, parts.netloc, parts.path, urlencode(params), parts.fragment))


def to_sync_db_url(raw_url: str) -> str:
    """Return a psycopg2-compatible sync URL preserving sslmode=require for TLS hosts."""
    url, params = _parse_db_url(raw_url)
    use_ssl = _needs_ssl(url, params)
    params.pop("ssl", None)
    if use_ssl and "sslmode" not in params:
        params["sslmode"] = "require"

    parts = urlsplit(url)
    scheme = "postgresql" if parts.scheme.startswith("postgres") else parts.scheme
    return urlunsplit((scheme, parts.netloc, parts.path, urlencode(params), parts.fragment))


_async_url, _async_connect_args = normalize_async_db_url(settings.DATABASE_URL)

# Async (FastAPI) - Production hardened pool for high concurrency
engine = create_async_engine(
    _async_url,
    echo=False,
    pool_pre_ping=True,
    pool_size=getattr(settings, "DB_POOL_SIZE", 50),
    max_overflow=getattr(settings, "DB_MAX_OVERFLOW", 100),
    pool_timeout=getattr(settings, "DB_POOL_TIMEOUT", 15),
    pool_recycle=1800,
    connect_args=_async_connect_args,
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

# Sync (Celery workers) - same DB, sync driver
_sync_url = to_sync_db_url(settings.DATABASE_URL)
sync_engine = create_engine(
    _sync_url,
    echo=False,
    pool_pre_ping=True,
    pool_size=getattr(settings, "SYNC_DB_POOL_SIZE", 20),
    max_overflow=getattr(settings, "SYNC_DB_MAX_OVERFLOW", 40),
    pool_timeout=15,
    pool_recycle=1800,
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=sync_engine, class_=Session)

# Check database connection on initialization
from sqlalchemy import text
import sys

try:
    with sync_engine.connect() as conn:
        res = conn.execute(text('SELECT 1'))
        if res.fetchone():
            print("Database Connected Successfully!")
except Exception as e:
    print(f"Failed to connect to the database: {e}")
