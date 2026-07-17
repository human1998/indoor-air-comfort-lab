#!/usr/bin/env python3
"""Exercise timeline-mode completion and playback controls in real Chrome."""

from __future__ import annotations

import argparse

from validate_physics_browser import chrome_process, find_chrome, serve_workspace
from validation_common import require, run_checks


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chrome", help="path to Chrome/Chromium executable")
    parser.add_argument("--headed", action="store_true", help="show the browser window")
    args = parser.parse_args()
    results = {}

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
                page.set_default_timeout(12_000)
                page.set_viewport_size({"width": 1440, "height": 900})
                page.goto(app_url, wait_until="domcontentloaded", timeout=30_000)
                page.wait_for_function("typeof openGameTimelinePlayback === 'function'", timeout=30_000)
                page.evaluate("""() => {
                    document.getElementById('onboardingModal').classList.add('hidden');
                    setOnboardingBackgroundInert(false);
                    switchAppMode('game');
                    setGameRunMode('timeline');
                    selectGameScenario('family_gathering');
                    gameDuration = '24h';
                    startGame();
                }""")
                page.wait_for_function("gameState === 'result' && gamePlayback.active === true", timeout=30_000)

                results["mode"] = page.evaluate("gameRoundMeta.runMode")
                results["sample_count"] = page.evaluate("gameTimeline.length")
                results["initial_seconds"] = page.evaluate("gameTimeline[0].simSeconds")
                results["final_seconds"] = page.evaluate("gameTimeline[gameTimeline.length - 1].simSeconds")
                results["overlay_visible"] = page.locator("#gameTimelineOverlay").evaluate("el => !el.classList.contains('hidden')")
                results["initial_focus"] = page.evaluate("document.activeElement && document.activeElement.id")

                page.evaluate("pauseGameTimelinePlayback(); setGameTimelineCursor(Math.floor((gameTimeline.length - 1) / 2), 'user')")
                results["middle"] = page.evaluate("""() => ({
                    index: gamePlayback.index,
                    range: Number(document.getElementById('gameTimelineRange').value),
                    time: document.getElementById('gameTimelineTime').textContent,
                    temp: document.getElementById('timelineTemp').textContent,
                    energy: document.getElementById('timelineEnergy').textContent
                })""")
                page.locator("#gameTimelineSpeed").select_option("2")
                page.locator("#gameTimelinePlayBtn").click()
                page.wait_for_timeout(250)
                results["advanced_index"] = page.evaluate("gamePlayback.index")
                results["speed"] = page.evaluate("gamePlayback.speed")
                page.evaluate("pauseGameTimelinePlayback()")

                page.set_viewport_size({"width": 390, "height": 844})
                results["mobile"] = page.locator(".timeline-shell").evaluate("""el => {
                    const r = el.getBoundingClientRect();
                    const controls = [...el.querySelectorAll('button, input, select')].map(item => item.getBoundingClientRect().height);
                    return { left: r.left, right: r.right, top: r.top, bottom: r.bottom,
                             viewportWidth: innerWidth, viewportHeight: innerHeight,
                             scrollWidth: el.scrollWidth, clientWidth: el.clientWidth,
                             minControlHeight: Math.min(...controls) };
                }""")
                page.keyboard.press("Escape")
                results["closed"] = page.locator("#gameTimelineOverlay").evaluate("el => el.classList.contains('hidden')")
                results["main_not_inert"] = page.evaluate("!document.getElementById('mainCanvasArea').inert")
                browser.close()

        def checks():
            middle = results["middle"]
            mobile = results["mobile"]
            return [
                ("timeline mode completes and opens playback", lambda: (
                    require(results["mode"] == "timeline", "round metadata lost timeline mode"),
                    require(results["overlay_visible"], "timeline overlay did not open"),
                    require(results["initial_focus"] == "gameTimelinePlayBtn", "focus did not enter playback"))),
                ("timeline spans the full challenge", lambda: (
                    require(results["sample_count"] > 10, "too few timeline samples"),
                    require(results["initial_seconds"] == 0, "timeline has no initial sample"),
                    require(results["final_seconds"] >= 86_400, "timeline does not reach 24 hours"))),
                ("scrubbing updates cursor and real-unit cards", lambda: (
                    require(middle["index"] == middle["range"] and middle["index"] > 0, "range and cursor diverged"),
                    require("%" in middle["time"] and "°C" in middle["temp"] and "kWh" in middle["energy"], "frame labels are incomplete"))),
                ("speed control drives playback forward", lambda: (
                    require(results["speed"] == 2, "2x speed was not applied"),
                    require(results["advanced_index"] > middle["index"], "playback did not advance"))),
                ("390x844 timeline is full-screen and touch-safe", lambda: (
                    require(mobile["left"] >= 0 and mobile["right"] <= mobile["viewportWidth"], "timeline overflows horizontally"),
                    require(mobile["top"] >= 0 and mobile["bottom"] <= mobile["viewportHeight"] + 1, "timeline shell exceeds viewport"),
                    require(mobile["scrollWidth"] <= mobile["clientWidth"], "timeline has horizontal scrolling"),
                    require(mobile["minControlHeight"] >= 40, f"smallest timeline control is {mobile['minControlHeight']:.1f}px"))),
                ("Escape returns to a usable result surface", lambda: (
                    require(results["closed"], "Escape did not close timeline"),
                    require(results["main_not_inert"], "main surface remained inert"))),
            ]

        return run_checks("game timeline browser workflow", checks())
    except Exception as exc:
        print(f"ERROR: game timeline browser setup failed: {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
