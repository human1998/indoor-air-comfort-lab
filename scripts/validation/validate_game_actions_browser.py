#!/usr/bin/env python3
"""Validate Phase 5C interactive game decisions in real Chrome.

The checks exercise the application-owned game loop and action API.  They cover
the first two decision checkpoints, verify that every supported device action
is auditable, and ensure cancelling an interrupted challenge restores the
pre-game sandbox without leaking transient game state.
"""

from __future__ import annotations

import argparse
import math

from validate_physics_browser import chrome_process, find_chrome, serve_workspace
from validation_common import require, run_checks


PREPARE_AND_START = r"""
() => {
    resetSimulation();
    simPaused = true;
    outdoorDataMode = 'city';
    currentCityId = '110000';
    currentMonthIdx = 3;
    indoorTemp = 22.75;
    indoorHumidity = 48;
    indoorHumidityRatio = NaN;
    indoorCO2 = 640;
    indoorPM2_5 = 18;
    acOn = false;
    acMode = 'cool';
    acTargetTemp = 25;
    components = [
        { id: 'action-window', type: 'window', side: 'top', posRatio: 0.5,
          width: 120, height: 140, openAngle: 15, outdoorCoupled: true },
        { id: 'action-freshair', type: 'freshair', side: 'right', posRatio: 0.4,
          capacity: 100 },
        { id: 'action-purifier', type: 'purifier', x: roomX + roomW * 0.6,
          y: roomY + roomH * 0.55, cadr: 125 }
    ];
    components.forEach(updateComponentCoords);

    const baseline = {
        cityId: String(currentCityId), month: currentMonthIdx,
        temp: indoorTemp, humidity: indoorHumidity, co2: indoorCO2,
        acOn, acMode, acTargetTemp,
        components: JSON.parse(JSON.stringify(components))
    };

    gameBaselineState = null;
    appMode = 'game';
    gameState = 'config';
    gameScenarioId = 'wuhan_summer';
    gameDuration = '24h';
    setGameRunMode('interactive');
    startGame();
    return baseline;
}
"""


CHECKPOINT_SNAPSHOT = r"""
() => ({
    state: gameState,
    runMode: gameRunMode,
    awaiting: gameAwaitingDecision,
    elapsed: gameElapsedSeconds,
    progressText: document.getElementById('gameProgressText').innerText,
    continueVisible: !document.getElementById('gameContinueBtn').classList.contains('hidden'),
    statusText: document.getElementById('gameDecisionStatus').innerText
})
"""


RUN_ACTIONS = r"""
() => {
    const clone = value => JSON.parse(JSON.stringify(value));
    const state = () => ({
        acOn, acTargetTemp,
        windowAngles: components.filter(c => c.type === 'window').map(c => c.openAngle),
        freshair: components.filter(c => c.type === 'freshair').map(c => c.capacity),
        purifier: components.filter(c => c.type === 'purifier').map(c => c.cadr)
    });
    const calls = [
        'ac_toggle', 'temp_down', 'temp_up',
        'windows_open', 'windows_close',
        'freshair_high', 'freshair_low',
        'purifier_high', 'purifier_low'
    ];
    const transitions = [];
    calls.forEach(action => {
        const before = state();
        const returned = applyGameAction(action);
        transitions.push({ action, before, after: state(), returned });
    });
    return {
        transitions,
        log: clone(gameActionLog),
        elapsed: gameElapsedSeconds,
        actionCountText: document.getElementById('gameActionCount').innerText
    };
}
"""


CANCELLED_SNAPSHOT = r"""
() => ({
    state: gameState,
    cityId: String(currentCityId), month: currentMonthIdx,
    temp: indoorTemp, humidity: indoorHumidity, co2: indoorCO2,
    acOn, acMode, acTargetTemp,
    components: JSON.parse(JSON.stringify(components)),
    awaiting: gameAwaitingDecision,
    elapsed: gameElapsedSeconds,
    actionLogLength: gameActionLog.length,
    resumeCallbackCleared: gameResumeCallback === null,
    baselineCleared: gameBaselineState === null
})
"""


def finite_number(value: object) -> bool:
    return isinstance(value, (int, float)) and math.isfinite(value)


def action_changed(transition: dict) -> bool:
    return transition["before"] != transition["after"]


