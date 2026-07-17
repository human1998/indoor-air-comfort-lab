#!/usr/bin/env python3
"""Run dynamic physics checks against the JavaScript application in Chrome.

The test intentionally drives ``index.html`` itself instead of duplicating the
solver in Python.  Chrome is launched separately and Playwright attaches over
the DevTools protocol; this also works on hosts where Playwright cannot launch
the system Chrome process directly.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import math
import os
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import urlopen

from validation_common import require, run_checks


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CHROME_PATHS = (
    Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
    Path("/Applications/Chromium.app/Contents/MacOS/Chromium"),
    Path("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"),
)


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, _format: str, *_args: object) -> None:
        return


def available_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def find_chrome(explicit: str | None) -> Path:
    candidates = [Path(explicit)] if explicit else list(DEFAULT_CHROME_PATHS)
    for command in ("google-chrome", "chromium", "chromium-browser"):
        resolved = shutil.which(command)
        if resolved:
            candidates.append(Path(resolved))
    for candidate in candidates:
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return candidate
    raise RuntimeError("Chrome/Chromium not found; pass --chrome /path/to/executable")


@contextlib.contextmanager
def serve_workspace():
    handler = lambda *args, **kwargs: QuietHandler(*args, directory=str(ROOT), **kwargs)  # noqa: E731
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}/index.html"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def wait_for_devtools(port: int, process: subprocess.Popen[str], timeout: float = 12.0) -> None:
    deadline = time.monotonic() + timeout
    endpoint = f"http://127.0.0.1:{port}/json/version"
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"Chrome exited before DevTools became ready (exit {process.returncode})")
        try:
            with urlopen(endpoint, timeout=0.5) as response:  # noqa: S310 - loopback only
                if json.load(response).get("webSocketDebuggerUrl"):
                    return
        except OSError:
            time.sleep(0.1)
    raise RuntimeError("timed out waiting for Chrome DevTools endpoint")


@contextlib.contextmanager
def chrome_process(executable: Path, headed: bool):
    port = available_port()
    with tempfile.TemporaryDirectory(prefix="iaq-physics-chrome-") as profile:
        command = [
            str(executable),
            "--disable-gpu",
            "--no-first-run",
            "--no-default-browser-check",
            f"--user-data-dir={profile}",
            f"--remote-debugging-port={port}",
            "about:blank",
        ]
        if not headed:
            command.insert(1, "--headless=new")
        process = subprocess.Popen(  # noqa: S603 - executable is explicitly resolved
            command,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            text=True,
        )
        try:
            wait_for_devtools(port, process)
            yield f"http://127.0.0.1:{port}"
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=2)


RESET_SCENARIO = """
({ cadr, durationSeconds, dt }) => {
    resetSimulation();
    outdoorDataMode = 'manual';
    manualOutdoorData = {
        temp: 50, humidity: 35, pm25: 5, pm10: 8,
        windSpeed: 0, windDir: 0, pressureHpa: 1013.25
    };
    components = [{
        id: 'browser-test-purifier', type: 'purifier',
        x: roomX + roomW / 2, y: roomY + roomH / 2, cadr
    }];
    indoorTemp = 24.5;
    indoorHumidity = 50;
    indoorHumidityRatio = NaN;
    indoorCO2 = 1200;
    indoorPM1_0 = 60;
    indoorPM2_5 = 100;
    indoorPM10 = 140;

    const samples = [];
    let elapsed = 0;
    while (elapsed < durationSeconds) {
        const step = Math.min(dt, durationSeconds - elapsed);
        stepEnvironment(step, { updateVisuals: false });
        elapsed += step;
        const d = window.__IAQ_DIAGNOSTICS__;
        samples.push({
            elapsed,
            tempC: d.state.tempC,
            co2Ppm: d.state.co2Ppm,
            pm25UgM3: d.state.pm25UgM3,
            massBalanceErrorM3h: d.flows.massBalanceErrorM3h,
            purifierCadrM3h: d.purifierCadrM3h,
            purifierPowerW: d.purifierPowerW,
            finite: document.documentElement.dataset.physicsFinite === 'true'
        });
    }
    return { samples, final: samples[samples.length - 1] };
}
"""


def collect_trajectories(page):
    # One hour is long enough to expose PM/CADR behavior while keeping this fast.
    off = page.evaluate(RESET_SCENARIO, {"cadr": 0, "durationSeconds": 3600, "dt": 60})
    on = page.evaluate(RESET_SCENARIO, {"cadr": 250, "durationSeconds": 3600, "dt": 60})
    return off, on


PRESSURE_SCENARIOS = """
() => {
    const opening = (id, side) => ({
        id, type: 'window', side, posRatio: 0.5,
        width: 100, height: 140, openAngle: 90, outdoorCoupled: true
    });
    const prepare = (weather, items) => {
        resetSimulation();
        outdoorDataMode = 'manual';
        manualOutdoorData = {
            humidity: 35, pm25: 5, pm10: 8, windDir: 0,
            pressureHpa: 1013.25, ...weather
        };
        components = items;
        components.forEach(updateComponentCoords);
        indoorHumidity = 50;
        indoorHumidityRatio = NaN;
    };
    const snapshot = () => {
        const d = window.__IAQ_DIAGNOSTICS__;
        return {
            diagnostics: JSON.parse(JSON.stringify(d)),
            openings: components.filter(isOutdoorOpening).map(c => ({
                id: c.id, side: c.side, direction: c.flowDirection,
                flowRateM3h: c.flowRate, velocityMps: c.flowVelocity,
                deltaPressurePa: c.deltaPressurePa,
                exteriorPressurePa: c.exteriorPressurePa
            })),
            allFinite: (() => {
                const visit = value => {
                    if (typeof value === 'number') return Number.isFinite(value);
                    if (Array.isArray(value)) return value.every(visit);
                    if (value && typeof value === 'object') return Object.values(value).every(visit);
                    return true;
                };
                return visit(d) && visit(components);
            })()
        };
    };

    prepare({ temp: 24.5, windSpeed: 10 }, [opening('north', 'top'), opening('south', 'bottom')]);
    stepEnvironment(1, { updateVisuals: false });
    const crossVentilation = snapshot();

    prepare({ temp: 24.5, windSpeed: 0 }, [
        opening('exhaust-opening', 'top'),
        { id: 'supply', type: 'freshair', side: 'right', posRatio: 0.5, capacity: 150 }
    ]);
    stepEnvironment(1, { updateVisuals: false });
    const mechanicalSupply = snapshot();

    prepare({ temp: -80, windSpeed: 100 }, [
        opening('extreme-north', 'top'), opening('extreme-east', 'right'),
        opening('extreme-south', 'bottom'), opening('extreme-west', 'left'),
        { id: 'extreme-supply', type: 'freshair', side: 'right', posRatio: 0.3, capacity: 600 }
    ]);
    indoorTemp = 60;
    indoorHumidity = 95;
    indoorHumidityRatio = NaN;
    for (let i = 0; i < 10; i++) stepEnvironment(60, { updateVisuals: false });
    const extreme = snapshot();

    return { crossVentilation, mechanicalSupply, extreme };
}
"""


def collect_pressure_scenarios(page):
    return page.evaluate(PRESSURE_SCENARIOS)


def browser_checks(off: dict, on: dict, pressure: dict):
    def purifier_off_is_real_off():
        require(abs(off["final"]["purifierCadrM3h"]) < 1e-12, "CADR=0 fell back to a non-zero value")
        require(abs(off["final"]["purifierPowerW"]) < 1e-12, "CADR=0 purifier still consumes power")

    def purifier_250_reports_expected_cadr_and_power():
        require(abs(on["final"]["purifierCadrM3h"] - 250) < 1e-9, "250 m3/h CADR was not applied")
        require(abs(on["final"]["purifierPowerW"] - 38) < 1e-9, "250 m3/h purifier should consume 38 W")

    def airflow_closes_throughout_both_runs():
        errors = [abs(sample["massBalanceErrorM3h"]) for run in (off, on) for sample in run["samples"]]
        require(max(errors) < 1e-6, f"airflow ledger failed to close: max error {max(errors):.9g} m3/h")

    def temperature_remains_finite_and_bounded():
        temperatures = [sample["tempC"] for run in (off, on) for sample in run["samples"]]
        require(all(sample["finite"] for run in (off, on) for sample in run["samples"]), "application reported non-finite physics state")
        require(all(math.isfinite(value) for value in temperatures), "temperature trajectory contains non-finite values")
        require(all(24.5 <= value <= 50 for value in temperatures), "temperature crossed initial/outdoor physical bounds")

    def purifier_reduces_pm_beyond_passive_losses():
        require(on["final"]["pm25UgM3"] < 100, "PM2.5 did not fall with the purifier enabled")
        require(on["final"]["pm25UgM3"] < off["final"]["pm25UgM3"], "CADR=250 did not outperform CADR=0")

    def purifier_does_not_directly_remove_co2():
        differences = [
            abs(off_sample["co2Ppm"] - on_sample["co2Ppm"])
            for off_sample, on_sample in zip(off["samples"], on["samples"], strict=True)
        ]
        require(max(differences) < 1e-9, f"purifier changed CO2 trajectory by {max(differences):.9g} ppm")

    def opposing_openings_cross_ventilate_and_solve_pressure():
        result = pressure["crossVentilation"]
        openings = result["openings"]
        directions = {item["direction"] for item in openings}
        network = result["diagnostics"]["pressureNetwork"]
        require(len(openings) == 2, "cross-ventilation scenario did not retain two outdoor openings")
        require(directions == {"in", "out"}, f"opposing facades must produce one inlet and one outlet, got {directions}")
        require(abs(network["solverResidualM3h"]) < 0.001, f"pressure residual is {network['solverResidualM3h']:.9g} m3/h")
        max_velocity = max(item["velocityMps"] for item in openings)
        require(max_velocity <= 1.5 + 1e-9, f"opening velocity exceeded 1.5 m/s: {max_velocity:.9g}")
        require(not network["solverSaturated"], "ordinary 10 m/s cross-ventilation saturated the pressure solver")

    def one_opening_exhausts_mechanical_supply_without_relief():
        result = pressure["mechanicalSupply"]
        flows = result["diagnostics"]["flows"]
        network = result["diagnostics"]["pressureNetwork"]
        net_opening_exhaust = flows["openingOutM3h"] - flows["openingInM3h"]
        require(abs(net_opening_exhaust - 150) < 0.01, f"opening net exhaust is {net_opening_exhaust:.6g}, expected 150 m3/h")
        require(flows["reliefInM3h"] < 0.01 and flows["reliefOutM3h"] < 0.01, "relief flow should be nearly zero when the opening balances supply")
        require(abs(network["solverResidualM3h"]) < 0.001, "single-opening pressure solution did not close")
        require(result["openings"][0]["direction"] == "out", "mechanical supply did not exhaust through the opening")

    def extreme_pressure_case_stays_finite_and_clamped():
        result = pressure["extreme"]
        network = result["diagnostics"]["pressureNetwork"]
        require(result["allFinite"], "extreme wind/temperature scenario produced a non-finite value")
        require(abs(network["zonePressurePa"]) <= 100 + 1e-9, f"zone pressure exceeded 100 Pa: {network['zonePressurePa']:.9g}")
        require(all(item["velocityMps"] <= 1.5 + 1e-9 for item in result["openings"]), "extreme-case opening velocity exceeded its cap")

    return [
        ("CADR=0 is a true purifier off state", purifier_off_is_real_off),
        ("CADR=250 applies the declared flow and 38 W power", purifier_250_reports_expected_cadr_and_power),
        ("application airflow ledger closes throughout trajectories", airflow_closes_throughout_both_runs),
        ("application temperature remains finite and bounded", temperature_remains_finite_and_bounded),
        ("purifier lowers PM2.5 beyond passive removal", purifier_reduces_pm_beyond_passive_losses),
        ("purifier does not directly remove CO2", purifier_does_not_directly_remove_co2),
        ("opposing facades create solved one-in/one-out cross-ventilation", opposing_openings_cross_ventilate_and_solve_pressure),
        ("one opening exhausts 150 m3/h mechanical supply without relief", one_opening_exhausts_mechanical_supply_without_relief),
        ("extreme wind and stack pressure remain finite and clamped", extreme_pressure_case_stays_finite_and_clamped),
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
                page.wait_for_function("typeof stepEnvironment === 'function'", timeout=30_000)
                off, on = collect_trajectories(page)
                pressure = collect_pressure_scenarios(page)
                browser.close()
        return run_checks("physics browser trajectories", browser_checks(off, on, pressure))
    except Exception as exc:  # dependency/startup errors need a concise test-runner result
        print(f"ERROR: browser trajectory setup failed: {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
