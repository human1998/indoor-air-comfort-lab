#!/usr/bin/env python3
"""REQ-19: 移动端响应式适配 — 侧边栏抽屉 + 汉堡菜单 + 触控友好"""

HTML_PATH = "web/v2-comfort/v2.0-alpha.html"

with open(HTML_PATH, "r", encoding="utf-8") as f:
    html = f.read()

modified = html

# ──────────────────────────────────────────────
# 1. Title & meta update
# ──────────────────────────────────────────────
modified = modified.replace(
    'v2.4 (综合舒适度评分)',
    'v2.5 (移动端响应式)'
)
modified = modified.replace(
    '功能：综合舒适度评分(0-100) + 场景预设库(8场景) + 多粒径颗粒物(PM1.0/2.5/10) + 沉降热力图 + 再悬浮',
    '功能：移动端响应式 + 综合舒适度评分 + 场景预设库 + 多粒径颗粒物 + 沉降热力图 + 再悬浮'
)
modified = modified.replace(
    '>室内空气动力学沙盘 v2.4 · 综合舒适度评分</title>',
    '>室内空气动力学沙盘 v2.5 · 移动端响应式</title>'
)

# ──────────────────────────────────────────────
# 2. Replace sidebar <aside> to add transition classes + hamburger
# ──────────────────────────────────────────────
old_aside = '''    <aside class="w-96 bg-slate-900 border-r border-slate-800 flex flex-col h-full z-10 shadow-2xl shrink-0">'''

new_aside = '''    <!-- 移动端汉堡菜单按钮 -->
    <button id="mobileMenuBtn" onclick="toggleMobileSidebar()" class="hidden fixed top-4 left-4 z-50 w-11 h-11 bg-slate-800/90 backdrop-blur border border-slate-700 rounded-xl items-center justify-center shadow-lg pointer-events-auto transition-all active:scale-95" aria-label="菜单">
        <svg id="menuIconOpen" width="20" height="16" viewBox="0 0 20 16" fill="none"><rect y="0" width="20" height="2.5" rx="1" fill="#94a3b8"/><rect y="6.75" width="20" height="2.5" rx="1" fill="#94a3b8"/><rect y="13.5" width="20" height="2.5" rx="1" fill="#94a3b8"/></svg>
        <svg id="menuIconClose" width="18" height="18" viewBox="0 0 18 18" fill="none" class="hidden"><path d="M1.5 1.5L16.5 16.5M16.5 1.5L1.5 16.5" stroke="#94a3b8" stroke-width="2.5" stroke-linecap="round"/></svg>
    </button>

    <!-- 移动端遮罩 -->
    <div id="mobileOverlay" onclick="toggleMobileSidebar()" class="hidden fixed inset-0 bg-black/60 backdrop-blur-sm z-40"></div>

    <aside id="mainSidebar" class="w-96 bg-slate-900 border-r border-slate-800 flex flex-col h-full z-10 shadow-2xl shrink-0 mobile-sidebar">'''

modified = modified.replace(old_aside, new_aside, 1)

# ──────────────────────────────────────────────
# 3. Replace main area to add class for canvas ref
# ──────────────────────────────────────────────
old_main = '''    <main class="flex-1 relative bg-slate-950 flex flex-col items-center justify-center p-4">'''

new_main = '''    <main id="mainCanvasArea" class="flex-1 relative bg-slate-950 flex flex-col items-center justify-center p-4">'''

modified = modified.replace(old_main, new_main, 1)

# ──────────────────────────────────────────────
# 4. Meta viewport update (add user-scalable)
# ──────────────────────────────────────────────
old_viewport = '<meta name="viewport" content="width=device-width, initial-scale=1.0">'
new_viewport = '<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=2.0, user-scalable=yes">'
modified = modified.replace(old_viewport, new_viewport, 1)

# ──────────────────────────────────────────────
# 5. Replace CSS style block with responsive version
# ──────────────────────────────────────────────
old_style = '''    <style>
        ::-webkit-scrollbar {
            width: 6px;
        }
        ::-webkit-scrollbar-track {
            background: #1e293b;
        }
        ::-webkit-scrollbar-thumb {
            background: #475569;
            border-radius: 3px;
        }
        ::-webkit-scrollbar-thumb:hover {
            background: #64748b;
        }
    </style>'''

