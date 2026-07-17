#!/usr/bin/env python3
"""Exercise the simplified onboarding workflow in real Chrome."""

from __future__ import annotations

import argparse

from validate_physics_browser import chrome_process, find_chrome, serve_workspace
from validation_common import require, run_checks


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

    results = {}
    try:
        executable = find_chrome(args.chrome)
        with serve_workspace() as app_url, chrome_process(executable, args.headed) as endpoint:
            with sync_playwright() as playwright:
                browser = playwright.chromium.connect_over_cdp(endpoint)
                context = browser.contexts[0]
                page = context.pages[0] if context.pages else context.new_page()
                page.set_default_timeout(8_000)
                page.set_viewport_size({"width": 1440, "height": 900})
                page.goto(app_url, wait_until="domcontentloaded", timeout=30_000)
                page.wait_for_function("typeof initOnboarding === 'function'", timeout=30_000)
                page.evaluate("localStorage.removeItem('iaq_onboarding_seen_v2')")
                page.reload(wait_until="domcontentloaded")
                page.locator("#onboardingModal:not(.hidden)").wait_for(timeout=10_000)

                results["initial_focus"] = page.evaluate("document.activeElement && document.activeElement.id")
                results["legacy_progress_absent"] = page.locator("#onboardingProgressText").count() == 0
                page.locator("#onboardingSandboxBtn").click()
                results["sandbox_hidden"] = page.locator("#onboardingModal").evaluate("el => el.classList.contains('hidden')")
                results["sandbox_mode"] = page.evaluate("appMode")
                results["stored_reason"] = page.evaluate("JSON.parse(localStorage.getItem('iaq_onboarding_seen_v2')).dismissedBy")

                page.reload(wait_until="domcontentloaded")
                page.wait_for_function("typeof openOnboardingGuide === 'function'")
                page.wait_for_timeout(250)
                results["reload_hidden"] = page.locator("#onboardingModal").evaluate("el => el.classList.contains('hidden')")
                page.locator("#helpGuideBtn").click()
                page.locator("#onboardingGameBtn").click()
                results["game_mode"] = page.evaluate("appMode")
                results["game_hidden"] = page.locator("#onboardingModal").evaluate("el => el.classList.contains('hidden')")

                page.locator("#helpGuideBtn").click()
                page.keyboard.press("Escape")
                results["escape_hidden"] = page.locator("#onboardingModal").evaluate("el => el.classList.contains('hidden')")
                results["focus_restored"] = page.evaluate("document.activeElement && document.activeElement.id")

                page.set_viewport_size({"width": 390, "height": 844})
                page.evaluate("openOnboardingGuide(true)")
                results["mobile_geometry"] = page.locator("#onboardingDialog").evaluate("""el => {
                    const r = el.getBoundingClientRect();
                    const buttons = [...el.querySelectorAll('button')].map(b => b.getBoundingClientRect().height);
                    return { left: r.left, right: r.right, top: r.top, bottom: r.bottom,
                             viewportWidth: innerWidth, viewportHeight: innerHeight,
                             minButtonHeight: Math.min(...buttons), scrollWidth: el.scrollWidth, clientWidth: el.clientWidth };
                }""")
                page.evaluate("() => { Storage.prototype.setItem = () => { throw new Error('blocked storage'); }; }")
                page.keyboard.press("Escape")
                results["storage_error_still_closes"] = page.locator("#onboardingModal").evaluate("el => el.classList.contains('hidden')")
                browser.close()

        def checks():
            geometry = results["mobile_geometry"]
            return [
                ("fresh visit shows one-screen choices and focuses sandbox", lambda: (
                    require(results["initial_focus"] == "onboardingSandboxBtn", "initial focus did not move to the primary choice"),
                    require(results["legacy_progress_absent"], "legacy multi-step progress remains"))),
                ("sandbox choice closes, switches mode and persists", lambda: (
                    require(results["sandbox_hidden"], "sandbox choice did not close dialog"),
                    require(results["sandbox_mode"] == "sandbox", "sandbox choice did not enter sandbox mode"),
                    require(results["stored_reason"] == "mode_sandbox", "sandbox reason was not persisted"),
                    require(results["reload_hidden"], "seen guide reopened automatically"))),
                ("game choice enters the game configuration", lambda: (
                    require(results["game_hidden"], "game choice did not close dialog"),
                    require(results["game_mode"] == "game", "game choice did not enter game mode"))),
                ("Escape restores focus to permanent help", lambda: (
                    require(results["escape_hidden"], "Escape did not close guide"),
                    require(results["focus_restored"] == "helpGuideBtn", "focus did not return to help entry"))),
                ("390x844 layout stays within viewport with touch-size controls", lambda: (
                    require(geometry["left"] >= 0 and geometry["right"] <= geometry["viewportWidth"], "dialog overflows horizontally"),
                    require(geometry["top"] >= 0 and geometry["bottom"] <= geometry["viewportHeight"], "dialog overflows vertically"),
                    require(geometry["scrollWidth"] <= geometry["clientWidth"], "dialog has horizontal scrolling"),
                    require(geometry["minButtonHeight"] >= 44, f"smallest button is {geometry['minButtonHeight']:.1f}px"))),
                ("blocked localStorage does not prevent closing", lambda: require(results["storage_error_still_closes"], "storage exception blocked close")),
            ]

        return run_checks("one-screen onboarding browser workflow", checks())
    except Exception as exc:
        print(f"ERROR: onboarding browser setup failed: {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
