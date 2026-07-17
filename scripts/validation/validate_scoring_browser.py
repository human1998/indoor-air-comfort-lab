#!/usr/bin/env python3
"""Validate the real application scoring engine in a headless Chrome page."""

from __future__ import annotations

import argparse

from validation_common import require, run_checks
from validate_physics_browser import chrome_process, find_chrome, serve_workspace


SCORING_SCENARIOS = """
() => {
    const good = Object.freeze({
        temp: 24, humid: 50, co2: 600, pm25: 10,
        tvoc: 100, pmv: 0, ppd: 5
    });
    const moderate = Object.freeze({
        temp: 27, humid: 68, co2: 1100, pm25: 40,
        tvoc: 600, pmv: 1.1, ppd: 30
    });
    const withDuration = (state, durationSeconds) => ({ ...state, durationSeconds });

    // Identical piecewise-constant trajectory, represented at 60 and 15 minutes.
    const hourly = Array.from({ length: 24 }, (_, hour) =>
        withDuration(hour % 2 === 0 ? good : moderate, 3600));
    const quarterHourly = hourly.flatMap(sample =>
        Array.from({ length: 4 }, () => ({ ...sample, durationSeconds: 900 })));
    const sampling60 = scoreGameTrajectory({ samples: hourly, energyKWh: 6, monthIndex: 6, roomAreaM2: 30 });
    const sampling15 = scoreGameTrajectory({ samples: quarterHourly, energyKWh: 6, monthIndex: 6, roomAreaM2: 30 });

    const week = Array.from({ length: 7 }, () => hourly.map(sample => ({ ...sample }))).flat();
    const oneDay = scoreGameTrajectory({ samples: hourly, energyKWh: 6, monthIndex: 6, roomAreaM2: 30 });
    const sevenDays = scoreGameTrajectory({ samples: week, energyKWh: 42, monthIndex: 6, roomAreaM2: 30 });

    const excellentRemainder = withDuration(good, 86400 - 900);
    const severeCo2 = scoreGameTrajectory({
        samples: [excellentRemainder, withDuration({ ...good, co2: 2000 }, 900)],
        energyKWh: 2, monthIndex: 3, roomAreaM2: 30
    });
    const severePm = scoreGameTrajectory({
        samples: [excellentRemainder, withDuration({ ...good, pm25: 100 }, 900)],
        energyKWh: 2, monthIndex: 3, roomAreaM2: 30
    });
    const directGate = applySafetyGate(98, 900, 0, ['CO₂']);

    const allDayGood = [withDuration(good, 86400)];
    const zeroEnergy = scoreGameTrajectory({ samples: allDayGood, energyKWh: 0, monthIndex: 6, roomAreaM2: 30 });
    const oneKilowattDay = scoreGameTrajectory({ samples: allDayGood, energyKWh: 24, monthIndex: 6, roomAreaM2: 30 });

    const dangerous = Object.freeze({
        temp: 38, humid: 90, co2: 3000, pm25: 180,
        tvoc: 2500, pmv: 3.2, ppd: 99
    });
    const goodResult = scoreGameTrajectory({ samples: allDayGood, energyKWh: 2, monthIndex: 6, roomAreaM2: 30 });
    const dangerousResult = scoreGameTrajectory({
        samples: [withDuration(dangerous, 86400)], energyKWh: 2,
        monthIndex: 6, roomAreaM2: 30
    });

    // Equal kWh/(m2 day): 4/15 and 8/30.
    const smallRoom = scoreGameTrajectory({ samples: allDayGood, energyKWh: 4, monthIndex: 6, roomAreaM2: 15 });
    const largeRoom = scoreGameTrajectory({ samples: allDayGood, energyKWh: 8, monthIndex: 6, roomAreaM2: 30 });

    return {
        sampling60, sampling15, oneDay, sevenDays,
        severeCo2, severePm, directGate,
        zeroEnergy, oneKilowattDay,
        goodResult, dangerousResult,
        smallRoom, largeRoom
    };
}
"""


def close(left: float, right: float, tolerance: float = 1e-9) -> bool:
    return abs(left - right) <= tolerance


