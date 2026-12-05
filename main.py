<!DOCTYPE html>
<html lang="uz">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <title>Katalog</title>
    <script src="https://telegram.org"></script>
    <style>
        :root {
            --bg-dark: #090710;
            --surface: #130f22;
            --surface-light: #1c1633;
            --purple: #b366ff;
            --purple-soft: rgba(179, 102, 255, 0.14);
            --text: #f5ebff;
            --muted: #9b8cb0;
            --border: #2a2047;
        }
        * { box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
        body { background: var(--bg-dark); color: var(--text); overflow-x: hidden; padding-bottom: 75px; }

        /* O'rtadagi kirish eshigi ekrani */
        .gate-screen {
            position: fixed; inset: 0; background: var(--bg-dark); z-index: 999;
            display: none; flex-direction: column; align-items: center; justify-content: center;
            padding: 24px; text-align: center;
        }
        .gate-box {
            background: var(--surface); border: 1px solid var(--purple); border-radius: 20px;
            padding: 28px 22px; max-width: 340px; width: 100%;
            box-shadow: 0 0 30px rgba(179, 102, 255, 0.2);
        }
        .gate-title { font-size: 20px; font-weight: 800; color: var(--purple); margin-bottom: 10px; }
        .gate-desc { font-size: 13px; color: var(--muted); margin-bottom: 20px; line-height: 1.4; }
        .gate-btn {
            background: var(--purple); color: #090710; font-weight: 800; font-size: 15px;
            border: none; padding: 13px 20px; border-radius: 12px; width: 100%; cursor: pointer;
        }

        .topbar {
            display: flex; justify-content: space-between; align-items: center;
            padding: 12px 16px; background: #0e0b1a; border-bottom: 1px solid var(--border);
            position: sticky; top: 0; z-index: 100;
        }
        .logo { font-size: 18px; font-weight: 800; color: var(--purple); letter-spacing: 0.6px; }
        .top-actions { display: flex; align-items: center; gap: 8px; }
        .role-pill {
            padding: 4px 11px; border-radius: 20px; font-size: 12px; font-weight: 700;
            background: var(--purple-soft); color: var(--purple); border: 1px solid var(--purple);
        }
        .leave-btn {
            background: #2e1120; color: #ff6b8b; border: 1px solid #591c38;
            padding: 4px 9px; border-radius: 8px; font-size: 11px; font-weight: 600; cursor: pointer;
        }

        .nav-tabs {
            display: flex; background: #0e0b1a; border-bottom: 1px solid var(--border);
            position: sticky; top: 49px; z-index: 99;
        }
        .nav-item {
            flex: 1; text-align: center; padding: 11px 4px; font-size: 13px; font-weight: 600;
            color: var(--muted); cursor: pointer; border-bottom: 3px solid transparent; transition: 0.2s;
        }
        .nav-item.active { color: var(--purple); border-bottom-color: var(--purple); background: var(--purple-soft); }

        .slider-track { display: flex; width: 500%; transition: transform 0.28s cubic-bezier(0.25, 0.8, 0.25, 1); }
        .tab-pane { width: 20%; padding: 12px; min-height: calc(100vh - 140px); }

        .filter-box { margin-bottom: 12px; display: flex; flex-direction: column; gap: 8px; }
        .search-input {
            width: 100%; padding: 9px 12px; border-radius: 10px; border: 1px solid var(--border);
            background: var(--surface); color: var(--text); font-size: 13px; outline: none;
        }
        .genres-row { display: flex; gap: 6px; overflow-x: auto; padding-bottom: 2px; }
        .genres-row::-webkit-scrollbar { display: none; }
        .genre-chip {
            padding: 5px 11px; border-radius: 16px; font-size: 11px; font-weight: 600;
            background: var(--surface); color: var(--muted); border: 1px solid var(--border);
            white-space: nowrap; cursor: pointer;
        }
        .genre-chip.active { background: var(--purple); color: #090710; border-color: var(--purple); }

        .cards-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; }
        .card {
            background: var(--surface); border: 1px solid var(--border); border-radius: 12px;
            overflow: hidden; display: flex; flex-direction: column; position: relative;
        }
        .card-cover { width: 100%; height: 175px; object-fit: cover; cursor: pointer; background: var(--surface-light); }
        .fav-btn {
            position: absolute; top: 8px; right: 8px; background: rgba(9, 7, 16, 0.75);
            border: 1px solid var(--purple); border-radius: 50%; width: 30px; height: 30px;
            display: flex; align-items: center; justify-content: center; font-size: 14px; cursor: pointer;
        }
        .card-info { padding: 9px; flex: 1; display: flex; flex-direction: column; justify-content: space-between; }
        .card-genre { font-size: 10px; color: var(--purple); font-weight: 700; text-transform: uppercase; margin-bottom: 2px; }
        .card-title { font-size: 14px; font-weight: 700; color: #fff; cursor: pointer; margin-bottom: 4px; }
        .card-desc { font-size: 11px; color: var(--muted); display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
        .btn-danger-sm {
            margin-top: 7px; background: #381122; color: #ff6b8b; border: none;
            padding: 5px; border-radius: 6px; font-size: 11px; cursor: pointer; width: 100%;
        }

        .pinned-banner {
            background: linear-gradient(90deg, #21123d, #150d29); border-left: 4px solid var(--purple);
            padding: 10px 12px; border-radius: 8px; font-size: 12px; margin-bottom: 10px;
            display: flex; justify-content: space-between; align-items: center; gap: 8px;
        }
        .chat-stream { display: flex; flex-direction: column; gap: 9px; max-height: 54vh; overflow-y: auto; padding-bottom: 8px; }
        .bubble {
            background: var(--surface); border: 1px solid var(--border); padding: 9px 12px;
            border-radius: 12px; max-width: 86%;
        }
        .bubble.mine { align-self: flex-end; background: #221540; border-color: var(--purple); }
        .bubble-top { display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 3px; }
        .bubble-name { font-size: 12px; font-weight: 700; color: var(--purple); }
        .bubble-badge { font-size: 10px; padding: 1px 6px; border-radius: 6px; background: var(--purple-soft); color: #e2c2ff; }
        .bubble-text { font-size: 13px; line-height: 1.35; word-break: break-word; }
        .bubble-media { max-width: 100%; border-radius: 8px; margin-top: 6px; max-height: 200px; }
        .edit-tag { font-size: 10px; color: var(--muted); cursor: pointer; margin-top: 4px; display: inline-block; }

        .stickers-strip { display: flex; gap: 6px; overflow-x: auto; padding: 6px 0; }
        .sticker-item {
            background: var(--surface); border: 1px solid var(--border); border-radius: 8px;
            padding: 4px 9px; font-size: 18px; cursor: pointer;
        }
        .chat-controls { display: flex; gap: 6px; align-items: center; margin-top: 4px; }
        .btn-purple {
            background: var(--purple); color: #090710; font-weight: 700; border: none;
            padding: 9px 14px; border-radius: 10px; font-size: 13px; cursor: pointer; white-space: nowrap;
        }

        .floating-bar { position: fixed; bottom: 14px; right: 14px; display: flex; gap: 8px; z-index: 150; }

        .modal-bg {
            display: none; position: fixed; inset: 0; background: rgba(0, 0, 0, 0.85);
            z-index: 200; align-items: center; justify-content: center; padding: 14px;
        }
        .modal-card {
            background: #130e24; border: 1px solid var(--purple); border-radius: 16px;
            padding: 16px; width: 100%; max-width: 420px; max-height: 85vh; overflow-y: auto;
            display: flex; flex-direction: column; gap: 10px;
        }
        input, select, textarea {
            background: var(--surface-light); border: 1px solid var(--border); color: #fff;
            padding: 9px 11px; border-radius: 9px; font-size: 13px; width: 100%; outline: none;
        }
        .ep-box {
            background: var(--surface-light); border: 1px solid var(--border); border-radius: 10px;
            padding: 10px; display: flex; flex-direction: column; gap: 6px;
        }
        .user-item {
            display: flex; justify-content: space-between; align-items: center;
            padding: 8px 0; border-bottom: 1px solid var(--border); font-size: 12px;
        }
        .log-item {
            font-size: 11px; padding: 6px 8px; background: var(--surface-light);
            border-radius: 8px; display: flex; justify-content: space-between;
        }
    </style>
</head>
<body>

    <div class="gate-screen" id="gateScreen">
        <div class="gate-box">
            <div class="gate-title" id="gateTitle">✦ Xush kelibsiz!</div>
            <div class="gate-desc" id="gateDesc">Anime, Drama va Manhwa katalogiga qo'shilish uchun pastdagi tugmani bosing.</div>
            <button class="gate-btn" id="gateBtn" onclick="enterCatalog()">Asosiy katalogga kirish</button>
        </div>
    </div>

    <div class="topbar">
        <div class="logo">✦ KATALOG</div>
        <div class="top-actions">
            <div class="role-pill" id="userRoleBadge">Yuklanmoqda...</div>
            <button class="leave-btn" id="leaveBtn" style="display:none;" onclick="leaveCatalog()">Katalogdan chiqish</button>
        </div>
    </div>

    <div class="nav-tabs">
        <div class="nav-item active" onclick="goTab(0)">Anime</div>
        <div class="nav-item" onclick="goTab(1)">Drama</div>
