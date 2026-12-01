import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"
IMAGES_DIR = STATIC_DIR / "images"
UPLOADS_DIR = STATIC_DIR / "uploads"

# Ensure directories exist
IMAGES_DIR.mkdir(parents=True, exist_ok=True)
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)

def _normalize_db_url(raw_url: str) -> str:
    """Normalize cloud provider URLs (Render postgres://, MySQL mysql://) for SQLAlchemy."""
    if raw_url.startswith("postgres://"):
        return raw_url.replace("postgres://", "postgresql+psycopg://", 1)
    if raw_url.startswith("postgresql://") and "+" not in raw_url.split("://", 1)[0]:
        return raw_url.replace("postgresql://", "postgresql+psycopg://", 1)
    if raw_url.startswith("mysql://"):
        return raw_url.replace("mysql://", "mysql+pymysql://", 1)
    return raw_url


# Supports MySQL (Slide 10), PostgreSQL (Render/Railway), or local SQLite fallback.
DATABASE_URL = _normalize_db_url(
    os.getenv(
        "DATABASE_URL",
        f"sqlite:///{(BASE_DIR / 'stylerent.db').as_posix()}",
    )
)

JWT_SECRET = os.getenv("JWT_SECRET", "stylerent-ammr-secret-key-change-in-prod")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_HOURS = 48
