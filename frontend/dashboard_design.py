#!/usr/bin/env python3
"""
Custom Homelab Dashboard - DESIGN MODE
Built with NiceGUI + Mock Data (Simulating tinytuya local LAN + MariaDB)
Pages: / (Server) | /energy (Energy Monitor) | /plugs (Smart Plugs)
"""
import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from services.tnb_tariff import calculate_tnb_cost, allocate_tnb_cost
import asyncio
import threading
import time
import random
import re
from collections import deque
from typing import Any, Dict, Optional
from datetime import datetime

from nicegui import ui, app

# ─────────────────────────────────────────────────────────────────────────────
#  GLOBAL STATE — system
# ─────────────────────────────────────────────────────────────────────────────
system_stats = {
    'cpu_percent': 0, 'cpu_temp': 0,
    'memory_percent': 0, 'memory_used_gb': 0, 'memory_total_gb': 16.0,
    'nvme_percent': 0, 'nvme_used_gb': 0, 'nvme_total_gb': 1000.0, 'nvme_temp': 0,
    'hdd_percent': 0, 'hdd_used_gb': 0, 'hdd_total_gb': 4000.0, 'hdd_status': 'idle',
}
iot_devices: dict = {}
ai_insights = "🤖 Initializing AI analysis...\n💡 Gathering system data..."
last_update = ""

# ─────────────────────────────────────────────────────────────────────────────
#  GLOBAL STATE — Network (MOCKED)
# ─────────────────────────────────────────────────────────────────────────────
network_state = {
    "health": "GOOD",
    "targets": {
        "Google": {"latency": 15.2, "packet_loss": 0.0, "status": "ok", "history": deque([15.0]*60, maxlen=60)},
        "fast.com": {"latency": 12.4, "packet_loss": 0.0, "status": "ok", "history": deque([12.0]*60, maxlen=60)},
        "youtube.com": {"latency": 18.5, "packet_loss": 0.0, "status": "ok", "history": deque([18.0]*60, maxlen=60)}
    },
    "route_log": [
        f"{datetime.now().strftime('%H:%M:%S')} - Initial routes established.",
        f"{datetime.now().strftime('%H:%M:%S')} - No anomalies detected."
    ],
    "ai_insights": "🤖 Network AI Active...\n💡 All routes stable. Latency is optimal."
}

def update_network_mock_data():
    """Simulate network metrics"""
    for target, data in network_state["targets"].items():
        data["latency"] = max(5.0, min(150.0, data["latency"] + random.uniform(-2, 2)))
        data["history"].append(data["latency"])

        if random.random() > 0.98:
            data["packet_loss"] = round(random.uniform(1.0, 5.0), 1)
            data["status"] = "warn"
            network_state["health"] = "WARNING"
            network_state["route_log"].insert(0, f"{datetime.now().strftime('%H:%M:%S')} - Packet loss ({data['packet_loss']}%) detected on {target}")
            network_state["ai_insights"] = f"⚠️ Anomaly Detected!\nPacket loss on {target} suggests ISP congestion or hop failure. Traceroute triggered."
        else:
            data["packet_loss"] = 0.0
            data["status"] = "ok"

    if all(d["status"] == "ok" for d in network_state["targets"].values()):
        network_state["health"] = "GOOD"
        network_state["ai_insights"] = "🤖 Network AI Active...\n💡 All routes stable. Latency is optimal."

    if len(network_state["route_log"]) > 10:
        network_state["route_log"].pop()

# ─────────────────────────────────────────────────────────────────────────────
#  MOCK DEVICE CONFIG (Homelab & Smart Home Fleet)
# ─────────────────────────────────────────────────────────────────────────────
MOCK_DEVICES = {
    "server": {
        "name":        "Homelab Server",
        "id":          "mock_server_001",
        "ip":          "192.168.1.15",
        "zone":        "Server Rack",
        "icon":        "dns",
        "is_server":   True,
        "is_critical": True,
        "watt_min":    85.0,
        "watt_max":    165.0,
        "base_kwh":    2.850,
        "base_month_kwh": 88.0,
    },
    "nas_backup": {
        "name":        "Synology NAS",
        "id":          "mock_nas_002",
        "ip":          "192.168.1.18",
        "zone":        "Server Rack",
        "icon":        "storage",
        "is_server":   False,
        "is_critical": True,
        "watt_min":    32.0,
        "watt_max":    58.0,
        "base_kwh":    0.920,
        "base_month_kwh": 28.5,
    },
    "net_rack": {
        "name":        "POE Switch & AP",
        "id":          "mock_net_003",
        "ip":          "192.168.1.10",
        "zone":        "Networking",
        "icon":        "router",
        "is_server":   False,
        "is_critical": True,
        "watt_min":    28.0,
        "watt_max":    46.0,
        "base_kwh":    0.740,
        "base_month_kwh": 22.8,
    },
    "workstation": {
        "name":        "Developer Workstation",
        "id":          "mock_pc_004",
        "ip":          "192.168.1.25",
        "zone":        "Office / Lab",
        "icon":        "desktop_windows",
        "is_server":   False,
        "is_critical": False,
        "watt_min":    65.0,
        "watt_max":    220.0,
        "base_kwh":    1.850,
        "base_month_kwh": 54.0,
    },
    "desk_lights": {
        "name":        "Monitors & Lighting",
        "id":          "mock_mon_005",
        "ip":          "192.168.1.26",
        "zone":        "Office / Lab",
        "icon":        "tungsten",
        "is_server":   False,
        "is_critical": False,
        "watt_min":    25.0,
        "watt_max":    65.0,
        "base_kwh":    0.580,
        "base_month_kwh": 18.2,
    },
    "plug": {
        "name":        "Workbench Test Bench",
        "id":          "mock_plug_006",
        "ip":          "192.168.1.2",
        "zone":        "Office / Lab",
        "icon":        "handyman",
        "is_server":   False,
        "is_critical": False,
        "watt_min":    8.0,
        "watt_max":    38.0,
        "base_kwh":    0.320,
        "base_month_kwh": 9.5,
    },
    "printer3d": {
        "name":        "Bambu 3D Printer",
        "id":          "mock_print_007",
        "ip":          "192.168.1.35",
        "zone":        "Workshop",
        "icon":        "precision_manufacturing",
        "is_server":   False,
        "is_critical": False,
        "watt_min":    95.0,
        "watt_max":    280.0,
        "base_kwh":    1.620,
        "base_month_kwh": 42.0,
    },
    "living_tv": {
        "name":        "Entertainment Center",
        "id":          "mock_tv_008",
        "ip":          "192.168.1.42",
        "zone":        "Living Room",
        "icon":        "tv",
        "is_server":   False,
        "is_critical": False,
        "watt_min":    45.0,
        "watt_max":    135.0,
        "base_kwh":    0.980,
        "base_month_kwh": 31.0,
    },
}

# ─────────────────────────────────────────────────────────────────────────────
#  GLOBAL STATE — Smart Plugs (MOCKED tinytuya)
# ─────────────────────────────────────────────────────────────────────────────
PLUG_POLL_INTERVAL = 2  # faster for design preview

plug_state: Dict[str, Dict[str, Any]] = {
    dev_key: {"status": None, "ok": True, "history": deque(maxlen=120)}
    for dev_key in MOCK_DEVICES
}
plug_lock = threading.Lock()

# ─────────────────────────────────────────────────────────────────────────────
#  SYSTEM HELPERS (MOCK)
# ─────────────────────────────────────────────────────────────────────────────
def get_cpu_temp():
    return round(random.uniform(40.0, 65.0), 1)

def get_nvme_temp():
    return round(random.uniform(30.0, 50.0), 1)

def get_hdd_status():
    return 'active' if random.random() > 0.7 else 'idle'

# ─────────────────────────────────────────────────────────────────────────────
#  PLUG POLLING THREAD (MOCK — simulates tinytuya local LAN across all devices)
# ─────────────────────────────────────────────────────────────────────────────
def plug_polling_loop():
    """Mock polling loop that generates realistic plug data for all devices."""
    while True:
        for dev_key, cfg in MOCK_DEVICES.items():
            with plug_lock:
                prev = plug_state[dev_key]["status"]
                is_on = prev["switch"] if prev else True

                if is_on:
                    w_min = cfg.get("watt_min", 10.0)
                    w_max = cfg.get("watt_max", 100.0)
                    watts = round(random.uniform(w_min, w_max), 1)
                else:
                    watts = 0.0

                voltage = round(random.uniform(228.0, 232.0), 1)
                current_ma = int(watts / voltage * 1000) if voltage > 0 else 0
                add_ele_kwh = (prev["add_ele_kwh"] + (watts * (PLUG_POLL_INTERVAL / 3600.0) / 1000.0)) if prev else cfg.get("base_kwh", 1.450)

                status = {
                    "device_key":  dev_key,
                    "device_name": cfg["name"],
                    "switch":      is_on,
                    "watts":       watts,
                    "voltage":     voltage,
                    "current_ma":  current_ma,
                    "add_ele_kwh": round(add_ele_kwh, 4),
                    "fault":       0,
                }

                plug_state[dev_key]["status"] = status
                plug_state[dev_key]["ok"]     = random.random() > 0.02
                plug_state[dev_key]["history"].append({
                    "t": datetime.now().strftime("%H:%M:%S"),
                    "w": watts,
                })

        time.sleep(PLUG_POLL_INTERVAL)

# ─────────────────────────────────────────────────────────────────────────────
#  SYSTEM METRICS ASYNC LOOP (MOCK)
# ─────────────────────────────────────────────────────────────────────────────
async def update_metrics():
    while True:
        global system_stats, iot_devices, last_update
        try:
            system_stats['cpu_percent'] = round(random.uniform(10.0, 80.0), 1)
            system_stats['cpu_temp']    = get_cpu_temp()

            system_stats['memory_used_gb']  = round(random.uniform(4.0, 12.0), 2)
            system_stats['memory_percent']  = round(system_stats['memory_used_gb'] / system_stats['memory_total_gb'] * 100, 1)

            system_stats['nvme_used_gb']  = round(random.uniform(200.0, 800.0), 1)
            system_stats['nvme_percent']  = round(system_stats['nvme_used_gb'] / system_stats['nvme_total_gb'] * 100, 1)
            system_stats['nvme_temp'] = get_nvme_temp()

            system_stats['hdd_used_gb']  = round(random.uniform(1000.0, 3500.0), 1)
            system_stats['hdd_percent']  = round(system_stats['hdd_used_gb'] / system_stats['hdd_total_gb'] * 100, 1)
            system_stats['hdd_status'] = get_hdd_status()

            # Mock multi-room ESP32 IoT devices
            iot_devices['esp32-server-closet'] = {
                'name': 'Server Closet',
                'zone': 'Server Rack',
                'temperature': round(random.uniform(25.0, 28.5), 1),
                'humidity': round(random.uniform(41.0, 47.0), 1),
                'rssi': -52,
                'status': 'Optimal'
            }
            iot_devices['esp32-office-lab'] = {
                'name': 'Office & Lab',
                'zone': 'Office / Lab',
                'temperature': round(random.uniform(22.0, 24.5), 1),
                'humidity': round(random.uniform(46.0, 54.0), 1),
                'rssi': -61,
                'status': 'Good'
            }
            iot_devices['esp32-workshop'] = {
                'name': 'Workshop Area',
                'zone': 'Workshop',
                'temperature': round(random.uniform(23.5, 27.0), 1),
                'humidity': round(random.uniform(50.0, 60.0), 1),
                'rssi': -67,
                'status': 'Good'
            }

            last_update = datetime.now().strftime("%H:%M:%S")
        except Exception as e:
            print(f"❌ Metrics error: {e}")
        await asyncio.sleep(2)

