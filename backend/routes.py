import json
import os
import uuid
from typing import List

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from sqlalchemy import text
from sqlalchemy.orm import Session

from auth import require_admin_api
from config import (
    ALLOWED_EXTS,
    MAX_FILE_SIZE,
    MAX_FILE_SIZE_MB,
    MAX_FILES_COUNT,
    PRIVATE_PROPOSALS_DIR,
)
from database import get_db
from media import proxy_url, serialize_model
from models import BannerDB, EventCreate, EventDB, NewsDB, ProposalDB, StoryDB
from parser import run_parse_cycle
from validators import validate_proposal_payload

router = APIRouter(prefix="/api")


@router.get("/health")
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "db": "ok"}


@router.get("/home")
def get_home(db: Session = Depends(get_db)):
    events = db.query(EventDB).order_by(EventDB.updated_at.desc()).all()
    manual_stories = [
        {
            "id": s.id,
            "title": s.title,
            "preview_url": proxy_url(s.preview_url),
            "media_url": proxy_url(s.media_url),
            "is_video": bool(s.is_video),
            "description": s.description or s.title,
        }
        for s in db.query(StoryDB).all()
    ]
    news_media = (
        db.query(NewsDB)
        .filter(NewsDB.cover_url.isnot(None))
        .order_by(NewsDB.updated_at.desc())
        .limit(6)
        .all()
    )
    auto_stories = [
        {
            "id": n.id,
            "title": n.title[:28] + ("…" if len(n.title) > 28 else ""),
            "preview_url": proxy_url(n.cover_url),
            "media_url": proxy_url(n.video_url or n.cover_url),
            "is_video": bool(n.video_url),
            "description": n.content or n.title,
        }
        for n in news_media
    ]

    manual_banners = [
        {
            "id": b.id,
            "title": b.title,
            "subtitle": b.subtitle,
            "image_url": proxy_url(b.image_url),
            "target_url": b.target_url,
        }
        for b in db.query(BannerDB).all()
    ]
    src = [e for e in events if e.cover_url][:3]
    if not src:
        src = (
            db.query(NewsDB)
            .filter(NewsDB.cover_url.isnot(None))
            .order_by(NewsDB.updated_at.desc())
            .limit(3)
            .all()
        )
    auto_banners = [
        {
            "id": item.id,
            "title": item.title[:50],
            "subtitle": getattr(item, "venue_name", None) or getattr(item, "published_at_label", "Ноябрьск"),
            "image_url": proxy_url(item.cover_url),
            "target_url": getattr(item, "ticket_url", None) or getattr(item, "external_url", None),
        }
        for item in src
    ]

    return {
        "stories": manual_stories + auto_stories,
        "banners": manual_banners + auto_banners,
        "events": [serialize_model(e) for e in events],
    }


@router.get("/events")
def list_events(
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    items = db.query(EventDB).order_by(EventDB.created_at.desc()).offset(offset).limit(limit).all()
    total = db.query(EventDB).count()
    return {"total": total, "items": [serialize_model(e) for e in items]}


@router.post("/events", dependencies=[Depends(require_admin_api)])
def create_event(event: EventCreate, db: Session = Depends(get_db)):
    obj = EventDB(**event.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return serialize_model(obj)


@router.get("/news")
def list_news(
    category: str = "all",
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    q = db.query(NewsDB)
    if category in ("official", "city"):
        q = q.filter(NewsDB.category == category)
    total = q.count()
    items = q.order_by(NewsDB.updated_at.desc()).offset(offset).limit(limit).all()
    return {"total": total, "items": [serialize_model(n) for n in items]}


@router.post("/proposals")
async def create_proposal(
    payload: str = Form(...),
    files: List[UploadFile] = File(default=[]),
    db: Session = Depends(get_db),
):
    try:
        data = json.loads(payload)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Некорректный JSON в заявке")

    if not isinstance(data, dict):
        raise HTTPException(status_code=400, detail="Некорректный формат заявки")

    errors = validate_proposal_payload(data)
    if len(files) > MAX_FILES_COUNT:
        errors["files"] = f"Максимум {MAX_FILES_COUNT} вложений"

    validated_files = []
    if not errors:
        for file in files:
            ext = os.path.splitext(file.filename or "")[1].lower()
            if ext not in ALLOWED_EXTS:
                errors["files"] = f"Неподдерживаемый формат файла: {file.filename}"
                break
            content = await file.read(MAX_FILE_SIZE + 1)
            if len(content) > MAX_FILE_SIZE:
                errors["files"] = f"Файл {file.filename} превышает {MAX_FILE_SIZE_MB} МБ"
                break
            validated_files.append((ext, content))

    if errors:
        raise HTTPException(status_code=422, detail={"message": "Ошибка валидации заявки", "errors": errors})

    os.makedirs(PRIVATE_PROPOSALS_DIR, exist_ok=True)
    saved_paths: list[str] = []
    written_full_paths: list[str] = []
    try:
        for ext, content in validated_files:
            filename = f"{uuid.uuid4().hex}{ext}"
            full_path = os.path.join(PRIVATE_PROPOSALS_DIR, filename)
            with open(full_path, "wb") as f:
                f.write(content)
            written_full_paths.append(full_path)
            saved_paths.append(f"private_proposals/{filename}")

        proposal = ProposalDB(payload=data, file_urls=saved_paths)
        db.add(proposal)
        db.commit()
        db.refresh(proposal)
    except Exception:
        db.rollback()
        for path in written_full_paths:
            try:
                os.remove(path)
            except OSError:
                pass
        raise
    return {"id": proposal.id, "files": saved_paths}


@router.post("/parser/run", dependencies=[Depends(require_admin_api)])
async def trigger_parser(db: Session = Depends(get_db)):
    result = await run_parse_cycle(db, EventDB, NewsDB)
    return {"status": "ok", **result}


@router.post("/parser/reset", dependencies=[Depends(require_admin_api)])
async def reset_and_reparse(db: Session = Depends(get_db)):
    db.query(EventDB).filter(EventDB.source_url.isnot(None)).delete()
    db.query(NewsDB).delete()
    db.commit()
    result = await run_parse_cycle(db, EventDB, NewsDB)
    return {"status": "ok", **result}
