# Repository Structure

This file is the durable path map for AI tools and future contributors.

## Current Active Files

- GitHub Pages entry: `index.html`
- Current source snapshot: `web/latest/v2.0-alpha.html`
- Main agent rules: `AGENT.md`
- Collaboration rules: `docs/AI-COLLABORATION.md`
- User-facing changelog: `docs/changelog.md`

## Top-Level Directories

| Path | Purpose | New files should go here when... |
|------|---------|----------------------------------|
| `index.html` | GitHub Pages published app | the HTML is the delivered version users should open |
| `web/latest/` | current source snapshot | you need to preserve the latest named HTML snapshot |
| `web/v1-demo/` | first demo history | you need the original baseline |
| `web/v2-comfort/` | current generation history | you create backups or historical snapshots related to the active line |
| `scripts/build/` | build and patch scripts | the file transforms, patches, or assembles HTML versions |
| `scripts/validation/` | validation scripts | the file checks PMV, physics, scoring, or model correctness |
| `src/app/` | application source modules | the module owns home, room, multi-zone, or other build-time app behavior |
| `src/platform/` | optional platform adapters | the module integrates a host platform without making the core app depend on it |
| `docs/` | stable repo docs | the file explains structure, changelog, rules, or product docs |
| `dev-plans/` | planning records | the file is a request, decision, scope change, or feedback note |
| `dev-logs/` | implementation records | the file explains a code change, bugfix, verification, or handoff |
| `archive/prototypes/` | inactive prototype files | the file is an old HTML or experiment not used as the active entry |
| `archive/legacy-docs/` | superseded source docs | the file is a duplicate or imported legacy document kept for traceability |
| `papers/` | reference notes | the file is a standards or research summary |
| `assets/` | static assets | the file is an image or icon actually used by the project |
| `data/weather/` | climate inputs | the file is structured weather data |
| `data/sensors/` | sensor-related data docs | the file is sensor protocol or structured sensor input |

## Current Moved Paths

| Old path | New path |
|----------|----------|
| `build_v2_comfort_score.py` | `scripts/build/build_v2_comfort_score.py` |
| `build_v2_mobile.py` | `scripts/build/build_v2_mobile.py` |
| `build_v2_outdoor_wind.py` | `scripts/build/build_v2_outdoor_wind.py` |
| `build_v2_phase2.py` | `scripts/build/build_v2_phase2.py` |
| `build_v2_presets.py` | `scripts/build/build_v2_presets.py` |
| `build_v2_saveload.py` | `scripts/build/build_v2_saveload.py` |
| `build_v2_tvoc.py` | `scripts/build/build_v2_tvoc.py` |
| `validate_pmv.py` | `scripts/validation/validate_pmv.py` |
| `gemini-code-1782737766670.html` | `archive/prototypes/gemini-code-1782737766670.html` |
| `人体舒适度与空气质量温湿度评估模型-需求方案与落地框架.md` | `archive/legacy-docs/人体舒适度与空气质量温湿度评估模型-需求方案与落地框架.md` |

## Root Folder Rule

The root should only contain:

- entry docs such as `README.md` and `AGENT.md`
- the published app entry `index.html`
- `.gitignore`
- major directories

Do not place new scripts, prototypes, duplicate docs, or temporary exports in the root. The only HTML file expected in the root is `index.html` for GitHub Pages.

## Future Naming Guidance

- New technical logs: `dev-logs/YYYY-MM-DD-{tool}-{type}-{slug}.md`
- New plan records: `dev-plans/YYYY-MM-DD-{tool}-{type}-{slug}.md`
- New delivered HTML: `index.html`
- New HTML snapshots: `web/v2-comfort/v{version}-{slug}.html`
- New build scripts: `scripts/build/{purpose}.py`
- New validation scripts: `scripts/validation/{purpose}.py`
- New application modules: `src/app/{purpose}.js`
- New optional host adapters: `src/platform/{platform}.js`
