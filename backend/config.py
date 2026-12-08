import os
import re

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://yagorod:yagorod@db:5432/yagorod")
MEDIA_DIR = os.getenv("MEDIA_DIR", "/app/media")
PRIVATE_PROPOSALS_DIR = os.getenv("PRIVATE_PROPOSALS_DIR", "/app/private_proposals")
PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL", "https://ya-gorod-api.onrender.com").rstrip("/")
PARSE_INTERVAL_SECONDS = int(os.getenv("PARSE_INTERVAL_SECONDS", "300"))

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
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
MAX_FILES_COUNT = 10

TIME_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")
URL_RE = re.compile(r"^https?://\S+$", re.IGNORECASE)


def ensure_storage_dirs() -> None:
    os.makedirs(MEDIA_DIR, exist_ok=True)
    os.makedirs(PRIVATE_PROPOSALS_DIR, exist_ok=True)
