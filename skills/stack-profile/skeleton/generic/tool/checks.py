#!/usr/bin/env python3
"""Run this project's checks, component by component.

Usage:
  python3 tool/checks.py                    every check of every component
  python3 tool/checks.py --base <commit>    only what changed since <commit> (uncommitted work included)
  python3 tool/checks.py --component <name> one component (repeatable)
  python3 tool/checks.py --prepare          only the preparation: install, code generation
  python3 tool/checks.py --list             print what would run, run nothing
  python3 tool/checks.py --matrix           print the components that exist, as JSON (for CI)

Commands come from `.maker-kit/stack/stack.json`. A component is skipped until its
manifest exists (before its scaffold task). A check with `allow` has errors that
were there before: it passes while it finds no others. `project` is the name of the checks that
need several components together: they run last, from the repository root, once every
component exists. Output goes to log files; for a failing
command the end of the log is printed. When everything passes the logs are deleted.

Exit codes: 0 all passed, 1 a command failed, 64 bad usage.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

CONFIG = Path(".maker-kit/stack/stack.json")
TAIL_LINES = 40
TIMEOUT = 1800
PROJECT = "project"


def is_document(path: str) -> bool:
    """Documents never need a component's checks."""
    return path.startswith("docs/") or path.endswith(".md")


def owner(path: str, components: list[dict]) -> str | None:
    """The component whose folder holds `path` (the deepest one wins)."""
    best = None
    for component in components:
        folder = component["path"].strip("/")
        if folder in ("", ".") or path == folder or path.startswith(folder + "/"):
            depth = 0 if folder in ("", ".") else len(folder)
            if best is None or depth > best[0]:
                best = (depth, component["name"])
    return best[1] if best else None


def affected(paths: list[str], config: dict) -> set[str]:
    """Components to check for a change: those touched, those on either side of a changed
    contract and, in cascade, those that use them."""
    components = config["components"]
    names = {c["name"] for c in components}
    touched: set[str] = set()
    for path in paths:
        if is_document(path):
            continue
        parties = [
            {contract["provider"], *contract.get("used_by", [])}
            for contract in config.get("contracts", [])
            if path == contract["path"] or path.startswith(contract["path"].rstrip("/") + "/")
        ]
        if parties:
            touched |= set().union(*parties)
            continue
        name = owner(path, components)
        if name is None or path.startswith(".maker-kit/"):
            return names  # shared files: anything may depend on them
        touched.add(name)
    while True:
        more = {c["name"] for c in components if touched & set(c.get("uses", []))} - touched
        if not more:
            return touched
        touched |= more


def changed_paths(root: Path, base: str) -> list[str]:
    """Paths changed since `base`, uncommitted and new files included."""
    out = []
    for command in (["git", "diff", "--name-only", "-z", base], ["git", "ls-files", "-z", "--others", "--exclude-standard"]):
        result = subprocess.run(command, cwd=root, capture_output=True, text=True)
        if result.returncode:
            raise SystemExit(f"checks: {result.stderr.strip()}")
        out += [p for p in result.stdout.split("\0") if p]
    return out


def run(command: str, cwd: Path, log: Path, timeout: int = TIMEOUT) -> tuple[bool, float]:
    """Run one shell command with its output in `log`; return (passed, seconds)."""
    start = time.monotonic()
    with log.open("w") as stream:
        process = subprocess.Popen(
            ["bash", "-c", command], cwd=cwd, stdin=subprocess.DEVNULL, stdout=stream,
            stderr=subprocess.STDOUT, start_new_session=True,
        )
        try:
            code = process.wait(timeout)
        except BaseException as error:
            os.killpg(process.pid, signal.SIGTERM)  # the whole group: servers it started too
            try:
                process.wait(10)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
            if not isinstance(error, subprocess.TimeoutExpired):
                raise
            stream.write(f"\ntimed out after {timeout} s\n")
            code = 1
    return code == 0, time.monotonic() - start


def exists(component: dict, root: Path) -> bool:
    """Whether the scaffold of `component` is there."""
    return (root / component["path"] / component["manifest"]).exists()


def available(config: dict, root: Path) -> list[str]:
    """What can be checked now: the components that exist, then the project as a whole."""
    names = [c["name"] for c in config["components"] if exists(c, root)]
    if config.get("checks") and len(names) == len(config["components"]):
        names.append(PROJECT)
    return names


