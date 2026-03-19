"""
AegisSwarm — Mission Control Dashboard
Run with: streamlit run ui/app.py
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import time
import streamlit as st

from simulation.engine import initialize_mission, get_state
from agent.commander import build_commander
from ui.map_renderer import render_grid
from ui.log_panel import render_log_html
from config import (
    UI_REFRESH_INTERVAL, DEMO_SEED, DRONE_COLORS,
    BATTERY_LOW_THRESHOLD, STEP_DELAY_DEFAULT,
    GOOGLE_API_KEY, ANTHROPIC_API_KEY, OPENAI_API_KEY,
    LLM_MODEL, LLM_TEMPERATURE, LLM_MAX_ITERATIONS,
    DETECTION_PROBABILITY, SCAN_RADIUS,
    PROB_COLLAPSED_BUILDING, PROB_SCANNED_EMPTY_FACTOR,
)
_HAS_API_KEY = bool(GOOGLE_API_KEY or ANTHROPIC_API_KEY or OPENAI_API_KEY)

# ─────────────────────────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="AegisSwarm — Mission Control",
    page_icon="⬡",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ─────────────────────────────────────────────────────────────
# GLOBAL CSS
# ─────────────────────────────────────────────────────────────
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@400;600;700;900&family=Share+Tech+Mono&family=Inter:wght@300;400;500;600&display=swap');

/* ── Base ── */
.stApp,[data-testid="stAppViewContainer"],[data-testid="stMain"]{background:#020811 !important;}
.block-container{padding:0 2.4rem 2rem !important;max-width:100% !important;}

/* ── Subtle dot-grid bg ── */
[data-testid="stAppViewContainer"]::before{content:"";position:fixed;inset:0;pointer-events:none;z-index:0;background-image:radial-gradient(circle,rgba(0,229,255,0.08) 1px,transparent 1px);background-size:32px 32px;opacity:0.5;}

/* ── Divider ── */
hr{border:none !important;height:1px !important;background:linear-gradient(90deg,transparent,rgba(0,229,255,0.2) 30%,rgba(155,89,245,0.15) 60%,transparent) !important;margin:0.5rem 0 !important;}

/* ── Widget labels ── */
.stNumberInput label,.stSlider label,.stCheckbox label,[data-testid="stWidgetLabel"],.stSlider [data-testid="stWidgetLabel"]{color:#4A8AAA !important;font-family:'Orbitron',monospace !important;font-size:8px !important;letter-spacing:2.5px !important;text-transform:uppercase !important;}

/* ── Number input ── */
.stNumberInput input{background:rgba(0,229,255,0.04) !important;border:1px solid rgba(0,229,255,0.2) !important;color:#00E5FF !important;font-family:'Share Tech Mono',monospace !important;font-size:15px !important;border-radius:6px !important;transition:border-color .2s;}
.stNumberInput input:focus{border-color:rgba(0,229,255,0.6) !important;box-shadow:0 0 16px rgba(0,229,255,0.15) !important;}

/* ── Slider track ── */
[data-testid="stSlider"] > div > div > div > div{background:linear-gradient(90deg,#00E5FF,#9B59F5,#FF6B9D) !important;border-radius:4px !important;}
[data-testid="stSlider"] div[role="slider"]{background:#00E5FF !important;border:2px solid #fff !important;box-shadow:0 0 12px #00E5FF88 !important;}

/* ── Checkbox ── */
[data-testid="stCheckbox"] span[role="checkbox"]{background:rgba(0,229,255,0.08) !important;border-color:rgba(0,229,255,0.35) !important;}
[data-testid="stCheckbox"] span[role="checkbox"][aria-checked="true"]{background:#00E5FF22 !important;border-color:#00E5FF !important;}

/* ── Buttons ── */
.stButton > button{background:rgba(6,14,38,0.9) !important;border:1px solid rgba(0,229,255,0.3) !important;color:#7AB8D4 !important;font-family:'Orbitron',monospace !important;font-size:9px !important;letter-spacing:2.5px !important;text-transform:uppercase !important;border-radius:6px !important;padding:12px 20px !important;transition:all .25s ease !important;width:100% !important;}
.stButton > button:hover{border-color:rgba(0,229,255,0.7) !important;color:#00E5FF !important;background:rgba(0,229,255,0.06) !important;box-shadow:0 0 20px rgba(0,229,255,0.2) !important;transform:translateY(-1px) !important;}
.stButton > button[kind="primary"]{border-color:rgba(155,89,245,0.5) !important;color:#C084FC !important;background:rgba(155,89,245,0.08) !important;box-shadow:0 0 20px rgba(155,89,245,0.15) !important;}
.stButton > button[kind="primary"]:hover{border-color:rgba(155,89,245,0.9) !important;color:#E0AAFF !important;background:rgba(155,89,245,0.14) !important;box-shadow:0 0 32px rgba(155,89,245,0.4) !important;}
.stButton > button[kind="secondary"]{border-color:rgba(239,68,68,0.4) !important;color:#F87171 !important;background:rgba(239,68,68,0.06) !important;}
.stButton > button[kind="secondary"]:hover{border-color:rgba(239,68,68,0.8) !important;box-shadow:0 0 24px rgba(239,68,68,0.3) !important;}

/* ── Alert ── */
[data-testid="stAlertContainer"]{background:rgba(0,255,160,0.04) !important;border:1px solid rgba(0,255,160,0.2) !important;border-radius:6px !important;}

/* ── Scrollbar ── */
::-webkit-scrollbar{width:3px;background:transparent;}
::-webkit-scrollbar-thumb{background:linear-gradient(#00E5FF55,#9B59F555);border-radius:2px;}

/* ── Animations ── */
@keyframes flicker{0%,90%,100%{opacity:1;}92%{opacity:.75;}95%{opacity:1;}97%{opacity:.6;}}
@keyframes blink{0%,49%{opacity:1;}50%,100%{opacity:0;}}
@keyframes pulse-ring{0%{box-shadow:0 0 0 0 rgba(0,229,255,0.35);}70%{box-shadow:0 0 0 14px rgba(0,229,255,0);}100%{box-shadow:0 0 0 0 rgba(0,229,255,0);}}
@keyframes scan-line{0%{top:-5%;}100%{top:105%;}}
@keyframes glow-breathe{0%,100%{text-shadow:0 0 18px rgba(0,229,255,0.5),0 0 40px rgba(0,229,255,0.2);}50%{text-shadow:0 0 30px rgba(0,229,255,0.9),0 0 70px rgba(0,229,255,0.35);}}
</style>""", unsafe_allow_html=True)