def scoring_checks(results: dict):
    def sampling_interval_is_invariant():
        coarse, fine = results["sampling60"], results["sampling15"]
        require(close(coarse["rawScore"], fine["rawScore"]), "raw score changed between 60 and 15 minute samples")
        require(coarse["finalScore"] == fine["finalScore"], "display score changed with sampling interval")
        for key in coarse["subscores"]:
            require(close(coarse["subscores"][key], fine["subscores"][key]), f"{key} score changed with sampling interval")
        require(close(coarse["totalDurationSeconds"], 86400), "coarse trajectory is not 24 hours")
        require(close(fine["totalDurationSeconds"], 86400), "fine trajectory is not 24 hours")

    def repeated_week_is_invariant():
        day, week = results["oneDay"], results["sevenDays"]
        require(close(day["rawScore"], week["rawScore"]), "repeating a day for one week changed raw score")
        require(day["finalScore"] == week["finalScore"], "repeating a day changed display score")
        require(close(day["energy"]["dailyKWh"], week["energy"]["dailyKWh"]), "daily energy changed after seven repetitions")
        for key in day["subscores"]:
            require(close(day["subscores"][key], week["subscores"][key]), f"weekly {key} score differs from daily score")

    def severe_co2_and_pm_trigger_named_safety_caps():
        co2, pm = results["severeCo2"], results["severePm"]
        require(co2["exposures"]["co2"] == 900, "CO2 severe exposure was not accumulated as 900 seconds")
        require(pm["exposures"]["pm25"] == 900, "PM severe exposure was not accumulated as 900 seconds")
        require(co2["safetyGate"]["applied"] and co2["finalScore"] <= 59, "CO2 exposure did not apply the 59-point cap")
        require(pm["safetyGate"]["applied"] and pm["finalScore"] <= 59, "PM exposure did not apply the 59-point cap")
        require("CO₂" in co2["safetyGate"]["reasons"], "CO2 safety reason is missing")
        require("PM2.5" in pm["safetyGate"]["reasons"], "PM safety reason is missing")
        direct = results["directGate"]
        require(direct["applied"] and direct["cap"] == 59 and direct["score"] == 59, "direct applySafetyGate contract failed")

    def actual_energy_drives_energy_score():
        off, load = results["zeroEnergy"], results["oneKilowattDay"]
        require(close(off["energy"]["totalKWh"], 0), "0 W scenario did not report 0 kWh")
        require(close(load["energy"]["totalKWh"], 24), "1 kW for 24 h did not report 24 kWh")
        require(close(load["energy"]["dailyKWh"], 24), "24-hour load daily energy is incorrect")
        require(load["subscores"]["energy"] < off["subscores"]["energy"], "higher real energy did not lower energy score")
        require(load["finalScore"] < off["finalScore"], "higher real energy did not lower final score")

    def good_environment_beats_dangerous_environment():
        good, danger = results["goodResult"], results["dangerousResult"]
        require(good["finalScore"] - danger["finalScore"] >= 30, "good environment is not at least 30 points above danger")
        require(danger["finalScore"] <= 59, "dangerous environment escaped the safety cap")
        require(danger["safetyGate"]["cap"] <= 39, "critical danger did not lower the safety-gate ceiling")

    def equal_energy_intensity_is_area_invariant():
        small, large = results["smallRoom"], results["largeRoom"]
        require(close(small["energy"]["intensityKWhM2Day"], large["energy"]["intensityKWhM2Day"]), "test inputs do not have equal energy intensity")
        require(close(small["subscores"]["energy"], large["subscores"]["energy"]), "equal energy intensity received different energy scores")

    return [
        ("60-minute and split 15-minute trajectories score identically", sampling_interval_is_invariant),
        ("one day and seven repeated days score identically", repeated_week_is_invariant),
        ("900-second severe CO2 and PM exposures trigger named caps", severe_co2_and_pm_trigger_named_safety_caps),
        ("0 W and 1 kW-day scenarios use 0 and 24 kWh", actual_energy_drives_energy_score),
        ("good environment beats dangerous environment by at least 30", good_environment_beats_dangerous_environment),
        ("equal energy intensity scores equally across room areas", equal_energy_intensity_is_area_invariant),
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
                    "typeof scoreGameTrajectory === 'function' && typeof applySafetyGate === 'function'",
                    timeout=30_000,
                )
                results = page.evaluate(SCORING_SCENARIOS)
                browser.close()
        return run_checks("scoring browser trajectories", scoring_checks(results))
    except Exception as exc:
        print(f"ERROR: scoring browser setup failed: {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
