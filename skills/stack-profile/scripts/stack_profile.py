#!/usr/bin/env python3
"""Create, prove and check the stack profile of a maker-kit project.

Usage (from the project root):
  python3 stack_profile.py init                     copy the skeleton to .maker-kit/stack (existing files are kept)
  python3 stack_profile.py mcp <term> --domain <d>  look a vendor's MCP server up in the official registry
  python3 stack_profile.py prove [--component <n>]  run every command of stack.json in a throwaway folder
  python3 stack_profile.py write                    write .mcp.json (profile) and docs/STACK.md from stack.json
  python3 stack_profile.py check                    report what is missing, unproven or unsafe

`prove` creates the project in a folder of the user's cache, outside the repository,
and deletes it at the end (the logs stay when something failed). It works in this
order for each component: scaffold (from the root), foundation, the files of
`.maker-kit/stack/proof/<component>/`, prepare, generators (their `prove` command),
checks. The files of `proof/project/` are copied to the root first; the checks of the
whole project run last. In a project that existed before maker-kit (`"existing": true`
in stack.json) it starts from a clean clone of the last commit instead: no scaffold,
no foundation, no proof files. The outcome of each command goes to `.maker-kit/stack/proof.json`. A command
counts as proven only while its text is the one that ran.

Exit codes: 0 ok, 1 findings or failed commands, 64 bad usage.
"""

from __future__ import annotations

import argparse
import datetime
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

SKELETON = Path(__file__).resolve().parent.parent / "skeleton"
PROJECT = "project"  # the checks that need several components together
PROFILE = Path(".maker-kit/stack")
REGISTRY = "https://registry.modelcontextprotocol.io/v0.1/servers"
MIN_FREE_GB = 5
REQUIRED = ("outcomes.md", "setup.md", "tasks.md", "build.md", "agents.md", "vars.json", "stack.json")
_NAME = re.compile(r"^[a-z0-9][a-z0-9-]*$")
_FILL = re.compile(r"<!-- fill S:")
_REFERENCE = re.compile(r"^(?:[A-Za-z]+ )?\$\{[A-Z][A-Z0-9_]*\}$")
_SECRET_NAME = re.compile(r"key|token|secret|password|authorization|credential", re.I)
_SECRET_VALUE = re.compile(r"\b(?:sk|pk|sbp|ghp|gho|github_pat|xox[abp]|AKIA|eyJ)[-_A-Za-z0-9.]{12,}")
_PINNED = re.compile(r"(?:@|==)v?\d+(?:\.\d+)+[\w.-]*$|@sha256:[0-9a-f]{64}$|:v?\d+(?:\.\d+)+[\w.-]*$")
_TOO_BROAD = re.compile(r"^(?:Bash|Read|Edit|Write|\*)(?:\(\*?\))?$|^Bash\((?:bash|sh|sudo|curl|wget|rm|docker)\b[ :]?\*?\)$|^mcp__\*")