# ── CRT scan line ──
st.markdown(
    '<div style="position:fixed;top:0;left:0;right:0;bottom:0;pointer-events:none;z-index:9999;'
    'background:repeating-linear-gradient(0deg,transparent,transparent 3px,rgba(0,0,0,0.04) 3px,rgba(0,0,0,0.04) 4px);"></div>',
    unsafe_allow_html=True,
)

# ─────────────────────────────────────────────────────────────
# SESSION STATE
# ─────────────────────────────────────────────────────────────
for _k, _v in {
    "mission": None, "commander": None, "mission_started": False,
    "show_heatmap": True, "show_survivors": False, "seed": DEMO_SEED, "step_delay": STEP_DELAY_DEFAULT,
}.items():
    if _k not in st.session_state:
        st.session_state[_k] = _v

# ─────────────────────────────────────────────────────────────
# HTML HELPERS
# ─────────────────────────────────────────────────────────────
_DRONE_NAME = {"drone_A": "ALPHA", "drone_B": "BETA", "drone_C": "GAMMA"}

def _ai_badge() -> str:
    if _HAS_API_KEY:
        return (
            '<span style="display:inline-flex;align-items:center;gap:7px;'
            'font-family:Orbitron,monospace;font-size:8px;color:#00FFA0;'
            'border:1px solid rgba(0,255,160,0.3);padding:5px 16px;'
            'border-radius:30px;letter-spacing:2px;'
            'background:rgba(0,255,160,0.06);box-shadow:0 0 14px rgba(0,255,160,0.15);">'
            '<span style="width:6px;height:6px;border-radius:50%;background:#00FFA0;'
            'box-shadow:0 0 8px #00FFA0;animation:pulse-ring 2s infinite;display:inline-block;"></span>'
            'LLM ONLINE</span>'
        )
    return (
        '<span style="display:inline-flex;align-items:center;gap:7px;'
        'font-family:Orbitron,monospace;font-size:8px;color:#F87171;'
        'border:1px solid rgba(248,113,113,0.3);padding:5px 16px;'
        'border-radius:30px;letter-spacing:2px;background:rgba(248,113,113,0.05);">'
        '<span style="width:6px;height:6px;border-radius:50%;background:#F87171;'
        'box-shadow:0 0 8px #F87171;display:inline-block;"></span>'
        'NO API KEY — SET IN .env</span>'
    )

def _section_title(title: str, color: str = "#00E5FF", icon: str = "◈") -> str:
    return (
        f'<div style="display:flex;align-items:center;gap:10px;margin-bottom:18px;padding-bottom:12px;'
        f'border-bottom:1px solid rgba(255,255,255,0.05);">'
        f'<span style="color:{color};font-size:10px;opacity:0.7;">{icon}</span>'
        f'<span style="color:{color};font-family:Orbitron,monospace;font-size:9px;font-weight:700;'
        f'letter-spacing:4px;text-transform:uppercase;text-shadow:0 0 10px {color}44;">{title}</span>'
        f'<div style="flex:1;height:1px;background:linear-gradient(90deg,{color}20,transparent);margin-left:6px;"></div>'
        f'</div>'
    )

def _metric_card(label: str, value: str, color: str, icon: str = "") -> str:
    return (
        f'<div style="flex:1;background:rgba(6,12,30,0.95);'
        f'border:1px solid rgba(255,255,255,0.06);border-top:2px solid {color};'
        f'border-radius:10px;padding:18px 20px 16px;'
        f'box-shadow:0 4px 24px rgba(0,0,0,0.4),inset 0 1px 0 rgba(255,255,255,0.04);">'
        f'<div style="color:{color};font-size:16px;margin-bottom:10px;opacity:0.7;">{icon}</div>'
        f'<div style="color:rgba(255,255,255,0.35);font-family:Orbitron,monospace;font-size:7.5px;'
        f'letter-spacing:3px;text-transform:uppercase;margin-bottom:8px;">{label}</div>'
        f'<div style="color:{color};font-family:Orbitron,monospace;font-size:24px;font-weight:700;'
        f'line-height:1;text-shadow:0 0 20px {color}55;">{value}</div>'
        f'</div>'
    )

def _progress_bar(pct: float) -> str:
    p = max(0.0, min(100.0, pct))
    return (
        '<div style="background:rgba(6,12,30,0.8);border:1px solid rgba(255,255,255,0.06);'
        'border-radius:10px;padding:16px 20px;margin-top:10px;">'
        '<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">'
        '<span style="font-family:Orbitron,monospace;font-size:8px;letter-spacing:3px;'
        'color:rgba(255,255,255,0.35);text-transform:uppercase;">Mission Progress</span>'
        f'<span style="font-family:Orbitron,monospace;font-size:11px;font-weight:700;color:#00E5FF;">{p:.0f}%</span>'
        '</div>'
        '<div style="background:rgba(255,255,255,0.05);border-radius:6px;height:8px;overflow:hidden;">'
        f'<div style="background:linear-gradient(90deg,#00E5FF,#9B59F5,#FF6B9D);'
        f'width:{p:.1f}%;height:8px;border-radius:6px;'
        f'box-shadow:0 0 16px rgba(0,229,255,0.5);transition:width .6s ease;"></div>'
        '</div></div>'
    )