def game_action_checks(results: dict):
    expected_actions = {
        "ac_toggle", "temp_down", "temp_up", "windows_open", "windows_close",
        "freshair_high", "freshair_low", "purifier_high", "purifier_low",
    }

    def interactive_run_stops_at_first_checkpoint():
        first = results["firstCheckpoint"]
        require(first["state"] in {"run", "running"}, f"unexpected run state: {first['state']}")
        require(first["runMode"] == "interactive", f"run mode is {first['runMode']}")
        require(first["awaiting"], "game did not pause for a decision")
        require(first["continueVisible"], "continue button is hidden at the decision point")
        require(abs(first["elapsed"] - 21_600) <= 60, f"first checkpoint elapsed={first['elapsed']}")
        require("25" in first["progressText"], f"progress does not show 25%: {first['progressText']}")

    def all_supported_actions_change_device_state():
        transitions = results["actions"]["transitions"]
        require({item["action"] for item in transitions} == expected_actions, "action coverage is incomplete")
        unchanged = [item["action"] for item in transitions if not action_changed(item)]
        require(not unchanged, f"actions did not change state: {unchanged}")

    def action_log_is_complete_and_timestamped():
        actions = results["actions"]
        log = actions["log"]
        require(len(log) == len(expected_actions), f"expected 9 log entries, got {len(log)}")
        logged_ids = {entry.get("action") or entry.get("id") or entry.get("type") for entry in log}
        require(logged_ids == expected_actions, f"logged action ids differ: {logged_ids}")
        require(all(finite_number(entry.get("simSeconds")) for entry in log), "log contains invalid simSeconds")
        require(all(abs(entry["simSeconds"] - actions["elapsed"]) <= 1e-6 for entry in log), "actions were not logged at the paused simulation time")
        require(all(isinstance(entry.get("before"), dict) and isinstance(entry.get("after"), dict) for entry in log), "log entry lacks before/after snapshots")
        require(all(entry["before"] != entry["after"] for entry in log), "a log before/after pair is unchanged")
        require("9" in actions["actionCountText"], f"action counter was not updated: {actions['actionCountText']}")

    def ac_and_airflow_actions_reach_expected_bounds():
        by_id = {item["action"]: item for item in results["actions"]["transitions"]}
        require(by_id["ac_toggle"]["after"]["acOn"], "AC toggle did not turn AC on")
        require(by_id["temp_down"]["after"]["acTargetTemp"] == by_id["temp_down"]["before"]["acTargetTemp"] - 1, "temperature down is not a 1 C step")
        require(by_id["temp_up"]["after"]["acTargetTemp"] == by_id["temp_up"]["before"]["acTargetTemp"] + 1, "temperature up is not a 1 C step")
        require(all(angle == 90 for angle in by_id["windows_open"]["after"]["windowAngles"]), "window open action did not reach 90 degrees")
        require(all(angle == 0 for angle in by_id["windows_close"]["after"]["windowAngles"]), "window close action did not reach 0 degrees")
        require(by_id["freshair_high"]["after"]["freshair"][0] > by_id["freshair_low"]["after"]["freshair"][0], "fresh-air high/low ordering is wrong")
        require(by_id["purifier_high"]["after"]["purifier"][0] > by_id["purifier_low"]["after"]["purifier"][0], "purifier high/low ordering is wrong")

    def continue_advances_to_next_checkpoint():
        first = results["firstCheckpoint"]
        second = results["secondCheckpoint"]
        require(second["awaiting"], "game did not pause at the second checkpoint")
        require(second["elapsed"] > first["elapsed"], "continue did not advance simulated time")
        require(abs(second["elapsed"] - 43_200) <= 60, f"second checkpoint elapsed={second['elapsed']}")
        require("50" in second["progressText"], f"progress does not show 50%: {second['progressText']}")

    def cancel_restores_complete_baseline():
        baseline = results["baseline"]
        cancelled = results["cancelled"]
        require(cancelled["state"] == "config", f"cancel state is {cancelled['state']}")
        for key in ("cityId", "month", "temp", "humidity", "co2", "acOn", "acMode", "acTargetTemp", "components"):
            require(cancelled[key] == baseline[key], f"cancel did not restore {key}")

    def cancel_clears_transient_interaction_state():
        cancelled = results["cancelled"]
        require(not cancelled["awaiting"], "decision pause leaked after cancel")
        require(cancelled["elapsed"] == 0, f"elapsed time leaked after cancel: {cancelled['elapsed']}")
        require(cancelled["actionLogLength"] == 0, "action log leaked after cancel")
        require(cancelled["resumeCallbackCleared"], "resume callback leaked after cancel")
        require(cancelled["baselineCleared"], "captured baseline was not released after restore")

    return [
        ("interactive 24h run pauses at the 25% decision point", interactive_run_stops_at_first_checkpoint),
        ("all nine AC, window, fresh-air and purifier actions mutate state", all_supported_actions_change_device_state),
        ("each action records simSeconds and before/after snapshots", action_log_is_complete_and_timestamped),
        ("device actions apply their expected levels and bounds", ac_and_airflow_actions_reach_expected_bounds),
        ("continue advances from the 25% to the 50% checkpoint", continue_advances_to_next_checkpoint),
        ("cancel restores the complete pre-game sandbox baseline", cancel_restores_complete_baseline),
        ("cancel clears action, checkpoint and resume state", cancel_clears_transient_interaction_state),
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chrome", help="path to Chrome/Chromium executable")
    parser.add_argument("--headed", action="store_true", help="show the browser window")
    args = parser.parse_args()

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("ERROR: Python Playwright is required: python3 -m pip install playwright")
        return 2

    try:
        executable = find_chrome(args.chrome)
        with serve_workspace() as app_url, chrome_process(executable, args.headed) as endpoint:
            with sync_playwright() as playwright:
                browser = playwright.chromium.connect_over_cdp(endpoint)
                context = browser.contexts[0]
                page = context.pages[0] if context.pages else context.new_page()
                page.goto(app_url, wait_until="domcontentloaded", timeout=30_000)
                page.wait_for_function(
                    "typeof setGameRunMode === 'function' && "
                    "typeof applyGameAction === 'function' && "
                    "typeof continueGameAfterDecision === 'function'",
                    timeout=30_000,
                )

                results = {"baseline": page.evaluate(PREPARE_AND_START)}
                page.wait_for_function("gameAwaitingDecision && gameElapsedSeconds >= 21600", timeout=15_000)
                results["firstCheckpoint"] = page.evaluate(CHECKPOINT_SNAPSHOT)
                results["actions"] = page.evaluate(RUN_ACTIONS)

                page.evaluate("continueGameAfterDecision()")
                page.wait_for_function("gameAwaitingDecision && gameElapsedSeconds >= 43200", timeout=15_000)
                results["secondCheckpoint"] = page.evaluate(CHECKPOINT_SNAPSHOT)

                page.evaluate("cancelGame()")
                page.wait_for_function("gameState === 'config'", timeout=10_000)
                results["cancelled"] = page.evaluate(CANCELLED_SNAPSHOT)
                browser.close()

        return run_checks("interactive game action browser scenarios", game_action_checks(results))
    except Exception as exc:
        print(f"ERROR: game action browser setup failed: {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
