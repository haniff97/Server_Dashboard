"""
views/network_view.py
=====================
Network tab — latency charts, target status cards, route log, and AI insights card.
"""
import time
from datetime import datetime
from nicegui import ui, run

import models.state as state
from controllers.network_controller import call_gemini_network, run_traceroute

# Convenience aliases
network_state         = state.network_state
network_lock          = state.network_lock
NETWORK_TARGETS       = state.NETWORK_TARGETS
NETWORK_TARGET_LABELS = state.NETWORK_TARGET_LABELS


def render_network_content():
    with ui.column().classes('w-full gap-4 sm:gap-5'):
        with ui.row().classes('items-center justify-between w-full'):
            ui.label('LIVE ROUTES & LATENCY').classes('stat-label')
            health_badge = ui.badge('GOOD', color='positive').classes(
                'stitch-mono font-semibold px-3 py-1 text-[11px] rounded-full'
            )

        with ui.grid().classes('w-full gap-5 grid-cols-1 lg:grid-cols-3'):

            # ── Left: Chart + Target Cards ────────────────────────────────────
            with ui.column().classes('col-span-1 lg:col-span-2 gap-4'):

                with ui.card().classes('glass-card w-full p-5'):
                    with ui.row().classes('w-full justify-between items-center mb-3'):
                        ui.label('LIVE LATENCY · MS').classes('stat-label')
                        ui.icon('timeline', size='18px').style('color:var(--brand)')

                    with network_lock:
                        init_series = [
                            {
                                'name': NETWORK_TARGET_LABELS.get(target, target),
                                'type': 'line',
                                'smooth': 0.25,
                                'showSymbol': False,
                                'lineStyle': {'width': 2.5},
                                'data': list(network_state['targets'][target]['history'])
                            }
                            for target in NETWORK_TARGETS
                        ]

                    chart = ui.echart({
                        'tooltip': {
                            'trigger': 'axis',
                            'backgroundColor': 'rgba(7, 6, 12, 0.88)',
                            'borderColor': 'rgba(255, 255, 255, 0.12)',
                            'textStyle': {'color': '#f3f3f7', 'fontFamily': 'Google Sans Code, monospace', 'fontSize': 12}
                        },
                        'legend': {
                            'data': [NETWORK_TARGET_LABELS.get(t, t) for t in NETWORK_TARGETS],
                            'textStyle': {'color': '#8a8a94', 'fontFamily': 'Google Sans Code, monospace', 'fontSize': 11},
                            'bottom': 0
                        },
                        'grid': {
                            'left': '3%', 'right': '4%',
                            'bottom': '15%', 'top': '6%',
                            'containLabel': True
                        },
                        'xAxis': {
                            'type': 'category', 'boundaryGap': False,
                            'show': False, 'data': list(range(60))
                        },
                        'yAxis': {
                            'type': 'value',
                            'axisLabel': {'color': '#8a8a94', 'fontFamily': 'Google Sans Code, monospace', 'fontSize': 10},
                            'splitLine': {'lineStyle': {'color': 'rgba(138,138,148,0.16)', 'type': 'dashed'}}
                        },
                        'series': init_series,
                        'color': ['#4f44e1', '#9333ea', '#0ea5e9']
                    }).classes('w-full h-64')

                # Per-target status cards
                target_cards: dict = {}
                with ui.grid().classes('w-full gap-4 grid-cols-1 sm:grid-cols-3'):
                    for target in NETWORK_TARGETS:
                        with ui.card().classes(
                            'glass-card items-start p-5 transition-all gap-2'
                        ) as c:
                            ui.label(NETWORK_TARGET_LABELS.get(target, target).upper()).classes('stat-label')
                            lat_label = ui.label('— ms').classes('text-2xl font-medium stitch-mono').style('color:var(--ink)')
                            loss_label = ui.label('0.0% loss').classes(
                                'stitch-mono text-[11px] font-semibold px-2.5 py-0.5 rounded-full'
                            ).style('background:var(--positive-soft);color:var(--positive)')
                            target_cards[target] = {'lat': lat_label, 'loss': loss_label, 'card': c}

            # ── Right: AI + Actions + Route Log ──────────────────────────────
            with ui.column().classes('col-span-1 gap-4'):

                # AI Insights card (Stitch Reflect)
                with ui.card().classes('glass-card w-full relative overflow-hidden p-5'):
                    ui.element('div').classes('stitch-aurora-bar')
                    with ui.row().classes('w-full justify-between items-center mb-2'):
                        with ui.row().classes('items-center gap-2'):
                            ui.label('NETWORK · REFLECT').classes('stitch-mono text-[11px] font-semibold tracking-wider').style('color:var(--brand)')
                            ui.element('span').classes('stitch-cursor')

                    with network_lock:
                        init_ai = network_state['ai_insights']
                    ai_label = ui.label(init_ai).classes(
                        'stitch-mono text-xs whitespace-pre-line leading-relaxed'
                    ).style('color:var(--ink)')

                # Action buttons
                with ui.card().classes('glass-card w-full p-5 gap-3'):
                    ui.label('DIAGNOSTIC ACTIONS').classes('stat-label')

                    async def _gen_isp_report():
                        """Force an immediate AI report regardless of interval."""
                        with network_lock:
                            lines = []
                            for t, td in network_state['targets'].items():
                                lines.append(
                                    f"{t}: latency={td['latency']:.1f}ms, "
                                    f"jitter={td['jitter']:.1f}ms, "
                                    f"packet_loss={td['packet_loss']:.1f}%"
                                )
                            events = "\n".join(network_state['route_log'][:5])
                            summary = "\n".join(lines)
                            if events:
                                summary += f"\n\nRecent events:\n{events}"
                        result = await run.io_bound(call_gemini_network, summary)
                        with network_lock:
                            network_state['ai_insights'] = result
                            network_state['last_ai_run'] = time.time()

                    async def _manual_traceroute():
                        """Run traceroute on all targets immediately."""
                        ts_str = datetime.now().strftime("%H:%M:%S")
                        for target in NETWORK_TARGETS:
                            hops = await run.io_bound(run_traceroute, target)
                            with network_lock:
                                prev = network_state['last_traceroute'].get(target, [])
                                change = "changed" if (prev and hops != prev) else "stable"
                                msg = f"{ts_str} - Manual trace {target}: {len(hops)} hops ({change})"
                                network_state['route_log'].insert(0, msg)
                                network_state['route_log'] = network_state['route_log'][:15]
                                if hops:
                                    network_state['last_traceroute'][target] = hops

                    ui.button(
                        'Generate ISP Report', icon='description',
                        on_click=_gen_isp_report
                    ).props('unelevated no-caps').classes('stitch-glow-btn w-full')

                    ui.button(
                        'Run Manual Traceroute', icon='route',
                        on_click=_manual_traceroute
                    ).props('unelevated no-caps').classes('stitch-dark-btn w-full')

                # Route Event Log (Stitch Terminal)
                with ui.card().classes('glass-card w-full flex-grow p-5 gap-3'):
                    with ui.row().classes('w-full items-center justify-between'):
                        ui.label('ROUTE EVENTS').classes('stat-label')
                        ui.icon('terminal', size='16px').style('color:var(--subtle)')
                    log_container = ui.column().classes(
                        'w-full stitch-mono text-[11px] gap-2 p-3 rounded-xl'
                    ).style('background:var(--inset);border:1px solid var(--stroke);color:var(--muted)')
                    with network_lock:
                        for log in network_state['route_log']:
                            with log_container:
                                ui.label(log)

    # ── UI refresh timer — reads from global state, never blocks ─────────────
    def _refresh_network_ui():
        with network_lock:
            health     = network_state['health']
            ai_text    = network_state['ai_insights']
            route_log  = list(network_state['route_log'])
            targets_snapshot = {
                t: {
                    'latency':     td['latency'],
                    'packet_loss': td['packet_loss'],
                    'history':     list(td['history']),
                    'status':      td['status'],
                }
                for t, td in network_state['targets'].items()
            }

        # Health badge
        health_badge.set_text(health)
        health_badge.props(
            f'color={"positive" if health == "GOOD" else "warning" if health == "WARNING" else "negative"}'
        )

        # Chart series
        for i, target in enumerate(NETWORK_TARGETS):
            if i < len(chart.options.get('series', [])):
                chart.options['series'][i]['data'] = targets_snapshot[target]['history']
        chart.update()

        # Target cards
        for target, elems in target_cards.items():
            td = targets_snapshot[target]
            elems['lat'].set_text(
                f"{td['latency']:.1f} ms" if td['latency'] > 0 else "— ms"
            )
            elems['loss'].set_text(f"{td['packet_loss']:.1f}% loss")

            if td['packet_loss'] >= state.NETWORK_PACKET_LOSS_THRESHOLD:
                elems['loss'].classes(
                    replace='stitch-mono text-[11px] font-semibold px-2.5 py-0.5 rounded-full'
                ).style(replace='background:var(--negative-soft);color:var(--negative)')
                elems['card'].style(replace='border-color:var(--negative) !important')
            else:
                elems['loss'].classes(
                    replace='stitch-mono text-[11px] font-semibold px-2.5 py-0.5 rounded-full'
                ).style(replace='background:var(--positive-soft);color:var(--positive)')
                elems['card'].style(replace='')

        # AI insights
        ai_label.set_text(ai_text)

        # Route log
        log_container.clear()
        for log in route_log:
            with log_container:
                ui.label(log)

    ui.timer(3.0, _refresh_network_ui)
