import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from admin import create_admin_router
from config import MEDIA_DIR, PARSE_INTERVAL_SECONDS, PRIVATE_PROPOSALS_DIR, ensure_storage_dirs
from database import SessionLocal, get_db, init_db
from media import router as media_router
from models import BannerDB, EventDB, MediaFileDB, NewsDB, ProposalDB, StoryDB
from parser import run_parse_cycle
from routes import router as api_router


async def _parser_background_loop():
    while True:
        db = SessionLocal()
        try:
            await run_parse_cycle(db, EventDB, NewsDB)
        except Exception as exc:
            print("Parser error:", exc)
        finally:
            db.close()
        await asyncio.sleep(PARSE_INTERVAL_SECONDS)


@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_storage_dirs()
    init_db()
    task = asyncio.create_task(_parser_background_loop())
    yield
    task.cancel()


app = FastAPI(title="Ya-Gorod API", version="1.0.0", lifespan=lifespan)

app.add_middleware(GZipMiddleware, minimum_size=500)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(media_router)
app.include_router(api_router)
app.include_router(
    create_admin_router(
        get_db=get_db,
        StoryDB=StoryDB,
        BannerDB=BannerDB,
        EventDB=EventDB,
        NewsDB=NewsDB,
        ProposalDB=ProposalDB,
        MediaFileDB=MediaFileDB,
        media_dir=MEDIA_DIR,
        private_dir=PRIVATE_PROPOSALS_DIR,
        run_parse_cycle=run_parse_cycle,
    )
)