# ─────────────────────────────────────────────────────────────────────────────
#  AI INSIGHTS ASYNC LOOP (MOCK)
# ─────────────────────────────────────────────────────────────────────────────
async def update_ai_insights():
    global ai_insights
    while True:
        try:
            await asyncio.sleep(5)
            if random.random() > 0.7:
                ai_insights = "Concerns Detected (MOCK):\nHigh CPU usage detected\n\nRecommendation: Check active processes\nPlug power draw is within normal range."
            else:
                ai_insights = "All systems healthy (MOCK)\nPerformance: Optimal\nNo immediate concerns"
        except Exception as e:
            ai_insights = f"❌ AI Mock Error: {e}"
        await asyncio.sleep(15)

# ─────────────────────────────────────────────────────────────────────────────
#  MOCK DB HELPERS
# ─────────────────────────────────────────────────────────────────────────────
DEVICE_DAILY_BASE_KWH = {
    "mock_server_001": 2.45,
    "mock_nas_002":    0.85,
    "mock_net_003":    0.68,
    "mock_pc_004":     1.92,
    "mock_mon_005":    0.54,
    "mock_plug_006":   0.22,
    "mock_print_007":  1.35,
    "mock_tv_008":     0.95,
}

def mock_calculate_tnb_cost(kwh: float) -> float:
    """Allocate cost using the mock fleet's shared calendar-month total."""
    monthly = sum(DEVICE_DAILY_BASE_KWH.get(cfg['id'], .5) + cfg.get('base_month_kwh', 25)
                  for cfg in MOCK_DEVICES.values())
    return allocate_tnb_cost(kwh, max(monthly, kwh))

def mock_get_today_summary(dev_id: str) -> dict:
    """Simulate db.get_today_summary() with consistent TNB cost calculation."""
    base_kwh = DEVICE_DAILY_BASE_KWH.get(dev_id, 0.50)
    cost = mock_calculate_tnb_cost(base_kwh)
    return {
        "total_wh":  round(base_kwh * 1000, 2),
        "total_kwh": round(base_kwh, 4),
        "cost_rm":   round(cost, 4),
    }

# ─────────────────────────────────────────────────────────────────────────────
#  SHARED STYLES — Stitch Loop Aesthetic (Cool Architectural + Blurple + Aurora)
# ─────────────────────────────────────────────────────────────────────────────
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

        /* Stitch Loop signature dark capsule brand mark (two dots) */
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

        /* ── Environment Sensors ───────────────────────────────────────────── */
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
        .ai-summary-md ul, .ai-summary-md ol { margin: 0 0 10px; padding-left: 18px; }
        .ai-summary-md li { margin-bottom: 4px; color: var(--ink); }
        .ai-summary-md strong { font-weight: 600; color: var(--ink); }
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
        .ports-table td:nth-child(1), .ports-table td:nth-child(5) { font-family: var(--font-mono); }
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

# ─────────────────────────────────────────────────────────────────────────────
#  RENDER SERVER CONTENT
# ─────────────────────────────────────────────────────────────────────────────
def render_server_content(on_nav_to_plugs=None):
    with ui.column().classes('w-full gap-4 sm:gap-6'):

        with ui.grid().classes('glass-card resource-grid w-full'):
            for key, name, icon in [('cpu', 'Processor', 'memory'), ('memory', 'Memory', 'developer_board'), ('nvme', 'NVMe storage', 'storage'), ('hdd', 'Mass storage', 'dns')]:
                with ui.column().classes(f'resource-cell resource-{key}'):
                    with ui.row().classes('w-full items-center justify-between'):
                        ui.label(name).classes('metric-heading')
                        ui.icon(icon, size='18px').classes('metric-icon')
                    if key == 'cpu':
                        with ui.element('div').classes('cpu-dial'):
                            ui.circular_progress(min=0, max=100, show_value=False, size='112px', color='primary').bind_value_from(system_stats, 'cpu_percent').props('thickness=0.09')
                            ui.label().bind_text_from(system_stats, 'cpu_percent', backward=lambda x: f'{x:.1f}%').classes('dial-value')
                        ui.label().bind_text_from(system_stats, 'cpu_temp', backward=lambda x: f'Core temperature  ·  {x:.1f}°C').classes('metric-caption')
                    else:
                        with ui.column().classes('gap-1 metric-reading'):
                            ui.label().bind_text_from(system_stats, f'{key}_percent', backward=lambda x: f'{x:.1f}%').classes('metric-number')
                            ui.label('Capacity used').classes('metric-caption')
                        ui.linear_progress(show_value=False).bind_value_from(system_stats, f'{key}_percent', backward=lambda x: x/100).props('color=primary').classes('metric-bar')
                        with ui.row().classes('w-full justify-between items-center gap-1'):
                            ui.label().bind_text_from(system_stats, f'{key}_used_gb', backward=lambda x: f'{x:.1f} GB').classes('metric-caption')
                            ui.label().bind_text_from(system_stats, f'{key}_total_gb', backward=lambda x: f'of {x:g} GB').classes('metric-caption')
                        if key == 'nvme':
                            ui.label().bind_text_from(system_stats, 'nvme_temp', backward=lambda x: f'Drive temperature  ·  {x:.1f}°C').classes('metric-footnote')
                        elif key == 'hdd':
                            ui.label().bind_text_from(system_stats, 'hdd_status', backward=lambda x: f'Drive state  ·  {x.title()}').classes('metric-footnote')
                        else:
                            ui.label('System memory').classes('metric-footnote')

        # ── IoT Environment & Smart Plug Fleet ──────────────────────────────
        with ui.row().classes('items-center justify-between mt-2 mb-0 w-full flex-wrap gap-2'):
            with ui.row().classes('items-center gap-2.5'):
                ui.label('ENVIRONMENT & SENSORS').classes('stitch-mono text-[11px] font-semibold tracking-wider').style('color:var(--muted)')
            if on_nav_to_plugs:
                ui.button('Manage Plugs Fleet →', on_click=on_nav_to_plugs, icon='electrical_services').props('flat no-caps dense').classes('stitch-ghost-btn')

        # 1. Environmental Sensor Cards (ESP32 Multi-room)
        iot_container = ui.row().classes('sensor-grid w-full gap-4 grid grid-cols-1 md:grid-cols-3 items-stretch')

        # 2. Smart Plug Fleet Quick-Control Hub
        with ui.card().classes('glass-card fleet-overview w-full p-5 relative overflow-hidden'):
            with ui.row().classes('w-full items-center justify-between mb-4 flex-wrap gap-2'):
                with ui.row().classes('items-center gap-2.5'):
                    ui.icon('power', size='18px').style('color:var(--brand)')
                    ui.label('Connected devices').classes('text-sm font-medium').style('color:var(--ink)')
                with ui.row().classes('items-center gap-2'):
                    server_fleet_watts_label = ui.label('0.0 W total').classes('stitch-mono text-[11px] font-semibold px-2.5 py-1 rounded-full').style('background:var(--brand-soft);color:var(--brand-ink)')
                    server_fleet_active_label = ui.label('0/8 online').classes('stitch-mono text-[11px] font-semibold px-2.5 py-1 rounded-full').style('background:var(--positive-soft);color:var(--positive)')

            iot_plugs_grid = ui.grid().classes('quick-device-grid w-full')

        def update_iot_display():
            iot_container.clear()
            with iot_container:
                if iot_devices:
                    for device_id, data in iot_devices.items():
                        with ui.card().classes(
                            'glass-card sensor-card h-full flex flex-col justify-between'):
                            with ui.row().classes('items-center justify-between w-full mb-1'):
                                with ui.column().classes('gap-0.5'):
                                    ui.label(data.get('zone', 'Homelab').upper()).classes('stitch-mono text-[10px] font-semibold tracking-wider').style('color:var(--subtle)')
                                    ui.label(data.get('name', device_id.replace('esp32-', '').title())).classes('text-sm font-medium').style('color:var(--ink)')
                                ui.label(data.get('status', 'Optimal')).classes('stitch-status-pill')
                            with ui.row().classes('room-readings w-full justify-between items-end'):
                                with ui.column().classes('gap-1'):
                                    ui.label(f"{data.get('temperature', 0):.1f}°").classes('room-temperature')
                                    ui.label('TEMPERATURE · °C').classes('room-caption')
                                with ui.column().classes('room-secondary gap-1.5 items-end'):
                                    with ui.row().classes('items-center gap-1.5'):
                                        ui.icon('water_drop', size='14px').style('color:var(--brand)')
                                        ui.label(f"{data.get('humidity', 0):.1f}%").classes('room-detail')
                                    with ui.row().classes('items-center gap-1.5'):
                                        ui.icon('wifi', size='14px').style('color:var(--subtle)')
                                        ui.label(f"{data.get('rssi', -60)} dBm").classes('room-detail')

            # Populate smart plug quick-tiles
            iot_plugs_grid.clear()
            total_w = 0.0
            active_cnt = 0
            with iot_plugs_grid:
                for dev_key, cfg in MOCK_DEVICES.items():
                    with plug_lock:
                        s = plug_state[dev_key]["status"]
                    is_on = s["switch"] if s else True
                    watts = s["watts"] if s else 0.0
                    if is_on:
                        active_cnt += 1
                        total_w += watts

                    is_crit = cfg.get("is_critical", False)
                    tile_cls = f"iot-plug-tile {'tile-on' if is_on else ''} {'tile-critical' if is_crit else ''} min-h-[108px] flex flex-col justify-between"
                    with ui.card().classes(tile_cls):
                        with ui.row().classes('items-start justify-between w-full'):
                            with ui.column().classes('gap-1'):
                                ui.icon(cfg.get('icon', 'power'), size='18px').style(
                                    f"color:{'var(--brand)' if is_on else 'var(--subtle)'}"
                                )
                                with ui.column().classes('gap-0 mt-0.5'):
                                    ui.label(cfg["name"]).classes('text-[13px] font-medium leading-tight').style('color:var(--ink)')
                                    ui.label(cfg.get("zone", "Lab").upper()).classes('stitch-mono text-[9.5px] tracking-wider').style('color:var(--subtle)')
                            if is_crit:
                                ui.icon('lock', size='13px').style('color:var(--negative)').tooltip('Protected Infrastructure')

                        with ui.row().classes('items-end justify-between w-full mt-auto pt-2'):
                            ui.label(f"{watts:.1f} W" if is_on else "OFF").classes('stitch-mono text-xs font-semibold').style(
                                f"color:{'var(--ink)' if is_on else 'var(--subtle)'}"
                            )

                            def make_toggle_handler(dk=dev_key, crit=is_crit):
                                def _toggle():
                                    with plug_lock:
                                        cur_st = plug_state[dk]["status"]
                                        cur_on = cur_st["switch"] if cur_st else True
                                    if crit and cur_on:
                                        ui.notify(f"⚠ Protected device ({MOCK_DEVICES[dk]['name']})! Use Plugs tab for confirmed shutdown.", type='warning')
                                        return
                                    with plug_lock:
                                        if plug_state[dk]["status"]:
                                            plug_state[dk]["status"]["switch"] = not cur_on
                                    ui.notify(f"{'🔴 Turned OFF' if cur_on else '✅ Turned ON'} ({MOCK_DEVICES[dk]['name']})", type='positive' if not cur_on else 'negative')
                                    update_iot_display()
                                return _toggle

                            ui.button(
                                'ON' if is_on else 'OFF',
                                on_click=make_toggle_handler(dev_key, is_crit)
                            ).props('unelevated no-caps dense').classes(
                                f"plug-switch-btn {'plug-switch-on' if is_on else 'plug-switch-off'}"
                            )

            server_fleet_watts_label.set_text(f"{total_w:.1f} W total")
            server_fleet_active_label.set_text(f"{active_cnt}/{len(MOCK_DEVICES)} online")

        ui.timer(3.0, update_iot_display)

        # 3. AI Summary Card (Clean Rendered Markdown)
        with ui.card().classes('glass-card analysis-panel w-full'):
            with ui.column().classes('w-full gap-3'):
                ui.label('AI SUMMARY').classes('stat-label')
                ui.separator()
                ui.markdown().bind_content_from(globals(), 'ai_insights').classes('ai-summary-md')

