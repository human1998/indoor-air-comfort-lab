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
| **Humidity** | Dynamic relative humidity with human moisture source, fresh-air input, and natural attenuation |
| **Pressure & Airflow** | Indoor-outdoor pressure differential, Bernoulli wind pressure, stack effect (thermal buoyancy), natural infiltration |
| **Wall Physics** | Wall thermal conduction (indoor↔outdoor), temperature-driven natural convection |
| **Particle Behavior** | Multi-size particle system, 20×15 deposition heatmap, PM10 resuspension by local wind speed |
| **Outdoor Environment** | 12-month Wuhan seasonal weather, wind direction/velocity arrows, wind compass, outdoor PM visualization |
| **Climate Control** | Split AC with thermostat & dehumidification, fresh-air system (ERV), air purifier (H13 filter), circulation fan (360°), desk fan (±45° oscillation) |
| **Openings** | Windows, doors, internal doors with adjacent-room mixing, natural exchange even at zero pressure differential |

### UI & Interaction

- **6-metric HUD dashboard**: PM2.5, temperature, pressure, humidity, CO₂/TVOC, PMV — with color-coded threshold alerts
- **Comfort Score**: 0–100 composite score (PMV 37% + PM2.5 23% + CO₂ 18% + Humidity 14% + Freshness 8%), with 5-tier badge (Excellent → Terrible)
- **Intelligent Suggestions**: 10+ rule categories with 3 severity levels, refreshed every 500ms
- **8 Scenario Presets**: Wuhan Summer Study, Winter Study, Plum Rain Season, Spring/Fall, Summer Bedroom Night, Positive Pressure Demo, Purifier+Circulator, Extreme Pollution Day
- **24-Hour Time System**: Day/night temperature & humidity curves (±4°C / ±10%RH), 1×/10×/60× speed, pause
- **Save / Load**: Full state serialization to localStorage, named saves, 20-slot limit
- **Manual Recording**: Configurable sample intervals, 17-metric snapshots, summary statistics, trend indicators, CSV export (UTF-8 BOM, Excel-compatible)
- **Mobile Responsive**: 3 breakpoints (<768 / 768-1024 / 1025+), drawer sidebar, touch-friendly controls
- **Layer Toggles**: Particle trails, deposition heatmap, outdoor wind arrows, wind compass

### Game Mode (v4.0-alpha)

- **6 Challenge Scenarios**: from easy (Spring Day Ventilation) to expert (Extreme Pollution Survival)
- **3 Duration Options**: 24 hours / 1 week / 1 month simulated time
- **6-Dimensional Scoring**: Air Quality + Thermal Comfort + Humidity + CO₂ + Pressure + Energy Use
- **6 Ranks**: S+ through F, with cumulative XP progression
- **6 Achievements**: unlock badges for mastering different environmental domains
- **Accelerated Simulation**: fast-forward through days of game time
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

- A modern browser (Chrome 90+, Firefox 90+, Safari 14+, Edge 90+)
- No dependencies, no build step, no npm install — just HTML, CSS, and vanilla JavaScript

## Usage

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
2. Select a scenario and duration
3. Adjust your indoor environment controls to maximize the comfort score
4. Survive the challenge and earn your rank
5. View your report card and unlock achievements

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
| PMV/PPD | Full Fanger equation with t_cl damping iteration (150 steps) | ISO 7730:2005 |
| PM1.0/2.5/10 | Size-dependent Stokes settling + resuspension threshold | Hinds (1999) |
| CO₂ | Human metabolic emission + fresh-air dilution | ASHRAE 62.1 |
| TVOC | Material off-gassing + bio-effluents + natural decay | Empirical |
| Heat Transfer | Wall conduction + natural convection + stack effect | Building physics |
| Wind Pressure | Bernoulli equation with Cp coefficients (±0.8/-0.5) | ASHRAE Handbook |
| Stack Effect | ΔP = ρ·g·h·ΔT/T (thermal buoyancy) | Standard model |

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
├── archive/
│   ├── prototypes/         # Inactive experiments
│   └── legacy-docs/        # Superseded documents
├── papers/                 # Standards & research references
├── data/
│   ├── weather/            # Wuhan climate data (JSON)
│   └── sensors/            # Sensor protocol docs
└── assets/                 # Static assets
```

For detailed placement rules, see [REPO-STRUCTURE.md](docs/REPO-STRUCTURE.md).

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

- Keep the app as a **single self-contained HTML file** — no external JS dependencies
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
- **v4.0-alpha** (2026-07): Game Mode MVP — 6 scenarios, 6-dimension scoring, 6 ranks, 6 achievements, accelerated simulation, report card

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
