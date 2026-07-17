#!/usr/bin/env python3
"""Static release-readiness gates for the delivered single-file application."""

import re
from collections import Counter
from html.parser import HTMLParser

from validation_common import ACTIVE_HTML, REPO_ROOT, SOURCE_HTML, read_text, require, run_checks


SOURCE = read_text()
README = read_text(REPO_ROOT / "README.md")
README_CN = read_text(REPO_ROOT / "README_CN.md")
RUNNER = read_text(REPO_ROOT / "scripts/validation/run_validation.py")
LOG_INDEX = read_text(REPO_ROOT / "dev-logs/README.md")


class ReleaseHTMLParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids: list[str] = []
        self.external_runtime_urls: list[str] = []
        self.visible_text: list[str] = []
        self._suppressed_depth = 0

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if values.get("id"):
            self.ids.append(values["id"])
        runtime_attr = {
            "script": "src",
            "link": "href",
            "img": "src",
            "iframe": "src",
            "source": "src",
        }.get(tag)
        if runtime_attr and re.match(r"https?://", values.get(runtime_attr, ""), re.I):
            self.external_runtime_urls.append(values[runtime_attr])
        if tag in ("script", "style", "template"):
            self._suppressed_depth += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style", "template") and self._suppressed_depth:
            self._suppressed_depth -= 1

    def handle_data(self, data):
        if not self._suppressed_depth:
            stripped = data.strip()
            if stripped:
                self.visible_text.append(stripped)


def parsed_html() -> ReleaseHTMLParser:
    parser = ReleaseHTMLParser()
    parser.feed(SOURCE)
    return parser


def delivered_html_files_are_byte_identical():
    require(ACTIVE_HTML.exists(), "index.html is missing")
    require(SOURCE_HTML.exists(), "web/latest/v2.0-alpha.html is missing")
    require(ACTIVE_HTML.read_bytes() == SOURCE_HTML.read_bytes(),
            "index.html and web/latest/v2.0-alpha.html are not byte-identical")


def application_has_no_external_runtime_dependency_and_has_fallbacks():
    parser = parsed_html()
    require(not parser.external_runtime_urls,
            "external runtime assets remain: " + ", ".join(parser.external_runtime_urls))

    clone = re.search(r"function\s+cloneGameState\s*\([^)]*\)\s*\{(.*?)\n\s*\}", SOURCE, re.S)
    require(clone is not None, "cloneGameState fallback boundary is missing")
    require("typeof structuredClone" in clone.group(1) and "JSON.parse" in clone.group(1),
            "structuredClone has no JSON-compatible fallback")
    require(re.search(r"function\s+hasSeenOnboarding[\s\S]*?try\s*\{[\s\S]*?localStorage[\s\S]*?catch", SOURCE) is not None,
            "localStorage availability is not guarded for first-use startup")


def viewport_and_mobile_touch_targets_are_release_safe():
    viewport = re.search(r'<meta\s+name=["\']viewport["\']\s+content=["\']([^"\']+)', SOURCE, re.I)
    require(viewport is not None, "responsive viewport metadata is missing")
    content = viewport.group(1).lower()
    require("width=device-width" in content and "initial-scale=1" in content,
            "viewport does not use device width and an initial scale of 1")
    require("user-scalable=no" not in content and "maximum-scale=1" not in content,
            "viewport disables user zoom")
    mobile_css = re.search(r"@media\s*\(\s*max-width\s*:\s*767px\s*\)([\s\S]*?)(?=\n\s*</style>)", SOURCE)
    require(mobile_css is not None, "mobile breakpoint CSS is missing")
    require(re.search(r"min-(?:height|width)\s*:\s*(?:44px|2\.75rem)", mobile_css.group(1)) is not None,
            "mobile controls do not establish a 44px minimum touch target")


def weather_source_and_non_observation_disclosure_is_visible():
    require('id="weatherSourceDetail"' in SOURCE,
            "weather source disclosure region is missing")
    require("ERA5" in SOURCE and "CAMS" in SOURCE,
            "weather disclosure does not name ERA5 and CAMS")
    require(re.search(r"非(?:监测站)?实测|不代表.*实测|再分析", SOURCE) is not None,
            "weather disclosure does not distinguish model archives from observations")
    require(re.search(r"2025.*月度|月度.*2025", SOURCE) is not None,
            "weather disclosure does not state the 2025 monthly granularity")


def educational_model_disclaimer_is_present():
    require('id="onboardingModal"' in SOURCE,
            "the user-facing guide containing the model disclaimer is missing")
    require(re.search(r"教学|方案比较", SOURCE) is not None,
            "educational/model-comparison purpose is not disclosed")
    for boundary, pattern in {
        "sensor measurements": r"不替代.*(?:传感器|实测)",
        "medical advice": r"不替代.*医疗",
        "regulatory compliance": r"不替代.*(?:法规|合规)",
    }.items():
        require(re.search(pattern, SOURCE) is not None,
                f"model disclaimer omits {boundary}")


