#!/usr/bin/env python3
"""Run Phase 6 release smoke checks in desktop and mobile Chrome viewports."""

from __future__ import annotations

import argparse
import math

from validate_physics_browser import chrome_process, find_chrome, serve_workspace
from validation_common import require, run_checks


READY_EXPRESSION = """
typeof initFramework === 'function' &&
typeof switchAppMode === 'function' &&
typeof stepEnvironment === 'function' &&
typeof startGame === 'function' &&
document.getElementById('gameSidebarContent')
"""


DESKTOP_FLOW = r"""
() => {
    resetSimulation();
    simPaused = true;
    closeOnboardingGuide('smoke-setup');

    // The one-screen guide is replayable and exposes both mode choices without
    // mutating the selected simulation mode until a choice is activated.
    const modeBeforeGuide = appMode;
    openOnboardingGuide(true);
    const guideOpened = !document.getElementById('onboardingModal').classList.contains('hidden');
    const guideChoices = ['onboardingSandboxBtn', 'onboardingGameBtn']
        .filter(id => Boolean(document.getElementById(id))).length;
    const guideTitle = document.getElementById('onboardingTitle').innerText;
    closeOnboardingGuide('smoke');
    const guideClosed = document.getElementById('onboardingModal').classList.contains('hidden');
    const modeAfterGuide = appMode;

    // City and manual outdoor modes must expose finite, distinct boundaries.
    outdoorDataMode = 'city';
    currentCityId = '420100';
    currentMonthIdx = 6;
    windManualOverride = false;
    syncCityWeatherWind();
    updateWeatherDataUI();
    const city = getOutdoorData();
    setOutdoorDataMode('manual');
    const manualValues = {
        manualOutdoorTemp: 35,
        manualOutdoorHumidity: 72,
        manualOutdoorPM25: 88,
        manualOutdoorPM10: 120,
        manualOutdoorWindSpeed: 3.5,
        manualOutdoorWindDir: 135
    };
    Object.entries(manualValues).forEach(([id, value]) => { document.getElementById(id).value = value; });
    const manualApplied = applyManualOutdoorData();
    const manual = getOutdoorData();
    setOutdoorDataMode('city');
    const cityRestored = getOutdoorData();

    // Verify mode/scenario configuration before starting a challenge.
    switchAppMode('game');
    selectGameScenario('wuhan_summer');
    const preview = document.getElementById('gameConfigPreview').innerText;
    const gameVisible = document.getElementById('gameSidebarContent').classList.contains('game-active');

    // Cancellation must restore the complete sandbox baseline even if the game
    // has already executed its first accelerated batch.
    switchAppMode('sandbox');
    resetSimulation();
    simPaused = true;
    outdoorDataMode = 'city';
    currentCityId = '110000';
    currentMonthIdx = 2;
    indoorTemp = 23.45;
    indoorCO2 = 777;
    numOccupants = 2;
    const baseline = {
        cityId: String(currentCityId), month: currentMonthIdx,
        temp: indoorTemp, co2: indoorCO2, occupants: numOccupants
    };
    switchAppMode('game');
    selectGameScenario('wuhan_summer');
    setGameRunMode('fast');
    startGame();
    const runState = gameState;
    cancelGame();

    return {
        modeBeforeGuide, modeAfterGuide,
        guideOpened, guideClosed, guideChoices, guideTitle,
        city, manualApplied, manual, cityRestored,
        preview, gameVisible, baseline, runState
    };
}
"""


CANCELLED_STATE = r"""
() => ({
    state: gameState,
    cityId: String(currentCityId), month: currentMonthIdx,
    temp: indoorTemp, co2: indoorCO2, occupants: numOccupants,
    baselineCleared: gameBaselineState === null,
    eventCount: gameEventLog.length,
    feedbackCount: gameActionFeedbackLog.length
})
"""


