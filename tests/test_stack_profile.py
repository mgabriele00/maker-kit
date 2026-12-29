import contextlib
import importlib.util
import io
import json
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

from tests import _paths  # noqa: F401
import stack_profile
from render import TEMPLATES, load_stack, render_tree

CHECKS = stack_profile.SKELETON / "generic" / "tool" / "checks.py"
spec = importlib.util.spec_from_file_location("project_checks", CHECKS)
checks = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checks)


def component(name, path, uses=(), **more):
    base = {"name": name, "path": path, "technology": "Shell 1.0", "manifest": "app.txt", "uses": list(uses),
            "scaffold": [f"mkdir -p {path} && echo hi > {path}/app.txt"], "checks": [{"name": "test", "run": "grep -q hi app.txt"}]}
    return {**base, **more}


def config(*components, **more):
    source = {"source": "https://example.com/docs"}
    return {"version": 1, "name": "demo-stack", "researched": "2026-01-01", "components": list(components),
            "tools": [{"name": "sh", "version": "1", "role": "all", **source}],
            "practices": [{"rule": "Keep it small", **source}], "services": [], "unproven": [], **more}


def service(**mcp):
    server = mcp.pop("server", {"type": "http", "url": "https://mcp.acme.com/mcp"})
    return {"name": "Acme", "domains": ["acme.com"],
            "mcp": {"name": "acme", "source": "https://docs.acme.com/mcp", "read_only": True, "server": server, **mcp}}


class McpRulesTest(unittest.TestCase):
    def problems(self, **mcp):
        return " ".join(stack_profile.check_mcp(service(**mcp)))

    def test_vendor_server_passes(self):
        self.assertEqual(self.problems(), "")
        self.assertEqual(self.problems(server={"type": "http", "url": "http://localhost:54321/mcp"}), "")
        self.assertEqual(self.problems(server={"command": "npx", "args": ["-y", "@acme/mcp@1.2.3"], "env": {"ACME_TOKEN": "${ACME_TOKEN}"}}), "")
        self.assertEqual(self.problems(server={"type": "http", "url": "https://mcp.acme.com", "headers": {"Authorization": "Bearer ${ACME_TOKEN}"}}), "")

    def test_third_party_servers_are_refused(self):
        for url in ("https://acme-mcp.example.net/mcp", "https://notacme.com/mcp", "http://mcp.acme.com/mcp"):
            self.assertIn("vendor's domain", self.problems(server={"type": "http", "url": url}))
        self.assertIn("source", self.problems(source="https://blog.example.net/acme-mcp"))

    def test_unpinned_packages_are_refused(self):
        for package in ("@acme/mcp", "@acme/mcp@latest", "acme-mcp"):
            self.assertIn("exact version", self.problems(server={"command": "npx", "args": ["-y", package]}))

    def test_secrets_are_refused(self):
        self.assertIn("never a value", self.problems(server={"type": "http", "url": "https://mcp.acme.com", "headers": {"Authorization": "Bearer abc"}}))
        self.assertIn("credentials", self.problems(server={"type": "http", "url": "https://me:pw@mcp.acme.com"}))
        self.assertIn("looks like a secret", self.problems(server={"command": "acme", "args": ["--with", "sbp_0123456789abcdef0123"]}))

    def test_a_service_without_server_needs_a_reason(self):
        self.assertTrue(stack_profile.check_mcp({"name": "x"}))
        self.assertEqual(stack_profile.check_mcp({"name": "x", "no_mcp": "the vendor has none"}), [])


class ProfileLifecycleTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        self.addCleanup(setattr, stack_profile, "MIN_FREE_GB", stack_profile.MIN_FREE_GB)
        stack_profile.MIN_FREE_GB = 0
        self.profile = self.root / stack_profile.PROFILE
        self.quiet(stack_profile.init, self.root)

    def quiet(self, function, *args):
        self.output = io.StringIO()
        with contextlib.redirect_stdout(self.output):
            return function(*args)

    def fill(self):
        for path in self.profile.rglob("*"):
            if path.is_file() and "<!-- fill S:" in path.read_text():
                lines = [l for l in path.read_text().splitlines() if "<!-- fill S:" not in l]
                path.write_text("\n".join(lines) + "\n" if lines else "")

    def save(self, data):
        (self.profile / "stack.json").write_text(json.dumps(data))

    def prove(self):
        base = self.root / "cache"
        base.mkdir(exist_ok=True)
        code = self.quiet(stack_profile.prove, self.root, None, 20, base)
        self.assertEqual(list(base.glob("*/project")), [])  # never left behind
        self.assertEqual(bool(list(base.iterdir())), code != 0)  # logs only after a failure
        shutil.rmtree(base)
        return code

    def test_new_profile_is_not_approvable(self):
        problems = "\n".join(stack_profile.check(self.root))
        self.assertIn("marker not filled", problems)
        self.assertIn("no components", problems)

    def test_filled_and_proven_profile_passes_and_renders(self):
        self.fill()
        self.save(config(component("web", "apps/web"), services=[service()]))
        self.assertEqual(self.prove(), 0, self.output.getvalue())
        self.assertEqual(stack_profile.check(self.root), [])
        self.assertEqual(self.quiet(stack_profile.write, self.root), 0)
        self.assertIn("| web | `apps/web` |", (self.root / "docs" / "STACK.md").read_text())
        stack = load_stack("whatever", project=self.root)
        out = self.root / "out"
        variables = {"APP_NAME": "Demo", "GITHUB_REPO": "o/r", "UI_LOCALE": "it"}
        for kind in ("generic", "guided"):
            render_tree([TEMPLATES / kind, stack.root / kind], out, variables, {}, stack=stack)
        settings = json.loads((out / ".claude" / "settings.json").read_text())
        self.assertIn("Bash(python3 tool/checks.py:*)", settings["permissions"]["allow"])
        servers = json.loads((out / ".mcp.json").read_text())["mcpServers"]
        self.assertEqual(servers["acme"]["url"], "https://mcp.acme.com/mcp")
        self.assertTrue((out / "tool" / "checks.py").exists())

    def test_changed_or_failed_commands_are_not_proven(self):
        self.fill()
        web = component("web", "apps/web")
        self.save(config(web))
        self.prove()
        web["checks"][0]["run"] = "true"
        self.save(config(web))
        self.assertIn("web: check not proven: true", stack_profile.check(self.root))
        web["checks"][0]["run"] = "false"
        self.save(config(web))
        self.assertEqual(self.prove(), 1)
        self.assertIn("web: check not proven: false", stack_profile.check(self.root))

    def test_a_full_disk_stops_the_proof(self):
        stack_profile.MIN_FREE_GB = 10**6
        self.save(config(component("web", "web")))
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(self.quiet(stack_profile.prove, self.root, None, 20, self.root), 1)
        self.assertFalse((self.profile / "proof.json").exists())

    def test_unproven_needs_a_reason(self):
        self.fill()
        web = component("web", "web", generators=[{"for": "a page", "run": "gen <name>"}])
        self.save(config(web))
        self.prove()
        self.assertEqual(stack_profile.check(self.root), ["web: generator not proven: gen <name>"])
        self.save(config(web, unproven=[{"run": "gen <name>", "reason": "needs macOS"}]))
        self.assertEqual(stack_profile.check(self.root), [])

    def test_proof_files_reach_the_component(self):
        folder = self.profile / "proof" / "web"
        folder.mkdir(parents=True)
        (folder / "extra.txt").write_text("x")
        self.save(config(component("web", "web", checks=[{"name": "test", "run": "test -f extra.txt"}])))
        self.assertEqual(self.prove(), 0, self.output.getvalue())

    def test_broad_or_writing_permissions_are_refused(self):
        self.fill()
        writing = service(read_only=False)
        self.save(config(component("web", "web"), services=[writing]))
        self.prove()
        allow = self.profile / "fragments" / "settings-allow.md"
        allow.write_text('"Bash(*)",\n"mcp__acme__*",\n"Bash(npm run:*)",\n')
        problems = "\n".join(stack_profile.check(self.root))
        self.assertIn("Bash(*) is too broad", problems)
        self.assertIn("mcp__acme__* allows writes", problems)
        self.assertNotIn("npm run", problems)

    def test_several_components_need_contracts_and_a_common_check(self):
        self.fill()
        web, api = component("web", "web", uses=["api"]), component("api", "api")
        self.save(config(web, api))
        problems = "\n".join(stack_profile.check(self.root))
        self.assertIn("uses 'api' without a contract", problems)
        self.assertIn("no check of the whole project", problems)
        shared = self.profile / "proof" / "project" / "contracts"
        shared.mkdir(parents=True)
        (shared / "api.yaml").write_text("openapi: 3.1.0\n")
        contract = {"name": "api", "path": "contracts/api.yaml", "format": "OpenAPI 3.1", "provider": "api", "used_by": ["web"]}
        whole = [{"name": "together", "run": "test -f contracts/api.yaml && test -f web/app.txt && test -f api/app.txt"}]
        self.save(config(web, api, contracts=[contract], checks=whole))
        self.assertIn("project: check not proven", "\n".join(stack_profile.check(self.root)))
        self.assertEqual(self.prove(), 0, self.output.getvalue())
        self.assertEqual(stack_profile.check(self.root), [])
        self.quiet(stack_profile.write, self.root)
        self.assertIn("| api | `contracts/api.yaml` | OpenAPI 3.1 | api | web |", (self.root / "docs" / "STACK.md").read_text())

    def test_skeleton_markers_name_known_topics(self):
        import re
        known = re.compile(r"^\| `(T:[a-z0-9-]+)`", re.M)
        outcomes = TEMPLATES.parent / "outcomes.md"
        topics = set(known.findall(outcomes.read_text())) | set(known.findall((stack_profile.SKELETON / "outcomes.md").read_text()))
        for folder in (stack_profile.SKELETON, TEMPLATES):
            for path in folder.rglob("*.md*"):
                for topic in re.findall(r"<!-- fill (T:[a-z0-9-]+)", path.read_text()):
                    self.assertIn(topic, topics, path)

    def test_skeleton_has_every_fragment(self):
        bundled = load_stack("flutter-firebase")
        self.assertEqual(set(load_stack("x", project=self.root).fragments), set(bundled.fragments))


