#!/usr/bin/env python3
"""Static integration gates for the Phase 5 game lifecycle and fast-forward loop."""

import re

from validation_common import extract_function, read_text, require, run_checks


SOURCE = read_text()


def extract_scenarios_block() -> str:
    match = re.search(r"const\s+GAME_SCENARIOS\s*=\s*\[(.*?)\n\s*\];", SOURCE, re.S)
    require(match is not None, "GAME_SCENARIOS is missing")
    return match.group(1)


def extract_scenario(scenario_id: str) -> str:
    block = extract_scenarios_block()
    match = re.search(
        rf"\{{[^{{}}]*\bid\s*:\s*['\"]{re.escape(scenario_id)}['\"][^{{}}]*\}}",
        block,
        re.S,
    )
    require(match is not None, f"scenario is missing: {scenario_id}")
    return match.group(0)


def scenarios_bind_environment_and_occupancy():
    block = extract_scenarios_block()
    ids = re.findall(r"\bid\s*:\s*['\"]([^'\"]+)['\"]", block)
    require(ids, "GAME_SCENARIOS contains no scenarios")
    for scenario_id in ids:
        scenario = extract_scenario(scenario_id)
        for field in ("cityId", "month", "occupants"):
            require(re.search(rf"\b{field}\s*:", scenario) is not None,
                    f"{scenario_id} has no explicit {field}")


def family_gathering_has_four_people():
    scenario = extract_scenario("family_gathering")
    require(re.search(r"\boccupants\s*:\s*4\b", scenario) is not None,
            "family_gathering must apply four occupants")


def wuhan_scenarios_bind_wuhan_city():
    block = extract_scenarios_block()
    ids = re.findall(r"\bid\s*:\s*['\"]([^'\"]+)['\"]", block)
    wuhan_ids = [scenario_id for scenario_id in ids if scenario_id.startswith("wuhan_")]
    require(wuhan_ids, "no Wuhan scenarios found")
    for scenario_id in wuhan_ids:
        scenario = extract_scenario(scenario_id)
        require(re.search(r"\bcityId\s*:\s*['\"]420100['\"]", scenario) is not None,
                f"{scenario_id} is not bound to Wuhan city 420100")


def game_lifecycle_helpers_exist_and_are_used():
    for name in ("captureGameBaseline", "restoreGameBaseline", "applyGameScenario"):
        extract_function(SOURCE, name)
    start = extract_function(SOURCE, "startGame")
    require("captureGameBaseline(" in start, "startGame does not capture the sandbox baseline")
    require("applyGameScenario(" in start, "startGame does not apply the selected scenario")


def reset_cancel_or_replay_restores_baseline():
    lifecycle = "\n".join(
        extract_function(SOURCE, name)
        for name in ("resetGame", "cancelGame")
    )
    require("restoreGameBaseline(" in lifecycle,
            "neither resetGame nor cancelGame restores the pre-game baseline")
    result_markup = SOURCE[SOURCE.find('id="gamePhaseResult"'):]
    require(
        "resetGame()" in result_markup or "restoreGameBaseline(" in result_markup,
        "the result/replay path is not wired back through baseline restoration",
    )


def adaptive_step_size_is_present():
    step_function = extract_function(SOURCE, "getGameStepSeconds")
    require("remaining" in step_function.lower() or "duration" in step_function.lower(),
            "getGameStepSeconds does not consider remaining challenge duration")
    require(re.search(r"return\s+Math\.(min|max)|return\s+\w+", step_function) is not None,
            "getGameStepSeconds has no adaptive return path")
    start = extract_function(SOURCE, "startGame")
    require("getGameStepSeconds(" in start, "game loop does not use getGameStepSeconds")


def batch_loop_has_wall_clock_budget():
    start = extract_function(SOURCE, "startGame")
    require("function runBatch" in start, "runBatch is missing from startGame")
    require("performance.now(" in start or "Date.now(" in start,
            "runBatch has no wall-clock time source")
    require(re.search(r"(?:deadline|budget|batchStart|frameStart|timeBudget)", start, re.I) is not None,
            "runBatch has no explicit time-budget variable")
    require("requestAnimationFrame(runBatch)" in start,
            "time-budgeted batches are not yielded to the browser")


def preview_uses_effective_scenario_configuration():
    preview = extract_function(SOURCE, "selectGameScenario")
    require("wuhanClimateTable" not in preview,
            "scenario preview still reads the legacy Wuhan climate table")
    require("currentMonthIdx" not in preview,
            "scenario preview still reads the pre-scenario month")
    require(
        ("sc.cityId" in preview and "sc.month" in preview and "sc.occupants" in preview)
        or re.search(r"(?:effective|scenarioConfig|previewConfig|resolveGameScenario)", preview, re.I),
        "scenario preview does not use the selected scenario's effective configuration",
    )


def main() -> int:
    return run_checks("Phase 5 gameplay integration", [
        ("every scenario explicitly binds city, month and occupants", scenarios_bind_environment_and_occupancy),
        ("family gathering applies four occupants", family_gathering_has_four_people),
        ("Wuhan scenarios bind city 420100", wuhan_scenarios_bind_wuhan_city),
        ("baseline and scenario lifecycle helpers exist and are used", game_lifecycle_helpers_exist_and_are_used),
        ("reset, cancel or replay restores the sandbox baseline", reset_cancel_or_replay_restores_baseline),
        ("game loop uses an adaptive physical step", adaptive_step_size_is_present),
        ("game loop batches against a wall-clock budget", batch_loop_has_wall_clock_budget),
        ("preview uses the effective scenario configuration", preview_uses_effective_scenario_configuration),
    ])


if __name__ == "__main__":
    raise SystemExit(main())
