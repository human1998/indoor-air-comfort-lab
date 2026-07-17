#!/usr/bin/env python3
"""Scoring invariants independent of the current UI implementation."""

import argparse

from validation_common import read_text, require, run_checks


def weighted_average(samples):
    total_seconds = sum(sample["duration_seconds"] for sample in samples)
    require(total_seconds > 0, "total duration must be positive")
    return sum(sample["score"] * sample["duration_seconds"] for sample in samples) / total_seconds


def safety_gate(score: float, severe_exposure_seconds: float) -> float:
    return min(score, 59.0) if severe_exposure_seconds >= 900 else score


def reference_checks():
    def duration_weighting():
        coarse = weighted_average([{"score": 100, "duration_seconds": 1800}, {"score": 0, "duration_seconds": 1800}])
        fine = weighted_average([{"score": 100, "duration_seconds": 900}] * 2 + [{"score": 0, "duration_seconds": 900}] * 2)
        require(abs(coarse - fine) < 1e-12, "score changed with sample count")

    def repeated_duration_invariant():
        day = [{"score": 82, "duration_seconds": 3600}, {"score": 64, "duration_seconds": 7200}]
        require(abs(weighted_average(day) - weighted_average(day * 7)) < 1e-12, "repeating a trajectory changed its average")

    def danger_cannot_be_offset():
        require(safety_gate(98, 1800) <= 59, "severe exposure was offset by other points")

    return [
        ("duration weighting is sample-count invariant", duration_weighting),
        ("repeated trajectories preserve average score", repeated_duration_invariant),
        ("safety gate caps severe exposure", danger_cannot_be_offset),
    ]


def target_app_checks():
    source = read_text()
    return [
        ("scoring profiles are explicit", lambda: require("SCORING_PROFILES" in source, "SCORING_PROFILES missing")),
        ("game samples carry duration", lambda: require("durationSeconds" in source, "durationSeconds missing")),
        ("safety gate is implemented", lambda: require("applySafetyGate" in source, "applySafetyGate missing")),
        ("game trajectory scoring is duration weighted", lambda: require("durationWeightedAverage" in source and "scoreGameTrajectory" in source, "duration-weighted trajectory scorer missing")),
        ("energy is normalized by area and day", lambda: require("energyIntensityKWhM2Day" in source and "energyBudgetKWhM2Day" in source, "area-normalized energy scoring missing")),
        ("sandbox pressure is diagnostic not a score bonus", lambda: require("rawScore + indoorPressure" not in source and "rawScore +=" not in source, "pressure bonus still modifies sandbox score")),
    ]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", choices=("reference", "target-app"), default="reference")
    args = parser.parse_args()
    return run_checks(f"scoring {args.profile}", reference_checks() if args.profile == "reference" else target_app_checks())


if __name__ == "__main__":
    raise SystemExit(main())
