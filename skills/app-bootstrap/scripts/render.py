#!/usr/bin/env python3
"""Render maker-kit's generic templates into a project.

Usage:
  python3 render.py --templates <dir> --state <.maker-kit.json> --out <dir> [--force]

Template syntax:
  {{NAME}}                 replaced by vars[NAME] from the state file
  {{#FLAG}}...{{/FLAG}}    kept when flags[FLAG] is true, removed otherwise
  {{^FLAG}}...{{/FLAG}}    kept when flags[FLAG] is false
  ${{ ... }}               GitHub Actions expression, left untouched

A file whose name ends in `.tmpl` loses the suffix. Every target is checked
before anything is written: an existing file stops the run unless --force.

Exit codes: 0 ok, 1 render error, 64 bad usage.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

_BLOCK = re.compile(r"(?<!\$)\{\{([#^])([A-Z][A-Z0-9_]*)\}\}(.*?)\{\{/\2\}\}\n?", re.S)
_VAR = re.compile(r"(?<!\$)\{\{([A-Z][A-Z0-9_]*)\}\}")
_ANY_TAG = re.compile(r"(?<!\$)\{\{[^}]*\}\}")


class RenderError(Exception):
    """A template cannot be rendered with the given vars and flags."""


def render_text(text: str, vars: dict, flags: dict) -> str:
    """Render one template string."""

    def block(match: re.Match) -> str:
        kind, flag, body = match.group(1), match.group(2), match.group(3)
        if flag not in flags:
            raise RenderError(f"unknown flag {flag}")
        keep = bool(flags[flag]) if kind == "#" else not flags[flag]
        if body.startswith("\n"):
            body = body[1:]  # opening tag alone on its line
        return render_text(body, vars, flags) if keep else ""

    previous = None
    while previous != text:
        previous = text
        text = _BLOCK.sub(block, text, count=1)

    def var(match: re.Match) -> str:
        name = match.group(1)
        if name not in vars:
            raise RenderError(f"unresolved placeholder {{{{{name}}}}}")
        return str(vars[name])

    text = _VAR.sub(var, text)
    leftover = _ANY_TAG.search(text)
    if leftover:
        raise RenderError(f"unbalanced or malformed tag {leftover.group(0)}")
    return text


def _target(templates: Path, source: Path, out: Path) -> Path:
    relative = source.relative_to(templates)
    if relative.name.endswith(".tmpl"):
        relative = relative.with_name(relative.name[: -len(".tmpl")])
    return out / relative


def render_tree(templates: Path, out: Path, vars: dict, flags: dict, force: bool = False) -> list[Path]:
    """Render every file under `templates` into `out`; return the written paths."""
    sources = sorted(p for p in templates.rglob("*") if p.is_file() and p.name != ".DS_Store")
    planned = []
    for source in sources:
        target = _target(templates, source, out)
        if target.exists() and not force:
            raise RenderError(f"{target} exists (use --force to overwrite)")
        try:
            content = render_text(source.read_text(), vars, flags)
        except RenderError as error:
            raise RenderError(f"{source.relative_to(templates)}: {error}") from error
        planned.append((target, content))
    for target, content in planned:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content)
    return [target for target, _ in planned]


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--templates", required=True, type=Path)
    parser.add_argument("--state", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--force", action="store_true")
    try:
        args = parser.parse_args(argv)
    except SystemExit:
        return 64
    try:
        state = json.loads(args.state.read_text())
        written = render_tree(args.templates, args.out, state.get("vars", {}), state.get("flags", {}), args.force)
    except (OSError, json.JSONDecodeError, RenderError) as error:
        print(f"render: {error}", file=sys.stderr)
        return 1
    for path in written:
        print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
