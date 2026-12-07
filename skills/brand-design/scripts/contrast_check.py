#!/usr/bin/env python3
"""Check WCAG AA contrast of the colour token table in a UI_UX.md.

Usage: python3 contrast_check.py <path/to/UI_UX.md>

Reads table rows shaped `| role (note) | `#RRGGBB` | `#RRGGBB` |` (light, dark)
and checks, in both themes, every `onX` on `X` and `onSurface` /
`onSurfaceVariant` on `surface`, against 4.5:1.

Exit codes: 0 all pairs pass, 1 failures (printed), 64 bad usage.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

MINIMUM = 4.5
_ROW = re.compile(r"^\|\s*([a-zA-Z]+)[^|]*\|\s*`?(#[0-9A-Fa-f]{6})`?\s*\|\s*`?(#[0-9A-Fa-f]{6})`?\s*\|\s*$")


def _luminance(hex_colour: str) -> float:
    channels = [int(hex_colour[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(first: str, second: str) -> float:
    """WCAG 2.x contrast ratio of two `#RRGGBB` colours."""
    a, b = sorted((_luminance(first), _luminance(second)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def _pairs(roles: dict) -> list[tuple[str, str]]:
    pairs = []
    for role in roles:
        if role.startswith("on") and len(role) > 2:
            base = role[2].lower() + role[3:]
            if base in roles:
                pairs.append((role, base))
    if "surface" in roles and "onSurfaceVariant" in roles:
        pairs.append(("onSurfaceVariant", "surface"))
    return pairs


def check_tables(markdown: str) -> list[str]:
    """Return one message per pair below 4.5:1 (empty when all pass)."""
    roles: dict[str, tuple[str, str]] = {}
    for line in markdown.splitlines():
        match = _ROW.match(line.strip())
        if match:
            roles.setdefault(match.group(1), (match.group(2), match.group(3)))
    if not roles:
        return ["no colour token table found"]
    failures = []
    for foreground, background in _pairs(roles):
        for index, theme in enumerate(("light", "dark")):
            ratio = contrast(roles[foreground][index], roles[background][index])
            if ratio < MINIMUM:
                failures.append(
                    f"{theme}: {foreground} on {background} "
                    f"{roles[foreground][index]} / {roles[background][index]} = {ratio:.2f}:1 (< {MINIMUM})"
                )
    return failures


def main(argv: list[str]) -> int:
    if len(argv) != 1 or not Path(argv[0]).is_file():
        print(__doc__.splitlines()[2], file=sys.stderr)
        return 64
    failures = check_tables(Path(argv[0]).read_text())
    for failure in failures:
        print(failure)
    if not failures:
        print("contrast_check: all pairs pass AA")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
