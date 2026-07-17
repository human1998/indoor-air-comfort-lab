#!/usr/bin/env python3
"""Static integration gates for Phase 5E action feedback and evidence-based achievements."""

import re

from validation_common import extract_function, read_text, require, run_checks


SOURCE = read_text()


def extract_first_function(names: tuple[str, ...]) -> tuple[str, str]:
    for name in names:
        try:
            return name, extract_function(SOURCE, name)
        except AssertionError:
            continue
    raise AssertionError(f"none of the expected functions exists: {', '.join(names)}")


def feedback_runtime_state_exists():
    require(re.search(r"\b(?:let|const|var)\s+gameActionFeedback\w*\b", SOURCE) is not None,
            "game action feedback runtime state is missing")
    require(re.search(r"\b(?:let|const|var)\s+gameNextFeedback\w*\b|\bnextFeedback(?:Boundary|Seconds)\b", SOURCE) is not None,
            "next action-feedback evaluation boundary state is missing")


def actions_capture_a_complete_before_snapshot():
    action = extract_function(SOURCE, "applyGameAction")
    require(re.search(r"gameActionLog\s*\.\s*push\s*\(", action) is not None,
            "applyGameAction does not append an action record")
    for metric, patterns in {
        "temperature": (r"\btemp(?:erature)?\b", r"indoorTemp"),
        "humidity": (r"\bhumid(?:ity)?\b", r"indoorHumidity"),
        "CO2": (r"\bco2\b", r"indoorCO2"),
        "PM2.5": (r"pm2(?:\.|_)?5", r"indoorPM2_5"),
        "cumulative energy": (r"energy", r"gameEnergyTotal"),
    }.items():
        require(any(re.search(pattern, action, re.I) for pattern in patterns),
                f"action record has no before snapshot for {metric}")
    require(re.search(r"pending|待评估|evaluationAt|feedbackAt|evaluateAt", action, re.I) is not None,
            "new actions are not marked pending with an evaluation target")


def evaluation_windows_define_15_and_60_minutes():
    _, feedback = extract_first_function((
        "getNextGameFeedbackBoundary",
        "getNextActionFeedbackBoundary",
        "advanceGameActionFeedback",
        "evaluateGameActionFeedback",
    ))
    require(re.search(r"\b15\s*\*\s*60\b|\b900\b", feedback) is not None,
            "short action-feedback window is not 15 simulated minutes")
    require(re.search(r"\b60\s*\*\s*60\b|\b3600\b", feedback) is not None,
            "long action-feedback window is not 60 simulated minutes")


def game_loop_splits_at_feedback_boundaries():
    start = extract_function(SOURCE, "startGame")
    require(re.search(r"feedback|evaluation", start, re.I) is not None,
            "startGame does not inspect action-feedback boundaries")
    remaining_match = re.search(r"(?:const|let)\s+remaining\s*=\s*Math\.min\s*\((.*?)\);", start, re.S)
    require(remaining_match is not None, "startGame has no remaining-step boundary calculation")
    require(re.search(r"feedback|evaluation", remaining_match.group(1), re.I) is not None,
            "15/60-minute feedback boundary is not included in remaining-step splitting")


def each_action_feedback_window_is_evaluated_once():
    _, feedback = extract_first_function((
        "advanceGameActionFeedback",
        "evaluateGameActionFeedback",
        "processGameActionFeedback",
    ))
    require(re.search(r"pending|evaluated|processed|feedbackStatus|evaluationStatus", feedback, re.I) is not None,
            "feedback evaluator has no pending/evaluated state guard")
    require(re.search(r"(?:pending\s*={2,3}|status\s*!={1,2}|!\s*\w+\.(?:evaluated|processed)|continue)", feedback, re.I) is not None,
            "feedback evaluator does not skip windows that were already evaluated")
    require(re.search(r"evaluated|processed|已评估|complete", feedback, re.I) is not None,
            "feedback evaluator does not mark a completed window")


