#!/usr/bin/env python3
"""Validate Phase 5D game events and resource-budget HUD in real Chrome.

The checks run the application-owned event scheduler instead of reproducing it
in Python.  Synthetic events use the same tuple schema as ``GAME_SCENARIOS`` so
large-step, boundary and reversible-effect behaviour can be isolated from a
specific challenge's content.
"""

from __future__ import annotations

import argparse
import math

from validate_physics_browser import chrome_process, find_chrome, serve_workspace
from validation_common import require, run_checks


EVENT_SCENARIOS = r"""
() => {
    const clone = value => JSON.parse(JSON.stringify(value));
    const totalSeconds = 24 * 3600;
    const scenario = {
        id: 'browser-event-contract', name: '浏览器事件契约', occupants: 2,
        energyBudgetKWhM2Day: 0.30, maxPeakPowerW: 5000,
        events: [
            ['heat-test', '高温预警', 0.10, 0.20, 'tempDelta', 8],
            ['haze-test', '雾霾过境', 0.30, 0.40, 'pm25Multiplier', 4],
            ['family-test', '家庭来客', 0.50, 0.60, 'occupants', 5]
        ]
    };
    const eventTime = (tuple, index) => tuple[index] * totalSeconds;
    const midpoint = tuple => (eventTime(tuple, 2) + eventTime(tuple, 3)) / 2;
    const byType = type => scenario.events.find(item => item[4] === type);
    const prepare = () => {
        resetSimulation();
        simPaused = true;
        gameDuration = '24h';
        gameState = 'running';
        gameElapsedSeconds = 0;
        outdoorDataMode = 'city';
        currentCityId = '420100';
        currentMonthIdx = 6;
        numOccupants = 2;
        environmentEnergyKWh = 0;
        gameEnergyTotal = 0;
        environmentPower.totalElectricalPowerW = 0;
        resetGameEvents();
    };
    const outdoor = () => {
        const value = getOutdoorData();
        return { temp: value.temp, pm25: value.pm25 };
    };
    const state = () => ({
        log: clone(gameEventLog),
        active: clone(gameActiveEvents),
        modifier: clone(gameOutdoorEventModifier),
        occupants: numOccupants,
        outdoor: outdoor()
    });

    // A single scheduler call crosses every start/end boundary.  Each event
    // must still emit exactly one start and one end transition.
    prepare();
    advanceGameEvents(0, totalSeconds, scenario);
    const largeStep = state();

    // Observe each reversible effect while active and after its end.  The
    // weather bundle checksum protects the imported source data from mutation.
    prepare();
    const weatherBefore = JSON.stringify(WEATHER_2025_BUNDLE);
    const baseOutdoor = outdoor();
    const heat = byType('tempDelta');
    advanceGameEvents(0, midpoint(heat), scenario);
    const heatActive = state();
    advanceGameEvents(midpoint(heat), eventTime(heat, 3) + 1, scenario);
    const heatEnded = state();
    const weatherAfterHeat = JSON.stringify(WEATHER_2025_BUNDLE);

    prepare();
    const hazeBase = outdoor();
    const haze = byType('pm25Multiplier');
    advanceGameEvents(0, midpoint(haze), scenario);
    const hazeActive = state();
    advanceGameEvents(midpoint(haze), eventTime(haze, 3) + 1, scenario);
    const hazeEnded = state();

    prepare();
    const family = byType('occupants');
    const occupantsBefore = numOccupants;
    advanceGameEvents(0, midpoint(family), scenario);
    const familyActive = state();
    advanceGameEvents(midpoint(family), eventTime(family, 3) + 1, scenario);
    const familyEnded = state();

    // Boundary calls emulate solver split points exactly.  Duplicate calls on
    // the same boundary must be idempotent and no transition may be omitted.
    prepare();
    const boundaries = scenario.events.flatMap(item => [eventTime(item, 2), eventTime(item, 3)])
        .sort((left, right) => left - right);
    let previous = 0;
    const boundarySnapshots = [];
    boundaries.forEach(boundary => {
        advanceGameEvents(previous, boundary, scenario);
        advanceGameEvents(boundary, boundary, scenario);
        boundarySnapshots.push({ boundary, logLength: gameEventLog.length, active: clone(gameActiveEvents) });
        previous = boundary;
    });
    const boundaryFinal = state();

    // The HUD should reflect cumulative energy and the maximum observed power,
    // and the bar must move as the budget is consumed.
    prepare();
    gameElapsedSeconds = totalSeconds;
    environmentEnergyKWh = 0.25;
    gameEnergyTotal = 0.25;
    environmentPower.totalElectricalPowerW = 650;
    gamePeakPowerW = Math.max(gamePeakPowerW, environmentPower.totalElectricalPowerW);
    updateGameBudgetUI(scenario, totalSeconds);
    const budgetFirst = {
        energy: document.getElementById('gameBudgetEnergy')?.innerText || '',
        peak: document.getElementById('gameBudgetPeak')?.innerText || '',
        bar: document.getElementById('gameBudgetBar')?.style.width || '',
        peakW: gamePeakPowerW
    };
    environmentEnergyKWh = 1.5;
    gameEnergyTotal = 1.5;
    environmentPower.totalElectricalPowerW = 1325;
    gamePeakPowerW = Math.max(gamePeakPowerW, environmentPower.totalElectricalPowerW);
    updateGameBudgetUI(scenario, totalSeconds);
    const budgetSecond = {
        energy: document.getElementById('gameBudgetEnergy')?.innerText || '',
        peak: document.getElementById('gameBudgetPeak')?.innerText || '',
        bar: document.getElementById('gameBudgetBar')?.style.width || '',
        peakW: gamePeakPowerW
    };

    // The normal cancellation/reset path must restore occupants and release all
    // transient event and peak-power state.
    prepare();
    captureGameBaseline();
    advanceGameEvents(0, midpoint(heat), scenario);
    gamePeakPowerW = 900;
    gameCancelFlag = true;
    resetGame();
    const cancelled = {
        state: gameState,
        occupants: numOccupants,
        logLength: gameEventLog.length,
        activeLength: Object.keys(gameActiveEvents || {}).length,
        modifier: clone(gameOutdoorEventModifier),
        peakW: gamePeakPowerW,
        baselineCleared: gameBaselineState === null
    };

    return {
        totalSeconds, scenario, largeStep,
        weatherUnchanged: weatherBefore === weatherAfterHeat,
        baseOutdoor, heatActive, heatEnded,
        hazeBase, hazeActive, hazeEnded,
        occupantsBefore, familyActive, familyEnded,
        boundaries, boundarySnapshots, boundaryFinal,
        budgetFirst, budgetSecond, cancelled
    };
}
"""


