# maker-kit

A Claude Code plugin that turns a product brief into a **Flutter + Firebase** app built by an autonomous agent loop: an Opus planner writes the plan of each medium or large task, a fresh Sonnet implementer builds it, a fresh Opus reviewer reviews it (at most 3 rounds, then the owner decides), and every approved task is one commit pushed to `main`, which builds a signed APK in GitHub Actions.

It packages a complete way of working: a relentless interview that writes the glossary and ADRs as it goes, a brand chosen from visual proposals, a full documentation set the agents follow, detailed tasks per epic, and the build loop.

## Requirements

Works on macOS, Linux and Windows (Windows: run Claude Code inside WSL, or with Git Bash, because the bootstrap and the CI helpers use POSIX shell commands).

| Needed | For |
|---|---|
| [Claude Code](https://claude.com/claude-code) | the plugin host |
| `git` and the GitHub CLI `gh` (logged in: `gh auth login`) | the repo, pushes, CI status |
| Python 3.9+ | `render.py`, `check_docs.py`, `contrast_check.py` |
| Flutter SDK (version pinned in `.maker-kit.json`) and the Dart SDK that ships with it | the app, built by the loop |
| Firebase CLI (`firebase`, logged in) and `flutterfire_cli` | project, database and app registration |
| A JDK with `keytool`, and `openssl` | the internal signing keystore |

iOS apps can be registered and developed from any OS, but building and running them needs macOS and Xcode. The CI workflow builds an Android APK.

## Install

In Claude Code, once per machine:

```
/plugin marketplace add mgabriele00/maker-kit
/plugin install maker-kit@maker-kit
```

If a clone fails on authentication: `gh auth login && gh auth setup-git`, and set `CLAUDE_CODE_PLUGIN_PREFER_HTTPS=1` if your SSH has no GitHub key.

Projects created with maker-kit declare the plugin in `.claude/settings.json`, so Claude Code offers to install it when anyone opens them on another machine.

## Use

| Command | Model | When |
|---|---|---|
| `/maker-kit:app-bootstrap <brief>` | Opus | Once, in an empty folder holding the brief. Interview → brand → GitHub repo, Firebase project and apps, keystore (each outward action after your yes) → docs → V0 tasks → first push. Resumable. |
| `/maker-kit:build [T-xxx \| --only T-xxx \| --dry-run]` | Sonnet | To build the current epic. Orchestrates `maker-kit:planner` (Opus), `maker-kit:implementer` (Sonnet) and `maker-kit:reviewer` (Opus), each with a clean context, and moves from task to task by itself. At the end of the epic it fixes the minor findings the reviews left open, then stops. It also stops on an escalation. |
| `/maker-kit:plan-epic [epic]` | Opus | After you approve an epic: interview on the next one, docs update, its tasks. |
| `/maker-kit:grill-with-docs`, `/maker-kit:grill-me` | session | Ad-hoc interviews on a design or a change. |
| `/maker-kit:brand-design` | session | Rebrand an existing project. |

Inside the plugin:

- `skills/grilling`, `skills/domain-modeling`, `skills/grill-with-docs`, `skills/grill-me`: the interview skills.
- `skills/task-format`: how tasks and the index are written (used by app-bootstrap and plan-epic).
- `skills/app-bootstrap/templates/generic`: technology-neutral files rendered with the project's values (WORKFLOW, settings and permissions).
- `skills/app-bootstrap/templates/guided`: document skeletons the bootstrap fills from the interview.
- `stacks/<stack>`: a **stack profile**, everything that depends on the technology. Today: `flutter-firebase`.
  - `outcomes.md`, `setup.md`, `tasks.md`: topics to decide, cloud setup steps, foundation tasks (read by the bootstrap and by plan-epic);
  - `build.md`, `agents.md`: preflight and generated files for the loop, rules for planner, implementer and reviewer;
  - `generic/`, `guided/`: files added to the core templates (CI workflow, Firebase config, layer checker, architecture, UI/UX…);
  - `fragments/`: the passages the core templates include with `{{> name}}`; `vars.json`: formats of the profile's variables.
- `skills/app-bootstrap/scripts`: `render.py` (templates), `check_docs.py` (links, BR/ADR ids, task graph, leftovers).
- `skills/brand-design/scripts/contrast_check.py`: WCAG AA check of the colour tokens.
- `skills/task-format/sizing.md`: how a task gets its size (S, M or L). S skips the Opus planner; tasks without a size get one when the loop reaches them.
- `agents/planner.md`, `agents/implementer.md`, `agents/reviewer.md`: the subagents of the build loop.

Safety: the build loop pushes only `main`, never forces, never sets secrets, never creates Firebase projects (it may register the app's own Android/iOS apps with `flutterfire configure`), deploys only rules and indexes. Only `app-bootstrap` creates cloud resources, one confirmed command at a time; billing and secrets stay with the owner.

## Update

`/plugin marketplace update maker-kit` (or turn on auto-update for the marketplace in `/plugin`). Projects keep the docs they were generated with; the skills and agents update for all projects.

## Develop

```bash
claude --plugin-dir .                     # try the working copy in a session (/reload-plugins after edits)
python3 -m unittest discover tests        # script and template tests
claude plugin validate . --strict         # manifest, skills, agents
```

Release: bump `version` in `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json`, add a line to `CHANGELOG.md`, commit, `claude plugin tag .`, push with tags.

## License

[MIT](LICENSE).
