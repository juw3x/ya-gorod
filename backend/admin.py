import hashlib
import hmac
import html
import json
import os
import secrets
import uuid
from datetime import datetime
from typing import Optional
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse, Response
from sqlalchemy.orm import Session

from admin_assets import LOGIN_BG_JPG, LOGO_YA_PNG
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

ICONS = {
    "events": '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg>',
    "news": '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M4 22h16a2 2 0 0 0 2-2V4a2 2 0 0 0-2-2H8a2 2 0 0 0-2 2v16a2 2 0 0 1-2 2Zm0 0a2 2 0 0 1-2-2v-9c0-1.1.9-2 2-2h2"/><path d="M18 14h-8"/><path d="M15 18h-5"/><path d="M10 6h8v4h-8V6Z"/></svg>',
    "stories": '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><polygon points="10 8 16 12 10 16 10 8"/></svg>',
    "banners": '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="5" width="20" height="14" rx="2"/><circle cx="8" cy="10" r="1.5"/><path d="m21 15-5-5L5 19"/></svg>',
    "proposals": '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><polyline points="22 12 16 12 14 15 10 15 8 12 2 12"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/></svg>',
    "refresh": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 0 0-9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/><path d="M3 12a9 9 0 0 0 9 9 9.75 9.75 0 0 0 6.74-2.74L21 16"/><path d="M16 16h5v5"/></svg>',
    "logout": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/></svg>',
    "plus": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>',
    "search": '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>',
    "edit": '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M17 3a2.85 2.83 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5Z"/></svg>',
    "trash": '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18"/><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/><path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/></svg>',
    "check": '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>',
    "x": '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>',
    "back": '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><line x1="19" y1="12" x2="5" y2="12"/><polyline points="12 19 5 12 12 5"/></svg>',
    "external": '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/></svg>',
}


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
      --rail-bg: #111b33;
      --rail-hover: #1a2747;
      --rail-active: #1f325c;
      --rail-border: rgba(255, 255, 255, 0.08);
      --canvas: #f5f7fb;
      --surface: #ffffff;
      --surface-subtle: #f8fafd;
      --border: #e2e8f0;
      --border-strong: #cbd5e1;
      --ink: #0f172a;
      --ink-secondary: #475569;
      --ink-muted: #64748b;
      --accent: #007ee6;
      --accent-hover: #0069c2;
      --accent-soft: #eaf4ff;
      --danger: #dc2626;
      --danger-soft: #fef2f2;
      --success: #047857;
      --success-soft: #ecfdf5;
      --r-panel: 14px;
      --r-control: 8px;
      --r-badge: 6px;
    }
    * { box-sizing: border-box; }
    html, body { height: 100%; margin: 0; }
    body {
      font-family: "Open Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--canvas);
      color: var(--ink);
      font-size: 14px;
      line-height: 1.45;
      -webkit-font-smoothing: antialiased;
    }
    a { color: var(--accent); text-decoration: none; }
    a:hover { text-decoration: underline; }

    /* Layout */
    .app-shell {
      display: grid;
      grid-template-columns: 256px minmax(0, 1fr);
      min-height: 100vh;
    }
    .sidebar {
      position: sticky;
      top: 0;
      height: 100vh;
      background: var(--rail-bg);
      color: #e2e8f0;
      display: flex;
      flex-direction: column;
      border-right: 1px solid var(--rail-border);
      padding: 20px 14px;
    }
    .brand {
      display: flex;
      align-items: center;
      gap: 12px;
      padding: 4px 8px 20px;
      border-bottom: 1px solid var(--rail-border);
      margin-bottom: 16px;
      color: #fff;
      text-decoration: none;
    }
    .brand:hover { text-decoration: none; }
    .brand-logo {
      width: 38px;
      height: 38px;
      border-radius: 10px;
      object-fit: cover;
      flex-shrink: 0;
      box-shadow: 0 2px 8px rgba(0, 0, 0, 0.25);
    }
    .brand-title {
      font-size: 15px;
      font-weight: 700;
      color: #fff;
      line-height: 1.2;
    }
    .brand-sub {
      font-size: 12px;
      color: #94a3b8;
      margin-top: 2px;
    }
    .nav-label {
      font-size: 11px;
      font-weight: 600;
      color: #64748b;
      padding: 0 10px 8px;
      letter-spacing: 0.04em;
    }
    .nav-list {
      display: flex;
      flex-direction: column;
      gap: 2px;
      flex: 1;
    }
    .nav-item {
      display: flex;
      align-items: center;
      gap: 10px;
      padding: 9px 10px;
      border-radius: var(--r-control);
      color: #cbd5e1;
      font-size: 13.5px;
      font-weight: 600;
      transition: background 0.14s ease, color 0.14s ease;
    }
    .nav-item svg { color: #94a3b8; flex-shrink: 0; }
    .nav-item:hover {
      background: var(--rail-hover);
      color: #fff;
      text-decoration: none;
    }
    .nav-item.active {
      background: var(--accent);
      color: #fff;
    }
    .nav-item.active svg { color: #fff; }
    .nav-count {
      margin-left: auto;
      font-size: 11.5px;
      font-weight: 600;
      font-variant-numeric: tabular-nums;
      padding: 1px 7px;
      border-radius: 999px;
      background: rgba(255, 255, 255, 0.08);
      color: #94a3b8;
    }
    .nav-item.active .nav-count {
      background: rgba(255, 255, 255, 0.22);
      color: #fff;
    }
    .nav-count.has-pending {
      background: var(--accent);
      color: #fff;
    }
    .sidebar-footer {
      border-top: 1px solid var(--rail-border);
      padding-top: 14px;
      display: flex;
      flex-direction: column;
      gap: 6px;
    }
    .rail-btn {
      display: flex;
      align-items: center;
      gap: 9px;
      width: 100%;
      padding: 9px 10px;
      border-radius: var(--r-control);
      border: 1px solid rgba(255, 255, 255, 0.10);
      background: rgba(255, 255, 255, 0.04);
      color: #e2e8f0;
      font: inherit;
      font-size: 13px;
      font-weight: 600;
      cursor: pointer;
      text-decoration: none;
      transition: background 0.14s ease;
    }
    .rail-btn:hover {
      background: var(--rail-hover);
      color: #fff;
      text-decoration: none;
    }
    .rail-btn-muted {
      border-color: transparent;
      background: transparent;
      color: #94a3b8;
    }
    .rail-btn-muted:hover { color: #fff; }

    /* Main Workspace */
    .workspace {
      padding: 28px 36px 56px;
      width: 100%;
      min-width: 0;
    }
    .page-head {
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 16px;
      flex-wrap: wrap;
      margin-bottom: 20px;
    }
    .page-head h1 {
      margin: 0;
      font-size: 24px;
      font-weight: 700;
      letter-spacing: -0.02em;
      color: var(--ink);
    }
    .page-sub {
      margin: 4px 0 0;
      font-size: 13.5px;
      color: var(--ink-muted);
    }
    .toast {
      display: flex;
      align-items: center;
      gap: 8px;
      background: var(--success-soft);
      border: 1px solid #a7f3d0;
      color: var(--success);
      padding: 10px 14px;
      border-radius: var(--r-control);
      margin-bottom: 18px;
      font-size: 13.5px;
      font-weight: 600;
    }

    /* Buttons */
    .btn {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 6px;
      border-radius: var(--r-control);
      padding: 8px 14px;
      font-family: inherit;
      font-size: 13px;
      font-weight: 600;
      line-height: 1.25;
      cursor: pointer;
      border: 1px solid transparent;
      text-decoration: none;
      transition: background 0.14s ease, border-color 0.14s ease, color 0.14s ease;
    }
    .btn:hover { text-decoration: none; }
    .btn-primary {
      background: var(--accent);
      color: #fff;
    }
    .btn-primary:hover { background: var(--accent-hover); }
    .btn-secondary {
      background: var(--surface);
      color: var(--ink);
      border-color: var(--border-strong);
    }
    .btn-secondary:hover { background: var(--surface-subtle); }
    .btn-success {
      background: var(--success);
      color: #fff;
    }
    .btn-success:hover { background: #065f46; }
    .btn-danger-ghost {
      background: transparent;
      color: var(--danger);
      border-color: #fecaca;
    }
    .btn-danger-ghost:hover { background: var(--danger-soft); }
    .btn-sm { padding: 6px 10px; font-size: 12.5px; }
    .btn-icon {
      padding: 6px 8px;
      color: var(--ink-secondary);
      background: transparent;
      border-color: var(--border);
    }
    .btn-icon:hover { background: var(--surface-subtle); color: var(--ink); }
    .btn-icon-danger:hover { background: var(--danger-soft); color: var(--danger); border-color: #fecaca; }

    /* Composer (Add form) */
    .composer {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--r-panel);
      padding: 20px 22px;
      margin-bottom: 20px;
      box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    }
    .composer-head {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 16px;
      padding-bottom: 12px;
      border-bottom: 1px solid var(--border);
    }
    .composer-head h2 {
      margin: 0;
      font-size: 15.5px;
      font-weight: 700;
    }
    .hidden { display: none; }

    /* Toolbar */
    .toolbar {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      flex-wrap: wrap;
      margin-bottom: 14px;
    }
    .segmented {
      display: inline-flex;
      background: #e9eef5;
      padding: 3px;
      border-radius: var(--r-control);
      gap: 2px;
    }
    .seg-link {
      padding: 5px 12px;
      border-radius: 6px;
      font-size: 12.5px;
      font-weight: 600;
      color: var(--ink-secondary);
      text-decoration: none;
    }
    .seg-link:hover { color: var(--ink); text-decoration: none; }
    .seg-link.active {
      background: var(--surface);
      color: var(--ink);
      box-shadow: 0 1px 2px rgba(15, 23, 42, 0.08);
    }
    .search-form {
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .search-box {
      position: relative;
      display: flex;
      align-items: center;
    }
    .search-box svg {
      position: absolute;
      left: 10px;
      color: var(--ink-muted);
      pointer-events: none;
    }
    .search-box input {
      padding-left: 32px;
      width: 300px;
    }

    /* Surface & Table */
    .panel {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--r-panel);
      overflow: hidden;
      margin-bottom: 20px;
      box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
    }
    .panel-head {
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 14px 18px;
      border-bottom: 1px solid var(--border);
      background: var(--surface-subtle);
    }
    .panel-head h2 {
      margin: 0;
      font-size: 14.5px;
      font-weight: 700;
      color: var(--ink);
    }
    .table-wrap { overflow-x: auto; }
    table {
      width: 100%;
      border-collapse: collapse;
    }
    th {
      text-align: left;
      font-size: 11.5px;
      font-weight: 600;
      color: var(--ink-muted);
      padding: 10px 16px;
      border-bottom: 1px solid var(--border);
      background: var(--surface-subtle);
    }
    td {
      padding: 12px 16px;
      border-bottom: 1px solid #f1f5f9;
      vertical-align: middle;
    }
    tbody tr:hover { background: #fafcff; }
    tr:last-child td { border-bottom: 0; }
    .item-title {
      font-weight: 600;
      color: var(--ink);
      line-height: 1.35;
    }
    .item-meta {
      font-size: 12.5px;
      color: var(--ink-muted);
      margin-top: 2px;
    }
    .thumb {
      width: 60px;
      height: 42px;
      border-radius: var(--r-control);
      object-fit: cover;
      background: #e2e8f0;
      display: block;
    }
    .badge {
      display: inline-flex;
      align-items: center;
      padding: 2px 8px;
      border-radius: var(--r-badge);
      font-size: 11.5px;
      font-weight: 600;
      background: #f1f5f9;
      color: var(--ink-secondary);
      white-space: nowrap;
    }
    .badge-accent {
      background: var(--accent-soft);
      color: var(--accent-hover);
    }
    .badge-navy {
      background: #1e293b;
      color: #f8fafc;
    }
    .price-text {
      font-weight: 600;
      font-variant-numeric: tabular-nums;
      color: var(--ink);
      white-space: nowrap;
    }
    .actions {
      display: flex;
      gap: 6px;
      align-items: center;
      justify-content: flex-end;
    }

    /* Forms */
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
      font-size: 12.5px;
      font-weight: 600;
      color: var(--ink-secondary);
    }
    input[type="text"], input[type="url"], input[type="number"], input[type="date"],
    input[type="time"], input[type="password"], select, textarea {
      width: 100%;
      padding: 8px 11px;
      border: 1px solid var(--border-strong);
      border-radius: var(--r-control);
      font: inherit;
      font-size: 13.5px;
      background: var(--surface);
      color: var(--ink);
      transition: border-color 0.14s, box-shadow 0.14s;
    }
    input[type="file"] {
      padding: 6px 9px;
      border: 1px dashed var(--border-strong);
      border-radius: var(--r-control);
      background: var(--surface-subtle);
      font-size: 12.5px;
    }
    input:focus, select:focus, textarea:focus {
      outline: none;
      border-color: var(--accent);
      box-shadow: 0 0 0 3px rgba(0, 126, 230, 0.14);
    }
    textarea { min-height: 92px; resize: vertical; }
    .check-row {
      display: flex;
      align-items: center;
      gap: 8px;
      padding-top: 22px;
      font-size: 13.5px;
      font-weight: 600;
    }
    .check-row input { width: auto; }

    /* Proposals */
    .proposal-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(360px, 1fr));
      gap: 16px;
    }
    .proposal-card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--r-panel);
      padding: 18px 20px;
      display: flex;
      flex-direction: column;
      gap: 12px;
    }
    .proposal-top {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
    }
    .proposal-card h3 {
      margin: 0;
      font-size: 16px;
      font-weight: 700;
      color: var(--ink);
    }
    .meta-grid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 8px 14px;
      padding: 10px 12px;
      background: var(--surface-subtle);
      border-radius: var(--r-control);
      font-size: 12.5px;
    }
    .meta-k { color: var(--ink-muted); display: block; font-size: 11px; }
    .meta-v { color: var(--ink); font-weight: 600; }
    .proposal-desc {
      margin: 0;
      font-size: 13.5px;
      color: var(--ink-secondary);
      line-height: 1.5;
    }
    .proposal-foot {
      margin-top: auto;
      padding-top: 12px;
      border-top: 1px solid var(--border);
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
    }

    .empty {
      text-align: center;
      padding: 44px 16px;
      color: var(--ink-muted);
      font-size: 14px;
    }

    /* Status & Category Pills */
    .status-bar {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      flex-wrap: wrap;
      margin-bottom: 14px;
    }
    .status-pill {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--r-control);
      padding: 6px 12px;
      font-size: 12.5px;
      font-weight: 600;
      color: var(--ink-secondary);
    }
    .status-dot {
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: #10b981;
      flex-shrink: 0;
    }
    .cat-pills {
      display: flex;
      gap: 6px;
      flex-wrap: wrap;
      margin-bottom: 14px;
    }
    .cat-pill {
      padding: 6px 13px;
      border-radius: 999px;
      font-size: 12.5px;
      font-weight: 600;
      background: #e9eef5;
      color: var(--ink-secondary);
      text-decoration: none;
      transition: background 0.14s, color 0.14s;
    }
    .cat-pill:hover {
      background: #dce4f0;
      color: var(--ink);
      text-decoration: none;
    }
    .cat-pill.active {
      background: var(--rail-bg);
      color: #fff;
    }

    /* Selectable rows & Right Preview Drawer */
    tbody tr.preview-row { cursor: pointer; }
    tbody tr.preview-row.selected { background: #eff6ff; }
    .preview-drawer {
      position: fixed;
      top: 0;
      right: 0;
      width: 370px;
      max-width: 92vw;
      height: 100vh;
      background: var(--surface);
      border-left: 1px solid var(--border);
      box-shadow: -8px 0 30px rgba(15, 23, 42, 0.10);
      z-index: 60;
      display: flex;
      flex-direction: column;
      transform: translateX(100%);
      transition: transform 0.2s cubic-bezier(0.23, 1, 0.32, 1);
    }
    .preview-drawer.open { transform: translateX(0); }
    .preview-head {
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 18px 20px;
      border-bottom: 1px solid var(--border);
    }
    .preview-head h2 {
      margin: 0;
      font-size: 16px;
      font-weight: 700;
    }
    .preview-body {
      padding: 20px;
      overflow-y: auto;
      flex: 1;
    }
    .preview-card {
      border: 1px solid var(--border);
      border-radius: var(--r-panel);
      overflow: hidden;
      background: var(--surface);
    }
    .preview-cover {
      width: 100%;
      aspect-ratio: 16 / 10;
      object-fit: cover;
      background: var(--rail-bg);
      display: block;
    }
    .preview-content {
      padding: 16px 18px 18px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .preview-title {
      margin: 0;
      font-size: 17px;
      font-weight: 700;
      line-height: 1.3;
      color: var(--ink);
    }
    .preview-meta {
      font-size: 13px;
      color: var(--ink-secondary);
      line-height: 1.5;
    }
    .preview-price {
      font-size: 16px;
      font-weight: 700;
      color: var(--ink);
      font-variant-numeric: tabular-nums;
    }
    .preview-desc {
      margin: 6px 0 0;
      padding-top: 12px;
      border-top: 1px solid var(--border);
      font-size: 13px;
      color: var(--ink-secondary);
      line-height: 1.55;
      white-space: pre-line;
    }
    .preview-foot {
      padding: 14px 20px;
      border-top: 1px solid var(--border);
      display: flex;
      gap: 8px;
    }

    @media (max-width: 860px) {
      .app-shell { grid-template-columns: 1fr; }
      .sidebar {
        position: static;
        height: auto;
        padding: 14px 16px;
      }
      .brand { padding-bottom: 12px; margin-bottom: 10px; }
      .nav-label { display: none; }
      .nav-list { flex-direction: row; overflow-x: auto; padding-bottom: 4px; }
      .nav-item { white-space: nowrap; }
      .sidebar-footer { flex-direction: row; padding-top: 10px; }
      .workspace { padding: 20px 16px 40px; }
      .search-box input { width: 190px; }
      .proposal-grid { grid-template-columns: 1fr; }
    }
    """


def _render_shell(
    title: str,
    body: str,
    active_tab: str,
    counts: dict[str, int],
) -> HTMLResponse:
    nav_items = [
        ("events", "Афиша"),
        ("news", "Новости"),
        ("stories", "Сторисы"),
        ("banners", "Баннеры"),
        ("proposals", "Заявки"),
    ]
    nav_html = "".join(
        f'<a class="nav-item {"active" if key == active_tab else ""}" href="/admin?tab={key}">'
        f'{ICONS[key]}<span>{label}</span>'
        f'<span class="nav-count {"has-pending" if key == "proposals" and counts.get(key, 0) > 0 else ""}">'
        f'{counts.get(key, 0)}</span></a>'
        for key, label in nav_items
    )
    return HTMLResponse(
        f"""<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{_esc(title)} — Я-Город</title>
  <link rel="icon" type="image/png" href="/admin/logo.png">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Open+Sans:wght@400;600;700&display=swap" rel="stylesheet">
  <style>{_base_styles()}</style>
</head>
<body>
  <div class="app-shell">
    <aside class="sidebar">
      <a class="brand" href="/admin">
        <img class="brand-logo" src="/admin/logo.png" alt="Я-Город">
        <div>
          <div class="brand-title">Я-Город</div>
          <div class="brand-sub">Ноябрьск · Редакция</div>
        </div>
      </a>
      <div class="nav-label">Разделы</div>
      <nav class="nav-list">{nav_html}</nav>
      <div class="sidebar-footer">
        <form method="post" action="/admin/parser/run" style="margin:0">
          <button class="rail-btn" type="submit">{ICONS["refresh"]}<span>Обновить парсер</span></button>
        </form>
        <a class="rail-btn rail-btn-muted" href="/admin/logout">{ICONS["logout"]}<span>Выйти</span></a>
      </div>
    </aside>
    <main class="workspace">{body}</main>
  </div>
  <aside id="preview-drawer" class="preview-drawer" aria-hidden="true">
    <div class="preview-head">
      <h2>Предпросмотр</h2>
      <button class="btn btn-icon" type="button" onclick="closePreview()" title="Закрыть">{ICONS["x"]}</button>
    </div>
    <div class="preview-body">
      <div class="preview-card">
        <img id="pv-cover" class="preview-cover hidden" src="" alt="">
        <div class="preview-content">
          <div id="pv-badges" style="display:flex;gap:6px;flex-wrap:wrap"></div>
          <h3 id="pv-title" class="preview-title"></h3>
          <div id="pv-meta" class="preview-meta"></div>
          <div id="pv-price" class="preview-price hidden"></div>
          <a id="pv-cta" class="btn btn-primary hidden" href="#" target="_blank" style="width:100%;margin-top:2px">Открыть</a>
          <p id="pv-desc" class="preview-desc"></p>
        </div>
      </div>
    </div>
    <div class="preview-foot">
      <a id="pv-edit" class="btn btn-secondary" href="#" style="flex:1">{ICONS["edit"]}<span>Редактировать</span></a>
    </div>
  </aside>
  <script>
    function toggleComposer(id) {{
      var el = document.getElementById(id);
      if (el) el.classList.toggle('hidden');
    }}
    function closePreview() {{
      var d = document.getElementById('preview-drawer');
      if (d) {{
        d.classList.remove('open');
        d.setAttribute('aria-hidden', 'true');
      }}
      document.querySelectorAll('tr.preview-row.selected').forEach(function(r) {{
        r.classList.remove('selected');
      }});
    }}
    function openPreview(row) {{
      var raw = row.getAttribute('data-preview');
      if (!raw) return;
      var data;
      try {{ data = JSON.parse(raw); }} catch (e) {{ return; }}
      document.querySelectorAll('tr.preview-row.selected').forEach(function(r) {{
        r.classList.remove('selected');
      }});
      row.classList.add('selected');

      var cover = document.getElementById('pv-cover');
      if (data.cover) {{
        cover.src = data.cover;
        cover.classList.remove('hidden');
      }} else {{
        cover.classList.add('hidden');
      }}
      var badges = document.getElementById('pv-badges');
      badges.innerHTML = '';
      (data.badges || []).forEach(function(b) {{
        var span = document.createElement('span');
        span.className = 'badge';
        span.textContent = b;
        badges.appendChild(span);
      }});
      document.getElementById('pv-title').textContent = data.title || '';
      document.getElementById('pv-meta').textContent = data.meta || '';
      var priceEl = document.getElementById('pv-price');
      if (data.price) {{
        priceEl.textContent = data.price;
        priceEl.classList.remove('hidden');
      }} else {{
        priceEl.classList.add('hidden');
      }}
      var cta = document.getElementById('pv-cta');
      if (data.ctaUrl) {{
        cta.href = data.ctaUrl;
        cta.textContent = data.ctaLabel || 'Открыть';
        cta.classList.remove('hidden');
      }} else {{
        cta.classList.add('hidden');
      }}
      document.getElementById('pv-desc').textContent = data.desc || '';
      document.getElementById('pv-edit').href = data.editUrl || '#';

      var drawer = document.getElementById('preview-drawer');
      drawer.classList.add('open');
      drawer.setAttribute('aria-hidden', 'false');
    }}
    document.addEventListener('click', function(ev) {{
      if (ev.target.closest('a, button, form, input')) return;
      var row = ev.target.closest('tr.preview-row');
      if (row) openPreview(row);
    }});
    document.addEventListener('keydown', function(ev) {{
      if (ev.key === 'Escape') closePreview();
    }});
  </script>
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

    def _get_counts(db: Session) -> dict[str, int]:
        auto_stories = db.query(NewsDB).filter(NewsDB.cover_url.isnot(None)).limit(6).count()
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
        mins = max(0, int((datetime.utcnow() - last_dt).total_seconds() // 60))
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

    @router.get("/admin/logo.png")
    def admin_logo():
        return Response(
            content=LOGO_YA_PNG,
            media_type="image/png",
            headers={"Cache-Control": "public, max-age=86400"},
        )

    @router.get("/admin/login-bg.jpg")
    def admin_login_bg():
        return Response(
            content=LOGIN_BG_JPG,
            media_type="image/jpeg",
            headers={"Cache-Control": "public, max-age=86400"},
        )

    @router.get("/admin/login", response_class=HTMLResponse)
    def login_page(error: str = ""):
        err_html = (
            '<div style="background:#fef2f2;border:1px solid #fecaca;color:#b91c1c;'
            'padding:10px 12px;border-radius:8px;margin-bottom:16px;font-size:13px;font-weight:600">'
            'Неверный логин или пароль</div>'
            if error
            else ""
        )
        return HTMLResponse(
            f"""<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Вход — Я-Город</title>
  <link rel="icon" type="image/png" href="/admin/logo.png">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Open+Sans:wght@400;600;700&display=swap" rel="stylesheet">
  <style>
    {_base_styles()}
    .login-layout {{
      display: grid;
      grid-template-columns: minmax(320px, 44%) 1fr;
      min-height: 100vh;
    }}
    .login-brand-pane {{
      background:
        linear-gradient(180deg, rgba(14, 23, 46, 0.56) 0%, rgba(14, 23, 46, 0.34) 44%, rgba(14, 23, 46, 0.88) 100%),
        url('/admin/login-bg.jpg') center center / cover no-repeat;
      background-color: var(--rail-bg);
      color: #fff;
      padding: 48px;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
    }}
    .login-brand-top {{
      display: flex;
      align-items: center;
      gap: 14px;
    }}
    .login-brand-top img {{
      width: 48px;
      height: 48px;
      border-radius: 12px;
      box-shadow: 0 4px 16px rgba(0, 0, 0, 0.35);
    }}
    .login-brand-top h1 {{ margin: 0; font-size: 20px; font-weight: 700; text-shadow: 0 1px 10px rgba(10, 18, 38, 0.45); }}
    .login-brand-top span {{ font-size: 13px; color: rgba(226, 232, 240, 0.9); }}
    .login-copy h2 {{
      margin: 0 0 10px;
      font-size: 28px;
      font-weight: 700;
      letter-spacing: -0.02em;
      line-height: 1.2;
      text-shadow: 0 2px 14px rgba(10, 18, 38, 0.55);
    }}
    .login-copy p {{
      margin: 0;
      color: rgba(241, 245, 249, 0.9);
      font-size: 14.5px;
      max-width: 38ch;
      text-shadow: 0 1px 10px rgba(10, 18, 38, 0.5);
    }}
    .login-foot {{ font-size: 12.5px; color: rgba(203, 213, 225, 0.78); }}
    .login-form-pane {{
      display: grid;
      place-items: center;
      padding: 32px 24px;
      background: var(--canvas);
    }}
    .login-card {{
      width: 100%;
      max-width: 380px;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--r-panel);
      padding: 32px;
      box-shadow: 0 4px 20px rgba(15, 23, 42, 0.05);
    }}
    .login-card h3 {{
      margin: 0 0 4px;
      font-size: 20px;
      font-weight: 700;
    }}
    .login-card .sub {{
      margin: 0 0 22px;
      font-size: 13.5px;
      color: var(--ink-muted);
    }}
    @media (max-width: 820px) {{
      .login-layout {{ grid-template-columns: 1fr; }}
      .login-brand-pane {{ padding: 28px 24px; gap: 20px; }}
      .login-copy h2 {{ font-size: 22px; }}
      .login-foot {{ display: none; }}
    }}
  </style>
</head>
<body>
  <div class="login-layout">
    <section class="login-brand-pane">
      <div class="login-brand-top">
        <img src="/admin/logo.png" alt="Я-Город">
        <div>
          <h1>Я-Город</h1>
          <span>Ноябрьск</span>
        </div>
      </div>
      <div class="login-copy">
        <h2>Панель редакции городского портала</h2>
        <p>Управление афишей мероприятий, новостями, сторисами, баннерами и модерация заявок от организаторов.</p>
      </div>
      <div class="login-foot">2026 · Я-Город · Ноябрьск</div>
    </section>
    <section class="login-form-pane">
      <form class="login-card" method="post" action="/admin/login">
        <h3>Вход в систему</h3>
        <p class="sub">Введите учётные данные редактора</p>
        {err_html}
        <div class="field" style="margin-bottom:14px">
          <label>Логин</label>
          <input type="text" name="username" placeholder="admin" required autofocus>
        </div>
        <div class="field" style="margin-bottom:20px">
          <label>Пароль</label>
          <input type="password" name="password" placeholder="••••••••" required>
        </div>
        <button class="btn btn-primary" style="width:100%;padding:10px" type="submit">Войти</button>
      </form>
    </section>
  </div>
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
        counts = _get_counts(db)
        toast_html = f'<div class="toast">{ICONS["check"]}<span>{_esc(msg)}</span></div>' if msg else ""

        section_html = ""
        if active_tab == "events":
            eq = db.query(EventDB)
            if cat and cat != "all":
                eq = eq.filter(EventDB.category == cat)
            if q.strip():
                like = f"%{q.strip()}%"
                eq = eq.filter(EventDB.title.ilike(like) | EventDB.venue_name.ilike(like))
            events = eq.order_by(EventDB.updated_at.desc()).limit(100).all()
            cat_options = "".join(f'<option value="{_esc(c)}">{_esc(c)}</option>' for c in EVENT_CATEGORIES)
            age_options = "".join(f'<option value="{_esc(a)}">{_esc(a)}</option>' for a in AGE_RATINGS)
            quick_cats = [("all", "Все"), ("Концерт", "Концерты"), ("Спектакль", "Спектакли"), ("Спорт", "Спорт"), ("Выставка", "Выставки"), ("Другое", "Другое")]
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
                    f'<img class="thumb" src="{_esc(proxied_cover)}" alt="">'
                    if proxied_cover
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
                        "cover": proxied_cover,
                        "badges": [e.category, e.age_rating],
                        "title": e.title,
                        "meta": f"{when_label}\n{e.venue_name} · {e.venue_address}",
                        "price": price_label,
                        "ctaUrl": e.ticket_url or "",
                        "ctaLabel": "Купить билет",
                        "desc": (e.description or "")[:600],
                        "editUrl": f"/admin/events/{e.id}/edit",
                    },
                    ensure_ascii=False,
                )
                rows.append(
                    f"<tr class='preview-row' data-preview='{_esc(pv_json)}'>"
                    f"<td style='width:76px'>{thumb}</td>"
                    f"<td><div class='item-title'>{_esc(e.title)}</div>"
                    f"<div class='item-meta'>{_esc(e.venue_name)} · {_esc(e.venue_address)}</div></td>"
                    f"<td><span class='item-meta' style='margin:0;color:var(--ink);font-weight:500;white-space:nowrap;font-variant-numeric:tabular-nums'>{_esc(when_label)}</span></td>"
                    f"<td><span class='badge badge-navy'>{_esc(e.category)}</span> "
                    f"<span class='badge'>{_esc(e.age_rating)}</span></td>"
                    f"<td><span class='price-text'>{_esc(price_label)}</span></td>"
                    f"<td><div class='actions'>"
                    f"<a class='btn btn-icon' title='Редактировать' href='/admin/events/{_esc(e.id)}/edit'>{ICONS['edit']}</a>"
                    f"<form method='post' action='/admin/events/{_esc(e.id)}/delete' style='margin:0' onsubmit=\"return confirm('Удалить мероприятие?')\">"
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
              <div class="status-pill"><span class="status-dot"></span><span>{_esc(status_text)}</span></div>
              <form class="search-form" method="get" action="/admin">
                <input type="hidden" name="tab" value="events">
                <input type="hidden" name="cat" value="{_esc(cat)}">
                <div class="search-box">
                  {ICONS["search"]}
                  <input type="text" name="q" value="{_esc(q)}" placeholder="Поиск по названию или площадке...">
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
                    f'<img class="thumb" src="{_esc(proxied_cover)}" alt="">'
                    if proxied_cover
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
                        "cover": proxied_cover,
                        "badges": [cat_label],
                        "title": n.title,
                        "meta": n.published_at_label,
                        "price": "",
                        "ctaUrl": n.external_url or "",
                        "ctaLabel": "Открыть источник",
                        "desc": (n.content or "")[:700],
                        "editUrl": f"/admin/news/{n.id}/edit",
                    },
                    ensure_ascii=False,
                )
                rows.append(
                    f"<tr class='preview-row' data-preview='{_esc(pv_json)}'>"
                    f"<td style='width:76px'>{thumb}</td>"
                    f"<td><div class='item-title'>{_esc(n.title)}</div>"
                    f"<div class='item-meta'>{_esc(snippet)}</div></td>"
                    f"<td>{cat_badge}<div class='item-meta'>{_esc(n.published_at_label)}</div></td>"
                    f"<td><div class='actions'>"
                    f"<a class='btn btn-icon' title='Редактировать' href='/admin/news/{_esc(n.id)}/edit'>{ICONS['edit']}</a>"
                    f"<form method='post' action='/admin/news/{_esc(n.id)}/delete' style='margin:0' onsubmit=\"return confirm('Удалить новость?')\">"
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
                  <div class="field"><label>URL обложки</label><input type="url" name="cover_url" placeholder="https://..."></div>
                  <div class="field"><label>Загрузить фото</label><input type="file" name="cover_file" accept="image/*"></div>
                  <div class="field"><label>URL видео (опционально)</label><input type="url" name="video_url" placeholder="https://..."></div>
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
                <input type="hidden" name="cat" value="{_esc(cat)}">
                <div class="search-box">
                  {ICONS["search"]}
                  <input type="text" name="q" value="{_esc(q)}" placeholder="Поиск по заголовку...">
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
                    f'<img class="thumb" src="{_esc(proxy_url(s.preview_url))}" alt="">'
                    if s.preview_url
                    else '<div class="thumb"></div>'
                )
                kind = '<span class="badge badge-navy">Видео</span>' if s.is_video else '<span class="badge badge-accent">Фото</span>'
                rows.append(
                    f"<tr>"
                    f"<td style='width:76px'>{thumb}</td>"
                    f"<td><div class='item-title'>{_esc(s.title)}</div>"
                    f"<div class='item-meta'>{_esc((s.description or '')[:100])}</div></td>"
                    f"<td>{kind}</td>"
                    f"<td><div class='actions'>"
                    f"<a class='btn btn-icon' title='Редактировать' href='/admin/stories/{_esc(s.id)}/edit'>{ICONS['edit']}</a>"
                    f"<form method='post' action='/admin/stories/{_esc(s.id)}/delete' style='margin:0' onsubmit=\"return confirm('Удалить сторис?')\">"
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
                    f'<img class="thumb" src="{_esc(proxy_url(n.cover_url))}" alt="">'
                    if n.cover_url
                    else '<div class="thumb"></div>'
                )
                kind = '<span class="badge badge-navy">Видео</span>' if n.video_url else '<span class="badge badge-accent">Фото</span>'
                auto_rows.append(
                    f"<tr>"
                    f"<td style='width:76px'>{thumb}</td>"
                    f"<td><div class='item-title'>{_esc(n.title)}</div>"
                    f"<div class='item-meta'>{_esc(n.published_at_label)}</div></td>"
                    f"<td>{kind}</td>"
                    f"<td><div class='actions'>"
                    f"<a class='btn btn-icon' href='/admin/news/{_esc(n.id)}/edit'>{ICONS['edit']}<span>Редактировать новость</span></a>"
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
                <div class="form-grid">
                  <div class="field"><label>Заголовок *</label><input type="text" name="title" required></div>
                  <div class="field"><label>URL превью</label><input type="url" name="preview_url" placeholder="https://..."></div>
                  <div class="field"><label>Загрузить превью</label><input type="file" name="preview_file" accept="image/*"></div>
                  <div class="field"><label>URL медиа</label><input type="url" name="media_url" placeholder="https://..."></div>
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
                    f'<img class="thumb" src="{_esc(proxy_url(b.image_url))}" alt="">'
                    if b.image_url
                    else '<div class="thumb"></div>'
                )
                link_html = (
                    f"<a class='btn btn-icon' href='{_esc(b.target_url)}' target='_blank'>{ICONS['external']}<span>Открыть</span></a>"
                    if b.target_url
                    else "<span class='item-meta'>—</span>"
                )
                rows.append(
                    f"<tr>"
                    f"<td style='width:76px'>{thumb}</td>"
                    f"<td><div class='item-title'>{_esc(b.title)}</div>"
                    f"<div class='item-meta'>{_esc(b.subtitle)}</div></td>"
                    f"<td>{link_html}</td>"
                    f"<td><div class='actions'>"
                    f"<form method='post' action='/admin/banners/{_esc(b.id)}/delete' style='margin:0' onsubmit=\"return confirm('Удалить баннер?')\">"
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
                <div class="form-grid">
                  <div class="field"><label>Заголовок *</label><input type="text" name="title" required></div>
                  <div class="field"><label>Подзаголовок *</label><input type="text" name="subtitle" required></div>
                  <div class="field"><label>URL картинки</label><input type="url" name="image_url" placeholder="https://..."></div>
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
                created_str = p.created_at.strftime("%d.%m.%Y, %H:%M") if p.created_at else ""
                files_links = "".join(
                    f'<a class="btn btn-secondary btn-sm" href="/admin/proposals/file/{_esc(os.path.basename(f))}" target="_blank">'
                    f'{ICONS["external"]}<span>{_esc(os.path.basename(f))}</span></a> '
                    for f in (p.file_urls or [])
                )
                cards.append(
                    f"<article class='proposal-card'>"
                    f"<div class='proposal-top'>"
                    f"<span class='badge badge-accent'>{_esc(category_p)}</span>"
                    f"<span class='item-meta' style='margin:0'>{_esc(created_str)}</span></div>"
                    f"<h3>{_esc(title_p)}</h3>"
                    f"<div class='meta-grid'>"
                    f"<div><span class='meta-k'>Организатор</span><span class='meta-v'>{_esc(organizer)}</span></div>"
                    f"<div><span class='meta-k'>Дата и время</span><span class='meta-v'>{_esc(when_str)}</span></div>"
                    f"<div><span class='meta-k'>Стоимость</span><span class='meta-v'>{_esc(price_p)}</span></div>"
                    f"<div><span class='meta-k'>Адрес</span><span class='meta-v'>{_esc(address_p)}</span></div>"
                    f"<div style='grid-column:1/-1'><span class='meta-k'>Контактное лицо</span>"
                    f"<span class='meta-v'>{_esc(contact)} · {_esc(phone)}</span></div>"
                    f"</div>"
                    f"<p class='proposal-desc'>{_esc(desc_p[:280])}</p>"
                    f"{f'<div style=\"display:flex;gap:6px;flex-wrap:wrap\">{files_links}</div>' if files_links else ''}"
                    f"<div class='proposal-foot'>"
                    f"<form method='post' action='/admin/proposals/{_esc(p.id)}/approve' style='margin:0'>"
                    f"<button class='btn btn-success btn-sm' type='submit'>{ICONS['check']}<span>Одобрить в афишу</span></button></form>"
                    f"<form method='post' action='/admin/proposals/{_esc(p.id)}/reject' style='margin:0'>"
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
        return _render_shell(titles[active_tab], section_html, active_tab, counts)

    @router.get("/admin/news/{item_id}/edit", response_class=HTMLResponse)
    def edit_news_page(item_id: str, request: Request, db: Session = Depends(get_db)):
        if not _is_authed(request):
            return RedirectResponse("/admin/login", status_code=303)
        item = db.query(NewsDB).filter(NewsDB.id == item_id).first()
        if not item:
            raise HTTPException(status_code=404, detail="Новость не найдена")

        cover_preview = (
            f'<div style="margin-bottom:16px"><img src="{_esc(proxy_url(item.cover_url))}" '
            f'style="max-height:180px;border-radius:10px;border:1px solid var(--border)" alt=""></div>'
            if item.cover_url
            else ""
        )
        body = f"""
        <div style="margin-bottom:16px">
          <a class="btn btn-secondary btn-sm" href="/admin?tab=news">{ICONS["back"]}<span>Назад к новостям</span></a>
        </div>
        <div class="page-head">
          <div>
            <h1>Редактирование новости</h1>
            <p class="page-sub">ID: {_esc(item.id)}</p>
          </div>
        </div>
        <div class="composer">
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
                <label>Дата и время публикации</label>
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
                <label>Загрузить новую обложку</label>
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
            <div style="margin-top:18px;display:flex;gap:8px">
              <button class="btn btn-primary" type="submit">Сохранить изменения</button>
              <a class="btn btn-secondary" href="/admin?tab=news">Отмена</a>
            </div>
          </form>
        </div>
        """
        return _render_shell("Редактирование новости", body, "news", _get_counts(db))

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
            f'<div style="margin-bottom:16px"><img src="{_esc(proxy_url(item.cover_url))}" '
            f'style="max-height:180px;border-radius:10px;border:1px solid var(--border)" alt=""></div>'
            if item.cover_url
            else ""
        )
        body = f"""
        <div style="margin-bottom:16px">
          <a class="btn btn-secondary btn-sm" href="/admin?tab=events">{ICONS["back"]}<span>Назад к афише</span></a>
        </div>
        <div class="page-head">
          <div>
            <h1>Редактирование мероприятия</h1>
            <p class="page-sub">ID: {_esc(item.id)}</p>
          </div>
        </div>
        <div class="composer">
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
            <div style="margin-top:18px;display:flex;gap:8px">
              <button class="btn btn-primary" type="submit">Сохранить изменения</button>
              <a class="btn btn-secondary" href="/admin?tab=events">Отмена</a>
            </div>
          </form>
        </div>
        """
        return _render_shell("Редактирование мероприятия", body, "events", _get_counts(db))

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
          <a class="btn btn-secondary btn-sm" href="/admin?tab=stories">{ICONS["back"]}<span>Назад к сторисам</span></a>
        </div>
        <div class="page-head">
          <div>
            <h1>Редактирование сториса</h1>
            <p class="page-sub">ID: {_esc(item.id)}</p>
          </div>
        </div>
        <div class="composer">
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
            <div style="margin-top:18px;display:flex;gap:8px">
              <button class="btn btn-primary" type="submit">Сохранить изменения</button>
              <a class="btn btn-secondary" href="/admin?tab=stories">Отмена</a>
            </div>
          </form>
        </div>
        """
        return _render_shell("Редактирование сториса", body, "stories", _get_counts(db))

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
