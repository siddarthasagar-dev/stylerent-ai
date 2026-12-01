import sys
from pathlib import Path

# Add backend package to Python path for Vercel Serverless Function
BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app, ensure_initialized  # noqa: E402

# Initialize schema & seed on cold start
ensure_initialized()
