import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"
IMAGES_DIR = STATIC_DIR / "images"
IS_VERCEL = bool(os.getenv("VERCEL") or os.getenv("VERCEL_ENV"))
UPLOADS_DIR = Path("/tmp/stylerent_uploads") if IS_VERCEL else (STATIC_DIR / "uploads")

# Ensure writable directories exist (Vercel bundle filesystem is read-only outside /tmp)
try:
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
except OSError:
    pass


def _normalize_db_url(raw_url: str) -> str:
    """Normalize cloud provider URLs (Vercel/Neon postgres://, MySQL mysql://) for SQLAlchemy."""
    if raw_url.startswith("postgres://"):
        return raw_url.replace("postgres://", "postgresql+psycopg://", 1)
    if raw_url.startswith("postgresql://") and "+" not in raw_url.split("://", 1)[0]:
        return raw_url.replace("postgresql://", "postgresql+psycopg://", 1)
    if raw_url.startswith("mysql://"):
        return raw_url.replace("mysql://", "mysql+pymysql://", 1)
    return raw_url


_DEFAULT_SQLITE = (
    "sqlite:////tmp/stylerent.db"
    if IS_VERCEL
    else f"sqlite:///{(BASE_DIR / 'stylerent.db').as_posix()}"
)
_RAW_DB_URL = (
    os.getenv("DATABASE_URL")
    or os.getenv("POSTGRES_URL")
    or os.getenv("POSTGRES_PRISMA_URL")
    or _DEFAULT_SQLITE
)

# Supports MySQL (Slide 10), PostgreSQL (Vercel Neon/Supabase), or SQLite fallback.
DATABASE_URL = _normalize_db_url(_RAW_DB_URL)

JWT_SECRET = os.getenv("JWT_SECRET", "stylerent-ammr-secret-key-change-in-prod")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_HOURS = 48