def feedback_computes_all_required_deltas():
    _, feedback = extract_first_function((
        "advanceGameActionFeedback",
        "evaluateGameActionFeedback",
        "processGameActionFeedback",
    ))
    for metric, patterns in {
        "temperature": (r"\btemp(?:erature)?(?:Delta)?\b", r"indoorTemp"),
        "humidity": (r"\bhumid(?:ity)?(?:Delta)?\b", r"indoorHumidity"),
        "CO2": (r"\bco2(?:Delta)?\b", r"indoorCO2"),
        "PM2.5": (r"pm2(?:\.|_)?5(?:Delta)?", r"indoorPM2_5"),
        "cumulative energy": (r"energy(?:Delta)?", r"gameEnergyTotal"),
    }.items():
        require(any(re.search(pattern, feedback, re.I) for pattern in patterns),
                f"feedback evaluator does not compute {metric} change")
    require(re.search(r"(?:after|current|end)\w*\s*-\s*(?:before|start)|delta", feedback, re.I) is not None,
            "feedback evaluator does not derive before/after differences")


def running_ui_exposes_action_feedback_status():
    run_match = re.search(r'id=["\']gamePhaseRun(?:ning)?["\']', SOURCE)
    require(run_match is not None, "running game phase UI is missing")
    markup = SOURCE[run_match.start():]
    result_match = re.search(r'id=["\']gamePhaseResult["\']', markup)
    if result_match:
        markup = markup[:result_match.start()]
    require(re.search(r'id=["\'][^"\']*(?:Feedback|ActionFeedback)[^"\']*["\']', markup, re.I) is not None,
            "running HUD has no action-feedback status region")
    require(re.search(r"反馈|评估窗口|待评估", markup) is not None,
            "running HUD does not explain the action-feedback state")


def achievements_use_trajectory_or_action_evidence():
    finish = extract_function(SOURCE, "finishGame")
    require(re.search(r"if\s*\(\s*!\s*acOn\b", finish) is None,
            "an achievement still depends only on the final acOn instant")
    require("gameActionLog" in finish or re.search(r"trajectory|timeline|\btl\b", finish, re.I) is not None,
            "achievement evaluation does not use action or trajectory evidence")
    require(re.search(r"achievement.*(?:evidence|reason)|(?:evidence|reason).*achievement|行为证据|达成依据", finish, re.I | re.S) is not None,
            "achievements do not retain an explicit evidence/reason field")


def result_renders_behavior_evidence_and_feedback():
    finish = extract_function(SOURCE, "finishGame")
    require("gameResultActions" in finish,
            "result panel does not render the action timeline")
    require(re.search(r"feedback|delta|变化|评估", finish, re.I) is not None,
            "result action timeline does not render evaluated feedback")
    require("gameResultAchievements" in finish,
            "result panel does not render achievements")
    require(re.search(r"evidence|reason|依据|证据", finish, re.I) is not None,
            "result achievements do not render their behavior evidence")


def reset_and_cancel_clear_feedback_runtime():
    reset = extract_function(SOURCE, "resetGame")
    require(re.search(r"gameActionFeedback\w*\s*=\s*(?:\[\]|null|\{\})|resetGameActionFeedback\s*\(", reset) is not None,
            "resetGame does not clear action-feedback runtime state")
    require(re.search(r"gameNextFeedback\w*\s*=\s*(?:null|0|Infinity)|nextFeedback\w*\s*=\s*(?:null|0|Infinity)", reset) is not None,
            "resetGame does not clear the pending feedback boundary")

    cancel = extract_function(SOURCE, "cancelGame")
    require("resetGame(" in cancel or re.search(r"gameActionFeedback|resetGameActionFeedback", cancel) is not None,
            "cancelGame is not wired to feedback cleanup")


def main() -> int:
    return run_checks("Phase 5E game action feedback", [
        ("action-feedback runtime state exists", feedback_runtime_state_exists),
        ("actions capture complete before snapshots", actions_capture_a_complete_before_snapshot),
        ("feedback windows define 15 and 60 simulated minutes", evaluation_windows_define_15_and_60_minutes),
        ("game loop splits physical steps at feedback boundaries", game_loop_splits_at_feedback_boundaries),
        ("each action feedback window is evaluated once", each_action_feedback_window_is_evaluated_once),
        ("feedback computes temperature, humidity, CO2, PM2.5 and energy deltas", feedback_computes_all_required_deltas),
        ("running HUD exposes action-feedback status", running_ui_exposes_action_feedback_status),
        ("achievements use trajectory or action evidence", achievements_use_trajectory_or_action_evidence),
        ("results render behavior evidence and feedback", result_renders_behavior_evidence_and_feedback),
        ("reset and cancel clear feedback runtime", reset_and_cancel_clear_feedback_runtime),
    ])


if __name__ == "__main__":
    raise SystemExit(main())