def _checks_module():
    spec = importlib.util.spec_from_file_location("checks", SKELETON / "generic" / "tool" / "checks.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def commands(config: dict):
    """Yield (component, step, command to prove or None, command as written)."""
    for component in config["components"]:
        name = component["name"]
        for step in ("scaffold", "foundation", "prepare"):
            for command in component.get(step, []):
                yield name, step, command, command
        for generator in component.get("generators", []):
            yield name, "generator", generator.get("prove"), generator["run"]
        for check in component.get("checks", []):
            yield name, "check", check["run"], check["run"]
    for check in config.get("checks", []):
        yield PROJECT, "check", check["run"], check["run"]


def check_allow(item: dict) -> list[str]:
    """Problems of the list of errors a check accepts."""
    allow = item.get("allow")
    if allow is None:
        return []
    label = f"check {item.get('name')!r}: `allow`"
    try:
        re.compile(allow.get("pattern") or "(")
    except re.error:
        return [f"{label} needs a valid `pattern`"]
    problems = [] if allow.get("reason") else [f"{label} needs a `reason`"]
    if isinstance(allow.get("known"), list) == isinstance(allow.get("max"), int):
        problems.append(f"{label} needs either `known` or `max`")
    return problems


def no_looser(now: dict | None, proven: dict | None) -> bool:
    """Whether a check accepts at most the errors it accepted when it was proven."""
    if not now or now == proven:
        return True
    if not proven or now.get("pattern") != proven.get("pattern"):
        return False
    if "known" in now and "known" in proven:
        return set(now["known"]) <= set(proven["known"])
    return "max" in now and "max" in proven and now["max"] <= proven["max"]


def allowances(config: dict) -> dict:
    """What each check accepts, by (component, command)."""
    found = {(PROJECT, c["run"]): c for c in config.get("checks", [])}
    for component in config["components"]:
        found.update({(component["name"], c["run"]): c for c in component.get("checks", [])})
    return found


def check_contracts(config: dict, names: list[str]) -> list[str]:
    """Problems of the contracts between components."""
    problems = []
    covered = set()
    for contract in config.get("contracts", []):
        label = f"contract {contract.get('name')!r}"
        folder = contract.get("path", "")
        if not folder or folder.startswith("/") or ".." in Path(folder).parts:
            problems.append(f"{label}: `path` must be inside the repository")
        if not contract.get("format"):
            problems.append(f"{label}: `format` missing (OpenAPI, protobuf, JSON Schema…)")
        users = contract.get("used_by", [])
        for name in (contract.get("provider"), *users):
            if name not in names:
                problems.append(f"{label}: unknown component {name!r}")
        covered |= {(user, contract.get("provider")) for user in users}
    for component in config.get("components", []):
        for used in component.get("uses", []):
            if (component.get("name"), used) not in covered and used not in component.get("no_contract", {}):
                problems.append(f"component {component.get('name')!r}: uses {used!r} without a contract (or a `no_contract` reason)")
    if len(names) > 1 and not config.get("checks"):
        problems.append("stack.json: several components and no check of the whole project")
    return problems


def under(host: str | None, domains: list[str]) -> bool:
    """Whether `host` is one of `domains` or below it."""
    return bool(host) and any(host == d or host.endswith("." + d) for d in domains)


def check_mcp(service: dict) -> list[str]:
    """Problems of a service's MCP entry: not official, not pinned, or with a secret in it."""
    mcp = service.get("mcp")
    if not mcp:
        return [] if service.get("no_mcp") else ["no `mcp` and no `no_mcp` reason"]
    problems = []
    domains = service.get("domains", [])
    source = urllib.parse.urlsplit(mcp.get("source", ""))
    if source.scheme != "https" or not under(source.hostname, domains):
        problems.append(f"`source` must be an https page on the vendor's domain ({', '.join(domains) or 'none given'})")
    server = mcp.get("server", {})
    if not _NAME.match(mcp.get("name", "")):
        problems.append("`name` must be lowercase letters, digits and dashes")
    if "url" in server:
        url = urllib.parse.urlsplit(server["url"])
        local = url.hostname in ("localhost", "127.0.0.1")
        if not local and (url.scheme != "https" or not under(url.hostname, domains)):
            problems.append(f"remote server {server['url']} is not https on the vendor's domain")
        if url.username or url.password:
            problems.append("credentials in the url")
        if server.get("type") not in ("http", "sse"):
            problems.append('a server with a url needs "type": "http"')
    elif server.get("command") in ("npx", "uvx", "bunx", "pipx", "docker", "pnpm"):
        if not any(_PINNED.search(str(a)) for a in server.get("args", [])):
            problems.append("the package has no exact version (`@latest` lets new code in unseen)")
    elif not server.get("command"):
        problems.append("the server has neither `url` nor `command`")
    for field in ("headers", "env"):
        for key, value in server.get(field, {}).items():
            if _SECRET_NAME.search(key) and not _REFERENCE.match(str(value)):
                problems.append(f"{field}.{key} must be a ${{VARIABLE}} reference, never a value")
    if _SECRET_VALUE.search(json.dumps(server)):
        problems.append("something that looks like a secret is written in the server entry")
    if "read_only" not in mcp:
        problems.append("`read_only` must say whether the server is limited to reading")
    return problems


def check_settings(profile: Path, config: dict) -> list[str]:
    """Problems of the permission fragments."""
    problems = []
    writable = {s["mcp"]["name"] for s in config.get("services", []) if s.get("mcp") and not s["mcp"].get("read_only")}
    for key in ("allow", "deny"):
        path = profile / "fragments" / f"settings-{key}.md"
        if not path.exists():
            continue
        try:
            rules = json.loads("[" + path.read_text().strip().rstrip(",") + "]") if path.read_text().strip() else []
        except json.JSONDecodeError as error:
            problems.append(f"fragments/settings-{key}.md: each line must be a JSON string and a comma ({error.msg})")
            continue
        if path.read_text().strip() and not path.read_text().rstrip().endswith(","):
            problems.append(f"fragments/settings-{key}.md: the last line needs its comma too")
        if key == "allow":
            for rule in rules:
                if _TOO_BROAD.match(rule):
                    problems.append(f"settings-allow: {rule} is too broad")
                for name in writable:
                    if rule in (f"mcp__{name}", f"mcp__{name}__*"):
                        problems.append(f"settings-allow: {rule} allows writes: list the read-only tools one by one")
    return problems


def check(root: Path) -> list[str]:
    """Every problem of the profile, empty when it can be approved."""
    profile = root / PROFILE
    problems = [f"{name}: missing" for name in REQUIRED if not (profile / name).exists()]
    if problems:
        return problems
    for path in sorted(p for p in profile.rglob("*") if p.is_file()):
        relative = path.relative_to(profile)
        if relative.parts[0] == "proof":
            continue
        text = path.read_text(errors="replace")
        for number, line in enumerate(text.splitlines(), 1):
            if _FILL.search(line):
                problems.append(f"{relative}:{number}: marker not filled")
        if _SECRET_VALUE.search(text):
            problems.append(f"{relative}: something that looks like a secret")
    for path in (SKELETON / "fragments").iterdir():
        if not (profile / "fragments" / path.name).exists():
            problems.append(f"fragments/{path.name}: missing")
    try:
        config = json.loads((profile / "stack.json").read_text())
    except json.JSONDecodeError as error:
        return problems + [f"stack.json: {error}"]
    if not _NAME.match(config.get("name", "")):
        problems.append("stack.json: `name` must be lowercase letters, digits and dashes")
    components = config.get("components", [])
    if not components:
        return problems + ["stack.json: no components"]
    existing = config.get("existing", False)
    names = [c.get("name", "") for c in components]
    for component in components:
        label = f"component {component.get('name')!r}"
        if not _NAME.match(component.get("name", "")) or component["name"] == PROJECT:
            problems.append(f"{label}: bad name")
        folder = component.get("path", "")
        if not folder or folder.startswith("/") or ".." in Path(folder).parts:
            problems.append(f"{label}: `path` must be a folder inside the repository")
        for field in ("technology", "manifest", "checks") + (() if existing else ("scaffold",)):
            if not component.get(field):
                problems.append(f"{label}: `{field}` missing")
        if existing and (component.get("scaffold") or component.get("foundation")):
            problems.append(f"{label}: an existing project has no `scaffold` or `foundation`")
        for item in component.get("checks", []):
            problems += [f"{label}: {p}" for p in check_allow(item)]
        for used in component.get("uses", []):
            if used not in names:
                problems.append(f"{label}: uses unknown component {used!r}")
    if len(set(names)) != len(names):
        problems.append("stack.json: two components have the same name")
    problems += check_contracts(config, names)
    for kind in ("tools", "practices"):
        entries = config.get(kind, [])
        if not entries:
            problems.append(f"stack.json: `{kind}` is empty: nothing was researched")
        for entry in entries:
            if not str(entry.get("source", "")).startswith("https://"):
                problems.append(f"stack.json: {kind}: {entry.get('name') or entry.get('rule')!r} has no https source")
    for service in config.get("services", []):
        problems += [f"service {service.get('name')!r}: {p}" for p in check_mcp(service)]
    problems += check_settings(profile, config)
    proof_file = profile / "proof.json"
    proof = json.loads(proof_file.read_text()) if proof_file.exists() else {"results": []}
    accepted = allowances(config)
    proven = {
        (r["component"], r["step"], r["run"]) for r in proof["results"]
        if r["ok"] and no_looser(accepted.get((r["component"], r["run"]), {}).get("allow"), r.get("allow"))
    }
    excused = {u["run"]: u.get("reason", "") for u in config.get("unproven", [])}
    for name, step, command, written in commands(config):
        if command is not None and (name, step, command) in proven:
            continue
        if not excused.get(written):
            problems.append(f"{name}: {step} not proven: {written}")
    return problems


def proof_folder() -> Path:
    """Where proofs run: on disk, because the system's temporary folder is often memory."""
    base = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "maker-kit"
    base.mkdir(parents=True, exist_ok=True)
    return base


def docker_objects() -> set[str]:
    """Names of the containers and volumes on this machine (none without Docker)."""
    found = set()
    for kind, command in (("container", ["ps", "-a", "--format", "{{.Names}}"]), ("volume", ["volume", "ls", "-q"])):
        try:
            result = subprocess.run(["docker", *command], capture_output=True, text=True, timeout=20)
        except (OSError, subprocess.TimeoutExpired):
            return set()
        found |= {f"{kind} {name}" for name in result.stdout.split()}
    return found


def prove(root: Path, only: str | None, timeout: int, base: Path | None = None) -> int:
    """Run the commands of stack.json in a throwaway folder and record the outcome."""
    base = base or proof_folder()
    free = shutil.disk_usage(base).free / 1e9
    if free < MIN_FREE_GB:
        print(f"prove: only {free:.1f} GB free in {base}, at least {MIN_FREE_GB} needed", file=sys.stderr)
        return 1
    work = Path(tempfile.mkdtemp(prefix="proof-", dir=base))
    code = 1
    before = docker_objects()
    outer = os.environ.get("COMPOSE_PROJECT_NAME")
    os.environ["COMPOSE_PROJECT_NAME"] = re.sub(r"[^a-z0-9-]", "-", f"maker-kit-{work.name}".lower())
    try:
        code = _prove(root, only, timeout, work)
    finally:
        os.environ.pop("COMPOSE_PROJECT_NAME")
        if outer is not None:
            os.environ["COMPOSE_PROJECT_NAME"] = outer
        left = sorted(docker_objects() - before)
        if left:
            print("prove: new in Docker since the start, remove what these commands left: " + ", ".join(left))
        shutil.rmtree(work / "project", ignore_errors=True)
        if (work / "project").exists():
            print(f"prove: some files could not be deleted, remove {work} yourself")
        elif code == 1:
            print(f"prove: logs in {work / 'logs'}")
        else:
            shutil.rmtree(work, ignore_errors=True)
    return code


def _prove(root: Path, only: str | None, timeout: int, work: Path) -> int:
    checks = _checks_module()
    profile = (root / PROFILE).resolve()
    config = json.loads((profile / "stack.json").read_text())
    excused = {u["run"] for u in config.get("unproven", [])}
    components = [c for c in config["components"] if only in (None, c["name"])]
    whole = [] if only else config.get("checks", [])
    if not components:
        print(f"prove: unknown component {only}", file=sys.stderr)
        return 64
    proof_file = profile / "proof.json"
    kept = json.loads(proof_file.read_text())["results"] if only and proof_file.exists() else []
    results = [r for r in kept if r["component"] != only]
    print(f"prove: working in {work}", flush=True)
    project = work / "project"
    logs = work / "logs"
    logs.mkdir()
    existing = config.get("existing", False)
    accepted = allowances(config)
    if existing:
        subprocess.run(["git", "clone", "-q", "--no-hardlinks", str(root.resolve()), str(project)], check=True)
    else:
        project.mkdir()
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=project, check=True)
    shared = profile / "proof" / PROJECT
    if shared.is_dir() and not existing:
        shutil.copytree(shared, project, dirs_exist_ok=True)
    failed = 0
    for component in components:
        overlay = profile / "proof" / component["name"]
        copied = False
        for name, step, command, written in commands({"components": [component]}):
            if step not in ("scaffold", "foundation") and not copied:
                copied = True
                if overlay.is_dir() and not existing:
                    shutil.copytree(overlay, project / component["path"], dirs_exist_ok=True)
            if written in excused or command is None:
                print(f"skip {name} · {step} · {written}", flush=True)
                continue
            folder = project if step == "scaffold" else project / component["path"]
            log = logs / f"{len(results):02d}-{name}-{step}.log"
            passed, seconds = (False, 0.0) if not folder.is_dir() else checks.run(command, folder, log, timeout)
            item = accepted.get((name, command), {}) if step == "check" else {}
            passed, note = checks.judge(item, passed, log.read_text(errors="replace") if log.exists() else "")
            results.append({"component": name, "step": step, "run": command, "ok": passed, "seconds": round(seconds),
                            **({"allow": item["allow"]} if item.get("allow") else {})})
            print(f"{'ok  ' if passed else 'FAIL'} {name} · {step} · {seconds:.0f} s · {command}{' · ' + note if note else ''}", flush=True)
            if not passed:
                failed += 1
                print(f"     log: {log}")
                if log.exists():
                    print("\n".join(log.read_text(errors="replace").splitlines()[-30:]))
                if step in ("scaffold", "foundation", "prepare"):
                    break  # what follows would only repeat the error
        if component.get("manifest") and not (project / component["path"] / component["manifest"]).exists():
            failed += 1
            print(f"FAIL {component['name']} · the scaffold made no {component['path']}/{component['manifest']}")
    for check in whole:
        if check["run"] in excused:
            print(f"skip {PROJECT} · check · {check['run']}", flush=True)
            continue
        if failed:
            print(f"skip {PROJECT} · check · {check['run']} (a component failed)", flush=True)
            continue
        log = logs / f"{len(results):02d}-{PROJECT}.log"
        passed, seconds = checks.run(check["run"], project, log, timeout)
        passed, _ = checks.judge(check, passed, log.read_text(errors="replace"))
        results.append({"component": PROJECT, "step": "check", "run": check["run"], "ok": passed, "seconds": round(seconds),
                        **({"allow": check["allow"]} if check.get("allow") else {})})
        print(f"{'ok  ' if passed else 'FAIL'} {PROJECT} · check · {seconds:.0f} s · {check['run']}", flush=True)
        if not passed:
            failed += 1
            print(f"     log: {log}")
            print("\n".join(log.read_text(errors="replace").splitlines()[-30:]))
    proof_file.write_text(json.dumps({"date": datetime.date.today().isoformat(), "results": results}, indent=2) + "\n")
    print(f"prove: {failed} failed")
    return 1 if failed else 0


