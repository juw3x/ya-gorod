import logging
import os
import re
import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


def _parse_int_env(name: str, default: int, minimum: int = 1) -> int:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        return max(minimum, int(raw))
    except ValueError:
        logger.warning("Invalid integer for %s=%r, using default %d", name, raw, default)
        return default


def _parse_bool_env(name: str, default: bool) -> bool:
    raw = os.getenv(name, "").strip().lower()
    if not raw:
        return default
    if raw in ("1", "true", "yes", "on"):
        return True
    if raw in ("0", "false", "no", "off"):
        return False
    logger.warning("Invalid boolean for %s=%r, using default %s", name, raw, default)
    return default


def _parse_csv_env(name: str, default: list[str]) -> list[str]:
    raw = os.getenv(name, "").strip()
    if not raw:
        return list(default)
    return [item.strip().rstrip("/") for item in raw.split(",") if item.strip()]


DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://yagorod:yagorod@db:5432/yagorod")
MEDIA_DIR = os.getenv("MEDIA_DIR", "/app/media")
PRIVATE_PROPOSALS_DIR = os.getenv("PRIVATE_PROPOSALS_DIR", "/app/private_proposals")
PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL", "https://ya-gorod-api.onrender.com").rstrip("/")
PARSE_INTERVAL_SECONDS = _parse_int_env("PARSE_INTERVAL_SECONDS", 300, minimum=30)

ADMIN_USERNAME = os.getenv("ADMIN_USERNAME") or os.getenv("ADMIN_USER") or "admin"
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")
_configured_secret = os.getenv("ADMIN_SECRET") or os.getenv("SECRET_KEY") or ""
ADMIN_SECRET_IS_EPHEMERAL = not bool(_configured_secret)
ADMIN_SECRET = _configured_secret or secrets.token_hex(32)
ADMIN_API_TOKEN = os.getenv("ADMIN_API_TOKEN", "")
ADMIN_COOKIE_SECURE = _parse_bool_env("ADMIN_COOKIE_SECURE", PUBLIC_BASE_URL.startswith("https://"))

CORS_ORIGINS = _parse_csv_env("CORS_ORIGINS", ["*"])

ALLOWED_PROXY_HOSTS = (
    "telesco.pe",
    "cdn-telegram.org",
    "telegram.org",
    "rus-noyabrsk.ru",
)

ALLOWED_CATEGORIES = {
    "Концерт", "Спектакль", "Кинопоказ", "Выставка", "Экскурсия",
    "Мастер-класс", "Обучение", "Фестиваль", "Ярмарка", "Спорт", "Другое",
}
ALLOWED_AGE_RATINGS = {"0+", "6+", "12+", "16+", "18+"}
ALLOWED_EXTS = {
    ".pdf", ".docx", ".doc", ".xlsx", ".xls",
    ".jpeg", ".jpg", ".png", ".zip", ".rar", ".7z",
}
ALLOWED_ADMIN_MEDIA_EXTS = {
    ".jpg", ".jpeg", ".png", ".webp", ".gif",
    ".mp4", ".webm", ".mov",
}
MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB
MAX_FILE_SIZE_MB = MAX_FILE_SIZE // (1024 * 1024)
MAX_FILES_COUNT = 10

NOYABRSK_TZ = timezone(timedelta(hours=5))

TIME_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")
URL_RE = re.compile(r"^https?://\S+$", re.IGNORECASE)
SAFE_MEDIA_PATH_RE = re.compile(r"^/media/[A-Za-z0-9._-]+$")


def utcnow() -> datetime:
    """Naive UTC datetime compatible with existing TIMESTAMP columns without deprecation warnings."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def noyabrsk_now() -> datetime:
    """Current local time in Noyabrsk (UTC+5)."""
    return datetime.now(NOYABRSK_TZ)


def is_safe_http_url(url: str | None) -> bool:
    if not url or not isinstance(url, str):
        return False
    val = url.strip()
    if not URL_RE.match(val):
        return False
    parsed = urlparse(val)
    return parsed.scheme.lower() in ("http", "https") and bool(parsed.netloc)


def safe_http_url(url: str | None) -> str | None:
    if not url or not isinstance(url, str):
        return None
    val = url.strip()
    return val if is_safe_http_url(val) else None


def is_safe_media_url(url: str | None) -> bool:
    if not url or not isinstance(url, str):
        return False
    val = url.strip()
    if SAFE_MEDIA_PATH_RE.match(val) and ".." not in val:
        return True
    return is_safe_http_url(val)


def safe_media_url(url: str | None) -> str | None:
    if not url or not isinstance(url, str):
        return None
    val = url.strip()
    return val if is_safe_media_url(val) else None


def is_allowed_proxy_url(url: str | None) -> bool:
    if not is_safe_http_url(url):
        return False
    host = (urlparse(url.strip()).hostname or "").lower()
    return any(host == h or host.endswith("." + h) for h in ALLOWED_PROXY_HOSTS)


def ensure_storage_dirs() -> None:
    os.makedirs(MEDIA_DIR, exist_ok=True)
    os.makedirs(PRIVATE_PROPOSALS_DIR, exist_ok=True)
