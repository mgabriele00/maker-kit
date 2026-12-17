#!/usr/bin/env python3
"""Turn the minor findings left open by an epic's reviews into cleanup tasks.

Usage: python3 epic_cleanup.py <epic> [--root <dir>]

Run when every task of the epic is `done`. It collects the `[minor]` findings of the last round of
each `docs/reviews/T-xxx.md` (skipping those marked fixed and those about `docs/plans/`) and the
`Follow-up:` lines of each plan, writes task files of at most 25 items and adds them to
`docs/tasks/INDEX.md` under "### Cleanup". An epic gets its cleanup tasks only once.

Prints `CREATED <ids> (<n> items)`, `NONE` (nothing to clean up) or `EXISTS` (already created).
Exit codes: 0 fine, 1 the epic still has open tasks, 64 bad usage.
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from pathlib import Path

MAX_ITEMS = 25

_ROW = re.compile(r"^\|\s*\[(T-(\d+))\]\(([^)]+)\)\s*\|[^|]*\|[^|]*\|\s*([a-z_]+)\s*\|", re.M)
_ROUND = re.compile(r"^## Round \d+.*$", re.M)
_MINOR = re.compile(r"^- (F\d+) \[minor\]\s*(.*)$")
_FIXED = re.compile(r"^(?:→|->|—|–|-|:)?\s*\**fixed\b", re.I)
_FOLLOW_UP = re.compile(r"^- \**(?:Follow-up|Seen, not changed)\b[^:]*:\**\s*(.*)$")
_LINK = re.compile(r"\[([^\]]*)\]\([^)\s]+\)")


def _items(text: str, start: re.Pattern) -> list[re.Match]:
    """Matches of `start` on bullets, each joined with its indented continuation lines."""
    bullets: list[str] = []
    is_open = False
    for line in text.splitlines():
        if line.startswith("- "):
            bullets.append(line.rstrip())
            is_open = True
        elif is_open and line.startswith((" ", "\t")) and line.strip():
            bullets[-1] += " " + line.strip()
        else:
            is_open = False
    return [match for match in map(start.match, bullets) if match]


def _clean(text: str) -> str:
    return _LINK.sub(r"\1", text).strip()


def open_findings(root: Path, task_id: str) -> list[str]:
    """What the reviews and the plan of one task left open, one line each."""
    found = []
    review = root / "docs" / "reviews" / f"{task_id}.md"
    if review.exists():
        last_round = _ROUND.split(review.read_text())[-1]
        for match in _items(last_round, _MINOR):
            text = match.group(2)
            if not _FIXED.match(text) and not text.lstrip("`").startswith("docs/plans/"):
                found.append(f"{task_id} {match.group(1)}: {_clean(text)}")
    plan = root / "docs" / "plans" / f"{task_id}.md"
    if plan.exists():
        found += [f"{task_id} follow-up: {_clean(m.group(1))}" for m in _items(plan.read_text(), _FOLLOW_UP)]
    return found


def _task_file(task_id: str, title: str, epic: str, items: list[str]) -> str:
    listed = "\n".join(f"- [ ] {item}" for item in items)
    return f"""---
id: {task_id}
title: {title}
epic: {epic}
kind: cleanup
milestone: Cleanup
size: S
depends_on: []
rules: []
---

# {task_id} — {title}

**Milestone**: Cleanup · **Size**: S · **Depends on**: none · **Rules**: those cited by the items

## Goal

The minor problems that the reviews of epic {epic} left open are fixed.

## Scope

### In

{listed}

### Out

- New behaviour, refactoring beyond the items, and items that need a product decision.

## Acceptance criteria

- [ ] Every item is fixed, or the Implementation log says why not: already fixed, no longer applies, or `needs owner: <question>`
- [ ] Definition of Done of [WORKFLOW.md](../../WORKFLOW.md#definition-of-done) met

## Tests required

- A test for each item that changes behaviour; none for wording and comments

## Notes

Paths and line numbers date from the review of each task: look at the current code first.
"""


def create(root: Path, epic: str) -> tuple[int, str]:
    """Write the cleanup tasks of `epic`; return (exit code, message)."""
    index = root / "docs" / "tasks" / "INDEX.md"
    if not index.exists():
        return 64, "docs/tasks/INDEX.md not found"
    text = index.read_text()
    heading = re.search(rf"^## Epic {re.escape(epic)}(?![\w-]).*$", text, re.M)
    if not heading:
        return 64, f"epic {epic} not found in INDEX.md"
    following = re.search(r"^## ", text[heading.end():], re.M)
    end = heading.end() + following.start() if following else len(text)
    section = text[heading.end():end]
    if re.search(r"^### Cleanup\s*$", section, re.M):
        return 0, "EXISTS"
    rows = _ROW.findall(section)
    not_done = [task_id for task_id, _, _, status in rows if status != "done"]
    if not rows or not_done:
        return 1, "epic has open tasks: " + (", ".join(not_done) or "no tasks found")

    items = [item for task_id, *_ in rows for item in open_findings(root, task_id)]
    if not items:
        return 0, "NONE"
    count = math.ceil(len(items) / MAX_ITEMS)
    next_id = max(int(number) for _, number, _, _ in _ROW.findall(text)) + 1
    folder = index.parent / epic
    folder.mkdir(parents=True, exist_ok=True)
    table, ids = [], []
    for part in range(count):
        chunk = items[part * len(items) // count:(part + 1) * len(items) // count]
        task_id = f"T-{next_id + part:03d}"
        title = "Cleanup of minor findings" + (f" ({part + 1} of {count})" if count > 1 else "")
        name = f"{task_id}-cleanup-of-minor-findings" + (f"-{part + 1}" if count > 1 else "") + ".md"
        (folder / name).write_text(_task_file(task_id, title, epic, chunk))
        table.append(f"| [{task_id}]({epic}/{name}) | {title} | — | todo | |")
        ids.append(task_id)
    block = (
        "\n\n### Cleanup\n\n| Task | Title | Depends on | Status | Notes |\n|---|---|---|---|---|\n"
        + "\n".join(table) + "\n"
    )
    rest = text[end:]
    index.write_text(text[:end].rstrip() + block + ("\n" + rest if rest else ""))
    return 0, f"CREATED {', '.join(ids)} ({len(items)} items)"


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("epic")
    parser.add_argument("--root", type=Path, default=Path("."))
    try:
        args = parser.parse_args(argv)
    except SystemExit:
        return 64
    code, message = create(args.root.resolve(), args.epic)
    print(message, file=sys.stderr if code else sys.stdout)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
