#!/usr/bin/env python3
"""Static integration gates for Phase 5D events, budgets and runtime HUD."""

import re

from validation_common import extract_function, read_text, require, run_checks


SOURCE = read_text()


def extract_scenarios_block() -> str:
    """Return GAME_SCENARIOS' array body without assuming flat event objects."""
    match = re.search(r"const\s+GAME_SCENARIOS\s*=\s*\[", SOURCE)
    require(match is not None, "GAME_SCENARIOS is missing")
    cursor = match.end() - 1
    depth = 0
    quote = None
    escaped = False
    while cursor < len(SOURCE):
        char = SOURCE[cursor]
        if quote:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
        elif char in ("'", '"', "`"):
            quote = char
        elif char == "[":
            depth += 1
        elif char == "]":
            depth -= 1
            if depth == 0:
                return SOURCE[match.end():cursor]
        cursor += 1
    raise AssertionError("unterminated GAME_SCENARIOS array")


def extract_scenario_objects() -> list[str]:
    """Split the scenarios array into top-level object literals."""
    block = extract_scenarios_block()
    objects = []
    start = None
    depth = 0
    quote = None
    escaped = False
    for index, char in enumerate(block):
        if quote:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
            continue
        if char in ("'", '"', "`"):
            quote = char
        elif char == "{":
            if depth == 0:
                start = index
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0 and start is not None:
                objects.append(block[start:index + 1])
                start = None
    require(objects, "GAME_SCENARIOS contains no scenario objects")
    return objects


def scenario_id(scenario: str) -> str:
    match = re.search(r"\bid\s*:\s*['\"]([^'\"]+)['\"]", scenario)
    require(match is not None, "a GAME_SCENARIOS entry has no id")
    return match.group(1)


def scenario_by_id(wanted_id: str) -> str:
    for scenario in extract_scenario_objects():
        if scenario_id(scenario) == wanted_id:
            return scenario
    raise AssertionError(f"scenario is missing: {wanted_id}")


def extract_events_array(scenario: str) -> str:
    match = re.search(r"\bevents\s*:\s*(?:Object\.freeze\s*\()?\s*\[", scenario)
    require(match is not None, f"{scenario_id(scenario)} has no explicit events array")
    cursor = match.end() - 1
    depth = 0
    quote = None
    escaped = False
    while cursor < len(scenario):
        char = scenario[cursor]
        if quote:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
        elif char in ("'", '"', "`"):
            quote = char
        elif char == "[":
            depth += 1
        elif char == "]":
            depth -= 1
            if depth == 0:
                return scenario[match.end():cursor]
        cursor += 1
    raise AssertionError(f"{scenario_id(scenario)} has an unterminated events array")


def scenarios_define_events_and_limits():
    difficulty_rules = re.search(
        r"(?:GAME_DIFFICULTY|DIFFICULTY_RULES|gameDifficultyRules|resolveGame(?:Budget|Limits)|getGame(?:Budget|Limits))",
        SOURCE,
        re.I,
    ) is not None
    for scenario in extract_scenario_objects():
        sid = scenario_id(scenario)
        require(re.search(r"\bevents\s*:\s*(?:Object\.freeze\s*\()?\s*\[", scenario) is not None,
                f"{sid} has no explicit events array")
        has_energy_budget = re.search(r"\benergyBudgetKWhM2Day\s*:", scenario) is not None
        has_peak_limit = re.search(r"\bmaxPeakPowerW\s*:", scenario) is not None
        has_difficulty = re.search(r"\b(?:diff|difficulty)\s*:", scenario) is not None
        require(has_energy_budget or (difficulty_rules and has_difficulty),
                f"{sid} has neither energyBudgetKWhM2Day nor difficulty budget rules")
        require(has_peak_limit or (difficulty_rules and has_difficulty),
                f"{sid} has neither maxPeakPowerW nor difficulty peak-power rules")


def runtime_event_and_budget_state_exists():
    for state_name in (
        "gameEventLog",
        "gameActiveEvents",
        "gameOutdoorEventModifier",
        "gamePeakPowerW",
    ):
        require(re.search(rf"\b(?:let|const|var)\s+{state_name}\b", SOURCE) is not None,
                f"game runtime state is missing: {state_name}")


def lifecycle_helpers_exist_and_reset_state():
    advance = extract_function(SOURCE, "advanceGameEvents")
    require(re.search(
        r"function\s+advanceGameEvents\s*\(\s*previousSeconds\s*,\s*currentSeconds\s*,\s*sc\s*\)",
        advance,
    ) is not None, "advanceGameEvents must accept previousSeconds, currentSeconds and sc")
    require("gameEventLog" in advance and "gameActiveEvents" in advance,
            "advanceGameEvents does not update event history and active-event state")

    reset = extract_function(SOURCE, "resetGameEvents")
    for state_name in ("gameEventLog", "gameActiveEvents", "gameOutdoorEventModifier", "gamePeakPowerW"):
        require(state_name in reset, f"resetGameEvents does not clear {state_name}")

    budget_ui = extract_function(SOURCE, "updateGameBudgetUI")
    require(re.search(r"energy|kWh", budget_ui, re.I) is not None,
            "updateGameBudgetUI does not expose energy consumption or budget")
    require(re.search(r"peak|power|功率", budget_ui, re.I) is not None,
            "updateGameBudgetUI does not expose peak power")


