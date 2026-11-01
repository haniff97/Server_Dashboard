"""
controllers/server_controller.py
=================================
Business logic for system metrics, AI insights, and MQTT publishing.
"""
import os
import sys
import asyncio
import subprocess
import json
from datetime import datetime

from nicegui import run
try:
    import paho.mqtt.client as mqtt_client
except ImportError:
    mqtt_client = None

_project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

import models.state as state

try:
    from prometheus_api_client import PrometheusConnect
    prom = PrometheusConnect(url="http://localhost:9090", disable_ssl=True)
except Exception:
    prom = None


# ── Hardware helpers ──────────────────────────────────────────────────────────
def get_cpu_temp() -> float:
    try:
        with open('/sys/class/thermal/thermal_zone0/temp', 'r') as f:
            return round(float(f.read()) / 1000.0, 1)
    except:
        return 0.0

def get_nvme_temp() -> int:
    try:
        result = subprocess.run(['smartctl', '-A', '/dev/nvme0n1'],
                                capture_output=True, text=True, timeout=5)
        for line in result.stdout.split('\n'):
            if 'Temperature' in line and 'Celsius' in line:
                parts = line.split()
                for i, part in enumerate(parts):
                    if part == 'Celsius' and i > 0:
                        return int(parts[i-1])
        return 0
    except:
        return 0

def get_hdd_status() -> str:
    try:
        result = subprocess.run(['iostat', '-d', 'sda', '1', '2'],
                                capture_output=True, text=True, timeout=3)
        lines = result.stdout.strip().split('\n')
        if len(lines) > 3:
            last_line = lines[-1].split()
            if len(last_line) > 3 and float(last_line[3]) > 0.1:
                return 'active'
        return 'idle'
    except:
        return 'idle'


# ── Metrics fetch (runs in thread pool) ───────────────────────────────────────
def _fetch_all_metrics() -> dict:
    """Pure sync — offloaded to thread pool via run.io_bound()."""
    stats: dict = {}
    iot: dict = {}

    if not prom:
        return {'system': stats, 'iot': iot}

    cpu_q = prom.custom_query(
        query='100 - (avg(rate(node_cpu_seconds_total{mode="idle"}[1m])) * 100)')
    stats['cpu_percent'] = round(float(cpu_q[0]['value'][1]), 1) if cpu_q else 0
    stats['cpu_temp']    = get_cpu_temp()

    mem_used  = prom.custom_query(query='node_memory_MemTotal_bytes - node_memory_MemAvailable_bytes')
    mem_total = prom.custom_query(query='node_memory_MemTotal_bytes')
    if mem_used and mem_total:
        stats['memory_used_gb']  = round(float(mem_used[0]['value'][1]) / (1024**3), 2)
        stats['memory_total_gb'] = round(float(mem_total[0]['value'][1]) / (1024**3), 2)
        stats['memory_percent']  = round(
            stats['memory_used_gb'] / stats['memory_total_gb'] * 100, 1)

    nvme_used  = prom.custom_query(query='node_filesystem_size_bytes{mountpoint="/mnt/nvme"} - node_filesystem_avail_bytes{mountpoint="/mnt/nvme"}')
    nvme_total = prom.custom_query(query='node_filesystem_size_bytes{mountpoint="/mnt/nvme"}')
    if nvme_used and nvme_total:
        stats['nvme_used_gb']  = round(float(nvme_used[0]['value'][1]) / (1024**3), 1)
        stats['nvme_total_gb'] = round(float(nvme_total[0]['value'][1]) / (1024**3), 1)
        stats['nvme_percent']  = round(
            stats['nvme_used_gb'] / stats['nvme_total_gb'] * 100, 1)
    stats['nvme_temp'] = get_nvme_temp()

    hdd_used  = prom.custom_query(query='node_filesystem_size_bytes{mountpoint="/mnt/hdd-public"} - node_filesystem_avail_bytes{mountpoint="/mnt/hdd-public"}')
    hdd_total = prom.custom_query(query='node_filesystem_size_bytes{mountpoint="/mnt/hdd-public"}')
    if hdd_used and hdd_total:
        stats['hdd_used_gb']  = round(float(hdd_used[0]['value'][1]) / (1024**3), 1)
        stats['hdd_total_gb'] = round(float(hdd_total[0]['value'][1]) / (1024**3), 1)
        stats['hdd_percent']  = round(
            stats['hdd_used_gb'] / stats['hdd_total_gb'] * 100, 1)
    stats['hdd_status'] = get_hdd_status()

    esp32_temps    = prom.custom_query(query='esp32_temperature_celsius')
    esp32_humidity = prom.custom_query(query='esp32_humidity_percent')
    for metric in esp32_temps:
        did = metric['metric']['device_id']
        iot.setdefault(did, {})['temperature'] = round(float(metric['value'][1]), 1)
    for metric in esp32_humidity:
        did = metric['metric']['device_id']
        iot.setdefault(did, {})['humidity'] = round(float(metric['value'][1]), 1)

    return {'system': stats, 'iot': iot}


