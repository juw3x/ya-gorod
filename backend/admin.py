import json
import os
import uuid
from datetime import datetime
from typing import Optional
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session

from admin_ui import ICONS, esc, render_login_page, render_shell
from auth import (
    COOKIE_NAME,
    generate_csrf_token,
    is_admin_session,
    require_csrf,
    sign_session,
    verify_credentials,
)
from config import (
    ADMIN_COOKIE_SECURE,
    ADMIN_PASSWORD,
    ALLOWED_ADMIN_MEDIA_EXTS,
    ALLOWED_AGE_RATINGS,
    ALLOWED_CATEGORIES,
    MAX_FILE_SIZE,
    MAX_FILE_SIZE_MB,
    noyabrsk_now,
    safe_http_url,
    safe_media_url,
    utcnow,
)
from media import proxy_url
from validators import _to_bool

EVENT_CATEGORIES = (
    "Концерт", "Спектакль", "Кинопоказ", "Выставка", "Экскурсия",
    "Мастер-класс", "Обучение", "Фестиваль", "Ярмарка", "Спорт", "Другое",
)
AGE_RATINGS = ("0+", "6+", "12+", "16+", "18+")
VALID_TABS = ("events", "news", "stories", "banners", "proposals")
_STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")


def _validate_optional_http_url(raw: str, field_label: str) -> Optional[str]:
    val = raw.strip()
    if not val:
        return None
    cleaned = safe_http_url(val)
    if not cleaned:
        raise HTTPException(
            status_code=400,
            detail=f"Поле «{field_label}» должно содержать корректную ссылку с http:// или https://",
        )
    return cleaned


def _validate_optional_media_url(raw: str, field_label: str) -> Optional[str]:
    val = raw.strip()
    if not val:
        return None
    cleaned = safe_media_url(val)
    if not cleaned:
        raise HTTPException(
            status_code=400,
            detail=f"Поле «{field_label}» должно содержать URL (http/https) или путь /media/...",
        )
    return cleaned


def _csrf_input(request: Request) -> str:
    return f'<input type="hidden" name="csrf_token" value="{esc(generate_csrf_token(request))}">'


