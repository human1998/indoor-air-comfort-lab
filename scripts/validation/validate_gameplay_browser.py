#!/usr/bin/env python3
"""Validate Phase 5 game scenarios and accelerated stepping in real Chrome.

The checks execute the functions defined by ``index.html``.  They intentionally
cover both configuration contracts and short physical trajectories so a scene
cannot pass by changing labels without changing the environment model.
"""

from __future__ import annotations

import argparse
import math
import time

from validate_physics_browser import chrome_process, find_chrome, serve_workspace
from validation_common import require, run_checks


GAMEPLAY_SCENARIOS = r"""
() => {
    const clone = value => JSON.parse(JSON.stringify(value));
    const scenario = id => GAME_SCENARIOS.find(item => item.id === id);
    const snapshot = () => ({
        cityId: String(currentCityId), month: currentMonthIdx,
        occupants: numOccupants, temp: indoorTemp, humidity: indoorHumidity,
        co2: indoorCO2, pm25: indoorPM2_5, energyKWh: environmentEnergyKWh,
        components: clone(components), outdoor: clone(getOutdoorData())
    });
    const advance = (seconds, dt) => {
        let elapsed = 0;
        while (elapsed < seconds - 1e-9) {
            const step = Math.min(dt, seconds - elapsed);
            stepEnvironment(step, { updateVisuals: false });
            elapsed += step;
        }
        return snapshot();
    };
    const prepareReference = () => {
        resetSimulation();
        simPaused = true;
        outdoorDataMode = 'manual';
        manualOutdoorData = {
            temp: 32, humidity: 70, pm25: 55, pm10: 80,
            windSpeed: 0, windDir: 0, pressureHpa: 1013.25
        };
        indoorTemp = 24.5;
        indoorHumidity = 50;
        indoorHumidityRatio = NaN;
        indoorCO2 = 500;
        indoorPM1_0 = 12;
        indoorPM2_5 = 25;
        indoorPM10 = 30;
        indoorTVOC = 300;
        environmentEnergyKWh = 0;
        acOn = false;
        components = [{
            id: 'game-browser-human', type: 'human',
            x: roomX + roomW / 2, y: roomY + roomH / 2
        }];
        numOccupants = 2;
    };

    // Baseline round-trip includes values that used to leak between attempts.
    prepareReference();
    outdoorDataMode = 'city';
    currentCityId = '110000';
    currentMonthIdx = 2;
    indoorTemp = 23.25;
    indoorCO2 = 777;
    acOn = true;
    acMode = 'heat';
    acTargetTemp = 25;
    components.push({
        id: 'game-browser-purifier', type: 'purifier',
        x: roomX + roomW * 0.6, y: roomY + roomH * 0.5, cadr: 250
    });
    const captured = captureGameBaseline();
    const capturedCopy = clone(gameBaselineState || captured);
    currentCityId = '460200';
    currentMonthIdx = 10;
    indoorTemp = 41;
    indoorCO2 = 2400;
    numOccupants = 9;
    acOn = false;
    components = [];
    restoreGameBaseline({ clear: false });
    const restored = snapshot();
    restored.acOn = acOn;
    restored.acMode = acMode;
    restored.acTargetTemp = acTargetTemp;

    // Scene builders must be pure with respect to the captured baseline.
    const familyDefinition = scenario('family_gathering');
    const summerDefinition = scenario('wuhan_summer');
    const winterDefinition = scenario('wuhan_winter');
    const familyBuilt = clone(buildGameScenarioState(familyDefinition, capturedCopy));
    const summerBuilt = clone(buildGameScenarioState(summerDefinition, capturedCopy));
    const baselineAfterBuild = clone(gameBaselineState);

    // Applying family gathering must create an active human source for 4 people.
    restoreGameBaseline({ clear: false });
    applyGameScenario(familyDefinition);
    simPaused = true;
    indoorCO2 = 500;
    const familyApplied = snapshot();
    const familyHumanCount = components.filter(item => item.type === 'human').length;
    const familyWithHuman = advance(600, 10);
    indoorCO2 = 500;
    components = components.filter(item => item.type !== 'human');
    const familyWithoutHuman = advance(600, 10);

    // Every Wuhan-labelled challenge must force the Wuhan city boundary.
    restoreGameBaseline({ clear: false });
    currentCityId = '110000';
    applyGameScenario(summerDefinition);
    simPaused = true;
    const summerApplied = snapshot();

    // Summer and winter must produce measurably distinct outdoor and indoor paths.
    indoorTemp = 24.5;
    indoorHumidity = 50;
    indoorHumidityRatio = NaN;
    components = [];
    const summerTrajectory = advance(3600, getGameStepSeconds('24h'));
    restoreGameBaseline({ clear: false });
    currentCityId = '310000';
    applyGameScenario(winterDefinition);
    simPaused = true;
    const winterApplied = snapshot();
    indoorTemp = 24.5;
    indoorHumidity = 50;
    indoorHumidityRatio = NaN;
    components = [];
    const winterTrajectory = advance(3600, getGameStepSeconds('24h'));

    const steps = {
        day: getGameStepSeconds('24h'),
        week: getGameStepSeconds('1w'),
        month: getGameStepSeconds('1m')
    };

    // A short, deterministic benchmark compares the accelerated day step with
    // the 1-second reference without spending minutes simulating a full game.
    prepareReference();
    const referenceStart = collectFullState();
    const fine = advance(900, 1);
    applyFullState(referenceStart);
    simPaused = true;
    const accelerated = advance(900, steps.day);

    return {
        captured: capturedCopy, restored,
        baselineAfterBuild, familyBuilt, summerBuilt,
        familyApplied, familyHumanCount, familyWithHuman, familyWithoutHuman,
        summerApplied, winterApplied, summerTrajectory, winterTrajectory,
        steps, fine, accelerated
    };
}
"""


