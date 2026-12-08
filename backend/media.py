import os
import uuid
from urllib.parse import quote, urlparse

import httpx
from fastapi import APIRouter, Depends, File, HTTPException, Request, Response, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from config import ALLOWED_EXTS, ALLOWED_PROXY_HOSTS, MAX_FILE_SIZE, MEDIA_DIR, PUBLIC_BASE_URL
from database import get_db
from models import EventDB, MediaFileDB, NewsDB

router = APIRouter()


def proxy_url(url: str | None) -> str | None:
    if not url or not isinstance(url, str):
        return url
    host = (urlparse(url).hostname or "").lower()
    if any(host == h or host.endswith("." + h) for h in ALLOWED_PROXY_HOSTS):
        return f"{PUBLIC_BASE_URL}/api/proxy?url={quote(url, safe='')}"
    return url


def serialize_model(obj) -> dict:
    data = {c.name: getattr(obj, c.name) for c in obj.__table__.columns}
    for k in ("cover_url", "video_url", "preview_url", "media_url", "image_url"):
        if k in data and data[k]:
            data[k] = proxy_url(data[k])
    if "gallery_urls" in data and isinstance(data["gallery_urls"], list):
        data["gallery_urls"] = [proxy_url(u) for u in data["gallery_urls"]]
    return data


@router.api_route("/media/{file_id}", methods=["GET", "HEAD"])
def get_media_file(file_id: str, db: Session = Depends(get_db)):
    item = db.query(MediaFileDB).filter(MediaFileDB.id == file_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Файл не найден")
    return Response(
        content=item.data,
        media_type=item.content_type,
        headers={"Cache-Control": "public, max-age=31536000, immutable"},
    )


@router.api_route("/api/proxy", methods=["GET", "HEAD"])
async def proxy_media(url: str, request: Request, db: Session = Depends(get_db)):
    host = (urlparse(url).hostname or "").lower()
    if not any(host == h or host.endswith("." + h) for h in ALLOWED_PROXY_HOSTS):
        raise HTTPException(status_code=403, detail="Host not allowed")

    headers = {"User-Agent": "Mozilla/5.0"}
    if "range" in request.headers:
        headers["Range"] = request.headers["range"]

    client = httpx.AsyncClient(follow_redirects=True, timeout=30.0)
    try:
        req = client.build_request(request.method, url, headers=headers)
        upstream = await client.send(req, stream=True)
    except Exception:
        await client.aclose()
        raise HTTPException(status_code=502, detail="Upstream error")

    if upstream.status_code in (403, 404, 410):
        await upstream.aclose()
        from parser import fetch_single_post_media

        is_video = False
        post_url = None
        record = db.query(NewsDB).filter((NewsDB.cover_url == url) | (NewsDB.video_url == url)).first()
        if record:
            is_video = record.video_url == url
            post_url = record.external_url
        else:
            record = db.query(EventDB).filter((EventDB.cover_url == url) | (EventDB.video_url == url)).first()
            if record:
                is_video = record.video_url == url
                post_url = record.source_url

        fresh_url = None
        if record and post_url:
            try:
                fresh = await fetch_single_post_media(post_url)
                if fresh["cover_url"]:
                    record.cover_url = fresh["cover_url"]
                if fresh["video_url"]:
                    record.video_url = fresh["video_url"]
                db.commit()
                fresh_url = fresh["video_url"] if is_video else fresh["cover_url"]
            except Exception:
                pass

        if fresh_url:
            try:
                req = client.build_request(request.method, fresh_url, headers=headers)
                upstream = await client.send(req, stream=True)
            except Exception:
                await client.aclose()
                raise HTTPException(status_code=502, detail="Upstream refresh error")
        else:
            await client.aclose()
            raise HTTPException(status_code=404, detail="Media expired")

    resp_headers = {
        "Cache-Control": "public, max-age=86400" if upstream.status_code in (200, 206) else "no-store"
    }
    for h in ("content-type", "content-length", "content-range", "accept-ranges"):
        if h in upstream.headers:
            resp_headers[h] = upstream.headers[h]

    async def _iter():
        try:
            async for chunk in upstream.aiter_bytes(chunk_size=65536):
                yield chunk
        finally:
            await upstream.aclose()
            await client.aclose()

    return StreamingResponse(
        _iter(),
        status_code=upstream.status_code,
        headers=resp_headers,
        media_type=upstream.headers.get("content-type"),
    )


@router.post("/api/upload")
async def upload_media(file: UploadFile = File(...)):
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXTS:
        raise HTTPException(status_code=400, detail=f"Неподдерживаемый формат файла: {ext}")
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="Размер файла превышает 10 МБ")
    filename = f"{uuid.uuid4().hex}{ext}"
    with open(os.path.join(MEDIA_DIR, filename), "wb") as f:
        f.write(content)
    return {"url": f"/media/{filename}", "filename": filename, "size": len(content)}
