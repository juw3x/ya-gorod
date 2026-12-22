import logging
import os
import re
from datetime import datetime
from typing import Dict, List, Optional
from urllib.parse import urljoin

import httpx
from bs4 import BeautifulSoup
from sqlalchemy.orm import Session

from config import NOYABRSK_TZ, utcnow

logger = logging.getLogger(__name__)

OFFICIAL_CHANNELS = {"noyabrsk_adm", "yanao_ru", "yanao_official"}

CATEGORY_MAP = {
    "концерт": "Концерт",
    "квартирник": "Концерт",
    "спектакль": "Спектакль",
    "кино": "Кинопоказ",
    "выставк": "Выставка",
    "экскурси": "Экскурсия",
    "мастер-класс": "Мастер-класс",
    "фестивал": "Фестиваль",
    "ярмарк": "Ярмарка",
    "спорт": "Спорт",
    "турнир": "Спорт",
    "соревнован": "Спорт",
}

RU_MONTHS = {
    "января": 1, "февраля": 2, "марта": 3, "апреля": 4,
    "мая": 5, "июня": 6, "июля": 7, "августа": 8,
    "сентября": 9, "октября": 10, "ноября": 11, "декабря": 12,
}

_HEADERS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"}


def get_channels() -> List[str]:
    raw = os.getenv("TG_CHANNELS", "yanao_ru,mig_noyabrsk,noyabrsk_info")
    return [c.strip().lstrip("@") for c in raw.split(",") if c.strip()]


def _detect_category(text_lower: str) -> str:
    for key, cat in CATEGORY_MAP.items():
        if key in text_lower:
            return cat
    return "Другое"


def _extract_time(text: str) -> Optional[str]:
    m = re.search(r"\b([01]?\d|2[0-3]):([0-5]\d)\b", text)
    if not m:
        return None
    return f"{int(m.group(1)):02d}:{m.group(2)}"


def _extract_min_price(text: str) -> Optional[int]:
    if not text:
        return None
    cleaned = text.replace("\u00a0", " ")
    m = re.search(r"(?:от\s*)?(\d[\d\s]{0,6})\s*(?:₽|руб\.?|р\.(?!\w))", cleaned, re.IGNORECASE)
    if not m:
        m = re.search(
            r"(?:цена|стоимость|билеты?)[:\s-]+(?:от\s*)?(\d[\d\s]{0,6})(?!\s*(?:лет|год|\+|мин|час|чел|%|м\b))",
            cleaned,
            re.IGNORECASE,
        )
    if not m:
        return None
    digits = re.sub(r"\s+", "", m.group(1))
    try:
        val = int(digits)
        return val if val > 0 else None
    except ValueError:
        return None


def _format_ru_time(iso_str: Optional[str]) -> str:
    try:
        dt = (
            datetime.fromisoformat(iso_str.replace("Z", "+00:00")).astimezone(NOYABRSK_TZ)
            if iso_str
            else datetime.now(NOYABRSK_TZ)
        )
    except Exception:
        dt = datetime.now(NOYABRSK_TZ)
    return dt.strftime("%d.%m в %H:%M")


def _extract_bg_url(el) -> Optional[str]:
    if not el:
        return None
    style = el.get("style", "")
    m = re.search(r"url\(['\"]?(https?://[^'\")]+)['\"]?\)", style)
    return m.group(1) if m else None


def _extract_post_media(msg) -> Dict[str, object]:
    cover_url = None
    gallery: List[str] = []
    for photo in msg.select(".tgme_widget_message_photo_wrap"):
        u = _extract_bg_url(photo)
        if u:
            if not cover_url:
                cover_url = u
            else:
                gallery.append(u)

    if not cover_url:
        for selector in (
            ".tgme_widget_message_video_thumb",
            ".tgme_widget_message_roundvideo_thumb",
            ".link_preview_image",
        ):
            u = _extract_bg_url(msg.select_one(selector))
            if u:
                cover_url = u
                break

    video_el = msg.select_one("video[src]")
    video_url = video_el.get("src") if video_el else None
    if not cover_url and video_el and video_el.get("poster"):
        cover_url = video_el.get("poster")

    return {"cover_url": cover_url, "video_url": video_url, "gallery_urls": gallery}


