#!/usr/bin/env python3
"""Build the 2025 representative-city bundle from public Open-Meteo APIs.

Weather uses explicitly selected ERA5 reanalysis. PM2.5/PM10 use the archived
CAMS Global atmospheric-composition forecasts exposed by Open-Meteo. The mixed
provenance is intentionally explicit and must not be presented as observations
or as CAMS EAC4 reanalysis.
"""

from __future__ import annotations

import calendar
import json
import math
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import requests


REPO_ROOT = Path(__file__).resolve().parents[2]
CITY_FILE = REPO_ROOT / "data/geography/china-representative-cities.json"
OUTPUT = REPO_ROOT / "data/weather/2025/monthly.json"
CACHE_DIR = REPO_ROOT / "data/weather/2025/raw-open-meteo"
WEATHER_API = "https://archive-api.open-meteo.com/v1/archive"
AIR_API = "https://air-quality-api.open-meteo.com/v1/air-quality"
WEATHER_DOCS = "https://open-meteo.com/en/docs/historical-weather-api"
AIR_DOCS = "https://open-meteo.com/en/docs/air-quality-api"
CAMS_SOURCE = "https://ads.atmosphere.copernicus.eu/datasets/cams-global-atmospheric-composition-forecasts"


def get_json(url: str, params: dict, cache_path: Path) -> dict:
    if cache_path.exists():
        return json.loads(cache_path.read_text(encoding="utf-8"))
    last_error = None
    for attempt in range(5):
        try:
            response = requests.get(url, params=params, timeout=120)
            response.raise_for_status()
            payload = response.json()
            if payload.get("error"):
                raise RuntimeError(payload.get("reason", "unknown API error"))
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            cache_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
            return payload
        except (requests.RequestException, RuntimeError, ValueError) as exc:
            last_error = exc
            if attempt < 4:
                time.sleep(2 ** attempt)
    raise RuntimeError(f"failed to fetch {url}: {last_error}")


def fetch_city(city: dict) -> tuple[dict, dict]:
    common = {
        "latitude": city["latitude"],
        "longitude": city["longitude"],
        "start_date": "2025-01-01",
        "end_date": "2025-12-31",
        "timezone": "Asia/Shanghai",
        "cell_selection": "nearest",
    }
    weather = get_json(WEATHER_API, {
        **common,
        "hourly": "temperature_2m,relative_humidity_2m,wind_speed_10m,wind_direction_10m,surface_pressure",
        "wind_speed_unit": "ms",
        "models": "era5",
        "elevation": "nan",
    }, CACHE_DIR / f"{city['city_id']}-era5.json")
    air = get_json(AIR_API, {
        **common,
        "hourly": "pm2_5,pm10",
        "domains": "cams_global",
    }, CACHE_DIR / f"{city['city_id']}-cams-global.json")
    return weather, air


def by_month(hourly: dict, fields: tuple[str, ...]) -> dict[int, dict[str, list[float]]]:
    grouped: dict[int, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    times = hourly.get("time", [])
    for index, stamp in enumerate(times):
        month = datetime.fromisoformat(stamp).month
        for field in fields:
            values = hourly.get(field, [])
            value = values[index] if index < len(values) else None
            if isinstance(value, (int, float)) and math.isfinite(float(value)):
                grouped[month][field].append(float(value))
    return grouped


def mean(values: list[float], label: str) -> float:
    if not values:
        raise ValueError(f"no values for {label}")
    return sum(values) / len(values)


def vector_wind(speed: list[float], direction: list[float]) -> tuple[float, float]:
    pairs = [(s, d) for s, d in zip(speed, direction) if math.isfinite(s) and math.isfinite(d)]
    if not pairs:
        raise ValueError("no wind pairs")
    u = sum(-s * math.sin(math.radians(d)) for s, d in pairs) / len(pairs)
    v = sum(-s * math.cos(math.radians(d)) for s, d in pairs) / len(pairs)
    return mean([s for s, _ in pairs], "wind speed"), math.degrees(math.atan2(-u, -v)) % 360


def build() -> None:
    cities = json.loads(CITY_FILE.read_text(encoding="utf-8"))["records"]
    records = []
    weather_fields = ("temperature_2m", "relative_humidity_2m", "wind_speed_10m", "wind_direction_10m", "surface_pressure")
    air_fields = ("pm2_5", "pm10")

    for index, city in enumerate(cities, start=1):
        print(f"[{index:02d}/{len(cities)}] {city['city_name_zh']}", flush=True)
        weather, air = fetch_city(city)
        weather_months = by_month(weather["hourly"], weather_fields)
        air_months = by_month(air["hourly"], air_fields)
        for month in range(1, 13):
            expected = calendar.monthrange(2025, month)[1] * 24
            w = weather_months[month]
            a = air_months[month]
            wind_speed, wind_dir = vector_wind(w["wind_speed_10m"], w["wind_direction_10m"])
            counts = [len(w[field]) for field in weather_fields] + [len(a[field]) for field in air_fields]
            coverage = min(counts) / expected * 100
            records.append({
                "city_id": city["city_id"],
                "city_name_zh": city["city_name_zh"],
                "province_name_zh": city["province_name_zh"],
                "display_order": city["display_order"],
                "terrain_zone": city["terrain_zone"],
                "climate_zone": city["climate_zone"],
                "year": 2025,
                "month": month,
                "timezone": "Asia/Shanghai",
                "temp_mean_c": round(mean(w["temperature_2m"], "temperature"), 2),
                "rh_mean_pct": round(mean(w["relative_humidity_2m"], "RH"), 2),
                "pm25_mean_ug_m3": round(mean(a["pm2_5"], "PM2.5"), 2),
                "pm10_mean_ug_m3": round(mean(a["pm10"], "PM10"), 2),
                "wind_speed_mean_m_s": round(wind_speed, 2),
                "wind_dir_vector_deg": round(wind_dir, 1),
                "pressure_mean_hpa": round(mean(w["surface_pressure"], "surface pressure"), 2),
                "coverage_pct": round(coverage, 2),
                "data_kind": "mixed_model_archive",
                "weather_data_kind": "reanalysis",
                "air_quality_data_kind": "forecast_archive",
                "quality_flag": "model_archive",
                "source_label": "Open-Meteo ERA5再分析 + CAMS Global预报归档",
                "source_refs": [WEATHER_DOCS, AIR_DOCS, CAMS_SOURCE],
            })

    payload = {
        "schema_version": "1.0.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "data_kind": "mixed_model_archive",
        "city_scope": "16 representative cities across Chinese terrain and climate zones",
        "temporal_aggregation": "arithmetic monthly mean from hourly values; wind direction from mean hourly vector",
        "source_disclosure": "ERA5 weather is reanalysis; CAMS Global PM is archived forecast, not EAC4 and not station observation",
        "records": records,
    }
    OUTPUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUTPUT.relative_to(REPO_ROOT)} with {len(records)} records")


if __name__ == "__main__":
    build()
