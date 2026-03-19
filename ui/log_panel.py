"""
Cyberpunk terminal-style Explainable AI reasoning log panel.
"""

# Neon color per event type — keyed by string value to avoid enum import issues
EVENT_COLORS = {
    "agent_reasoning":   "#7AB8D4",
    "drone_moved":       "#4A8AAA",
    "drone_arrived":     "#00E5FF",
    "drone_scanned":     "#9B59F5",
    "survivor_detected": "#FFB800",
    "survivor_rescued":  "#00FFA0",
    "drone_returning":   "#FF9F43",
    "drone_recharged":   "#00FFA0",
    "drone_failed":      "#F87171",
    "self_heal":         "#FFB800",
    "mission_complete":  "#00FFA0",
    "aftershock":        "#FF4500",
    "operator_command":  "#E879F9",
}

EVENT_ICONS = {
    "agent_reasoning":   "◈",
    "drone_moved":       "→",
    "drone_scanned":     "◎",
    "drone_arrived":     "◉",
    "survivor_detected": "⚡",
    "survivor_rescued":  "✦",
    "drone_returning":   "↩",
    "drone_recharged":   "⚙",
    "drone_failed":      "✕",
    "self_heal":         "⟳",
    "mission_complete":  "★",
    "aftershock":        "⚠",
    "operator_command":  "⌨",
}


def render_log_html(logs: list, max_entries: int = 60) -> str:
    """Render logs as a cyberpunk terminal feed. Newest entries at top."""
    if not logs:
        return (
            "<div style='color:rgba(122,184,212,0.35);font-family:\"Share Tech Mono\",monospace;"
            "font-size:12px;padding:20px;text-align:center;letter-spacing:2px;'>"
            "// AWAITING MISSION DATA STREAM //"
            "</div>"
        )

    recent = list(reversed(logs[-max_entries:]))
    lines = []
    for entry in recent:
        event_type = entry.get("type", "agent_reasoning")
        color = EVENT_COLORS.get(event_type, "#2A5A7A")
        icon = EVENT_ICONS.get(event_type, "·")
        tick = entry.get("tick", 0)
        agent = entry.get("agent", "SYS")
        reasoning = entry.get("reasoning", entry.get("action", ""))

        # High-priority events get extra glow
        is_critical = event_type in (
            "survivor_detected",
            "survivor_rescued",
            "drone_failed",
            "mission_complete",
            "aftershock",
            "operator_command",
        )
        bg = f"rgba({_hex_to_rgb(color)},0.06)" if is_critical else "rgba(0,0,0,0.0)"
        border_w = "2px" if is_critical else "1px"
        glow = f"box-shadow:0 0 8px {color}40;" if is_critical else ""

        line = (
            f'<div style="'
            f'border-left:{border_w} solid {color};'
            f'padding:8px 10px 7px 10px;'
            f'margin-bottom:6px;'
            f'background:{bg};'
            f'border-radius:0 4px 4px 0;'
            f'{glow}'
            f'">'
            # tick + agent header
            f'<div style="display:flex;align-items:center;gap:8px;margin-bottom:4px;">'
            f'<span style="color:rgba(122,184,212,0.4);font-size:9px;font-family:\'Share Tech Mono\',monospace;'
            f'letter-spacing:1px;">T{tick:04d}</span>'
            f'<span style="color:{color};font-size:9px;font-weight:bold;'
            f'font-family:\'Orbitron\',monospace;letter-spacing:2px;'
            f'text-shadow:0 0 8px {color}80;">'
            f'{icon}&nbsp;{agent}</span>'
            f'</div>'
            # reasoning text
            f'<div style="color:rgba(200,220,240,0.6);font-size:11px;'
            f'font-family:\'Share Tech Mono\',monospace;line-height:1.6;">'
            f'{reasoning}'
            f'</div>'
            f'</div>'
        )
        lines.append(line)

    return "\n".join(lines)


def _hex_to_rgb(hex_color: str) -> str:
    """Convert #RRGGBB to 'R,G,B' string for rgba()."""
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"{r},{g},{b}"