# ─────────────────────────────────────────────────────────────────────────────
#  RENDER ENERGY CONTENT
# ─────────────────────────────────────────────────────────────────────────────
def render_energy_content():
    peak_watt = [0.0]
    selected_device = {'value': 'all'}
    with ui.column().classes('w-full gap-4 sm:gap-6'):


        with ui.grid().classes('w-full gap-4 grid-cols-1 md:grid-cols-3 items-stretch'):

            # 1. Live Power
            with ui.card().classes('glass-card energy-summary flex flex-col justify-between relative overflow-hidden'):
                with ui.row().classes('w-full items-center justify-between'):
                    ui.label('LIVE POWER').classes('stat-label')
                    ui.icon('bolt', size='18px').style('color:var(--brand)')
                live_power_label = ui.label('0.0').classes('energy-number my-2')
                ui.label('WATTS · REAL-TIME LOAD').classes('stitch-mono text-[10.5px] font-medium').style('color:var(--subtle)')

            # 2. Today's Total Energy
            with ui.card().classes('glass-card energy-summary flex flex-col justify-between relative overflow-hidden'):
                with ui.row().classes('w-full items-center justify-between'):
                    ui.label("TODAY'S ENERGY").classes('stat-label')
                    ui.icon('eco', size='18px').style('color:var(--positive)')
                total_kwh_label = ui.label('0.000').classes('energy-number my-2')
                ui.label('KWH · ACCUMULATED TODAY').classes('stitch-mono text-[10.5px] font-medium').style('color:var(--subtle)')

            # 3. Total Cost
            with ui.card().classes('glass-card energy-summary flex flex-col justify-between relative overflow-hidden'):
                with ui.row().classes('w-full items-center justify-between'):
                    ui.label("ESTIMATED COST").classes('stat-label')
                    ui.icon('payments', size='18px').style('color:var(--magenta)')
                cost_label = ui.label('0.00').classes('energy-number my-2')
                ui.label('RM · TNB DOMESTIC GENERAL').classes('stitch-mono text-[10.5px] font-medium').style('color:var(--subtle)')

        with ui.row().classes('w-full gap-4 items-stretch flex-col lg:flex-row'):

            with ui.column().classes('flex flex-col gap-4 flex-1 justify-center w-full'):
                with ui.card().classes('glass-card p-5 w-full flex flex-row items-center justify-between'):
                    with ui.column().classes('gap-0.5'):
                        ui.label('PEAK USAGE').classes('stat-label')
                        ui.label('Highest spike this session').classes('text-xs').style('color:var(--subtle)')
                    with ui.row().classes('items-baseline gap-1.5'):
                        peak_usage_label = ui.label('0.000').classes('stat-value').style('color:var(--brand)')
                        ui.label('kW').classes('stitch-mono text-xs font-medium').style('color:var(--muted)')

                with ui.card().classes('glass-card p-5 w-full flex flex-row items-center justify-between'):
                    with ui.column().classes('gap-0.5'):
                        ui.label('MONTH ACCUMULATED').classes('stat-label')
                        ui.label('Total energy this billing cycle').classes('text-xs').style('color:var(--subtle)')
                    with ui.row().classes('items-baseline gap-1.5'):
                        month_usage_label = ui.label('0.000').classes('stat-value').style('color:var(--magenta)')
                        ui.label('kWh').classes('stitch-mono text-xs font-medium').style('color:var(--muted)')

            with ui.card().classes('glass-card p-5 flex flex-col justify-between gap-3 w-full lg:w-[320px]'):
                ui.label('SCOPE · DEVICE SELECTOR').classes('stat-label')

                device_options = {'All Plugs (Total)': 'all'}
                for k, dev in MOCK_DEVICES.items():
                    device_options[f"{dev['name']} ({dev.get('zone', 'Homelab')})"] = k

                def on_device_change(e):
                    selected_device['value'] = device_options.get(e.value, 'all')

                ui.select(
                    list(device_options.keys()), value='All Plugs (Total)',
                    label='Target Plug', on_change=on_device_change
                ).props('outlined rounded dense popup-content-class="glass-menu"').classes('w-full')

        # ── Power history chart ──────────────────────────────────────────────
        chart_filter = {'value': 'Live'}
        with ui.element('div').classes('split-card w-full mb-6'):
            with ui.column().classes('split-left flex flex-col justify-between hidden md:flex'):
                with ui.column().classes('gap-2'):
                    ui.label('ANALYTICS · TELEMETRY').classes('stitch-mono text-[10.5px] font-semibold tracking-wider').style('color:var(--brand)')
                    ui.label('Energy\nTrends').classes('text-2xl font-medium whitespace-pre-line leading-tight').style('letter-spacing:-0.025em;color:var(--ink)')
                    ui.label('Monitor power consumption over time to optimize homelab efficiency.').classes('text-xs leading-relaxed mt-1').style('color:var(--muted)')
                ui.icon('monitoring', size='32px').style('color:var(--brand);opacity:0.55')
            with ui.column().classes('split-right min-w-0 w-full'):
                with ui.row().classes('w-full items-center justify-between mb-4 flex-wrap gap-2'):
                    with ui.column().classes('gap-0.5'):
                        chart_title = ui.label('POWER USAGE — LIVE').classes('stat-label')
                        chart_cost = ui.label('').classes('stitch-mono text-[11px] font-semibold hidden').style('color:var(--positive)')

                    def on_filter_change(e):
                        chart_filter['value'] = e.value
                        chart_title.set_text(f'POWER USAGE — {e.value.upper()}')
                        if e.value == 'Live':
                            chart_cost.classes(add='hidden')
                        else:
                            chart_cost.classes(remove='hidden')

                    ui.toggle(['Live', 'Day', 'Week', 'Month'], value='Live', on_change=on_filter_change).props('unelevated no-caps size=sm')

                area_chart = ui.echart({
                    'tooltip': {
                        'trigger': 'axis',
                        'backgroundColor': 'rgba(7, 6, 12, 0.88)',
                        'borderColor': 'rgba(255, 255, 255, 0.12)',
                        'textStyle': {'color': '#f3f3f7', 'fontFamily': 'Google Sans Code, monospace', 'fontSize': 12}
                    },
                    'legend':  {'data': ['Power (W)'], 'textStyle': {'color': '#8a8a94', 'fontFamily': 'Google Sans Code, monospace', 'fontSize': 11}, 'top': 0, 'right': 0},
                    'grid':    {'left': '3%', 'right': '4%', 'bottom': '3%', 'containLabel': True},
                    'xAxis':   [{'type': 'category', 'boundaryGap': False, 'data': [],
                                 'axisLabel': {'color': '#8a8a94', 'fontFamily': 'Google Sans Code, monospace', 'fontSize': 10, 'rotate': 35},
                                 'axisLine': {'lineStyle': {'color': 'rgba(138,138,148,0.22)'}},
                                 'splitLine': {'show': False}}],
                    'yAxis':   [{'type': 'value', 'name': 'Watts',
                                 'nameTextStyle': {'color': '#8a8a94', 'fontFamily': 'Google Sans Code, monospace', 'fontSize': 10},
                                 'axisLabel': {'color': '#8a8a94', 'fontFamily': 'Google Sans Code, monospace', 'fontSize': 10},
                                 'splitLine': {'show': True, 'lineStyle': {'color': 'rgba(138,138,148,0.16)', 'type': 'dashed'}} }],
                    'series':  [{'name': 'Power (W)', 'type': 'line', 'smooth': 0.3,
                                 'lineStyle': {
                                      'color': '#6256f9',
                                      'width': 2.5,
                                 },
                                 'areaStyle': {'color': {
                                      'type': 'linear', 'x': 0, 'y': 0, 'x2': 0, 'y2': 1,
                                      'colorStops': [
                                          {'offset': 0, 'color': 'rgba(98, 86, 249, 0.24)'},
                                          {'offset': 0.7, 'color': 'rgba(14, 218, 247, 0.08)'},
                                          {'offset': 1, 'color': 'rgba(98, 86, 249, 0.0)'},
                                      ],
                                 }},
                                 'itemStyle': {'color': '#4f44e1', 'borderColor': '#ffffff', 'borderWidth': 2},
                                 'symbolSize': 6,
                                 'data': []}],
                }).classes('w-full h-[300px]')

        def update_energy_stats():
            dk = selected_device['value']

            if dk == 'all':
                pwr_w, today_kwh, cost_rm, month_kwh = 0.0, 0.0, 0.0, 0.0
                histories = []
                with plug_lock:
                    for d_key, d_cfg in MOCK_DEVICES.items():
                        s = plug_state[d_key]["status"]
                        if s:
                            pwr_w += s["watts"]
                        today = mock_get_today_summary(d_cfg["id"])
                        today_kwh += today["total_kwh"]
                        cost_rm += today["cost_rm"]
                        month_kwh += today["total_kwh"] + d_cfg.get("base_month_kwh", 25.0)
                        histories.append(list(plug_state[d_key]["history"]))

                pwr_kw = pwr_w / 1000.0
                if histories and all(len(h) > 0 for h in histories):
                    min_len = min(len(h) for h in histories)
                    labels = [histories[0][i]["t"] for i in range(min_len)]
                    values = [round(sum(h[i]["w"] for h in histories), 1) for i in range(min_len)]
                else:
                    labels, values = [], []

            else:
                with plug_lock:
                    s = plug_state[dk]["status"]
                    history = list(plug_state[dk]["history"])

                if not s:
                    return

                pwr_w = s["watts"]
                pwr_kw = pwr_w / 1000.0
                today = mock_get_today_summary(MOCK_DEVICES[dk]["id"])
                today_kwh = today["total_kwh"]
                cost_rm = today["cost_rm"]
                month_kwh = today_kwh + MOCK_DEVICES[dk].get("base_month_kwh", 25.0)
                labels = [p["t"] for p in history]
                values = [round(p["w"], 1) for p in history]

            live_power_label.set_text(f"{pwr_w:.1f}")
            total_kwh_label.set_text(f"{today_kwh:.3f}")
            cost_label.set_text(f"{cost_rm:.4f}")
            month_usage_label.set_text(f"{month_kwh:.3f}")

            if pwr_kw > peak_watt[0]:
                peak_watt[0] = pwr_kw
                peak_usage_label.set_text(f"{pwr_kw:.3f}")

            # Update chart with history or mocked intervals
            if chart_filter['value'] != 'Live':
                import random
                from datetime import datetime, timedelta
                n_points = 24 if chart_filter['value'] == 'Day' else 7 if chart_filter['value'] == 'Week' else 30
                now = datetime.now()

                if chart_filter['value'] == 'Day':
                    labels = [(now - timedelta(hours=i)).strftime("%H:00") for i in range(n_points)][::-1]
                    values = [round(random.uniform(0.5, 3.5), 2) for _ in range(n_points)]
                    area_chart.options['yAxis'][0]['name'] = 'Energy (kWh)'
                    area_chart.options['series'][0]['name'] = 'Energy (kWh)'
                else:
                    labels = [(now - timedelta(days=i)).strftime("%b %d") for i in range(n_points)][::-1]
                    values = [round(random.uniform(10.0, 30.0), 2) for _ in range(n_points)]
                    area_chart.options['yAxis'][0]['name'] = 'Energy (kWh)'
                    area_chart.options['series'][0]['name'] = 'Energy (kWh)'

                total_kwh = sum(values)
                chart_cost.set_text(f"EST. COST: RM {mock_calculate_tnb_cost(total_kwh):.2f}")
            else:
                area_chart.options['yAxis'][0]['name'] = 'Watts'
                area_chart.options['series'][0]['name'] = 'Power (W)'
                chart_cost.set_text("")

            area_chart.options['xAxis'][0]['data']  = labels
            area_chart.options['series'][0]['data'] = values
            area_chart.update()

        ui.timer(2.0, update_energy_stats)


