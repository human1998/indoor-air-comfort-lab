#!/usr/bin/env python3
"""Validate the frozen Chinese terrain/climate representative-city manifest."""

from validation_common import REPO_ROOT, load_json, require, run_checks


MANIFEST = REPO_ROOT / "data/geography/china-representative-cities.json"
PAYLOAD = load_json(MANIFEST)
ROWS = PAYLOAD.get("records", [])


def main() -> int:
    def identity_and_order():
        require(len(ROWS) == 16, f"expected 16 cities, found {len(ROWS)}")
        require(len({row["city_id"] for row in ROWS}) == 16, "city ids must be unique")
        require({row["display_order"] for row in ROWS} == set(range(1, 17)), "display orders must be 1..16")
        require(all(len(str(row["city_id"])) == 6 for row in ROWS), "city ids must be six digits")

    def geographic_span():
        latitudes = [float(row["latitude"]) for row in ROWS]
        longitudes = [float(row["longitude"]) for row in ROWS]
        require(max(latitudes) >= 45, "northern coverage does not reach Northeast China")
        require(min(latitudes) <= 19, "southern coverage does not reach tropical China")
        require(min(longitudes) <= 76, "western coverage does not reach western Xinjiang")
        require(max(longitudes) >= 126, "eastern coverage does not reach Northeast/eastern China")

    def terrain_and_climate_metadata():
        required = {"terrain_zone", "climate_zone", "selection_axis", "representative_reason"}
        for row in ROWS:
            missing = required - row.keys()
            require(not missing, f"{row.get('city_name_zh')} missing {sorted(missing)}")
            require(all(isinstance(row[field], str) and row[field].strip() for field in required), f"empty metadata for {row['city_name_zh']}")
        terrains = {row["terrain_zone"] for row in ROWS}
        climates = {row["climate_zone"] for row in ROWS}
        require(len(terrains) >= 12, "terrain coverage is insufficiently diverse")
        require(len(climates) >= 8, "climate coverage is insufficiently diverse")

    def anchor_cities():
        names = {row["city_name_zh"] for row in ROWS}
        required = {"哈尔滨", "喀什", "拉萨", "成都", "昆明", "武汉", "上海", "广州", "三亚"}
        require(required <= names, f"missing representative anchors: {sorted(required - names)}")

    return run_checks(
        "representative city manifest",
        [
            ("identity and display order are stable", identity_and_order),
            ("north-south and west-east spans are covered", geographic_span),
            ("terrain and climate metadata are complete", terrain_and_climate_metadata),
            ("key terrain/climate anchor cities are retained", anchor_cities),
        ],
    )


if __name__ == "__main__":
    raise SystemExit(main())