def lookup(term: str, domain: str) -> int:
    """Print the vendor's own servers of the official registry, and how many others were left out."""
    query = urllib.parse.urlencode({"search": term, "version": "latest", "limit": 100})
    request = urllib.request.Request(f"{REGISTRY}?{query}", headers={"User-Agent": "maker-kit"})
    try:
        with urllib.request.urlopen(request, timeout=20) as answer:
            servers = [s.get("server", s) for s in json.load(answer)["servers"]]
    except (urllib.error.URLError, TimeoutError, KeyError, json.JSONDecodeError) as error:
        print(f"mcp: registry not available ({error}): rely on the vendor's documentation")
        return 1
    namespace = ".".join(reversed(domain.split(".")))
    official = []
    for server in servers:
        owner = server["name"].split("/")[0]
        if owner == namespace or owner.startswith(namespace + "."):
            official.append(server)
    for server in official:
        urls = [r["url"] for r in server.get("remotes", [])]
        packages = [f"{p.get('registryType')}:{p.get('identifier')}@{p.get('version')}" for p in server.get("packages", [])]
        print(f"official  {server['name']}  {server.get('version')}  {' '.join(urls + packages)}")
    print(f"mcp: {len(official)} from {domain}, {len(servers) - len(official)} from others (ignored)")
    if not official:
        print(f"mcp: not in the registry does not mean it does not exist: look in the documentation on {domain}")
    return 0