def _drone_card(drone, color: str, status_bg: str, status_fg: str, bar_col: str, batt_norm: float) -> str:
    name   = _DRONE_NAME.get(drone.id, drone.id[-1].upper())
    sv     = drone.status.value.upper()
    batt   = drone.battery_level
    warn   = " ⚡" if batt < BATTERY_LOW_THRESHOLD else ""
    task   = (drone.current_task or "—")[:36]
    pos    = f"({drone.position[0]:02d}, {drone.position[1]:02d})"
    bar_w  = f"{batt_norm*100:.0f}"
    failed = drone.status.value == "failed"
    opacity = "0.45" if failed else "1"
    return (
        f'<div style="background:rgba(6,12,30,0.95);'
        f'border:1px solid rgba(255,255,255,0.05);border-left:3px solid {color};'
        f'border-radius:10px;padding:16px 18px 14px;margin-bottom:10px;opacity:{opacity};'
        f'box-shadow:0 2px 16px rgba(0,0,0,0.35);">'
        # header row
        f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;">'
        f'<div style="display:flex;align-items:center;gap:8px;">'
        f'<div style="width:8px;height:8px;border-radius:50%;background:{color};'
        f'box-shadow:0 0 10px {color};"></div>'
        f'<span style="font-family:Orbitron,monospace;font-size:12px;font-weight:700;'
        f'color:{color};letter-spacing:3px;">{name}</span>'
        f'</div>'
        f'<span style="background:{status_bg}18;color:{status_fg};font-family:Orbitron,monospace;'
        f'padding:3px 10px;border-radius:20px;font-size:7px;font-weight:700;letter-spacing:1.5px;'
        f'border:1px solid {status_bg}44;">{sv}</span>'
        f'</div>'
        # stats grid
        f'<div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:12px;">'
        f'<div style="background:rgba(0,0,0,0.3);border-radius:6px;padding:8px 10px;">'
        f'<div style="font-family:Orbitron,monospace;font-size:7px;letter-spacing:2px;'
        f'color:rgba(255,255,255,0.25);margin-bottom:4px;">POSITION</div>'
        f'<div style="font-family:Share Tech Mono,monospace;font-size:12px;color:#7AB8D4;">{pos}</div>'
        f'</div>'
        f'<div style="background:rgba(0,0,0,0.3);border-radius:6px;padding:8px 10px;">'
        f'<div style="font-family:Orbitron,monospace;font-size:7px;letter-spacing:2px;'
        f'color:rgba(255,255,255,0.25);margin-bottom:4px;">BATTERY</div>'
        f'<div style="font-family:Share Tech Mono,monospace;font-size:12px;color:{bar_col};">{batt:.0f}%{warn}</div>'
        f'</div>'
        f'</div>'
        # battery bar
        f'<div style="background:rgba(0,0,0,0.4);border-radius:4px;height:4px;overflow:hidden;margin-bottom:10px;">'
        f'<div style="background:linear-gradient(90deg,{bar_col},{bar_col}66);'
        f'width:{bar_w}%;height:4px;border-radius:4px;box-shadow:0 0 8px {bar_col}88;"></div></div>'
        # task
        f'<div style="font-family:Share Tech Mono,monospace;font-size:10px;'
        f'color:rgba(255,255,255,0.3);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">'
        f'{task}</div>'
        f'</div>'
    )

# ─────────────────────────────────────────────────────────────
# ① HEADER
# ─────────────────────────────────────────────────────────────
st.markdown(
    '<div style="text-align:center;padding:32px 0 22px;position:relative;">'
    # top accent line
    '<div style="position:absolute;top:0;left:50%;transform:translateX(-50%);width:300px;height:2px;'
    'background:linear-gradient(90deg,transparent,#00E5FF,#9B59F5,transparent);"></div>'
    # title
    '<div style="font-family:Orbitron,monospace;font-size:clamp(2rem,3.5vw,3rem);'
    'font-weight:900;color:#E8F4FF;letter-spacing:12px;margin-bottom:4px;'
    'animation:glow-breathe 4s ease-in-out infinite;">'
    '<span style="color:#00E5FF;">AEGIS</span>'
    '<span style="color:rgba(255,255,255,0.15);margin:0 2px;">|</span>'
    '<span style="color:#9B59F5;">SWARM</span>'
    '</div>'
    # subtitle
    '<div style="font-family:Inter,monospace;color:rgba(255,255,255,0.3);font-size:0.7rem;'
    'letter-spacing:7px;text-transform:uppercase;margin-bottom:16px;font-weight:300;">'
    'Autonomous Disaster Rescue Intelligence</div>'
    # badge
    f'<div id="ai-badge-wrap" style="display:flex;justify-content:center;gap:10px;flex-wrap:wrap;">'
    + _ai_badge() +
    f'<span style="display:inline-flex;align-items:center;gap:6px;font-family:Share Tech Mono,monospace;'
    f'font-size:8px;color:rgba(155,89,245,0.7);border:1px solid rgba(155,89,245,0.2);'
    f'padding:5px 14px;border-radius:30px;background:rgba(155,89,245,0.05);">'
    f'LangGraph ReAct · {LLM_MODEL} · T={LLM_TEMPERATURE} · MaxIter={LLM_MAX_ITERATIONS}</span>'
    + '</div>'
    '</div>',
    unsafe_allow_html=True,
)

st.divider()

# ─────────────────────────────────────────────────────────────
# ② COMMAND CONSOLE
# ─────────────────────────────────────────────────────────────
st.markdown(
    '<div style="display:flex;align-items:center;gap:10px;margin-bottom:14px;">'
    '<span style="font-family:Orbitron,monospace;font-size:7.5px;letter-spacing:3px;'
    'color:rgba(255,255,255,0.2);text-transform:uppercase;">Mission Parameters</span>'
    '<div style="flex:1;height:1px;background:rgba(255,255,255,0.05);"></div>'
    '</div>',
    unsafe_allow_html=True,
)

