import hashlib
import hmac
import html
import os
import secrets
import uuid
from datetime import datetime
from typing import Optional
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session

from media import proxy_url

ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "yagorod2026")
ADMIN_SECRET = os.getenv("ADMIN_SECRET", secrets.token_hex(32))
COOKIE_NAME = "yg_admin_session"

EVENT_CATEGORIES = (
    "Концерт", "Спектакль", "Кинопоказ", "Выставка", "Экскурсия",
    "Мастер-класс", "Обучение", "Фестиваль", "Ярмарка", "Спорт", "Другое",
)
AGE_RATINGS = ("0+", "6+", "12+", "16+", "18+")
VALID_TABS = ("events", "news", "stories", "banners", "proposals")


def _sign(value: str) -> str:
    sig = hmac.new(ADMIN_SECRET.encode(), value.encode(), hashlib.sha256).hexdigest()
    return f"{value}.{sig}"


def _verify(token: Optional[str]) -> bool:
    if not token or "." not in token:
        return False
    value, sig = token.rsplit(".", 1)
    expected = hmac.new(ADMIN_SECRET.encode(), value.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(sig, expected) and value == ADMIN_USERNAME


def _is_authed(request: Request) -> bool:
    return _verify(request.cookies.get(COOKIE_NAME))


def _esc(val: object) -> str:
    return html.escape(str(val or ""), quote=True)


def _base_styles() -> str:
    return """
    :root {
      --bg-top: #426fad;
      --bg-mid1: #273f69;
      --bg-dark: #162240;
      --bg-mid2: #1d2c50;
      --bg-bottom: #39518c;
      --ice: #d8e7f6;
      --ice-soft: #e6f0fa;
      --card-white: #ffffff;
      --badge-dark: #383850;
      --ticket-blue: #84b2d2;
      --age-bg: #ced0df;
      --cyan: #18f0ff;
      --blue: #007ee6;
      --text: #0f172a;
      --muted: #51607a;
      --border: rgba(22, 34, 64, 0.12);
      --glass-border: rgba(255, 255, 255, 0.22);
      --danger: #dc2626;
      --success: #047857;
    }
    * { box-sizing: border-box; }
    html, body { min-height: 100%; }
    body {
      margin: 0;
      font-family: "Open Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: linear-gradient(180deg, var(--bg-top) 0%, var(--bg-mid1) 12%, var(--bg-dark) 38%, var(--bg-mid2) 62%, var(--bg-bottom) 100%);
      background-attachment: fixed;
      color: var(--text);
      line-height: 1.45;
      position: relative;
      overflow-x: hidden;
    }
    body::before {
      content: "";
      position: fixed;
      top: -120px;
      left: 50%;
      transform: translateX(-50%);
      width: 1100px;
      height: 440px;
      pointer-events: none;
      z-index: 0;
      background:
        radial-gradient(ellipse 46% 52% at 28% 36%, rgba(24, 240, 255, 0.24) 0%, rgba(24, 240, 255, 0) 72%),
        radial-gradient(ellipse 48% 58% at 62% 28%, rgba(56, 232, 198, 0.20) 0%, rgba(56, 232, 198, 0) 70%),
        radial-gradient(ellipse 55% 45% at 50% 60%, rgba(0, 126, 230, 0.18) 0%, rgba(0, 126, 230, 0) 75%);
      filter: blur(26px);
    }
    a { color: var(--blue); text-decoration: none; }
    a:hover { text-decoration: underline; }
    .topbar {
      position: sticky;
      top: 0;
      z-index: 30;
      background: rgba(22, 34, 64, 0.58);
      backdrop-filter: blur(18px);
      -webkit-backdrop-filter: blur(18px);
      border-bottom: 1px solid rgba(255, 255, 255, 0.14);
      color: #fff;
      padding: 14px 24px;
    }
    .topbar-inner {
      max-width: 1200px;
      margin: 0 auto;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 16px;
      flex-wrap: wrap;
    }
    .brand {
      display: flex;
      align-items: center;
      gap: 14px;
      color: #fff;
      text-decoration: none;
    }
    .brand:hover { text-decoration: none; opacity: 0.96; }
    .brand-badge {
      position: relative;
      width: 42px;
      height: 42px;
      border-radius: 12px;
      background: rgba(255, 255, 255, 0.14);
      border: 1px solid rgba(255, 255, 255, 0.28);
      display: grid;
      place-items: center;
      font-weight: 800;
      font-size: 18px;
      color: #fff;
      overflow: hidden;
      flex-shrink: 0;
    }
    .brand-badge::after {
      content: "";
      position: absolute;
      left: 14%;
      right: 14%;
      bottom: -8px;
      height: 16px;
      background: var(--cyan);
      filter: blur(9px);
      opacity: 0.85;
      pointer-events: none;
    }
    .brand-badge span { position: relative; z-index: 1; }
    .brand h1 {
      margin: 0;
      font-size: 18px;
      font-weight: 700;
      letter-spacing: 0.1px;
      color: #fff;
    }
    .brand small {
      display: block;
      font-size: 12px;
      color: rgba(216, 231, 246, 0.78);
      font-weight: 400;
    }
    .topbar-actions {
      display: flex;
      gap: 10px;
      align-items: center;
      flex-wrap: wrap;
    }
    .wrap {
      position: relative;
      z-index: 1;
      max-width: 1200px;
      margin: 24px auto 56px;
      padding: 0 20px;
    }
    .tabs {
      display: flex;
      gap: 6px;
      flex-wrap: wrap;
      margin-bottom: 22px;
      background: rgba(24, 30, 83, 0.28);
      backdrop-filter: blur(18px);
      -webkit-backdrop-filter: blur(18px);
      padding: 6px;
      border-radius: 18px;
      border: 1px solid var(--glass-border);
      box-shadow: 0 10px 28px rgba(8, 15, 36, 0.22);
    }
    .tab {
      position: relative;
      display: inline-flex;
      align-items: center;
      gap: 8px;
      padding: 10px 16px;
      border-radius: 13px;
      font-weight: 600;
      font-size: 14px;
      color: rgba(255, 255, 255, 0.78);
      border: 1px solid transparent;
      overflow: hidden;
      transition: background 0.18s, color 0.18s, border-color 0.18s;
    }
    .tab:hover {
      background: rgba(255, 255, 255, 0.08);
      color: #fff;
      text-decoration: none;
    }
    .tab.active {
      background: rgba(6, 12, 43, 0.36);
      border-color: rgba(255, 255, 255, 0.28);
      color: #fff;
    }
    .tab.active::after {
      content: "";
      position: absolute;
      left: 20%;
      right: 20%;
      bottom: -10px;
      height: 16px;
      background: var(--cyan);
      filter: blur(10px);
      opacity: 0.72;
      pointer-events: none;
    }
    .tab .count {
      position: relative;
      z-index: 1;
      font-size: 11px;
      font-weight: 700;
      padding: 2px 8px;
      border-radius: 999px;
      background: rgba(255, 255, 255, 0.14);
      color: rgba(255, 255, 255, 0.92);
    }
    .tab.active .count {
      background: rgba(24, 240, 255, 0.20);
      color: var(--cyan);
    }
    .tab .count.alert {
      background: rgba(24, 240, 255, 0.24);
      color: var(--cyan);
    }
    .toast {
      background: rgba(16, 185, 129, 0.18);
      backdrop-filter: blur(14px);
      border: 1px solid rgba(52, 211, 153, 0.45);
      color: #ecfdf5;
      padding: 13px 18px;
      border-radius: 16px;
      margin-bottom: 18px;
      font-weight: 600;
      font-size: 14px;
      box-shadow: 0 8px 22px rgba(8, 15, 36, 0.18);
    }
    .card {
      background: var(--ice);
      border: 1px solid rgba(255, 255, 255, 0.55);
      border-radius: 22px;
      padding: 22px 24px;
      margin-bottom: 20px;
      box-shadow:
        0 18px 40px rgba(8, 15, 36, 0.26),
        inset 0 1px 0 rgba(255, 255, 255, 0.72);
    }
    .card-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      flex-wrap: wrap;
      margin-bottom: 16px;
    }
    .card h2 {
      margin: 0;
      font-size: 18px;
      font-weight: 700;
      color: var(--bg-dark);
    }
    .subtext {
      color: var(--muted);
      font-size: 13px;
    }
    .btn {
      position: relative;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 6px;
      border: 0;
      border-radius: 14px;
      padding: 10px 18px;
      font-family: inherit;
      font-size: 13px;
      font-weight: 600;
      cursor: pointer;
      text-decoration: none;
      overflow: hidden;
      transition: transform 0.12s ease, opacity 0.15s ease, background 0.15s ease;
    }
    .btn:hover { opacity: 0.94; text-decoration: none; }
    .btn:active { transform: scale(0.985); }
    .btn-primary {
      background: var(--blue);
      color: #fff;
      box-shadow: 0 6px 18px rgba(0, 126, 230, 0.32);
    }
    .btn-primary::after {
      content: "";
      position: absolute;
      left: 18%;
      right: 18%;
      bottom: -11px;
      height: 18px;
      background: var(--cyan);
      filter: blur(11px);
      opacity: 0.78;
      pointer-events: none;
    }
    .btn-ghost {
      background: rgba(255, 255, 255, 0.08);
      color: #fff;
      border: 1px solid rgba(255, 255, 255, 0.36);
      border-radius: 12px;
    }
    .btn-ghost:hover { background: rgba(255, 255, 255, 0.16); }
    .btn-back {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      padding: 7px 14px;
      border-radius: 12px;
      border: 1px solid rgba(255, 255, 255, 0.72);
      color: #fff;
      font-size: 13px;
      font-weight: 600;
      background: rgba(255, 255, 255, 0.06);
      backdrop-filter: blur(10px);
    }
    .btn-back:hover {
      background: rgba(255, 255, 255, 0.14);
      text-decoration: none;
    }
    .btn-outline {
      background: rgba(255, 255, 255, 0.85);
      color: var(--bg-dark);
      border: 1px solid rgba(22, 34, 64, 0.16);
    }
    .btn-outline:hover { background: #fff; }
    .btn-danger {
      background: rgba(220, 38, 38, 0.12);
      color: #b91c1c;
      border: 1px solid rgba(220, 38, 38, 0.18);
    }
    .btn-danger:hover { background: rgba(220, 38, 38, 0.18); }
    .btn-success {
      background: rgba(5, 150, 105, 0.15);
      color: #065f46;
      border: 1px solid rgba(5, 150, 105, 0.24);
    }
    .btn-success:hover { background: rgba(5, 150, 105, 0.22); }
    .btn-sm {
      padding: 6px 12px;
      font-size: 12px;
      border-radius: 10px;
    }
    .form-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 14px;
    }
    .field {
      display: flex;
      flex-direction: column;
      gap: 5px;
    }
    .field.full { grid-column: 1 / -1; }
    .field label {
      font-size: 12px;
      font-weight: 600;
      color: var(--bg-mid2);
    }
    input[type="text"], input[type="url"], input[type="number"], input[type="date"],
    input[type="time"], input[type="password"], select, textarea {
      width: 100%;
      padding: 10px 12px;
      border: 1px solid rgba(22, 34, 64, 0.18);
      border-radius: 12px;
      font: inherit;
      font-size: 14px;
      background: #fff;
      color: var(--text);
      transition: border-color 0.15s, box-shadow 0.15s;
    }
    input[type="file"] {
      padding: 7px 10px;
      border: 1px dashed rgba(22, 34, 64, 0.25);
      border-radius: 12px;
      background: rgba(255, 255, 255, 0.65);
      font-size: 13px;
    }
    input:focus, select:focus, textarea:focus {
      outline: none;
      border-color: var(--blue);
      box-shadow: 0 0 0 3px rgba(0, 126, 230, 0.18);
    }
    textarea { min-height: 96px; resize: vertical; }
    .check-row {
      display: flex;
      align-items: center;
      gap: 8px;
      padding-top: 22px;
      font-size: 14px;
      font-weight: 600;
      color: var(--bg-dark);
    }
    .check-row input { width: auto; }
    details.collapsible summary {
      cursor: pointer;
      font-weight: 700;
      font-size: 15px;
      color: var(--bg-dark);
      list-style: none;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
    }
    details.collapsible summary::-webkit-details-marker { display: none; }
    details.collapsible[open] summary {
      margin-bottom: 18px;
      padding-bottom: 12px;
      border-bottom: 1px solid var(--border);
    }
    .table-wrap {
      overflow-x: auto;
      background: rgba(255, 255, 255, 0.72);
      border-radius: 16px;
      border: 1px solid rgba(255, 255, 255, 0.85);
    }
    table {
      width: 100%;
      border-collapse: collapse;
      font-size: 14px;
    }
    th {
      text-align: left;
      font-size: 11px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.5px;
      color: var(--muted);
      padding: 12px 14px;
      border-bottom: 1px solid var(--border);
      background: rgba(216, 231, 246, 0.55);
    }
    td {
      padding: 13px 14px;
      border-bottom: 1px solid rgba(22, 34, 64, 0.08);
      vertical-align: middle;
    }
    tbody tr { transition: background 0.14s ease; }
    tbody tr:hover { background: rgba(255, 255, 255, 0.75); }
    tr:last-child td { border-bottom: 0; }
    .thumb {
      width: 60px;
      height: 44px;
      border-radius: 10px;
      object-fit: cover;
      background: var(--bg-mid2);
      display: block;
      box-shadow: 0 2px 6px rgba(22, 34, 64, 0.16);
    }
    .pill {
      display: inline-block;
      padding: 4px 10px;
      border-radius: 8px;
      font-size: 10px;
      font-weight: 700;
      letter-spacing: 0.4px;
      text-transform: uppercase;
      background: var(--badge-dark);
      color: var(--cyan);
      white-space: nowrap;
    }
    .pill-dark {
      background: var(--age-bg);
      color: var(--text);
    }
    .pill-official {
      background: var(--bg-mid2);
      color: #8beeff;
    }
    .price-pill {
      display: inline-block;
      padding: 4px 10px;
      border-radius: 8px;
      font-size: 11px;
      font-weight: 700;
      background: var(--ticket-blue);
      color: var(--text);
      white-space: nowrap;
    }
    .actions {
      display: flex;
      gap: 6px;
      align-items: center;
      flex-wrap: wrap;
    }
    .filters {
      display: flex;
      gap: 8px;
      align-items: center;
      flex-wrap: wrap;
    }
    .proposal-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(330px, 1fr));
      gap: 16px;
    }
    .proposal-card {
      border: 1px solid rgba(255, 255, 255, 0.9);
      border-radius: 18px;
      padding: 18px;
      background: rgba(255, 255, 255, 0.84);
      box-shadow: 0 6px 18px rgba(22, 34, 64, 0.08);
    }
    .proposal-card h3 {
      margin: 0 0 8px;
      font-size: 16px;
      font-weight: 700;
      color: var(--bg-dark);
    }
    .empty {
      text-align: center;
      padding: 40px 16px;
      color: var(--muted);
      font-size: 14px;
    }
    @media (max-width: 680px) {
      .topbar { padding: 12px 16px; }
      .wrap { padding: 0 12px; margin-top: 16px; }
      .card { padding: 16px; border-radius: 18px; }
      .tab { padding: 8px 12px; font-size: 13px; }
      .proposal-grid { grid-template-columns: 1fr; }
    }
    """


def _render_shell(title: str, body: str) -> HTMLResponse:
    return HTMLResponse(
        f"""<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{_esc(title)} — Я-Город Админка</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Open+Sans:wght@400;600;700;800&display=swap" rel="stylesheet">
  <style>{_base_styles()}</style>
</head>
<body>
  <header class="topbar">
    <div class="topbar-inner">
      <a class="brand" href="/admin">
        <div class="brand-badge"><span>Я</span></div>
        <div>
          <h1>Ноябрьск · Я-Город</h1>
          <small>Панель управления контентом</small>
        </div>
      </a>
      <div class="topbar-actions">
        <form method="post" action="/admin/parser/run" style="margin:0">
          <button class="btn btn-primary" type="submit">Обновить парсер</button>
        </form>
        <a class="btn btn-ghost" href="/admin/logout">Выйти</a>
      </div>
    </div>
  </header>
  <main class="wrap">{body}</main>
</body>
</html>"""
    )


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

    async def _save_upload(db: Session, upload: Optional[UploadFile]) -> Optional[str]:
        if not upload or not upload.filename:
            return None
        content = await upload.read()
        if not content:
            return None
        ext = os.path.splitext(upload.filename)[1].lower() or ".bin"
        file_id = f"{uuid.uuid4().hex}{ext}"
        media_obj = MediaFileDB(
            id=file_id,
            filename=upload.filename,
            content_type=upload.content_type or "application/octet-stream",
            data=content,
        )
        db.add(media_obj)
        db.commit()
        return f"/media/{file_id}"

    @router.get("/admin/login", response_class=HTMLResponse)
    def login_page(error: str = ""):
        err_html = (
            '<div style="background:#fee2e2;color:#b91c1c;padding:10px 12px;border-radius:10px;'
            'margin-bottom:14px;font-size:13px;font-weight:600">Неверный логин или пароль</div>'
            if error
            else ""
        )
        return HTMLResponse(
            f"""<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Вход — Я-Город Админка</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Open+Sans:wght@400;600;700;800&display=swap" rel="stylesheet">
  <style>
    {_base_styles()}
    body {{
      min-height: 100vh;
      display: grid;
      place-items: center;
      padding: 20px;
    }}
    .login-box {{
      position: relative;
      z-index: 1;
      width: 100%;
      max-width: 400px;
      background: var(--ice);
      border: 1px solid rgba(255, 255, 255, 0.65);
      padding: 30px;
      border-radius: 24px;
      box-shadow:
        0 24px 60px rgba(8, 15, 36, 0.42),
        inset 0 1px 0 rgba(255, 255, 255, 0.8);
    }}
    .login-head {{
      display: flex;
      align-items: center;
      gap: 14px;
      margin-bottom: 22px;
    }}
    .login-head .brand-badge {{
      background: var(--bg-dark);
      border-color: rgba(24, 240, 255, 0.35);
    }}
    .login-head h2 {{ margin: 0; font-size: 20px; font-weight: 700; color: var(--bg-dark); }}
    .login-head p {{ margin: 2px 0 0; font-size: 13px; color: var(--muted); }}
  </style>
</head>
<body>
  <form class="login-box" method="post" action="/admin/login">
    <div class="login-head">
      <div class="brand-badge"><span>Я</span></div>
      <div>
        <h2>Я-Город · Ноябрьск</h2>
        <p>Вход в панель редакции</p>
      </div>
    </div>
    {err_html}
    <div class="field" style="margin-bottom:14px">
      <label>Логин</label>
      <input type="text" name="username" placeholder="admin" required autofocus>
    </div>
    <div class="field" style="margin-bottom:20px">
      <label>Пароль</label>
      <input type="password" name="password" placeholder="••••••••" required>
    </div>
    <button class="btn btn-primary" style="width:100%;padding:12px" type="submit">Войти</button>
  </form>
</body>
</html>"""
        )

    @router.post("/admin/login")
    def do_login(username: str = Form(...), password: str = Form(...)):
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            resp = RedirectResponse("/admin", status_code=303)
            resp.set_cookie(COOKIE_NAME, _sign(username), httponly=True, samesite="lax", max_age=86400 * 7)
            return resp
        return RedirectResponse("/admin/login?error=1", status_code=303)

    @router.get("/admin/logout")
    def logout():
        resp = RedirectResponse("/admin/login", status_code=303)
        resp.delete_cookie(COOKIE_NAME)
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
        if not _is_authed(request):
            return RedirectResponse("/admin/login", status_code=303)

        active_tab = tab if tab in VALID_TABS else "events"

        events_count = db.query(EventDB).count()
        news_count = db.query(NewsDB).count()
        stories_count = db.query(StoryDB).count()
        auto_stories_count = (
            db.query(NewsDB).filter(NewsDB.cover_url.isnot(None)).limit(6).count()
        )
        banners_count = db.query(BannerDB).count()
        proposals_count = db.query(ProposalDB).count()

        tabs_meta = [
            ("events", "Афиша", events_count),
            ("news", "Новости", news_count),
            ("stories", "Сторисы", stories_count + auto_stories_count),
            ("banners", "Баннеры", banners_count),
            ("proposals", "Заявки", proposals_count),
        ]
        tabs_html = "".join(
            f'<a class="tab {"active" if key == active_tab else ""}" href="/admin?tab={key}">'
            f'{label} <span class="count {"alert" if key == "proposals" and cnt > 0 else ""}">{cnt}</span></a>'
            for key, label, cnt in tabs_meta
        )
        toast_html = f'<div class="toast">{_esc(msg)}</div>' if msg else ""

        section_html = ""
        if active_tab == "events":
            eq = db.query(EventDB)
            if q.strip():
                like = f"%{q.strip()}%"
                eq = eq.filter(EventDB.title.ilike(like) | EventDB.venue_name.ilike(like))
            events = eq.order_by(EventDB.updated_at.desc()).limit(100).all()
            cat_options = "".join(f'<option value="{_esc(c)}">{_esc(c)}</option>' for c in EVENT_CATEGORIES)
            age_options = "".join(f'<option value="{_esc(a)}">{_esc(a)}</option>' for a in AGE_RATINGS)
            rows = []
            for e in events:
                thumb = (
                    f'<img class="thumb" src="{_esc(proxy_url(e.cover_url))}" alt="">'
                    if e.cover_url
                    else '<div class="thumb"></div>'
                )
                price_label = "Бесплатно" if e.is_free else (f"от {e.min_price} ₽" if e.min_price else "Платно")
                rows.append(
                    f"<tr>"
                    f"<td>{thumb}</td>"
                    f"<td><strong>{_esc(e.title)}</strong><div class='subtext'>{_esc(e.venue_name)} · {_esc(e.venue_address)}</div></td>"
                    f"<td><span class='pill'>{_esc(e.category)}</span> <span class='pill pill-dark'>{_esc(e.age_rating)}</span></td>"
                    f"<td><span class='price-pill'>{_esc(price_label)}</span></td>"
                    f"<td><div class='actions'>"
                    f"<a class='btn btn-outline btn-sm' href='/admin/events/{_esc(e.id)}/edit'>Редактировать</a>"
                    f"<form method='post' action='/admin/events/{_esc(e.id)}/delete' style='margin:0'>"
                    f"<button class='btn btn-danger btn-sm' type='submit'>Удалить</button></form>"
                    f"</div></td>"
                    f"</tr>"
                )
            table_body = (
                f"<div class='table-wrap'><table><thead><tr>"
                f"<th>Фото</th><th>Мероприятие</th><th>Категория</th><th>Цена</th><th>Действия</th>"
                f"</tr></thead><tbody>{''.join(rows)}</tbody></table></div>"
                if rows
                else "<div class='empty'>Мероприятий пока нет</div>"
            )
            section_html = f"""
            <div class="card">
              <details class="collapsible">
                <summary><span>+ Добавить мероприятие</span><span class="subtext">Нажмите, чтобы раскрыть форму</span></summary>
                <form method="post" action="/admin/events" enctype="multipart/form-data">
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
                    <div class="field"><label>URL обложки</label><input type="url" name="cover_url" placeholder="https://..."></div>
                    <div class="field"><label>Или загрузить обложку</label><input type="file" name="cover_file" accept="image/*"></div>
                    <div class="field full"><label>Описание *</label><textarea name="description" required></textarea></div>
                  </div>
                  <div style="margin-top:14px"><button class="btn btn-primary" type="submit">Создать мероприятие</button></div>
                </form>
              </details>
            </div>
            <div class="card">
              <div class="card-header">
                <h2>Список мероприятий ({len(events)} из {events_count})</h2>
                <form class="filters" method="get" action="/admin">
                  <input type="hidden" name="tab" value="events">
                  <input type="text" name="q" value="{_esc(q)}" placeholder="Поиск по названию или площадке..." style="width:260px">
                  <button class="btn btn-outline" type="submit">Найти</button>
                </form>
              </div>
              {table_body}
            </div>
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
                thumb = (
                    f'<img class="thumb" src="{_esc(proxy_url(n.cover_url))}" alt="">'
                    if n.cover_url
                    else '<div class="thumb"></div>'
                )
                is_official = n.category == "official"
                cat_badge = (
                    '<span class="pill pill-official">Официальная</span>'
                    if is_official
                    else '<span class="pill">Городская</span>'
                )
                snippet = (n.content or "")[:110]
                if len(n.content or "") > 110:
                    snippet += "…"
                rows.append(
                    f"<tr>"
                    f"<td>{thumb}</td>"
                    f"<td><strong>{_esc(n.title)}</strong><div class='subtext'>{_esc(snippet)}</div></td>"
                    f"<td>{cat_badge}<div class='subtext' style='margin-top:4px'>{_esc(n.published_at_label)}</div></td>"
                    f"<td><div class='actions'>"
                    f"<a class='btn btn-outline btn-sm' href='/admin/news/{_esc(n.id)}/edit'>Редактировать</a>"
                    f"<form method='post' action='/admin/news/{_esc(n.id)}/delete' style='margin:0'>"
                    f"<button class='btn btn-danger btn-sm' type='submit'>Удалить</button></form>"
                    f"</div></td>"
                    f"</tr>"
                )
            table_body = (
                f"<div class='table-wrap'><table><thead><tr>"
                f"<th>Фото</th><th>Заголовок и текст</th><th>Раздел / Дата</th><th>Действия</th>"
                f"</tr></thead><tbody>{''.join(rows)}</tbody></table></div>"
                if rows
                else "<div class='empty'>Новости по заданному фильтру не найдены</div>"
            )
            section_html = f"""
            <div class="card">
              <details class="collapsible">
                <summary><span>+ Добавить новость вручную</span><span class="subtext">Нажмите, чтобы раскрыть форму</span></summary>
                <form method="post" action="/admin/news" enctype="multipart/form-data">
                  <div class="form-grid">
                    <div class="field full"><label>Заголовок *</label><input type="text" name="title" required></div>
                    <div class="field">
                      <label>Категория</label>
                      <select name="category">
                        <option value="city">Городская</option>
                        <option value="official">Официальная</option>
                      </select>
                    </div>
                    <div class="field"><label>Дата/время (подпись)</label><input type="text" name="published_at_label" placeholder="8 декабря, 15:00"></div>
                    <div class="field"><label>Ссылка на источник</label><input type="url" name="external_url" placeholder="https://..."></div>
                    <div class="field"><label>URL обложки</label><input type="url" name="cover_url" placeholder="https://..."></div>
                    <div class="field"><label>Или загрузить фото</label><input type="file" name="cover_file" accept="image/*"></div>
                    <div class="field"><label>URL видео (опционально)</label><input type="url" name="video_url" placeholder="https://..."></div>
                    <div class="field full"><label>Текст новости</label><textarea name="content" rows="5"></textarea></div>
                  </div>
                  <div style="margin-top:14px"><button class="btn btn-primary" type="submit">Опубликовать новость</button></div>
                </form>
              </details>
            </div>
            <div class="card">
              <div class="card-header">
                <h2>Новости ({len(news_items)} из {news_count})</h2>
                <form class="filters" method="get" action="/admin">
                  <input type="hidden" name="tab" value="news">
                  <select name="cat" style="width:auto">
                    <option value="all" {"selected" if cat == "all" else ""}>Все категории</option>
                    <option value="city" {"selected" if cat == "city" else ""}>Городские</option>
                    <option value="official" {"selected" if cat == "official" else ""}>Официальные</option>
                  </select>
                  <input type="text" name="q" value="{_esc(q)}" placeholder="Поиск по заголовку..." style="width:220px">
                  <button class="btn btn-outline" type="submit">Найти</button>
                </form>
              </div>
              {table_body}
            </div>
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
                    f'<img class="thumb" src="{_esc(proxy_url(s.preview_url))}" alt="">'
                    if s.preview_url
                    else '<div class="thumb"></div>'
                )
                kind = '<span class="pill pill-official">Видео</span>' if s.is_video else '<span class="pill">Фото</span>'
                rows.append(
                    f"<tr>"
                    f"<td>{thumb}</td>"
                    f"<td><strong>{_esc(s.title)}</strong><div class='subtext'>{_esc((s.description or '')[:100])}</div></td>"
                    f"<td>{kind}</td>"
                    f"<td><div class='actions'>"
                    f"<a class='btn btn-outline btn-sm' href='/admin/stories/{_esc(s.id)}/edit'>Редактировать</a>"
                    f"<form method='post' action='/admin/stories/{_esc(s.id)}/delete' style='margin:0'>"
                    f"<button class='btn btn-danger btn-sm' type='submit'>Удалить</button></form>"
                    f"</div></td>"
                    f"</tr>"
                )
            table_body = (
                f"<div class='table-wrap'><table><thead><tr>"
                f"<th>Превью</th><th>Заголовок</th><th>Формат</th><th>Действия</th>"
                f"</tr></thead><tbody>{''.join(rows)}</tbody></table></div>"
                if rows
                else "<div class='empty'>Ручных сторисов пока нет — добавьте свой выше или управляйте автоматическими ниже</div>"
            )
            auto_rows = []
            for n in auto_news:
                thumb = (
                    f'<img class="thumb" src="{_esc(proxy_url(n.cover_url))}" alt="">'
                    if n.cover_url
                    else '<div class="thumb"></div>'
                )
                kind = '<span class="pill pill-official">Видео</span>' if n.video_url else '<span class="pill">Фото</span>'
                auto_rows.append(
                    f"<tr>"
                    f"<td>{thumb}</td>"
                    f"<td><strong>{_esc(n.title)}</strong><div class='subtext'>{_esc(n.published_at_label)}</div></td>"
                    f"<td>{kind}</td>"
                    f"<td><a class='btn btn-outline btn-sm' href='/admin/news/{_esc(n.id)}/edit'>Редактировать новость</a></td>"
                    f"</tr>"
                )
            auto_table = (
                f"<div class='table-wrap'><table><thead><tr>"
                f"<th>Превью</th><th>Заголовок</th><th>Формат</th><th>Действия</th>"
                f"</tr></thead><tbody>{''.join(auto_rows)}</tbody></table></div>"
                if auto_rows
                else "<div class='empty'>Автоматических сторисов пока нет</div>"
            )
            section_html = f"""
            <div class="card">
              <details class="collapsible">
                <summary><span>+ Добавить ручной сторис</span><span class="subtext">Нажмите, чтобы раскрыть форму</span></summary>
                <form method="post" action="/admin/stories" enctype="multipart/form-data">
                  <div class="form-grid">
                    <div class="field"><label>Заголовок *</label><input type="text" name="title" required></div>
                    <div class="field"><label>URL превью</label><input type="url" name="preview_url" placeholder="https://..."></div>
                    <div class="field"><label>Или загрузить превью</label><input type="file" name="preview_file" accept="image/*"></div>
                    <div class="field"><label>URL медиа</label><input type="url" name="media_url" placeholder="https://..."></div>
                    <div class="field"><label>Или загрузить медиа</label><input type="file" name="media_file" accept="image/*,video/*"></div>
                    <label class="check-row"><input type="checkbox" name="is_video" value="1"> Это видео-сторис</label>
                    <div class="field full"><label>Описание</label><textarea name="description"></textarea></div>
                  </div>
                  <div style="margin-top:14px"><button class="btn btn-primary" type="submit">Добавить сторис</button></div>
                </form>
              </details>
            </div>
            <div class="card">
              <div class="card-header"><h2>Ручные сторисы ({stories_count})</h2></div>
              {table_body}
            </div>
            <div class="card">
              <div class="card-header">
                <h2>Автоматические сторисы из новостей ({len(auto_news)})</h2>
                <span class="subtext">Отображаются в приложении на главной странице</span>
              </div>
              {auto_table}
            </div>
            """

        elif active_tab == "banners":
            banners = db.query(BannerDB).all()
            rows = []
            for b in banners:
                thumb = (
                    f'<img class="thumb" src="{_esc(b.image_url)}" alt="">'
                    if b.image_url
                    else '<div class="thumb"></div>'
                )
                link_html = f"<a href='{_esc(b.target_url)}' target='_blank'>Открыть</a>" if b.target_url else "—"
                rows.append(
                    f"<tr>"
                    f"<td>{thumb}</td>"
                    f"<td><strong>{_esc(b.title)}</strong><div class='subtext'>{_esc(b.subtitle)}</div></td>"
                    f"<td>{link_html}</td>"
                    f"<td><form method='post' action='/admin/banners/{_esc(b.id)}/delete' style='margin:0'>"
                    f"<button class='btn btn-danger btn-sm' type='submit'>Удалить</button></form></td>"
                    f"</tr>"
                )
            table_body = (
                f"<div class='table-wrap'><table><thead><tr>"
                f"<th>Изображение</th><th>Заголовок и подзаголовок</th><th>Ссылка</th><th>Действия</th>"
                f"</tr></thead><tbody>{''.join(rows)}</tbody></table></div>"
                if rows
                else "<div class='empty'>Ручных баннеров пока нет</div>"
            )
            section_html = f"""
            <div class="card">
              <div class="card-header"><h2>Добавить баннер</h2></div>
              <form method="post" action="/admin/banners" enctype="multipart/form-data">
                <div class="form-grid">
                  <div class="field"><label>Заголовок *</label><input type="text" name="title" required></div>
                  <div class="field"><label>Подзаголовок *</label><input type="text" name="subtitle" required></div>
                  <div class="field"><label>URL картинки</label><input type="url" name="image_url" placeholder="https://..."></div>
                  <div class="field"><label>Или загрузить картинку</label><input type="file" name="image_file" accept="image/*"></div>
                  <div class="field"><label>Ссылка при клике</label><input type="url" name="target_url" placeholder="https://..."></div>
                </div>
                <div style="margin-top:14px"><button class="btn btn-primary" type="submit">Добавить баннер</button></div>
              </form>
            </div>
            <div class="card">
              <div class="card-header"><h2>Баннеры ({banners_count})</h2></div>
              {table_body}
            </div>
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
                is_free_p = bool(data.get("is_free", data.get("isFree", True)))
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
                created_str = p.created_at.strftime("%d.%m.%Y %H:%M") if p.created_at else ""
                files_links = "".join(
                    f'<a class="btn btn-outline btn-sm" href="/admin/proposals/file/{_esc(os.path.basename(f))}" target="_blank">'
                    f'{_esc(os.path.basename(f))}</a> '
                    for f in (p.file_urls or [])
                )
                cards.append(
                    f"<div class='proposal-card'>"
                    f"<div style='display:flex;justify-content:space-between;gap:8px;margin-bottom:6px'>"
                    f"<span class='pill'>{_esc(category_p)}</span>"
                    f"<span class='subtext'>{_esc(created_str)}</span></div>"
                    f"<h3>{_esc(title_p)}</h3>"
                    f"<div class='subtext' style='margin-bottom:8px'>Организатор: <strong>{_esc(organizer)}</strong><br>"
                    f"Когда: {_esc(when_str)} · Цена: {_esc(price_p)}<br>"
                    f"Адрес: {_esc(address_p)}<br>"
                    f"Контакт: {_esc(contact)} · {_esc(phone)}</div>"
                    f"<p style='font-size:13px;margin:0 0 12px'>{_esc(desc_p[:260])}</p>"
                    f"{f'<div class=\"actions\" style=\"margin-bottom:12px\">{files_links}</div>' if files_links else ''}"
                    f"<div class='actions' style='border-top:1px solid var(--border);padding-top:12px'>"
                    f"<form method='post' action='/admin/proposals/{_esc(p.id)}/approve' style='margin:0'>"
                    f"<button class='btn btn-success btn-sm' type='submit'>✓ Одобрить в афишу</button></form>"
                    f"<form method='post' action='/admin/proposals/{_esc(p.id)}/reject' style='margin:0'>"
                    f"<button class='btn btn-danger btn-sm' type='submit'>✕ Отклонить</button></form>"
                    f"</div>"
                    f"</div>"
                )
            body_p = (
                f"<div class='proposal-grid'>{''.join(cards)}</div>"
                if cards
                else "<div class='empty'>Заявок от пользователей пока нет</div>"
            )
            section_html = f"""
            <div class="card">
              <div class="card-header"><h2>Заявки на мероприятия ({proposals_count})</h2></div>
              {body_p}
            </div>
            """

        content = f"""
        <nav class="tabs">{tabs_html}</nav>
        {toast_html}
        {section_html}
        """
        return _render_shell("Панель управления", content)

    @router.get("/admin/news/{item_id}/edit", response_class=HTMLResponse)
    def edit_news_page(item_id: str, request: Request, db: Session = Depends(get_db)):
        if not _is_authed(request):
            return RedirectResponse("/admin/login", status_code=303)
        item = db.query(NewsDB).filter(NewsDB.id == item_id).first()
        if not item:
            raise HTTPException(status_code=404, detail="Новость не найдена")

        cover_preview = (
            f'<div style="margin-bottom:14px"><img src="{_esc(item.cover_url)}" '
            f'style="max-height:180px;border-radius:12px;border:1px solid var(--border)" alt=""></div>'
            if item.cover_url
            else ""
        )
        body = f"""
        <div style="margin-bottom:16px">
          <a class="btn-back" href="/admin?tab=news">← Назад к новостям</a>
        </div>
        <div class="card">
          <div class="card-header">
            <h2>Редактирование новости</h2>
            <span class="subtext">ID: {_esc(item.id)}</span>
          </div>
          {cover_preview}
          <form method="post" action="/admin/news/{_esc(item.id)}/edit" enctype="multipart/form-data">
            <div class="form-grid">
              <div class="field full">
                <label>Заголовок *</label>
                <input type="text" name="title" value="{_esc(item.title)}" required>
              </div>
              <div class="field">
                <label>Категория</label>
                <select name="category">
                  <option value="city" {"selected" if item.category != "official" else ""}>Городская</option>
                  <option value="official" {"selected" if item.category == "official" else ""}>Официальная</option>
                </select>
              </div>
              <div class="field">
                <label>Дата / время публикации</label>
                <input type="text" name="published_at_label" value="{_esc(item.published_at_label)}" required>
              </div>
              <div class="field full">
                <label>Ссылка на источник</label>
                <input type="url" name="external_url" value="{_esc(item.external_url)}">
              </div>
              <div class="field">
                <label>URL обложки</label>
                <input type="url" name="cover_url" value="{_esc(item.cover_url or '')}">
              </div>
              <div class="field">
                <label>Загрузить новую обложку (заменит URL)</label>
                <input type="file" name="cover_file" accept="image/*">
              </div>
              <div class="field full">
                <label>URL видео (опционально)</label>
                <input type="url" name="video_url" value="{_esc(item.video_url or '')}">
              </div>
              <div class="field full">
                <label>Текст новости</label>
                <textarea name="content" rows="10">{_esc(item.content or '')}</textarea>
              </div>
            </div>
            <div class="actions" style="margin-top:18px">
              <button class="btn btn-primary" type="submit">Сохранить изменения</button>
              <a class="btn btn-outline" href="/admin?tab=news">Отмена</a>
            </div>
          </form>
        </div>
        """
        return _render_shell("Редактирование новости", body)

    @router.post("/admin/news/{item_id}/edit")
    async def update_news(
        item_id: str,
        request: Request,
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
        if not _is_authed(request):
            return RedirectResponse("/admin/login", status_code=303)
        item = db.query(NewsDB).filter(NewsDB.id == item_id).first()
        if not item:
            raise HTTPException(status_code=404, detail="Новость не найдена")

        uploaded_cover = await _save_upload(db, cover_file)
        item.title = title.strip()
        item.category = category if category in ("city", "official") else "city"
        item.published_at_label = published_at_label.strip() or item.published_at_label
        item.external_url = external_url.strip() or item.external_url
        item.cover_url = uploaded_cover or (cover_url.strip() or None)
        item.video_url = video_url.strip() or None
        item.content = content.strip()
        item.updated_at = datetime.utcnow()
        db.commit()
        return RedirectResponse(f"/admin?tab=news&msg={quote('Новость сохранена')}", status_code=303)

    @router.post("/admin/news")
    async def add_news(
        request: Request,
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
        if not _is_authed(request):
            return RedirectResponse("/admin/login", status_code=303)
        uploaded_cover = await _save_upload(db, cover_file)
        label = published_at_label.strip() or datetime.now().strftime("%d.%m.%Y, %H:%M")
        db.add(
            NewsDB(
                title=title.strip(),
                category=category if category in ("city", "official") else "city",
                published_at_label=label,
                external_url=external_url.strip() or "https://noyabrsk.ya-gorod.ru",
                cover_url=uploaded_cover or (cover_url.strip() or None),
                video_url=video_url.strip() or None,
                content=content.strip() or title.strip(),
                updated_at=datetime.utcnow(),
            )
        )
        db.commit()
        return RedirectResponse(f"/admin?tab=news&msg={quote('Новость добавлена')}", status_code=303)

    @router.post("/admin/news/{item_id}/delete")
    def delete_news(item_id: str, request: Request, db: Session = Depends(get_db)):
        if not _is_authed(request):
            return RedirectResponse("/admin/login", status_code=303)
        db.query(NewsDB).filter(NewsDB.id == item_id).delete()
        db.commit()
        return RedirectResponse(f"/admin?tab=news&msg={quote('Новость удалена')}", status_code=303)

    @router.post("/admin/stories")
    async def add_story(
        request: Request,
        title: str = Form(...),
        preview_url: str = Form(""),
        media_url: str = Form(""),
        is_video: Optional[str] = Form(None),
        description: str = Form(""),
        preview_file: Optional[UploadFile] = File(None),
        media_file: Optional[UploadFile] = File(None),
        db: Session = Depends(get_db),
    ):
        if not _is_authed(request):
            return RedirectResponse("/admin/login", status_code=303)
        p_url = await _save_upload(db, preview_file) or preview_url.strip() or None
        m_url = await _save_upload(db, media_file) or media_url.strip() or p_url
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
    def delete_story(item_id: str, request: Request, db: Session = Depends(get_db)):
        if not _is_authed(request):
            return RedirectResponse("/admin/login", status_code=303)
        db.query(StoryDB).filter(StoryDB.id == item_id).delete()
        db.commit()
        return RedirectResponse(f"/admin?tab=stories&msg={quote('Сторис удалён')}", status_code=303)

    @router.post("/admin/banners")
    async def add_banner(
        request: Request,
        title: str = Form(...),
        subtitle: str = Form(...),
        image_url: str = Form(""),
        target_url: str = Form(""),
        image_file: Optional[UploadFile] = File(None),
        db: Session = Depends(get_db),
    ):
        if not _is_authed(request):
            return RedirectResponse("/admin/login", status_code=303)
        img = await _save_upload(db, image_file) or image_url.strip() or None
        db.add(
            BannerDB(
                title=title.strip(),
                subtitle=subtitle.strip(),
                image_url=img,
                target_url=target_url.strip() or None,
            )
        )
        db.commit()
        return RedirectResponse(f"/admin?tab=banners&msg={quote('Баннер добавлен')}", status_code=303)

    @router.post("/admin/banners/{item_id}/delete")
    def delete_banner(item_id: str, request: Request, db: Session = Depends(get_db)):
        if not _is_authed(request):
            return RedirectResponse("/admin/login", status_code=303)
        db.query(BannerDB).filter(BannerDB.id == item_id).delete()
        db.commit()
        return RedirectResponse(f"/admin?tab=banners&msg={quote('Баннер удалён')}", status_code=303)

    @router.post("/admin/events")
    async def add_event(
        request: Request,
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
        if not _is_authed(request):
            return RedirectResponse("/admin/login", status_code=303)
        cov = await _save_upload(db, cover_file) or cover_url.strip() or None
        parsed_price = None
        if min_price.strip().isdigit() and int(min_price.strip()) > 0:
            parsed_price = int(min_price.strip())
        date_str = event_date.strip() or datetime.now().strftime("%Y-%m-%d")
        sessions = [{"date": date_str, "start_time": start_time.strip() or "18:00"}]
        db.add(
            EventDB(
                title=title.strip(),
                category=category,
                age_rating=age_rating,
                venue_name=venue_name.strip(),
                venue_address=venue_address.strip(),
                ticket_url=ticket_url.strip() or None,
                cover_url=cov,
                description=description.strip(),
                is_free=(parsed_price is None),
                min_price=parsed_price,
                schedule_type="single",
                sessions=sessions,
                updated_at=datetime.utcnow(),
            )
        )
        db.commit()
        return RedirectResponse(f"/admin?tab=events&msg={quote('Мероприятие добавлено')}", status_code=303)

    @router.post("/admin/events/{item_id}/delete")
    def delete_event(item_id: str, request: Request, db: Session = Depends(get_db)):
        if not _is_authed(request):
            return RedirectResponse("/admin/login", status_code=303)
        db.query(EventDB).filter(EventDB.id == item_id).delete()
        db.commit()
        return RedirectResponse(f"/admin?tab=events&msg={quote('Мероприятие удалено')}", status_code=303)

    @router.post("/admin/parser/run")
    async def admin_run_parser(request: Request, db: Session = Depends(get_db)):
        if not _is_authed(request):
            return RedirectResponse("/admin/login", status_code=303)
        await run_parse_cycle(db, EventDB, NewsDB)
        return RedirectResponse(f"/admin?msg={quote('Парсер успешно выполнен')}", status_code=303)

    @router.get("/admin/events/{item_id}/edit", response_class=HTMLResponse)
    def edit_event_page(item_id: str, request: Request, db: Session = Depends(get_db)):
        if not _is_authed(request):
            return RedirectResponse("/admin/login", status_code=303)
        item = db.query(EventDB).filter(EventDB.id == item_id).first()
        if not item:
            raise HTTPException(status_code=404, detail="Мероприятие не найдено")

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
            f'<option value="{_esc(c)}" {"selected" if item.category == c else ""}>{_esc(c)}</option>'
            for c in EVENT_CATEGORIES
        )
        age_options = "".join(
            f'<option value="{_esc(a)}" {"selected" if item.age_rating == a else ""}>{_esc(a)}</option>'
            for a in AGE_RATINGS
        )
        cover_preview = (
            f'<div style="margin-bottom:14px"><img src="{_esc(proxy_url(item.cover_url))}" '
            f'style="max-height:180px;border-radius:12px;border:1px solid var(--border)" alt=""></div>'
            if item.cover_url
            else ""
        )
        body = f"""
        <div style="margin-bottom:16px">
          <a class="btn-back" href="/admin?tab=events">← Назад к афише</a>
        </div>
        <div class="card">
          <div class="card-header">
            <h2>Редактирование мероприятия</h2>
            <span class="subtext">ID: {_esc(item.id)}</span>
          </div>
          {cover_preview}
          <form method="post" action="/admin/events/{_esc(item.id)}/edit" enctype="multipart/form-data">
            <div class="form-grid">
              <div class="field full"><label>Название *</label><input type="text" name="title" value="{_esc(item.title)}" required></div>
              <div class="field"><label>Категория</label><select name="category">{cat_options}</select></div>
              <div class="field"><label>Возраст</label><select name="age_rating">{age_options}</select></div>
              <div class="field"><label>Площадка *</label><input type="text" name="venue_name" value="{_esc(item.venue_name)}" required></div>
              <div class="field"><label>Адрес *</label><input type="text" name="venue_address" value="{_esc(item.venue_address)}" required></div>
              <div class="field"><label>Дата проведения</label><input type="date" name="event_date" value="{_esc(ev_date)}"></div>
              <div class="field"><label>Время начала</label><input type="time" name="start_time" value="{_esc(ev_start)}"></div>
              <div class="field"><label>Время окончания</label><input type="time" name="end_time" value="{_esc(ev_end)}"></div>
              <div class="field"><label>Мин. цена (₽, пусто = бесплатно)</label><input type="number" name="min_price" min="0" value="{_esc('' if item.is_free or not item.min_price else item.min_price)}"></div>
              <div class="field"><label>Ссылка на билеты</label><input type="url" name="ticket_url" value="{_esc(item.ticket_url or '')}"></div>
              <div class="field"><label>Ссылка на карту</label><input type="url" name="map_url" value="{_esc(item.map_url or '')}"></div>
              <div class="field"><label>URL обложки</label><input type="url" name="cover_url" value="{_esc(item.cover_url or '')}"></div>
              <div class="field"><label>Загрузить новую обложку</label><input type="file" name="cover_file" accept="image/*"></div>
              <div class="field full"><label>Описание *</label><textarea name="description" rows="8" required>{_esc(item.description or '')}</textarea></div>
            </div>
            <div class="actions" style="margin-top:18px">
              <button class="btn btn-primary" type="submit">Сохранить изменения</button>
              <a class="btn btn-outline" href="/admin?tab=events">Отмена</a>
            </div>
          </form>
        </div>
        """
        return _render_shell("Редактирование мероприятия", body)

    @router.post("/admin/events/{item_id}/edit")
    async def update_event(
        item_id: str,
        request: Request,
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
        if not _is_authed(request):
            return RedirectResponse("/admin/login", status_code=303)
        item = db.query(EventDB).filter(EventDB.id == item_id).first()
        if not item:
            raise HTTPException(status_code=404, detail="Мероприятие не найдено")

        uploaded_cover = await _save_upload(db, cover_file)
        parsed_price = None
        if min_price.strip().isdigit() and int(min_price.strip()) > 0:
            parsed_price = int(min_price.strip())

        item.title = title.strip()
        item.category = category
        item.age_rating = age_rating
        item.venue_name = venue_name.strip()
        item.venue_address = venue_address.strip()
        item.ticket_url = ticket_url.strip() or None
        item.map_url = map_url.strip() or None
        item.cover_url = uploaded_cover or (cover_url.strip() or None)
        item.description = description.strip()
        item.is_free = parsed_price is None
        item.min_price = parsed_price
        if event_date.strip():
            session_obj = {"date": event_date.strip()}
            if start_time.strip():
                session_obj["start_time"] = start_time.strip()
            if end_time.strip():
                session_obj["end_time"] = end_time.strip()
            item.schedule_type = "single"
            item.sessions = [session_obj]
        item.updated_at = datetime.utcnow()
        db.commit()
        return RedirectResponse(f"/admin?tab=events&msg={quote('Мероприятие сохранено')}", status_code=303)

    @router.get("/admin/stories/{item_id}/edit", response_class=HTMLResponse)
    def edit_story_page(item_id: str, request: Request, db: Session = Depends(get_db)):
        if not _is_authed(request):
            return RedirectResponse("/admin/login", status_code=303)
        item = db.query(StoryDB).filter(StoryDB.id == item_id).first()
        if not item:
            raise HTTPException(status_code=404, detail="Сторис не найден")

        body = f"""
        <div style="margin-bottom:16px">
          <a class="btn-back" href="/admin?tab=stories">← Назад к сторисам</a>
        </div>
        <div class="card">
          <div class="card-header"><h2>Редактирование сториса</h2></div>
          <form method="post" action="/admin/stories/{_esc(item.id)}/edit" enctype="multipart/form-data">
            <div class="form-grid">
              <div class="field full"><label>Заголовок *</label><input type="text" name="title" value="{_esc(item.title)}" required></div>
              <div class="field"><label>URL превью</label><input type="url" name="preview_url" value="{_esc(item.preview_url or '')}"></div>
              <div class="field"><label>Загрузить новое превью</label><input type="file" name="preview_file" accept="image/*"></div>
              <div class="field"><label>URL медиа</label><input type="url" name="media_url" value="{_esc(item.media_url or '')}"></div>
              <div class="field"><label>Загрузить новое медиа</label><input type="file" name="media_file" accept="image/*,video/*"></div>
              <label class="check-row"><input type="checkbox" name="is_video" value="1" {"checked" if item.is_video else ""}> Это видео-сторис</label>
              <div class="field full"><label>Описание</label><textarea name="description" rows="5">{_esc(item.description or '')}</textarea></div>
            </div>
            <div class="actions" style="margin-top:18px">
              <button class="btn btn-primary" type="submit">Сохранить изменения</button>
              <a class="btn btn-outline" href="/admin?tab=stories">Отмена</a>
            </div>
          </form>
        </div>
        """
        return _render_shell("Редактирование сториса", body)

    @router.post("/admin/stories/{item_id}/edit")
    async def update_story(
        item_id: str,
        request: Request,
        title: str = Form(...),
        preview_url: str = Form(""),
        media_url: str = Form(""),
        is_video: Optional[str] = Form(None),
        description: str = Form(""),
        preview_file: Optional[UploadFile] = File(None),
        media_file: Optional[UploadFile] = File(None),
        db: Session = Depends(get_db),
    ):
        if not _is_authed(request):
            return RedirectResponse("/admin/login", status_code=303)
        item = db.query(StoryDB).filter(StoryDB.id == item_id).first()
        if not item:
            raise HTTPException(status_code=404, detail="Сторис не найден")

        p_url = await _save_upload(db, preview_file) or preview_url.strip() or None
        m_url = await _save_upload(db, media_file) or media_url.strip() or p_url
        item.title = title.strip()
        item.preview_url = p_url
        item.media_url = m_url
        item.is_video = bool(is_video)
        item.description = description.strip() or None
        db.commit()
        return RedirectResponse(f"/admin?tab=stories&msg={quote('Сторис сохранён')}", status_code=303)

    @router.post("/admin/proposals/{item_id}/approve")
    def approve_proposal(item_id: str, request: Request, db: Session = Depends(get_db)):
        if not _is_authed(request):
            return RedirectResponse("/admin/login", status_code=303)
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
        map_url_p = str(data.get("venue_url") or data.get("venueUrl") or data.get("map_url") or data.get("mapUrl") or "").strip() or None
        ticket_url_p = str(data.get("ticket_url") or data.get("ticketUrl") or "").strip() or None
        is_free_p = bool(data.get("is_free", data.get("isFree", True)))
        raw_price = data.get("price", data.get("min_price", data.get("minPrice")))
        parsed_price = None
        if not is_free_p:
            try:
                val = int(raw_price)
                if val > 0:
                    parsed_price = val
            except (TypeError, ValueError):
                parsed_price = None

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
        if not sessions:
            date_str = str(data.get("date") or datetime.now().strftime("%Y-%m-%d")).strip()
            item_s = {"date": date_str}
            st = data.get("start_time") or data.get("startTime")
            et = data.get("end_time") or data.get("endTime")
            if st:
                item_s["start_time"] = str(st).strip()
            if et:
                item_s["end_time"] = str(et).strip()
            sessions.append(item_s)

        cover_url = None
        for f_rel in (proposal.file_urls or []):
            fname = os.path.basename(f_rel)
            ext = os.path.splitext(fname)[1].lower()
            if ext in (".jpg", ".jpeg", ".png"):
                full_path = os.path.join(private_dir, fname)
                if os.path.isfile(full_path):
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
                category=category_p if category_p in EVENT_CATEGORIES else "Другое",
                age_rating=age_p if age_p in AGE_RATINGS else "0+",
                venue_name=venue_name_p,
                venue_address=venue_addr_p,
                map_url=map_url_p,
                ticket_url=ticket_url_p,
                description=desc_p,
                cover_url=cover_url,
                is_free=(parsed_price is None),
                min_price=parsed_price,
                schedule_type="single",
                sessions=sessions,
                updated_at=datetime.utcnow(),
            )
        )
        db.delete(proposal)
        db.commit()
        return RedirectResponse(f"/admin?tab=proposals&msg={quote('Заявка одобрена и опубликована в афише')}", status_code=303)

    @router.post("/admin/proposals/{item_id}/reject")
    def reject_proposal(item_id: str, request: Request, db: Session = Depends(get_db)):
        if not _is_authed(request):
            return RedirectResponse("/admin/login", status_code=303)
        proposal = db.query(ProposalDB).filter(ProposalDB.id == item_id).first()
        if proposal:
            for f_rel in (proposal.file_urls or []):
                full_path = os.path.join(private_dir, os.path.basename(f_rel))
                if os.path.isfile(full_path):
                    try:
                        os.remove(full_path)
                    except OSError:
                        pass
            db.delete(proposal)
            db.commit()
        return RedirectResponse(f"/admin?tab=proposals&msg={quote('Заявка отклонена')}", status_code=303)

    @router.get("/admin/proposals/file/{filename}")
    def get_proposal_file(filename: str, request: Request):
        if not _is_authed(request):
            raise HTTPException(status_code=403, detail="Требуется авторизация")
        safe_name = os.path.basename(filename)
        path = os.path.join(private_dir, safe_name)
        if not os.path.isfile(path):
            raise HTTPException(status_code=404, detail="Файл не найден")
        return FileResponse(path, filename=safe_name)

    return router
