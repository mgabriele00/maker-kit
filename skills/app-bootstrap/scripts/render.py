#!/usr/bin/env python3
"""Render maker-kit's templates, completed by a stack profile, into a project.

Usage:
  python3 render.py --kind generic|guided --state <.maker-kit.json> --out <dir>
                    [--only <path>] [--skip-existing | --force | --incoming <dir>]

`generic` files are exact; `guided` files are skeletons whose fill markers the
bootstrap completes. Both come from two folders: the core templates
(`../templates/<kind>`) and the stack profile. The profile is `.maker-kit/stack` next
to the state file when it exists, otherwise `<plugin>/stacks/<stack>`, where `<stack>`
is the state's "stack" (DEFAULT_STACK when missing: projects made before profiles). A path that is in both is taken from the profile.

A stack profile also holds `fragments/<name>.md`, the passages the core templates
include, and `vars.json`, the formats of its vars and the vars its flags require.

Template syntax:
  {{> name}}               replaced by the profile's fragment (alone on a line: the
                           whole fragment; inside a line: without its final newline)
  {{NAME}}                 replaced by vars[NAME] from the state file
  {{#FLAG}}...{{/FLAG}}    kept when flags[FLAG] is true, removed otherwise
  {{^FLAG}}...{{/FLAG}}    kept when flags[FLAG] is false
  ${{ ... }}               GitHub Actions expression, left untouched

A file whose name ends in `.tmpl` loses the suffix. Vars are validated first
(formats of known names; an empty value used by a rendered file is an error).
Every target is checked before anything is written: an existing file stops the
run, unless --skip-existing (render only missing files, list the skipped ones)
--incoming (write the new version of an existing file under <dir>, to be merged by
hand) or --force (overwrite; only on the owner's explicit request).

Exit codes: 0 ok, 1 render error, 64 bad usage.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parents[3]
TEMPLATES = Path(__file__).resolve().parent.parent / "templates"
STACKS = PLUGIN_ROOT / "stacks"
DEFAULT_STACK = "flutter-firebase"
KINDS = ("generic", "guided")
# Values of the vars and flags that older state files do not have.
DEFAULT_VARS = {"BRANCH": "main", "BASE_BRANCH": "main"}
DEFAULT_FLAGS = {"PR": False, "ADOPTED": False}

_INCLUDE = re.compile(r"(?<!\$)\{\{> ([a-z][a-z0-9-]*)\}\}")
_BLOCK = re.compile(r"(?<!\$)\{\{([#^])([A-Z][A-Z0-9_]*)\}\}(.*?)\{\{/\2\}\}\n?", re.S)
_VAR = re.compile(r"(?<!\$)\{\{([A-Z][A-Z0-9_]*)\}\}")
_ANY_TAG = re.compile(r"(?<!\$)\{\{[^}]*\}\}")


class RenderError(Exception):
    """A template cannot be rendered with the given vars and flags."""


# Formats of the vars every project has; a profile adds its own in vars.json.
CORE_FORMATS = {
    "GITHUB_REPO": (r"^[A-Za-z0-9-]+/[A-Za-z0-9._-]+$", "owner/name"),
    "BRANCH": (r"^[A-Za-z0-9][A-Za-z0-9._/-]*$", "a branch name"),
    "BASE_BRANCH": (r"^[A-Za-z0-9][A-Za-z0-9._/-]*$", "a branch name"),
}


@dataclass(frozen=True)
class Stack:
    """A stack profile: `stacks/<name>/`."""

    root: Path
    formats: dict
    requires: dict
    fragments: dict


def load_stack(name: str, stacks: Path = STACKS, project: Path | None = None) -> Stack:
    """Load the project's own profile, or the bundled one called `name`."""
    own = project / ".maker-kit" / "stack" if project else None
    root = own if own and own.is_dir() else stacks / name
    if root != own and not (re.match(r"^[a-z0-9][a-z0-9-]*$", name) and root.is_dir()):
        known = ", ".join(sorted(p.name for p in stacks.iterdir() if p.is_dir()))
        raise RenderError(f"unknown stack {name!r} (known: {known})")
    spec = json.loads((root / "vars.json").read_text())
    fragments = {p.stem: p.read_text() for p in (root / "fragments").glob("*.md")}
    return Stack(root, spec.get("formats", {}), spec.get("requires", {}), fragments)