async def fetch_channel_posts(channel: str) -> List[Dict]:
    url = f"https://t.me/s/{channel}"
    async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
        resp = await client.get(url, headers=_HEADERS)
        if resp.status_code != 200:
            logger.warning("[tg_parser] %s returned HTTP %s", channel, resp.status_code)
            return []

    soup = BeautifulSoup(resp.text, "html.parser")
    posts = []

    for msg in soup.select(".tgme_widget_message_wrap"):
        link_el = msg.select_one("a.tgme_widget_message_date")
        text_el = msg.select_one(".tgme_widget_message_text")
        if not link_el or not text_el:
            continue

        post_url = link_el.get("href", "")
        for br in text_el.find_all("br"):
            br.replace_with("\n")
        raw_text = text_el.get_text("", strip=False).strip()

        alnum_only = re.sub(r"[^А-Яа-яЁёA-Za-z0-9]", "", raw_text)
        if len(alnum_only) < 20:
            continue

        lines = [re.sub(r"\s+", " ", ln).strip() for ln in raw_text.splitlines()]
        text_lines = [ln for ln in lines if re.search(r"[А-Яа-яЁёA-Za-z0-9]{3,}", ln)]
        title = (text_lines[0] if text_lines else raw_text)[:110]

        media = _extract_post_media(msg)
        time_el = msg.select_one("time[datetime]")
        iso_dt = time_el.get("datetime") if time_el else None

        posts.append({
            "channel": channel,
            "url": post_url,
            "title": title,
            "text": raw_text,
            "cover_url": media["cover_url"],
            "video_url": media["video_url"],
            "gallery_urls": media["gallery_urls"],
            "iso_dt": iso_dt,
        })
    return posts[-15:]


def _parse_ru_date_time(date_str: str, now_dt: datetime):
    date_iso = now_dt.strftime("%Y-%m-%d")
    time_str = _extract_time(date_str)
    m = re.search(r"(\d{1,2})\s+([а-яё]+)", date_str.lower())
    if m:
        day = int(m.group(1))
        month = RU_MONTHS.get(m.group(2))
        if month:
            year = now_dt.year + (1 if month < now_dt.month - 1 else 0)
            try:
                date_iso = datetime(year, month, day).strftime("%Y-%m-%d")
            except ValueError:
                pass
    return date_iso, time_str


async def fetch_rus_noyabrsk_events() -> List[Dict]:
    url = "https://rus-noyabrsk.ru/afisha/"
    async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
        resp = await client.get(url, headers=_HEADERS)
        if resp.status_code != 200:
            logger.warning("[rus_parser] HTTP %s for %s", resp.status_code, url)
            return []

    soup = BeautifulSoup(resp.text, "html.parser")
    events = []
    for card in soup.select("article.event-card"):
        title_el = card.select_one("h3 a")
        if not title_el:
            continue
        title = title_el.get_text(" ", strip=True)
        link = title_el.get("href", "").strip()
        if not link:
            continue
        link = urljoin(url, link)

        img_el = card.select_one(".event-card__image img")
        raw_cover = img_el.get("src", "").strip() if img_el else ""
        cover_url = urljoin(url, raw_cover) if raw_cover else None

        age_el = card.select_one(".event-card__image span")
        age_rating = age_el.get_text(strip=True) if age_el else "0+"

        kicker_el = card.select_one(".event-kicker")
        kicker = kicker_el.get_text(strip=True) if kicker_el else "Мероприятие"

        date_el = card.select_one(".event-card__date")
        date_text = date_el.get_text(" ", strip=True) if date_el else ""

        venue_el = card.select_one(".event-card__venue")
        venue = venue_el.get_text(" ", strip=True) if venue_el else "г. Ноябрьск, ГДКиК «Русь»"

        price_el = card.select_one(".event-card__bottom span")
        price_text = price_el.get_text(" ", strip=True) if price_el else ""

        desc_parts = [f"{kicker}."]
        if date_text:
            desc_parts.append(f"Дата и время: {date_text}")
        if venue:
            desc_parts.append(f"Адрес: {venue}")
        if price_text:
            desc_parts.append(f"Билеты: {price_text}")

        events.append({
            "title": title[:120],
            "url": link,
            "cover_url": cover_url,
            "age_rating": age_rating,
            "kicker": kicker,
            "date_text": date_text,
            "venue": venue,
            "price_text": price_text,
            "description": "\n".join(desc_parts),
        })
    return events