new_style = '''    <style>
        ::-webkit-scrollbar { width: 6px; }
        ::-webkit-scrollbar-track { background: #1e293b; }
        ::-webkit-scrollbar-thumb { background: #475569; border-radius: 3px; }
        ::-webkit-scrollbar-thumb:hover { background: #64748b; }

        /* ── 移动端响应式 (REQ-19) ── */
        @media (max-width: 767px) {
            /* 汉堡菜单按钮显示 */
            #mobileMenuBtn { display: flex !important; }
            #mobileOverlay { display: none; }

            /* 侧边栏 → 左侧滑出抽屉 */
            #mainSidebar.mobile-sidebar {
                position: fixed !important;
                top: 0; left: 0; bottom: 0;
                width: 85vw !important;
                max-width: 340px !important;
                transform: translateX(-100%);
                transition: transform 0.3s cubic-bezier(0.4, 0, 0.2, 1);
                z-index: 45;
                box-shadow: 4px 0 20px rgba(0,0,0,0.5);
            }
            #mainSidebar.mobile-sidebar.open {
                transform: translateX(0);
            }
            #mobileOverlay.open { display: block !important; }

            /* Canvas 区域全宽 */
            #mainCanvasArea { padding: 0.5rem !important; }

            /* 舒适度仪表盘缩放到手机大小 */
            #comfortGauge { top: 3rem !important; left: 50% !important; transform: translateX(-50%) scale(0.74) !important; transform-origin: top center !important; }

            /* HUD 网格：2 列 */
            #mainCanvasArea > .grid {
                grid-template-columns: repeat(2, 1fr) !important;
                gap: 0.25rem !important;
                top: 0.5rem !important; left: 0.5rem !important; right: 0.5rem !important;
            }
            #mainCanvasArea > .grid .text-2xl { font-size: 0.95rem !important; }
            #mainCanvasArea > .grid .text-xs, #mainCanvasArea > .grid .text-\[10px\] { font-size: 0.6rem !important; }
            #mainCanvasArea > .grid .p-2\.5 { padding: 0.4rem !important; }
            #mainCanvasArea > .grid .rounded-xl { border-radius: 0.5rem !important; }

            /* 建议面板 → 底部居中 */
            #suggestionPanel {
                bottom: 0.5rem !important; right: 0.5rem !important; left: 0.5rem !important;
                width: auto !important; max-width: 100% !important;
                padding: 0.5rem !important; border-radius: 0.75rem !important;
                font-size: 0.65rem !important;
            }
            #suggestionPanel h3 { font-size: 0.65rem !important; }
            #suggestionPanel .text-xs { font-size: 0.6rem !important; }
            #suggScoreBar { padding-bottom: 0.25rem !important; gap: 0.5rem !important; }
            #suggScoreCircle { width: 2rem !important; height: 2rem !important; font-size: 0.75rem !important; }

            /* 时间控制器缩小 */
            #simClockDisplay { font-size: 0.9rem !important; }

            /* 侧边栏内部滚动优化 */
            #mainSidebar.mobile-sidebar .overflow-y-auto {
                -webkit-overflow-scrolling: touch;
            }

            /* 所有按钮增大触控区域 */
            button, .cursor-pointer, input[type="range"] {
                min-height: 36px;
            }
            input[type="range"] {
                height: 36px;
                margin: 0;
            }
        }

        /* 平板设备 (768-1024px) */
        @media (min-width: 768px) and (max-width: 1024px) {
            #mainSidebar.mobile-sidebar { width: 18rem !important; }
            #mainSidebar.mobile-sidebar h1 { font-size: 0.95rem !important; }
            #mainSidebar.mobile-sidebar h2 { font-size: 0.65rem !important; }
            #mainSidebar.mobile-sidebar button { font-size: 0.6rem !important; padding: 0.35rem 0.5rem !important; }
            #mainCanvasArea > .grid { grid-template-columns: repeat(3, 1fr) !important; gap: 0.35rem !important; }
            #comfortGauge { transform: translateX(-50%) scale(0.8) !important; }
        }

        @media (min-width: 1025px) {
            /* 桌面端不显示汉堡菜单 */
            #mobileMenuBtn { display: none !important; }
            #mobileOverlay { display: none !important; }
            #mainSidebar.mobile-sidebar { transform: none !important; }
        }
    </style>'''

modified = modified.replace(old_style, new_style, 1)

# ──────────────────────────────────────────────
# 6. Add toggleMobileSidebar JS function (before initDataManagement)
# ──────────────────────────────────────────────
old_init_data_mgmt = '        function initDataManagement() {'

new_toggle_fn = '''        // ==================== REQ-19: 移动端侧边栏切换 ====================
        function toggleMobileSidebar() {
            const sidebar = document.getElementById('mainSidebar');
            const overlay = document.getElementById('mobileOverlay');
            const openIcon = document.getElementById('menuIconOpen');
            const closeIcon = document.getElementById('menuIconClose');
            if (!sidebar || !overlay) return;
            const isOpen = sidebar.classList.contains('open');
            if (isOpen) {
                sidebar.classList.remove('open');
                overlay.classList.remove('open');
                if (openIcon) openIcon.classList.remove('hidden');
                if (closeIcon) closeIcon.classList.add('hidden');
            } else {
                sidebar.classList.add('open');
                overlay.classList.add('open');
                if (openIcon) openIcon.classList.add('hidden');
                if (closeIcon) closeIcon.classList.remove('hidden');
            }
        }

        function initDataManagement() {'''

modified = modified.replace(old_init_data_mgmt, new_toggle_fn, 1)

# ──────────────────────────────────────────────
# 7. Update header line for v2.5
# ──────────────────────────────────────────────
modified = modified.replace(
    '<h1 class="text-lg font-bold text-white tracking-tight">\n                室内空气动力学沙盘 v2.4 · 综合舒适度评分\n            </h1>',
    '<h1 class="text-lg font-bold text-white tracking-tight">\n                室内空气动力学沙盘 v2.5 · 移动端响应式\n            </h1>'
)
modified = modified.replace(
    '<p class="text-xs text-slate-400 mt-1">综合舒适度评分 · 预设场景库 · 多粒径颗粒物</p>',
    '<p class="text-xs text-slate-400 mt-1">移动端响应式 · 舒适度评分 · 场景预设 · 颗粒物</p>'
)

# ──────────────────────────────────────────────
# Write result
# ──────────────────────────────────────────────
with open(HTML_PATH, "w", encoding="utf-8") as f:
    f.write(modified)

print("✅ REQ-19 移动端响应式 — 构建完成")
print(f"   HTML: {HTML_PATH}")
print(f"   新增: @media 767px / 768-1024px / 1025+ 三套断点")
print(f"   新增: 汉堡菜单按钮 + 遮罩层 + toggleMobileSidebar()")
print(f"   功能: 侧边栏抽屉 + Canvas全宽 + HUD自适应 + 建议面板底部 + 触控优化")
