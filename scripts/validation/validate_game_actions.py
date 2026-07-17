#!/usr/bin/env python3
"""Static integration gates for Phase 5C in-run game decisions and actions."""

import re

from validation_common import extract_function, read_text, require, run_checks


SOURCE = read_text()


def runtime_state_and_modes_exist():
    for state_name in ("gameRunMode", "gameActionLog", "gameAwaitingDecision"):
        require(re.search(rf"\b{state_name}\b", SOURCE) is not None,
                f"game runtime state is missing: {state_name}")
    require(re.search(r"['\"]interactive['\"]", SOURCE) is not None,
            "interactive game run mode is missing")
    require(re.search(r"['\"]fast['\"]", SOURCE) is not None,
            "fast game run mode is missing")


def interactive_mode_has_three_decision_checkpoints():
    start = extract_function(SOURCE, "startGame")
    runtime_source = start
    for helper_name in ("getNextGameDecisionCheckpoint", "pauseGameForDecision"):
        try:
            runtime_source += "\n" + extract_function(SOURCE, helper_name)
        except AssertionError:
            pass

    checkpoint_patterns = (
        (r"\b0?\.25\b|\b25\s*\/\s*100\b|\b25\s*%", "25%"),
        (r"\b0?\.5(?:0)?\b|\b50\s*\/\s*100\b|\b50\s*%", "50%"),
        (r"\b0?\.75\b|\b75\s*\/\s*100\b|\b75\s*%", "75%"),
    )
    for pattern, label in checkpoint_patterns:
        require(re.search(pattern, runtime_source) is not None,
                f"interactive checkpoint is missing: {label}")
    require("gameAwaitingDecision" in runtime_source,
            "interactive checkpoints do not pause through gameAwaitingDecision")


def game_actions_cover_the_required_controls():
    action = extract_function(SOURCE, "applyGameAction")
    for topic, fragments in {
        "air-conditioner toggle": ("ac", "toggle"),
        "air-conditioner temperature": ("ac", "temp"),
        "windows": ("window",),
        "fresh-air system": ("fresh",),
        "purifier": ("purifier",),
    }.items():
        require(all(fragment in action.lower() for fragment in fragments),
                f"applyGameAction does not cover {topic}")
    require("gameActionLog" in action and re.search(r"gameActionLog\s*\.\s*push\s*\(", action),
            "successful game actions are not appended to gameActionLog")


def action_handler_updates_runtime_and_ui():
    action = extract_function(SOURCE, "applyGameAction")
    require(re.search(r"render|update", action, re.I) is not None,
            "applyGameAction does not refresh game/runtime UI")
    require(re.search(r"stepEnvironment|updateDeviceEffects|apply", action, re.I) is not None,
            "applyGameAction does not affect the running environment or device state")


def decision_continue_helper_resumes_the_run():
    continuation = extract_function(SOURCE, "continueGameAfterDecision")
    require(re.search(r"gameAwaitingDecision\s*=\s*false", continuation) is not None,
            "continueGameAfterDecision does not clear the pause state")
    require(re.search(r"requestAnimationFrame|runBatch|resume|startGame", continuation, re.I) is not None,
            "continueGameAfterDecision does not resume simulation work")


def start_and_reset_clear_action_runtime():
    lifecycle = "\n".join(
        extract_function(SOURCE, name)
        for name in ("startGame", "resetGame")
    )
    require(len(re.findall(r"gameActionLog\s*=\s*\[\]|gameActionLog\s*\.\s*length\s*=\s*0", lifecycle)) >= 2,
            "startGame and resetGame must both clear gameActionLog")
    require(len(re.findall(r"gameAwaitingDecision\s*=\s*false", lifecycle)) >= 2,
            "startGame and resetGame must both clear the decision pause")


def fast_mode_remains_uninterrupted():
    start = extract_function(SOURCE, "startGame")
    require("gameRunMode" in start, "startGame does not select or inspect gameRunMode")
    require(re.search(r"gameRunMode\s*={2,3}\s*['\"]interactive['\"]|['\"]interactive['\"]\s*={2,3}\s*gameRunMode", start) is not None,
            "decision checkpoints are not explicitly limited to interactive mode")
    require(re.search(r"gameRunMode\s*=\s*['\"](?:interactive|fast)['\"]|\b(?:runMode|mode)\b", start) is not None,
            "startGame does not establish a run mode")


def running_ui_exposes_actions_continue_and_status():
    running_match = re.search(r'id="gamePhaseRun(?:ning)?"', SOURCE)
    require(running_match is not None, "running game phase UI is missing")
    running_marker = running_match.start()
    running_markup = SOURCE[running_marker:]
    result_marker = running_markup.find('id="gamePhaseResult"')
    if result_marker >= 0:
        running_markup = running_markup[:result_marker]

    require("applyGameAction(" in running_markup,
            "running game UI has no actionable controls")
    require("continueGameAfterDecision()" in running_markup,
            "running game UI has no continue decision control")
    require(re.search(r"id=['\"][^'\"]*(?:Status|Decision|ActionLog|RunMode)[^'\"]*['\"]", running_markup, re.I) is not None,
            "running game UI exposes no decision/action status region")


def main() -> int:
    return run_checks("Phase 5C in-run game actions", [
        ("runtime state and interactive/fast modes exist", runtime_state_and_modes_exist),
        ("interactive mode has 25/50/75 percent checkpoints", interactive_mode_has_three_decision_checkpoints),
        ("game actions cover AC, windows, fresh air and purifier", game_actions_cover_the_required_controls),
        ("action handler updates runtime state and UI", action_handler_updates_runtime_and_ui),
        ("continue helper clears pause and resumes the run", decision_continue_helper_resumes_the_run),
        ("start and reset clear action runtime", start_and_reset_clear_action_runtime),
        ("fast mode remains outside interactive checkpoints", fast_mode_remains_uninterrupted),
        ("running UI exposes actions, continue and status", running_ui_exposes_actions_continue_and_status),
    ])


if __name__ == "__main__":
    raise SystemExit(main())
