#!/usr/bin/env python3
"""Validate responsive HUD and multi-room home behavior in real Chrome."""

from __future__ import annotations

import argparse
import math

from validate_physics_browser import chrome_process, find_chrome, serve_workspace
from validate_release_browser import attach_error_capture
from validation_common import require, run_checks


READY = "window.HomeLab && window.ToyBridge && document.getElementById('mainCanvasArea')?.dataset.hudMode"

LAYOUT_PROBE = r"""
() => {
    closeOnboardingGuide('home-layout');
    const rect = id => {
        const value = document.getElementById(id).getBoundingClientRect();
        return { left: value.left, top: value.top, right: value.right, bottom: value.bottom, width: value.width, height: value.height };
    };
    const canvas = rect('canvasContainer');
    const status = rect('statusRegion');
    const main = document.getElementById('mainCanvasArea');
    const cards = [...document.querySelectorAll('#hudGrid > div')].map(card => card.getBoundingClientRect().width);
    return {
        viewport: { width: innerWidth, height: innerHeight },
        mode: main.dataset.hudMode,
        canvas, status, cards,
        mainOverflow: main.scrollWidth - main.clientWidth,
        statusPosition: getComputedStyle(document.getElementById('statusRegion')).position,
        canvasVisible: canvas.width > 250 && canvas.height > 170,
        headerVisible: rect('mainAppHeader').height > 0
    };
}
"""

HOME_FLOW = r"""
() => {
    closeOnboardingGuide('home-flow');
    resetSimulation();
    simPaused = true;
    const initial = HomeLab.model();
    const values = {
        homeRoomName: '测试书房', homeRoomLength: 3.6,
        homeRoomWidth: 2.8, homeRoomHeight: 2.9
    };
    Object.entries(values).forEach(([id, value]) => { document.getElementById(id).value = value; });
    HomeLab.createRoomFromForm('door');
    const created = HomeLab.model();
    const secondId = created.rooms[1].id;
    const firstId = created.rooms[0].id;
    HomeLab.switchRoom(secondId);
    spawnComponent('fan');
    HomeLab.switchRoom(firstId);
    HomeLab.switchRoom(secondId);
    const switched = HomeLab.model();
    HomeLab.loadLegacyState({ ...collectFullState(), indoorCO2: 888 }, { preserveHome: true });
    const afterRoomPreset = HomeLab.model();
    for (let index = 0; index < 24; index++) HomeLab.step(1, stepSimulation);
    const diagnostics = HomeLab.diagnostics();
    const saved = HomeLab.serializeForSave();
    HomeLab.loadSerialized(saved);
    HomeLab.showOverview();
    const restored = HomeLab.model();
    return {
        initialRooms: initial.rooms.length,
        createdRooms: created.rooms.length,
        connections: created.connections.length,
        connectionType: created.connections[0]?.type,
        fanPersisted: switched.rooms.find(room => room.id === secondId)?.legacyState.components.some(component => component.type === 'fan'),
        roomsAfterRoomPreset: afterRoomPreset.rooms.length,
        schemaVersion: saved.schemaVersion,
        restoredRooms: restored.rooms.length,
        overview: HomeLab.isOverview(),
        diagnostics,
        pressures: Object.values(diagnostics?.pressures || {}),
        flows: (diagnostics?.connections || []).map(item => item.flowM3h),
        activeMetrics: [indoorTemp, indoorHumidity, indoorCO2, indoorPM2_5]
    };
}
"""

HUD_FLOW = r"""
() => {
    setHUDMode('hidden', true);
    const hidden = {
        mode: document.getElementById('mainCanvasArea').dataset.hudMode,
        statusDisplay: getComputedStyle(document.getElementById('statusRegion')).display
    };
    setHUDMode('expanded', true);
    const expanded = {
        mode: document.getElementById('mainCanvasArea').dataset.hudMode,
        cardCount: [...document.querySelectorAll('#hudGrid > div')].filter(card => getComputedStyle(card).display !== 'none').length,
        canvasWidth: document.getElementById('canvasContainer').getBoundingClientRect().width
    };
    return { hidden, expanded };
}
"""

CLOUD_FLOW = r"""
async () => {
    const storage = {};
    window.toy = {
        isSupport: async ability => ['setCloudStorage', 'getCloudStorage', 'reportAction'].includes(ability),
        setCloudStorage: async items => Object.assign(storage, items),
        getCloudStorage: async keys => Object.fromEntries((keys || Object.keys(storage)).filter(key => key in storage).map(key => [key, storage[key]])),
        reportAction: async () => undefined
    };
    const before = HomeLab.model().rooms.length;
    const saved = await HomeLab.saveCloud();
    const keyCount = Object.keys(storage).length;
    const loaded = await HomeLab.loadCloud();
    const chunkKey = Object.keys(storage).find(key => key.includes('_chunk_'));
    storage[chunkKey] += 'corrupt';
    const rejected = await HomeLab.loadCloud();
    return { before, saved, keyCount, loaded, rejected, after: HomeLab.model().rooms.length };
}
"""


def finite(value: object) -> bool:
    return isinstance(value, (int, float)) and math.isfinite(value)


