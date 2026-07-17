# Indoor Air Comfort Lab

[![Version](https://img.shields.io/badge/version-v4.0--alpha-blue)](https://github.com)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen)](CONTRIBUTING.md)

[中文版](README_CN.md) | English

![Screenshot of the Indoor Air Comfort Lab sandbox](assets/images/screenshot-v3.png)

> **Screenshot:** Indoor Air Comfort Lab v3.0 — HUD dashboard, particle simulation, PMV comfort score, and device controls all in one view. The full Game Mode (v4.0-alpha) is accessible via the tab at the top.

---

A single-file, browser-based indoor air dynamics sandbox. Simulate and visualize indoor air quality, thermal comfort (PMV/PPD), humidity, pressure, particulate matter (PM1.0/2.5/10), CO₂, TVOC, and more — all running in real time on Canvas 2D. Now with a built-in **Game Mode**: master indoor environments across different scenarios, earn ranks, and unlock achievements.

## Why This Exists

Most people never think about the air they breathe indoors — until they feel stuffy, sneeze, or get a headache. This tool turns invisible physics into visible interactions: watch particles drift through open windows, feel the stack effect push warm air upward, and see exactly how each device (fan, AC, air purifier, fresh-air system) changes your room's microclimate.

Built for: HVAC learners, building science enthusiasts, indoor environment researchers, and anyone curious about what happens in the air around them.

## Features

### Sandbox Mode — Full Physics Simulation

| Category | What's Simulated |
|----------|-----------------|
| **Thermal Comfort** | PMV (Predicted Mean Vote) using full Fanger equation (ISO 7730:2005), PPD, clothing insulation (clo), metabolic rate (met) |
| **Air Quality** | PM1.0 / PM2.5 / PM10 with size-dependent Stokes settling, CO₂ accumulation & dilution, TVOC emission & decay |
| **Humidity** | Conserved humidity ratio with RH derived from temperature/pressure, human moisture, ERV exchange, AC dehumidification, and saturation condensation |
| **Pressure & Airflow** | Wind/stack pressure network solved by flow-balance bisection, opposing-facade crossflow, single-opening exchange, closed supply/exhaust/relief ledger, adjacent-room mixing, and natural infiltration |
| **Wall Physics** | Wall conduction plus configurable effective room thermal mass and stable exponential integration |
| **Particle Behavior** | Multi-size particle system, 20×15 deposition heatmap, PM10 resuspension by local wind speed |
| **Outdoor Environment** | 16 representative Chinese cities × 12 months of 2025 model archives, manual weather boundaries, wind direction/velocity arrows, wind compass, outdoor PM visualization |
| **Climate Control** | Split AC with thermostat/dehumidification and COP-based electrical power, filtered fresh-air system (ERV), circulation fan (360°), desk fan (±45° oscillation) |
| **Openings** | Windows, doors, internal doors with adjacent-room mixing, natural exchange even at zero pressure differential |

### UI & Interaction

- **6-metric HUD dashboard**: PM2.5, temperature, pressure, humidity, CO₂/TVOC, PMV — with color-coded threshold alerts
- **Model Composite Score**: explicit sandbox snapshot profile (thermal 35% + PM2.5 25% + CO₂ 20% + humidity 10% + TVOC 10%), with no pressure bonus or duplicate freshness weighting
- **Intelligent Suggestions**: 10+ rule categories with 3 severity levels, refreshed every 500ms
- **8 Scenario Presets**: Wuhan Summer Study, Winter Study, Plum Rain Season, Spring/Fall, Summer Bedroom Night, Positive Pressure Demo, Purifier+Circulator, Extreme Pollution Day
- **24-Hour Time System**: Day/night temperature & humidity curves (±4°C / ±10%RH), 1×/10×/60× speed, pause
- **Save / Load**: Full state serialization to localStorage, named saves, 20-slot limit
- **Manual Recording**: Configurable sample intervals, extended physics/device snapshots, summary statistics, trend indicators, CSV export (UTF-8 BOM, Excel-compatible)
- **Mobile Responsive**: 3 breakpoints (<768 / 768-1024 / 1025+), drawer sidebar, touch-friendly controls
- **Layer Toggles**: Particle trails, deposition heatmap, outdoor wind arrows, wind compass

### Game Mode (v4.0-alpha)

- **6 Challenge Scenarios**: from easy (Spring Day Ventilation) to expert (Extreme Pollution Survival)
- **3 Duration Options**: 24 hours / 1 week / 1 month simulated time
- **Duration-Weighted Scoring**: thermal comfort + air health + humidity + stability + area-normalized energy, plus an independent severe-exposure safety gate
- **6 Ranks**: S+ through F, with cumulative XP progression
- **6 Achievements**: unlock badges for mastering different environmental domains
- **Accelerated Simulation**: fast-forward through days of game time
- **Timeline Playback**: play, pause, scrub, step, change speed, and jump to event/action markers while all environment, device, power, and energy cards follow the cursor
- **Report Card**: detailed post-game breakdown of every scored dimension

## Quick Start

### Option 1: Open Directly (No Installation)

```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/indoor-air-comfort-lab.git
cd indoor-air-comfort-lab

# Open in any modern browser
open index.html   # macOS
# or: start index.html   (Windows)
# or: xdg-open index.html (Linux)
```

### Option 2: GitHub Pages

Visit `https://YOUR_USERNAME.github.io/indoor-air-comfort-lab/` after enabling GitHub Pages in your repo settings (source: root, branch: main).

### Option 3: Local Dev Server

```bash
cd indoor-air-comfort-lab
python3 -m http.server 8080
# Open http://localhost:8080
```

### Requirements

- A modern browser (Chrome/Edge 102+, Firefox 100+, Safari 15.5+)
- No dependencies, no build step, no npm install — just HTML, CSS, and vanilla JavaScript

## Usage

On the first visit, a one-screen guide explains the shortest path—choose an environment, adjust devices, then watch the data—and lets the user enter either the sandbox or a challenge immediately. Use the permanent **“?”** button beside the mode tabs to replay it later; replaying the guide does not alter the current sandbox or game state.

### Sandbox Mode

1. Drag devices (AC, fan, purifier, etc.) onto the room canvas
2. Adjust device settings in the sidebar (fan speed, AC temperature, filter mode, etc.)
3. Open/close windows and doors by clicking their controls
4. Set human parameters: metabolic rate (0.7–2.0 met) and clothing insulation (0.0–2.0 clo)
5. Watch the HUD dashboard update in real time
6. Use the 24h time slider to simulate different times of day
7. Click "💡 Smart Suggestions" for actionable environmental advice

### Game Mode

1. Click the **🎮 Game Mode** button to switch modes
2. Select a scenario and duration; the preview shows the effective city, month, occupancy, and devices
3. Adjust your indoor environment controls to maximize the comfort score
4. Survive the challenge and earn your rank
5. View your report card and unlock achievements

Each challenge freezes the current sandbox as a baseline. Cancel, return to the sandbox, or choose “Again” to restore that baseline so attempts cannot leak state into each other. The 24-hour, one-week, and one-month runs use adaptive fast-forward steps.

Each scenario also has a deterministic disturbance and explicit energy/peak-power budgets. Event effects are applied only to the runtime copy of the outdoor boundary and are labelled **game disturbance**, so ERA5/CAMS source records remain unchanged and are not presented as observed weather.

Three run styles are available:

- **Interactive Decisions** pauses at 25%, 50%, and 75%, allowing AC, temperature, window, fresh-air, and purifier changes before continuing. The result includes a strategy timeline.
- **Fast Simulation** completes the horizon without checkpoints for rapid configuration comparisons.
- **Timeline Playback** completes the same read-only trajectory, then opens a responsive playback workspace. Play, pause, scrub, step between samples, choose 0.5×/1×/2×, or jump to deterministic event/action markers while temperature, humidity, CO₂, PM2.5, TVOC, PMV/PPD, device state, power, and cumulative energy update together. Scrubbing never writes back to the live sandbox or changes scoring.

On phones, the HUD keeps the four primary readings visible, secondary readings remain available through the score summary, suggestions collapse into a 44 px control, and the timeline becomes a full-screen vertical workspace. On tablets, the sidebar uses a drawer so the canvas is not permanently narrowed.

Every effective in-run action receives 15- and 60-simulated-minute follow-up observations for temperature, humidity, CO₂, PM2.5, and incremental energy. These are labelled as associated changes—not strict causal effects—because weather, scenario events, and other controls may change during the same window. Achievements use full-run duration, safety, energy, event, and effective-action evidence instead of the final device state.

### Data Export

- **Save States**: Sidebar → "Data Management" → Save current state
- **Recordings**: Sidebar → "Data Management" → Start Recording (set interval, then Export CSV)
- **Scenario Presets**: Sidebar → "Data Management" → click any scenario card to load

## Technical Architecture

```text
┌──────────────────────────────────────────────────────┐
│                   Browser (Single File)               │
│  ┌─────────┐  ┌──────────┐  ┌──────────────────────┐ │
│  │ Canvas  │  │   HUD    │  │  Sidebar Controls     │ │
│  │ 2D Rend │  │Dashboard │  │  (Device/Time/Human)  │ │
│  └────┬────┘  └────┬─────┘  └──────────┬───────────┘ │
│       │            │                    │             │
│  ┌────┴────────────┴────────────────────┴───────────┐ │
│  │              Simulation Engine                    │ │
│  │  ┌──────────┐ ┌─────────┐ ┌───────────────────┐  │ │
│  │  │ Physics  │ │ Particle│ │ Comfort & Scoring │  │ │
│  │  │ Models   │ │ System  │ │ (PMV/PPD/Composite)│  │ │
│  │  └──────────┘ └─────────┘ └───────────────────┘  │ │
│  └─────────────────────────────────────────────────┘ │
│  ┌──────────────────────────────────────────────────┐ │
│  │  Data Layer (localStorage + JS objects)          │ │
│  │  Saves / Recordings / Presets / Export (CSV)     │ │
│  └──────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────┘
```

### Physics Models

| Model | Method | Reference |
|-------|--------|-----------|
| PMV/PPD | Full Fanger equation with bounded bisection solution for clothing-surface temperature | ISO 7730:2005 |
| PM1.0/2.5/10 | Size-dependent Stokes settling + resuspension threshold | Hinds (1999) |
| CO₂ | Human metabolic emission + fresh-air dilution | ASHRAE 62.1 |
| TVOC | Material off-gassing + bio-effluents + natural decay | Empirical |
| Heat Transfer | Single-zone effective thermal mass + wall/ventilation conductance + exponential integration | Building physics |
| Wind Pressure | Bernoulli dynamic pressure, windward/leeward Cp (+0.60/-0.30), and zone-pressure bisection | ASHRAE Handbook |
| Stack Effect | Opening-height buoyancy pressure coupled into the same airflow network | Standard model |
| Scoring | Explicit sandbox/game profiles, duration weighting, area-normalized energy, and severe-exposure safety gate | Product model |

## Project Structure

```text
.
├── index.html              # GitHub Pages entry (current app)
├── README.md               # This file (English)
├── README_CN.md            # Chinese version
├── AGENT.md                # AI tool rules
├── .gitignore
├── LICENSE
├── web/
│   ├── latest/             # Current source snapshot
│   ├── v1-demo/            # Original prototype
│   └── v2-comfort/         # Historical version snapshots
├── docs/                   # Stable project documentation
│   ├── changelog.md
│   ├── REPO-STRUCTURE.md
│   └── AI-COLLABORATION.md
├── dev-logs/               # Implementation records
├── dev-plans/              # Planning & decision records
├── scripts/
│   ├── build/              # Build & patch scripts (Python)
│   └── validation/         # Model verification scripts
├── src/
│   ├── app/                # Home/multi-zone source modules embedded at build time
│   └── platform/           # Optional platform adapters such as bilibili Toy
├── archive/
│   ├── prototypes/         # Inactive experiments
│   └── legacy-docs/        # Superseded documents
├── papers/                 # Standards & research references
├── data/
│   ├── weather/            # Legacy Wuhan data + 2025 representative-city weather schema
│   ├── geography/          # Frozen representative-city terrain/climate manifest
│   ├── economy/            # Superseded GDP TOP100 planning records
│   └── sensors/            # Sensor protocol docs
└── assets/                 # Static assets and bilibili Toy covers
```

For detailed placement rules, see [REPO-STRUCTURE.md](docs/REPO-STRUCTURE.md).

## Validation

Phase 0 maintains separate validation lanes so historical behavior is never mistaken for physical correctness:

```bash
# Frozen legacy behavior + PMV gate + independent physics/scoring invariants
python3 scripts/validation/run_validation.py --profile phase0

# Phase 1 city/manual weather UI and provenance fields
python3 scripts/validation/run_validation.py --profile phase1-ui

# Phase 4 onboarding static checks and real-Chrome workflow
python3 scripts/validation/run_validation.py --profile phase4-ui

# Phase 5 scenario truth, decisions, events, feedback, and timeline playback
python3 scripts/validation/run_validation.py --profile phase5-game

# Final target integration for weather, physics, and scoring
python3 scripts/validation/run_validation.py --profile target

# Real Chrome trajectories for physics, scoring, game behavior, and timeline playback
python3 scripts/validation/run_validation.py --profile browser

# Self-contained artifact, release metadata, and desktop/mobile Chrome smoke
python3 scripts/validation/run_validation.py --profile release
```

The legacy fixture is descriptive, not normative. Target validators must become green as each implementation phase lands.

## Contributing

Contributions are welcome! This project is designed for AI-human collaboration — check [AGENT.md](AGENT.md) and [AI-COLLABORATION.md](docs/AI-COLLABORATION.md) for rules that apply to both human contributors and AI coding tools.

### How to Contribute

1. **Fork** the repository
2. **Read** `AGENT.md` first — it contains placement rules, logging requirements, and editing conventions
3. **Pick an area**:
   - New physics model → `scripts/build/` with a build script
   - Model validation → `scripts/validation/` with a verification script
   - UI enhancement → edit `index.html` directly, keep it self-contained
   - Bug fix → add a record to `dev-logs/`
4. **Log your changes**: every substantial change needs a dev-log entry (`dev-logs/YYYY-MM-DD-{tool}-{type}-{slug}.md`)
5. **Submit a PR** with a clear description of what changed and why

### Guidelines

- Keep the delivered app as a **single self-contained HTML file**. Tailwind utilities are compiled and embedded by `scripts/build/embed_tailwind_css.py`; no styling runtime is fetched when the app opens.
- All threshold values go in the `const C` object at the top of the JS section — no hardcoded magic numbers
- New HTML experiments go to `archive/prototypes/`, not the root
- Build/validation scripts go to `scripts/build/` or `scripts/validation/`, never the root
- The root only contains entry files: `index.html`, `README.md`, `AGENT.md`, `.gitignore`, and `LICENSE`

## Version History

See [docs/changelog.md](docs/changelog.md) for the full version history.

**Highlights**:
- **v1.0** (2026-06): Initial demo — Canvas particles, fan airflow cone, PM2.5, Wuhan weather
- **v2.x** (2026-07): Humidity, PMV/PPD, CO₂, oscillating fans, 24h time, suggestions, save/load, recording, multi-size particles, heatmap, presets, comfort score, mobile, TVOC, outdoor wind
- **v3.0** (2026-07): Wall thermal conduction, split AC component, stack effect, natural infiltration, temperature-driven flow velocity
- **v4.0-alpha** (2026-07): 16-city climate boundary, unified physics/scoring, onboarding, 6 deterministic game scenarios, decisions, budgets, evidence achievements, and 15/60-minute action feedback

## License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- **Fanger's thermal comfort model** (ISO 7730:2005) — the gold standard for PMV/PPD calculation
- **CBE Thermal Comfort Tool** (UC Berkeley) — reference for PMV validation
- **ASHRAE Standards** (62.1, 55) — ventilation and thermal comfort guidelines
- **Wuhan meteorological data** — the 12-month seasonal baseline for outdoor conditions

---

Built with ❤️ as an open-source indoor environment education and simulation tool.

[中文版](README_CN.md)
