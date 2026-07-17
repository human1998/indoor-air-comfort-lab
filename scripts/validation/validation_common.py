"""Shared helpers for the repository's dependency-free validation scripts."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
ACTIVE_HTML = REPO_ROOT / "index.html"
SOURCE_HTML = REPO_ROOT / "web/latest/v2.0-alpha.html"


class ValidationFailure(AssertionError):
    """A validation failure that should produce a non-zero process exit."""


def read_text(path: Path = ACTIVE_HTML) -> str:
    return path.read_text(encoding="utf-8")


def sha1(path: Path) -> str:
    return hashlib.sha1(path.read_bytes()).hexdigest()


def load_json(path: Path):
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValidationFailure(message)


def extract_function(source: str, name: str) -> str:
    match = re.search(rf"function\s+{re.escape(name)}\s*\([^)]*\)\s*\{{", source)
    if not match:
        raise ValidationFailure(f"function not found: {name}")

    start = match.start()
    cursor = match.end() - 1
    depth = 0
    quote = None
    escaped = False

    while cursor < len(source):
        char = source[cursor]
        if quote:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
        elif char in ("'", '"', "`"):
            quote = char
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return source[start : cursor + 1]
        cursor += 1

    raise ValidationFailure(f"unterminated function: {name}")


def run_checks(title: str, checks) -> int:
    failures = []
    print(f"\n[{title}]")
    for label, check in checks:
        try:
            check()
            print(f"  PASS  {label}")
        except (ValidationFailure, AssertionError, KeyError, TypeError, ValueError) as exc:
            failures.append((label, str(exc)))
            print(f"  FAIL  {label}: {exc}")
    print(f"  RESULT: {len(checks) - len(failures)}/{len(checks)} passed")
    return 1 if failures else 0
