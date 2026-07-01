# Indoor Air Comfort Lab

Single-file HTML sandbox for indoor air quality, thermal comfort, humidity, pressure, and particle behavior.

## Recommended GitHub Name

Recommended repository name: `indoor-air-comfort-lab`

Reason:
- Short enough for GitHub and package references.
- Covers the real scope: indoor air, comfort, and experimental simulation.
- More durable than putting a single feature such as PMV or TVOC into the name.

## Current Entry Points

- Active app: `web/latest/v2.0-alpha.html`
- Main rules for AI tools: `AGENT.md`
- Collaboration rules for Codex and WorkBuddy: `docs/AI-COLLABORATION.md`
- Repository structure map: `docs/REPO-STRUCTURE.md`
- User-facing change history: `docs/changelog.md`

## Directory Layout

```text
.
├── AGENT.md
├── README.md
├── archive/
│   ├── legacy-docs/
│   └── prototypes/
├── assets/
├── data/
│   ├── sensors/
│   └── weather/
├── dev-logs/
├── dev-plans/
├── docs/
├── papers/
├── scripts/
│   ├── build/
│   └── validation/
└── web/
    ├── latest/
    ├── v1-demo/
    └── v2-comfort/
```

## What Goes Where

- `web/latest/`: current runnable HTML file. Any active feature work should land here first.
- `web/v2-comfort/`: historical active-line versions and backups related to the current generation.
- `scripts/build/`: one-off build or patch scripts that transform or extend HTML versions.
- `scripts/validation/`: validation and model-check scripts such as PMV verification.
- `docs/`: stable project docs, repository rules, changelog, and collaboration protocols.
- `dev-plans/`: requirement proposals, decisions, and product-side planning notes.
- `dev-logs/`: implementation logs, bugfix records, and technical handoff notes.
- `archive/prototypes/`: old prototypes that are no longer the active entry point.
- `archive/legacy-docs/`: duplicated or superseded root-level source docs kept only for traceability.
- `papers/`: reference material and standards notes.
- `assets/`: images and icons actually used by the project.

Detailed placement rules are in `docs/REPO-STRUCTURE.md`.

## Working Rules

1. Read `AGENT.md` before editing anything substantial.
2. If the task touches the current app, inspect `web/latest/v2.0-alpha.html` first.
3. If the task overlaps recent work, read the latest related files in `dev-logs/` and `dev-plans/`.
4. New scripts should go into `scripts/build/` or `scripts/validation/`, not the project root.
5. New inactive experiments should go into `archive/`, not the project root.

## Notes For GitHub

- The repository is now organized so the root only keeps top-level entry files and main folders.
- Local tool memory in `.workbuddy/` should stay out of version control.
- `.DS_Store` files should stay ignored.