def finite(value: object) -> bool:
    return isinstance(value, (int, float)) and math.isfinite(value)


def active_ids(value: object) -> set[str]:
    if isinstance(value, list):
        return {
            str(item.get("id", item)) if isinstance(item, dict) else str(item)
            for item in value
        }
    if isinstance(value, dict):
        return set(map(str, value.keys()))
    return set()


def event_phase(entry: dict) -> str:
    return str(entry.get("phase") or entry.get("action") or entry.get("status") or "").lower()


def event_id(entry: dict) -> str:
    return str(entry.get("eventId") or entry.get("id") or entry.get("event") or "")


def width_percent(value: str) -> float:
    try:
        return float(value.strip().removesuffix("%"))
    except (TypeError, ValueError):
        return math.nan


def game_event_checks(results: dict):
    expected_ids = {"heat-test", "haze-test", "family-test"}

    def large_step_emits_each_transition_once():
        log = results["largeStep"]["log"]
        require(len(log) == 6, f"expected six transitions, got {len(log)}")
        for identifier in expected_ids:
            matching = [entry for entry in log if event_id(entry) == identifier]
            require(len(matching) == 2, f"{identifier} transition count is {len(matching)}")
            phases = {event_phase(entry) for entry in matching}
            require(any(phase in {"start", "started", "begin", "active"} for phase in phases), f"{identifier} lacks start transition: {phases}")
            require(any(phase in {"end", "ended", "finish", "inactive"} for phase in phases), f"{identifier} lacks end transition: {phases}")
        require(not active_ids(results["largeStep"]["active"]), "an event remained active after crossing all boundaries")

    def heat_changes_runtime_boundary_without_mutating_bundle():
        base = results["baseOutdoor"]["temp"]
        active = results["heatActive"]["outdoor"]["temp"]
        ended = results["heatEnded"]["outdoor"]["temp"]
        require(active >= base + 7.9, f"heat delta did not reach outdoor temperature: {base} -> {active}")
        require(abs(ended - base) <= 1e-9, f"temperature did not restore after heat event: {ended}")
        require(results["weatherUnchanged"], "WEATHER_2025_BUNDLE was mutated by a runtime event")

    def haze_changes_pm25_only_while_active():
        base = results["hazeBase"]["pm25"]
        active = results["hazeActive"]["outdoor"]["pm25"]
        ended = results["hazeEnded"]["outdoor"]["pm25"]
        require(active >= base * 3.99, f"haze multiplier did not reach outdoor PM2.5: {base} -> {active}")
        require(abs(ended - base) <= 1e-9, f"PM2.5 did not restore after haze event: {ended}")

    def occupant_event_starts_and_restores():
        before = results["occupantsBefore"]
        active = results["familyActive"]["occupants"]
        ended = results["familyEnded"]["occupants"]
        require(before == 2, f"unexpected occupant baseline: {before}")
        require(active == 5, f"occupant event applied {active}, expected 5")
        require(ended == before, f"occupants did not restore: {ended} vs {before}")

    def exact_boundaries_are_idempotent_and_complete():
        snapshots = results["boundarySnapshots"]
        lengths = [item["logLength"] for item in snapshots]
        require(lengths == list(range(1, 7)), f"boundary transition sequence is {lengths}")
        log = results["boundaryFinal"]["log"]
        require(len(log) == 6, f"boundary replay emitted {len(log)} transitions")
        require(not active_ids(results["boundaryFinal"]["active"]), "boundary replay left an active event")

    def budget_hud_tracks_energy_and_peak_power():
        first, second = results["budgetFirst"], results["budgetSecond"]
        require(first["energy"] and second["energy"] and first["energy"] != second["energy"], "energy HUD did not change")
        require(first["peak"] and second["peak"] and first["peak"] != second["peak"], "peak HUD did not change")
        require(finite(first["peakW"]) and finite(second["peakW"]), "peak power is non-finite")
        require(abs(first["peakW"] - 650) <= 1e-9, f"first peak is {first['peakW']} W")
        require(abs(second["peakW"] - 1325) <= 1e-9, f"second peak is {second['peakW']} W")
        first_width, second_width = width_percent(first["bar"]), width_percent(second["bar"])
        require(finite(first_width) and finite(second_width), f"invalid budget bar widths: {first['bar']}, {second['bar']}")
        require(second_width > first_width, f"budget bar did not advance: {first_width}% -> {second_width}%")

    def cancel_restores_and_clears_event_state():
        cancelled = results["cancelled"]
        require(cancelled["state"] == "config", f"cancel state is {cancelled['state']}")
        require(cancelled["occupants"] == 2, f"cancel restored {cancelled['occupants']} occupants")
        require(cancelled["logLength"] == 0, "event log leaked after cancellation")
        require(cancelled["activeLength"] == 0, "active event leaked after cancellation")
        modifier = cancelled["modifier"]
        neutral = all(abs(float(value) - (1 if "multiplier" in key.lower() else 0)) <= 1e-9 for key, value in modifier.items())
        require(neutral, f"outdoor event modifier is not neutral: {modifier}")
        require(cancelled["peakW"] == 0, f"peak power leaked after cancellation: {cancelled['peakW']}")
        require(cancelled["baselineCleared"], "captured baseline was not released")

    return [
        ("a large step emits each event start/end exactly once", large_step_emits_each_transition_once),
        ("heat event changes runtime weather without mutating the source bundle", heat_changes_runtime_boundary_without_mutating_bundle),
        ("haze event multiplies PM2.5 only for its active interval", haze_changes_pm25_only_while_active),
        ("occupant event applies and restores the household count", occupant_event_starts_and_restores),
        ("exact event boundaries are idempotent, ordered and complete", exact_boundaries_are_idempotent_and_complete),
        ("budget HUD follows cumulative energy and peak electrical power", budget_hud_tracks_energy_and_peak_power),
        ("cancellation restores baseline and clears all transient event state", cancel_restores_and_clears_event_state),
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
                    "typeof advanceGameEvents === 'function' && "
                    "typeof resetGameEvents === 'function' && "
                    "typeof updateGameBudgetUI === 'function'",
                    timeout=30_000,
                )
                results = page.evaluate(EVENT_SCENARIOS)
                browser.close()

        return run_checks("game event and budget browser scenarios", game_event_checks(results))
    except Exception as exc:
        print(f"ERROR: game event browser setup failed: {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
