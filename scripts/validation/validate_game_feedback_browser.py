#!/usr/bin/env python3
"""Validate Phase 5E delayed action feedback and evidence-based achievements.

These real-Chrome checks exercise the application-owned feedback scheduler,
achievement evaluator and result renderer.  Feedback is explicitly treated as
an observed association after an action, not a claim of strict causality.
"""

from __future__ import annotations

import argparse
import math

from validate_physics_browser import chrome_process, find_chrome, serve_workspace
from validation_common import require, run_checks


FEEDBACK_SCENARIOS = r"""
() => {
    const clone = value => JSON.parse(JSON.stringify(value));
    const scenario = GAME_SCENARIOS.find(item => item.id === 'wuhan_summer');
    const before = {
        tempC: 29, humidityPct: 70, co2Ppm: 1200, pm25UgM3: 48,
        acOn: false, acTargetTemp: 26, openWindows: 0,
        windowAngles: [0], freshAirM3h: 80, purifierCadrM3h: 120
    };
    const makeAction = (id = 'feedback-action', simSeconds = 3600) => ({
        id, action: 'ac_toggle', label: '开启空调', simSeconds,
        simHour: simSeconds / 3600, before: clone(before),
        after: { ...clone(before), acOn: true }, baselineEnergyKWh: 1.25
    });
    const prepare = () => {
        resetSimulation();
        simPaused = true;
        gameDuration = '24h';
        gameTargetDurationSeconds = 86400;
        gameState = 'run';
        gameElapsedSeconds = 3600;
        gameActionLog = [makeAction()];
        gameActionFeedbackLog = [];
        gameAchievementEvidence = [];
        gameAchievements = [];
        indoorTemp = before.tempC;
        indoorHumidity = before.humidityPct;
        indoorCO2 = before.co2Ppm;
        indoorPM2_5 = before.pm25UgM3;
        environmentEnergyKWh = 1.25;
        gameEnergyTotal = 1.25;
    };

    // Evaluate the two observation windows independently so their deltas can
    // be checked against the state visible at each exact boundary.
    prepare();
    indoorTemp = 28.2;
    indoorHumidity = 66;
    indoorCO2 = 1080;
    indoorPM2_5 = 42;
    environmentEnergyKWh = 1.45;
    gameEnergyTotal = 1.45;
    evaluateGameActionFeedback(3600, 4500);
    const after15 = clone(gameActionFeedbackLog);
    indoorTemp = 26.5;
    indoorHumidity = 59;
    indoorCO2 = 820;
    indoorPM2_5 = 30;
    environmentEnergyKWh = 2.05;
    gameEnergyTotal = 2.05;
    evaluateGameActionFeedback(4500, 7200);
    evaluateGameActionFeedback(4500, 7200);
    const after60 = clone(gameActionFeedbackLog);

    // One coarse step crossing both windows must emit both once.  Replaying the
    // same interval verifies idempotence independently of solver step size.
    prepare();
    gameActionLog = [makeAction('coarse-action', 10000)];
    indoorTemp = 26;
    indoorHumidity = 58;
    indoorCO2 = 760;
    indoorPM2_5 = 24;
    environmentEnergyKWh = 2.25;
    gameEnergyTotal = 2.25;
    const nextFromAction = getNextGameFeedbackBoundarySeconds(10000, 86400);
    const nextAfter15 = getNextGameFeedbackBoundarySeconds(10900, 86400);
    evaluateGameActionFeedback(10000, 14000);
    evaluateGameActionFeedback(10000, 14000);
    const coarse = clone(gameActionFeedbackLog);

    // Achievement inputs deliberately contain traceable actions, clean samples
    // and budget evidence.  Every awarded badge must retain its explanation.
    prepare();
    gameActionLog = [
        { ...makeAction('open-window', 900), action: 'windows_open', label: '室外开口全开' },
        { ...makeAction('close-window', 3600), action: 'windows_close', label: '室外开口全关' },
        { ...makeAction('purify', 7200), action: 'purifier_high', label: '净化切至强档' }
    ];
    gameActionFeedbackLog = clone(after60);
    const timeline = [
        { durationSeconds: 3600, temp: 25.0, humid: 50, co2: 560, pm25: 9, tvoc: 120, pmv: 0.1, totalPower: 300 },
        { durationSeconds: 3600, temp: 25.2, humid: 51, co2: 590, pm25: 10, tvoc: 130, pmv: 0.2, totalPower: 350 }
    ];
    const scored = scoreGameTrajectory({
        samples: timeline, energyKWh: 0.30, monthIndex: 6,
        roomAreaM2: roomArea, energyBudgetOverride: scenario.energyBudgetKWhM2Day
    });
    const awarded = evaluateGameAchievements(scored, scenario, timeline);
    gameAchievementEvidence = clone(awarded);
    gameAchievements = gameAchievementEvidence.map(item => item.label);
    const achievements = {
        returned: clone(awarded), badges: clone(gameAchievements),
        evidence: clone(gameAchievementEvidence)
    };

    // Exercise the production result renderer.  It should show delayed feedback
    // and disclose that the changes are observational rather than strict proof.
    gameScenarioId = scenario.id;
    currentMonthIdx = scenario.month;
    gameTimeline = clone(timeline);
    gameEnergyTotal = 0.30;
    gamePeakPowerW = 350;
    gameEventLog = [];
    gameActionFeedbackLog = clone(after60);
    finishGame();
    const feedbackElement = document.getElementById('gameResultFeedback');
    const rendered = {
        state: gameState,
        feedback: feedbackElement?.parentElement?.innerText || feedbackElement?.innerText || '',
        achievements: document.getElementById('gameResultAchievements')?.innerText || ''
    };

    // The standard reset/cancel lifecycle must release pending and completed
    // feedback as well as achievement evidence.
    resetSimulation();
    numOccupants = 2;
    captureGameBaseline();
    gameState = 'run';
    gameActionLog = [makeAction('cancel-action', 1000)];
    gameActionFeedbackLog = clone(after60);
    gameAchievementEvidence = clone(achievements.evidence);
    gameAchievements = clone(achievements.badges);
    gameCancelFlag = true;
    resetGame();
    const cancelled = {
        state: gameState,
        actionCount: gameActionLog.length,
        feedbackCount: gameActionFeedbackLog.length,
        achievementCount: gameAchievements.length,
        evidenceCount: Array.isArray(gameAchievementEvidence)
            ? gameAchievementEvidence.length
            : Object.keys(gameAchievementEvidence || {}).length,
        baselineCleared: gameBaselineState === null
    };

    return {
        after15, after60, nextFromAction, nextAfter15, coarse,
        achievements, rendered, cancelled
    };
}
"""


