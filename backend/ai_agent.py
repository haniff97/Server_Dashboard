"""
ai_agent.py — powered by DeepSeek (OpenAI-compatible API).
Button-triggered only — no auto-timer, no wasted tokens.
Called from homelab-bot when user requests a summary or an anomaly is detected.
"""
import os
import sys
import json
import requests
import subprocess

# Ensure project root is importable (services/ lives there)
_project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

from dotenv import load_dotenv

load_dotenv("/mnt/nvme/Projects/dashboard/.env")

API_KEY       = os.getenv("DEEPSEEK_API_KEY")
TELEGRAM_TOKEN   = os.getenv("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
CACHE_FILE    = "/mnt/nvme/Projects/dashboard/gemini_cache.txt"

DEEPSEEK_URL  = "https://api.deepseek.com/chat/completions"
MODEL         = "deepseek-chat"


def get_live_data() -> dict:
    stats = {"cpu_percent": 0, "cpu_temp": 0, "memory_percent": 0, "top_app": ""}
    try:
        with open("/sys/class/thermal/thermal_zone0/temp") as f:
            stats["cpu_temp"] = round(float(f.read()) / 1000.0, 1)

        meminfo = {}
        with open("/proc/meminfo") as f:
            for line in f:
                parts = line.split()
                if len(parts) >= 2:
                    meminfo[parts[0].replace(":", "")] = int(parts[1])
        total     = meminfo.get("MemTotal", 1)
        available = meminfo.get("MemAvailable", 0)
        stats["memory_percent"] = round(((total - available) / total) * 100, 1)

        cpu_res = requests.get(
            "http://localhost:9090/api/v1/query",
            params={"query": '100 - (avg(rate(node_cpu_seconds_total{mode="idle"}[1m])) * 100)'},
            timeout=5,
        ).json()
        if cpu_res.get("data", {}).get("result"):
            stats["cpu_percent"] = round(float(cpu_res["data"]["result"][0]["value"][1]), 1)

        cmd = "ps -eo comm,%cpu --sort=-%cpu | awk 'NR>1 && $1!=\"ps\" && $1!=\"awk\" {printf \"%-15s %s\\n\", $1, $2}' | head -6"
        stats["top_app"] = subprocess.check_output(cmd, shell=True).decode().strip()
    except Exception:
        pass
    return stats


def analyze_system(triggered_by="manual"):
    from services.monitoring_agent import analyze
    return analyze(triggered_by)


# ── Plug data (reads today's DB summary — works across processes) ─────────────
def get_plug_data() -> list:
    """
    Returns a list of dicts with today's energy summary per plug.
    Reads directly from MariaDB so it works in the standalone bot process.
    """
    try:
        import services.db as db
        import services.tuya_local as tuya_local
        plugs = []
        for dev_key, cfg in tuya_local.DEVICES.items():
            summary = db.get_today_summary(cfg["id"])
            plugs.append({
                "key":        dev_key,
                "name":       cfg["name"],
                "zone":       cfg.get("zone", ""),
                "avg_watts":  float(summary.get("avg_watts") or 0),
                "peak_watts": float(summary.get("peak_watts") or 0),
                "total_kwh":  float(summary.get("total_kwh") or 0),
            })
        return plugs
    except Exception as e:
        return [{"error": str(e)}]


def analyze_plugs():
    from services.monitoring_agent import analyze
    return analyze('telegram-plugs')


if __name__ == "__main__":
    print(analyze_system())
