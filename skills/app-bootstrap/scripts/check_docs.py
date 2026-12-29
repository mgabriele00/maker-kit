#!/usr/bin/env python3
"""Cross-check a maker-kit project's documentation.

Usage: python3 check_docs.py [--root <dir>]

Prints one finding per line as `path:line  rule  detail`. Rules:
  link         relative Markdown link to a file that does not exist
  br           BR-xx or BR-xx.y cited but not defined in docs/DOMAIN_RULES.md
  adr          ADR-nnnn cited but no docs/adr/nnnn-*.md
  task         INDEX row problems: id mismatch, unknown or cyclic dependency, size other than
               S/M/L, no size on a task that is not done, a component that is not in
               .maker-kit/stack/stack.json (or none, when the project has several)
  placeholder  template placeholder {{NAME}} left in a file
  fill         `<!-- fill` guidance or a template token (`<App name>`, `<root collection>`,
               `<locale>`, `<engine>`) left in a document, code fences included

Exit codes: 0 clean, 1 findings, 64 bad usage.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

SKIP_DIRS = {".git", ".maker-kit", ".next", "dist", "vendor", "target", ".venv", ".dart_tool", "build", "node_modules", "Pods", ".idea", "coverage"}
PLACEHOLDER_SUFFIXES = {".md", ".json", ".yml", ".yaml", ".rules", ".dart", ".gradle", ".kts", ".properties"}
PLACEHOLDER_NAMES = {".firebaserc"}

_LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
_BR = re.compile(r"\bBR-(\d+)(?:\.(\d+[a-z]?))?\b")
_BR_HEADING = re.compile(r"^#{2,6}\s+BR-(\d+)\b", re.M)
_BR_ITEM = re.compile(r"\*\*BR-(\d+\.\d+[a-z]?)\*\*")
_ADR = re.compile(r"\bADR-(\d{4})\b")
_PLACEHOLDER = re.compile(r"(?<!\$)\{\{\s*[#^/]?[A-Z][A-Z0-9_]*\s*\}\}")
_FILL = re.compile(r"<!--\s*fill\b|<App name>|<root collection>|<locale>|<engine>")
_ROW = re.compile(r"^\|\s*\[(T-\d+)\]\(([^)]+)\)\s*\|[^|]*\|([^|]*)\|([^|]*)\|")
_TASK_ID = re.compile(r"T-\d+")
_FRONT_ID = re.compile(r"^id:\s*(T-\d+)\s*$", re.M)
_FRONT_SIZE = re.compile(r"^size:[ \t]*(.*?)[ \t]*$", re.M)
_FRONT_COMPONENTS = re.compile(r"^components:[ \t]*\[?([^\]\n]*)\]?[ \t]*$", re.M)
SIZES = {"S", "M", "L"}


@dataclass(frozen=True, order=True)
class Finding:
    path: str
    line: int
    rule: str
    detail: str

    def __str__(self) -> str:
        return f"{self.path}:{self.line}  {self.rule}  {self.detail}"


def _files(root: Path):
    for path in sorted(root.rglob("*")):
        if path.is_file() and not (set(path.relative_to(root).parts[:-1]) & SKIP_DIRS):
            yield path


def _prose_lines(text: str):
    """Yield (line number, line) outside fenced code blocks."""
    fenced = False
    for number, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if not fenced:
            yield number, line


def _defined_rules(root: Path) -> set[str]:
    rules_file = root / "docs" / "DOMAIN_RULES.md"
    if not rules_file.exists():
        return set()
    text = rules_file.read_text()
    defined = {f"BR-{m.group(1)}" for m in _BR_HEADING.finditer(text)}
    defined |= {f"BR-{m.group(1)}" for m in _BR_ITEM.finditer(text)}
    # Two-digit and unpadded spellings are the same rule (BR-1 == BR-01).
    return defined | {_normalise(rule) for rule in defined}


def _normalise(rule: str) -> str:
    head, _, tail = rule[3:].partition(".")
    return f"BR-{int(head):02d}" + (f".{tail}" if tail else "")


def _check_markdown(root: Path, path: Path, text: str, rules: set[str], adrs: set[str]) -> list[Finding]:
    found = []
    relative = str(path.relative_to(root))
    for number, line in _prose_lines(text):
        for match in _LINK.finditer(line):
            target = match.group(1)
            if re.match(r"^[a-z][a-z0-9+.-]*:", target) or target.startswith("#"):
                continue
            file_part = target.split("#", 1)[0]
            if file_part and not (path.parent / file_part).exists():
                found.append(Finding(relative, number, "link", target))
        for match in _BR.finditer(line):
            cited = match.group(0)
            if _normalise(cited) not in rules and cited not in rules:
                found.append(Finding(relative, number, "br", cited))
        for match in _ADR.finditer(line):
            if match.group(1) not in adrs:
                found.append(Finding(relative, number, "adr", match.group(0)))
    for number, line in enumerate(text.splitlines(), 1):
        if _FILL.search(line):
            found.append(Finding(relative, number, "fill", "template guidance left in the document"))
    return found


def _check_placeholders(root: Path, path: Path, text: str) -> list[Finding]:
    if path.suffix not in PLACEHOLDER_SUFFIXES and path.name not in PLACEHOLDER_NAMES:
        return []
    relative = str(path.relative_to(root))
    return [
        Finding(relative, number, "placeholder", match.group(0))
        for number, line in enumerate(text.splitlines(), 1)
        for match in _PLACEHOLDER.finditer(line)
    ]


def _front(text: str, field: re.Pattern) -> str | None:
    """A field of a task file's front matter, None when it is not there."""
    parts = text.split("---", 2)
    if parts[0].strip() or len(parts) < 3:
        return None
    match = field.search(parts[1])
    return match.group(1) if match else None