def finite(value: object) -> bool:
    return isinstance(value, (int, float)) and math.isfinite(value)


def feedback_for(entries: list[dict], minutes: int) -> dict:
    matches = [entry for entry in entries if entry.get("windowMinutes") == minutes]
    require(len(matches) == 1, f"expected one {minutes}-minute feedback entry, got {len(matches)}")
    return matches[0]


def evidence_entries(value: object) -> list[dict]:
    if isinstance(value, list):
        return [entry for entry in value if isinstance(entry, dict)]
    if isinstance(value, dict):
        return [entry if isinstance(entry, dict) else {"id": key, "evidence": entry} for key, entry in value.items()]
    return []


def game_feedback_checks(results: dict):
    def feedback_appears_at_15_and_60_minutes_once():
        after15, after60 = results["after15"], results["after60"]
        first = feedback_for(after15, 15)
        require(first.get("targetSimSeconds") == 4500, f"15-minute target is {first.get('targetSimSeconds')}")
        require(len(after60) == 2, f"expected two feedback windows, got {len(after60)}")
        second = feedback_for(after60, 60)
        require(second.get("targetSimSeconds") == 7200, f"60-minute target is {second.get('targetSimSeconds')}")
        require({entry.get("actionId") for entry in after60} == {"feedback-action"}, "feedback is not linked to its action id")

    def feedback_contains_finite_observed_deltas():
        first = feedback_for(results["after15"], 15)
        second = feedback_for(results["after60"], 60)
        expected_keys = {"tempC", "humidityPct", "co2Ppm", "pm25UgM3", "energyKWh"}
        for entry in (first, second):
            deltas = entry.get("deltas")
            require(isinstance(deltas, dict), "feedback lacks a deltas object")
            require(expected_keys <= set(deltas), f"feedback delta keys are {set(deltas)}")
            require(all(finite(deltas[key]) for key in expected_keys), f"non-finite deltas: {deltas}")
            require(entry.get("status") not in {"unavailable", "pending"}, f"completed feedback status is {entry.get('status')}")
        require(abs(first["deltas"]["tempC"] + 0.8) <= 1e-9, f"15-minute temperature delta is {first['deltas']['tempC']}")
        require(abs(first["deltas"]["co2Ppm"] + 120) <= 1e-9, f"15-minute CO2 delta is {first['deltas']['co2Ppm']}")
        require(abs(first["deltas"]["energyKWh"] - 0.20) <= 1e-9, f"15-minute energy delta is {first['deltas']['energyKWh']}")

    def coarse_step_catches_both_boundaries_idempotently():
        coarse = results["coarse"]
        require(len(coarse) == 2, f"coarse interval emitted {len(coarse)} entries")
        require({entry.get("windowMinutes") for entry in coarse} == {15, 60}, "coarse interval missed a feedback window")
        require({entry.get("targetSimSeconds") for entry in coarse} == {10900, 13600}, "coarse interval used wrong target boundaries")
        require(results["nextFromAction"] == 10900, f"next boundary from action is {results['nextFromAction']}")
        require(results["nextAfter15"] == 13600, f"next boundary after 15 minutes is {results['nextAfter15']}")

    def every_awarded_achievement_has_process_evidence():
        badges = results["achievements"]["badges"]
        returned = results["achievements"]["returned"]
        if isinstance(returned, list):
            require(badges == returned or len(badges) == len(returned), "achievement return value and global badges diverge")
        require(badges, "evaluator awarded no achievement for the qualified trace")
        evidence = evidence_entries(results["achievements"]["evidence"])
        require(len(evidence) >= len(badges), f"{len(badges)} badges have only {len(evidence)} evidence records")
        for item in evidence:
            require(any(key in item for key in ("criteria", "reason", "evidence", "summary", "observed")), f"evidence record lacks explanation: {item}")

    def result_panel_displays_feedback_and_causality_disclaimer():
        rendered = results["rendered"]
        require(rendered["state"] == "result", f"finishGame ended in {rendered['state']}")
        text = rendered["feedback"]
        require(text, "result feedback panel is empty")
        require("15" in text and "60" in text, f"result omits feedback windows: {text}")
        require("相关" in text and "不代表严格" in text and "因果" in text, f"result lacks causality disclaimer: {text}")
        require(rendered["achievements"], "result achievement panel is empty")

    def cancellation_clears_feedback_and_evidence():
        cancelled = results["cancelled"]
        require(cancelled["state"] == "config", f"cancel state is {cancelled['state']}")
        require(cancelled["actionCount"] == 0, "action log leaked after cancellation")
        require(cancelled["feedbackCount"] == 0, "feedback log leaked after cancellation")
        require(cancelled["achievementCount"] == 0, "achievement badges leaked after cancellation")
        require(cancelled["evidenceCount"] == 0, "achievement evidence leaked after cancellation")
        require(cancelled["baselineCleared"], "captured baseline was not released")

    return [
        ("15- and 60-minute feedback is emitted once per action", feedback_appears_at_15_and_60_minutes_once),
        ("feedback records finite environmental and energy deltas", feedback_contains_finite_observed_deltas),
        ("a coarse step catches both feedback boundaries idempotently", coarse_step_catches_both_boundaries_idempotently),
        ("every awarded achievement carries process evidence", every_awarded_achievement_has_process_evidence),
        ("result panel renders feedback with a causality disclaimer", result_panel_displays_feedback_and_causality_disclaimer),
        ("cancellation clears feedback, badges and evidence", cancellation_clears_feedback_and_evidence),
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
                    "typeof evaluateGameActionFeedback === 'function' && "
                    "typeof getNextGameFeedbackBoundarySeconds === 'function' && "
                    "typeof evaluateGameAchievements === 'function' && "
                    "document.getElementById('gameResultFeedback')",
                    timeout=30_000,
                )
                results = page.evaluate(FEEDBACK_SCENARIOS)
                browser.close()

        return run_checks("game feedback and achievement browser scenarios", game_feedback_checks(results))
    except Exception as exc:
        print(f"ERROR: game feedback browser setup failed: {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