# ─────────────────────────────────────────────────────────────────────────────
#  PLUG PAGE HELPERS
# ─────────────────────────────────────────────────────────────────────────────
def _plug_chart_options(dev_key: str) -> dict:
    """Build ECharts options for a plug's power history."""
    with plug_lock:
        pts = list(plug_state[dev_key]["history"])
    labels = [p["t"] for p in pts]
    values = [round(p["w"], 1) for p in pts]
    return {
        "backgroundColor": "transparent",
        "tooltip": {
            "trigger": "axis",
            "backgroundColor": "rgba(15, 23, 42, 0.85)",
            "borderColor": "rgba(255, 255, 255, 0.1)",
            "textStyle": {"color": "#f8fafc", "fontFamily": "Inter", "fontSize": 12},
        },
        "grid": {"left": "10%", "right": "4%", "top": "12%", "bottom": "22%"},
        "xAxis": {
            "type": "category", "data": labels,
            "axisLabel": {"color": "#94a3b8", "fontSize": 10, "rotate": 30},
            "axisLine": {"lineStyle": {"color": "rgba(255,255,255,0.08)"}},
        },
        "yAxis": {
            "type": "value",
            "name": "Watts",
            "nameTextStyle": {"color": "#94a3b8", "fontSize": 10},
            "axisLabel": {"color": "#94a3b8", "fontSize": 10},
            "splitLine": {"lineStyle": {"color": "rgba(148,163,184,0.16)", "type": "dashed"}},
        },
        "series": [{
            "data": values, "type": "line", "smooth": 0.3, "symbol": "none",
            "lineStyle": {"color": "#6256f9", "width": 2.5},
            "areaStyle": {"color": {
                "type": "linear", "x": 0, "y": 0, "x2": 0, "y2": 1,
                "colorStops": [
                    {"offset": 0, "color": "rgba(98, 86, 249, 0.25)"},
                    {"offset": 1, "color": "rgba(98, 86, 249, 0.01)"},
                ],
            }},
        }],
    }


