# AGENT.md

Repository rules for Codex, WorkBuddy, and any future AI tool working in this project.

## 1. Project Identity

- Suggested GitHub repository name: `indoor-air-comfort-lab`
- Current active product: single-file HTML indoor air simulation sandbox
- Current GitHub Pages entry file: `index.html`
- Current source snapshot: `web/latest/v2.0-alpha.html`
- Main collaboration docs: `docs/AI-COLLABORATION.md` and `docs/REPO-STRUCTURE.md`

## 2. Read Order

Before making substantial changes, read these files in order:

1. `AGENT.md`
2. `README.md`
3. `docs/REPO-STRUCTURE.md`
4. `docs/AI-COLLABORATION.md`
5. The latest related files in `dev-logs/` and `dev-plans/`
6. `.workbuddy/memory/` only when continuity is needed

## 3. Root Policy

The repository root must stay clean.

Allowed in root:

- `README.md`
- `AGENT.md`
- `index.html`
- `.gitignore`
- high-level directories such as `web/`, `docs/`, `scripts/`, `src/`, `archive/`, `data/`, `assets/`

Not allowed in root:

- loose prototype HTML files
- one-off build scripts
- validation scripts
- duplicate requirement docs
- temporary exports

If a new file does not fit clearly, create a folder under `scripts/`, `docs/`, or `archive/` rather than dropping it into the root.

## 4. Directory Rules

| Path | Purpose | Rule |
|------|---------|------|
| `index.html` | GitHub Pages entry | all delivered HTML versions must be available here |
| `web/latest/` | current source snapshot | keep synchronized with `index.html` when practical |
| `web/v1-demo/` | historical first demo | keep as immutable baseline |
| `web/v2-comfort/` | current generation history | keep active-line version snapshots and backups here |
| `scripts/build/` | build and patch scripts | all build helpers go here |
| `scripts/validation/` | validation scripts | PMV or physics verification scripts go here |
| `src/app/` | build-time app modules | home, room and multi-zone source lives here before embedding |
| `src/platform/` | optional host adapters | platform SDKs must degrade without breaking the core app |
| `docs/` | stable project documentation | repo structure, changelog, PRD, collaboration docs |
| `dev-plans/` | planning and requirement records | decision, request, feedback, scope docs only |
| `dev-logs/` | implementation records | technical change logs, bugfix logs, handoff notes |
| `archive/prototypes/` | old inactive prototypes | HTML experiments no longer used as entry points |
| `archive/legacy-docs/` | superseded root-level docs | duplicates kept only for traceability |
| `papers/` | standards and research notes | no code here |
| `assets/` | static assets in use | images and icons only |
| `data/` | structured data inputs | weather and sensor data only |

## 5. File Placement Rules

Use these rules for new files:

- New delivered HTML version: root `index.html`
- Historical HTML snapshot: matching folder under `web/v2-comfort/` or `web/latest/`
- New inactive experiment or imported prototype: `archive/prototypes/`
- Build helper, migration helper, or patch script: `scripts/build/`
- Verification or comparison script: `scripts/validation/`
- Durable repository documentation: `docs/`
- Requirement proposal, decision, or feedback: `dev-plans/`
- Implementation record, bugfix record, or handoff: `dev-logs/`

## 6. App Editing Rules

- Keep the active app self-contained so it can open directly in the browser.
- Prefer incremental edits to the active HTML instead of rewriting from scratch.
- For GitHub Pages, root `index.html` is the file users actually open.
- If editing `web/latest/v2.0-alpha.html`, synchronize the same delivered state into `index.html`.
- Preserve historical versions instead of overwriting them blindly.
- When physics behavior changes, record the assumption and validation in `dev-logs/`.
- Internal fans and circulators should not be modeled as outdoor ventilation devices unless the product model explicitly changes.

## 7. Logging Rules

- Every substantial change requires a matching entry in `dev-logs/` or `dev-plans/`.
- Collaboration-aware records should use: `YYYY-MM-DD-{tool}-{type}-{slug}.md`
- Each technical log must include:
  - `工具`
  - `关联文件`
  - `文件级变动清单`
  - `验证结果`
  - `给下一个 AI 工具的交接`

Detailed collaboration rules live in `docs/AI-COLLABORATION.md`.

## 8. Move And Rename Rules

If a file is moved, renamed, added, or archived:

1. Update `README.md` if the top-level structure changed.
2. Update `docs/REPO-STRUCTURE.md` if placement rules changed.
3. Record the move in `dev-logs/`.
4. Update durable docs if the old path is meant to stay current.

Historical logs do not need bulk rewriting unless the old path would actively mislead future work.

## 9. Do Not

- Do not create new loose files in root except the published `index.html`.
- Do not delete `.workbuddy/` memory files.
- Do not move active app files into `archive/`.
- Do not leave path changes undocumented.
- Do not assume old root-level script paths are still current.

## 10. Current Location Map

- GitHub Pages entry: `index.html`
- Source snapshot: `web/latest/v2.0-alpha.html`
- Legacy prototype: `archive/prototypes/gemini-code-1782737766670.html`
- Legacy duplicated source doc: `archive/legacy-docs/人体舒适度与空气质量温湿度评估模型-需求方案与落地框架.md`
- Build scripts: `scripts/build/`
- Validation scripts: `scripts/validation/`
- Application modules: `src/app/`
- Platform adapters: `src/platform/`
- Latest implementation log: `dev-logs/2026-07-17-codex-feature-responsive-home-toy.md`
