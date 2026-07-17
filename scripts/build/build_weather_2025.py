#!/usr/bin/env python3
"""Validate and inject the canonical 2025 weather bundle into both app entries."""

from __future__ import annotations

import json
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
VALIDATION_DIR = REPO_ROOT / "scripts/validation"
sys.path.insert(0, str(VALIDATION_DIR))

from validate_weather_2025 import validate_dataset  # noqa: E402


DATASET = REPO_ROOT / "data/weather/2025/monthly.json"
TARGETS = [REPO_ROOT / "index.html", REPO_ROOT / "web/latest/v2.0-alpha.html"]
START = "        // WEATHER_2025_BUNDLE_START"
END = "        // WEATHER_2025_BUNDLE_END"


def build_bundle(payload: dict) -> dict:
    cities = {}
    for row in payload["records"]:
        cities[row["city_id"]] = {
            "city_id": row["city_id"],
            "city_name_zh": row["city_name_zh"],
            "province_name_zh": row["province_name_zh"],
            "display_order": row["display_order"],
            "terrain_zone": row["terrain_zone"],
            "climate_zone": row["climate_zone"],
        }
    return {
        "schema_version": payload["schema_version"],
        "status": "verified",
        "data_kind": payload.get("data_kind", "reanalysis"),
        "city_scope": "representative_terrain_climate",
        "cities": sorted(cities.values(), key=lambda city: city["display_order"]),
        "records": payload["records"],
    }


def inject(path: Path, bundle: dict) -> None:
    source = path.read_text(encoding="utf-8")
    start_index = source.index(START)
    end_index = source.index(END, start_index) + len(END)
    json_text = json.dumps(bundle, ensure_ascii=False, separators=(",", ":"))
    replacement = f"{START}\n        const WEATHER_2025_BUNDLE = {json_text};\n{END}"
    path.write_text(source[:start_index] + replacement + source[end_index:], encoding="utf-8")


def main() -> int:
    validate_dataset(DATASET)
    with DATASET.open(encoding="utf-8") as handle:
        bundle = build_bundle(json.load(handle))
    for target in TARGETS:
        inject(target, bundle)
        print(f"updated {target.relative_to(REPO_ROOT)}")
    print(f"injected {len(bundle['cities'])} cities and {len(bundle['records'])} monthly records")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