# ─────────────────────────────────────────────────────────────────────────────
#  RENDER PLUGS CONTENT (Scalable Fleet Manager)
# ─────────────────────────────────────────────────────────────────────────────
def render_plugs_content():
    cards_data = {}
    active_zone = {'val': 'All'}
    active_status = {'val': 'All'}
    search_query = {'val': ''}
    pending_off_dev = {'key': None}
    detail_modal_dev = {'key': 'server'}

    with ui.column().classes('w-full gap-4 sm:gap-6'):

        # ── Safety Confirmation Modal for Critical Devices ───────────────────
        with ui.dialog() as confirm_dialog, ui.card().classes('glass-card p-6 max-w-md w-full border-2 border-rose-500/40'):
            with ui.row().classes('items-center gap-3 text-rose-500 mb-2'):
                ui.icon('warning', size='md')
                ui.label('Critical Infrastructure Protection').classes('text-lg font-bold text-slate-800 dark:text-white')
            confirm_desc = ui.label('').classes('text-sm text-slate-600 dark:text-slate-300 leading-relaxed mb-4')
            with ui.row().classes('w-full justify-end gap-2'):
                ui.button('Cancel (Keep Running)', on_click=confirm_dialog.close).props('outline rounded text-color=grey')
                def _do_confirmed_off():
                    dk = pending_off_dev['key']
                    if dk and dk in plug_state:
                        with plug_lock:
                            if plug_state[dk]["status"]:
                                plug_state[dk]["status"]["switch"] = False
                        ui.notify(f"🔴 Power cut confirmed for {MOCK_DEVICES[dk]['name']}", type='negative')
                    confirm_dialog.close()
                    _refresh_plugs()
                ui.button('Confirm Turn OFF', color='negative', on_click=_do_confirmed_off).props('unelevated rounded')

        # ── Device Detail & Controls Dialog ──────────────────────────────────
        with ui.dialog().props('backdrop-filter="blur(8px)"') as detail_dialog, ui.card().classes('glass-card p-6 w-full max-w-3xl max-h-[90vh] overflow-y-auto'):
            with ui.row().classes('w-full items-center justify-between pb-3 border-b border-slate-200 dark:border-slate-800 mb-4'):
                with ui.row().classes('items-center gap-3'):
                    modal_icon = ui.icon('dns', size='md', color='primary').classes('p-2 bg-blue-500/10 rounded-2xl')
                    with ui.column().classes('gap-0'):
                        modal_title = ui.label('Device Details').classes('text-xl font-black text-slate-800 dark:text-white')
                        modal_subtitle = ui.label('').classes('text-xs text-slate-400')
                ui.button(icon='close', on_click=detail_dialog.close).props('flat round dense').classes('text-slate-400 hover:text-white')

            # Modal Power History Chart
            with ui.card().classes('w-full p-4 bg-slate-50 dark:bg-slate-900/50 border border-slate-200 dark:border-slate-800 rounded-2xl mb-4'):
                with ui.row().classes('w-full items-center justify-between mb-2'):
                    with ui.row().classes('items-center gap-2'):
                        ui.icon('show_chart', size='xs', color='positive')
                        ui.label('LIVE POWER DRAW (120s History)').classes('text-xs font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400')
                    modal_live_watts = ui.label('0.0 W').classes('text-sm font-mono font-bold text-emerald-500')
                modal_chart = ui.echart(_plug_chart_options('server')).style('height:200px;width:100%')

            # Controls & Timers
            with ui.grid().classes('w-full grid-cols-1 md:grid-cols-2 gap-4 mb-4'):
                # Child Lock & State
                with ui.card().classes('p-4 rounded-2xl bg-slate-50 dark:bg-slate-900/50 border border-slate-200 dark:border-slate-800'):
                    ui.label('CHILD LOCK & SAFETY').classes('text-xs font-bold text-slate-400 uppercase tracking-wider mb-3')
                    with ui.row().classes('w-full gap-2'):
                        ui.button('🔒 Lock ON', on_click=lambda: ui.notify("Child lock enabled (Mock)", type='positive')).props('unelevated rounded outline size=sm').classes('flex-1 text-xs')
                        ui.button('🔓 Lock OFF', on_click=lambda: ui.notify("Child lock disabled (Mock)", type='info')).props('unelevated rounded outline size=sm').classes('flex-1 text-xs')

                # LED Indicator
                with ui.card().classes('p-4 rounded-2xl bg-slate-50 dark:bg-slate-900/50 border border-slate-200 dark:border-slate-800'):
                    ui.label('HARDWARE LED INDICATOR').classes('text-xs font-bold text-slate-400 uppercase tracking-wider mb-3')
                    with ui.row().classes('w-full gap-2'):
                        for lbl in ['Follow Relay', 'Always ON', 'Always OFF']:
                            ui.button(lbl, on_click=lambda l=lbl: ui.notify(f"LED mode set to {l} (Mock)", type='positive')).props('unelevated rounded outline size=sm').classes('flex-1 text-[11px]')

            # Countdown Timer
            with ui.card().classes('w-full p-4 rounded-2xl bg-slate-50 dark:bg-slate-900/50 border border-slate-200 dark:border-slate-800 mb-4'):
                ui.label('AUTOMATED TIMER & COUNTDOWN').classes('text-xs font-bold text-slate-400 uppercase tracking-wider mb-3')
                with ui.row().classes('w-full items-center gap-2 flex-wrap sm:flex-nowrap'):
                    for t_min in [15, 30, 60, 120]:
                        ui.button(f"{t_min}m", on_click=lambda m=t_min: ui.notify(f"Timer set for {m} minutes (Mock)", type='positive')).props('unelevated rounded outline size=sm').classes('text-xs')
                    countdown_inp = ui.number(label='Custom seconds', value=0, min=0, max=86400).props('dense outlined rounded').classes('flex-1 text-xs')
                    ui.button('Set Timer', on_click=lambda: ui.notify(f"Custom timer set for {int(countdown_inp.value or 0)}s (Mock)", type='positive')).props('unelevated rounded size=sm color=primary').classes('text-xs font-bold')

            # Hardware Info Footer
            with ui.row().classes('w-full items-center justify-between p-3 rounded-2xl bg-slate-100 dark:bg-slate-800/40 text-xs font-mono text-slate-500 dark:text-slate-400'):
                modal_ip_label = ui.label('IP: 192.168.1.15')
                modal_id_label = ui.label('ID: mock_server_001')
                modal_latency_label = ui.label('Latency: 1.8 ms (Local LAN)')

        def open_detail_modal(dk: str):
            detail_modal_dev['key'] = dk
            cfg = MOCK_DEVICES[dk]
            with plug_lock:
                s = plug_state[dk]["status"]
            modal_title.set_text(cfg["name"])
            modal_subtitle.set_text(f"{cfg.get('zone', 'Homelab')} • ID: {cfg['id']}")
            modal_icon.props(f"name={cfg.get('icon', 'power')}")
            modal_ip_label.set_text(f"IP: {cfg['ip']}")
            modal_id_label.set_text(f"ID: {cfg['id']}")
            modal_live_watts.set_text(f"{s['watts']:.1f} W" if s else "0.0 W")
            modal_chart.options = _plug_chart_options(dk)
            modal_chart.update()
            detail_dialog.open()

        # ── 1. Fleet KPI Summary Header ──────────────────────────────────────
        with ui.card().classes('glass-card w-full p-5 sm:p-6 relative overflow-hidden'):
            ui.element('div').classes('stitch-aurora-bar')
            with ui.row().classes('w-full items-center justify-between flex-wrap gap-4'):
                with ui.row().classes('items-center gap-3'):
                    with ui.element('div').classes('w-10 h-10 rounded-full flex items-center justify-center').style('background:var(--brand-soft);color:var(--brand)'):
                        ui.icon('power', size='20px')
                    with ui.column().classes('gap-0.5'):
                        ui.label('Smart Plug Fleet').classes('text-xl font-medium tracking-tight').style('color:var(--ink)')
                        ui.label(f'MONITORING {len(MOCK_DEVICES)} PLUGS · 4 HOMELAB ZONES').classes('stitch-mono text-[10.5px]').style('color:var(--muted)')

                def handle_turn_all_on():
                    with plug_lock:
                        for dk in MOCK_DEVICES:
                            if plug_state[dk]["status"]:
                                plug_state[dk]["status"]["switch"] = True
                    ui.notify("✅ All smart plugs turned ON", type='positive')
                    _refresh_plugs()

                def handle_turn_non_critical_off():
                    count = 0
                    with plug_lock:
                        for dk, cfg in MOCK_DEVICES.items():
                            if not cfg.get("is_critical", False) and plug_state[dk]["status"]:
                                plug_state[dk]["status"]["switch"] = False
                                count += 1
                    ui.notify(f"🔴 Turned OFF {count} non-critical plugs (Server & Network protected)", type='info')
                    _refresh_plugs()

                with ui.row().classes('items-center gap-2'):
                    ui.button('Turn All On', icon='bolt', on_click=handle_turn_all_on).props('unelevated no-caps').classes('stitch-glow-btn')
                    ui.button('Turn Non-Critical Off', icon='power_off', on_click=handle_turn_non_critical_off).props('unelevated no-caps').classes('stitch-ghost-btn')

            ui.separator().classes('my-4')

            with ui.grid().classes('w-full grid-cols-2 lg:grid-cols-4 gap-3'):
                # 1. Total Fleet Power
                with ui.column().classes('p-3.5 rounded-xl gap-1').style('background:var(--inset);border:1px solid var(--stroke)'):
                    ui.label('FLEET LIVE LOAD').classes('stat-label')
                    with ui.row().classes('items-baseline gap-1 mt-0.5'):
                        fleet_watts_label = ui.label('0.0').classes('text-2xl sm:text-3xl font-medium stitch-mono').style('color:var(--brand)')
                        ui.label('W').classes('stitch-mono text-xs').style('color:var(--muted)')
                    fleet_kw_label = ui.label('0.000 kW combined').classes('stitch-mono text-[10.5px]').style('color:var(--subtle)')

                # 2. Active Devices
                with ui.column().classes('p-3.5 rounded-xl gap-1').style('background:var(--inset);border:1px solid var(--stroke)'):
                    ui.label('ACTIVE DEVICES').classes('stat-label')
                    with ui.row().classes('items-baseline gap-1.5 mt-0.5'):
                        fleet_active_label = ui.label('0 / 8').classes('text-2xl sm:text-3xl font-medium stitch-mono').style('color:var(--positive)')
                        ui.label('ONLINE').classes('stitch-mono text-[10px]').style('color:var(--muted)')

                # 3. Today's Energy & Cost
                with ui.column().classes('p-3.5 rounded-xl gap-1').style('background:var(--inset);border:1px solid var(--stroke)'):
                    ui.label('TODAY ACCUMULATED').classes('stat-label')
                    with ui.row().classes('items-baseline gap-2 mt-0.5'):
                        fleet_today_kwh_label = ui.label('0.00 kWh').classes('text-xl sm:text-2xl font-medium stitch-mono').style('color:var(--ink)')
                        fleet_today_cost_label = ui.label('RM 0.00').classes('stitch-mono text-xs font-semibold').style('color:var(--positive)')
                    ui.label('Domestic General · TNB estimate').classes('stitch-mono text-[10px]').style('color:var(--subtle)')

                # 4. Top Consumer
                with ui.column().classes('p-3.5 rounded-xl gap-1').style('background:var(--inset);border:1px solid var(--stroke)'):
                    ui.label('TOP CONSUMER').classes('stat-label')
                    top_device_name_label = ui.label('—').classes('text-sm sm:text-base font-medium truncate mt-0.5').style('color:var(--ink)')
                    top_device_watt_label = ui.label('— W draw').classes('stitch-mono text-[11px] font-semibold').style('color:var(--magenta)')

        # ── 2. Filter & Search Toolbar ───────────────────────────────────────
        with ui.card().classes('glass-card w-full p-3.5 sm:p-4'):
            with ui.row().classes('w-full items-center justify-between flex-wrap gap-3'):
                with ui.row().classes('items-center gap-1.5 flex-wrap'):
                    ui.label('ZONE').classes('stat-label mr-1')
                    zones = ['All', 'Server Rack', 'Office / Lab', 'Workshop', 'Living Room', 'Networking']
                    zone_btns = {}
                    for z in zones:
                        def make_zone_click(selected_z=z):
                            def _click():
                                active_zone['val'] = selected_z
                                for name, b in zone_btns.items():
                                    if name == selected_z:
                                        b.props('color=primary unelevated')
                                    else:
                                        b.props('color=grey flat')
                                _apply_filters()
                            return _click
                        btn = ui.button(z, on_click=make_zone_click(z)).props(
                            f"{'color=primary unelevated' if z == 'All' else 'color=grey flat'} no-caps size=sm"
                        ).classes('filter-chip-btn')
                        zone_btns[z] = btn

                with ui.row().classes('items-center gap-2 flex-wrap sm:flex-nowrap w-full sm:w-auto'):
                    status_toggle = ui.toggle(
                        ['All', 'Active ON', 'Idle / OFF', 'Protected Critical'],
                        value='All',
                        on_change=lambda e: (active_status.update({'val': e.value}), _apply_filters())
                    ).props('unelevated no-caps size=sm')

                    def on_search_change(e):
                        search_query['val'] = (e.value or '').strip().lower()
                        _apply_filters()

                    ui.input(placeholder='Search plug...', on_change=on_search_change).props('dense outlined rounded clearable').classes('w-full sm:w-44 text-xs')

        # ── 3. Scalable Responsive Plug Grid ─────────────────────────────────
        cards_grid = ui.grid().classes('w-full gap-4 sm:gap-6 grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4')

        with cards_grid:
            for dev_key, cfg in MOCK_DEVICES.items():
                is_crit = cfg.get("is_critical", False)
                with plug_lock:
                    s = plug_state[dev_key]["status"]
                    ok = plug_state[dev_key]["ok"]
                is_on = s["switch"] if s else True

                with ui.element('div').classes('w-full') as card_wrapper:
                    card_cls = f"plug-card-modern p-4 sm:p-5 flex flex-col justify-between h-full {'plug-active' if is_on else ''} {'plug-critical' if is_crit else ''}"
                    with ui.card().classes(card_cls) as card_el:

                        # Header: Icon + Name + Zone + Pulse Dot (single clean non-wrapping row)
                        with ui.row().classes('items-start justify-between w-full mb-3 no-wrap gap-2'):
                            with ui.row().classes('items-center gap-2.5 min-w-0 flex-1 no-wrap'):
                                with ui.element('div').classes('w-9 h-9 rounded-xl flex items-center justify-center flex-shrink-0').style('background:var(--inset);border:1px solid var(--stroke)'):
                                    icon_el = ui.icon(cfg.get('icon', 'power'), size='18px').style('color:var(--brand)')
                                with ui.column().classes('gap-0.5 min-w-0 flex-1'):
                                    ui.label(cfg["name"]).classes('text-sm font-medium truncate w-full').style('color:var(--ink)')
                                    with ui.row().classes('items-center gap-1.5 flex-wrap'):
                                        ui.label(f"{cfg.get('zone', 'Homelab')} · {cfg['ip']}").classes('stitch-mono text-[10px] truncate').style('color:var(--subtle)')
                                    if is_crit:
                                        with ui.element('div').classes('stitch-protected-pill mt-1'):
                                            ui.icon('lock', size='11px')
                                            ui.label('Protected')

                            dot_el = ui.element('span').classes(f"mt-1.5 flex-shrink-0 {'pulse-dot-online' if ok else 'pulse-dot-offline'}")

                        # Center: Big Wattage + Switch
                        with ui.row().classes('items-center justify-between w-full my-2'):
                            with ui.column().classes('gap-0'):
                                with ui.row().classes('items-baseline gap-1'):
                                    watts_val_label = ui.label('0.0').classes('text-2xl font-medium stitch-mono').style('color:var(--ink)')
                                    ui.label('W').classes('stitch-mono text-xs font-medium').style('color:var(--subtle)')

                            # Power Switch Button
                            def make_toggle(dk=dev_key, crit=is_crit):
                                def _toggle_fn():
                                    with plug_lock:
                                        cur_s = plug_state[dk]["status"]
                                        cur_on = cur_s["switch"] if cur_s else True

                                    if cur_on and crit:
                                        pending_off_dev['key'] = dk
                                        confirm_desc.set_text(
                                            f"You are about to cut power to {MOCK_DEVICES[dk]['name']} ({MOCK_DEVICES[dk].get('zone', 'Homelab')}). "
                                            f"This device is marked as critical infrastructure. Are you sure?"
                                        )
                                        confirm_dialog.open()
                                        return

                                    # Toggle normal device or turning ON
                                    with plug_lock:
                                        if plug_state[dk]["status"]:
                                            plug_state[dk]["status"]["switch"] = not cur_on
                                    ui.notify(f"{'🔴 Turned OFF' if cur_on else '✅ Turned ON'}: {MOCK_DEVICES[dk]['name']}", type='negative' if cur_on else 'positive')
                                    _refresh_plugs()
                                return _toggle_fn

                            switch_btn = ui.button(
                                "● ON" if is_on else "○ OFF",
                                on_click=make_toggle(dev_key, is_crit)
                            ).props('unelevated no-caps dense').classes(f"plug-switch-btn {'plug-switch-on' if is_on else 'plug-switch-off'}")

                        ui.separator().classes('my-2 bg-slate-200/40 dark:bg-slate-800/40')

                        # Metrics Strip: Volts, Amps, Today kWh, Today RM
                        with ui.grid().classes('w-full grid-cols-4 gap-1 text-center my-1 p-2 rounded-xl').style('background:var(--inset);border:1px solid var(--stroke)'):
                            with ui.column().classes('gap-0 items-center'):
                                volts_label = ui.label('—').classes('stitch-mono text-xs font-semibold').style('color:var(--ink)')
                                ui.label('VOLTS').classes('stitch-mono text-[8.5px] font-medium uppercase').style('color:var(--subtle)')
                            with ui.column().classes('gap-0 items-center'):
                                amps_label = ui.label('—').classes('stitch-mono text-xs font-semibold').style('color:var(--ink)')
                                ui.label('CURRENT').classes('stitch-mono text-[8.5px] font-medium uppercase').style('color:var(--subtle)')
                            with ui.column().classes('gap-0 items-center'):
                                today_kwh_label = ui.label('—').classes('stitch-mono text-xs font-semibold').style('color:var(--positive)')
                                ui.label('TODAY').classes('stitch-mono text-[8.5px] font-medium uppercase').style('color:var(--subtle)')
                            with ui.column().classes('gap-0 items-center'):
                                today_rm_label = ui.label('—').classes('stitch-mono text-xs font-semibold').style('color:var(--brand)')
                                ui.label('EST. COST').classes('stitch-mono text-[8.5px] font-medium uppercase').style('color:var(--subtle)')

                        # Card Footer: Inspect & Controls Button
                        with ui.row().classes('w-full items-center justify-between pt-2.5 mt-auto').style('border-top:1px solid var(--stroke)'):
                            ui.label(cfg.get('id', 'mock')).classes('stitch-mono text-[9.5px]').style('color:var(--subtle)')
                            ui.button('Inspect & Controls ↗', on_click=lambda dk=dev_key: open_detail_modal(dk)).props('flat no-caps dense').classes('stitch-mono text-[11px] font-medium px-2.5 py-0.5 rounded-full').style('color:var(--brand)')

                cards_data[dev_key] = {
                    "wrapper": card_wrapper,
                    "card": card_el,
                    "watts_label": watts_val_label,
                    "switch_btn": switch_btn,
                    "volts_label": volts_label,
                    "amps_label": amps_label,
                    "today_kwh_label": today_kwh_label,
                    "today_rm_label": today_rm_label,
                    "dot_el": dot_el,
                    "icon_el": icon_el,
                    "cfg": cfg,
                }

    # ── Filtering logic ──────────────────────────────────────────────────────
    def _apply_filters():
        q = search_query['val']
        z = active_zone['val']
        st = active_status['val']

        for dk, refs in cards_data.items():
            cfg = refs["cfg"]
            with plug_lock:
                s = plug_state[dk]["status"]
            is_on = s["switch"] if s else True
            is_crit = cfg.get("is_critical", False)

            # Check Zone
            match_zone = (z == 'All' or cfg.get('zone') == z)

            # Check Status
            if st == 'Active ON':
                match_status = is_on
            elif st == 'Idle / OFF':
                match_status = not is_on
            elif st == 'Protected Critical':
                match_status = is_crit
            else:
                match_status = True

            # Check Search Query
            if q:
                match_search = (
                    q in cfg["name"].lower() or
                    q in cfg.get("zone", "").lower() or
                    q in cfg["ip"].lower() or
                    q in cfg["id"].lower()
                )
            else:
                match_search = True

            refs["wrapper"].set_visibility(match_zone and match_status and match_search)

    # ── Periodic Refresh Loop ────────────────────────────────────────────────
    def _refresh_plugs():
        total_w = 0.0
        active_cnt = 0
        total_today_kwh = 0.0
        total_today_cost = 0.0
        top_consumer = ('—', 0.0)

        for dk, refs in cards_data.items():
            cfg = refs["cfg"]
            with plug_lock:
                s = plug_state[dk]["status"]
                ok = plug_state[dk]["ok"]

            if not s:
                continue

            on = s["switch"]
            watts = s["watts"]

            if on:
                active_cnt += 1
                total_w += watts
                if watts > top_consumer[1]:
                    top_consumer = (cfg["name"], watts)

            today = mock_get_today_summary(cfg["id"])
            total_today_kwh += today["total_kwh"]
            total_today_cost += today["cost_rm"]

            # Update Card UI
            refs["watts_label"].set_text(f"{watts:.1f}")
            if watts > 100:
                refs["watts_label"].classes(replace='text-2xl font-medium stitch-mono text-rose-500')
            elif watts > 30:
                refs["watts_label"].classes(replace='text-2xl font-medium stitch-mono text-amber-500')
            elif on:
                refs["watts_label"].classes(replace='text-2xl font-medium stitch-mono text-emerald-500')
            else:
                refs["watts_label"].classes(replace='text-2xl font-medium stitch-mono text-slate-400')

            refs["volts_label"].set_text(f"{s['voltage']:.1f}V")
            refs["amps_label"].set_text(f"{s['current_ma']}mA")
            refs["today_kwh_label"].set_text(f"{today['total_kwh']:.2f}")
            refs["today_rm_label"].set_text(f"{today['cost_rm']:.2f}")

            # Switch Button
            refs["switch_btn"].set_text("● ON" if on else "○ OFF")
            refs["switch_btn"].classes(
                remove="plug-switch-on plug-switch-off"
            ).classes("plug-switch-on" if on else "plug-switch-off")

            # Card Active Class
            if on:
                refs["card"].classes(add="plug-active")
            else:
                refs["card"].classes(remove="plug-active")

            # Online dot
            refs["dot_el"].classes(
                remove="pulse-dot-online pulse-dot-offline"
            ).classes("pulse-dot-online" if ok else "pulse-dot-offline")

        # Update Fleet Header
        fleet_watts_label.set_text(f"{total_w:.1f}")
        fleet_kw_label.set_text(f"{total_w/1000.0:.3f} kW combined")
        fleet_active_label.set_text(f"{active_cnt} / {len(MOCK_DEVICES)}")
        fleet_today_kwh_label.set_text(f"{total_today_kwh:.2f} kWh")
        fleet_today_cost_label.set_text(f"RM {total_today_cost:.2f}")
        top_device_name_label.set_text(top_consumer[0])
        top_device_watt_label.set_text(f"{top_consumer[1]:.1f} W draw")

        # If detail modal is open, update its chart & live reading
        if detail_dialog.value and detail_modal_dev['key']:
            target_dk = detail_modal_dev['key']
            with plug_lock:
                target_s = plug_state[target_dk]["status"]
            if target_s:
                modal_live_watts.set_text(f"{target_s['watts']:.1f} W")
            modal_chart.options = _plug_chart_options(target_dk)
            modal_chart.update()

    ui.timer(2.0, _refresh_plugs)


