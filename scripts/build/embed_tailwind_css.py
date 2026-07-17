#!/usr/bin/env python3
"""Compile Tailwind utilities and embed them so the delivered app has no CSS runtime dependency."""

import re
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
INPUT = Path(__file__).with_name("tailwind-input.css")
TARGETS = (ROOT / "index.html", ROOT / "web/latest/v2.0-alpha.html")
CDN_PATTERN = re.compile(r'\s*<script src="https://cdn\.jsdelivr\.net/npm/@tailwindcss/browser@4"></script>\s*')
STYLE_PATTERN = re.compile(r'\s*<!-- BEGIN GENERATED TAILWIND CSS -->.*?<!-- END GENERATED TAILWIND CSS -->\s*', re.S)


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="indoor-air-tailwind-") as temp_dir:
        output = Path(temp_dir) / "tailwind.css"
        scan_html = Path(temp_dir) / "scan.html"
        scan_html.write_text(STYLE_PATTERN.sub("", TARGETS[0].read_text(encoding="utf-8")), encoding="utf-8")
        subprocess.run(
            [
                "npx", "--yes", "tailwindcss@3.4.17",
                "-i", str(INPUT), "-o", str(output),
                "--content", str(scan_html), "--minify",
            ],
            check=True,
            cwd=ROOT,
            timeout=180,
        )
        css = output.read_text(encoding="utf-8").strip()

    embedded = (
        "\n    <!-- BEGIN GENERATED TAILWIND CSS -->\n"
        f"    <style id=\"tailwind-generated\">{css}</style>\n"
        "    <!-- END GENERATED TAILWIND CSS -->\n"
    )
    for target in TARGETS:
        text = target.read_text(encoding="utf-8")
        if STYLE_PATTERN.search(text):
            updated = STYLE_PATTERN.sub(lambda _: embedded, text, count=1)
        elif CDN_PATTERN.search(text):
            updated = CDN_PATTERN.sub(lambda _: embedded, text, count=1)
        else:
            raise RuntimeError(f"Tailwind runtime tag or generated marker missing in {target}")
        target.write_text(updated, encoding="utf-8")
        print(f"embedded Tailwind CSS in {target.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