MOBILE_FLOW = r"""
() => {
    closeOnboardingGuide('mobile-setup');
    const menu = document.getElementById('mobileMenuBtn');
    const sidebar = document.getElementById('mainSidebar');
    const menuAvailable = getComputedStyle(menu).display !== 'none';
    toggleMobileSidebar();
    const menuOpened = sidebar.classList.contains('open');
    toggleMobileSidebar();

    openOnboardingGuide(true);
    const guide = document.getElementById('onboardingDialog');
    const guideFits = guide.getBoundingClientRect().width <= innerWidth + 1;
    closeOnboardingGuide('mobile-smoke');

    // Build a deterministic result with a complete delayed-feedback record so
    // the actual result renderer, not a placeholder, is checked for overflow.
    resetSimulation();
    simPaused = true;
    switchAppMode('game');
    gameScenarioId = 'wuhan_summer';
    currentMonthIdx = 6;
    gameTargetDurationSeconds = 7200;
    gameTimeline = [
        { durationSeconds: 3600, temp: 25, humid: 50, co2: 580, pm25: 10, tvoc: 120, pmv: 0.1, ppd: 5, acPower: 250, totalPower: 350, openWindows: 0 },
        { durationSeconds: 3600, temp: 25.2, humid: 51, co2: 600, pm25: 11, tvoc: 130, pmv: 0.2, ppd: 6, acPower: 260, totalPower: 360, openWindows: 0 }
    ];
    gameEnergyTotal = 0.30;
    gamePeakPowerW = 360;
    gameEventLog = [];
    const actionBefore = { tempC: 27, humidityPct: 60, co2Ppm: 900, pm25UgM3: 25 };
    gameActionLog = [{
        id: 'release-action', action: 'ac_toggle', label: '开启空调',
        simSeconds: 0, simHour: 0, before: actionBefore,
        after: { ...actionBefore, acOn: true }, baselineEnergyKWh: 0
    }];
    gameActionFeedbackLog = [
        { actionId: 'release-action', action: 'ac_toggle', label: '开启空调', windowMinutes: 15,
          targetSimSeconds: 900, observedSimSeconds: 900, status: 'complete',
          deltas: { tempC: -0.8, humidityPct: -2, co2Ppm: -80, pm25UgM3: -3, energyKWh: 0.08 } },
        { actionId: 'release-action', action: 'ac_toggle', label: '开启空调', windowMinutes: 60,
          targetSimSeconds: 3600, observedSimSeconds: 3600, status: 'complete',
          deltas: { tempC: -1.8, humidityPct: -6, co2Ppm: -220, pm25UgM3: -8, energyKWh: 0.25 } }
    ];
    finishGame();

    const overflow = id => {
        const element = document.getElementById(id);
        return element ? {
            id, clientWidth: element.clientWidth, scrollWidth: element.scrollWidth,
            overflowX: getComputedStyle(element).overflowX,
            fits: element.scrollWidth <= element.clientWidth + 1
        } : { id, missing: true, fits: false };
    };
    const diagnostics = window.__IAQ_DIAGNOSTICS__ || {};
    const core = {
        temp: indoorTemp, humidity: indoorHumidity, co2: indoorCO2,
        pm25: indoorPM2_5, pmv: PMV, ppd: PPD,
        powerW: environmentPower.totalElectricalPowerW,
        diagnosticsTemp: diagnostics.state?.tempC
    };
    return {
        viewport: { width: innerWidth, height: innerHeight },
        menuAvailable, menuOpened, guideFits,
        resultState: gameState,
        resultFeedback: document.getElementById('gameResultFeedback').innerText,
        overflow: ['mainSidebar', 'gameSidebarContent', 'gamePhaseResult', 'gameResultFeedback'].map(overflow),
        core
    };
}
"""