cc1, cc2, cc3, cc4 = st.columns([1.4, 1.4, 3.4, 2])

with cc1:
    seed_val = st.number_input("Grid Seed", min_value=0, max_value=9999,
                                value=st.session_state.seed, step=1)
    st.session_state.seed = int(seed_val)

with cc2:
    show_heat = st.checkbox("Thermal Overlay", value=st.session_state.show_heatmap)
    st.session_state.show_heatmap = show_heat
    show_surv = st.checkbox("Reveal All Survivors", value=st.session_state.show_survivors)
    st.session_state.show_survivors = show_surv

with cc3:
    step_delay = st.slider(
        "Mission Speed — pause between steps",
        min_value=0.05, max_value=1.5,
        value=st.session_state.step_delay,
        step=0.05, format="%.2fs",
    )
    st.session_state.step_delay = step_delay
    _cmd = st.session_state.get("commander")
    if _cmd is not None:
        _cmd.step_delay = step_delay

with cc4:
    st.markdown("<div style='height:20px;'></div>", unsafe_allow_html=True)
    if not st.session_state.mission_started:
        if st.button("▶  INITIATE MISSION", type="primary", use_container_width=True):
            if not _HAS_API_KEY:
                st.error("No LLM API key found. Add GOOGLE_API_KEY, ANTHROPIC_API_KEY, or OPENAI_API_KEY to your .env file.")
                st.stop()
            mission = initialize_mission(seed=st.session_state.seed)
            st.session_state.mission = mission
            try:
                commander = build_commander()
                commander.step_delay = st.session_state.step_delay
                commander.initialize()
            except Exception as e:
                st.error(f"Commander init failed: {e}")
                st.stop()
            commander.start()
            st.session_state.commander = commander
            st.session_state.mission_started = True
            st.rerun()
    else:
        if st.button("■  ABORT & RESET", type="secondary", use_container_width=True):
            if st.session_state.commander:
                st.session_state.commander.stop()
            st.session_state.mission              = None
            st.session_state.commander            = None
            st.session_state.mission_started      = False
            st.session_state._final_render_done   = False
            st.rerun()

st.divider()

# ─────────────────────────────────────────────────────────────
# ③ PRE-LAUNCH IDLE SCREEN
# ─────────────────────────────────────────────────────────────
if not st.session_state.mission_started:
    st.markdown(
        # outer wrapper
        '<div style="padding:60px 40px 80px;text-align:center;">'

        # ── status badge ──
        '<div style="display:inline-flex;align-items:center;gap:10px;'
        'background:rgba(0,229,255,0.05);border:1px solid rgba(0,229,255,0.15);'
        'border-radius:30px;padding:8px 24px;margin-bottom:48px;">'
        '<span style="width:8px;height:8px;border-radius:50%;background:#00E5FF;'
        'box-shadow:0 0 10px #00E5FF;animation:pulse-ring 2s infinite;display:inline-block;"></span>'
        '<span style="font-family:Orbitron,monospace;font-size:9px;letter-spacing:3px;'
        'color:#00E5FF;text-transform:uppercase;">Systems Nominal — Awaiting Orders</span>'
        '</div>'

        # ── stats row ──
        '<div style="display:flex;justify-content:center;align-items:stretch;gap:1px;'
        'max-width:700px;margin:0 auto 56px;">'

        # stat 1
        '<div style="flex:1;background:rgba(6,12,30,0.8);border:1px solid rgba(0,229,255,0.12);'
        'border-radius:12px 2px 2px 12px;padding:40px 20px;">'
        '<div style="font-family:Orbitron,monospace;font-size:3.5rem;font-weight:900;'
        'color:#00E5FF;text-shadow:0 0 30px rgba(0,229,255,0.5);line-height:1;margin-bottom:10px;">3</div>'
        '<div style="font-family:Inter,sans-serif;font-size:0.65rem;letter-spacing:4px;'
        'color:rgba(255,255,255,0.35);text-transform:uppercase;font-weight:500;">Drones</div>'
        '</div>'

        # divider
        '<div style="width:1px;background:rgba(255,255,255,0.05);flex-shrink:0;"></div>'

        # stat 2
        '<div style="flex:1;background:rgba(6,12,30,0.8);border-top:1px solid rgba(155,89,245,0.12);'
        'border-bottom:1px solid rgba(155,89,245,0.12);padding:40px 20px;">'
        '<div style="font-family:Orbitron,monospace;font-size:3.5rem;font-weight:900;'
        'color:#9B59F5;text-shadow:0 0 30px rgba(155,89,245,0.5);line-height:1;margin-bottom:10px;">20²</div>'
        '<div style="font-family:Inter,sans-serif;font-size:0.65rem;letter-spacing:4px;'
        'color:rgba(255,255,255,0.35);text-transform:uppercase;font-weight:500;">Grid</div>'
        '</div>'

        # divider
        '<div style="width:1px;background:rgba(255,255,255,0.05);flex-shrink:0;"></div>'

        # stat 3
        '<div style="flex:1;background:rgba(6,12,30,0.8);border:1px solid rgba(0,255,160,0.12);'
        'border-radius:2px 12px 12px 2px;padding:40px 20px;">'
        '<div style="font-family:Orbitron,monospace;font-size:3.5rem;font-weight:900;'
        'color:#00FFA0;text-shadow:0 0 30px rgba(0,255,160,0.5);line-height:1;margin-bottom:10px;">8</div>'
        '<div style="font-family:Inter,sans-serif;font-size:0.65rem;letter-spacing:4px;'
        'color:rgba(255,255,255,0.35);text-transform:uppercase;font-weight:500;">Survivors</div>'
        '</div>'

        '</div>'  # end stats row

        # ── CTA ──
        '<div style="font-family:Inter,sans-serif;color:rgba(255,255,255,0.25);'
        'font-size:0.75rem;letter-spacing:2px;">'
        'Configure parameters above, then press <strong style="color:rgba(155,89,245,0.7);">'
        '▶ INITIATE MISSION</strong> to deploy the swarm'
        '</div>'

        '</div>',  # end outer wrapper
        unsafe_allow_html=True,
    )
    st.stop()