def checks(results: dict):
    def layouts_are_safe():
        for name, value in results["layouts"].items():
            require(not results["errors"][name], f"{name} runtime errors: {results['errors'][name]}")
            require(value["canvasVisible"] and value["headerVisible"], f"{name} canvas/header is not visible")
            require(value["mainOverflow"] <= 1, f"{name} main area overflows horizontally by {value['mainOverflow']}px")
            require(value["statusPosition"] == "static", f"{name} status is still overlay-positioned")
            canvas, status = value["canvas"], value["status"]
            separated = status["bottom"] <= canvas["top"] + 1 or canvas["right"] <= status["left"] + 1
            require(separated, f"{name} status overlaps canvas: {status} vs {canvas}")

    def tablet_cards_are_not_stretched():
        tablet = results["layouts"]["tablet"]
        require(tablet["mode"] in {"compact", "expanded"}, f"unexpected tablet mode {tablet['mode']}")
        require(tablet["cards"] and max(tablet["cards"]) < 360, f"tablet HUD cards are stretched: {tablet['cards']}")

    def hud_modes_work():
        hud = results["hud"]
        require(hud["hidden"]["mode"] == "hidden" and hud["hidden"]["statusDisplay"] == "none", "hidden HUD mode did not hide status")
        require(hud["expanded"]["mode"] == "expanded" and hud["expanded"]["cardCount"] >= 5, "expanded HUD mode did not restore full cards")
        require(hud["expanded"]["canvasWidth"] > 250, "canvas collapsed after HUD mode change")

    def home_flow_works():
        home = results["home"]
        require(home["initialRooms"] == 1, f"default home has {home['initialRooms']} rooms")
        require(home["createdRooms"] == 2 and home["restoredRooms"] == 2, "room create/save/restore failed")
        require(home["connections"] == 1 and home["connectionType"] == "door", "room connection was not created")
        require(home["fanPersisted"], "per-room component state was lost while switching rooms")
        require(home["roomsAfterRoomPreset"] == 2, "applying a room preset destroyed the home layout")
        require(home["schemaVersion"] == 3 and home["overview"], "schema or overview state is wrong")

    def pressure_and_transport_are_finite():
        home = results["home"]
        require(home["diagnostics"] is not None, "network diagnostics are missing")
        values = home["pressures"] + home["flows"] + home["activeMetrics"]
        require(values and all(finite(value) for value in values), f"non-finite network values: {values}")
        require(home["diagnostics"]["maxResidualM3h"] < 5, f"pressure residual too large: {home['diagnostics']}")

    def cloud_snapshot_is_guarded():
        cloud = results["cloud"]
        require(cloud["saved"]["ok"] and cloud["loaded"], f"cloud round-trip failed: {cloud}")
        require(cloud["keyCount"] <= 128, f"cloud storage uses {cloud['keyCount']} keys")
        require(cloud["rejected"] is False, "corrupt cloud snapshot was applied")
        require(cloud["before"] == cloud["after"], "failed cloud read changed the local home")

    return [
        ("phone, iPad and desktop HUD do not cover the room canvas", layouts_are_safe),
        ("iPad HUD cards retain bounded card widths", tablet_cards_are_not_stretched),
        ("compact/expanded/hidden HUD state works", hud_modes_work),
        ("default room, add room, switch room and restore work", home_flow_works),
        ("multi-zone pressure and transport remain finite", pressure_and_transport_are_finite),
        ("Toy cloud snapshot round-trips and rejects corruption", cloud_snapshot_is_guarded),
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chrome")
    parser.add_argument("--headed", action="store_true")
    args = parser.parse_args()
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("ERROR: Python Playwright is required")
        return 2

    try:
        executable = find_chrome(args.chrome)
        layouts = {}
        errors = {}
        with serve_workspace() as app_url, chrome_process(executable, args.headed) as endpoint:
            with sync_playwright() as playwright:
                browser = playwright.chromium.connect_over_cdp(endpoint)
                context = browser.contexts[0]
                for name, viewport in {
                    "phone": {"width": 390, "height": 844},
                    "tablet": {"width": 834, "height": 1112},
                    "desktop": {"width": 1440, "height": 900},
                }.items():
                    page = context.pages[0] if name == "phone" and context.pages else context.new_page()
                    page.set_viewport_size(viewport)
                    errors[name] = []
                    attach_error_capture(page, errors[name])
                    page.goto(app_url, wait_until="domcontentloaded", timeout=30_000)
                    page.wait_for_function(READY, timeout=30_000)
                    layouts[name] = page.evaluate(LAYOUT_PROBE)
                flow_page = context.new_page()
                flow_page.set_viewport_size({"width": 834, "height": 1112})
                flow_errors = []
                attach_error_capture(flow_page, flow_errors)
                flow_page.goto(app_url, wait_until="domcontentloaded", timeout=30_000)
                flow_page.wait_for_function(READY, timeout=30_000)
                home = flow_page.evaluate(HOME_FLOW)
                hud = flow_page.evaluate(HUD_FLOW)
                cloud = flow_page.evaluate(CLOUD_FLOW)
                require(not flow_errors, "home flow runtime errors: " + " | ".join(flow_errors))
                browser.close()
        return run_checks("Responsive home browser integration", checks({"layouts": layouts, "errors": errors, "home": home, "hud": hud, "cloud": cloud}))
    except Exception as exc:
        print(f"ERROR: responsive home browser setup failed: {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