STORAGE_FALLBACK = r"""
() => {
    let guideOpened = false;
    let guideClosed = false;
    try {
        openOnboardingGuide(true);
        guideOpened = !document.getElementById('onboardingModal').classList.contains('hidden');
        closeOnboardingGuide('storage-blocked');
        guideClosed = document.getElementById('onboardingModal').classList.contains('hidden');
    } catch (error) {
        return { guideOpened, guideClosed, threw: String(error), finite: false };
    }
    return {
        guideOpened, guideClosed, threw: '',
        finite: [indoorTemp, indoorHumidity, indoorCO2, indoorPM2_5].every(Number.isFinite)
    };
}
"""


def finite(value: object) -> bool:
    return isinstance(value, (int, float)) and math.isfinite(value)


def release_checks(results: dict):
    def desktop_load_has_no_runtime_errors():
        errors = results["desktopErrors"]
        require(not errors, "desktop console/page errors: " + " | ".join(errors))

    def guide_mode_and_scenario_flow_works():
        desktop = results["desktop"]
        require(desktop["guideOpened"] and desktop["guideClosed"], "guide did not open and close")
        require(desktop["guideChoices"] == 2, "guide does not expose both mode choices")
        require("空气如何变化" in desktop["guideTitle"], "guide title does not explain the page")
        require(desktop["modeBeforeGuide"] == "sandbox", "guide setup did not begin in sandbox")
        require(desktop["modeAfterGuide"] == desktop["modeBeforeGuide"], "replaying and closing the guide changed mode")
        require(desktop["gameVisible"], "game sidebar did not become visible")
        require("武汉" in desktop["preview"] and "7月" in desktop["preview"], f"scenario preview is wrong: {desktop['preview']}")
        require(desktop["runState"] in {"run", "running"}, f"startGame entered {desktop['runState']}")

    def outdoor_city_and_manual_modes_round_trip():
        desktop = results["desktop"]
        city, manual, restored = desktop["city"], desktop["manual"], desktop["cityRestored"]
        require(desktop["manualApplied"], "manual outdoor values were rejected")
        require(manual.get("dataMode") == "manual", f"manual data mode is {manual.get('dataMode')}")
        require(abs(manual["temp"] - 35) <= 1e-9 and abs(manual["pm25"] - 88) <= 1e-9, "manual temperature/PM2.5 did not apply")
        require(city.get("dataMode") != "manual" and restored.get("dataMode") != "manual", "city mode did not restore")
        require(all(finite(value) for value in (city["temp"], city["humidity"], city["pm25"], restored["temp"])), "city boundary contains non-finite values")

    def game_cancel_restores_baseline_and_transients():
        baseline, cancelled = results["desktop"]["baseline"], results["cancelled"]
        require(cancelled["state"] == "config", f"cancel state is {cancelled['state']}")
        for key in ("cityId", "month", "temp", "co2", "occupants"):
            require(cancelled[key] == baseline[key], f"cancel did not restore {key}")
        require(cancelled["baselineCleared"], "game baseline was not released")
        require(cancelled["eventCount"] == 0 and cancelled["feedbackCount"] == 0, "transient game state leaked after cancel")

    def mobile_load_and_result_layout_are_release_safe():
        mobile = results["mobile"]
        require(not results["mobileErrors"], "mobile console/page errors: " + " | ".join(results["mobileErrors"]))
        require(mobile["viewport"] == {"width": 390, "height": 844}, f"mobile viewport is {mobile['viewport']}")
        require(mobile["menuAvailable"] and mobile["menuOpened"], "mobile menu is unavailable")
        require(mobile["guideFits"], "guide exceeds the mobile viewport")
        require(mobile["resultState"] == "result", f"mobile result state is {mobile['resultState']}")
        require("15" in mobile["resultFeedback"] and "60" in mobile["resultFeedback"], "result feedback did not render")
        overflowing = [item for item in mobile["overflow"] if not item["fits"]]
        require(not overflowing, f"horizontal overflow: {overflowing}")

    def core_metrics_remain_finite():
        core = results["mobile"]["core"]
        invalid = {key: value for key, value in core.items() if not finite(value)}
        require(not invalid, f"non-finite core metrics: {invalid}")

    def blocked_local_storage_degrades_without_breaking_app():
        storage = results["storage"]
        require(not results["storageErrors"], "storage-blocked console/page errors: " + " | ".join(results["storageErrors"]))
        require(not storage["threw"], f"guide threw with blocked localStorage: {storage['threw']}")
        require(storage["guideOpened"] and storage["guideClosed"], "guide is unusable with blocked localStorage")
        require(storage["finite"], "core state failed to initialize with blocked localStorage")

    return [
        ("desktop 1440x900 loads without console or page errors", desktop_load_has_no_runtime_errors),
        ("guide, mode switch and scenario selection work", guide_mode_and_scenario_flow_works),
        ("city and manual outdoor boundaries round-trip", outdoor_city_and_manual_modes_round_trip),
        ("game start/cancel restores baseline and clears transients", game_cancel_restores_baseline_and_transients),
        ("mobile 390x844 result UI has no horizontal overflow", mobile_load_and_result_layout_are_release_safe),
        ("core environmental and power metrics stay finite", core_metrics_remain_finite),
        ("blocked localStorage falls back without breaking startup", blocked_local_storage_degrades_without_breaking_app),
    ]


