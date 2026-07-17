#!/usr/bin/env python3
"""Download official ERA5/EAC4 monthly fields and build the 2025 city bundle.

The two Copernicus stores require a free personal access token and acceptance of
their dataset licences. Put the token in COPERNICUS_API_KEY; it is never written
to the repository. `requests` prints the exact request without credentials so
the acquisition scope remains reviewable before any download starts.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import zipfile
from datetime import datetime, timezone
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
CITY_FILE = REPO_ROOT / "data/geography/china-representative-cities.json"
OUTPUT = REPO_ROOT / "data/weather/2025/monthly.json"
RAW_DIR = REPO_ROOT / "data/weather/2025/raw"
MONTHS = [f"{month:02d}" for month in range(1, 13)]
AREA = [47, 74, 17, 128]  # north, west, south, east; representative-city envelope plus margin

CDS_URL = "https://cds.climate.copernicus.eu/api"
ADS_URL = "https://ads.atmosphere.copernicus.eu/api"
ERA5_DATASET = "reanalysis-era5-single-levels-monthly-means"
EAC4_DATASET = "cams-global-reanalysis-eac4-monthly"
ERA5_URL = "https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels-monthly-means"
EAC4_URL = "https://ads.atmosphere.copernicus.eu/datasets/cams-global-reanalysis-eac4-monthly"

ERA5_REQUEST = {
    "product_type": ["monthly_averaged_reanalysis"],
    "variable": [
        "2m_dewpoint_temperature",
        "2m_temperature",
        "10m_u_component_of_wind",
        "10m_v_component_of_wind",
        "surface_pressure",
    ],
    "year": ["2025"],
    "month": MONTHS,
    "time": ["00:00"],
    "area": AREA,
    "data_format": "netcdf",
    "download_format": "unarchived",
}


def eac4_request(variable: str) -> dict:
    return {
        "variable": [variable],
        "year": ["2025"],
        "month": MONTHS,
        "product_type": ["monthly_mean"],
        "area": AREA,
        "data_format": "netcdf",
    }


def print_requests() -> None:
    print(json.dumps({
        "era5": {"store": CDS_URL, "dataset": ERA5_DATASET, "request": ERA5_REQUEST},
        "eac4_pm25": {"store": ADS_URL, "dataset": EAC4_DATASET, "request": eac4_request("particulate_matter_2.5um")},
        "eac4_pm10": {"store": ADS_URL, "dataset": EAC4_DATASET, "request": eac4_request("particulate_matter_10um")},
    }, ensure_ascii=False, indent=2))


def download() -> None:
    try:
        import cdsapi
    except ImportError as exc:
        raise SystemExit("缺少 cdsapi；请先运行 python3 -m pip install -r scripts/build/requirements-weather.txt") from exc

    key = os.environ.get("COPERNICUS_API_KEY", "").strip()
    if not key:
        raise SystemExit(
            "未设置 COPERNICUS_API_KEY。请在 CDS/ADS 接受 ERA5 与 EAC4 许可后，"
            "按官方 API 页面设置个人令牌；脚本不会保存令牌。"
        )

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    cds = cdsapi.Client(url=CDS_URL, key=key, quiet=False)
    ads = cdsapi.Client(url=ADS_URL, key=key, quiet=False)
    cds.retrieve(ERA5_DATASET, ERA5_REQUEST, str(RAW_DIR / "era5-2025.nc"))
    ads.retrieve(EAC4_DATASET, eac4_request("particulate_matter_2.5um"), str(RAW_DIR / "eac4-pm25-2025.nc"))
    ads.retrieve(EAC4_DATASET, eac4_request("particulate_matter_10um"), str(RAW_DIR / "eac4-pm10-2025.nc"))


def resolve_variable(dataset, candidates: tuple[str, ...]):
    for name in candidates:
        if name in dataset.data_vars:
            return dataset[name]
    raise KeyError(f"none of {candidates} found; available={list(dataset.data_vars)}")


def open_netcdf_product(path: Path, xr):
    """Open a Data Store NetCDF response whether delivered directly or as ZIP."""
    if not zipfile.is_zipfile(path):
        return xr.open_dataset(path)
    extract_dir = RAW_DIR / "extracted" / path.stem
    extract_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path) as archive:
        members = [name for name in archive.namelist() if name.lower().endswith((".nc", ".netcdf"))]
        if not members:
            raise ValueError(f"no NetCDF member in {path}")
        for name in members:
            target = (extract_dir / name).resolve()
            if not target.is_relative_to(extract_dir.resolve()):
                raise ValueError(f"unsafe archive member: {name}")
            archive.extract(name, extract_dir)
    datasets = [xr.open_dataset(extract_dir / name) for name in members]
    return datasets[0] if len(datasets) == 1 else xr.combine_by_coords(datasets)


def nearest_month_value(field, latitude: float, longitude: float, month: int) -> float:
    lat_name = next(name for name in ("latitude", "lat") if name in field.coords)
    lon_name = next(name for name in ("longitude", "lon") if name in field.coords)
    selected = field.sel({lat_name: latitude, lon_name: longitude}, method="nearest")
    time_name = next((name for name in ("valid_time", "time", "date") if name in selected.coords), None)
    if time_name:
        matching = selected.where(selected[time_name].dt.month == month, drop=True)
        if matching.sizes.get(time_name, 0) == 0:
            raise ValueError(f"month {month} absent from {field.name}")
        selected = matching.mean(time_name)
    while selected.ndim:
        selected = selected.isel({selected.dims[0]: 0})
    value = float(selected.values)
    if not math.isfinite(value):
        raise ValueError(f"non-finite {field.name} at {latitude},{longitude}, month {month}")
    return value


def relative_humidity_pct(temp_k: float, dewpoint_k: float) -> float:
    temp_c = temp_k - 273.15
    dewpoint_c = dewpoint_k - 273.15
    rh = 100 * math.exp((17.625 * dewpoint_c) / (243.04 + dewpoint_c) - (17.625 * temp_c) / (243.04 + temp_c))
    return min(100.0, max(0.0, rh))


def build() -> None:
    try:
        import xarray as xr
    except ImportError as exc:
        raise SystemExit("缺少 xarray/netCDF4；请先运行 python3 -m pip install -r scripts/build/requirements-weather.txt") from exc

    files = {
        "era5": RAW_DIR / "era5-2025.nc",
        "pm25": RAW_DIR / "eac4-pm25-2025.nc",
        "pm10": RAW_DIR / "eac4-pm10-2025.nc",
    }
    missing = [str(path) for path in files.values() if not path.exists()]
    if missing:
        raise SystemExit(f"缺少 Copernicus 原始文件：{', '.join(missing)}")

    cities = json.loads(CITY_FILE.read_text(encoding="utf-8"))["records"]
    era5 = open_netcdf_product(files["era5"], xr)
    pm25_ds = open_netcdf_product(files["pm25"], xr)
    pm10_ds = open_netcdf_product(files["pm10"], xr)
    t2m = resolve_variable(era5, ("t2m", "2m_temperature"))
    d2m = resolve_variable(era5, ("d2m", "2m_dewpoint_temperature"))
    u10 = resolve_variable(era5, ("u10", "10m_u_component_of_wind"))
    v10 = resolve_variable(era5, ("v10", "10m_v_component_of_wind"))
    sp = resolve_variable(era5, ("sp", "surface_pressure"))
    pm25 = resolve_variable(pm25_ds, ("pm2p5", "particulate_matter_2_5um", "particulate_matter_2.5um"))
    pm10 = resolve_variable(pm10_ds, ("pm10", "particulate_matter_10um"))

    records = []
    for city in cities:
        lat, lon = city["latitude"], city["longitude"]
        for month in range(1, 13):
            temp_k = nearest_month_value(t2m, lat, lon, month)
            dewpoint_k = nearest_month_value(d2m, lat, lon, month)
            u = nearest_month_value(u10, lat, lon, month)
            v = nearest_month_value(v10, lat, lon, month)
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
                "temp_mean_c": round(temp_k - 273.15, 2),
                "rh_mean_pct": round(relative_humidity_pct(temp_k, dewpoint_k), 2),
                "pm25_mean_ug_m3": round(nearest_month_value(pm25, lat, lon, month) * 1e9, 2),
                "pm10_mean_ug_m3": round(nearest_month_value(pm10, lat, lon, month) * 1e9, 2),
                "wind_speed_mean_m_s": round(math.hypot(u, v), 2),
                "wind_dir_vector_deg": round(math.degrees(math.atan2(-u, -v)) % 360, 1),
                "pressure_mean_hpa": round(nearest_month_value(sp, lat, lon, month) / 100, 2),
                "coverage_pct": 100.0,
                "data_kind": "reanalysis",
                "quality_flag": "reanalysis",
                "source_label": "Copernicus/ECMWF ERA5 + CAMS EAC4 月度再分析",
                "source_refs": [ERA5_URL, EAC4_URL],
            })

    payload = {
        "schema_version": "1.0.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "data_kind": "reanalysis",
        "city_scope": "16 representative cities across Chinese terrain and climate zones",
        "spatial_sampling": "nearest grid cell to frozen administrative city-centre coordinate",
        "records": records,
    }
    OUTPUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    try:
        display_path = OUTPUT.relative_to(REPO_ROOT)
    except ValueError:
        display_path = OUTPUT
    print(f"wrote {display_path} with {len(records)} records")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("print-requests", "download", "build", "all"), nargs="?", default="all")
    args = parser.parse_args()
    if args.action == "print-requests":
        print_requests()
    if args.action in {"download", "all"}:
        download()
    if args.action in {"build", "all"}:
        build()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