def close(left: float, right: float, tolerance: float) -> bool:
    return math.isfinite(left) and math.isfinite(right) and abs(left - right) <= tolerance


def gameplay_checks(results: dict):
    def baseline_round_trip_restores_state_and_components():
        restored = results["restored"]
        require(restored["cityId"] == "110000", "city was not restored")
        require(restored["month"] == 2, "month was not restored")
        require(restored["occupants"] == 2, "occupant count was not restored")
        require(close(restored["temp"], 23.25, 1e-9), "temperature was not restored")
        require(close(restored["co2"], 777, 1e-9), "CO2 was not restored")
        require(restored["acOn"] and restored["acMode"] == "heat", "AC state was not restored")
        require(close(restored["acTargetTemp"], 25, 1e-9), "AC target was not restored")
        ids = {item["id"] for item in restored["components"]}
        require(ids == {"game-browser-human", "game-browser-purifier"}, f"components were not restored: {ids}")

    def builders_do_not_mutate_baseline():
        captured = results["captured"]
        after = results["baselineAfterBuild"]
        require(after == captured, "buildGameScenarioState mutated gameBaselineState")
        require(results["familyBuilt"] != captured, "family builder returned the unchanged baseline")
        require(results["summerBuilt"] != captured, "Wuhan builder returned the unchanged baseline")

    def family_scene_activates_four_person_source():
        applied = results["familyApplied"]
        require(applied["occupants"] == 4, f"family scene applied {applied['occupants']} occupants")
        require(results["familyHumanCount"] >= 1, "family scene has no human component")
        with_human = results["familyWithHuman"]["co2"]
        without_human = results["familyWithoutHuman"]["co2"]
        require(with_human > without_human + 20, f"four-person source did not affect CO2: {with_human:.2f} vs {without_human:.2f}")

    def wuhan_scenes_force_city_and_month():
        summer = results["summerApplied"]
        winter = results["winterApplied"]
        require(summer["cityId"] == "420100", f"summer city is {summer['cityId']}")
        require(winter["cityId"] == "420100", f"winter city is {winter['cityId']}")
        require(summer["month"] == 6, f"summer month index is {summer['month']}")
        require(winter["month"] == 0, f"winter month index is {winter['month']}")

    def seasonal_scenes_have_distinct_physics():
        summer = results["summerApplied"]["outdoor"]
        winter = results["winterApplied"]["outdoor"]
        require(abs(summer["temp"] - winter["temp"]) >= 8, "summer/winter outdoor temperatures are not distinct")
        final_gap = abs(results["summerTrajectory"]["temp"] - results["winterTrajectory"]["temp"])
        require(final_gap >= 0.2, f"seasonal indoor trajectories differ by only {final_gap:.3f} C")

    def duration_steps_are_bounded_and_monotonic():
        day, week, month = (results["steps"][key] for key in ("day", "week", "month"))
        require(all(math.isfinite(value) and value > 0 for value in (day, week, month)), "step contains a non-positive/non-finite value")
        require(1 <= day <= 300, f"24h step is unreasonable: {day}s")
        require(day <= week <= 600, f"weekly step is unreasonable: {week}s")
        require(week <= month <= 900, f"monthly step is unreasonable: {month}s")

    def accelerated_short_run_tracks_reference():
        fine, accelerated = results["fine"], results["accelerated"]
        require(close(fine["temp"], accelerated["temp"], 0.15), f"temperature drifted: {fine['temp']:.4f} vs {accelerated['temp']:.4f}")
        require(close(fine["humidity"], accelerated["humidity"], 0.5), "humidity drift exceeded 0.5 percentage point")
        require(close(fine["co2"], accelerated["co2"], 3), f"CO2 drifted: {fine['co2']:.3f} vs {accelerated['co2']:.3f}")
        require(close(fine["pm25"], accelerated["pm25"], 0.5), "PM2.5 drift exceeded 0.5 ug/m3")

    def long_horizon_runs_finish_within_interactive_time():
        run_times = results["runTimes"]
        require(
            all(run_times[duration] <= 8 for duration in ("24h", "1w", "1m")),
            "run times: " + ", ".join(f"{duration}={run_times[duration]:.2f}s" for duration in ("24h", "1w", "1m")),
        )

    def cancel_path_restores_pre_game_baseline():
        cancelled = results["cancelled"]
        require(cancelled["state"] == "config", "cancel did not return to configuration")
        require(cancelled["cityId"] == "110000" and cancelled["month"] == 2, "cancel did not restore city/month")
        require(close(cancelled["temp"], 22.22, 1e-9), "cancel did not restore indoor temperature")
        require(cancelled["occupants"] == 2, "cancel did not restore occupants")

    return [
        ("game baseline restores critical state and components", baseline_round_trip_restores_state_and_components),
        ("scenario builders leave the captured baseline immutable", builders_do_not_mutate_baseline),
        ("family gathering activates a four-person CO2 source", family_scene_activates_four_person_source),
        ("Wuhan summer and winter force city 420100 and their months", wuhan_scenes_force_city_and_month),
        ("seasonal scenes create distinct outdoor and indoor physics", seasonal_scenes_have_distinct_physics),
        ("24h/week/month solver steps are bounded and monotonic", duration_steps_are_bounded_and_monotonic),
        ("accelerated short run remains close to 1-second reference", accelerated_short_run_tracks_reference),
        ("24h/week/month runs each finish within 8 seconds", long_horizon_runs_finish_within_interactive_time),
        ("cancelling a running challenge restores its baseline", cancel_path_restores_pre_game_baseline),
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
                    "typeof captureGameBaseline === 'function' && "
                    "typeof restoreGameBaseline === 'function' && "
                    "typeof buildGameScenarioState === 'function' && "
                    "typeof applyGameScenario === 'function' && "
                    "typeof getGameStepSeconds === 'function'",
                    timeout=30_000,
                )
                results = page.evaluate(GAMEPLAY_SCENARIOS)
                page.evaluate("""() => {
                    gameBaselineState = null;
                    resetSimulation();
                    currentCityId = '110000';
                    currentMonthIdx = 2;
                    indoorTemp = 22.22;
                    numOccupants = 2;
                    appMode = 'game';
                    gameScenarioId = 'family_gathering';
                    gameDuration = '1m';
                    startGame();
                    cancelGame();
                }""")
                page.wait_for_function("gameState === 'config'", timeout=10_000)
                results["cancelled"] = page.evaluate("""() => ({
                    state: gameState, cityId: String(currentCityId), month: currentMonthIdx,
                    temp: indoorTemp, occupants: numOccupants
                })""")
                results["runTimes"] = {}
                for duration in ("24h", "1w", "1m"):
                    page.evaluate(
                        """duration => {
                            gameBaselineState = null;
                            resetSimulation();
                            appMode = 'game';
                            setGameRunMode('fast');
                            gameScenarioId = 'wuhan_spring';
                            gameDuration = duration;
                            startGame();
                        }""",
                        duration,
                    )
                    started = time.monotonic()
                    page.wait_for_function("gameState === 'result'", timeout=20_000)
                    results["runTimes"][duration] = time.monotonic() - started
                    page.evaluate("resetGame()")
                browser.close()
        print("  measured full-run times: " + ", ".join(
            f"{duration}={results['runTimes'][duration]:.2f}s" for duration in ("24h", "1w", "1m")
        ))
        return run_checks("gameplay browser scenarios", gameplay_checks(results))
    except Exception as exc:
        print(f"ERROR: gameplay browser setup failed: {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