def start_game_splits_steps_at_event_boundaries():
    start = extract_function(SOURCE, "startGame")
    require("advanceGameEvents(" in start,
            "startGame does not advance deterministic scenario events")
    require(re.search(r"(?:nextEvent|eventBoundary|secondsToEvent|eventSeconds)", start, re.I) is not None,
            "startGame does not compute the next event boundary")
    remaining_match = re.search(r"(?:const|let)\s+remaining\s*=\s*Math\.min\s*\((.*?)\);", start, re.S)
    require(remaining_match is not None, "startGame has no remaining-step boundary calculation")
    require(re.search(r"event", remaining_match.group(1), re.I) is not None,
            "event boundary is not included in startGame's remaining-step split")


def game_loop_tracks_peak_power_and_refreshes_budget_ui():
    start = extract_function(SOURCE, "startGame")
    require("gamePeakPowerW" in start,
            "startGame does not track peak electrical power")
    require(re.search(r"Math\.max\s*\([^)]*gamePeakPowerW|gamePeakPowerW\s*=\s*Math\.max", start, re.S) is not None,
            "gamePeakPowerW is not updated as a maximum")
    require("updateGameBudgetUI(" in start,
            "running game loop does not refresh the budget HUD")


def running_hud_shows_events_energy_and_peak_power():
    run_match = re.search(r'id=["\']gamePhaseRun(?:ning)?["\']', SOURCE)
    require(run_match is not None, "running game phase UI is missing")
    markup = SOURCE[run_match.start():]
    result_at = re.search(r'id=["\']gamePhaseResult["\']', markup)
    if result_at:
        markup = markup[:result_at.start()]

    require(re.search(r'id=["\'][^"\']*(?:Event|Events)[^"\']*["\']', markup, re.I) is not None,
            "running HUD has no event status region")
    require(re.search(r'id=["\'][^"\']*(?:Energy|Budget)[^"\']*["\']', markup, re.I) is not None,
            "running HUD has no energy-budget region")
    require(re.search(r'id=["\'][^"\']*(?:Peak|Power)[^"\']*["\']', markup, re.I) is not None,
            "running HUD has no peak-power region")


def events_are_clearly_labeled_as_game_disturbances():
    event_markup = re.search(r'id=["\'][^"\']*(?:Event|Events)[^"\']*["\']', SOURCE, re.I)
    require(event_markup is not None, "game event UI is missing")
    nearby = SOURCE[max(0, event_markup.start() - 500):event_markup.start() + 1200]
    require(re.search(r"游戏(?:事件|扰动)|场景扰动|挑战扰动", nearby) is not None,
            "event UI is not explicitly labeled as a game/scenario disturbance")


def representative_scenarios_have_required_events():
    heat = extract_events_array(scenario_by_id("wuhan_summer"))
    haze = extract_events_array(scenario_by_id("wuhan_haze"))
    family = extract_events_array(scenario_by_id("family_gathering"))

    require(re.search(r"高温|heat|temperature|temp", heat, re.I) is not None,
            "wuhan_summer has no high-temperature event")
    require(re.search(r"雾霾|haze|pm2(?:\.|_)?5|particles?", haze, re.I) is not None,
            "wuhan_haze has no haze/PM2.5 event")
    require(re.search(r"人数|occupan|people|person|聚会", family, re.I) is not None,
            "family_gathering has no occupancy event")


def main() -> int:
    return run_checks("Phase 5D game events and budgets", [
        ("every scenario defines events and budget or difficulty limits", scenarios_define_events_and_limits),
        ("event, modifier and peak-power runtime state exists", runtime_event_and_budget_state_exists),
        ("event lifecycle and budget UI helpers exist", lifecycle_helpers_exist_and_reset_state),
        ("game loop splits physical steps at event boundaries", start_game_splits_steps_at_event_boundaries),
        ("game loop tracks peak power and refreshes budget UI", game_loop_tracks_peak_power_and_refreshes_budget_ui),
        ("running HUD exposes events, energy budget and peak power", running_hud_shows_events_energy_and_peak_power),
        ("event UI labels events as game disturbances", events_are_clearly_labeled_as_game_disturbances),
        ("heat, haze and family scenarios contain representative events", representative_scenarios_have_required_events),
    ])


if __name__ == "__main__":
    raise SystemExit(main())
