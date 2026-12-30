"""All settings, read from environment variables (or the .env file)."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
# utf-8-sig also accepts files saved by Windows Notepad with a BOM.
load_dotenv(BASE_DIR / ".env", encoding="utf-8-sig")


def _int(name, default):
    try:
        return int(os.getenv(name, default))
    except ValueError:
        return default


class Config:
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
    # Tried from left to right: if one model is busy or retired, the next is used.
    GEMINI_MODELS = [
        m.strip()
        for m in os.getenv(
            "GEMINI_MODELS",
            "gemini-3.8-flash,gemini-3.6-flash,gemini-3.5-flash-lite",
        ).split(",")
        if m.strip()
    ]
    MAX_INPUT_CHARS = _int("MAX_INPUT_CHARS", 8000)
    MIN_INPUT_CHARS = 10
    RATE_LIMIT_PER_MINUTE = _int("RATE_LIMIT_PER_MINUTE", 10)
    ENABLE_SAVING = os.getenv("ENABLE_SAVING", "true").lower() == "true"
    DATABASE_PATH = os.getenv("DATABASE_PATH", str(BASE_DIR / "data" / "briefs.db"))
    HOST = os.getenv("HOST", "0.0.0.0")
    PORT = _int("PORT", 5000)
    TRUST_PROXY = os.getenv("TRUST_PROXY", "false").lower() == "true"