# ─────────────────────────────────────────────────────────────────────────────
#  RENDER NETWORK CONTENT
# ─────────────────────────────────────────────────────────────────────────────
def render_network_content():
    with ui.column().classes('w-full gap-4 sm:gap-5'):
        with ui.row().classes('items-center justify-between w-full'):
            with ui.row().classes('items-center gap-2'):
                ui.label('LIVE ROUTES & LATENCY').classes('stat-label')
            health_badge = ui.badge('GOOD', color='positive').classes('stitch-mono font-semibold px-3 py-1 text-[11px] rounded-full')

        with ui.grid().classes('w-full gap-5 grid-cols-1 lg:grid-cols-3'):
            # Left Column (Charts & Metrics)
            with ui.column().classes('col-span-1 lg:col-span-2 gap-4'):
                # Latency Chart
                with ui.card().classes('glass-card w-full p-5'):
                    with ui.row().classes('w-full justify-between items-center mb-3'):
                        ui.label('LIVE LATENCY · MS').classes('stat-label')
                        ui.icon('timeline', size='18px').style('color:var(--brand)')

                    chart = ui.echart({
                        'tooltip': {
                            'trigger': 'axis',
                            'backgroundColor': 'rgba(7, 6, 12, 0.88)',
                            'borderColor': 'rgba(255, 255, 255, 0.12)',
                            'textStyle': {'color': '#f3f3f7', 'fontFamily': 'Google Sans Code, monospace', 'fontSize': 12}
                        },
                        'legend': {'data': list(network_state["targets"].keys()), 'textStyle': {'color': '#8a8a94', 'fontFamily': 'Google Sans Code, monospace', 'fontSize': 11}, 'bottom': 0},
                        'grid': {'left': '3%', 'right': '4%', 'bottom': '15%', 'top': '6%', 'containLabel': True},
                        'xAxis': {'type': 'category', 'boundaryGap': False, 'show': False, 'data': list(range(60))},
                        'yAxis': {'type': 'value',
                                  'axisLabel': {'color': '#8a8a94', 'fontFamily': 'Google Sans Code, monospace', 'fontSize': 10},
                                  'splitLine': {'lineStyle': {'color': 'rgba(138,138,148,0.16)', 'type': 'dashed'}}},
                        'series': [
                            {'name': target, 'type': 'line', 'smooth': 0.25, 'showSymbol': False, 'lineStyle': {'width': 2.5}, 'data': list(data["history"])}
                            for target, data in network_state["targets"].items()
                        ],
                        'color': ['#4f44e1', '#9333ea', '#0ea5e9']
                    }).classes('w-full h-64')

                # Targets Status Grid
                target_cards = {}
                with ui.grid().classes('w-full gap-4 grid-cols-1 sm:grid-cols-3'):
                    for target in network_state["targets"].keys():
                        with ui.card().classes('glass-card items-start p-5 transition-all gap-2') as c:
                            ui.label(target.upper()).classes('stat-label')
                            lat_label = ui.label('0.0 ms').classes('text-2xl font-medium stitch-mono').style('color:var(--ink)')
                            loss_label = ui.label('0.0% loss').classes('stitch-mono text-[11px] font-semibold px-2.5 py-0.5 rounded-full').style('background:var(--positive-soft);color:var(--positive)')
                            target_cards[target] = {'lat': lat_label, 'loss': loss_label, 'card': c}

            # Right Column (AI & Logs)
            with ui.column().classes('col-span-1 gap-4'):
                # AI Insights — Clean Rendered Markdown
                with ui.card().classes('glass-card w-full p-5 gap-3'):
                    ui.label('AI SUMMARY').classes('stat-label')
                    ui.separator()
                    ai_label = ui.markdown(network_state["ai_insights"]).classes('ai-summary-md')

                # Action Buttons
                with ui.card().classes('glass-card w-full p-5 gap-3'):
                    ui.label('DIAGNOSTIC ACTIONS').classes('stat-label')
                    with ui.button('Generate ISP Report', icon='description').props('unelevated no-caps').classes('stitch-glow-btn w-full'):
                        ui.tooltip('Calls Gemini to generate a formal ISP accountability report')
                    with ui.button('Run Manual Traceroute', icon='route').props('unelevated no-caps').classes('stitch-dark-btn w-full'):
                        pass

                # Route Log — Stitch Terminal Block
                with ui.card().classes('glass-card w-full flex-grow p-5 gap-3'):
                    with ui.row().classes('w-full items-center justify-between'):
                        ui.label('ROUTE EVENTS').classes('stat-label')
                        ui.icon('terminal', size='16px').style('color:var(--subtle)')
                    log_container = ui.column().classes('w-full stitch-mono text-[11px] gap-2 p-3 rounded-xl').style('background:var(--inset);border:1px solid var(--stroke);color:var(--muted)')
                    for log in network_state["route_log"]:
                        with log_container:
                            ui.label(log)

    # ── Live update timer ────────────────────────────────────────────────
    def _refresh_network():
        update_network_mock_data()

        health = network_state["health"]
        health_badge.set_text(health)
        health_badge.props(f'color={"positive" if health == "GOOD" else "warning" if health == "WARNING" else "negative"}')

        for i, (target, data) in enumerate(network_state["targets"].items()):
            chart.options['series'][i]['data'] = list(data["history"])
        chart.update()

        for target, elements in target_cards.items():
            data = network_state["targets"][target]
            elements['lat'].set_text(f"{data['latency']:.1f} ms")
            elements['loss'].set_text(f"{data['packet_loss']:.1f}% loss")

            if data['packet_loss'] > 0:
                elements['loss'].classes(replace='stitch-mono text-[11px] font-semibold px-2.5 py-0.5 rounded-full').style(replace='background:var(--negative-soft);color:var(--negative)')
                elements['card'].style(replace='border-color:var(--negative) !important')
            else:
                elements['loss'].classes(replace='stitch-mono text-[11px] font-semibold px-2.5 py-0.5 rounded-full').style(replace='background:var(--positive-soft);color:var(--positive)')
                elements['card'].style(replace='')

        ai_label.set_content(network_state["ai_insights"])

        log_container.clear()
        for log in network_state["route_log"]:
            with log_container:
                ui.label(log)

    ui.timer(2.0, _refresh_network)

