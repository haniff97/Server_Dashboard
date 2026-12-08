"""
views/energy_view.py
====================
Energy tab — live power, kWh history, cost tracking, and interactive charts.
"""
from datetime import datetime
from nicegui import ui, run

import services.tuya_local as tuya_local
import services.db as db
import models.state as state

plug_state        = state.plug_state
plug_lock         = state.plug_lock
energy_cache      = state.energy_cache
energy_cache_lock = state.energy_cache_lock

def render_energy_content():
    peak_watt = [0.0]
    selected_device = {'value': 'all'}  # 'all' or specific dev_key

    with ui.column().classes('w-full gap-4 sm:gap-6'):

        # ── 1. Top 3 Primary Metric Cards ─────────────────────────────────────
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


        # ── 2. Secondary Metrics & Device Selector ────────────────────────────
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

            # Device Selector Box
            with ui.card().classes('glass-card p-5 flex flex-col justify-between gap-3 w-full lg:w-[320px]'):
                ui.label('SCOPE · DEVICE SELECTOR').classes('stat-label')

                dev_options = ['All Plugs (Total)'] + [cfg['name'] for cfg in tuya_local.DEVICES.values()]
                name_to_key = {cfg['name']: k for k, cfg in tuya_local.DEVICES.items()}

                def on_device_change(e):
                    if e.value in name_to_key:
                        selected_device['value'] = name_to_key[e.value]
                    else:
                        selected_device['value'] = 'all'

                ui.select(
                    dev_options, value='All Plugs (Total)',
                    label='Target Plug', on_change=on_device_change
                ).props('outlined rounded dense popup-content-class="glass-menu"').classes('w-full')

        # ── 3. Power & Energy History Chart ──────────────────────────────────
        chart_filter = {'value': 'Live'}
        with ui.element('div').classes('split-card w-full mb-6'):
            with ui.column().classes('split-left flex flex-col justify-between hidden md:flex'):
                with ui.column().classes('gap-2'):
                    ui.label('ANALYTICS · TELEMETRY').classes('stitch-mono text-[10.5px] font-semibold tracking-wider').style('color:var(--brand)')
                    ui.label('Energy\nTrends').classes('text-2xl font-medium whitespace-pre-line leading-tight').style('letter-spacing:-0.025em;color:var(--ink)')
                    ui.label('Monitor real-time and historical power draw to optimize efficiency.').classes('text-xs leading-relaxed mt-1').style('color:var(--muted)')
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

        async def update_energy_stats():
            dk = selected_device['value']

            if dk == 'all':
                pwr_w, today_kwh, cost_rm, month_kwh = 0.0, 0.0, 0.0, 0.0
                with plug_lock:
                    for d_key in tuya_local.DEVICES:
                        s = plug_state.get(d_key, {}).get("status")
                        if s:
                            pwr_w += s.get("watts", 0.0)

                with energy_cache_lock:
                    for d_key in tuya_local.DEVICES:
                        entry = energy_cache.get(d_key, {})
                        today_kwh += entry.get("total_kwh", 0.0)
                        cost_rm   += entry.get("cost_rm", 0.0)
                        month_kwh += entry.get("month_kwh", entry.get("total_kwh", 0.0))

                pwr_kw = pwr_w / 1000.0

                # Combine live history across all devices
                with plug_lock:
                    histories = [list(plug_state.get(k, {}).get("history", [])) for k in tuya_local.DEVICES]
                
                min_len = min((len(h) for h in histories), default=0)
                if min_len > 0:
                    labels = [histories[0][i]["t"] for i in range(min_len)]
                    values = [round(sum(h[i]["w"] for h in histories), 1) for i in range(min_len)]
                else:
                    labels, values = [], []

            else:
                with plug_lock:
                    s = plug_state.get(dk, {}).get("status")
                    history = list(plug_state.get(dk, {}).get("history", []))

                pwr_w = s.get("watts", 0.0) if s else 0.0
                pwr_kw = pwr_w / 1000.0

                with energy_cache_lock:
                    entry = energy_cache.get(dk, {})
                    today_kwh = entry.get("total_kwh", 0.0)
                    cost_rm   = entry.get("cost_rm", 0.0)
                    month_kwh = entry.get("month_kwh", today_kwh)

                labels = [p["t"] for p in history]
                values = [round(p["w"], 1) for p in history]

            live_power_label.set_text(f"{pwr_w:.1f}")
            total_kwh_label.set_text(f"{today_kwh:.3f}")
            cost_label.set_text(f"{cost_rm:.4f}")
            month_usage_label.set_text(f"{month_kwh:.3f}")

            if pwr_kw > peak_watt[0]:
                peak_watt[0] = pwr_kw
                peak_usage_label.set_text(f"{pwr_kw:.3f}")

            # Update chart with history or DB intervals (offloaded to thread pool)
            if chart_filter['value'] != 'Live':
                labels, values = [], []
                try:
                    if chart_filter['value'] == 'Day':
                        if dk == 'all':
                            merged_hours = {}
                            for dev_k, cfg in tuya_local.DEVICES.items():
                                pts = await run.io_bound(db.get_hourly_history, cfg["id"], 24)
                                for p in pts:
                                    h_str = p.get("hour_str", "")
                                    merged_hours[h_str] = merged_hours.get(h_str, 0.0) + (p.get("kwh") or 0.0)
                            all_hours = sorted(merged_hours.keys())
                            pts = [{"hour_str": h, "kwh": merged_hours[h]} for h in all_hours]
                        else:
                            pts = await run.io_bound(db.get_hourly_history, tuya_local.DEVICES[dk]["id"], 24)

                        labels = [datetime.strptime(p["hour_str"], "%Y-%m-%d %H:%M:%S").strftime("%H:00") if len(p["hour_str"]) > 10 else p["hour_str"] for p in pts]
                        values = [round((p["kwh"] or 0), 3) for p in pts]
                        area_chart.options['yAxis'][0]['name'] = 'Energy (kWh)'
                        area_chart.options['series'][0]['name'] = 'Energy (kWh)'

                    elif chart_filter['value'] in ['Week', 'Month']:
                        days_limit = 7 if chart_filter['value'] == 'Week' else 30
                        if dk == 'all':
                            merged_days = {}
                            for dev_k, cfg in tuya_local.DEVICES.items():
                                pts = await run.io_bound(db.get_daily_history, cfg["id"], days_limit)
                                for p in pts:
                                    d_str = str(p.get("date_str", ""))
                                    merged_days[d_str] = merged_days.get(d_str, 0.0) + (p.get("kwh") or 0.0)
                            all_days = sorted(merged_days.keys())
                            pts = [{"date_str": d, "kwh": merged_days[d]} for d in all_days]
                        else:
                            pts = await run.io_bound(db.get_daily_history, tuya_local.DEVICES[dk]["id"], days_limit)

                        labels = [datetime.strptime(str(p["date_str"]), "%Y-%m-%d").strftime("%b %d") if "-" in str(p["date_str"]) else str(p["date_str"]) for p in pts]
                        values = [round((p["kwh"] or 0), 3) for p in pts]
                        area_chart.options['yAxis'][0]['name'] = 'Energy (kWh)'
                        area_chart.options['series'][0]['name'] = 'Energy (kWh)'
                        
                    chart_cost.set_text(f"EST. COST: RM {await run.io_bound(db.estimate_history_cost, pts):.2f}")
                except Exception as e:
                    chart_cost.set_text("EST. COST: unavailable")
                    print(f"[energy_view] Chart error: {e}")
            else:
                area_chart.options['yAxis'][0]['name'] = 'Watts'
                area_chart.options['series'][0]['name'] = 'Power (W)'
                chart_cost.set_text("")

            area_chart.options['xAxis'][0]['data']  = labels
            area_chart.options['series'][0]['data'] = values
            area_chart.update()

        ui.timer(3.0, update_energy_stats)