def validate_vars(vars: dict, flags: dict, stack: Stack | None = None) -> list[str]:
    """Return `NAME: problem` for each var with a bad format (empty values are checked when used)."""
    problems = []
    for flag, names in (stack.requires if stack else {}).items():
        problems += [f"{n}: required when flags.{flag} is true" for n in names if flags.get(flag) and not vars.get(n)]
    for name, (pattern, meaning) in {**CORE_FORMATS, **(stack.formats if stack else {})}.items():
        value = str(vars.get(name, ""))
        if value and not re.match(pattern, value):
            problems.append(f"{name}: {value!r} is not {meaning}")
    return problems


def include_fragments(text: str, fragments: dict) -> str:
    """Replace each `{{> name}}` with the profile's fragment."""

    def include(match: re.Match) -> str:
        name = match.group(1)
        if name not in fragments:
            raise RenderError(f"the stack profile has no fragment {name!r}")
        return fragments[name].removesuffix("\n")

    return _INCLUDE.sub(include, text)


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
        if str(vars[name]) == "":
            raise RenderError(f"empty value for {{{{{name}}}}}")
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


def render_tree(
    folders: list[Path],
    out: Path,
    vars: dict,
    flags: dict,
    stack: Stack | None = None,
    only: str | None = None,
    force: bool = False,
    skip_existing: bool = False,
    incoming: Path | None = None,
) -> list[Path]:
    """Render every file under `folders` into `out` (a later folder wins); return the written paths."""
    vars = {**DEFAULT_VARS, **vars}
    flags = {**DEFAULT_FLAGS, **flags, "OWN_BRANCH": vars["BRANCH"] != vars["BASE_BRANCH"]}
    problems = validate_vars(vars, flags, stack)
    if problems:
        raise RenderError("invalid vars: " + "; ".join(problems))
    sources = {}
    for folder in folders:
        for path in folder.rglob("*"):
            if path.is_file() and path.name != ".DS_Store":
                sources[_target(folder, path, out)] = path
    if only is not None:
        sources = {target: path for target, path in sources.items() if target == out / only}
        if not sources:
            raise RenderError(f"no template renders {only}")
    planned = []
    for target, source in sorted(sources.items()):
        if target.exists() and skip_existing:
            print(f"skipped (exists): {target}", file=sys.stderr)
            continue
        if target.exists() and incoming is not None:
            print(f"to merge: {target}", file=sys.stderr)
            target = incoming / target.relative_to(out)
        elif target.exists() and not force:
            raise RenderError(f"{target} exists (use --skip-existing on resume, --force only on the owner's request)")
        try:
            content = render_text(include_fragments(source.read_text(), stack.fragments if stack else {}), vars, flags)
        except RenderError as error:
            raise RenderError(f"{source}: {error}") from error
        planned.append((target, content))
    for target, content in planned:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content)
    return [target for target, _ in planned]


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--kind", required=True, choices=KINDS)
    parser.add_argument("--state", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--only", metavar="PATH", help="render this one file, given by its path in the project")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--force", action="store_true")
    mode.add_argument("--skip-existing", action="store_true")
    mode.add_argument("--incoming", type=Path, metavar="DIR")
    try:
        args = parser.parse_args(argv)
    except SystemExit:
        return 64
    try:
        state = json.loads(args.state.read_text())
        stack = load_stack(state.get("stack") or DEFAULT_STACK, project=args.state.parent)
        written = render_tree(
            [TEMPLATES / args.kind, stack.root / args.kind], args.out, state.get("vars", {}), state.get("flags", {}),
            stack=stack, only=args.only, force=args.force, skip_existing=args.skip_existing, incoming=args.incoming,
        )
    except (OSError, json.JSONDecodeError, RenderError) as error:
        print(f"render: {error}", file=sys.stderr)
        return 1
    for path in written:
        print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