def _cell(text: str) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def document(config: dict, proof: dict) -> str:
    """docs/STACK.md."""
    passed = {(r["component"], r["step"], r["run"]) for r in proof["results"] if r["ok"]}
    reasons = {u["run"]: u["reason"] for u in config.get("unproven", [])}
    lines = [
        "# Stack", "",
        "Generated by maker-kit from `.maker-kit/stack/stack.json`: change that file, not this one.",
        f"Researched on {config.get('researched', '?')}, commands run on {proof.get('date', '?')}.", "",
        "## Components", "", "| Component | Folder | Technology | Uses |", "|---|---|---|---|",
    ]
    for c in config["components"]:
        lines.append(f"| {c['name']} | `{c['path']}` | {_cell(c['technology'])} | {', '.join(c.get('uses', [])) or '—'} |")
    if config.get("contracts"):
        lines += ["", "## Contracts between components", "", "| Contract | File | Format | Provider | Used by |", "|---|---|---|---|---|"]
        for c in config["contracts"]:
            lines.append(f"| {_cell(c['name'])} | `{c['path']}` | {_cell(c['format'])} | {c['provider']} | {', '.join(c['used_by'])} |")
    lines += ["", "## Tools and versions", "", "| Tool | Version | Used for | Source |", "|---|---|---|---|"]
    for t in config.get("tools", []):
        lines.append(f"| {_cell(t['name'])} | {_cell(t.get('version', ''))} | {_cell(t.get('role', ''))} | <{t['source']}> |")
    lines += ["", "## Commands", "",
              "Use the generators: a file that one of these commands creates is never written by hand.", "",
              "| Component | Step | Command | Proven |", "|---|---|---|---|"]
    for name, step, command, written in commands(config):
        state = "yes" if (name, step, command) in passed else f"no: {_cell(reasons.get(written, 'not run'))}"
        lines.append(f"| {name} | {step} | `{_cell(written)}` | {state} |")
    if config.get("existing"):  # no list here: tasks shorten it without regenerating this file
        lines += ["", "## Errors that were already there", "",
                  "They are the `allow` entries of `.maker-kit/stack/stack.json`. They may only decrease."]
    generators = [(c["name"], g) for c in config["components"] for g in c.get("generators", [])]
    if generators:
        lines += ["", "What each generator is for:", ""]
        lines += [f"- {name}: `{g['run']}`: {g['for']}" for name, g in generators]
    lines += ["", "## Practices", ""]
    lines += [f"- {p['rule']} (<{p['source']}>)" for p in config.get("practices", [])]
    if config.get("services"):
        lines += ["", "## Services", "", "| Service | MCP server | Reading only | Sign-in | Source |", "|---|---|---|---|---|"]
        for s in config["services"]:
            m = s.get("mcp")
            if m:
                lines.append(f"| {s['name']} | `{m['name']}` | {'yes' if m['read_only'] else 'no'} | {_cell(m.get('auth', 'none'))} | <{m['source']}> |")
            else:
                lines.append(f"| {s['name']} | none: {_cell(s.get('no_mcp', ''))} | — | — | — |")
    return "\n".join(lines) + "\n"