def selected(checks: list[dict], paths: list[str] | None):
    """The checks to run: one with `when` runs only for a change under those paths."""
    for check in checks:
        when = check.get("when")
        if not when or paths is None or any(p.startswith(tuple(when)) for p in paths):
            yield check


def judge(check: dict, passed: bool, output: str) -> tuple[bool, str]:
    """(passed, note) once the errors that were already there are taken into account.

    `allow.pattern` finds one error per line of the output. Either `known` lists the
    accepted ones (the first group of the pattern, or the whole match) or `max` is
    how many there may be. A failure without any such line is a failure.
    """
    allow = check.get("allow")
    if passed or not allow:
        return passed, "remove its `allow`: nothing is left to accept" if allow else ""
    plain = re.sub(r"\x1b\[[0-9;]*m", "", output)
    found = [m.group(1) if m.groups() else m.group(0) for m in re.finditer(allow["pattern"], plain, re.M)]
    if not found:
        return False, "failed without any known error"
    if "known" in allow:
        new = sorted(set(found) - set(allow["known"]))
        gone = set(allow["known"]) - set(found)
        if new:
            return False, "new errors: " + ", ".join(new[:10])
        return True, f"{len(set(found))} known errors" + (f", {len(gone)} fixed: remove them from `allow`" if gone else "")
    if len(found) > allow["max"]:
        return False, f"{len(found)} errors, {allow['max']} were there before"
    return True, f"{len(found)} known errors" + (f": lower `max` to {len(found)}" if len(found) < allow["max"] else "")


def plan(config: dict, root: Path, names: set[str], prepare_only: bool, paths: list[str] | None):
    """Yield (component, step name, command, folder, check) in order."""
    together = PROJECT in names and PROJECT in available(config, root)
    for component in config["components"]:
        folder = root / component["path"]
        chosen = component["name"] in names
        if not exists(component, root) or not (chosen or together):
            continue  # the checks of the whole project need every component prepared
        for command in component.get("prepare", []):
            yield component["name"], "prepare", command, folder, {}
        if prepare_only or not chosen:
            continue
        for check in selected(component.get("checks", []), paths):
            yield component["name"], check["name"], check["run"], folder, check
    if together and not prepare_only:
        for check in selected(config["checks"], paths):
            yield PROJECT, check["name"], check["run"], root, check


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base")
    parser.add_argument("--component", action="append")
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--matrix", action="store_true")
    parser.add_argument("--root", type=Path, default=Path("."))
    try:
        args = parser.parse_args(argv)
    except SystemExit as stop:
        return 64 if stop.code else 0
    config = json.loads((args.root / CONFIG).read_text())
    if args.matrix:
        print(json.dumps(available(config, args.root)))
        return 0
    names = {c["name"] for c in config["components"]} | {PROJECT}
    paths = None
    if args.component:
        unknown = set(args.component) - names
        if unknown:
            print(f"checks: unknown component {', '.join(sorted(unknown))}", file=sys.stderr)
            return 64
        names = set(args.component)
    elif args.base:
        paths = changed_paths(args.root, args.base)
        names = affected(paths, config)
        if names:
            names.add(PROJECT)
    steps = list(plan(config, args.root, names, args.prepare, paths))
    if args.list:
        for component, name, command, folder, _ in steps:
            print(f"{component}  {name}  ({folder}) {command}")
        return 0
    logs = Path(tempfile.mkdtemp(prefix="checks-"))
    broken: set[str] = set()
    failed = 0
    for number, (component, name, command, folder, check) in enumerate(steps, 1):
        if component in broken or (component == PROJECT and broken):
            continue  # its preparation failed: the checks would only repeat the error
        log = logs / f"{number:02d}-{component}-{name.replace('/', '-').replace(' ', '-')}.log"
        passed, seconds = run(command, folder, log)
        passed, note = judge(check, passed, log.read_text(errors="replace"))
        print(f"{'ok  ' if passed else 'FAIL'} {component} · {name} · {seconds:.0f} s{' · ' + note if note else ''}", flush=True)
        if not passed:
            failed += 1
            if name == "prepare":
                broken.add(component)
            print(f"     {command}\n     log: {log}")
            print("\n".join(log.read_text(errors="replace").splitlines()[-TAIL_LINES:]))
    if not failed:
        shutil.rmtree(logs, ignore_errors=True)
    print(f"checks: {len(steps)} step(s), {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