# ─────────────────────────────────────────────────────────────────────────────
#  PORT INVENTORY — static design fixture from the supplied ss -tulpn output
# ─────────────────────────────────────────────────────────────────────────────
PORT_BINDINGS = [('UDP', 53, '0.0.0.0', 'dnsmasq (PID 1009)'),
 ('UDP', 111, '0.0.0.0', 'rpcbind (PID 567), systemd (PID 1)'),
 ('UDP', 8472, '0.0.0.0', 'Not reported'),
 ('UDP', 323, '127.0.0.1', 'chronyd (PID 968)'),
 ('UDP', 48410, '0.0.0.0', 'tailscaled (PID 972)'),
 ('UDP', 53292, '[::]', 'tailscaled (PID 972)'),
 ('UDP', 53, '[::]', 'dnsmasq (PID 1009)'),
 ('UDP', 111, '[::]', 'rpcbind (PID 567), systemd (PID 1)'),
 ('UDP', 323, '[::1]', 'chronyd (PID 968)'),
 ('UDP', 546, '[fe80::7dca:4425:aef3:8125]%end0', 'NetworkManager (PID 732)'),
 ('UDP', 46403, '*', 'cloudflared (PID 3334004)'),
 ('TCP', 33574, '0.0.0.0', 'tailscaled (PID 972)'),
 ('TCP', 9104, '0.0.0.0', 'docker-proxy (PID 38963)'),
 ('TCP', 9115, '0.0.0.0', 'docker-proxy (PID 38831)'),
 ('TCP', 9090, '0.0.0.0', 'docker-proxy (PID 39093)'),
 ('TCP', 111, '0.0.0.0', 'rpcbind (PID 567), systemd (PID 1)'),
 ('TCP', 22, '0.0.0.0', 'sshd (PID 1063)'),
 ('TCP', 53, '0.0.0.0', 'dnsmasq (PID 1009)'),
 ('TCP', 139, '0.0.0.0', 'smbd-scavenger (PID 1480941), smbd (PID 4155)'),
 ('TCP', 445, '0.0.0.0', 'smbd-scavenger (PID 1480941), smbd (PID 4155)'),
 ('TCP', 10010, '127.0.0.1', 'containerd (PID 19705)'),
 ('TCP', 1883, '127.0.0.1', 'mosquitto (PID 1017)'),
 ('TCP', 9324, '0.0.0.0', 'python (PID 2188387)'),
 ('TCP', 3004, '0.0.0.0', 'uvicorn (PID 2188391)'),
 ('TCP', 3000, '0.0.0.0', 'python3 (PID 3948776)'),
 ('TCP', 10249, '127.0.0.1', 'k3s-server (PID 19222)'),
 ('TCP', 10248, '127.0.0.1', 'k3s-server (PID 19222)'),
 ('TCP', 10257, '127.0.0.1', 'k3s-server (PID 19222)'),
 ('TCP', 10256, '127.0.0.1', 'k3s-server (PID 19222)'),
 ('TCP', 10259, '127.0.0.1', 'k3s-server (PID 19222)'),
 ('TCP', 10258, '127.0.0.1', 'k3s-server (PID 19222)'),
 ('TCP', 6334, '0.0.0.0', 'docker-proxy (PID 39206)'),
 ('TCP', 6333, '0.0.0.0', 'docker-proxy (PID 39167)'),
 ('TCP', 6444, '127.0.0.1', 'k3s-server (PID 19222)'),
 ('TCP', 8090, '127.0.0.1', 'python (PID 3332114)'),
 ('TCP', 20241, '127.0.0.1', 'cloudflared (PID 3334004)'),
 ('TCP', 8085, '0.0.0.0', 'docker-proxy (PID 3875750)'),
 ('TCP', 8080, '0.0.0.0', 'docker-proxy (PID 39681)'),
 ('TCP', 8081, '0.0.0.0', 'docker-proxy (PID 39415)'),
 ('TCP', 4006, '0.0.0.0', 'docker-proxy (PID 39307)'),
 ('TCP', 5008, '*', 'node /mnt/nvme/ (PID 2195350)'),
 ('TCP', 9104, '[::]', 'docker-proxy (PID 38981)'),
 ('TCP', 9115, '[::]', 'docker-proxy (PID 38853)'),
 ('TCP', 9090, '[::]', 'docker-proxy (PID 39099)'),
 ('TCP', 9100, '*', 'node_exporter (PID 38677)'),
 ('TCP', 1883, '[::1]', 'mosquitto (PID 1017)'),
 ('TCP', 111, '[::]', 'rpcbind (PID 567), systemd (PID 1)'),
 ('TCP', 22, '[::]', 'sshd (PID 1063)'),
 ('TCP', 53, '[::]', 'dnsmasq (PID 1009)'),
 ('TCP', 139, '[::]', 'smbd-scavenger (PID 1480941), smbd (PID 4155)'),
 ('TCP', 445, '[::]', 'smbd-scavenger (PID 1480941), smbd (PID 4155)'),
 ('TCP', 34481, '*', 'loophole (PID 2194997)'),
 ('TCP', 5173, '*', 'node /mnt/nvme/ (PID 2188390)'),
 ('TCP', 10250, '*', 'k3s-server (PID 19222)'),
 ('TCP', 34879, '*', 'loophole (PID 2188397)'),
 ('TCP', 6334, '[::]', 'docker-proxy (PID 39216)'),
 ('TCP', 6333, '[::]', 'docker-proxy (PID 39174)'),
 ('TCP', 6443, '*', 'k3s-server (PID 19222)'),
 ('TCP', 8085, '[::]', 'docker-proxy (PID 3875764)'),
 ('TCP', 8080, '[::]', 'docker-proxy (PID 39694)'),
 ('TCP', 8081, '[::]', 'docker-proxy (PID 39422)'),
 ('TCP', 4006, '[::]', 'docker-proxy (PID 39315)')]


def port_inventory_rows():
    """Group socket bindings by protocol and port, preserving addresses/owners."""
    groups = {}
    for protocol, port, address, owner in PORT_BINDINGS:
        group = groups.setdefault((protocol, port), {'addresses': set(), 'owners': set()})
        group['addresses'].add(address)
        group['owners'].add(owner)
    rows = []
    for (protocol, port), group in sorted(groups.items(), key=lambda item: (item[0][1], item[0][0])):
        addresses = sorted(group['addresses'])
        loopback_only = all(address in ('127.0.0.1', '[::1]') for address in addresses)
        rows.append({
            'id': f'{protocol}-{port}', 'port': port, 'protocol': protocol,
            'address': ' · '.join(addresses),
            'scope': 'Loopback only' if loopback_only else 'Network bind',
            'owner': ' · '.join(sorted(group['owners'])),
            'running': True,
            'status': 'Running',
            'pids': sorted(set(re.findall(r'PID (\d+)', ' '.join(group['owners'])))),
            'controllable': bool(re.findall(r'PID (\d+)', ' '.join(group['owners']))) and not any('docker-proxy' in owner for owner in group['owners']),
        })
    return rows


