import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
PROFILE = ROOT / "stacks" / "flutter-firebase"
INVOKE = re.compile(r"[Ss]kill tool[^.\n]*?((?:`maker-kit:[a-z-]+`(?:[^.\n`]*?)?)+)")
NAME = re.compile(r"`maker-kit:([a-z-]+)`")


def frontmatter(path: Path) -> str:
    return path.read_text().split("---", 2)[1]


class SkillReferencesTest(unittest.TestCase):
    def test_invoked_skills_exist_and_are_model_invocable(self):
        for skill_file in SKILLS.glob("*/SKILL.md"):
            for match in INVOKE.finditer(skill_file.read_text()):
                for name in NAME.findall(match.group(1)):
                    target = SKILLS / name / "SKILL.md"
                    self.assertTrue(target.exists(), f"{skill_file}: unknown skill {name}")
                    self.assertNotIn(
                        "disable-model-invocation: true", frontmatter(target),
                        f"{skill_file} invokes {name}, which only the user can invoke",
                    )

    def test_agents_referenced_by_build_exist(self):
        text = (SKILLS / "build" / "SKILL.md").read_text()
        for name in set(re.findall(r"`maker-kit:(planner|implementer|reviewer)`", text)):
            self.assertTrue((ROOT / "agents" / f"{name}.md").exists(), name)
        self.assertIn("`maker-kit:planner`", text)
        self.assertIn("`maker-kit:implementer`", text)
        self.assertIn("`maker-kit:reviewer`", text)

    def test_agents_set_model_and_effort(self):
        expected = {"planner": "opus", "implementer": "sonnet", "reviewer": "opus"}
        for name, model in expected.items():
            front = frontmatter(ROOT / "agents" / f"{name}.md")
            self.assertIn(f"model: {model}\n", front, name)
            self.assertRegex(front, r"effort: (low|medium|high)\n", name)

    def test_skills_that_read_the_profile_may_read_the_plugin_folder(self):
        # Without this grant an unattended run is refused every file outside the project.
        for name in ("build", "app-bootstrap", "plan-epic", "task-format", "stack-profile", "domain-modeling", "adopt"):
            self.assertIn("allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/**)", frontmatter(SKILLS / name / "SKILL.md"), name)

    def test_build_passes_the_stack_notes(self):
        build = (SKILLS / "build" / "SKILL.md").read_text()
        self.assertIn("`Stack notes: <profile>/agents.md`", build)
        self.assertIn("`run_in_background: false`", build)  # keeps the read grant of allowed-tools
        for name in ("planner", "implementer", "reviewer"):
            self.assertIn("**stack notes**", (ROOT / "agents" / f"{name}.md").read_text())

    def test_agents_reach_the_projects_mcp_servers_only(self):
        for name in ("implementer", "reviewer"):
            path = ROOT / "agents" / f"{name}.md"
            self.assertNotRegex(frontmatter(path), r"(?m)^tools:")  # a `tools` list would leave the MCP servers out
            self.assertRegex(frontmatter(path), r"(?m)^disallowedTools: Agent, Skill,")
            self.assertIn("Use only the MCP servers the stack notes or `docs/STACK.md` name", path.read_text())

    def test_bundled_files_referenced_by_skills_exist(self):
        for skill_file in SKILLS.glob("*/SKILL.md"):
            for name in re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([\w./-]+\w)", skill_file.read_text()):
                self.assertTrue((ROOT / name).exists(), f"{skill_file}: {name}")

    def test_entry_points_set_their_model(self):
        expected = {"adopt": "opus", "app-bootstrap": "opus", "plan-epic": "opus", "build": "sonnet"}
        for name, model in expected.items():
            front = frontmatter(SKILLS / name / "SKILL.md")
            self.assertIn(f"model: {model}", front, name)
            self.assertIn("disable-model-invocation: true", front, name)


class WorkflowSafetyNetsTest(unittest.TestCase):
    def read(self, name):
        return (SKILLS / name / "SKILL.md").read_text()

    def test_build_refuses_half_bootstrapped_project(self):
        self.assertIn("Bootstrap incomplete: re-run /maker-kit:app-bootstrap to resume.", self.read("build"))

    def test_build_recovers_from_an_interrupted_run(self):
        text = self.read("build")
        self.assertIn("--untracked-files=all", text)
        self.assertIn("Every changed path is under `docs/tasks/` or `docs/plans/`", text)
        self.assertIn("never build on top of unknown changes", text)

    def test_build_moves_on_without_asking(self):
        text = self.read("build")
        self.assertIn("Go to §1 immediately.", text)
        self.assertIn("blocked/T-xxx", text)
        self.assertIn("skills/task-format/sizing.md", text)

    def test_bootstrap_resume_rules(self):
        text = self.read("app-bootstrap")
        self.assertIn("--skip-existing", text)
        self.assertIn("never re-ask a logged decision", text)
        self.assertIn("every remaining fill marker in every guided file", text)
        self.assertIn("needs owner: set the CI secrets", text)


class FlutterfireAllowedTest(unittest.TestCase):
    def test_t001_uses_flutterfire_non_interactively(self):
        text = (PROFILE / "tasks.md").read_text()
        for flag in ("flutterfire configure --project=", "--android-package-name=", "--ios-bundle-id=", "--yes"):
            self.assertIn(flag, text)

    def test_policy_allows_flutterfire_app_registration(self):
        guided = (PROFILE / "guided" / "AGENTS.md").read_text()
        workflow = (PROFILE / "fragments" / "owner-only.md").read_text()
        for text in (guided, workflow):
            self.assertIn("registering this app's Android/iOS apps with `flutterfire configure`", text)


class DocumentationTest(unittest.TestCase):
    def test_readme_lists_every_command(self):
        readme = (ROOT / "README.md").read_text()
        for skill in (ROOT / "skills").glob("*/SKILL.md"):
            self.assertIn(skill.parent.name, readme)
            if "disable-model-invocation: true" in skill.read_text():
                self.assertIn(f"/maker-kit:{skill.parent.name}", readme)

    def test_version_has_a_changelog_entry(self):
        version = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text())["version"]
        market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text())
        self.assertEqual(market["plugins"][0]["version"], version)
        self.assertIn(f"## {version} ", (ROOT / "CHANGELOG.md").read_text())

    def test_no_template_assumes_the_branch(self):
        folders = [ROOT / "skills/app-bootstrap/templates", ROOT / "skills/stack-profile/skeleton", ROOT / "stacks"]
        for path in (p for folder in folders for p in folder.rglob("*") if p.is_file()):
            if path.name in ("tasks.md", "build.md"):  # read by the skills, not rendered
                continue
            text = path.read_text(errors="replace")
            for fixed in ("`main`", "push origin main"):
                self.assertNotIn(fixed, text, path)


if __name__ == "__main__":
    unittest.main()