def public_version_is_consistent():
    english_badge = re.search(r"badge/version-(v[^-\s]+(?:--alpha)?)-", README, re.I)
    chinese_badge = re.search(r"badge/版本-(v[^-\s]+(?:--alpha)?)-", README_CN, re.I)
    require(english_badge is not None and chinese_badge is not None,
            "README version badges are missing")
    english_version = english_badge.group(1).replace("--", "-")
    chinese_version = chinese_badge.group(1).replace("--", "-")
    require(english_version == chinese_version,
            "English and Chinese README versions differ")

    title = re.search(r"<title>(.*?)</title>", SOURCE, re.S | re.I)
    heading = re.search(r"<h1[^>]*>(.*?)</h1>", SOURCE, re.S | re.I)
    require(title is not None and english_version in re.sub(r"<[^>]+>", "", title.group(1)),
            f"document title does not show {english_version}")
    require(heading is not None and english_version in re.sub(r"<[^>]+>", "", heading.group(1)),
            f"primary product heading does not show {english_version}")


def release_validation_command_and_logs_are_indexed():
    command = "python3 scripts/validation/run_validation.py --profile release"
    require(command in README and command in README_CN,
            "release validation command is not documented in both READMEs")
    for phase_marker in ("phase0", "phase1", "phase2", "phase3", "phase4", "phase5"):
        require(phase_marker in LOG_INDEX.lower(),
                f"development log index has no {phase_marker} delivery entry")
    require(re.search(r"`[^`]*phase6[^`]*\.md`", LOG_INDEX, re.I) is not None,
            "Phase 6 release-readiness log is not indexed")


def release_artifact_has_no_debug_residue():
    residue_patterns = {
        "debugger statement": r"\bdebugger\s*;",
        "console.log": r"console\.log\s*\(",
        "TODO/FIXME/HACK marker": r"\b(?:TODO|FIXME|HACK)\b",
        "localhost URL": r"https?://(?:localhost|127\.0\.0\.1)(?::\d+)?",
    }
    for label, pattern in residue_patterns.items():
        require(re.search(pattern, SOURCE, re.I) is None,
                f"release artifact contains {label}")


def core_dom_ids_are_unique():
    ids = parsed_html().ids
    counts = Counter(ids)
    duplicates = sorted(identifier for identifier, count in counts.items() if count > 1)
    require(not duplicates, "duplicate DOM ids: " + ", ".join(duplicates))
    for identifier in (
        "mainSidebar",
        "mainCanvasArea",
        "simCanvas",
        "citySelect",
        "gamePhaseConfig",
        "gamePhaseRun",
        "gamePhaseResult",
        "onboardingModal",
    ):
        require(counts[identifier] == 1, f"core DOM id must occur exactly once: {identifier}")


def_phase_validators = (
    "validate_baseline.py",
    "validate_pmv_v28.py",
    "validate_representative_cities.py",
    "validate_weather_ui.py",
    "validate_physics.py",
    "validate_physics_dynamic.py",
    "validate_scoring.py",
    "validate_onboarding.py",
    "validate_onboarding_browser.py",
    "validate_gameplay.py",
    "validate_gameplay_browser.py",
    "validate_game_actions.py",
    "validate_game_actions_browser.py",
    "validate_game_events.py",
    "validate_game_events_browser.py",
    "validate_game_feedback.py",
    "validate_game_feedback_browser.py",
    "validate_game_timeline.py",
    "validate_game_timeline_browser.py",
)


def phase_zero_through_five_are_wired_into_the_runner():
    for profile in ("phase0", "phase1-ui", "phase4-ui", "phase5-game", "target", "browser", "release"):
        require(profile in RUNNER, f"unified validation runner has no {profile} profile")
    for validator in def_phase_validators:
        require(validator in RUNNER, f"unified validation runner does not invoke {validator}")
    require("validate_release_readiness.py" in RUNNER,
            "release profile does not invoke its release-readiness gate")


def main() -> int:
    return run_checks("Phase 6 release readiness", [
        ("delivered HTML files are byte-identical", delivered_html_files_are_byte_identical),
        ("application is self-contained and critical APIs have fallbacks", application_has_no_external_runtime_dependency_and_has_fallbacks),
        ("viewport and mobile touch targets are release-safe", viewport_and_mobile_touch_targets_are_release_safe),
        ("weather source and non-observation status are disclosed", weather_source_and_non_observation_disclosure_is_visible),
        ("educational model disclaimer covers usage boundaries", educational_model_disclaimer_is_present),
        ("public version is consistent", public_version_is_consistent),
        ("release command and development logs are indexed", release_validation_command_and_logs_are_indexed),
        ("release artifact has no debug residue", release_artifact_has_no_debug_residue),
        ("core DOM ids are unique", core_dom_ids_are_unique),
        ("Phase 0 through Phase 5 validators are wired into the runner", phase_zero_through_five_are_wired_into_the_runner),
    ])


if __name__ == "__main__":
    raise SystemExit(main())