def _components(root: Path) -> set[str]:
    """The component names of the project's own stack profile (none for a bundled one)."""
    try:
        config = json.loads((root / ".maker-kit" / "stack" / "stack.json").read_text())
        return {c["name"] for c in config["components"]}
    except (OSError, ValueError, KeyError):
        return set()


def _check_tasks(root: Path) -> list[Finding]:
    index = root / "docs" / "tasks" / "INDEX.md"
    if not index.exists():
        return []
    relative = str(index.relative_to(root))
    rows: dict[str, tuple[int, Path, list[str], str]] = {}
    for number, line in enumerate(index.read_text().splitlines(), 1):
        match = _ROW.match(line)
        if match:
            task_id, link, deps, status = match.groups()
            rows[task_id] = (number, index.parent / link, _TASK_ID.findall(deps), status.strip())
    found = []
    known = _components(root)
    for task_id, (number, file, deps, status) in rows.items():
        if file.exists():
            text = file.read_text()
            front = _FRONT_ID.search(text)
            if front and front.group(1) != task_id:
                found.append(Finding(relative, number, "task", f"{task_id} file has id {front.group(1)}"))
            size = _front(text, _FRONT_SIZE)
            if size is None and status != "done":
                found.append(Finding(relative, number, "task", f"{task_id} has no size"))
            elif size is not None and size not in SIZES:
                found.append(Finding(relative, number, "task", f"{task_id} has invalid size {size!r}"))
            listed = _front(text, _FRONT_COMPONENTS)
            names = set(re.findall(r"[a-z0-9-]+", listed or ""))
            for name in sorted(names - known) if known else []:
                found.append(Finding(relative, number, "task", f"{task_id} names unknown component {name}"))
            if len(known) > 1 and not names and status != "done":
                found.append(Finding(relative, number, "task", f"{task_id} names no component"))
        for dep in deps:
            if dep not in rows:
                found.append(Finding(relative, number, "task", f"{task_id} depends on unknown {dep}"))
    found += _cycles(relative, rows)
    return found


def _cycles(relative: str, rows: dict) -> list[Finding]:
    state: dict[str, int] = {}
    found = []

    def visit(task_id: str, stack: list[str]) -> None:
        state[task_id] = 1
        for dep in rows[task_id][2]:
            if dep not in rows:
                continue
            if state.get(dep) == 1:
                cycle = stack[stack.index(dep):] + [dep] if dep in stack else [task_id, dep]
                found.append(Finding(relative, rows[dep][0], "task", "dependency cycle " + " -> ".join(cycle)))
            elif dep not in state:
                visit(dep, stack + [dep])
        state[task_id] = 2

    for task_id in rows:
        if task_id not in state:
            visit(task_id, [task_id])
    return found


def check(root: Path) -> list[Finding]:
    """Return every finding under `root`, sorted."""
    rules = _defined_rules(root)
    adr_dir = root / "docs" / "adr"
    adrs = {p.name[:4] for p in adr_dir.glob("[0-9][0-9][0-9][0-9]-*.md")} if adr_dir.exists() else set()
    found = []
    for path in _files(root):
        try:
            text = path.read_text()
        except (UnicodeDecodeError, OSError):
            continue
        if path.suffix == ".md":
            found += _check_markdown(root, path, text, rules, adrs)
        found += _check_placeholders(root, path, text)
    found += _check_tasks(root)
    return sorted(set(found))


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=Path("."))
    try:
        args = parser.parse_args(argv)
    except SystemExit:
        return 64
    if not args.root.is_dir():
        print(f"check_docs: {args.root} is not a directory", file=sys.stderr)
        return 64
    findings = check(args.root.resolve())
    for finding in findings:
        print(finding)
    print(f"check_docs: {len(findings)} finding(s)", file=sys.stderr)
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