class ChecksTest(unittest.TestCase):
    def test_timeout_stops_the_children_too(self):
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder)
        passed, _ = checks.run("sleep 3 && touch alive & wait", folder, folder / "log", timeout=1)
        self.assertFalse(passed)
        self.assertIn("timed out", (folder / "log").read_text())
        time.sleep(3)
        self.assertFalse((folder / "alive").exists())

    CONFIG = config(component("web", "apps/web", uses=["api"]), component("api", "services/api"), component("mail", "services/mail"))

    def test_affected(self):
        def names(*paths):
            return checks.affected(list(paths), self.CONFIG)

        self.assertEqual(names("services/mail/a.go"), {"mail"})
        self.assertEqual(names("services/api/a.go"), {"api", "web"})
        self.assertEqual(names("docs/x.json", "README.md"), set())
        self.assertEqual(names("compose.yaml"), {"web", "api", "mail"})
        self.assertEqual(names("services/api-old/a.go"), {"web", "api", "mail"})

    def test_contract_change_reaches_both_sides(self):
        contract = {"name": "mail", "path": "contracts/mail.yaml", "format": "OpenAPI", "provider": "mail", "used_by": ["api"]}
        both = checks.affected(["contracts/mail.yaml"], {**self.CONFIG, "contracts": [contract]})
        self.assertEqual(both, {"mail", "api", "web"})

    def test_matrix_and_project_checks(self):
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root)
        data = config(component("api", "api"), component("web", "web"), checks=[{"name": "together", "run": "test -d api && test -d web"}])
        self.assertEqual(checks.available(data, root), [])
        for name, expected in (("api", ["api"]), ("web", ["api", "web", "project"])):
            (root / name).mkdir()
            (root / name / "app.txt").write_text("hi")
            self.assertEqual(checks.available(data, root), expected)
        data["components"][0]["prepare"] = data["components"][1]["prepare"] = ["true"]
        steps = list(checks.plan(data, root, {"project"}, False, None))
        # A clean checkout: every component is prepared, only the common checks run.
        self.assertEqual([s[:2] for s in steps], [("api", "prepare"), ("web", "prepare"), ("project", "together")])

    def test_run_on_a_repository(self):
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root)
        (root / ".maker-kit" / "stack").mkdir(parents=True)
        api = component("api", "services/api")
        api["checks"].append({"name": "slow", "run": "false", "when": ["services/api/db/"]})
        (root / ".maker-kit" / "stack" / "stack.json").write_text(json.dumps(config(api, component("mail", "services/mail"))))

        def run(*args):
            return subprocess.run(["python3", str(CHECKS), "--root", str(root), *args], capture_output=True, text=True)

        self.assertIn("0 step(s)", run().stdout)  # nothing scaffolded yet
        git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.com"]
        for name in ("api", "mail"):
            (root / "services" / name).mkdir(parents=True)
            (root / "services" / name / "app.txt").write_text("hi\n")
        for command in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "x"]):
            subprocess.run([*git, *command], cwd=root, check=True)
        self.assertEqual(run().returncode, 1)
        (root / "services" / "api" / "new.txt").write_text("x\n")
        partial = run("--base", "HEAD")
        self.assertEqual((partial.returncode, "mail" in partial.stdout), (0, False), partial.stdout)
        (root / "services" / "api" / "db").mkdir()
        (root / "services" / "api" / "db" / "1.sql").write_text("x\n")
        self.assertEqual(run("--base", "HEAD").returncode, 1)
        self.assertEqual(run("--component", "nope").returncode, 64)


if __name__ == "__main__":
    unittest.main()
