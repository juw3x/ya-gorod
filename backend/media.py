import logging
import os
import uuid
from urllib.parse import quote, urljoin

import httpx
from fastapi import APIRouter, Depends, File, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.orm import Session

from auth import require_admin_api
from config import (
    ALLOWED_EXTS,
    MAX_FILE_SIZE,
    MAX_FILE_SIZE_MB,
    MEDIA_DIR,
    PUBLIC_BASE_URL,
    is_allowed_proxy_url,
)
from database import get_db
from models import EventDB, MediaFileDB, NewsDB

logger = logging.getLogger(__name__)
router = APIRouter()

_MAX_REDIRECTS = 5


def proxy_url(url: str | None) -> str | None:
    if not url or not isinstance(url, str):
        return url
    if is_allowed_proxy_url(url):
        return f"{PUBLIC_BASE_URL}/api/proxy?url={quote(url, safe='')}"
    return url


def serialize_model(obj) -> dict:
    data = {c.name: getattr(obj, c.name) for c in obj.__table__.columns}
    for k in ("cover_url", "video_url", "preview_url", "media_url", "image_url"):
        if k in data and data[k]:
            data[k] = proxy_url(data[k])
    if "gallery_urls" in data and isinstance(data["gallery_urls"], list):
        data["gallery_urls"] = [proxy_url(u) for u in data["gallery_urls"] if u]
    return data


async def _send_with_safe_redirects(
    client: httpx.AsyncClient,
    method: str,
    url: str,
    headers: dict[str, str],
) -> httpx.Response:
    current_url = url
    for _ in range(_MAX_REDIRECTS + 1):
        if not is_allowed_proxy_url(current_url):
            raise HTTPException(status_code=403, detail="Redirect host not allowed")
        req = client.build_request(method, current_url, headers=headers)
        upstream = await client.send(req, stream=True)
        if upstream.status_code in (301, 302, 303, 307, 308):
            location = upstream.headers.get("location")
            await upstream.aclose()
            if not location:
                raise HTTPException(status_code=502, detail="Invalid upstream redirect")
            current_url = urljoin(current_url, location)
            continue
        return upstream
    raise HTTPException(status_code=502, detail="Too many upstream redirects")


@router.api_route("/media/{file_id}", methods=["GET", "HEAD"])
def get_media_file(file_id: str, db: Session = Depends(get_db)):
    item = db.query(MediaFileDB).filter(MediaFileDB.id == file_id).first()
    if item:
        return Response(
            content=item.data,
            media_type=item.content_type or "application/octet-stream",
            headers={
                "Cache-Control": "public, max-age=31536000, immutable",
                "X-Content-Type-Options": "nosniff",
            },
        )

    safe_name = os.path.basename(file_id)
    if not safe_name or safe_name != file_id or safe_name in (".", ".."):
        raise HTTPException(status_code=404, detail="Файл не найден")

    real_media_dir = os.path.realpath(MEDIA_DIR)
    candidate_path = os.path.realpath(os.path.join(real_media_dir, safe_name))
    if not candidate_path.startswith(real_media_dir + os.sep) or not os.path.isfile(candidate_path):
        raise HTTPException(status_code=404, detail="Файл не найден")

    return FileResponse(
        candidate_path,
        headers={
            "Cache-Control": "public, max-age=31536000, immutable",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.api_route("/api/proxy", methods=["GET", "HEAD"])
async def proxy_media(url: str, request: Request, db: Session = Depends(get_db)):
    if not is_allowed_proxy_url(url):
        raise HTTPException(status_code=403, detail="Host not allowed")

    headers = {"User-Agent": "Mozilla/5.0"}
    if "range" in request.headers:
        headers["Range"] = request.headers["range"]

    client = httpx.AsyncClient(follow_redirects=False, timeout=30.0)
    try:
        upstream = await _send_with_safe_redirects(client, request.method, url, headers)
    except HTTPException:
        await client.aclose()
        raise
    except Exception:
        logger.warning("Upstream proxy error for %s", url, exc_info=True)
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
                fresh = await fetch_single_post_media(post_url, client=client)
                if fresh["cover_url"]:
                    record.cover_url = fresh["cover_url"]
                if fresh["video_url"]:
                    record.video_url = fresh["video_url"]
                db.commit()
                fresh_url = fresh["video_url"] if is_video else fresh["cover_url"]
            except Exception:
                db.rollback()
                logger.warning("Failed to refresh expired media for %s", post_url, exc_info=True)

        if fresh_url:
            try:
                upstream = await _send_with_safe_redirects(client, request.method, fresh_url, headers)
            except HTTPException:
                await client.aclose()
                raise
            except Exception:
                logger.warning("Upstream refresh error for %s", fresh_url, exc_info=True)
                await client.aclose()
                raise HTTPException(status_code=502, detail="Upstream refresh error")
        else:
            await client.aclose()
            raise HTTPException(status_code=404, detail="Media expired")

    resp_headers = {
        "Cache-Control": "public, max-age=86400" if upstream.status_code in (200, 206) else "no-store",
        "X-Content-Type-Options": "nosniff",
    }
    for h in ("content-type", "content-length", "content-range", "accept-ranges"):
        if h in upstream.headers:
            resp_headers[h] = upstream.headers[h]

    if request.method == "HEAD":
        status_code = upstream.status_code
        await upstream.aclose()
        await client.aclose()
        return Response(status_code=status_code, headers=resp_headers)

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


@router.post("/api/upload", dependencies=[Depends(require_admin_api)])
async def upload_media(file: UploadFile = File(...)):
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXTS:
        raise HTTPException(status_code=400, detail=f"Неподдерживаемый формат файла: {ext}")
    content = await file.read(MAX_FILE_SIZE + 1)
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail=f"Размер файла превышает {MAX_FILE_SIZE_MB} МБ")
    if not content:
        raise HTTPException(status_code=400, detail="Пустой файл")
    os.makedirs(MEDIA_DIR, exist_ok=True)
    filename = f"{uuid.uuid4().hex}{ext}"
    with open(os.path.join(MEDIA_DIR, filename), "wb") as f:
        f.write(content)
    return {"url": f"/media/{filename}", "filename": filename, "size": len(content)}