def render_ports_content():
    rows = port_inventory_rows()
    stat_labels = []
    with ui.column().classes('w-full gap-5'):
        with ui.row().classes('w-full items-center justify-between gap-3 flex-wrap'):
            with ui.row().classes('items-center gap-2.5'):
                ui.label('SNAPSHOT').classes('stitch-mono text-[10.5px] font-semibold px-2.5 py-0.5 rounded-full').style('background:var(--brand-soft);color:var(--brand-ink)')
                ui.label('orangepi4pro · supplied socket inventory').classes('stitch-mono text-xs').style('color:var(--muted)')
            ui.label('SIMULATED CONTROLS · NO HOST COMMANDS').classes('stitch-mono text-[10.5px]').style('color:var(--subtle)')

        with ui.element('div').classes('w-full grid grid-cols-2 md:grid-cols-4 gap-3'):
            stats = [
                ('OCCUPIED PORTS', len({row['port'] for row in rows}), 'Across TCP and UDP'),
                ('TCP PORTS', sum(row['protocol'] == 'TCP' for row in rows), 'Listening sockets'),
                ('UDP PORTS', sum(row['protocol'] == 'UDP' for row in rows), 'Bound sockets'),
                ('LOOPBACK ONLY', sum(row['scope'] == 'Loopback only' for row in rows), 'Protocol / port groups'),
            ]
            for title, count, caption in stats:
                with ui.card().classes('glass-card w-full p-5 gap-1.5'):
                    ui.label(title).classes('stat-label')
                    stat_labels.append(ui.label(str(count)).classes('text-3xl font-medium stitch-mono').style('color:var(--ink)'))
                    ui.label(caption).classes('text-xs').style('color:var(--subtle)')

        with ui.card().classes('glass-card w-full p-5 gap-4'):
            with ui.row().classes('w-full items-center justify-between gap-3'):
                ui.label('Ports & services').classes('text-base font-semibold')
                protocol_filter = ui.toggle(['All', 'TCP', 'UDP'], value='All').props('no-caps unelevated dense')
            search = ui.input(placeholder='Search port, process, PID or bind address').props('outlined dense clearable').classes('w-full')
            columns = [
                {'name': 'port', 'label': 'Port', 'field': 'port', 'align': 'left', 'sortable': True},
                {'name': 'status', 'label': 'State', 'field': 'status', 'align': 'left', 'sortable': True},
                {'name': 'actions', 'label': 'Control', 'field': 'id', 'align': 'left'},
                {'name': 'protocol', 'label': 'Protocol', 'field': 'protocol', 'align': 'left', 'sortable': True},
                {'name': 'address', 'label': 'Bind address', 'field': 'address', 'align': 'left'},
                {'name': 'scope', 'label': 'Bind scope', 'field': 'scope', 'align': 'left', 'sortable': True},
                {'name': 'owner', 'label': 'Process / PID', 'field': 'owner', 'align': 'left'},
            ]
            table = ui.table(columns=columns, rows=rows, row_key='id',
                             pagination={'rowsPerPage': 15, 'sortBy': 'port'}).classes('ports-table w-full')
            table.add_slot('body-cell-status', r'''<q-td :props="props">
                <q-badge :color="props.row.running ? 'positive' : 'grey'" outline>{{ props.row.status }}</q-badge>
            </q-td>''')
            table.add_slot('body-cell-actions', r'''<q-td :props="props">
                <q-btn v-if="props.row.controllable" dense flat no-caps
                    :color="props.row.running ? 'negative' : 'positive'"
                    :icon="props.row.running ? 'stop' : 'play_arrow'"
                    :label="props.row.running ? 'Stop' : 'Start'"
                    @click="$parent.$emit('service_action', props.row.id)" />
                <span v-else style="color:var(--muted);font-size:11px">Unmanaged
                    <q-tooltip>Service or container mapping is required for this socket.</q-tooltip>
                </span>
            </q-td>''')
            pending_action = {'ids': [], 'running': False}
            with ui.dialog() as service_dialog, ui.card().classes('glass-card p-6 gap-4').style('max-width:440px'):
                ui.label('Stop service?').classes('text-lg font-semibold')
                action_description = ui.label().classes('text-sm').style('color:var(--muted)')
                ui.label('Preview only: no process on your server will be stopped.').classes('text-xs').style('color:var(--muted)')
                with ui.row().classes('w-full justify-end gap-2'):
                    ui.button('Cancel', on_click=service_dialog.close).props('flat no-caps')
                    def apply_action():
                        for row in rows:
                            if row['id'] in pending_action['ids']:
                                row['running'] = pending_action['running']
                                row['status'] = 'Running' if row['running'] else 'Stopped'
                        filter_protocol()
                        active = [row for row in rows if row['running']]
                        counts = [len({row['port'] for row in active}),
                                  sum(row['protocol'] == 'TCP' for row in active),
                                  sum(row['protocol'] == 'UDP' for row in active),
                                  sum(row['scope'] == 'Loopback only' for row in active)]
                        for label, count in zip(stat_labels, counts):
                            label.set_text(str(count))
                        service_dialog.close()
                        ui.notify('Service started (preview)' if pending_action['running'] else 'Service stopped (preview)', type='info')
                    ui.button('Stop service', on_click=apply_action, color='negative').props('no-caps')
            def request_action(event):
                row = next((row for row in rows if row['id'] == event.args), None)
                if not row or not row['controllable']:
                    return
                related = [item for item in rows if set(row['pids']) & set(item['pids'])]
                pending_action.update(ids=[item['id'] for item in related], running=not row['running'])
                if row['running']:
                    action_description.set_text(f"{row['owner']} uses {len(related)} protocol/port entries. Stopping it affects all these entries.")
                    service_dialog.open()
                else:
                    apply_action()
            table.on('service_action', request_action)
            search.bind_value_to(table, 'filter' , forward=lambda value: value or '')
            def filter_protocol():
                table.rows = [row for row in rows if protocol_filter.value == 'All' or row['protocol'] == protocol_filter.value]
                table.update()
            protocol_filter.on_value_change(filter_protocol)
            ui.label('Start / Stop applies to all ports owned by the same process. Unmanaged sockets need a service or container mapping.').classes('text-xs').style('color:var(--muted)')

        with ui.row().classes('w-full items-start gap-3 px-1'):
            ui.icon('info_outline', size='sm').style('color:var(--muted)')
            ui.label('A listed port is occupied in this snapshot. Network bind does not prove internet access; firewall and routing still apply. An unlisted port is not guaranteed free now.').classes('text-xs leading-relaxed').style('color:var(--muted);max-width:850px')

# ─────────────────────────────────────────────────────────────────────────────
#  MAIN SPA PAGE — Stitch Loop Shell
# ─────────────────────────────────────────────────────────────────────────────
@ui.page('/')
def index_page():
    dark_mode = ui.dark_mode()
    dark_mode.disable()
    add_common_styles()
    ui.colors(primary='#4f44e1', secondary='#9333ea', accent='#0ea5e9',
              positive='#059669', warning='#d97706', negative='#e11d48')

    with ui.header().classes('app-topbar items-center justify-between'):
        # Left: Stitch Loop dark-capsule brand pill + Experiment tag
        with ui.element('div').classes('stitch-brand-pill'):
            with ui.element('span').classes('stitch-mark'):
                ui.element('span').classes('stitch-mark-dot')
                ui.element('span').classes('stitch-mark-dot')
            ui.label('Homelab Loop').classes('brand-name')
            ui.label('Live').classes('stitch-exp-tag')

        # Center: Floating pill workspace navigation
        toggle = ui.toggle(['Server', 'Energy', 'Plugs', 'Network', 'Ports'], value='Server').props('unelevated no-caps').classes('workspace-nav')

        # Right: Running-now telemetry pill + theme toggle
        with ui.row().classes('items-center gap-2.5'):
            with ui.element('div').classes('stitch-live-pill'):
                ui.element('span').classes('stitch-live-dot')
                ui.label().bind_text_from(
                    globals(), 'last_update',
                    backward=lambda x: f'running now · {x}' if x else 'initializing'
                )
            ui.button(icon='dark_mode', on_click=dark_mode.toggle).props(
                'flat round aria-label="Toggle theme"'
            ).classes('theme-button').bind_icon_from(
                dark_mode, 'value', backward=lambda x: 'light_mode' if x else 'dark_mode'
            )

    headings = {
        'Server': ('Server overview', 'System resources, room conditions and connected devices.', 'dns'),
        'Energy': ('Energy monitor', 'Power consumption, daily usage and TNB tariff estimates.', 'bolt'),
        'Plugs': ('Device fleet', 'Monitor and control your connected smart plugs across zones.', 'power'),
        'Network': ('Network monitor', 'Real-time latency, packet loss and route diagnostics.', 'router'),
        'Ports': ('Port inventory', 'Inspect occupied sockets and the processes bound to them.', 'lan'),
    }
    with ui.column().classes('dashboard-main'):
        with ui.row().classes('page-heading w-full items-center gap-4'):
            with ui.element('div').classes('stitch-aurora-ring'):
                with ui.element('div').classes('stitch-aurora-ring-inner'):
                    header_icon = ui.icon('dns', size='18px')
            with ui.column().classes('gap-0.5'):
                ui.label('HOMELAB / SERVER').bind_text_from(
                    toggle, 'value', backward=lambda x: f'HOMELAB / {x.upper()}'
                ).classes('page-eyebrow')
                ui.label().bind_text_from(
                    toggle, 'value', backward=lambda x: headings[x][0]
                ).classes('page-title')
                ui.label().bind_text_from(
                    toggle, 'value', backward=lambda x: headings[x][1]
                ).classes('page-description')

        toggle.on_value_change(lambda e: header_icon.props(f'name={headings[e.value][2]}'))

        with ui.tab_panels(toggle, value='Server').classes('w-full bg-transparent p-0'):
            with ui.tab_panel('Server').classes('p-0'):
                render_server_content(on_nav_to_plugs=lambda: toggle.set_value('Plugs'))
            with ui.tab_panel('Energy').classes('p-0'):
                render_energy_content()
            with ui.tab_panel('Plugs').classes('p-0'):
                render_plugs_content()
            with ui.tab_panel('Network').classes('p-0'):
                render_network_content()
            with ui.tab_panel('Ports').classes('p-0'):
                render_ports_content()

# ─────────────────────────────────────────────────────────────────────────────
#  STARTUP
# ─────────────────────────────────────────────────────────────────────────────
app.on_startup(lambda: asyncio.create_task(update_metrics()))
app.on_startup(lambda: asyncio.create_task(update_ai_insights()))
threading.Thread(target=plug_polling_loop, daemon=True).start()

ui.run(host='0.0.0.0', port=3001, title='Homelab Dashboard Design', reload=False, favicon='🏠')
