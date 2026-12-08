import uuid
from datetime import datetime
from typing import Any, List, Optional

from pydantic import BaseModel
from sqlalchemy import JSON, Boolean, Column, DateTime, Integer, LargeBinary, String, Text

from database import Base


class MediaFileDB(Base):
    __tablename__ = "media_files"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    filename = Column(String, nullable=False)
    content_type = Column(String, default="application/octet-stream")
    data = Column(LargeBinary, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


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
    updated_at = Column(DateTime, default=datetime.utcnow)
    gallery_urls = Column(JSON, default=list)
    is_free = Column(Boolean, default=False)
    min_price = Column(Integer, nullable=True)
    schedule_type = Column(String, default="single")
    sessions = Column(JSON, default=list)
    period_start = Column(String, nullable=True)
    period_end = Column(String, nullable=True)
    source_url = Column(String, nullable=True, unique=True)
    created_at = Column(DateTime, default=datetime.utcnow)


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
    updated_at = Column(DateTime, default=datetime.utcnow)


class ProposalDB(Base):
    __tablename__ = "proposals"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    payload = Column(JSON, nullable=False)
    file_urls = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)


class EventCreate(BaseModel):
    title: str
    category: str
    age_rating: str = "0+"
    venue_name: str
    venue_address: str
    map_url: Optional[str] = None
    ticket_url: Optional[str] = None
    description: str
    cover_url: Optional[str] = None
    video_url: Optional[str] = None
    gallery_urls: List[str] = []
    is_free: bool = False
    min_price: Optional[int] = None
    schedule_type: str = "single"
    sessions: List[dict[str, Any]] = []
    period_start: Optional[str] = None
    period_end: Optional[str] = None
