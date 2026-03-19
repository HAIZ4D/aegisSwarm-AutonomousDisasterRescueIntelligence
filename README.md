<div align="center">

# ⬡ AegisSwarm
### Autonomous Disaster Rescue Intelligence

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.40+-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://streamlit.io)
[![LangChain](https://img.shields.io/badge/LangChain-0.3+-1C3C3C?style=for-the-badge&logo=chainlink&logoColor=white)](https://langchain.com)
[![MCP](https://img.shields.io/badge/MCP-FastMCP-9B59F5?style=for-the-badge)](https://modelcontextprotocol.io)

---

**Team:** Sigma Coders · Universiti Putra Malaysia

**Hackathon Track:** Agentic AI · Decentralised Swarm Intelligence

**Case Study:** #3 — First Responder of the Future – Decentralised Swarm Intelligence

</div>

---

## 🌏 Problem Statement

ASEAN is one of the world's most disaster-prone regions, facing earthquakes, typhoons, floods, and droughts with increasing frequency. When disasters strike, three critical bottlenecks emerge:

| # | Challenge | Source |
|---|-----------|--------|
| 1 | **ASEAN faces frequent natural disasters** — the region's geography makes disaster response a major regional need | ASEAN Disaster Information Network (2024) |
| 2 | **Communication failures are a critical rescue challenge** — damaged infrastructure slows coordination and response time | UNESCAP |
| 3 | **AI coordination is increasingly essential** — digital and ICT-based disaster response is becoming indispensable in Asia-Pacific | UN Office for Disaster Risk Reduction (2025) |

> Traditional rescue operations rely on centralised coordination that breaks down exactly when it is needed most — when infrastructure is destroyed. **AegisSwarm** addresses this by deploying an autonomous AI swarm that operates without centralised communication, self-heals under failure, and locates survivors faster than human-directed search parties.

---

## 🎯 UN Sustainable Development Goals

<table>
<tr>
<td width="50%">

### SDG 9 — Industry, Innovation & Infrastructure
**Targets 9.1 & 9.5**

Build resilient infrastructure and foster innovation. AegisSwarm demonstrates AI-driven infrastructure for disaster response that operates even when physical infrastructure is destroyed.

</td>
<td width="50%">

### SDG 3 — Good Health & Well-being
**Target 3.d**

Strengthen capacity to manage health risks and emergencies. Faster survivor detection directly translates to higher survival rates in disaster scenarios.

</td>
</tr>
</table>

---

## 🚀 What is AegisSwarm?

AegisSwarm is a real-time AI system where a **LangGraph ReAct Commander Agent** autonomously coordinates a fleet of simulated rescue drones on a **20×20 disaster grid**. Every decision the AI makes is logged in plain English — making the reasoning fully transparent and explainable.

### Key Features

| Feature | Description |
|---------|-------------|
| 🤖 **Agentic AI** | LangGraph ReAct agent makes fully autonomous rescue decisions |
| 🐝 **Swarm Intelligence** | 3 drones cooperate in parallel, covering different zones simultaneously |
| 🔧 **MCP Tool Protocol** | All drone actions exposed as standardised AI tools via FastMCP |
| 🧠 **Bayesian Heatmap** | Probability engine guides drones to highest-likelihood survivor zones |
| 💡 **Explainable AI** | Every decision logged with human-readable reasoning in real time |
| ⚡ **Self-Healing Swarm** | System auto-reassigns tasks when drones fail or battery runs critical |
| 🌊 **Dynamic Events** | Mid-mission aftershocks collapse new buildings, adding survivors in real time |
| 📊 **Live Analytics** | Measured FN rate, grid coverage, scan efficiency, heatmap guidance score |

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    subgraph UI["🖥️  Streamlit Dashboard"]
        MAP["Grid Map\n20×20 Live Feed"]
        STATUS["Drone Fleet\nStatus Panel"]
        LOG["Explainable AI\nMission Log"]
        HEAT["Bayesian\nHeatmap Overlay"]
        ANALYTICS["Live Analytics\n& Mission Debrief"]
    end

    subgraph AGENT["🤖  Commander Agent (LangGraph ReAct)"]
        LLM["LLM\nClaude / Gemini / GPT-4o"]
        REASON["ReAct Reasoning Loop\nThink → Act → Observe"]
        MEMORY["Mission Memory\nMissionState Singleton"]
    end

    subgraph MCP["🔧  MCP Tool Layer (FastMCP)"]
        T1["move_to\n(drone_id, x, y)"]
        T2["scan_area\n(drone_id)"]
        T3["check_battery\n(drone_id)"]
        T4["return_to_base\n(drone_id)"]
        T5["get_mission_state\n()"]
        T6["mark_survivor_rescued\n(x, y)"]
    end

    subgraph SIM["⚙️  Simulation Engine"]
        ENV["Environment Map\nCells + Obstacles"]
        FLEET["Fleet Manager\nSelf-Healing Logic"]
        HEATENG["Heatmap Engine\nBayesian Updates"]
        EVENTS["Event Bus\nAfterShock / Rescue / Fail"]
    end

    USER["👤 Operator"] -->|"Launch / Monitor"| UI
    UI -->|"Trigger Mission"| AGENT
    AGENT -->|"Tool Calls"| MCP
    MCP -->|"Mutate State"| SIM
    SIM -->|"State Updates"| UI
    LLM <-->|"Reasoning"| REASON
    REASON <-->|"Read/Write"| MEMORY
    MEMORY <-->|"Singleton"| SIM
```

---

## 🔄 Agent Decision Loop

```mermaid
sequenceDiagram
    participant C as Commander Agent
    participant MCP as MCP Tools
    participant SIM as Simulation
    participant UI as Dashboard

    loop Every Mission Tick
        C->>MCP: get_mission_state()
        MCP->>SIM: Read MissionState
        SIM-->>C: Drones, heatmap, survivors

        par Drone A
            C->>MCP: move_to(drone_A, x, y)
            MCP->>SIM: Step × N until arrived
            C->>MCP: scan_area(drone_A)
            MCP->>SIM: Bayesian heatmap update
        and Drone B
            C->>MCP: move_to(drone_B, x2, y2)
            C->>MCP: scan_area(drone_B)
        and Drone C
            C->>MCP: move_to(drone_C, x3, y3)
            C->>MCP: scan_area(drone_C)
        end

        alt Survivor Detected
            C->>MCP: mark_survivor_rescued(x, y)
            MCP->>SIM: Update cell → SURVIVOR_FOUND
        end

        alt Battery Critical
            C->>MCP: return_to_base(drone_id)
            MCP->>SIM: Navigate home + recharge
        end

        SIM-->>UI: Push state update
        UI-->>UI: Re-render grid + log
    end
```

---

## 🛠️ Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **LLM** | Claude Sonnet 4.6 / Gemini 2.0 Flash / GPT-4o | Commander reasoning |
| **AI Agent** | LangGraph `create_react_agent` | ReAct tool-use loop |
| **Tool Protocol** | FastMCP (Model Context Protocol) | Standardised drone action API |
| **Simulation** | Python — custom engine | Drone physics, battery, BFS pathfinding |
| **Probability Engine** | NumPy — Bayesian heatmap | Survivor location inference |
| **UI** | Streamlit + Matplotlib | Real-time dashboard |
| **Concurrency** | Python `threading.Thread` + `threading.Lock` | Non-blocking agent loop |
| **Config** | `python-dotenv` | API key + parameter management |

---

## 📁 Project Structure

```
aegisSwarm/
├── main.py                     # Entry point — launches Streamlit
├── config.py                   # All constants (grid, battery, LLM, colours)
├── requirements.txt
│
├── agent/
│   ├── commander.py            # LangGraph ReAct agent + streaming loop
│   ├── prompt.py               # System prompt + mission prompt builder
│   └── tool_bindings.py        # MCP handlers wrapped as LangChain Tools
│
├── mcp_server/
│   ├── server.py               # FastMCP server — 6 tools registered
│   └── handlers.py             # Tool implementations (read/write MissionState)
│
├── simulation/
│   ├── engine.py               # MissionState singleton, movement, scanning
│   └── events.py               # EventType enum (drone_moved, survivor_found…)
│
├── drone/
│   ├── drone.py                # Drone dataclass + DroneStatus enum
│   └── fleet.py                # FleetManager + self-healing logic
│
├── environment/
│   ├── grid.py                 # GridCell, EnvironmentMap, procedural map gen
│   └── heatmap.py              # Bayesian probability engine
│
└── ui/
    ├── app.py                  # Streamlit layout, polling loop, analytics
    ├── map_renderer.py         # 20×20 grid as matplotlib tactical map
    ├── heatmap_renderer.py     # Semi-transparent probability overlay
    └── log_panel.py            # Streaming explainable AI reasoning panel
```

---

## 🔩 MCP Tools — The Drone API

The Commander Agent communicates with the drone fleet exclusively through **6 standardised MCP tools**. This mirrors how real autonomous systems expose capabilities to AI agents.

| Tool | Input | Returns | Description |
|------|-------|---------|-------------|
| `get_mission_state` | — | `{tick, drones[], heatmap_top_zones[], survivors_rescued}` | Full situational awareness snapshot |
| `move_to` | `drone_id, x, y` | `{status, new_position, battery}` | Navigate drone to coordinates (single call, loops internally) |
| `scan_area` | `drone_id` | `{scanned_cells, survivors_detected, battery_used}` | Scan radius-2 area, update heatmap |
| `check_battery` | `drone_id` | `{battery, status, estimated_range}` | Battery level and range estimate |
| `return_to_base` | `drone_id` | `{status, position, battery}` | Return home and recharge (single call) |
| `mark_survivor_rescued` | `x, y` | `{total_rescued, remaining, mission_complete}` | Confirm rescue, update mission counters |

> **Architecture note:** For this hackathon build, tools bind as **direct in-process Python calls** — same logical architecture as networked MCP, zero network overhead.

---

## 🧮 Simulation Model

### Map Generation
- **20×20 grid** procedurally generated with `seed=42` for reproducible demos
- `~12%` obstacle density (impassable cells)
- `7` collapsed building clusters (`2–4` cells each) — highest survivor probability zones
- `8` survivors hidden inside/adjacent to collapsed buildings

### Battery Model
```
Move:   −1.0% per cell
Scan:   −2.0% per scan operation
Idle:   −0.1% per tick
Recharge: +100% (instant at base)
Return threshold: 40% battery (ensures safe return from anywhere)
```

### Bayesian Heatmap
```
Prior probabilities:
  collapsed_building → 0.75
  empty cell         → 0.10
  obstacle / base    → 0.00

Bayesian updates:
  Scanned empty      → ×0.3  (min 0.05)
  Survivor detected  → 1.0
  Survivor rescued   → 0.0
```

### Self-Healing Swarm
- **Battery critical** → Swarm manager reassigns task to nearest idle drone, original drone returns to base
- **Random hardware failure** (0.03% per step) → Drone status set to `FAILED`, all pending tasks redistributed
- **Aftershock events** every 5 ticks → New collapsed buildings appear, survivors may be added, heatmap updated

---

## 📊 Live Analytics

The dashboard tracks **real measured metrics** (not design parameters):

| Metric | What it measures |
|--------|-----------------|
| **Rescue Rate** | `survivors_rescued / survivors_total` |
| **Grid Coverage** | `cells_scanned / total_passable_cells` |
| **Scan Efficiency** | Survivors found per 25-cell scan window |
| **Actual FN Rate** | Measured miss rate from `detection_attempts` vs `detection_hits` |
| **Heatmap Guidance** | % of finds that occurred in top-10 heatmap zones |
| **vs Random Baseline** | Efficiency compared to blind grid sweep |

---

## ⚙️ Setup & Running

### Prerequisites
- Python 3.11+
- API key for at least one LLM provider

### Installation

```bash
git clone https://github.com/sigma-coders-upm/aegisswarm
cd aegisswarm
pip install -r requirements.txt
```

### Configuration

Create a `.env` file in the project root:

```env
# Use any one (or more) of these
GOOGLE_API_KEY=your_gemini_api_key
ANTHROPIC_API_KEY=your_claude_api_key
OPENAI_API_KEY=your_openai_api_key

# Optional overrides
LLM_MODEL=gemini-2.0-flash       # or claude-sonnet-4-6, gpt-4o
```

### Launch

```bash
streamlit run ui/app.py
```

Then open `http://localhost:8501` in your browser.

---

## 🎬 Demo Walkthrough

1. **Launch** — The 20×20 grid loads with amber collapsed buildings, dark obstacles, and a blue base at (0,0)
2. **Enable heatmap overlay** — Red zones highlight high-probability survivor areas over collapsed buildings
3. **Start Mission** — Commander Agent deploys all 3 drones simultaneously to different heatmap zones
4. **Watch reasoning** — The AI Log panel shows every decision in plain English: *"drone_A is at (5,3) with 71% battery — moving to top heatmap zone at (12,8)"*
5. **Aftershock fires** — At tick 5, new building collapses appear. The alert banner flashes and the agent re-routes
6. **Self-heal triggers** — If a drone hits critical battery, the swarm reassigns its target and logs the reasoning
7. **Mission complete** — All survivors rescued; full debrief shows efficiency score, coverage, and rescue timeline

---

## 🏆 Rubric Alignment

| Criterion | Implementation |
|-----------|---------------|
| **AI Implementation** | LangGraph ReAct agent with tool-use loop; streaming step capture; full reasoning logged |
| **Data Strategy** | Bayesian heatmap as probabilistic data model; live FN rate measurement; rescue timeline |
| **Model Performance** | Measured actual detection rate (not design param); heatmap guidance effectiveness score |
| **System Integration** | MCP protocol binds LLM ↔ simulation; Streamlit polls MissionState singleton; thread-safe |
| **Technical Feasibility** | Fully functional end-to-end; reproducible demo seed; multi-LLM support; runs locally |

---

## 👥 Team

**Sigma Coders** — Universiti Putra Malaysia
Team member: 
1. Muhammad Haizad bin Murad (Leader)
2. Hafiy Azfar bin Mohd Asri
3. Muhammad Naim bin Mazni
4. Hazriq Haykal Norrol Farhan
> Building AI solutions for real-world impact in Southeast Asia.

---

## 📄 License

MIT License — built for the hackathon, open for the community.

---

<div align="center">

*AegisSwarm — Because in a disaster, every second counts.*

**⬡ Sigma Coders · Universiti Putra Malaysia ⬡**

</div>
