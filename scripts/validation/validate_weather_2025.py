#!/usr/bin/env python3
"""Validate the canonical 2025 representative-city monthly weather bundle."""

import argparse
from pathlib import Path

from validation_common import REPO_ROOT, ValidationFailure, load_json, require


DEFAULT_DATASET = REPO_ROOT / "data/weather/2025/monthly.json"
CITY_MANIFEST = REPO_ROOT / "data/geography/china-representative-cities.json"
REQUIRED_FIELDS = {
    "city_id",
    "city_name_zh",
    "province_name_zh",
    "display_order",
    "terrain_zone",
    "climate_zone",
    "year",
    "month",
    "timezone",
    "temp_mean_c",
    "rh_mean_pct",
    "pm25_mean_ug_m3",
    "pm10_mean_ug_m3",
    "wind_speed_mean_m_s",
    "wind_dir_vector_deg",
    "coverage_pct",
    "data_kind",
    "weather_data_kind",
    "air_quality_data_kind",
    "quality_flag",
    "source_label",
    "source_refs",
}


def finite_number(value, name: str) -> float:
    require(isinstance(value, (int, float)) and not isinstance(value, bool), f"{name} must be numeric")
    value = float(value)
    require(value == value and abs(value) != float("inf"), f"{name} must be finite")
    return value


def validate_record(row: dict, index: int) -> None:
    missing = REQUIRED_FIELDS - row.keys()
    require(not missing, f"row {index} missing fields: {sorted(missing)}")
    require(row["year"] == 2025, f"row {index} year must be 2025")
    require(1 <= int(row["month"]) <= 12, f"row {index} invalid month")
    require(1 <= int(row["display_order"]) <= 16, f"row {index} invalid display order")
    require(isinstance(row["terrain_zone"], str) and row["terrain_zone"].strip(), f"row {index} missing terrain zone")
    require(isinstance(row["climate_zone"], str) and row["climate_zone"].strip(), f"row {index} missing climate zone")
    require(row["timezone"] == "Asia/Shanghai", f"row {index} invalid timezone")
    require(-50 <= finite_number(row["temp_mean_c"], "temp_mean_c") <= 60, f"row {index} temperature out of solver bounds")
    require(0 <= finite_number(row["rh_mean_pct"], "rh_mean_pct") <= 100, f"row {index} RH out of bounds")
    require(0 <= finite_number(row["pm25_mean_ug_m3"], "pm25_mean_ug_m3") <= 5000, f"row {index} PM2.5 out of bounds")
    require(0 <= finite_number(row["pm10_mean_ug_m3"], "pm10_mean_ug_m3") <= 10000, f"row {index} PM10 out of bounds")
    require(0 <= finite_number(row["wind_speed_mean_m_s"], "wind_speed_mean_m_s") <= 60, f"row {index} wind speed out of bounds")
    require(0 <= finite_number(row["wind_dir_vector_deg"], "wind_dir_vector_deg") < 360, f"row {index} wind direction out of bounds")
    require(0 <= finite_number(row["coverage_pct"], "coverage_pct") <= 100, f"row {index} coverage out of bounds")
    require(row["data_kind"] in {"reanalysis", "mixed_model_archive"}, f"row {index} invalid data kind")
    require(row["weather_data_kind"] == "reanalysis", f"row {index} weather must be labelled reanalysis")
    require(row["air_quality_data_kind"] in {"reanalysis", "forecast_archive"}, f"row {index} invalid air-quality kind")
    if row["data_kind"] == "mixed_model_archive":
        require(row["air_quality_data_kind"] == "forecast_archive", f"row {index} mixed archive must disclose forecast PM")
    require(row["quality_flag"] in {"reanalysis", "model_archive", "partial", "imputed"}, f"row {index} invalid quality flag")
    require(isinstance(row["source_label"], str) and row["source_label"].strip(), f"row {index} needs source label")
    require(isinstance(row["source_refs"], list) and row["source_refs"], f"row {index} needs source refs")


def validate_dataset(path: Path) -> None:
    require(path.exists(), f"target dataset missing: {path}")
    payload = load_json(path)
    require(payload.get("schema_version") == "1.0.0", "unsupported schema version")
    rows = payload.get("records")
    require(isinstance(rows, list), "records must be a list")
    manifest_rows = load_json(CITY_MANIFEST).get("records", [])
    expected_cities = {row["city_id"]: row for row in manifest_rows}
    expected_count = len(expected_cities) * 12
    require(len(expected_cities) == 16, f"expected 16 representative cities, found {len(expected_cities)}")
    require(len(rows) == expected_count, f"expected {expected_count} records, found {len(rows)}")

    keys = set()
    cities = {}
    orders = {}
    for index, row in enumerate(rows):
        validate_record(row, index)
        key = (row["city_id"], row["month"])
        require(key not in keys, f"duplicate city/month: {key}")
        keys.add(key)
        cities.setdefault(row["city_id"], set()).add(row["month"])
        require(row["city_id"] in expected_cities, f"unexpected city {row['city_id']}")
        expected = expected_cities[row["city_id"]]
        require(row["terrain_zone"] == expected["terrain_zone"], f"terrain zone mismatch for {row['city_id']}")
        require(row["climate_zone"] == expected["climate_zone"], f"climate zone mismatch for {row['city_id']}")
        orders.setdefault(row["city_id"], row["display_order"])
        require(orders[row["city_id"]] == row["display_order"], f"display order changes within city {row['city_id']}")

    require(set(cities) == set(expected_cities), "dataset city set differs from representative-city manifest")
    require(set(orders.values()) == set(range(1, 17)), "display orders must be exactly 1..16")
    for city_id, months in cities.items():
        require(months == set(range(1, 13)), f"city {city_id} does not contain all 12 months")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    args = parser.parse_args()
    try:
        validate_dataset(args.dataset)
    except (ValidationFailure, KeyError, TypeError, ValueError) as exc:
        print(f"FAIL weather-2025: {exc}")
        return 1
    print(f"PASS weather-2025: {args.dataset} contains 16 representative cities × 12 months")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
