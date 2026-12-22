import html

from fastapi.responses import HTMLResponse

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


def esc(val: object) -> str:
    return html.escape("" if val is None else str(val), quote=True)


def base_styles() -> str:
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
    .brand-title { font-size: 15px; font-weight: 700; color: #fff; line-height: 1.2; }
    .brand-sub { font-size: 12px; color: #94a3b8; margin-top: 2px; }
    .nav-label {
      font-size: 11px;
      font-weight: 600;
      color: #64748b;
      padding: 0 10px 8px;
      letter-spacing: 0.04em;
    }
    .nav-list { display: flex; flex-direction: column; gap: 2px; flex: 1; }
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
    .nav-item:hover { background: var(--rail-hover); color: #fff; text-decoration: none; }
    .nav-item.active { background: var(--accent); color: #fff; }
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
    .nav-item.active .nav-count { background: rgba(255, 255, 255, 0.22); color: #fff; }
    .nav-count.has-pending { background: var(--accent); color: #fff; }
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
    .rail-btn:hover { background: var(--rail-hover); color: #fff; text-decoration: none; }
    .rail-btn-muted { border-color: transparent; background: transparent; color: #94a3b8; }
    .rail-btn-muted:hover { color: #fff; }

    /* Main Workspace */
    .workspace { padding: 28px 36px 56px; width: 100%; min-width: 0; }
    .page-head {
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 16px;
      flex-wrap: wrap;
      margin-bottom: 20px;
    }
    .page-head h1 { margin: 0; font-size: 24px; font-weight: 700; letter-spacing: -0.02em; color: var(--ink); }
    .page-sub { margin: 4px 0 0; font-size: 13.5px; color: var(--ink-muted); }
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
    .toast-error {
      background: var(--danger-soft);
      border-color: #fecaca;
      color: var(--danger);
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
    .btn-primary { background: var(--accent); color: #fff; }
    .btn-primary:hover { background: var(--accent-hover); }
    .btn-secondary { background: var(--surface); color: var(--ink); border-color: var(--border-strong); }
    .btn-secondary:hover { background: var(--surface-subtle); }
    .btn-success { background: var(--success); color: #fff; }
    .btn-success:hover { background: #065f46; }
    .btn-danger-ghost { background: transparent; color: var(--danger); border-color: #fecaca; }
    .btn-danger-ghost:hover { background: var(--danger-soft); }
    .btn-sm { padding: 6px 10px; font-size: 12.5px; }
    .btn-icon { padding: 6px 8px; color: var(--ink-secondary); background: transparent; border-color: var(--border); }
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
    .composer-head h2 { margin: 0; font-size: 15.5px; font-weight: 700; }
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
    .segmented { display: inline-flex; background: #e9eef5; padding: 3px; border-radius: var(--r-control); gap: 2px; }
    .seg-link { padding: 5px 12px; border-radius: 6px; font-size: 12.5px; font-weight: 600; color: var(--ink-secondary); text-decoration: none; }
    .seg-link:hover { color: var(--ink); text-decoration: none; }
    .seg-link.active { background: var(--surface); color: var(--ink); box-shadow: 0 1px 2px rgba(15, 23, 42, 0.08); }
    .search-form { display: flex; align-items: center; gap: 8px; }
    .search-box { position: relative; display: flex; align-items: center; }
    .search-box svg { position: absolute; left: 10px; color: var(--ink-muted); pointer-events: none; }
    .search-box input { padding-left: 32px; width: 300px; }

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
    .panel-head h2 { margin: 0; font-size: 14.5px; font-weight: 700; color: var(--ink); }
    .table-wrap { overflow-x: auto; }
    table { width: 100%; border-collapse: collapse; }
    th {
      text-align: left;
      font-size: 11.5px;
      font-weight: 600;
      color: var(--ink-muted);
      padding: 10px 16px;
      border-bottom: 1px solid var(--border);
      background: var(--surface-subtle);
    }
    td { padding: 12px 16px; border-bottom: 1px solid #f1f5f9; vertical-align: middle; }
    tbody tr:hover { background: #fafcff; }
    tr:last-child td { border-bottom: 0; }
    .item-title { font-weight: 600; color: var(--ink); line-height: 1.35; }
    .item-meta { font-size: 12.5px; color: var(--ink-muted); margin-top: 2px; }
    .thumb { width: 60px; height: 42px; border-radius: var(--r-control); object-fit: cover; background: #e2e8f0; display: block; }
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
    .badge-accent { background: var(--accent-soft); color: var(--accent-hover); }
    .badge-navy { background: #1e293b; color: #f8fafc; }
    .price-text { font-weight: 600; font-variant-numeric: tabular-nums; color: var(--ink); white-space: nowrap; }
    .actions { display: flex; gap: 6px; align-items: center; justify-content: flex-end; }

    /* Forms */
    .form-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 14px; }
    .field { display: flex; flex-direction: column; gap: 5px; }
    .field.full { grid-column: 1 / -1; }
    .field label { font-size: 12.5px; font-weight: 600; color: var(--ink-secondary); }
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
    .check-row { display: flex; align-items: center; gap: 8px; padding-top: 22px; font-size: 13.5px; font-weight: 600; }
    .check-row input { width: auto; }

    /* Proposals */
    .proposal-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(360px, 1fr)); gap: 16px; }
    .proposal-card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--r-panel);
      padding: 18px 20px;
      display: flex;
      flex-direction: column;
      gap: 12px;
    }
    .proposal-top { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
    .proposal-card h3 { margin: 0; font-size: 16px; font-weight: 700; color: var(--ink); }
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
    .proposal-desc { margin: 0; font-size: 13.5px; color: var(--ink-secondary); line-height: 1.5; }
    .proposal-foot {
      margin-top: auto;
      padding-top: 12px;
      border-top: 1px solid var(--border);
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
    }
    .empty { text-align: center; padding: 44px 16px; color: var(--ink-muted); font-size: 14px; }

    /* Status & Category Pills */
    .status-bar { display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; margin-bottom: 14px; }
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
    .status-dot { width: 8px; height: 8px; border-radius: 50%; background: #10b981; flex-shrink: 0; }
    .cat-pills { display: flex; gap: 6px; flex-wrap: wrap; margin-bottom: 14px; }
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
    .cat-pill:hover { background: #dce4f0; color: var(--ink); text-decoration: none; }
    .cat-pill.active { background: var(--rail-bg); color: #fff; }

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
    .preview-head { display: flex; justify-content: space-between; align-items: center; padding: 18px 20px; border-bottom: 1px solid var(--border); }
    .preview-head h2 { margin: 0; font-size: 16px; font-weight: 700; }
    .preview-body { padding: 20px; overflow-y: auto; flex: 1; }
    .preview-card { border: 1px solid var(--border); border-radius: var(--r-panel); overflow: hidden; background: var(--surface); }
    .preview-cover { width: 100%; aspect-ratio: 16 / 10; object-fit: cover; background: var(--rail-bg); display: block; }
    .preview-content { padding: 16px 18px 18px; display: flex; flex-direction: column; gap: 10px; }
    .preview-title { margin: 0; font-size: 17px; font-weight: 700; line-height: 1.3; color: var(--ink); }
    .preview-meta { font-size: 13px; color: var(--ink-secondary); line-height: 1.5; }
    .preview-price { font-size: 16px; font-weight: 700; color: var(--ink); font-variant-numeric: tabular-nums; }
    .preview-desc {
      margin: 6px 0 0;
      padding-top: 12px;
      border-top: 1px solid var(--border);
      font-size: 13px;
      color: var(--ink-secondary);
      line-height: 1.55;
      white-space: pre-line;
    }
    .preview-foot { padding: 14px 20px; border-top: 1px solid var(--border); display: flex; gap: 8px; }

    @media (max-width: 860px) {
      .app-shell { grid-template-columns: 1fr; }
      .sidebar { position: static; height: auto; padding: 14px 16px; }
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


def render_shell(
    title: str,
    body: str,
    active_tab: str,
    counts: dict[str, int],
    csrf_token: str,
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
  <title>{esc(title)} — Я-Город</title>
  <link rel="icon" type="image/png" href="/admin/logo.png">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Open+Sans:wght@400;600;700&display=swap" rel="stylesheet">
  <style>{base_styles()}</style>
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
          <input type="hidden" name="csrf_token" value="{esc(csrf_token)}">
          <button class="rail-btn" type="submit">{ICONS["refresh"]}<span>Обновить парсер</span></button>
        </form>
        <form method="post" action="/admin/logout" style="margin:0">
          <input type="hidden" name="csrf_token" value="{esc(csrf_token)}">
          <button class="rail-btn rail-btn-muted" type="submit">{ICONS["logout"]}<span>Выйти</span></button>
        </form>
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
          <a id="pv-cta" class="btn btn-primary hidden" href="#" target="_blank" rel="noopener noreferrer" style="width:100%;margin-top:2px">Открыть</a>
          <p id="pv-desc" class="preview-desc"></p>
        </div>
      </div>
    </div>
    <div class="preview-foot">
      <a id="pv-edit" class="btn btn-secondary" href="#" style="flex:1">{ICONS["edit"]}<span>Редактировать</span></a>
    </div>
  </aside>
  <script>
    function isSafeUrl(u) {{
      if (typeof u !== 'string' || !u) return false;
      return /^https?:\\/\\//i.test(u) || (u.startsWith('/') && !u.startsWith('//'));
    }}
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
      if (isSafeUrl(data.cover)) {{
        cover.src = data.cover;
        cover.classList.remove('hidden');
      }} else {{
        cover.src = '';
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
      if (isSafeUrl(data.ctaUrl)) {{
        cta.href = data.ctaUrl;
        cta.textContent = data.ctaLabel || 'Открыть';
        cta.classList.remove('hidden');
      }} else {{
        cta.href = '#';
        cta.classList.add('hidden');
      }}
      document.getElementById('pv-desc').textContent = data.desc || '';
      document.getElementById('pv-edit').href = isSafeUrl(data.editUrl) ? data.editUrl : '#';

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


def render_login_page(error_message: str = "") -> HTMLResponse:
    err_html = (
        '<div style="background:#fef2f2;border:1px solid #fecaca;color:#b91c1c;'
        'padding:10px 12px;border-radius:8px;margin-bottom:16px;font-size:13px;font-weight:600">'
        f'{esc(error_message)}</div>'
        if error_message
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
    {base_styles()}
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
    .login-brand-top {{ display: flex; align-items: center; gap: 14px; }}
    .login-brand-top img {{ width: 48px; height: 48px; border-radius: 12px; box-shadow: 0 4px 16px rgba(0, 0, 0, 0.35); }}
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
    .login-form-pane {{ display: grid; place-items: center; padding: 32px 24px; background: var(--canvas); }}
    .login-card {{
      width: 100%;
      max-width: 380px;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--r-panel);
      padding: 32px;
      box-shadow: 0 4px 20px rgba(15, 23, 42, 0.05);
    }}
    .login-card h3 {{ margin: 0 0 4px; font-size: 20px; font-weight: 700; }}
    .login-card .sub {{ margin: 0 0 22px; font-size: 13.5px; color: var(--ink-muted); }}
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