# ── Async loops ───────────────────────────────────────────────────────────────
async def update_metrics():
    while True:
        try:
            result = await run.io_bound(_fetch_all_metrics)
            state.system_stats.update(result['system'])
            state.iot_devices.update(result['iot'])
            state.last_update = datetime.now().strftime("%H:%M:%S")
        except Exception as e:
            print(f"❌ Metrics error: {e}")
        await asyncio.sleep(7)


async def update_ai_insights():
    """One monitoring coordinator; existing collectors continue unchanged."""
    from services import monitoring_agent, port_manager
    import time
    started = time.monotonic()
    previous_issues = None
    last_auto_attempt = 0.0
    while True:
        try:
            port_error = None
            try:
                ports, errors = await run.io_bound(port_manager.inventory)
            except Exception as exc:
                ports = []
                port_error = type(exc).__name__
            summary = [{key: row.get(key) for key in ('port','protocol','service','status','bound')}
                       for row in ports][:200]
            snapshot = await run.io_bound(monitoring_agent.publish_snapshot, state, summary, port_error)
            issues = monitoring_agent.anomalies(snapshot)
            # Allow collectors to warm up; one global cooldown also covers UI/bot requests.
            if (time.monotonic()-started >= 60 and issues and issues != previous_issues
                    and time.monotonic()-last_auto_attempt >= 300):
                last_auto_attempt = time.monotonic()
                await run.io_bound(monitoring_agent.analyze, 'anomaly')
            if time.monotonic()-started >= 60:
                previous_issues = issues
            report = await run.io_bound(monitoring_agent.cached_report)
            state.ai_insights = report
            with state.network_lock:
                state.network_state['ai_insights'] = report
        except Exception as exc:
            print(f'[monitoring_agent] refresh failed: {type(exc).__name__}')
        await asyncio.sleep(30)


def run_deepseek_analysis() -> str:
    """Called by the Generate Analysis button. Uses DeepSeek."""
    import sys
    sys.path.insert(0, "/mnt/nvme/Projects/dashboard")
    try:
        from backend.ai_agent import analyze_system
        return analyze_system(triggered_by="manual")
    except Exception as e:
        return f"❌ Analysis error: {e}"


# ── Local MQTT publisher ──────────────────────────────────────────────────────
def publish_local_mqtt(device_key: str, watts: float) -> None:
    try:
        c = mqtt_client.Client(mqtt_client.CallbackAPIVersion.VERSION2)
        c.connect("localhost", 1883, keepalive=5)
        c.publish("plug/readings", json.dumps({"device_key": device_key, "watts": watts}), qos=0)
        c.disconnect()
    except Exception as e:
        print(f"[local_mqtt] publish error: {e}")
