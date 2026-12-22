from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker

from config import DATABASE_URL

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    import models  # noqa: F401 - register ORM tables on Base.metadata

    Base.metadata.create_all(bind=engine)
    with engine.begin() as conn:
        if engine.dialect.name == "postgresql":
            conn.execute(text("ALTER TABLE events ADD COLUMN IF NOT EXISTS source_url VARCHAR"))
            conn.execute(text("ALTER TABLE news ADD COLUMN IF NOT EXISTS content TEXT"))
            conn.execute(text("ALTER TABLE news ADD COLUMN IF NOT EXISTS video_url VARCHAR"))
            conn.execute(text("ALTER TABLE news ADD COLUMN IF NOT EXISTS gallery_urls JSON DEFAULT '[]'"))
            conn.execute(text("ALTER TABLE stories ADD COLUMN IF NOT EXISTS description TEXT"))
            conn.execute(text("ALTER TABLE news ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP DEFAULT NOW()"))
            conn.execute(text("ALTER TABLE events ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP DEFAULT NOW()"))
        conn.execute(text("DELETE FROM stories WHERE preview_url LIKE '%picsum.photos%'"))
        conn.execute(text("DELETE FROM banners WHERE image_url LIKE '%picsum.photos%'"))
        conn.execute(text("DELETE FROM events WHERE source_url IS NULL AND cover_url LIKE '%picsum.photos%'"))
        conn.execute(text("DELETE FROM news WHERE external_url LIKE '%example.com%'"))
