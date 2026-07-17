#!/usr/bin/env python3
"""Validate the frozen Phase 0 legacy baseline and optional active-file match."""

import argparse
from pathlib import Path

from validation_common import (
    ACTIVE_HTML,
    SOURCE_HTML,
    extract_function,
    load_json,
    read_text,
    require,
    run_checks,
    sha1,
)


FIXTURE = Path(__file__).with_name("fixtures") / "legacy-baseline-2026-07-17.json"
BASELINE = load_json(FIXTURE)
HTML = read_text()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check-active", action="store_true", help="also require the active HTML to match the frozen Phase 0 hash")
    args = parser.parse_args()
    checks = [
        (
            "fixture schema is supported",
            lambda: require(BASELINE["schema_version"] == "1.0.0", "unsupported fixture schema"),
        ),
        (
            "frozen hashes are well formed",
            lambda: require(len(BASELINE["active_app_sha1"]) == 40 and len(BASELINE["source_snapshot_sha1"]) == 40, "invalid SHA-1 in fixture"),
        ),
        (
            "published and source files are synchronized",
            lambda: require(ACTIVE_HTML.read_bytes() == SOURCE_HTML.read_bytes(), "entry files differ"),
        ),
        (
            "legacy architecture records both engines",
            lambda: require(BASELINE["architecture"]["physics_entry_points"] == ["stepSimulation", "stepSimulationCore"], "legacy engine list changed"),
        ),
        (
            "known correctness gaps are retained",
            lambda: require(len(BASELINE["known_correctness_gaps"]) >= 9, "baseline lost known gaps"),
        ),
        (
            "baseline is explicitly non-normative",
            lambda: require("not a correctness oracle" in BASELINE["purpose"], "baseline purpose is ambiguous"),
        ),
    ]
    if args.check_active:
        checks.extend(
            [
                (
                    "active app still matches Phase 0 hash",
                    lambda: require(sha1(ACTIVE_HTML) == BASELINE["active_app_sha1"], "index.html changed from Phase 0 baseline"),
                ),
                (
                    "source snapshot still matches Phase 0 hash",
                    lambda: require(sha1(SOURCE_HTML) == BASELINE["source_snapshot_sha1"], "source snapshot changed from Phase 0 baseline"),
                ),
            ]
        )
    return run_checks("legacy behavior baseline", checks)


if __name__ == "__main__":
    raise SystemExit(main())