def create_admin_router(
    get_db,
    StoryDB,
    BannerDB,
    EventDB,
    NewsDB,
    ProposalDB,
    MediaFileDB,
    media_dir: str,
    private_dir: str,
    run_parse_cycle,
) -> APIRouter:
    router = APIRouter()

    def _get_counts(db: Session) -> dict[str, int]:
        auto_stories = min(6, db.query(NewsDB).filter(NewsDB.cover_url.isnot(None)).count())
        return {
            "events": db.query(EventDB).count(),
            "news": db.query(NewsDB).count(),
            "stories": db.query(StoryDB).count() + auto_stories,
            "banners": db.query(BannerDB).count(),
            "proposals": db.query(ProposalDB).count(),
        }

    def _parser_status_text(db: Session) -> str:
        latest_ev = db.query(EventDB.updated_at).order_by(EventDB.updated_at.desc()).first()
        latest_nw = db.query(NewsDB.updated_at).order_by(NewsDB.updated_at.desc()).first()
        candidates = [x[0] for x in (latest_ev, latest_nw) if x and x[0]]
        if not candidates:
            return "Парсер готов к запуску"
        last_dt = max(candidates)
        mins = max(0, int((utcnow() - last_dt).total_seconds() // 60))
        if mins < 1:
            return "Парсер активен · обновлён только что"
        if mins < 60:
            return f"Парсер активен · {mins} мин назад"
        hours = mins // 60
        if hours < 24:
            return f"Парсер активен · {hours} ч назад"
        return f"Парсер активен · {last_dt.strftime('%d.%m.%Y')}"

    async def _save_upload(db: Session, upload: Optional[UploadFile]) -> Optional[str]:
        if not upload or not upload.filename:
            return None
        ext = os.path.splitext(upload.filename)[1].lower()
        if ext not in ALLOWED_ADMIN_MEDIA_EXTS:
            raise HTTPException(
                status_code=400,
                detail=f"Неподдерживаемый формат файла: {ext or 'не указан'}",
            )
        content = await upload.read(MAX_FILE_SIZE + 1)
        if not content:
            return None
        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=400,
                detail=f"Размер файла превышает {MAX_FILE_SIZE_MB} МБ",
            )
        file_id = f"{uuid.uuid4().hex}{ext}"
        media_obj = MediaFileDB(
            id=file_id,
            filename=os.path.basename(upload.filename),
            content_type=upload.content_type or "application/octet-stream",
            data=content,
        )
        db.add(media_obj)
        db.commit()
        return f"/media/{file_id}"

    @router.get("/admin/logo.png")
    def admin_logo():
        return FileResponse(
            os.path.join(_STATIC_DIR, "logo_ya.png"),
            media_type="image/png",
            headers={"Cache-Control": "public, max-age=86400"},
        )

    @router.get("/admin/login-bg.jpg")
    def admin_login_bg():
        return FileResponse(
            os.path.join(_STATIC_DIR, "login_bg.jpg"),
            media_type="image/jpeg",
            headers={"Cache-Control": "public, max-age=86400"},
        )

    @router.get("/admin/login", response_class=HTMLResponse)
    def login_page(error: str = ""):
        if not ADMIN_PASSWORD:
            return render_login_page("Вход отключён: не задана переменная окружения ADMIN_PASSWORD")
        if error == "1":
            return render_login_page("Неверный логин или пароль")
        return render_login_page("")

    @router.post("/admin/login")
    def do_login(username: str = Form(...), password: str = Form(...)):
        if verify_credentials(username, password):
            resp = RedirectResponse("/admin", status_code=303)
            resp.set_cookie(
                COOKIE_NAME,
                sign_session(username),
                httponly=True,
                secure=ADMIN_COOKIE_SECURE,
                samesite="lax",
                max_age=86400 * 7,
            )
            return resp
        return RedirectResponse("/admin/login?error=1", status_code=303)

    @router.post("/admin/logout")
    def logout(request: Request, csrf_token: str = Form("")):
        if is_admin_session(request):
            require_csrf(request, csrf_token)
        resp = RedirectResponse("/admin/login", status_code=303)
        resp.delete_cookie(COOKIE_NAME, httponly=True, secure=ADMIN_COOKIE_SECURE, samesite="lax")
        return resp

    @router.get("/admin", response_class=HTMLResponse)
    def admin_dashboard(
        request: Request,
        tab: str = Query("events"),
        q: str = Query(""),
        cat: str = Query("all"),
        msg: str = Query(""),
        db: Session = Depends(get_db),
    ):
        if not is_admin_session(request):
            return RedirectResponse("/admin/login", status_code=303)

        active_tab = tab if tab in VALID_TABS else "events"
        counts = _get_counts(db)
        csrf = generate_csrf_token(request)
        csrf_field = f'<input type="hidden" name="csrf_token" value="{esc(csrf)}">'
        toast_html = f'<div class="toast">{ICONS["check"]}<span>{esc(msg)}</span></div>' if msg else ""

        section_html = ""
        if active_tab == "events":
            eq = db.query(EventDB)
            if cat and cat != "all":
                eq = eq.filter(EventDB.category == cat)
            if q.strip():
                like = f"%{q.strip()}%"
                eq = eq.filter(EventDB.title.ilike(like) | EventDB.venue_name.ilike(like))
            events = eq.order_by(EventDB.updated_at.desc()).limit(100).all()
            cat_options = "".join(f'<option value="{esc(c)}">{esc(c)}</option>' for c in EVENT_CATEGORIES)
            age_options = "".join(f'<option value="{esc(a)}">{esc(a)}</option>' for a in AGE_RATINGS)
            quick_cats = [
                ("all", "Все"),
                ("Концерт", "Концерты"),
                ("Спектакль", "Спектакли"),
                ("Спорт", "Спорт"),
                ("Выставка", "Выставки"),
                ("Другое", "Другое"),
            ]
            q_param = f"&q={quote(q)}" if q.strip() else ""
            cat_pills_html = "".join(
                f'<a class="cat-pill {"active" if cat == key else ""}" href="/admin?tab=events&cat={quote(key)}{q_param}">{label}</a>'
                for key, label in quick_cats
            )
            status_text = _parser_status_text(db)
            rows = []
            for e in events:
                proxied_cover = proxy_url(e.cover_url) if e.cover_url else ""
                thumb = (
                    f'<img class="thumb" src="{esc(proxied_cover)}" alt="">'
                    if proxied_cover and safe_media_url(e.cover_url)
                    else '<div class="thumb"></div>'
                )
                price_label = "Бесплатно" if e.is_free else (f"от {e.min_price} ₽" if e.min_price else "Платно")
                when_label = "—"
                if isinstance(e.sessions, list) and e.sessions:
                    s0 = e.sessions[0]
                    if isinstance(s0, dict):
                        d_raw = str(s0.get("date") or "").strip()
                        t_raw = str(s0.get("start_time") or s0.get("startTime") or "").strip()
                        if d_raw:
                            try:
                                d_fmt = datetime.strptime(d_raw[:10], "%Y-%m-%d").strftime("%d.%m.%Y")
                            except ValueError:
                                d_fmt = d_raw
                            when_label = f"{d_fmt}, {t_raw}" if t_raw else d_fmt
                elif e.period_start:
                    when_label = f"{e.period_start} — {e.period_end or ''}".strip(" —")
                pv_json = json.dumps(
                    {
                        "cover": proxied_cover if safe_media_url(e.cover_url) else "",
                        "badges": [e.category, e.age_rating],
                        "title": e.title,
                        "meta": f"{when_label}\n{e.venue_name} · {e.venue_address}",
                        "price": price_label,
                        "ctaUrl": safe_http_url(e.ticket_url) or "",
                        "ctaLabel": "Купить билет",
                        "desc": (e.description or "")[:600],
                        "editUrl": f"/admin/events/{e.id}/edit",
                    },
                    ensure_ascii=False,
                )
                rows.append(
                    f"<tr class='preview-row' data-preview='{esc(pv_json)}'>"
                    f"<td style='width:76px'>{thumb}</td>"
                    f"<td><div class='item-title'>{esc(e.title)}</div>"
                    f"<div class='item-meta'>{esc(e.venue_name)} · {esc(e.venue_address)}</div></td>"
                    f"<td><span class='item-meta' style='margin:0;color:var(--ink);font-weight:500;white-space:nowrap;font-variant-numeric:tabular-nums'>{esc(when_label)}</span></td>"
                    f"<td><span class='badge badge-navy'>{esc(e.category)}</span> "
                    f"<span class='badge'>{esc(e.age_rating)}</span></td>"
                    f"<td><span class='price-text'>{esc(price_label)}</span></td>"
                    f"<td><div class='actions'>"
                    f"<a class='btn btn-icon' title='Редактировать' href='/admin/events/{esc(e.id)}/edit'>{ICONS['edit']}</a>"
                    f"<form method='post' action='/admin/events/{esc(e.id)}/delete' style='margin:0' onsubmit=\"return confirm('Удалить мероприятие?')\">"
                    f"{csrf_field}"
                    f"<button class='btn btn-icon btn-icon-danger' title='Удалить' type='submit'>{ICONS['trash']}</button></form>"
                    f"</div></td>"
                    f"</tr>"
                )
            table_body = (
                f"<div class='table-wrap'><table><thead><tr>"
                f"<th>Афиша</th><th>Событие</th><th>Дата и время</th><th>Категория</th><th>Стоимость</th><th style='text-align:right'>Действия</th>"
                f"</tr></thead><tbody>{''.join(rows)}</tbody></table></div>"
                if rows
                else "<div class='empty'>Мероприятия по этому фильтру не найдены</div>"
            )
            section_html = f"""
            <div class="page-head">
              <div>
                <h1>Афиша мероприятий</h1>
                <p class="page-sub">Показано {len(events)} из {counts["events"]} · нажмите на строку для предпросмотра</p>
              </div>
              <button class="btn btn-primary" type="button" onclick="toggleComposer('add-event-box')">
                {ICONS["plus"]}<span>Добавить мероприятие</span>
              </button>
            </div>
            {toast_html}
            <div id="add-event-box" class="composer hidden">
              <div class="composer-head">
                <h2>Новое мероприятие</h2>
                <button class="btn btn-icon" type="button" onclick="toggleComposer('add-event-box')">{ICONS["x"]}</button>
              </div>
              <form method="post" action="/admin/events" enctype="multipart/form-data">
                {csrf_field}
                <div class="form-grid">
                  <div class="field"><label>Название *</label><input type="text" name="title" required></div>
                  <div class="field"><label>Категория</label><select name="category">{cat_options}</select></div>
                  <div class="field"><label>Возраст</label><select name="age_rating">{age_options}</select></div>
                  <div class="field"><label>Площадка *</label><input type="text" name="venue_name" required></div>
                  <div class="field"><label>Адрес *</label><input type="text" name="venue_address" required></div>
                  <div class="field"><label>Дата проведения</label><input type="date" name="event_date"></div>
                  <div class="field"><label>Время начала</label><input type="time" name="start_time" value="18:00"></div>
                  <div class="field"><label>Мин. цена (₽, пусто = бесплатно)</label><input type="number" name="min_price" min="0" placeholder="500"></div>
                  <div class="field"><label>Ссылка на билеты</label><input type="url" name="ticket_url" placeholder="https://..."></div>
                  <div class="field"><label>URL обложки (или /media/...)</label><input type="text" name="cover_url" placeholder="https://..."></div>
                  <div class="field"><label>Загрузить обложку</label><input type="file" name="cover_file" accept="image/*"></div>
                  <div class="field full"><label>Описание *</label><textarea name="description" required></textarea></div>
                </div>
                <div style="margin-top:16px;display:flex;gap:8px">
                  <button class="btn btn-primary" type="submit">Опубликовать в афише</button>
                  <button class="btn btn-secondary" type="button" onclick="toggleComposer('add-event-box')">Отмена</button>
                </div>
              </form>
            </div>
            <div class="status-bar">
              <div class="status-pill"><span class="status-dot"></span><span>{esc(status_text)}</span></div>
              <form class="search-form" method="get" action="/admin">
                <input type="hidden" name="tab" value="events">
                <input type="hidden" name="cat" value="{esc(cat)}">
                <div class="search-box">
                  {ICONS["search"]}
                  <input type="text" name="q" value="{esc(q)}" placeholder="Поиск по названию или площадке...">
                </div>
                <button class="btn btn-secondary" type="submit">Найти</button>
              </form>
            </div>
            <div class="cat-pills">{cat_pills_html}</div>
            <div class="panel">{table_body}</div>
            """

        elif active_tab == "news":
            query = db.query(NewsDB)
            if cat in ("official", "city"):
                query = query.filter(NewsDB.category == cat)
            if q.strip():
                like = f"%{q.strip()}%"
                query = query.filter(NewsDB.title.ilike(like) | NewsDB.content.ilike(like))
            news_items = query.order_by(NewsDB.updated_at.desc()).limit(100).all()

            rows = []
            for n in news_items:
                proxied_cover = proxy_url(n.cover_url) if n.cover_url else ""
                thumb = (
                    f'<img class="thumb" src="{esc(proxied_cover)}" alt="">'
                    if proxied_cover and safe_media_url(n.cover_url)
                    else '<div class="thumb"></div>'
                )
                is_official = n.category == "official"
                cat_label = "Официальная" if is_official else "Городская"
                cat_badge = (
                    '<span class="badge badge-navy">Официальная</span>'
                    if is_official
                    else '<span class="badge badge-accent">Городская</span>'
                )
                snippet = (n.content or "")[:105]
                if len(n.content or "") > 105:
                    snippet += "…"
                pv_json = json.dumps(
                    {
                        "cover": proxied_cover if safe_media_url(n.cover_url) else "",
                        "badges": [cat_label],
                        "title": n.title,
                        "meta": n.published_at_label,
                        "price": "",
                        "ctaUrl": safe_http_url(n.external_url) or "",
                        "ctaLabel": "Открыть источник",
                        "desc": (n.content or "")[:700],
                        "editUrl": f"/admin/news/{n.id}/edit",
                    },
                    ensure_ascii=False,
                )
                rows.append(
                    f"<tr class='preview-row' data-preview='{esc(pv_json)}'>"
                    f"<td style='width:76px'>{thumb}</td>"
                    f"<td><div class='item-title'>{esc(n.title)}</div>"
                    f"<div class='item-meta'>{esc(snippet)}</div></td>"
                    f"<td>{cat_badge}<div class='item-meta'>{esc(n.published_at_label)}</div></td>"
                    f"<td><div class='actions'>"
                    f"<a class='btn btn-icon' title='Редактировать' href='/admin/news/{esc(n.id)}/edit'>{ICONS['edit']}</a>"
                    f"<form method='post' action='/admin/news/{esc(n.id)}/delete' style='margin:0' onsubmit=\"return confirm('Удалить новость?')\">"
                    f"{csrf_field}"
                    f"<button class='btn btn-icon btn-icon-danger' title='Удалить' type='submit'>{ICONS['trash']}</button></form>"
                    f"</div></td>"
                    f"</tr>"
                )
            table_body = (
                f"<div class='table-wrap'><table><thead><tr>"
                f"<th>Фото</th><th>Заголовок и лид</th><th>Раздел и дата</th><th style='text-align:right'>Действия</th>"
                f"</tr></thead><tbody>{''.join(rows)}</tbody></table></div>"
                if rows
                else "<div class='empty'>Новости по этому фильтру не найдены</div>"
            )
            q_param = f"&q={quote(q)}" if q.strip() else ""
            section_html = f"""
            <div class="page-head">
              <div>
                <h1>Новости города</h1>
                <p class="page-sub">Показано {len(news_items)} из {counts["news"]}</p>
              </div>
              <button class="btn btn-primary" type="button" onclick="toggleComposer('add-news-box')">
                {ICONS["plus"]}<span>Добавить новость</span>
              </button>
            </div>
            {toast_html}
            <div id="add-news-box" class="composer hidden">
              <div class="composer-head">
                <h2>Новая публикация</h2>
                <button class="btn btn-icon" type="button" onclick="toggleComposer('add-news-box')">{ICONS["x"]}</button>
              </div>
              <form method="post" action="/admin/news" enctype="multipart/form-data">
                {csrf_field}
                <div class="form-grid">
                  <div class="field full"><label>Заголовок *</label><input type="text" name="title" required></div>
                  <div class="field">
                    <label>Категория</label>
                    <select name="category">
                      <option value="city">Городская</option>
                      <option value="official">Официальная</option>
                    </select>
                  </div>
                  <div class="field"><label>Дата и время</label><input type="text" name="published_at_label" placeholder="16 декабря, 15:00"></div>
                  <div class="field"><label>Ссылка на источник</label><input type="url" name="external_url" placeholder="https://..."></div>
                  <div class="field"><label>URL обложки (или /media/...)</label><input type="text" name="cover_url" placeholder="https://..."></div>
                  <div class="field"><label>Загрузить фото</label><input type="file" name="cover_file" accept="image/*"></div>
                  <div class="field"><label>URL видео (опционально)</label><input type="text" name="video_url" placeholder="https://..."></div>
                  <div class="field full"><label>Текст новости</label><textarea name="content" rows="5"></textarea></div>
                </div>
                <div style="margin-top:16px;display:flex;gap:8px">
                  <button class="btn btn-primary" type="submit">Опубликовать новость</button>
                  <button class="btn btn-secondary" type="button" onclick="toggleComposer('add-news-box')">Отмена</button>
                </div>
              </form>
            </div>
            <div class="toolbar">
              <div class="segmented">
                <a class="seg-link {"active" if cat == "all" else ""}" href="/admin?tab=news&cat=all{q_param}">Все</a>
                <a class="seg-link {"active" if cat == "city" else ""}" href="/admin?tab=news&cat=city{q_param}">Городские</a>
                <a class="seg-link {"active" if cat == "official" else ""}" href="/admin?tab=news&cat=official{q_param}">Официальные</a>
              </div>
              <form class="search-form" method="get" action="/admin">
                <input type="hidden" name="tab" value="news">
                <input type="hidden" name="cat" value="{esc(cat)}">
                <div class="search-box">
                  {ICONS["search"]}
                  <input type="text" name="q" value="{esc(q)}" placeholder="Поиск по заголовку...">
                </div>
                <button class="btn btn-secondary" type="submit">Найти</button>
              </form>
            </div>
            <div class="panel">{table_body}</div>
            """

        elif active_tab == "stories":
            stories = db.query(StoryDB).all()
            auto_news = (
                db.query(NewsDB)
                .filter(NewsDB.cover_url.isnot(None))
                .order_by(NewsDB.updated_at.desc())
                .limit(6)
                .all()
            )
            rows = []
            for s in stories:
                thumb = (
                    f'<img class="thumb" src="{esc(proxy_url(s.preview_url))}" alt="">'
                    if s.preview_url and safe_media_url(s.preview_url)
                    else '<div class="thumb"></div>'
                )
                kind = '<span class="badge badge-navy">Видео</span>' if s.is_video else '<span class="badge badge-accent">Фото</span>'
                rows.append(
                    f"<tr>"
                    f"<td style='width:76px'>{thumb}</td>"
                    f"<td><div class='item-title'>{esc(s.title)}</div>"
                    f"<div class='item-meta'>{esc((s.description or '')[:100])}</div></td>"
                    f"<td>{kind}</td>"
                    f"<td><div class='actions'>"
                    f"<a class='btn btn-icon' title='Редактировать' href='/admin/stories/{esc(s.id)}/edit'>{ICONS['edit']}</a>"
                    f"<form method='post' action='/admin/stories/{esc(s.id)}/delete' style='margin:0' onsubmit=\"return confirm('Удалить сторис?')\">"
                    f"{csrf_field}"
                    f"<button class='btn btn-icon btn-icon-danger' title='Удалить' type='submit'>{ICONS['trash']}</button></form>"
                    f"</div></td>"
                    f"</tr>"
                )
            table_body = (
                f"<div class='table-wrap'><table><thead><tr>"
                f"<th>Превью</th><th>Заголовок</th><th>Формат</th><th style='text-align:right'>Действия</th>"
                f"</tr></thead><tbody>{''.join(rows)}</tbody></table></div>"
                if rows
                else "<div class='empty'>Ручных сторисов нет — добавьте свой кнопкой выше</div>"
            )
            auto_rows = []
            for n in auto_news:
                thumb = (
                    f'<img class="thumb" src="{esc(proxy_url(n.cover_url))}" alt="">'
                    if n.cover_url and safe_media_url(n.cover_url)
                    else '<div class="thumb"></div>'
                )
                kind = '<span class="badge badge-navy">Видео</span>' if n.video_url else '<span class="badge badge-accent">Фото</span>'
                auto_rows.append(
                    f"<tr>"
                    f"<td style='width:76px'>{thumb}</td>"
                    f"<td><div class='item-title'>{esc(n.title)}</div>"
                    f"<div class='item-meta'>{esc(n.published_at_label)}</div></td>"
                    f"<td>{kind}</td>"
                    f"<td><div class='actions'>"
                    f"<a class='btn btn-icon' href='/admin/news/{esc(n.id)}/edit'>{ICONS['edit']}<span>Редактировать новость</span></a>"
                    f"</div></td>"
                    f"</tr>"
                )
            auto_table = (
                f"<div class='table-wrap'><table><thead><tr>"
                f"<th>Превью</th><th>Новость</th><th>Формат</th><th style='text-align:right'>Источник</th>"
                f"</tr></thead><tbody>{''.join(auto_rows)}</tbody></table></div>"
                if auto_rows
                else "<div class='empty'>Автоматических сторисов пока нет</div>"
            )
            section_html = f"""
            <div class="page-head">
              <div>
                <h1>Сторисы</h1>
                <p class="page-sub">Ручные подборки и автоматические сторисы из последних новостей</p>
              </div>
              <button class="btn btn-primary" type="button" onclick="toggleComposer('add-story-box')">
                {ICONS["plus"]}<span>Добавить сторис</span>
              </button>
            </div>
            {toast_html}
            <div id="add-story-box" class="composer hidden">
              <div class="composer-head">
                <h2>Новый сторис</h2>
                <button class="btn btn-icon" type="button" onclick="toggleComposer('add-story-box')">{ICONS["x"]}</button>
              </div>
              <form method="post" action="/admin/stories" enctype="multipart/form-data">
                {csrf_field}
                <div class="form-grid">
                  <div class="field"><label>Заголовок *</label><input type="text" name="title" required></div>
                  <div class="field"><label>URL превью (или /media/...)</label><input type="text" name="preview_url" placeholder="https://..."></div>
                  <div class="field"><label>Загрузить превью</label><input type="file" name="preview_file" accept="image/*"></div>
                  <div class="field"><label>URL медиа (или /media/...)</label><input type="text" name="media_url" placeholder="https://..."></div>
                  <div class="field"><label>Загрузить медиа</label><input type="file" name="media_file" accept="image/*,video/*"></div>
                  <label class="check-row"><input type="checkbox" name="is_video" value="1"> Это видео-сторис</label>
                  <div class="field full"><label>Описание</label><textarea name="description"></textarea></div>
                </div>
                <div style="margin-top:16px;display:flex;gap:8px">
                  <button class="btn btn-primary" type="submit">Сохранить сторис</button>
                  <button class="btn btn-secondary" type="button" onclick="toggleComposer('add-story-box')">Отмена</button>
                </div>
              </form>
            </div>
            <div class="panel">
              <div class="panel-head"><h2>Ручные сторисы ({len(stories)})</h2></div>
              {table_body}
            </div>
            <div class="panel">
              <div class="panel-head">
                <h2>Автоматические сторисы из новостей ({len(auto_news)})</h2>
                <span class="item-meta" style="margin:0">Отображаются в ленте приложения</span>
              </div>
              {auto_table}
            </div>
            """

        elif active_tab == "banners":
            banners = db.query(BannerDB).all()
            rows = []
            for b in banners:
                thumb = (
                    f'<img class="thumb" src="{esc(proxy_url(b.image_url))}" alt="">'
                    if b.image_url and safe_media_url(b.image_url)
                    else '<div class="thumb"></div>'
                )
                safe_target = safe_http_url(b.target_url)
                link_html = (
                    f"<a class='btn btn-icon' href='{esc(safe_target)}' target='_blank' rel='noopener noreferrer'>{ICONS['external']}<span>Открыть</span></a>"
                    if safe_target
                    else "<span class='item-meta'>—</span>"
                )
                rows.append(
                    f"<tr>"
                    f"<td style='width:76px'>{thumb}</td>"
                    f"<td><div class='item-title'>{esc(b.title)}</div>"
                    f"<div class='item-meta'>{esc(b.subtitle)}</div></td>"
                    f"<td>{link_html}</td>"
                    f"<td><div class='actions'>"
                    f"<form method='post' action='/admin/banners/{esc(b.id)}/delete' style='margin:0' onsubmit=\"return confirm('Удалить баннер?')\">"
                    f"{csrf_field}"
                    f"<button class='btn btn-icon btn-icon-danger' title='Удалить' type='submit'>{ICONS['trash']}</button></form>"
                    f"</div></td>"
                    f"</tr>"
                )
            table_body = (
                f"<div class='table-wrap'><table><thead><tr>"
                f"<th>Изображение</th><th>Заголовок и подзаголовок</th><th>Ссылка</th><th style='text-align:right'>Действия</th>"
                f"</tr></thead><tbody>{''.join(rows)}</tbody></table></div>"
                if rows
                else "<div class='empty'>Ручных баннеров пока нет — на главной отображаются автобаннеры из афиши</div>"
            )
            section_html = f"""
            <div class="page-head">
              <div>
                <h1>Баннеры на главной</h1>
                <p class="page-sub">Активных ручных баннеров: {len(banners)}</p>
              </div>
              <button class="btn btn-primary" type="button" onclick="toggleComposer('add-banner-box')">
                {ICONS["plus"]}<span>Добавить баннер</span>
              </button>
            </div>
            {toast_html}
            <div id="add-banner-box" class="composer hidden">
              <div class="composer-head">
                <h2>Новый баннер</h2>
                <button class="btn btn-icon" type="button" onclick="toggleComposer('add-banner-box')">{ICONS["x"]}</button>
              </div>
              <form method="post" action="/admin/banners" enctype="multipart/form-data">
                {csrf_field}
                <div class="form-grid">
                  <div class="field"><label>Заголовок *</label><input type="text" name="title" required></div>
                  <div class="field"><label>Подзаголовок *</label><input type="text" name="subtitle" required></div>
                  <div class="field"><label>URL картинки (или /media/...)</label><input type="text" name="image_url" placeholder="https://..."></div>
                  <div class="field"><label>Загрузить картинку</label><input type="file" name="image_file" accept="image/*"></div>
                  <div class="field"><label>Ссылка при клике</label><input type="url" name="target_url" placeholder="https://..."></div>
                </div>
                <div style="margin-top:16px;display:flex;gap:8px">
                  <button class="btn btn-primary" type="submit">Опубликовать баннер</button>
                  <button class="btn btn-secondary" type="button" onclick="toggleComposer('add-banner-box')">Отмена</button>
                </div>
              </form>
            </div>
            <div class="panel">{table_body}</div>
            """

        else:  # proposals
            proposals = db.query(ProposalDB).order_by(ProposalDB.created_at.desc()).limit(60).all()
            cards = []
            for p in proposals:
                data = p.payload if isinstance(p.payload, dict) else {}
                title_p = data.get("title") or "Без названия"
                organizer = data.get("organizer") or "—"
                contact = data.get("contact_name") or data.get("contactName") or data.get("fio") or "—"
                phone = data.get("phone") or data.get("contact_phone") or data.get("contactPhone") or "—"
                category_p = data.get("category") or "—"
                address_p = data.get("address") or data.get("venue_address") or data.get("venueAddress") or "—"
                desc_p = data.get("description") or ""
                is_free_p = _to_bool(data.get("is_free", data.get("isFree", True)))
                raw_price_p = data.get("price", data.get("min_price", data.get("minPrice")))
                price_p = "Бесплатно" if is_free_p else (f"{raw_price_p} ₽" if raw_price_p else "Платно")
                date_p = data.get("date") or ""
                time_p = data.get("startTime") or data.get("start_time") or ""
                if not date_p and isinstance(data.get("sessions"), list) and data["sessions"]:
                    first_s = data["sessions"][0]
                    if isinstance(first_s, dict):
                        date_p = first_s.get("date") or ""
                        time_p = first_s.get("startTime") or first_s.get("start_time") or ""
                when_str = f"{date_p} {time_p}".strip() or "—"
                created_str = p.created_at.strftime("%d.%m.%Y, %H:%M") if p.created_at else ""
                files_links = "".join(
                    f'<a class="btn btn-secondary btn-sm" href="/admin/proposals/file/{quote(os.path.basename(f))}" target="_blank" rel="noopener noreferrer">'
                    f'{ICONS["external"]}<span>{esc(os.path.basename(f))}</span></a> '
                    for f in (p.file_urls or [])
                )
                cards.append(
                    f"<article class='proposal-card'>"
                    f"<div class='proposal-top'>"
                    f"<span class='badge badge-accent'>{esc(category_p)}</span>"
                    f"<span class='item-meta' style='margin:0'>{esc(created_str)}</span></div>"
                    f"<h3>{esc(title_p)}</h3>"
                    f"<div class='meta-grid'>"
                    f"<div><span class='meta-k'>Организатор</span><span class='meta-v'>{esc(organizer)}</span></div>"
                    f"<div><span class='meta-k'>Дата и время</span><span class='meta-v'>{esc(when_str)}</span></div>"
                    f"<div><span class='meta-k'>Стоимость</span><span class='meta-v'>{esc(price_p)}</span></div>"
                    f"<div><span class='meta-k'>Адрес</span><span class='meta-v'>{esc(address_p)}</span></div>"
                    f"<div style='grid-column:1/-1'><span class='meta-k'>Контактное лицо</span>"
                    f"<span class='meta-v'>{esc(contact)} · {esc(phone)}</span></div>"
                    f"</div>"
                    f"<p class='proposal-desc'>{esc(desc_p[:280])}</p>"
                    f"{f'<div style=\"display:flex;gap:6px;flex-wrap:wrap\">{files_links}</div>' if files_links else ''}"
                    f"<div class='proposal-foot'>"
                    f"<form method='post' action='/admin/proposals/{esc(p.id)}/approve' style='margin:0'>"
                    f"{csrf_field}"
                    f"<button class='btn btn-success btn-sm' type='submit'>{ICONS['check']}<span>Одобрить в афишу</span></button></form>"
                    f"<form method='post' action='/admin/proposals/{esc(p.id)}/reject' style='margin:0'>"
                    f"{csrf_field}"
                    f"<button class='btn btn-danger-ghost btn-sm' type='submit'>{ICONS['x']}<span>Отклонить</span></button></form>"
                    f"</div>"
                    f"</article>"
                )
            body_p = (
                f"<div class='proposal-grid'>{''.join(cards)}</div>"
                if cards
                else "<div class='panel'><div class='empty'>Новых заявок на модерацию нет</div></div>"
            )
            section_html = f"""
            <div class="page-head">
              <div>
                <h1>Заявки на модерацию</h1>
                <p class="page-sub">Ожидают решения: {len(proposals)}</p>
              </div>
            </div>
            {toast_html}
            {body_p}
            """

        titles = {
            "events": "Афиша",
            "news": "Новости",
            "stories": "Сторисы",
            "banners": "Баннеры",
            "proposals": "Заявки",
        }
        return render_shell(titles[active_tab], section_html, active_tab, counts, csrf)

    @router.get("/admin/news/{item_id}/edit", response_class=HTMLResponse)
    def edit_news_page(item_id: str, request: Request, db: Session = Depends(get_db)):
        if not is_admin_session(request):
            return RedirectResponse("/admin/login", status_code=303)
        item = db.query(NewsDB).filter(NewsDB.id == item_id).first()
        if not item:
            raise HTTPException(status_code=404, detail="Новость не найдена")

        csrf = generate_csrf_token(request)
        cover_preview = (
            f'<div style="margin-bottom:16px"><img src="{esc(proxy_url(item.cover_url))}" '
            f'style="max-height:180px;border-radius:10px;border:1px solid var(--border)" alt=""></div>'
            if item.cover_url and safe_media_url(item.cover_url)
            else ""
        )
        body = f"""
        <div style="margin-bottom:16px">
          <a class="btn btn-secondary btn-sm" href="/admin?tab=news">{ICONS["back"]}<span>Назад к новостям</span></a>
        </div>
        <div class="page-head">
          <div>
            <h1>Редактирование новости</h1>
            <p class="page-sub">ID: {esc(item.id)}</p>
          </div>
        </div>
        <div class="composer">
          {cover_preview}
          <form method="post" action="/admin/news/{esc(item.id)}/edit" enctype="multipart/form-data">
            {_csrf_input(request)}
            <div class="form-grid">
              <div class="field full">
                <label>Заголовок *</label>
                <input type="text" name="title" value="{esc(item.title)}" required>
              </div>
              <div class="field">
                <label>Категория</label>
                <select name="category">
                  <option value="city" {"selected" if item.category != "official" else ""}>Городская</option>
                  <option value="official" {"selected" if item.category == "official" else ""}>Официальная</option>
                </select>
              </div>
              <div class="field">
                <label>Дата и время публикации</label>
                <input type="text" name="published_at_label" value="{esc(item.published_at_label)}" required>
              </div>
              <div class="field full">
                <label>Ссылка на источник</label>
                <input type="url" name="external_url" value="{esc(item.external_url)}">
              </div>
              <div class="field">
                <label>URL обложки (или /media/...)</label>
                <input type="text" name="cover_url" value="{esc(item.cover_url or '')}">
              </div>
              <div class="field">
                <label>Загрузить новую обложку</label>
                <input type="file" name="cover_file" accept="image/*">
              </div>
              <div class="field full">
                <label>URL видео (опционально)</label>
                <input type="text" name="video_url" value="{esc(item.video_url or '')}">
              </div>
              <div class="field full">
                <label>Текст новости</label>
                <textarea name="content" rows="10">{esc(item.content or '')}</textarea>
              </div>
            </div>
            <div style="margin-top:18px;display:flex;gap:8px">
              <button class="btn btn-primary" type="submit">Сохранить изменения</button>
              <a class="btn btn-secondary" href="/admin?tab=news">Отмена</a>
            </div>
          </form>
        </div>
        """
        return render_shell("Редактирование новости", body, "news", _get_counts(db), csrf)

    @router.post("/admin/news/{item_id}/edit")
    async def update_news(
        item_id: str,
        request: Request,
        csrf_token: str = Form(""),
        title: str = Form(...),
        category: str = Form("city"),
        published_at_label: str = Form(""),
        external_url: str = Form(""),
        cover_url: str = Form(""),
        video_url: str = Form(""),
        content: str = Form(""),
        cover_file: Optional[UploadFile] = File(None),
        db: Session = Depends(get_db),
    ):
        if not is_admin_session(request):
            return RedirectResponse("/admin/login", status_code=303)
        require_csrf(request, csrf_token)
        item = db.query(NewsDB).filter(NewsDB.id == item_id).first()
        if not item:
            raise HTTPException(status_code=404, detail="Новость не найдена")

        ext_url_clean = _validate_optional_http_url(external_url, "Ссылка на источник")
        cov_url_clean = _validate_optional_media_url(cover_url, "URL обложки")
        vid_url_clean = _validate_optional_media_url(video_url, "URL видео")
        uploaded_cover = await _save_upload(db, cover_file)

        item.title = title.strip()
        item.category = category if category in ("city", "official") else "city"
        item.published_at_label = published_at_label.strip() or item.published_at_label
        item.external_url = ext_url_clean or item.external_url
        item.cover_url = uploaded_cover or cov_url_clean
        item.video_url = vid_url_clean
        item.content = content.strip()
        item.updated_at = utcnow()
        db.commit()
        return RedirectResponse(f"/admin?tab=news&msg={quote('Новость сохранена')}", status_code=303)

    @router.post("/admin/news")
    async def add_news(
        request: Request,
        csrf_token: str = Form(""),
        title: str = Form(...),
        category: str = Form("city"),
        published_at_label: str = Form(""),
        external_url: str = Form(""),
        cover_url: str = Form(""),
        video_url: str = Form(""),
        content: str = Form(""),
        cover_file: Optional[UploadFile] = File(None),
        db: Session = Depends(get_db),
    ):
        if not is_admin_session(request):
            return RedirectResponse("/admin/login", status_code=303)
        require_csrf(request, csrf_token)
        ext_url_clean = _validate_optional_http_url(external_url, "Ссылка на источник")
        cov_url_clean = _validate_optional_media_url(cover_url, "URL обложки")
        vid_url_clean = _validate_optional_media_url(video_url, "URL видео")
        uploaded_cover = await _save_upload(db, cover_file)
        label = published_at_label.strip() or noyabrsk_now().strftime("%d.%m.%Y, %H:%M")
        db.add(
            NewsDB(
                title=title.strip(),
                category=category if category in ("city", "official") else "city",
                published_at_label=label,
                external_url=ext_url_clean or "https://noyabrsk.ya-gorod.ru",
                cover_url=uploaded_cover or cov_url_clean,
                video_url=vid_url_clean,
                content=content.strip() or title.strip(),
                updated_at=utcnow(),
            )
        )
        db.commit()
        return RedirectResponse(f"/admin?tab=news&msg={quote('Новость добавлена')}", status_code=303)

    @router.post("/admin/news/{item_id}/delete")
    def delete_news(
        item_id: str,
        request: Request,
        csrf_token: str = Form(""),
        db: Session = Depends(get_db),
    ):
        if not is_admin_session(request):
            return RedirectResponse("/admin/login", status_code=303)
        require_csrf(request, csrf_token)
        db.query(NewsDB).filter(NewsDB.id == item_id).delete()
        db.commit()
        return RedirectResponse(f"/admin?tab=news&msg={quote('Новость удалена')}", status_code=303)

    @router.post("/admin/stories")
    async def add_story(
        request: Request,
        csrf_token: str = Form(""),
        title: str = Form(...),
        preview_url: str = Form(""),
        media_url: str = Form(""),
        is_video: Optional[str] = Form(None),
        description: str = Form(""),
        preview_file: Optional[UploadFile] = File(None),
        media_file: Optional[UploadFile] = File(None),
        db: Session = Depends(get_db),
    ):
        if not is_admin_session(request):
            return RedirectResponse("/admin/login", status_code=303)
        require_csrf(request, csrf_token)
        p_clean = _validate_optional_media_url(preview_url, "URL превью")
        m_clean = _validate_optional_media_url(media_url, "URL медиа")
        p_url = await _save_upload(db, preview_file) or p_clean
        m_url = await _save_upload(db, media_file) or m_clean or p_url
        db.add(
            StoryDB(
                title=title.strip(),
                preview_url=p_url,
                media_url=m_url,
                is_video=bool(is_video),
                description=description.strip() or None,
            )
        )
        db.commit()
        return RedirectResponse(f"/admin?tab=stories&msg={quote('Сторис добавлен')}", status_code=303)

    @router.post("/admin/stories/{item_id}/delete")
    def delete_story(
        item_id: str,
        request: Request,
        csrf_token: str = Form(""),
        db: Session = Depends(get_db),
    ):
        if not is_admin_session(request):
            return RedirectResponse("/admin/login", status_code=303)
        require_csrf(request, csrf_token)
        db.query(StoryDB).filter(StoryDB.id == item_id).delete()
        db.commit()
        return RedirectResponse(f"/admin?tab=stories&msg={quote('Сторис удалён')}", status_code=303)

    @router.post("/admin/banners")
    async def add_banner(
        request: Request,
        csrf_token: str = Form(""),
        title: str = Form(...),
        subtitle: str = Form(...),
        image_url: str = Form(""),
        target_url: str = Form(""),
        image_file: Optional[UploadFile] = File(None),
        db: Session = Depends(get_db),
    ):
        if not is_admin_session(request):
            return RedirectResponse("/admin/login", status_code=303)
        require_csrf(request, csrf_token)
        img_clean = _validate_optional_media_url(image_url, "URL картинки")
        target_clean = _validate_optional_http_url(target_url, "Ссылка при клике")
        img = await _save_upload(db, image_file) or img_clean
        db.add(
            BannerDB(
                title=title.strip(),
                subtitle=subtitle.strip(),
                image_url=img,
                target_url=target_clean,
            )
        )
        db.commit()
        return RedirectResponse(f"/admin?tab=banners&msg={quote('Баннер добавлен')}", status_code=303)

    @router.post("/admin/banners/{item_id}/delete")
    def delete_banner(
        item_id: str,
        request: Request,
        csrf_token: str = Form(""),
        db: Session = Depends(get_db),
    ):
        if not is_admin_session(request):
            return RedirectResponse("/admin/login", status_code=303)
        require_csrf(request, csrf_token)
        db.query(BannerDB).filter(BannerDB.id == item_id).delete()
        db.commit()
        return RedirectResponse(f"/admin?tab=banners&msg={quote('Баннер удалён')}", status_code=303)

    @router.post("/admin/events")
    async def add_event(
        request: Request,
        csrf_token: str = Form(""),
        title: str = Form(...),
        category: str = Form("Концерт"),
        age_rating: str = Form("0+"),
        venue_name: str = Form(...),
        venue_address: str = Form(...),
        event_date: str = Form(""),
        start_time: str = Form("18:00"),
        min_price: str = Form(""),
        ticket_url: str = Form(""),
        cover_url: str = Form(""),
        description: str = Form(...),
        cover_file: Optional[UploadFile] = File(None),
        db: Session = Depends(get_db),
    ):
        if not is_admin_session(request):
            return RedirectResponse("/admin/login", status_code=303)
        require_csrf(request, csrf_token)
        ticket_clean = _validate_optional_http_url(ticket_url, "Ссылка на билеты")
        cov_clean = _validate_optional_media_url(cover_url, "URL обложки")
        cov = await _save_upload(db, cover_file) or cov_clean
        parsed_price = None
        if min_price.strip().isdigit() and int(min_price.strip()) > 0:
            parsed_price = int(min_price.strip())
        date_str = event_date.strip() or noyabrsk_now().strftime("%Y-%m-%d")
        sessions = [{"date": date_str, "start_time": start_time.strip() or "18:00"}]
        db.add(
            EventDB(
                title=title.strip(),
                category=category if category in ALLOWED_CATEGORIES else "Другое",
                age_rating=age_rating if age_rating in ALLOWED_AGE_RATINGS else "0+",
                venue_name=venue_name.strip(),
                venue_address=venue_address.strip(),
                ticket_url=ticket_clean,
                cover_url=cov,
                description=description.strip(),
                is_free=(parsed_price is None),
                min_price=parsed_price,
                schedule_type="single",
                period_start=date_str,
                period_end=date_str,
                sessions=sessions,
                updated_at=utcnow(),
            )
        )
        db.commit()
        return RedirectResponse(f"/admin?tab=events&msg={quote('Мероприятие добавлено')}", status_code=303)

    @router.post("/admin/events/{item_id}/delete")
    def delete_event(
        item_id: str,
        request: Request,
        csrf_token: str = Form(""),
        db: Session = Depends(get_db),
    ):
        if not is_admin_session(request):
            return RedirectResponse("/admin/login", status_code=303)
        require_csrf(request, csrf_token)
        db.query(EventDB).filter(EventDB.id == item_id).delete()
        db.commit()
        return RedirectResponse(f"/admin?tab=events&msg={quote('Мероприятие удалено')}", status_code=303)

    @router.post("/admin/parser/run")
    async def admin_run_parser(
        request: Request,
        csrf_token: str = Form(""),
        db: Session = Depends(get_db),
    ):
        if not is_admin_session(request):
            return RedirectResponse("/admin/login", status_code=303)
        require_csrf(request, csrf_token)
        await run_parse_cycle(db, EventDB, NewsDB)
        return RedirectResponse(f"/admin?msg={quote('Парсер успешно выполнен')}", status_code=303)

    @router.get("/admin/events/{item_id}/edit", response_class=HTMLResponse)
    def edit_event_page(item_id: str, request: Request, db: Session = Depends(get_db)):
        if not is_admin_session(request):
            return RedirectResponse("/admin/login", status_code=303)
        item = db.query(EventDB).filter(EventDB.id == item_id).first()
        if not item:
            raise HTTPException(status_code=404, detail="Мероприятие не найдено")

        csrf = generate_csrf_token(request)
        first_session = item.sessions[0] if isinstance(item.sessions, list) and item.sessions else {}
        ev_date = first_session.get("date", "") if isinstance(first_session, dict) else ""
        ev_start = (
            first_session.get("start_time") or first_session.get("startTime") or ""
            if isinstance(first_session, dict)
            else ""
        )
        ev_end = (
            first_session.get("end_time") or first_session.get("endTime") or ""
            if isinstance(first_session, dict)
            else ""
        )
        cat_options = "".join(
            f'<option value="{esc(c)}" {"selected" if item.category == c else ""}>{esc(c)}</option>'
            for c in EVENT_CATEGORIES
        )
        age_options = "".join(
            f'<option value="{esc(a)}" {"selected" if item.age_rating == a else ""}>{esc(a)}</option>'
            for a in AGE_RATINGS
        )
        cover_preview = (
            f'<div style="margin-bottom:16px"><img src="{esc(proxy_url(item.cover_url))}" '
            f'style="max-height:180px;border-radius:10px;border:1px solid var(--border)" alt=""></div>'
            if item.cover_url and safe_media_url(item.cover_url)
            else ""
        )
        body = f"""
        <div style="margin-bottom:16px">
          <a class="btn btn-secondary btn-sm" href="/admin?tab=events">{ICONS["back"]}<span>Назад к афише</span></a>
        </div>
        <div class="page-head">
          <div>
            <h1>Редактирование мероприятия</h1>
            <p class="page-sub">ID: {esc(item.id)}</p>
          </div>
        </div>
        <div class="composer">
          {cover_preview}
          <form method="post" action="/admin/events/{esc(item.id)}/edit" enctype="multipart/form-data">
            {_csrf_input(request)}
            <div class="form-grid">
              <div class="field full"><label>Название *</label><input type="text" name="title" value="{esc(item.title)}" required></div>
              <div class="field"><label>Категория</label><select name="category">{cat_options}</select></div>
              <div class="field"><label>Возраст</label><select name="age_rating">{age_options}</select></div>
              <div class="field"><label>Площадка *</label><input type="text" name="venue_name" value="{esc(item.venue_name)}" required></div>
              <div class="field"><label>Адрес *</label><input type="text" name="venue_address" value="{esc(item.venue_address)}" required></div>
              <div class="field"><label>Дата проведения</label><input type="date" name="event_date" value="{esc(ev_date)}"></div>
              <div class="field"><label>Время начала</label><input type="time" name="start_time" value="{esc(ev_start)}"></div>
              <div class="field"><label>Время окончания</label><input type="time" name="end_time" value="{esc(ev_end)}"></div>
              <div class="field"><label>Мин. цена (₽, пусто = бесплатно)</label><input type="number" name="min_price" min="0" value="{esc('' if item.is_free or not item.min_price else item.min_price)}"></div>
              <div class="field"><label>Ссылка на билеты</label><input type="url" name="ticket_url" value="{esc(item.ticket_url or '')}"></div>
              <div class="field"><label>Ссылка на карту</label><input type="url" name="map_url" value="{esc(item.map_url or '')}"></div>
              <div class="field"><label>URL обложки (или /media/...)</label><input type="text" name="cover_url" value="{esc(item.cover_url or '')}"></div>
              <div class="field"><label>Загрузить новую обложку</label><input type="file" name="cover_file" accept="image/*"></div>
              <div class="field full"><label>Описание *</label><textarea name="description" rows="8" required>{esc(item.description or '')}</textarea></div>
            </div>
            <div style="margin-top:18px;display:flex;gap:8px">
              <button class="btn btn-primary" type="submit">Сохранить изменения</button>
              <a class="btn btn-secondary" href="/admin?tab=events">Отмена</a>
            </div>
          </form>
        </div>
        """
        return render_shell("Редактирование мероприятия", body, "events", _get_counts(db), csrf)

    @router.post("/admin/events/{item_id}/edit")
    async def update_event(
        item_id: str,
        request: Request,
        csrf_token: str = Form(""),
        title: str = Form(...),
        category: str = Form("Концерт"),
        age_rating: str = Form("0+"),
        venue_name: str = Form(...),
        venue_address: str = Form(...),
        event_date: str = Form(""),
        start_time: str = Form(""),
        end_time: str = Form(""),
        min_price: str = Form(""),
        ticket_url: str = Form(""),
        map_url: str = Form(""),
        cover_url: str = Form(""),
        description: str = Form(...),
        cover_file: Optional[UploadFile] = File(None),
        db: Session = Depends(get_db),
    ):
        if not is_admin_session(request):
            return RedirectResponse("/admin/login", status_code=303)
        require_csrf(request, csrf_token)
        item = db.query(EventDB).filter(EventDB.id == item_id).first()
        if not item:
            raise HTTPException(status_code=404, detail="Мероприятие не найдено")

        ticket_clean = _validate_optional_http_url(ticket_url, "Ссылка на билеты")
        map_clean = _validate_optional_http_url(map_url, "Ссылка на карту")
        cov_clean = _validate_optional_media_url(cover_url, "URL обложки")
        uploaded_cover = await _save_upload(db, cover_file)
        parsed_price = None
        if min_price.strip().isdigit() and int(min_price.strip()) > 0:
            parsed_price = int(min_price.strip())

        st = start_time.strip()
        et = end_time.strip()
        if et and not st:
            raise HTTPException(status_code=400, detail="При указании времени окончания нужно время начала")
        if st and et and et <= st:
            raise HTTPException(status_code=400, detail="Время окончания должно быть позже времени начала")

        item.title = title.strip()
        item.category = category if category in ALLOWED_CATEGORIES else "Другое"
        item.age_rating = age_rating if age_rating in ALLOWED_AGE_RATINGS else "0+"
        item.venue_name = venue_name.strip()
        item.venue_address = venue_address.strip()
        item.ticket_url = ticket_clean
        item.map_url = map_clean
        item.cover_url = uploaded_cover or cov_clean
        item.description = description.strip()
        item.is_free = parsed_price is None
        item.min_price = parsed_price
        if event_date.strip():
            d_str = event_date.strip()
            session_obj = {"date": d_str}
            if st:
                session_obj["start_time"] = st
            if et:
                session_obj["end_time"] = et
            item.schedule_type = "single"
            item.period_start = d_str
            item.period_end = d_str
            item.sessions = [session_obj]
        item.updated_at = utcnow()
        db.commit()
        return RedirectResponse(f"/admin?tab=events&msg={quote('Мероприятие сохранено')}", status_code=303)

    @router.get("/admin/stories/{item_id}/edit", response_class=HTMLResponse)
    def edit_story_page(item_id: str, request: Request, db: Session = Depends(get_db)):
        if not is_admin_session(request):
            return RedirectResponse("/admin/login", status_code=303)
        item = db.query(StoryDB).filter(StoryDB.id == item_id).first()
        if not item:
            raise HTTPException(status_code=404, detail="Сторис не найден")

        csrf = generate_csrf_token(request)
        body = f"""
        <div style="margin-bottom:16px">
          <a class="btn btn-secondary btn-sm" href="/admin?tab=stories">{ICONS["back"]}<span>Назад к сторисам</span></a>
        </div>
        <div class="page-head">
          <div>
            <h1>Редактирование сториса</h1>
            <p class="page-sub">ID: {esc(item.id)}</p>
          </div>
        </div>
        <div class="composer">
          <form method="post" action="/admin/stories/{esc(item.id)}/edit" enctype="multipart/form-data">
            {_csrf_input(request)}
            <div class="form-grid">
              <div class="field full"><label>Заголовок *</label><input type="text" name="title" value="{esc(item.title)}" required></div>
              <div class="field"><label>URL превью (или /media/...)</label><input type="text" name="preview_url" value="{esc(item.preview_url or '')}"></div>
              <div class="field"><label>Загрузить новое превью</label><input type="file" name="preview_file" accept="image/*"></div>
              <div class="field"><label>URL медиа (или /media/...)</label><input type="text" name="media_url" value="{esc(item.media_url or '')}"></div>
              <div class="field"><label>Загрузить новое медиа</label><input type="file" name="media_file" accept="image/*,video/*"></div>
              <label class="check-row"><input type="checkbox" name="is_video" value="1" {"checked" if item.is_video else ""}> Это видео-сторис</label>
              <div class="field full"><label>Описание</label><textarea name="description" rows="5">{esc(item.description or '')}</textarea></div>
            </div>
            <div style="margin-top:18px;display:flex;gap:8px">
              <button class="btn btn-primary" type="submit">Сохранить изменения</button>
              <a class="btn btn-secondary" href="/admin?tab=stories">Отмена</a>
            </div>
          </form>
        </div>
        """
        return render_shell("Редактирование сториса", body, "stories", _get_counts(db), csrf)

    @router.post("/admin/stories/{item_id}/edit")
    async def update_story(
        item_id: str,
        request: Request,
        csrf_token: str = Form(""),
        title: str = Form(...),
        preview_url: str = Form(""),
        media_url: str = Form(""),
        is_video: Optional[str] = Form(None),
        description: str = Form(""),
        preview_file: Optional[UploadFile] = File(None),
        media_file: Optional[UploadFile] = File(None),
        db: Session = Depends(get_db),
    ):
        if not is_admin_session(request):
            return RedirectResponse("/admin/login", status_code=303)
        require_csrf(request, csrf_token)
        item = db.query(StoryDB).filter(StoryDB.id == item_id).first()
        if not item:
            raise HTTPException(status_code=404, detail="Сторис не найден")

        p_clean = _validate_optional_media_url(preview_url, "URL превью")
        m_clean = _validate_optional_media_url(media_url, "URL медиа")
        p_url = await _save_upload(db, preview_file) or p_clean
        m_url = await _save_upload(db, media_file) or m_clean or p_url
        item.title = title.strip()
        item.preview_url = p_url
        item.media_url = m_url
        item.is_video = bool(is_video)
        item.description = description.strip() or None
        db.commit()
        return RedirectResponse(f"/admin?tab=stories&msg={quote('Сторис сохранён')}", status_code=303)

    @router.post("/admin/proposals/{item_id}/approve")
    def approve_proposal(
        item_id: str,
        request: Request,
        csrf_token: str = Form(""),
        db: Session = Depends(get_db),
    ):
        if not is_admin_session(request):
            return RedirectResponse("/admin/login", status_code=303)
        require_csrf(request, csrf_token)
        proposal = db.query(ProposalDB).filter(ProposalDB.id == item_id).first()
        if not proposal:
            raise HTTPException(status_code=404, detail="Заявка не найдена")

        data = proposal.payload if isinstance(proposal.payload, dict) else {}
        title_p = str(data.get("title") or "Мероприятие").strip()
        category_p = str(data.get("category") or "Другое").strip()
        age_p = str(data.get("age_rating") or data.get("ageRating") or "0+").strip()
        venue_name_p = str(data.get("organizer") or "Ноябрьск").strip()
        venue_addr_p = str(data.get("address") or data.get("venue_address") or data.get("venueAddress") or "Ноябрьск").strip()
        desc_p = str(data.get("description") or title_p).strip()
        map_url_p = safe_http_url(str(data.get("venue_url") or data.get("venueUrl") or data.get("map_url") or data.get("mapUrl") or ""))
        ticket_url_p = safe_http_url(str(data.get("ticket_url") or data.get("ticketUrl") or ""))
        is_free_p = _to_bool(data.get("is_free", data.get("isFree", True)))
        raw_price = data.get("price", data.get("min_price", data.get("minPrice")))
        parsed_price = None
        if not is_free_p and not isinstance(raw_price, bool):
            try:
                val = int(raw_price)
                if val > 0:
                    parsed_price = val
            except (TypeError, ValueError):
                parsed_price = None

        stype = str(data.get("schedule_type") or data.get("scheduleType") or "single").strip()
        period_start_p = str(data.get("period_start") or data.get("periodStart") or "").strip() or None
        period_end_p = str(data.get("period_end") or data.get("periodEnd") or "").strip() or None
        if stype not in ("single", "multiple", "period"):
            stype = "single"

        sessions = []
        raw_sessions = data.get("sessions")
        if isinstance(raw_sessions, list) and raw_sessions:
            for s in raw_sessions:
                if isinstance(s, dict) and s.get("date"):
                    item_s = {"date": str(s["date"]).strip()}
                    st = s.get("start_time") or s.get("startTime")
                    et = s.get("end_time") or s.get("endTime")
                    if st:
                        item_s["start_time"] = str(st).strip()
                    if et:
                        item_s["end_time"] = str(et).strip()
                    sessions.append(item_s)
        if not sessions and stype != "period":
            date_str = str(data.get("date") or noyabrsk_now().strftime("%Y-%m-%d")).strip()
            item_s = {"date": date_str}
            st = data.get("start_time") or data.get("startTime")
            et = data.get("end_time") or data.get("endTime")
            if st:
                item_s["start_time"] = str(st).strip()
            if et:
                item_s["end_time"] = str(et).strip()
            sessions.append(item_s)

        if stype == "single" and sessions:
            period_start_p = period_start_p or sessions[0]["date"]
            period_end_p = period_end_p or sessions[0]["date"]

        cover_url = None
        proposal_files = list(proposal.file_urls or [])
        real_private_dir = os.path.realpath(private_dir)
        for f_rel in proposal_files:
            fname = os.path.basename(f_rel)
            ext = os.path.splitext(fname)[1].lower()
            if ext in (".jpg", ".jpeg", ".png"):
                full_path = os.path.realpath(os.path.join(real_private_dir, fname))
                if full_path.startswith(real_private_dir + os.sep) and os.path.isfile(full_path):
                    with open(full_path, "rb") as fp:
                        file_bytes = fp.read()
                    file_id = f"{uuid.uuid4().hex}{ext}"
                    ctype = "image/png" if ext == ".png" else "image/jpeg"
                    db.add(MediaFileDB(id=file_id, filename=fname, content_type=ctype, data=file_bytes))
                    cover_url = f"/media/{file_id}"
                    break

        db.add(
            EventDB(
                title=title_p,
                category=category_p if category_p in ALLOWED_CATEGORIES else "Другое",
                age_rating=age_p if age_p in ALLOWED_AGE_RATINGS else "0+",
                venue_name=venue_name_p,
                venue_address=venue_addr_p,
                map_url=map_url_p,
                ticket_url=ticket_url_p,
                description=desc_p,
                cover_url=cover_url,
                is_free=(parsed_price is None),
                min_price=parsed_price,
                schedule_type=stype,
                period_start=period_start_p,
                period_end=period_end_p,
                sessions=sessions,
                updated_at=utcnow(),
            )
        )
        db.delete(proposal)
        db.commit()

        for f_rel in proposal_files:
            full_path = os.path.join(private_dir, os.path.basename(f_rel))
            if os.path.isfile(full_path):
                try:
                    os.remove(full_path)
                except OSError:
                    pass

        return RedirectResponse(f"/admin?tab=proposals&msg={quote('Заявка одобрена и опубликована в афише')}", status_code=303)

    @router.post("/admin/proposals/{item_id}/reject")
    def reject_proposal(
        item_id: str,
        request: Request,
        csrf_token: str = Form(""),
        db: Session = Depends(get_db),
    ):
        if not is_admin_session(request):
            return RedirectResponse("/admin/login", status_code=303)
        require_csrf(request, csrf_token)
        proposal = db.query(ProposalDB).filter(ProposalDB.id == item_id).first()
        if proposal:
            proposal_files = list(proposal.file_urls or [])
            db.delete(proposal)
            db.commit()
            for f_rel in proposal_files:
                full_path = os.path.join(private_dir, os.path.basename(f_rel))
                if os.path.isfile(full_path):
                    try:
                        os.remove(full_path)
                    except OSError:
                        pass
        return RedirectResponse(f"/admin?tab=proposals&msg={quote('Заявка отклонена')}", status_code=303)

    @router.get("/admin/proposals/file/{filename}")
    def get_proposal_file(filename: str, request: Request):
        if not is_admin_session(request):
            raise HTTPException(status_code=403, detail="Требуется авторизация")
        safe_name = os.path.basename(filename)
        real_private_dir = os.path.realpath(private_dir)
        path = os.path.realpath(os.path.join(real_private_dir, safe_name))
        if not path.startswith(real_private_dir + os.sep) or not os.path.isfile(path):
            raise HTTPException(status_code=404, detail="Файл не найден")
        return FileResponse(
            path,
            filename=safe_name,
            headers={"X-Content-Type-Options": "nosniff"},
        )

    return router