# ─────────────────────────────────────────────────────────────
# ④ LIVE STATE
# ─────────────────────────────────────────────────────────────
state = get_state()
if state is None:
    st.error("Mission state not found — please reset and re-launch.")
    st.stop()

# Snapshot volatile counters once — prevents mid-render race conditions where the
# commander thread updates survivors_rescued between two separate attribute reads.
_rescued_snap = state.survivors_rescued
_total_snap   = state.survivors_total

drones        = state.fleet.get_all_drones()
active_drones = sum(1 for d in drones if d.is_operational())
total_scans   = sum(d.scan_count for d in drones)
remaining     = _total_snap - _rescued_snap
progress_pct  = (_rescued_snap / max(_total_snap, 1)) * 100

# ─────────────────────────────────────────────────────────────
# ⑤ MISSION-COMPLETE BANNER
# ─────────────────────────────────────────────────────────────
if state.mission_complete:
    st.markdown(
        '<div style="background:linear-gradient(90deg,rgba(0,255,160,0.07),rgba(0,229,255,0.05),rgba(0,255,160,0.07));'
        'border:1px solid rgba(0,255,160,0.2);border-left:4px solid #00FFA0;border-radius:10px;'
        'padding:18px 28px;margin-bottom:16px;text-align:center;">'
        f'<span style="font-family:Orbitron,monospace;font-size:12px;font-weight:700;'
        f'color:#00FFA0;letter-spacing:5px;text-shadow:0 0 20px rgba(0,255,160,0.6);">'
        f'★  MISSION COMPLETE — ALL {_total_snap} SURVIVORS EXTRACTED IN {state.tick} TICKS  ★'
        f'</span></div>',
        unsafe_allow_html=True,
    )

# ─────────────────────────────────────────────────────────────
# ⑥ METRICS
# ─────────────────────────────────────────────────────────────
if state.mission_complete:
    s_val, s_col = "COMPLETE", "#00FFA0"
elif state.mission_active:
    s_val, s_col = "ACTIVE",   "#FF6B9D"
else:
    s_val, s_col = "STANDBY",  "#FFB800"

rem_col = "#FFB800" if remaining > 0 else "#00FFA0"
drn_col = "#00FFA0" if active_drones == 3 else ("#FFB800" if active_drones > 0 else "#F87171")

st.markdown(
    '<div style="display:flex;gap:10px;margin-bottom:10px;">'
    + _metric_card("Mission Tick",  f"{state.tick:04d}",                               "#00E5FF", "⏱")
    + _metric_card("Rescued",       f"{_rescued_snap} / {_total_snap}", "#00FFA0", "✦")
    + _metric_card("Remaining",     str(remaining),                                    rem_col,   "◎")
    + _metric_card("Active Drones", f"{active_drones} / 3",                            drn_col,   "⬡")
    + _metric_card("Total Scans",   str(total_scans),                                  "#9B59F5", "◈")
    + _metric_card("Status",        s_val,                                             s_col,     "▶")
    + '</div>'
    + _progress_bar(progress_pct),
    unsafe_allow_html=True,
)

st.divider()

