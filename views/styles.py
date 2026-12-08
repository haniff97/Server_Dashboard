"""
views/styles.py
===============
All shared CSS injected on every page via add_common_styles().
Stitch Loop design system — cool architectural surfaces, blurple accents, monospace telemetry.
"""
from nicegui import ui


def add_common_styles():
    ui.add_head_html(r'''
        <link rel="preconnect" href="https://fonts.googleapis.com">
        <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
        <link href="https://fonts.googleapis.com/css2?family=Google+Sans+Code:wght@400;500;600;700&family=Google+Sans+Flex:opsz,wght@6..144,400..700&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
        <style>
        :root {
            --canvas: #f2f3f5;
            --sidebar: #f7f8fa;
            --surface: #ffffff;
            --inset: #f4f5f8;
            --stroke: #e4e6ec;
            --hover-stroke: #c7cbd8;
            --ink: #07060c;
            --muted: #616066;
            --subtle: #8a8a94;
            --brand: #4f44e1;
            --brand-mid: #6256f9;
            --brand-soft: #eeedfd;
            --brand-ink: #4338ca;
            --magenta: #9333ea;
            --cyan: #0ea5e9;
            --positive: #059669;
            --positive-soft: #ecfdf5;
            --warning: #d97706;
            --warning-soft: #fffbeb;
            --negative: #e11d48;
            --negative-soft: #fff1f2;
            --shadow: 0 1px 2px rgba(7, 6, 12, 0.035), 0 6px 18px rgba(7, 6, 12, 0.03);
            --shadow-pill: 0 2px 10px rgba(7, 6, 12, 0.06), 0 1px 2px rgba(7, 6, 12, 0.04);
            --aurora-bg: #f7f8fa;
            --aurora-line: #4f44e1;
            --font-sans: 'Google Sans Flex', 'Inter', system-ui, -apple-system, sans-serif;
            --font-mono: 'Google Sans Code', ui-monospace, SFMono-Regular, Menlo, monospace;
            --q-primary: #4f44e1;
            --q-secondary: #9333ea;
            --q-accent: #0ea5e9;
            --q-positive: #059669;
            --q-warning: #d97706;
            --q-negative: #e11d48;
        }

        body.body--dark {
            --canvas: #09090d;
            --sidebar: #111117;
            --surface: #1a1b24;
            --inset: #232431;
            --stroke: #323446;
            --hover-stroke: #494c66;
            --ink: #f4f4f8;
            --muted: #a1a3b5;
            --subtle: #787a8f;
            --brand: #8178ff;
            --brand-mid: #6256f9;
            --brand-soft: #252248;
            --brand-ink: #c8c4ff;
            --magenta: #c084fc;
            --cyan: #38bdf8;
            --positive: #34d399;
            --positive-soft: rgba(16, 185, 129, 0.16);
            --warning: #fbbf24;
            --warning-soft: rgba(245, 158, 11, 0.16);
            --negative: #fb7185;
            --negative-soft: rgba(244, 63, 94, 0.16);
            --shadow: 0 4px 16px rgba(0, 0, 0, 0.45);
            --shadow-pill: 0 4px 16px rgba(0, 0, 0, 0.5);
            --aurora-bg: #20212d;
            --aurora-line: #8178ff;
            --q-primary: #8178ff !important;
            --q-secondary: #c084fc !important;
            --q-accent: #38bdf8 !important;
            --q-positive: #34d399 !important;
            --q-warning: #fbbf24 !important;
            --q-negative: #fb7185 !important;
            color-scheme: dark;
        }

        body {
            font-family: var(--font-sans);
            background: var(--canvas);
            color: var(--ink);
            min-height: 100vh;
            -webkit-font-smoothing: antialiased;
            -moz-osx-font-smoothing: grayscale;
        }

        .stitch-mono {
            font-family: var(--font-mono) !important;
            font-variant-numeric: tabular-nums;
        }

        /* ── Core Cards & Surfaces ─────────────────────────────────────────── */
        body .glass-card,
        body .plug-card,
        body .plug-card-modern,
        body .split-card {
            background: var(--surface) !important;
            border: 1px solid var(--stroke) !important;
            border-radius: 18px !important;
            box-shadow: var(--shadow) !important;
            transition: border-color 0.18s ease, box-shadow 0.18s ease;
        }

        body .glass-card:hover,
        body .plug-card-modern:hover {
            border-color: var(--hover-stroke) !important;
        }

        .plug-card, .plug-card-modern, .split-card { overflow: hidden; }

        .stitch-aurora-bar {
            position: absolute;
            top: 0; left: 0; right: 0;
            height: 2px;
            background: var(--brand);
            opacity: 0.45;
            pointer-events: none;
        }

        .stitch-aurora-ring {
            width: 38px; height: 38px;
            border-radius: 12px;
            background: var(--surface);
            border: 1px solid var(--stroke);
            display: grid; place-items: center;
            flex-shrink: 0;
        }
        .stitch-aurora-ring-inner {
            width: 100%; height: 100%;
            border-radius: 11px;
            background: transparent;
            color: var(--brand);
            display: grid; place-items: center;
        }

        /* ── Floating Stitch Loop Topbar ───────────────────────────────────── */
        .q-layout__section--marginal.app-topbar {
            background: color-mix(in srgb, var(--canvas) 84%, transparent);
            backdrop-filter: blur(16px);
            -webkit-backdrop-filter: blur(16px);
            color: var(--ink);
        }
        .app-topbar {
            height: 76px;
            padding: 14px max(24px, calc((100vw - 1240px) / 2));
            border-bottom: 1px solid var(--stroke);
            box-shadow: none;
        }

        .stitch-brand-pill {
            display: inline-flex;
            align-items: center;
            gap: 10px;
            background: var(--surface);
            border: 1px solid var(--stroke);
            border-radius: 9999px;
            padding: 6px 14px 6px 8px;
            box-shadow: var(--shadow-pill);
        }
        .stitch-mark {
            width: 34px; height: 22px;
            border-radius: 9999px;
            background: var(--ink);
            display: inline-flex;
            align-items: center;
            justify-content: center;
            gap: 5px;
        }
        .stitch-mark-dot {
            width: 5px; height: 5px;
            border-radius: 9999px;
            background: var(--surface);
        }
        .brand-name {
            font-size: 15px;
            font-weight: 600;
            letter-spacing: -0.025em;
            line-height: 1;
            color: var(--ink);
        }
        .stitch-exp-tag {
            font-family: var(--font-mono);
            font-size: 10px;
            font-weight: 500;
            letter-spacing: 0.04em;
            color: var(--muted);
            border: 1px solid var(--stroke);
            border-radius: 5px;
            padding: 2px 6px;
            line-height: 1.2;
        }

        /* Centered Floating Pill Navigation */
        body .workspace-nav.q-btn-group {
            display: flex;
            gap: 3px;
            background: color-mix(in srgb, var(--surface) 88%, var(--inset)) !important;
            padding: 4px;
            border: 1px solid var(--stroke) !important;
            border-radius: 9999px !important;
            box-shadow: var(--shadow-pill) !important;
        }
        body .workspace-nav.q-btn-group .q-btn {
            min-height: 34px;
            padding: 0 18px;
            border-radius: 9999px !important;
            font-size: 12.5px;
            font-weight: 500 !important;
            letter-spacing: -0.01em;
            color: var(--muted) !important;
            transition: all 0.16s ease;
        }
        body .workspace-nav.q-btn-group .q-btn:hover {
            color: var(--ink) !important;
        }
        body .workspace-nav.q-btn-group .q-btn.bg-primary {
            background: var(--ink) !important;
            --q-primary: var(--ink) !important;
            color: var(--surface) !important;
            box-shadow: 0 1px 4px rgba(7, 6, 12, 0.14) !important;
        }
        body .workspace-nav .q-btn.bg-primary .q-btn__content,
        body .workspace-nav .q-btn.bg-primary .q-btn__content * {
            color: var(--surface) !important;
        }

        /* Live status pill & theme button */
        .stitch-live-pill {
            display: inline-flex;
            align-items: center;
            gap: 7px;
            background: var(--surface);
            border: 1px solid var(--stroke);
            border-radius: 9999px;
            padding: 6px 12px;
            font-family: var(--font-mono);
            font-size: 11px;
            color: var(--muted);
            font-variant-numeric: tabular-nums;
        }
        .stitch-live-dot {
            width: 7px; height: 7px;
            border-radius: 9999px;
            background: var(--brand);
            box-shadow: 0 0 0 3px color-mix(in srgb, var(--brand) 22%, transparent);
        }
        .theme-button {
            color: var(--muted) !important;
            background: var(--surface) !important;
            border: 1px solid var(--stroke) !important;
            width: 36px; height: 36px;
        }
        .theme-button:hover {
            color: var(--ink) !important;
            border-color: var(--hover-stroke) !important;
        }

        /* ── Main Layout & Page Header ─────────────────────────────────────── */
        .q-page-container { padding-top: 76px !important; }
        .q-page { min-height: calc(100vh - 76px) !important; }
        .q-page > .nicegui-content { padding: 0; }
        .dashboard-main {
            width: 100%;
            max-width: 1260px;
            margin: 0 auto;
            padding: 28px 24px 52px;
            gap: 24px;
        }
        .page-heading { padding-bottom: 2px; }
        .page-eyebrow {
            font-family: var(--font-mono);
            font-size: 11px;
            color: var(--brand);
            font-weight: 500;
            letter-spacing: 0.08em;
            text-transform: uppercase;
        }
        .page-title {
            font-size: 30px;
            font-weight: 500;
            letter-spacing: -0.025em;
            color: var(--ink);
            line-height: 1.15;
        }
        .page-description {
            font-size: 13.5px;
            color: var(--muted);
            margin-top: 2px;
        }

        /* ── Stitch Buttons & Pills ────────────────────────────────────────── */
        .stitch-glow-btn {
            background: var(--brand-soft) !important;
            color: var(--brand-ink) !important;
            border: 1px solid color-mix(in srgb, var(--brand) 25%, transparent) !important;
            border-radius: 9999px !important;
            font-weight: 500 !important;
            font-size: 12.5px !important;
            padding: 6px 16px !important;
            box-shadow: none !important;
        }
        .stitch-glow-btn:hover {
            border-color: var(--brand) !important;
        }
        .stitch-dark-btn {
            background: var(--ink) !important;
            color: var(--surface) !important;
            border-radius: 9999px !important;
            font-weight: 500 !important;
            font-size: 12.5px !important;
            padding: 6px 16px !important;
        }
        .stitch-ghost-btn {
            background: var(--inset) !important;
            color: var(--ink) !important;
            border: 1px solid var(--stroke) !important;
            border-radius: 9999px !important;
            font-weight: 500 !important;
            font-size: 12px !important;
            padding: 5px 14px !important;
        }
        .stitch-ghost-btn:hover {
            border-color: var(--hover-stroke) !important;
            background: var(--surface) !important;
        }

        /* ── Resource Bento Grid (Server Overview) ─────────────────────────── */
        .resource-grid {
            grid-template-columns: 1.12fr 1fr 1fr 1fr;
            padding: 0 !important;
            gap: 0 !important;
            overflow: hidden;
        }
        .resource-cell {
            padding: 24px 26px;
            gap: 10px;
            min-height: 238px;
            border-right: 1px solid var(--stroke);
            display: flex;
            flex-direction: column;
        }
        .resource-cell:last-child { border-right: 0; }
        .resource-cpu {
            --resource-accent: var(--brand);
            align-items: center;
            background: var(--aurora-bg);
        }
        .resource-memory { --resource-accent: var(--magenta); }
        .resource-nvme { --resource-accent: var(--cyan); }
        .resource-hdd { --resource-accent: var(--positive); }
        .resource-cell { --q-primary: var(--resource-accent) !important; }
        .resource-cell .metric-icon { color: var(--resource-accent); }

        .metric-heading {
            font-family: var(--font-mono);
            font-size: 11px;
            font-weight: 600;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            color: var(--muted);
        }
        .metric-reading { margin-top: 12px; margin-bottom: 2px; }
        .metric-number {
            font-size: 40px;
            font-weight: 500;
            letter-spacing: -0.03em;
            line-height: 1.1;
            font-variant-numeric: tabular-nums;
            color: var(--ink);
        }
        .metric-caption, .metric-footnote {
            font-family: var(--font-mono);
            font-size: 11px;
            color: var(--muted);
            line-height: 1.45;
            font-variant-numeric: tabular-nums;
        }
        .metric-footnote { padding-top: 8px; margin-top: auto; }

        .cpu-dial { position: relative; margin: 8px auto 4px; width: 112px; height: 112px; }
        .dial-value {
            position: absolute; inset: 0;
            display: flex; align-items: center; justify-content: center;
            font-size: 24px; font-weight: 600; letter-spacing: -0.03em;
            font-variant-numeric: tabular-nums;
            color: var(--brand);
        }
        .metric-bar { height: 6px; border-radius: 9999px; margin-top: 6px; }
        .resource-cell .q-linear-progress__model { opacity: 1; border-radius: 9999px; }
        .resource-cell .q-linear-progress__track { opacity: 0.12; border-radius: 9999px; }

        /* ── Environment Sensors & Status Pills ────────────────────────────── */
        .sensor-card { padding: 20px 22px !important; min-height: 164px; gap: 12px; }
        .stitch-status-pill {
            font-family: var(--font-mono);
            font-size: 10px;
            font-weight: 600;
            letter-spacing: 0.05em;
            text-transform: uppercase;
            padding: 3px 9px;
            border-radius: 9999px;
            background: var(--positive-soft);
            color: var(--positive);
            border: 1px solid color-mix(in srgb, var(--positive) 22%, transparent);
        }
        .stitch-protected-pill {
            display: inline-flex;
            align-items: center;
            gap: 4px;
            font-family: var(--font-mono);
            font-size: 9.5px;
            font-weight: 600;
            letter-spacing: 0.05em;
            text-transform: uppercase;
            padding: 2px 8px;
            border-radius: 9999px;
            background: var(--negative-soft);
            color: var(--negative);
            border: 1px solid color-mix(in srgb, var(--negative) 24%, transparent);
            line-height: 1.3;
        }
        .room-readings { margin-top: 4px; }
        .room-temperature {
            font-size: 40px;
            font-weight: 500;
            letter-spacing: -0.03em;
            line-height: 1.05;
            color: var(--ink);
            font-variant-numeric: tabular-nums;
        }
        .room-caption {
            font-family: var(--font-mono);
            font-size: 10px;
            font-weight: 500;
            letter-spacing: 0.06em;
            color: var(--subtle);
        }
        .room-secondary { color: var(--muted); padding-bottom: 2px; }
        .room-detail {
            font-family: var(--font-mono);
            font-size: 11.5px;
            font-variant-numeric: tabular-nums;
        }

        /* ── Connected Devices Quick-Tiles ─────────────────────────────────── */
        .quick-device-grid { grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; }
        body .fleet-overview { padding: 22px !important; }
        .iot-plug-tile {
            background: var(--inset) !important;
            border: 1px solid var(--stroke) !important;
            border-radius: 14px !important;
            padding: 14px 16px !important;
            gap: 12px;
            box-shadow: none !important;
            transition: border-color 0.16s ease, background 0.16s ease;
        }
        .iot-plug-tile:hover {
            border-color: var(--hover-stroke) !important;
            background: var(--surface) !important;
        }
        .iot-plug-tile.tile-on {
            border-color: color-mix(in srgb, var(--brand) 24%, var(--stroke)) !important;
        }

        /* ── AI Summary Card (Clean Rendered Markdown) ─────────────────────── */
        .analysis-panel {
            padding: 20px 24px !important;
        }
        .ai-summary-md {
            font-family: var(--font-sans);
            font-size: 13.5px;
            line-height: 1.6;
            color: var(--ink);
            width: 100%;
        }
        .ai-summary-md h1, .ai-summary-md h2, .ai-summary-md h3 {
            font-family: var(--font-mono);
            font-size: 11px;
            font-weight: 600;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            color: var(--muted);
            margin: 14px 0 6px;
            line-height: 1.3;
        }
        .ai-summary-md > :first-child { margin-top: 0; }
        .ai-summary-md p { margin: 0 0 8px; color: var(--ink); }
        .ai-summary-md ul, .ai-summary-md ol {
            margin: 0 0 10px;
            padding-left: 18px;
        }
        .ai-summary-md li {
            margin-bottom: 4px;
            color: var(--ink);
        }
        .ai-summary-md strong {
            font-weight: 600;
            color: var(--ink);
        }
        .ai-summary-md code {
            font-family: var(--font-mono);
            font-size: 12px;
            background: var(--inset);
            padding: 1px 5px;
            border-radius: 5px;
        }

        /* ── Energy Page ───────────────────────────────────────────────────── */
        .energy-summary { min-height: 162px; padding: 22px 24px !important; }
        .energy-number {
            color: var(--ink);
            font-variant-numeric: tabular-nums;
            letter-spacing: -0.03em;
            font-size: 38px;
            font-weight: 500;
            line-height: 1.1;
        }
        .split-card { display: flex; }
        .split-left {
            background: var(--aurora-bg);
            color: var(--ink);
            border-right: 1px solid var(--stroke);
            flex: 0 0 230px;
            padding: 26px;
        }
        .split-right { background: var(--surface); padding: 24px 26px; flex: 1; }

        /* ── Plugs Fleet & Cards ───────────────────────────────────────────── */
        .stat-value {
            font-size: 1.5rem;
            font-weight: 600;
            line-height: 1.2;
            color: var(--ink);
            font-variant-numeric: tabular-nums;
        }
        .stat-label, .plug-section-title {
            font-family: var(--font-mono);
            font-size: 10.5px;
            font-weight: 600;
            color: var(--muted);
            letter-spacing: 0.06em;
            text-transform: uppercase;
        }
        .plug-card-modern { padding: 18px 20px !important; }
        .plug-card-modern.plug-active {
            border-color: color-mix(in srgb, var(--brand) 30%, var(--stroke)) !important;
        }
        .plug-switch-btn, .filter-chip-btn {
            font-family: var(--font-mono) !important;
            border-radius: 9999px !important;
            font-weight: 600 !important;
            box-shadow: none !important;
            letter-spacing: 0.02em !important;
        }
        .plug-switch-btn { padding: 5px 14px !important; font-size: 11px !important; min-height: 30px !important; }
        body .q-btn.plug-switch-on {
            background: var(--brand-soft) !important;
            color: var(--brand-ink) !important;
            border: 1px solid color-mix(in srgb, var(--brand) 30%, transparent) !important;
        }
        body .q-btn.plug-switch-off {
            background: var(--inset) !important;
            color: var(--muted) !important;
            border: 1px solid var(--stroke) !important;
        }
        .filter-chip-btn { padding: 4px 13px !important; font-size: 11.5px !important; }

        .pulse-dot-online, .pulse-dot-offline {
            display: inline-block; width: 8px; height: 8px; border-radius: 50%;
        }
        .pulse-dot-online {
            background: var(--positive);
            box-shadow: 0 0 0 3px color-mix(in srgb, var(--positive) 20%, transparent);
        }
        .pulse-dot-offline { background: var(--negative); }

        /* ── Segmented Toggles, Inputs, Menus, Tables ──────────────────────── */
        .q-btn-group {
            background: var(--inset) !important;
            padding: 3px;
            border: 1px solid var(--stroke) !important;
            border-radius: 9999px !important;
            box-shadow: none !important;
        }
        body .q-btn-group .q-btn {
            color: var(--muted) !important;
            border-radius: 9999px !important;
            font-weight: 500 !important;
            font-size: 12px;
            letter-spacing: 0;
        }
        body .q-btn-group .q-btn.bg-primary {
            background: var(--surface) !important;
            color: var(--ink) !important;
            box-shadow: 0 1px 3px rgba(7, 6, 12, 0.08) !important;
        }
        .q-btn { font-variant-numeric: tabular-nums; }
        .q-btn:focus-visible { outline: 2px solid var(--brand); outline-offset: 2px; }

        .q-field--outlined .q-field__control {
            border-radius: 12px !important;
            background: var(--inset);
        }
        .q-field--outlined .q-field__control:before {
            border-color: var(--stroke) !important;
            background: transparent !important;
        }
        .q-field:hover .q-field__control:before { border-color: var(--hover-stroke) !important; }

        .glass-menu {
            background: var(--surface) !important;
            color: var(--ink) !important;
            border: 1px solid var(--stroke) !important;
            border-radius: 14px !important;
            box-shadow: var(--shadow-pill) !important;
            padding: 4px;
        }
        .glass-menu .q-item { border-radius: 9px; margin: 2px; }
        .glass-menu .q-item:hover, .glass-menu .q-item--active {
            background: var(--brand-soft) !important;
            color: var(--brand-ink) !important;
        }

        .ports-table {
            background: var(--surface) !important;
            color: var(--ink);
            box-shadow: none;
            border: 1px solid var(--stroke);
            border-radius: 14px;
            overflow: hidden;
        }
        .ports-table th {
            font-family: var(--font-mono);
            color: var(--muted);
            font-size: 10.5px;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            background: var(--sidebar);
            border-color: var(--stroke) !important;
        }
        .ports-table td { font-size: 12.5px; border-color: var(--stroke) !important; }
        .ports-table td:nth-child(1), .ports-table td:nth-child(6) { font-family: var(--font-mono); }
        .ports-table td:last-child { white-space: normal; min-width: 220px; max-width: 420px; }
        .ports-table .q-table__bottom { color: var(--muted); border-color: var(--stroke); }

        .glass-card .q-separator { background: var(--stroke) !important; }

        /* Semantic utility harmonization across light & dark */
        [class~="text-slate-400"], [class~="text-slate-500"], [class~="text-slate-600"] { color: var(--muted) !important; }
        [class~="text-slate-700"], [class~="text-slate-800"], [class~="text-slate-900"] { color: var(--ink) !important; }
        [class~="text-blue-500"], [class~="text-blue-600"] { color: var(--brand) !important; }
        [class~="text-emerald-500"], [class~="text-teal-600"] { color: var(--positive) !important; }
        [class~="text-amber-500"], [class~="text-orange-500"] { color: var(--warning) !important; }
        [class~="text-rose-500"] { color: var(--negative) !important; }
        [class~="text-purple-700"] { color: var(--magenta) !important; }

        .animate-pulse { animation: none !important; }
        @media (prefers-reduced-motion: reduce) { * { transition: none !important; animation: none !important; } }

        /* ── Responsive Breakpoints ────────────────────────────────────────── */
        @media (max-width: 1023px) {
            .stitch-live-pill { display: none; }
            .resource-cell { padding: 20px 18px; }
            .metric-number { font-size: 34px; }
            .quick-device-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
        }
        @media (max-width: 767px) {
            .app-topbar { height: 118px; padding: 12px 16px; flex-wrap: wrap; gap: 10px; }
            .app-topbar > .workspace-nav { order: 3; width: 100%; }
            body .workspace-nav.q-btn-group .q-btn { flex: 1; padding: 0 8px; min-height: 30px; font-size: 11.5px; }
            .q-page-container { padding-top: 118px !important; }
            .dashboard-main { padding: 20px 14px 40px; gap: 20px; }
            .page-title { font-size: 24px; }
            .resource-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
            .resource-cell { min-height: 204px; padding: 18px 14px; border-bottom: 1px solid var(--stroke); }
            .resource-cell:nth-child(2) { border-right: 0; }
            .resource-cell:nth-child(n+3) { border-bottom: 0; }
            .resource-cell:nth-child(3) { border-right: 1px solid var(--stroke); }
            .metric-number { font-size: 32px; }
            .quick-device-grid { gap: 10px; }
            .split-card { flex-direction: column; }
            .split-left { flex: none; border-right: 0; border-bottom: 1px solid var(--stroke); }
        }
        </style>
    ''')
