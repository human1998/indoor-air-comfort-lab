#!/usr/bin/env python3
"""Run the validation lanes established in Phase 0."""

import argparse
import subprocess
import sys
from pathlib import Path


HERE = Path(__file__).resolve().parent


def run(label: str, *args: str) -> int:
    command = [sys.executable, str(HERE / args[0]), *args[1:]]
    print(f"\n=== {label} ===", flush=True)
    return subprocess.run(command, check=False).returncode


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--profile",
        choices=("phase0", "phase1-ui", "phase4-ui", "phase5-game", "target", "browser", "release"),
        default="phase0",
    )
    args = parser.parse_args()

    if args.profile == "phase0":
        jobs = [
            ("legacy baseline", "validate_baseline.py"),
            ("PMV gate", "validate_pmv_v28.py"),
            ("physics reference invariants", "validate_physics.py", "--profile", "reference"),
            ("scoring reference invariants", "validate_scoring.py", "--profile", "reference"),
        ]
    elif args.profile == "phase1-ui":
        jobs = [
            ("representative city coverage", "validate_representative_cities.py"),
            ("weather UI and provenance integration", "validate_weather_ui.py"),
        ]
    elif args.profile == "phase4-ui":
        jobs = [
            ("onboarding static integration", "validate_onboarding.py"),
            ("onboarding real-browser workflow", "validate_onboarding_browser.py"),
        ]
    elif args.profile == "phase5-game":
        jobs = [
            ("gameplay lifecycle and acceleration integration", "validate_gameplay.py"),
            ("gameplay real-browser scenarios", "validate_gameplay_browser.py"),
            ("in-run decision integration", "validate_game_actions.py"),
            ("in-run decision real-browser workflow", "validate_game_actions_browser.py"),
            ("deterministic event and budget integration", "validate_game_events.py"),
            ("deterministic event and budget real-browser workflow", "validate_game_events_browser.py"),
            ("action feedback and evidence-based achievement integration", "validate_game_feedback.py"),
            ("action feedback and evidence-based achievement real-browser workflow", "validate_game_feedback_browser.py"),
            ("timeline playback integration", "validate_game_timeline.py"),
            ("timeline playback real-browser workflow", "validate_game_timeline_browser.py"),
        ]
    elif args.profile == "target":
        jobs = [
            ("2025 representative-city weather", "validate_weather_2025.py"),
            ("target physics integration", "validate_physics.py", "--profile", "target-app"),
            ("dynamic physics reference", "validate_physics_dynamic.py"),
            ("target scoring integration", "validate_scoring.py", "--profile", "target-app"),
            ("target gameplay integration", "validate_gameplay.py"),
            ("target in-run decision integration", "validate_game_actions.py"),
            ("target deterministic event and budget integration", "validate_game_events.py"),
            ("target action feedback and achievement integration", "validate_game_feedback.py"),
            ("target timeline playback integration", "validate_game_timeline.py"),
        ]
    elif args.profile == "browser":
        jobs = [
            ("target physics integration", "validate_physics.py", "--profile", "target-app"),
            ("dynamic physics reference", "validate_physics_dynamic.py"),
            ("real application browser trajectories", "validate_physics_browser.py"),
            ("real application scoring invariants", "validate_scoring_browser.py"),
            ("real application gameplay lifecycle", "validate_gameplay_browser.py"),
            ("real application in-run decisions", "validate_game_actions_browser.py"),
            ("real application deterministic events and budgets", "validate_game_events_browser.py"),
            ("real application action feedback and achievements", "validate_game_feedback_browser.py"),
            ("real application timeline playback", "validate_game_timeline_browser.py"),
        ]
    else:
        jobs = [
            ("release readiness static gates", "validate_release_readiness.py"),
            ("release desktop/mobile real-Chrome smoke", "validate_release_browser.py"),
            ("responsive HUD and multi-room real-Chrome integration", "validate_home_lab_browser.py"),
            ("bilibili Toy package gate", "../build/build_bilibili_toy.py"),
        ]

    failures = sum(run(label, *command) != 0 for label, *command in jobs)
    print(f"\nVALIDATION_PROFILE={args.profile} FAILURES={failures}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