# ─────────────────────────────────────────────────────────────
# ⑦ AFTERSHOCK ALERT BANNER
# ─────────────────────────────────────────────────────────────
if state.aftershock_count > 0 and (state.tick - state.last_aftershock_tick) <= 4:
    st.markdown(
        f'<div style="background:linear-gradient(90deg,rgba(255,69,0,0.12),rgba(255,69,0,0.06));'
        f'border:1px solid rgba(255,69,0,0.4);border-left:4px solid #FF4500;border-radius:10px;'
        f'padding:14px 24px;margin-bottom:12px;display:flex;align-items:center;gap:16px;">'
        f'<span style="font-size:22px;">⚠</span>'
        f'<div>'
        f'<div style="font-family:Orbitron,monospace;font-size:10px;font-weight:700;'
        f'color:#FF4500;letter-spacing:4px;margin-bottom:4px;">AFTERSHOCK DETECTED</div>'
        f'<div style="font-family:Share Tech Mono,monospace;font-size:11px;color:rgba(255,180,140,0.8);">'
        f'New collapse event at tick {state.last_aftershock_tick} — heatmap updated, '
        f'Commander re-routing swarm.</div>'
        f'</div>'
        f'<div style="margin-left:auto;font-family:Orbitron,monospace;font-size:20px;'
        f'font-weight:900;color:#FF4500;">×{state.aftershock_count}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

# ─────────────────────────────────────────────────────────────
# ⑧ MAIN LAYOUT
# ─────────────────────────────────────────────────────────────
map_col, status_col, log_col = st.columns([5.2, 2.3, 3.5])

# ── MAP ──────────────────────────────────────────────────────
with map_col:
    st.markdown(_section_title("Disaster Grid — Live Feed", "#00E5FF", "◉"), unsafe_allow_html=True)
    heatmap_arr = state.heatmap.get_numpy() if st.session_state.show_heatmap else None
    fig = render_grid(
        env=state.environment,
        drones=drones,
        heatmap_array=heatmap_arr,
        show_heatmap=st.session_state.show_heatmap,
        show_hidden_survivors=st.session_state.show_survivors,
    )
    st.pyplot(fig, width="stretch")
    import matplotlib.pyplot as _plt
    _plt.close(fig)

# ── DRONE STATUS ─────────────────────────────────────────────
with status_col:
    st.markdown(_section_title("Drone Fleet", "#9B59F5", "⬡"), unsafe_allow_html=True)

    _STATUS_STYLE = {
        "idle":      ("#00FFA0",  "#00FFA0"),
        "searching": ("#00E5FF",  "#00E5FF"),
        "returning": ("#FFB800",  "#FFB800"),
        "assisting": ("#9B59F5",  "#C084FC"),
        "failed":    ("#F87171",  "#F87171"),
    }

    for i, drone in enumerate(drones):
        color         = DRONE_COLORS[i % len(DRONE_COLORS)]
        sv            = drone.status.value
        b_bg, b_fg    = _STATUS_STYLE.get(sv, ("#2A5070", "#7AB8D4"))
        batt          = drone.battery_level
        bn            = max(0.0, min(1.0, batt / 100.0))
        bar_col       = "#00FFA0" if bn > 0.5 else ("#FFB800" if bn > 0.25 else "#F87171")
        st.markdown(_drone_card(drone, color, b_bg, b_fg, bar_col, bn), unsafe_allow_html=True)

    # ── Threat zones ──
    if st.session_state.show_heatmap:
        st.markdown("<div style='margin-top:4px;'></div>", unsafe_allow_html=True)
        st.markdown(_section_title("Threat Zones", "#FF6B9D", "⚡"), unsafe_allow_html=True)
        for x, y, p in state.heatmap.get_top_zones(n=5):
            w = int(p * 100)
            pct_col = "#F87171" if p > 0.6 else ("#FFB800" if p > 0.3 else "#7AB8D4")
            st.markdown(
                f'<div style="display:flex;align-items:center;gap:10px;margin-bottom:8px;">'
                f'<span style="color:rgba(255,255,255,0.4);font-family:Share Tech Mono,monospace;'
                f'font-size:10px;min-width:52px;">({x:02d},{y:02d})</span>'
                f'<div style="flex:1;background:rgba(255,255,255,0.05);border-radius:4px;height:4px;">'
                f'<div style="background:linear-gradient(90deg,#FF6B9D,#FF6B9D55);'
                f'width:{w}%;height:4px;border-radius:4px;box-shadow:0 0 6px rgba(255,107,157,0.4);"></div></div>'
                f'<span style="color:{pct_col};font-family:Share Tech Mono,monospace;'
                f'font-size:10px;min-width:34px;text-align:right;font-weight:600;">{p:.2f}</span>'
                f'</div>',
                unsafe_allow_html=True,
            )

    # ── Live Performance Analytics ──
    st.markdown("<div style='margin-top:12px;'></div>", unsafe_allow_html=True)
    st.markdown(_section_title("Live Analytics", "#FFB800", "◈"), unsafe_allow_html=True)
    total_cells = sum(1 for c in state.environment.cells.values()
                      if c.cell_type.value != "obstacle")
    _cov = min(100.0, state.cells_scanned_total / max(total_cells, 1) * 100)
    _resc = _rescued_snap
    _total = _total_snap
    _eff = round(_resc / max(state.cells_scanned_total / 25, 0.01), 2)
    _attempts = state.detection_attempts
    _hits = state.detection_hits
    _actual_fn = round((1 - _hits / max(_attempts, 1)) * 100, 1) if _attempts else None
    _fn_str = (f"{_actual_fn}%  (n={_attempts})" if _actual_fn is not None
               else f"—  (design: {round((1-DETECTION_PROBABILITY)*100,0):.0f}%)")
    _guided = state.heatmap_guided_finds
    _guide_pct = round(_guided / max(_hits, 1) * 100, 0) if _hits else 0
    _scan_area = (2 * SCAN_RADIUS + 1) ** 2
    _random_eff = round((_total / max(total_cells, 1)) * _scan_area, 3)
    for _lbl, _val, _col in [
        ("Rescue Rate",        f"{_resc}/{_total}  ({int(_resc/max(_total,1)*100)}%)", "#00FFA0"),
        ("Grid Coverage",      f"{_cov:.1f}%",                                         "#9B59F5"),
        ("Scan Efficiency",    f"{_eff} finds/25 cells",                               "#00E5FF"),
        ("Actual FN Rate",     _fn_str,                                                "#FFB800"),
        ("Heatmap Guidance",   f"{_guide_pct:.0f}% finds in top-10 zones",            "#FF9F43"),
        ("vs Random Baseline", f"random≈{_random_eff} finds/25 cells",                "#7AB8D4"),
    ]:
        st.markdown(
            f'<div style="display:flex;justify-content:space-between;align-items:center;'
            f'padding:5px 0;border-bottom:1px solid rgba(255,255,255,0.04);">'
            f'<span style="font-family:Share Tech Mono,monospace;font-size:9px;color:rgba(255,255,255,0.35);">{_lbl}</span>'
            f'<span style="font-family:Share Tech Mono,monospace;font-size:9px;color:{_col};font-weight:600;">{_val}</span>'
            f'</div>',
            unsafe_allow_html=True,
        )

# ── AI LOG ────────────────────────────────────────────────────
with log_col:
    st.markdown(_section_title("Explainable AI — Mission Log", "#C084FC", "◈"), unsafe_allow_html=True)
    log_html = render_log_html(state.get_recent_logs(n=80), max_entries=60)
    st.markdown(
        '<div style="height:640px;overflow-y:auto;'
        'background:rgba(4,2,16,0.95);'
        'border:1px solid rgba(255,255,255,0.05);border-top:2px solid rgba(192,132,252,0.4);'
        'border-radius:10px;padding:16px 14px;">'
        + log_html +
        '<div style="text-align:center;margin-top:12px;color:rgba(192,132,252,0.3);'
        'font-size:14px;animation:blink 1.2s infinite;">▮</div>'
        '</div>',
        unsafe_allow_html=True,
    )

# ─────────────────────────────────────────────────────────────
# ⑨ OPERATOR COMMAND CHANNEL
# ─────────────────────────────────────────────────────────────
st.divider()
st.markdown(_section_title("Operator Command Channel — Human in the Loop", "#E879F9", "⌨"), unsafe_allow_html=True)

op_hint = (
    "Type a command (e.g. 'Send Alpha to 15, 12' · 'Focus Beta on wreckage northeast' · "
    "'Redirect Gamma to 8,17')"
)
operator_msg = st.chat_input(op_hint)
if operator_msg:
    with state._lock:
        state.operator_messages.append(operator_msg)
    st.toast(f"⌨ Command sent to Commander: {operator_msg[:60]}", icon="📡")

# Show last 5 operator commands from log
op_logs = [e for e in state.get_recent_logs(n=100)
           if e.get("type") == "operator_command"][-5:]
if op_logs:
    st.markdown(
        '<div style="margin-top:10px;display:flex;flex-direction:column;gap:6px;">',
        unsafe_allow_html=True,
    )
    for entry in reversed(op_logs):
        st.markdown(
            f'<div style="background:rgba(232,121,249,0.06);border:1px solid rgba(232,121,249,0.2);'
            f'border-left:3px solid #E879F9;border-radius:6px;padding:8px 14px;'
            f'font-family:Share Tech Mono,monospace;font-size:11px;">'
            f'<span style="color:rgba(232,121,249,0.5);font-size:9px;margin-right:10px;">T{entry["tick"]:04d}</span>'
            f'<span style="color:rgba(232,121,249,0.9);">⌨</span>'
            f'<span style="color:rgba(255,255,255,0.65);margin-left:8px;">{entry["reasoning"]}</span>'
            f'</div>',
            unsafe_allow_html=True,
        )
    st.markdown('</div>', unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────
# ⑩ MISSION DEBRIEF (shown only when complete)
# ─────────────────────────────────────────────────────────────
if state.mission_complete:
    import matplotlib.pyplot as _plt
    import numpy as _np

    st.divider()
    st.markdown(_section_title("Mission Debrief — Post-Operation Analytics", "#FFB800", "★"), unsafe_allow_html=True)

    # ── Efficiency score ──
    total_scannable = sum(
        1 for c in state.environment.cells.values()
        if c.cell_type.value not in ("obstacle",)
    )
    coverage_pct = min(100, round(state.cells_scanned_total / max(total_scannable, 1) * 100, 1))
    time_bonus   = max(0, 1 - state.tick / 300)
    efficiency   = round((_rescued_snap / max(_total_snap, 1)) * 70
                         + time_bonus * 20 + (coverage_pct / 100) * 10, 1)
    eff_col = "#00FFA0" if efficiency >= 80 else ("#FFB800" if efficiency >= 55 else "#F87171")

    st.markdown(
        '<div style="display:flex;gap:10px;margin-bottom:16px;">'
        + _metric_card("Efficiency Score", f"{efficiency}%", eff_col, "★")
        + _metric_card("Ticks Elapsed",    str(state.tick),  "#00E5FF", "⏱")
        + _metric_card("Grid Coverage",    f"{coverage_pct}%", "#9B59F5", "◎")
        + _metric_card("Aftershocks",      str(state.aftershock_count), "#FF4500", "⚠")
        + _metric_card("Cells Scanned",    str(state.cells_scanned_total), "#7AB8D4", "◈")
        + _metric_card("Survivors",        f"{_rescued_snap}/{_total_snap}", "#00FFA0", "✦")
        + '</div>',
        unsafe_allow_html=True,
    )

    # ── Charts ──
    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        # Per-drone performance bar chart
        drone_names   = [_DRONE_NAME.get(d.id, d.id) for d in drones]
        drone_scans   = [d.scan_count for d in drones]
        drone_steps   = [d.steps_taken for d in drones]
        drone_colors  = DRONE_COLORS[:len(drones)]

        fig_d, ax_d = _plt.subplots(figsize=(5, 3.2), facecolor="#06080F")
        ax_d.set_facecolor("#06080F")
        x = _np.arange(len(drone_names))
        w = 0.38
        bars1 = ax_d.bar(x - w/2, drone_scans, w, label="Scans",
                         color=[c + "CC" for c in drone_colors], edgecolor="#FFFFFF22")
        bars2 = ax_d.bar(x + w/2, drone_steps, w, label="Steps",
                         color=[c + "55" for c in drone_colors], edgecolor="#FFFFFF22")
        ax_d.set_xticks(x)
        ax_d.set_xticklabels(drone_names, color="#94A3B8", fontsize=8, fontfamily="monospace")
        ax_d.tick_params(colors="#4A5568", labelsize=7)
        ax_d.spines[:].set_color("#1E293B")
        ax_d.set_facecolor("#06080F")
        for spine in ax_d.spines.values():
            spine.set_color("#1E293B")
        ax_d.yaxis.label.set_color("#64748B")
        ax_d.tick_params(axis="y", colors="#4A5568")
        ax_d.set_title("Per-Drone Performance", color="#94A3B8",
                       fontsize=9, fontfamily="monospace", pad=8)
        leg = ax_d.legend(fontsize=7, facecolor="#0F172A", edgecolor="#1E293B",
                          labelcolor="#94A3B8")
        _plt.tight_layout(pad=0.6)
        st.pyplot(fig_d, width="stretch")
        _plt.close(fig_d)

    with chart_col2:
        # Rescue timeline scatter
        fig_t, ax_t = _plt.subplots(figsize=(5, 3.2), facecolor="#06080F")
        ax_t.set_facecolor("#06080F")
        if state.rescue_timeline:
            ticks_r = [e["tick"] for e in state.rescue_timeline]
            idxs    = list(range(1, len(ticks_r) + 1))
            ax_t.step(ticks_r, idxs, where="post",
                      color="#00FFA0", linewidth=2, zorder=3)
            ax_t.scatter(ticks_r, idxs, color="#00FFA0", s=60,
                         zorder=4, edgecolors="#FFFFFF55", linewidths=0.8)
            ax_t.fill_between(ticks_r, idxs, step="post",
                              color="#00FFA0", alpha=0.08)
        ax_t.set_xlabel("Tick", color="#64748B", fontsize=7)
        ax_t.set_ylabel("Survivors Rescued", color="#64748B", fontsize=7)
        ax_t.tick_params(colors="#4A5568", labelsize=7)
        for spine in ax_t.spines.values():
            spine.set_color("#1E293B")
        ax_t.set_title("Rescue Timeline", color="#94A3B8",
                       fontsize=9, fontfamily="monospace", pad=8)
        _plt.tight_layout(pad=0.6)
        st.pyplot(fig_t, width="stretch")
        _plt.close(fig_t)

    # ── Sensor & Data Model card ──
    st.markdown(
        f'<div style="display:flex;gap:12px;margin-top:14px;flex-wrap:wrap;">'
        # Sensor noise model
        f'<div style="flex:1;min-width:220px;background:rgba(6,12,30,0.95);border:1px solid rgba(0,229,255,0.12);'
        f'border-top:2px solid #00E5FF;border-radius:10px;padding:16px 20px;">'
        f'<div style="font-family:Orbitron,monospace;font-size:7.5px;letter-spacing:3px;color:#00E5FF;margin-bottom:10px;">◈ SENSOR & NOISE MODEL</div>'
        f'<div style="font-family:Share Tech Mono,monospace;font-size:10px;color:rgba(255,255,255,0.55);line-height:2;">'
        f'Detection probability: <span style="color:#00E5FF;">{DETECTION_PROBABILITY*100:.0f}%</span> (15% false-negative rate)<br>'
        f'Scan radius: <span style="color:#00E5FF;">{SCAN_RADIUS}</span> cells (Manhattan distance)<br>'
        f'Heatmap prior — collapsed: <span style="color:#FFB800;">{PROB_COLLAPSED_BUILDING}</span>  empty: 0.10<br>'
        f'Bayesian update on empty scan: ×<span style="color:#9B59F5;">{PROB_SCANNED_EMPTY_FACTOR}</span> (min 0.05)<br>'
        f'Dynamic events: aftershocks add new survivors mid-mission'
        f'</div></div>'
        # Scalability & architecture
        f'<div style="flex:1;min-width:220px;background:rgba(6,12,30,0.95);border:1px solid rgba(155,89,245,0.12);'
        f'border-top:2px solid #9B59F5;border-radius:10px;padding:16px 20px;">'
        f'<div style="font-family:Orbitron,monospace;font-size:7.5px;letter-spacing:3px;color:#9B59F5;margin-bottom:10px;">⬡ ARCHITECTURE & SCALABILITY</div>'
        f'<div style="font-family:Share Tech Mono,monospace;font-size:10px;color:rgba(255,255,255,0.55);line-height:2;">'
        f'Framework: <span style="color:#9B59F5;">LangGraph ReAct</span> + FastMCP (in-process JSON-RPC)<br>'
        f'Model: <span style="color:#9B59F5;">{LLM_MODEL}</span>  T={LLM_TEMPERATURE}  MaxIter={LLM_MAX_ITERATIONS}<br>'
        f'Scale path: swap InProcessMCPClient → network MCP for real drones<br>'
        f'Drone count: config-driven (DRONE_IDS list) — add drones in one line<br>'
        f'Grid size: config-driven (GRID_WIDTH/HEIGHT) — supports any N×N'
        f'</div></div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    # ── AI debrief summary ──
    drone_summary = "  ".join(
        f"{_DRONE_NAME.get(d.id, d.id)}: {d.scan_count} scans, "
        f"{d.survivors_found} rescued, {d.steps_taken} steps"
        for d in drones
    )
    st.markdown(
        f'<div style="background:rgba(6,12,30,0.95);border:1px solid rgba(255,184,0,0.15);'
        f'border-top:2px solid #FFB800;border-radius:10px;padding:20px 24px;margin-top:10px;">'
        f'<div style="font-family:Orbitron,monospace;font-size:8px;letter-spacing:3px;'
        f'color:#FFB800;margin-bottom:12px;">◈ POST-MISSION COMMANDER REPORT</div>'
        f'<div style="font-family:Share Tech Mono,monospace;font-size:12px;'
        f'color:rgba(255,255,255,0.7);line-height:1.8;">'
        f'Mission concluded at tick <strong style="color:#00E5FF;">{state.tick}</strong>. '
        f'All <strong style="color:#00FFA0;">{_rescued_snap}</strong> survivors extracted '
        f'across <strong style="color:#9B59F5;">{state.aftershock_count}</strong> aftershock event(s). '
        f'Grid coverage: <strong style="color:#9B59F5;">{coverage_pct}%</strong>. '
        f'Overall efficiency rating: <strong style="color:{eff_col};">{efficiency}%</strong>.<br><br>'
        f'<span style="color:rgba(255,255,255,0.4);">{drone_summary}</span>'
        f'</div></div>',
        unsafe_allow_html=True,
    )

# ─────────────────────────────────────────────────────────────
# AUTO-REFRESH
# ─────────────────────────────────────────────────────────────
if state.mission_active and not state.mission_complete:
    time.sleep(UI_REFRESH_INTERVAL)
    st.rerun()
elif state.mission_complete:
    # Force one final rerun so the last rescued cell renders green and all
    # counters reflect the fully-updated state before showing the celebration.
    if not st.session_state.get("_final_render_done"):
        st.session_state._final_render_done = True
        time.sleep(0.3)
        st.rerun()
    else:
        st.balloons()