async def run_parse_cycle(db: Session, EventDB, NewsDB) -> Dict[str, object]:
    added_events = 0
    added_news = 0
    now_dt = datetime.now(NOYABRSK_TZ)

    # All Telegram posts are routed to NewsDB; afisha events come from rus-noyabrsk.ru.
    for channel in get_channels():
        try:
            posts = await fetch_channel_posts(channel)
        except Exception:
            logger.warning("[tg_parser] Failed to fetch channel @%s", channel, exc_info=True)
            continue

        for p in posts:
            exists = db.query(NewsDB).filter(NewsDB.external_url == p["url"]).first()
            if exists:
                if not exists.content:
                    exists.content = p["text"]
                exists.updated_at = utcnow()
                if p["cover_url"]:
                    exists.cover_url = p["cover_url"]
                if p["video_url"]:
                    exists.video_url = p["video_url"]
                if hasattr(exists, "gallery_urls") and p["gallery_urls"]:
                    exists.gallery_urls = p["gallery_urls"]
                continue
            news_kwargs = {
                "title": p["title"],
                "content": p["text"],
                "category": "official" if channel.lower() in OFFICIAL_CHANNELS else "city",
                "published_at_label": _format_ru_time(p["iso_dt"]),
                "external_url": p["url"],
                "cover_url": p["cover_url"],
                "video_url": p["video_url"],
            }
            if hasattr(NewsDB, "gallery_urls"):
                news_kwargs["gallery_urls"] = p["gallery_urls"]
            db.add(NewsDB(**news_kwargs))
            added_news += 1

    rus_error = None
    try:
        rus_events = await fetch_rus_noyabrsk_events()
        logger.info("[rus_parser] parsed %d events", len(rus_events))
    except Exception as exc:
        rus_error = repr(exc)
        logger.warning("[rus_parser] ERROR: %s", rus_error, exc_info=True)
        rus_events = []

    for e in rus_events:
        date_iso, start_time = _parse_ru_date_time(e["date_text"], now_dt)
        text_lower = f"{e['title']} {e['kicker']}".lower()
        price_lower = e["price_text"].lower()
        is_free = "бесплатн" in price_lower or bool(re.match(r"^\s*0\s*(?:₽|руб|$)", price_lower))
        min_price = None if is_free else _extract_min_price(e["price_text"])
        exists = db.query(EventDB).filter(EventDB.source_url == e["url"]).first()
        if exists:
            exists.updated_at = utcnow()
            if e["cover_url"]:
                exists.cover_url = e["cover_url"]
            exists.description = e["description"]
            exists.is_free = is_free
            exists.min_price = None if is_free else (min_price if min_price is not None else exists.min_price)
            exists.schedule_type = "single"
            exists.period_start = date_iso
            exists.period_end = date_iso
            exists.sessions = [{"date": date_iso, "startTime": start_time, "endTime": "23:59"}]
            continue
        ev = EventDB(
            title=e["title"],
            category=_detect_category(text_lower),
            age_rating=e["age_rating"],
            venue_name="ГДКиК «Русь» / КСЦ «Ямал»",
            venue_address=e["venue"],
            ticket_url=e["url"],
            description=e["description"],
            cover_url=e["cover_url"],
            video_url=None,
            gallery_urls=[],
            is_free=is_free,
            min_price=min_price,
            schedule_type="single",
            period_start=date_iso,
            period_end=date_iso,
            sessions=[{"date": date_iso, "startTime": start_time, "endTime": "23:59"}],
            source_url=e["url"],
        )
        db.add(ev)
        added_events += 1

    db.commit()
    return {
        "added_events": added_events,
        "added_news": added_news,
        "rus_found": len(rus_events),
        "rus_error": rus_error,
    }


async def fetch_single_post_media(
    post_url: str,
    client: Optional[httpx.AsyncClient] = None,
) -> Dict[str, Optional[str]]:
    if not post_url:
        return {"cover_url": None, "video_url": None}
    clean_url = post_url.split("?")[0].rstrip("/")
    m = re.search(r"t\.me/([A-Za-z0-9_]+)/(\d+)$", clean_url)
    if not m:
        return {"cover_url": None, "video_url": None}
    channel, msg_id = m.group(1), m.group(2)

    s_url = f"https://t.me/s/{channel}/{msg_id}"
    owns_client = client is None
    http_client = client or httpx.AsyncClient(timeout=15.0, follow_redirects=True)
    try:
        resp = await http_client.get(s_url, headers=_HEADERS, follow_redirects=True)
        if resp.status_code != 200:
            return {"cover_url": None, "video_url": None}
    finally:
        if owns_client:
            await http_client.aclose()

    soup = BeautifulSoup(resp.text, "html.parser")
    target_msg = soup.select_one(f'[data-post="{channel}/{msg_id}"]')
    if not target_msg:
        for msg in soup.select(".tgme_widget_message_wrap"):
            link_el = msg.select_one("a.tgme_widget_message_date")
            href = (link_el.get("href") or "").split("?")[0].rstrip("/") if link_el else ""
            if href.endswith(f"/{msg_id}"):
                target_msg = msg
                break

    if not target_msg:
        return {"cover_url": None, "video_url": None}

    media = _extract_post_media(target_msg)
    return {
        "cover_url": media["cover_url"],
        "video_url": media["video_url"],
    }
