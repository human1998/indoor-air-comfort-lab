#!/usr/bin/env python3
"""Embed source modules into the standalone HTML release entry points."""

from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
TARGETS = (ROOT / "index.html", ROOT / "web/latest/v2.0-alpha.html")
MODULES = (
    (ROOT / "src/platform/toy-bridge.js", "/* BEGIN TOY BRIDGE BUNDLE */", "/* END TOY BRIDGE BUNDLE */"),
    (ROOT / "src/app/home-lab.js", "/* BEGIN HOME LAB BUNDLE */", "/* END HOME LAB BUNDLE */"),
)


def replace_bundle(document: str, source: str, begin: str, end: str) -> str:
    if "</script" in source.lower():
        raise ValueError("Embedded JavaScript must not contain a closing script tag")
    start = document.find(begin)
    finish = document.find(end)
    if start < 0 or finish < 0 or finish <= start:
        raise ValueError(f"Missing or invalid bundle markers: {begin}")
    start += len(begin)
    return document[:start] + "\n" + source.rstrip() + "\n" + document[finish:]


def main() -> None:
    document = TARGETS[0].read_text(encoding="utf-8")
    for source_path, begin, end in MODULES:
        document = replace_bundle(document, source_path.read_text(encoding="utf-8"), begin, end)
    for target in TARGETS:
        target.write_text(document, encoding="utf-8")
        print(f"embedded modules -> {target.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
