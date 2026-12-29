#!/usr/bin/env python3
"""Facts and guarantees for bringing an existing project to maker-kit.

Usage (from the project root):
  python3 adopt.py survey                 print what is in the repository; changes nothing
  python3 adopt.py doubts                 print the deductions the owner still has to settle
  python3 adopt.py check --base <commit>  report what forbids closing the adoption

Deductions live in `.maker-kit/deductions.json`: a list of
  {"id": "D-001", "topic": "T:domain", "kind": "fact|intent", "statement": "…",
   "evidence": ["src/orders.ts:42"], "doubt": "why it is not certain, or empty",
   "status": "read|open|confirmed|corrected|bug|unknown", "answer": "Q3", "goes_to": "BR-01.2"}

  fact    what the code is (a version, a table, a route). With evidence and no doubt it
          may stay `read`, without a question.
  intent  what the code is for: rules, permissions, reasons, priorities, whether a
          behaviour is wanted. It is never `read`: the owner settles it.

`check` also verifies that the adoption changed no code of the application and dropped
no permission rule the project had. Exit codes: 0 ok, 1 findings, 64 bad usage.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

LEDGER = Path(".maker-kit/deductions.json")
INCOMING = Path(".maker-kit/incoming")
KINDS = {"fact", "intent"}
SETTLED = {"confirmed", "corrected", "bug", "unknown"}
# Topics that code alone never settles.
INTENT_TOPICS = {"T:vision", "T:target", "T:scope", "T:domain", "T:rules", "T:roadmap", "T:costs", "T:components"}
ALLOWED = ("docs/", ".maker-kit/", ".claude/", ".github/workflows/")
ALLOWED_FILES = {"AGENTS.md", "CLAUDE.md", "GLOSSARY.md", ".maker-kit.json", ".mcp.json", ".gitignore", "tool/checks.py"}

MANIFESTS = {
    "package.json", "pubspec.yaml", "pyproject.toml", "requirements.txt", "go.mod", "Cargo.toml", "pom.xml",
    "build.gradle", "build.gradle.kts", "Gemfile", "composer.json", "mix.exs", "Package.swift", "deno.json",
}
LOCKS = {
    "package-lock.json", "pnpm-lock.yaml", "yarn.lock", "bun.lock", "bun.lockb", "pubspec.lock", "uv.lock", "poetry.lock",
    "go.sum", "Cargo.lock", "Gemfile.lock", "composer.lock", "mix.lock", "gradle.lockfile",
}
SERVICES = {
    "firebase.json": "Firebase", ".firebaserc": "Firebase", "supabase/config.toml": "Supabase", "vercel.json": "Vercel",
    "netlify.toml": "Netlify", "wrangler.toml": "Cloudflare", "wrangler.jsonc": "Cloudflare", "fly.toml": "Fly.io",
    "render.yaml": "Render", "railway.json": "Railway", "app.yaml": "Google App Engine", "serverless.yml": "Serverless",
    "amplify.yml": "AWS Amplify", "Procfile": "Heroku or similar",
}
DEPLOY_ON_PUSH = {"Vercel", "Netlify", "Cloudflare", "Render", "Railway", "AWS Amplify", "Heroku or similar"}
AGENT_FILES = re.compile(r"(^|/)(CLAUDE(\.local)?\.md|AGENTS\.md|GEMINI\.md|\.cursorrules|\.mcp\.json|copilot-instructions\.md)$|^\.(claude|cursor)/")
SECRET_FILES = re.compile(r"(^|/)(\.env(\.(?!example$|sample$|template$|dist$)[\w.-]+)?|[^/]*\.(pem|p12|p8|jks|keystore)|id_rsa|id_ed25519|key\.properties|[^/]*service[-_]?account[^/]*\.json)$", re.I)
SECRET_TEXT = r"-----BEGIN [A-Z ]*PRIVATE KEY-----|\b(sk_live_|sk-ant-|sbp_|ghp_|github_pat_|xox[abp]-|AKIA[0-9A-Z]{16})[A-Za-z0-9_-]*"
DEPLOY_WORDS = re.compile(r"\bdeploy|\bpublish|\brelease|\bkubectl\b|\bterraform apply|\bfastlane\b", re.I)


def git(root: Path, *args: str) -> str:
    result = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    return result.stdout if result.returncode == 0 else ""


def section(title: str, lines: list[str], empty: str = "none") -> None:
    print(f"\n## {title}")
    print("\n".join(f"- {line}" for line in lines) if lines else f"- {empty}")


def survey(root: Path) -> int:
    """Print the facts an adoption starts from."""
    if not git(root, "rev-parse", "--git-dir"):
        print("adopt: not a git repository", file=sys.stderr)
        return 64
    files = [f for f in git(root, "ls-files", "-z").split("\0") if f]
    print(f"# Survey: {len(files)} tracked files")
    head = git(root, "symbolic-ref", "--short", "refs/remotes/origin/HEAD").strip().removeprefix("origin/")
    dirty = [line for line in git(root, "status", "--porcelain").splitlines()]
    section("Repository", [
        f"current branch: {git(root, 'branch', '--show-current').strip() or 'detached'}",
        f"default branch: {head or 'unknown (origin/HEAD not set)'}",
        f"remote: {re.sub(r'//[^/@]*@', '//', git(root, 'remote', 'get-url', 'origin').strip()) or 'none'}",
        f"uncommitted paths: {len(dirty)}",
        f"commits: {git(root, 'rev-list', '--count', 'HEAD').strip() or 0}, last {git(root, 'log', '-1', '--format=%cs').strip()}",
        f"authors in the last year: {len(set(git(root, 'log', '--since=1.year', '--format=%ae').split()))}",
        f"submodules: {'yes' if '.gitmodules' in files else 'no'}",
    ])
    section("Manifests (candidate components)", [f for f in files if Path(f).name in MANIFESTS])
    section("Lock files", [f for f in files if Path(f).name in LOCKS])
    suffixes = Counter(Path(f).suffix for f in files if Path(f).suffix)
    section("Files by type", [f"{suffix}: {count}" for suffix, count in suffixes.most_common(12)])
    services = sorted({(name, f) for f in files for marker, name in SERVICES.items() if f == marker or f.endswith("/" + marker)})
    section("Services named by configuration files", [f"{name} ({f})" for name, f in services])
    workflows, deploys = [], []
    for f in files:
        if not re.match(r"^\.github/workflows/.*\.ya?ml$|^\.gitlab-ci\.yml$|^\.circleci/|^azure-pipelines\.yml$|^Jenkinsfile$|^bitbucket-pipelines\.yml$", f):
            continue
        text = (root / f).read_text(errors="replace")
        found = sorted({m.group(0).lower() for m in DEPLOY_WORDS.finditer(text)})
        workflows.append(f + (f" (mentions: {', '.join(found)})" if found else ""))
        if found:
            deploys.append(f"{f} may deploy or publish")
    section("CI", workflows)
    deploys += [f"{name} usually deploys by itself on a push ({f})" for name, f in services if name in DEPLOY_ON_PUSH]
    section("What a push may start (ask the owner: integrations can live outside the repository)", deploys, "nothing visible here")
    section("Instructions and settings for agents", [f for f in files if AGENT_FILES.search(f)])
    section("Documents", [f for f in files if f.endswith((".md", ".adoc", ".rst")) and "node_modules" not in f][:40])
    section("Test files", [f"{len([f for f in files if re.search(r'(^|/)(tests?|__tests__|spec|e2e)/|[._-](test|spec)\.', f)])}"])
    secrets = {f for f in files if SECRET_FILES.search(f)}
    secrets |= {f for f in git(root, "grep", "-lIE", "-e", SECRET_TEXT).splitlines()}
    section("Tracked files that may hold secrets (paths only: never print their contents)", sorted(secrets))
    notes = git(root, "grep", "-cIE", r"\b(TODO|FIXME|HACK)\b").splitlines()
    section("TODO, FIXME, HACK", [f"{sum(int(n.rsplit(':', 1)[1]) for n in notes)} in {len(notes)} files"])
    return 0


def load(root: Path) -> list[dict]:
    path = root / LEDGER
    return json.loads(path.read_text()) if path.exists() else []


def must_ask(entry: dict) -> bool:
    """Whether the owner, not the code, has to settle this deduction."""
    return entry.get("kind") != "fact" or bool(entry.get("doubt")) or entry.get("topic") in INTENT_TOPICS or not entry.get("evidence")


def check_ledger(root: Path) -> list[str]:
    """Problems of the deductions."""
    try:
        entries = load(root)
    except json.JSONDecodeError as error:
        return [f"{LEDGER}: {error}"]
    if not entries:
        return [f"{LEDGER}: no deductions recorded"]
    problems, seen = [], set()
    index = root / "docs" / "tasks" / "INDEX.md"
    tasks = set(re.findall(r"T-\d+", index.read_text())) if index.exists() else set()
    log = root / "docs" / "interview" / "ADOPT.md"
    answers = set(re.findall(r"\bQ\d+\b", log.read_text())) if log.exists() else set()
    for entry in entries:
        name = entry.get("id", "?")
        status = entry.get("status")
        if name in seen or not re.match(r"^D-\d{3,}$", name):
            problems.append(f"{name}: id missing, malformed or used twice")
        seen.add(name)
        if entry.get("kind") not in KINDS or not entry.get("statement") or not entry.get("topic"):
            problems.append(f"{name}: needs `kind` (fact or intent), `topic` and `statement`")
        for place in entry.get("evidence", []):
            path, _, line = place.rpartition(":")
            file = root / (path if line.isdigit() else place)
            if not file.exists():
                problems.append(f"{name}: evidence {place} does not exist")
            elif line.isdigit() and file.is_file() and int(line) > len(file.read_text(errors="replace").splitlines()):
                problems.append(f"{name}: evidence {place} is past the end of the file")
        if status in SETTLED:
            if entry.get("answer") not in answers:
                problems.append(f"{name}: {status} without the owner's answer in docs/interview/ADOPT.md")
            if status == "bug" and entry.get("goes_to") not in tasks:
                problems.append(f"{name}: a bug needs its task in `goes_to`")
            if status == "unknown" and not entry.get("goes_to"):
                problems.append(f"{name}: an answer the owner does not have needs the open question of ROADMAP in `goes_to`")
        elif status == "read":
            if must_ask(entry):
                problems.append(f"{name}: a doubt or an intent cannot stay `read`: ask the owner")
        else:
            problems.append(f"{name}: still open: {entry.get('statement')}")
    return problems


def check_changes(root: Path, base: str) -> list[str]:
    """Changes since `base` outside the files an adoption may write."""
    if not git(root, "rev-parse", "--verify", f"{base}^{{commit}}"):
        return [f"unknown commit {base}"]
    changed = git(root, "diff", "--name-only", "-z", base).split("\0")
    changed += git(root, "ls-files", "-z", "--others", "--exclude-standard").split("\0")
    return [
        f"{path}: the adoption must not change it"
        for path in sorted({c for c in changed if c})
        if not path.startswith(ALLOWED) and path not in ALLOWED_FILES
    ]


def check_settings(root: Path, base: str) -> list[str]:
    """Rules and servers the project had and the merge lost."""
    problems = []
    for name in (".claude/settings.json", ".mcp.json"):
        old = git(root, "show", f"{base}:{name}")
        if not old:
            continue
        try:
            before, after = json.loads(old), json.loads((root / name).read_text())
        except (json.JSONDecodeError, OSError) as error:
            problems.append(f"{name}: {error}")
            continue
        if name == ".mcp.json":
            lost = set(before.get("mcpServers", {})) - set(after.get("mcpServers", {}))
            problems += [f"{name}: the server {server} was dropped" for server in sorted(lost)]
            continue
        for key in ("allow", "ask", "deny"):
            lost = set(before.get("permissions", {}).get(key, [])) - set(after.get("permissions", {}).get(key, []))
            problems += [f"{name}: the {key} rule {rule} was dropped" for rule in sorted(lost)]
        problems += [f"{name}: `{key}` was dropped" for key in before if key not in after]
    return problems


def check(root: Path, base: str) -> list[str]:
    """Everything that forbids closing the adoption."""
    problems = check_ledger(root) + check_changes(root, base) + check_settings(root, base)
    left = [p for p in (root / INCOMING).rglob("*") if p.is_file()] if (root / INCOMING).exists() else []
    problems += [f"{p.relative_to(root)}: not merged yet" for p in left]
    return problems


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=Path("."))
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("survey")
    actions.add_parser("doubts")
    actions.add_parser("check").add_argument("--base", required=True)
    try:
        args = parser.parse_args(argv)
    except SystemExit as stop:
        return 64 if stop.code else 0
    if args.action == "survey":
        return survey(args.root)
    if args.action == "doubts":
        waiting = [e for e in load(args.root) if e.get("status") not in SETTLED and (e.get("status") != "read" or must_ask(e))]
        for entry in waiting:
            print(f"{entry['id']} [{entry['topic']}] {entry['statement']}\n    seen in: {', '.join(entry.get('evidence', [])) or 'nothing'}\n    doubt: {entry.get('doubt') or 'intent'}")
        print(f"adopt: {len(waiting)} to settle")
        return 1 if waiting else 0
    problems = check(args.root, args.base)
    print("\n".join(problems))
    print(f"adopt: {len(problems)} finding(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
