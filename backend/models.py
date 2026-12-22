import uuid
from typing import Any, List, Optional

from pydantic import BaseModel, Field, field_validator
from sqlalchemy import JSON, Boolean, Column, DateTime, Integer, LargeBinary, String, Text

from config import (
    ALLOWED_AGE_RATINGS,
    ALLOWED_CATEGORIES,
    is_safe_http_url,
    is_safe_media_url,
    utcnow,
)
from database import Base


class MediaFileDB(Base):
    __tablename__ = "media_files"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    filename = Column(String, nullable=False)
    content_type = Column(String, default="application/octet-stream")
    data = Column(LargeBinary, nullable=False)
    created_at = Column(DateTime, default=utcnow)


class StoryDB(Base):
    __tablename__ = "stories"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String, nullable=False)
    preview_url = Column(String, nullable=True)
    media_url = Column(String, nullable=True)
    is_video = Column(Boolean, default=False)
    description = Column(Text, nullable=True)


class BannerDB(Base):
    __tablename__ = "banners"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String, nullable=False)
    subtitle = Column(String, nullable=False)
    image_url = Column(String, nullable=True)
    target_url = Column(String, nullable=True)


class EventDB(Base):
    __tablename__ = "events"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String, nullable=False)
    category = Column(String, nullable=False)
    age_rating = Column(String, default="0+")
    venue_name = Column(String, nullable=False)
    venue_address = Column(String, nullable=False)
    map_url = Column(String, nullable=True)
    ticket_url = Column(String, nullable=True)
    description = Column(Text, nullable=False)
    cover_url = Column(String, nullable=True)
    video_url = Column(String, nullable=True)
    updated_at = Column(DateTime, default=utcnow)
    gallery_urls = Column(JSON, default=list)
    is_free = Column(Boolean, default=False)
    min_price = Column(Integer, nullable=True)
    schedule_type = Column(String, default="single")
    sessions = Column(JSON, default=list)
    period_start = Column(String, nullable=True)
    period_end = Column(String, nullable=True)
    source_url = Column(String, nullable=True, unique=True)
    created_at = Column(DateTime, default=utcnow)


class NewsDB(Base):
    __tablename__ = "news"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String, nullable=False)
    content = Column(Text, nullable=True)
    category = Column(String, default="city")
    published_at_label = Column(String, nullable=False)
    external_url = Column(String, nullable=False)
    cover_url = Column(String, nullable=True)
    video_url = Column(String, nullable=True)
    gallery_urls = Column(JSON, default=list)
    updated_at = Column(DateTime, default=utcnow)


class ProposalDB(Base):
    __tablename__ = "proposals"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    payload = Column(JSON, nullable=False)
    file_urls = Column(JSON, default=list)
    created_at = Column(DateTime, default=utcnow)


class EventCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=300)
    category: str
    age_rating: str = "0+"
    venue_name: str = Field(..., min_length=1, max_length=300)
    venue_address: str = Field(..., min_length=1, max_length=500)
    map_url: Optional[str] = None
    ticket_url: Optional[str] = None
    description: str = Field(..., min_length=1)
    cover_url: Optional[str] = None
    video_url: Optional[str] = None
    gallery_urls: List[str] = Field(default_factory=list)
    is_free: bool = False
    min_price: Optional[int] = Field(default=None, ge=0)
    schedule_type: str = "single"
    sessions: List[dict[str, Any]] = Field(default_factory=list)
    period_start: Optional[str] = None
    period_end: Optional[str] = None

    @field_validator("category")
    @classmethod
    def _validate_category(cls, v: str) -> str:
        val = v.strip()
        if val not in ALLOWED_CATEGORIES:
            raise ValueError("Недопустимая категория")
        return val

    @field_validator("age_rating")
    @classmethod
    def _validate_age(cls, v: str) -> str:
        val = v.strip()
        if val not in ALLOWED_AGE_RATINGS:
            raise ValueError("Недопустимое возрастное ограничение")
        return val

    @field_validator("schedule_type")
    @classmethod
    def _validate_schedule_type(cls, v: str) -> str:
        val = v.strip()
        if val not in ("single", "multiple", "period"):
            raise ValueError("Недопустимый тип расписания")
        return val

    @field_validator("map_url", "ticket_url")
    @classmethod
    def _validate_http_url(cls, v: Optional[str]) -> Optional[str]:
        if v is None or not v.strip():
            return None
        val = v.strip()
        if not is_safe_http_url(val):
            raise ValueError("Ссылка должна начинаться с http:// или https://")
        return val

    @field_validator("cover_url", "video_url")
    @classmethod
    def _validate_media_url(cls, v: Optional[str]) -> Optional[str]:
        if v is None or not v.strip():
            return None
        val = v.strip()
        if not is_safe_media_url(val):
            raise ValueError("Некорректный URL медиафайла")
        return val

    @field_validator("gallery_urls")
    @classmethod
    def _validate_gallery_urls(cls, items: List[str]) -> List[str]:
        cleaned: List[str] = []
        for url in items:
            val = str(url).strip()
            if not is_safe_media_url(val):
                raise ValueError(f"Некорректный URL в галерее: {val}")
            cleaned.append(val)
        return cleaned
