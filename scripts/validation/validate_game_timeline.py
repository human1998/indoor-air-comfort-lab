#!/usr/bin/env python3
"""Static integration gates for the Phase 5 timeline playback mode."""

from validation_common import extract_function, read_text, require, run_checks


SOURCE = read_text()


def timeline_mode_is_selectable():
    require('id="gameRunTimelineBtn"' in SOURCE, "timeline run-mode button is missing")
    require("setGameRunMode('timeline')" in SOURCE, "timeline mode button is not wired")
    setter = extract_function(SOURCE, "setGameRunMode")
    require("'timeline'" in setter, "run-mode state rejects timeline")


def samples_capture_environment_devices_and_energy():
    capture = extract_function(SOURCE, "captureGameTimelineSample")
    for field in ("temp", "humid", "co2", "pm25", "tvoc", "pmv", "energyKWh", "totalPower", "outdoorTemp", "occupants", "activeEventIds"):
        require(field in capture, f"timeline sample omits {field}")
    start = extract_function(SOURCE, "startGame")
    require("captureGameTimelineSample(0, 0)" in start, "timeline has no initial state")
    require("captureGameTimelineSample(simSeconds" in start, "game loop does not collect timeline samples")


def playback_supports_scrub_play_step_and_speed():
    for function_name in (
        "openGameTimelinePlayback", "closeGameTimelinePlayback", "renderGameTimelineFrame",
        "setGameTimelineCursor", "stepGameTimeline", "toggleGameTimelinePlayback", "setGameTimelineSpeed",
    ):
        extract_function(SOURCE, function_name)
    for identifier in ("gameTimelineOverlay", "gameTimelineRange", "gameTimelinePlayBtn", "gameTimelineSpeed", "gameTimelineMarkers"):
        require(f'id="{identifier}"' in SOURCE, f"timeline control is missing: {identifier}")


def timeline_is_read_only_and_preserves_result_path():
    render = extract_function(SOURCE, "renderGameTimelineFrame")
    require("applyFullState" not in render and "stepEnvironment" not in render, "scrubbing mutates the live simulation")
    close = extract_function(SOURCE, "closeGameTimelinePlayback")
    require("gamePhaseResult" in close, "closing timeline does not return to the result")
    finish = extract_function(SOURCE, "finishGame")
    require("runMode === 'timeline'" in finish and "openGameTimelinePlayback(true)" in finish, "timeline mode does not open after scoring")


def events_and_actions_are_navigable():
    markers = extract_function(SOURCE, "renderGameTimelineMarkers")
    require("gameEventLog.forEach" in markers, "event markers are missing")
    require("gameActionLog.forEach" in markers, "action markers are missing")
    require("setGameTimelineCursor" in markers, "markers are not navigable")


def responsive_and_accessible_dialog_is_present():
    require('role="dialog"' in SOURCE and 'aria-labelledby="gameTimelineTitle"' in SOURCE, "timeline dialog semantics are incomplete")
    require("100dvh" in SOURCE, "mobile timeline is not full-height")
    require("prefers-reduced-motion" in SOURCE, "reduced-motion behavior is missing")
    require("handleOnboardingKeydown" in SOURCE and "closeGameTimelinePlayback" in SOURCE, "timeline keyboard close/focus trap is missing")


def main() -> int:
    return run_checks("game timeline integration", [
        ("timeline is a selectable run mode", timeline_mode_is_selectable),
        ("samples include environment, devices and energy", samples_capture_environment_devices_and_energy),
        ("playback supports scrub, play, step and speed", playback_supports_scrub_play_step_and_speed),
        ("playback is read-only and preserves the result path", timeline_is_read_only_and_preserves_result_path),
        ("events and actions are navigable", events_and_actions_are_navigable),
        ("dialog is responsive and accessible", responsive_and_accessible_dialog_is_present),
    ])


if __name__ == "__main__":
    raise SystemExit(main())