def attach_error_capture(page, errors: list[str]) -> None:
    page.on("pageerror", lambda error: errors.append(f"pageerror: {error}"))

    def capture_console(message) -> None:
        if message.type != "error":
            return
        location = message.location or {}
        url = location.get("url", "")
        suffix = f" [{url}]" if url else ""
        errors.append(f"console: {message.text}{suffix}")

    page.on("console", capture_console)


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

                desktop_errors: list[str] = []
                desktop_page = context.pages[0] if context.pages else context.new_page()
                desktop_page.set_viewport_size({"width": 1440, "height": 900})
                attach_error_capture(desktop_page, desktop_errors)
                desktop_page.goto(app_url, wait_until="domcontentloaded", timeout=30_000)
                desktop_page.wait_for_function(READY_EXPRESSION, timeout=30_000)
                desktop = desktop_page.evaluate(DESKTOP_FLOW)
                desktop_page.wait_for_function("gameState === 'config'", timeout=10_000)
                cancelled = desktop_page.evaluate(CANCELLED_STATE)

                mobile_errors: list[str] = []
                mobile_page = context.new_page()
                mobile_page.set_viewport_size({"width": 390, "height": 844})
                attach_error_capture(mobile_page, mobile_errors)
                mobile_page.goto(app_url, wait_until="domcontentloaded", timeout=30_000)
                mobile_page.wait_for_function(READY_EXPRESSION, timeout=30_000)
                mobile = mobile_page.evaluate(MOBILE_FLOW)

                storage_errors: list[str] = []
                storage_page = context.new_page()
                storage_page.set_viewport_size({"width": 390, "height": 844})
                storage_page.add_init_script("""
                    Object.defineProperty(window, 'localStorage', {
                        configurable: true,
                        get() { throw new DOMException('Storage disabled for release smoke test', 'SecurityError'); }
                    });
                """)
                attach_error_capture(storage_page, storage_errors)
                storage_page.goto(app_url, wait_until="domcontentloaded", timeout=30_000)
                storage_page.wait_for_function(READY_EXPRESSION, timeout=30_000)
                storage = storage_page.evaluate(STORAGE_FALLBACK)

                results = {
                    "desktop": desktop, "cancelled": cancelled, "desktopErrors": desktop_errors,
                    "mobile": mobile, "mobileErrors": mobile_errors,
                    "storage": storage, "storageErrors": storage_errors,
                }
                browser.close()

        return run_checks("Phase 6 release browser smoke", release_checks(results))
    except Exception as exc:
        print(f"ERROR: release browser smoke setup failed: {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
