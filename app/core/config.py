import os

from dotenv import load_dotenv

load_dotenv()

DEFAULT_MATCH_ID = 3869685


def gemini_api_key() -> str | None:
    return os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")


def gemini_model() -> str:
    return os.getenv("GEMINI_MODEL", "gemini-3.8-flash")


def gemini_fallback_model() -> str:
    return os.getenv("GEMINI_FALLBACK_MODEL", "gemini-3.5-flash-lite")