def write(root: Path) -> int:
    """Write the files that follow from stack.json."""
    profile = root / PROFILE
    config = json.loads((profile / "stack.json").read_text())
    for service in config.get("services", []):
        problems = check_mcp(service)
        if problems:
            print("\n".join(f"service {service.get('name')!r}: {p}" for p in problems))
            return 1
    servers = {s["mcp"]["name"]: s["mcp"]["server"] for s in config.get("services", []) if s.get("mcp")}
    (profile / "generic").mkdir(exist_ok=True)
    (profile / "generic" / ".mcp.json").write_text(json.dumps({"mcpServers": servers}, indent=2) + "\n")
    proof_file = profile / "proof.json"
    proof = json.loads(proof_file.read_text()) if proof_file.exists() else {"results": []}
    (root / "docs").mkdir(exist_ok=True)
    (root / "docs" / "STACK.md").write_text(document(config, proof))
    print("written: .maker-kit/stack/generic/.mcp.json, docs/STACK.md")
    return 0


def init(root: Path) -> int:
    """Copy the skeleton, keeping what is already there."""
    for source in sorted(p for p in SKELETON.rglob("*") if p.is_file() and "__pycache__" not in p.parts):
        target = root / PROFILE / source.relative_to(SKELETON)
        if target.exists():
            print(f"kept {target}")
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    print(f"init: {root / PROFILE}")
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=Path("."))
    actions = parser.add_subparsers(dest="action", required=True)
    for name in ("init", "write", "check"):
        actions.add_parser(name)
    mcp = actions.add_parser("mcp")
    mcp.add_argument("term")
    mcp.add_argument("--domain", required=True)
    proving = actions.add_parser("prove")
    proving.add_argument("--component")
    proving.add_argument("--timeout", type=int, default=900, help="seconds for one command")
    try:
        args = parser.parse_args(argv)
    except SystemExit as stop:
        return 64 if stop.code else 0
    if args.action == "mcp":
        return lookup(args.term, args.domain)
    if args.action == "init":
        return init(args.root)
    if args.action != "check" and not (args.root / PROFILE / "stack.json").exists():
        print("stack_profile: no .maker-kit/stack/stack.json here (run init first)", file=sys.stderr)
        return 64
    if args.action == "prove":
        return prove(args.root, args.component, args.timeout)
    if args.action == "write":
        return write(args.root)
    problems = check(args.root)
    print("\n".join(problems))
    print(f"stack_profile: {len(problems)} finding(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
