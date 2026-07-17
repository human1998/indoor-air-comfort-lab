#!/usr/bin/env python3
"""Build and validate the minimal bilibili Toy upload ZIP."""

from __future__ import annotations

import argparse
import shutil
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
ENTRY = ROOT / "index.html"
COVERS = ROOT / "assets/images/bilibili-toy"
DEFAULT_OUTPUT = ROOT / "dist/bilibili-toy"
MAX_ZIP_BYTES = 20 * 1024 * 1024


def validate_html(text: str) -> None:
    forbidden = ("/Users/", "/Volumes/", "file://", "localhost:")
    found = [token for token in forbidden if token in text]
    if found:
        raise ValueError(f"entry contains local-only paths: {found}")
    for required in ("<meta name=\"viewport\"", "initializeHomeLab", "initializeToyBridge"):
        if required not in text:
            raise ValueError(f"entry is missing required marker: {required}")


def build(output_root: Path) -> Path:
    html = ENTRY.read_text(encoding="utf-8")
    validate_html(html)
    staging = output_root / "indoor-air-comfort-lab"
    if staging.exists():
        shutil.rmtree(staging)
    (staging / "images").mkdir(parents=True)
    shutil.copy2(ENTRY, staging / "index.html")
    for name in ("cover-16x9.png", "cover-4x3.png", "cover-3x4.png"):
        source = COVERS / name
        if not source.is_file():
            raise FileNotFoundError(source)
        shutil.copy2(source, staging / "images" / name)

    archive = output_root / "indoor-air-comfort-lab-v4.0-alpha.zip"
    if archive.exists():
        archive.unlink()
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as bundle:
        for path in sorted(staging.rglob("*")):
            if path.is_file():
                bundle.write(path, path.relative_to(staging).as_posix())

    with zipfile.ZipFile(archive) as bundle:
        names = bundle.namelist()
        if "index.html" not in names:
            raise ValueError("ZIP root does not contain index.html")
        if any(name.startswith("/") or ".." in Path(name).parts for name in names):
            raise ValueError("ZIP contains an unsafe path")
        if bundle.read("index.html") != ENTRY.read_bytes():
            raise ValueError("ZIP entry differs from repository index.html")
    if archive.stat().st_size >= MAX_ZIP_BYTES:
        raise ValueError(f"ZIP exceeds 20 MiB: {archive.stat().st_size}")
    return archive


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    archive = build(args.output.resolve())
    print(f"Toy ZIP: {archive}")
    print(f"Size: {archive.stat().st_size / 1024 / 1024:.2f} MiB")
    with zipfile.ZipFile(archive) as bundle:
        for item in bundle.infolist():
            print(f"  {item.filename} ({item.file_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
