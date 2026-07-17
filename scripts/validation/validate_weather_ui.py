#!/usr/bin/env python3
"""Static integration gate for Phase 1 city/manual weather controls."""

from validation_common import ACTIVE_HTML, SOURCE_HTML, extract_function, read_text, require, run_checks


SOURCE = read_text()


def main() -> int:
    def controls_exist():
        for element_id in (
            "weatherCityModeBtn",
            "weatherManualModeBtn",
            "citySelect",
            "manualOutdoorTemp",
            "manualOutdoorHumidity",
            "manualOutdoorPM25",
            "manualOutdoorPM10",
            "manualOutdoorWindSpeed",
            "manualOutdoorWindDir",
            "weatherSourceCard",
        ):
            require(f'id="{element_id}"' in SOURCE, f"missing control {element_id}")

    def manual_boundary_is_complete():
        body = extract_function(SOURCE, "applyManualOutdoorData")
        for field in ("temp", "humidity", "pm25", "pm10", "windSpeed", "windDir"):
            require(f"'{field}'" in body, f"manual field not validated: {field}")
        require("Number.isFinite" in body, "manual inputs do not reject non-finite values")

    def zero_values_are_preserved():
        body = extract_function(SOURCE, "applyOutdoorWeatherData")
        require("Number.isFinite" in body, "standardized input does not preserve zero")
        require("|| outdoorWind" not in body, "legacy truthy fallback can swallow zero")

    def state_and_recording_include_provenance():
        state = extract_function(SOURCE, "collectFullState")
        snapshot = extract_function(SOURCE, "recordSnapshot")
        for token in ("outdoorDataMode", "currentCityId", "manualOutdoorData"):
            require(token in state, f"saved state missing {token}")
        for token in ("outdoorDataMode", "outdoorCityId", "outdoorSource", "outdoorQualityFlag", "outdoorPM10"):
            require(token in snapshot, f"recording missing {token}")

    def model_archives_are_disclosed_accurately():
        require("dataMode: 'historical2025'" in SOURCE, "canonical historical bundle is not wired")
        require("2025再分析" in SOURCE and "2025模式归档" in SOURCE, "status badge does not disclose data kind")
        require("非监测站实测、非EAC4" in SOURCE, "CAMS forecast archive limitation is not disclosed")
        require("dataMode: 'observed2025'" not in SOURCE, "legacy observation label remains in runtime path")
        require("a.display_order" in SOURCE and "c.terrain_zone" in SOURCE, "representative-city order/terrain labels are not wired")
        require("gdp_rank_2025" not in SOURCE, "superseded GDP ranking remains in runtime selector")

    def entries_are_synchronized():
        require(ACTIVE_HTML.read_bytes() == SOURCE_HTML.read_bytes(), "index.html and source snapshot differ")

    return run_checks(
        "weather UI integration",
        [
            ("city/manual controls and source card exist", controls_exist),
            ("manual boundary validates all six fields", manual_boundary_is_complete),
            ("standardized injection preserves valid zero values", zero_values_are_preserved),
            ("save and recording include source provenance", state_and_recording_include_provenance),
            ("weather reanalysis and PM forecast archive are disclosed separately", model_archives_are_disclosed_accurately),
            ("published and source entries are synchronized", entries_are_synchronized),
        ],
    )


if __name__ == "__main__":
    raise SystemExit(main())
