#!/usr/bin/env python3
"""Static integration gates for the simplified one-screen first-use guide."""

from validation_common import extract_function, read_text, require, run_checks


SOURCE = read_text()


def modal_has_accessible_dialog_semantics():
    require('id="onboardingDialog"' in SOURCE, "onboarding dialog is missing")
    require('role="dialog"' in SOURCE and 'aria-modal="true"' in SOURCE, "dialog semantics are incomplete")
    require('aria-labelledby="onboardingTitle"' in SOURCE, "dialog has no accessible title")
    require('aria-describedby="onboardingBody"' in SOURCE, "dialog has no accessible description")


def guide_is_one_screen_and_action_first():
    for fragment in ("看见房间里的空气如何变化", "① 选环境", "② 调设备", "③ 看变化"):
        require(fragment in SOURCE, f"quick explanation is missing: {fragment}")
    for identifier in ("onboardingSandboxBtn", "onboardingGameBtn", "onboardingSkipBtn"):
        require(f'id="{identifier}"' in SOURCE, f"onboarding action is missing: {identifier}")
    require("const ONBOARDING_STEPS" not in SOURCE, "legacy multi-step content is still active")
    require("onboardingProgressText" not in SOURCE, "legacy progress UI is still active")


def mode_choices_enter_the_requested_surface():
    chooser = extract_function(SOURCE, "chooseOnboardingMode")
    require("switchAppMode(targetMode)" in chooser, "mode choice does not switch the application")
    require("mode_game" in SOURCE or "'mode_' + targetMode" in chooser, "choice reason is not persisted")
    require("onboardingSandboxBtn" in SOURCE and "onboardingGameBtn" in SOURCE, "mode buttons are not wired")


def persistence_is_versioned_and_fault_tolerant():
    require("iaq_onboarding_seen_v2" in SOURCE, "versioned onboarding key is missing")
    require("version: 2" in SOURCE, "persisted onboarding payload has the wrong version")
    require("function hasSeenOnboarding()" in SOURCE, "seen-state reader is missing")
    require("function markOnboardingSeen(reason)" in SOURCE, "dismissal writer is missing")
    require(SOURCE.count("[onboarding storage]") >= 2, "storage failures are not handled on read and write")


def first_run_replay_and_keyboard_are_wired():
    require("window.requestAnimationFrame(initOnboarding)" in SOURCE, "first-run initialization is not wired")
    require('id="helpGuideBtn"' in SOURCE and "openOnboardingGuide(true)" in SOURCE, "permanent replay entry is missing")
    require("if (!hasSeenOnboarding()) openOnboardingGuide(false)" in SOURCE, "first-run visibility rule is missing")
    for fragment in ("handleOnboardingKeydown", "event.key === 'Escape'", "event.key !== 'Tab'", "onboardingReturnFocus", "setOnboardingBackgroundInert"):
        require(fragment in SOURCE, f"keyboard/focus behavior is missing: {fragment}")


def explanatory_boundary_is_explicit():
    for phrase in ("教学与方案比较模型", "不替代传感器实测", "医疗建议", "法规合规判断"):
        require(phrase in SOURCE, f"model/data boundary wording is missing: {phrase}")


def main() -> int:
    return run_checks("one-screen onboarding integration", [
        ("modal exposes accessible dialog semantics", modal_has_accessible_dialog_semantics),
        ("guide is one screen and action first", guide_is_one_screen_and_action_first),
        ("mode choices enter the requested surface", mode_choices_enter_the_requested_surface),
        ("persistence is versioned and fault tolerant", persistence_is_versioned_and_fault_tolerant),
        ("first-run replay and keyboard behavior are wired", first_run_replay_and_keyboard_are_wired),
        ("data and model boundaries are explicit", explanatory_boundary_is_explicit),
    ])


if __name__ == "__main__":
    raise SystemExit(main())
