# maker-kit

A Claude Code plugin that turns a product brief into a **Flutter + Firebase** app built by an autonomous agent loop: an Opus planner writes each task's plan, a Sonnet session implements it, a fresh Opus reviewer reviews it (at most 3 rounds, then the owner decides), and every approved task is one commit pushed to `main`, which builds a signed APK in GitHub Actions.

It packages the method used to build Stokko: a relentless interview that writes the glossary and ADRs as it goes, a brand chosen from visual proposals, a full documentation set the agents follow, detailed tasks per epic, and the build loop.

## Install

Once per Mac (the repo is private: Claude Code uses your git credentials):

```
/plugin marketplace add mgabriele00/maker-kit
/plugin install maker-kit@maker-kit
```

If the install fails on authentication: `gh auth login && gh auth setup-git`, and set `CLAUDE_CODE_PLUGIN_PREFER_HTTPS=1` if your SSH has no GitHub key.

Projects created with maker-kit declare the plugin in `.claude/settings.json`, so Claude Code offers to install it when you open them on another Mac.

## Use

| Command | Model | When |
|---|---|---|
| `/maker-kit:app-bootstrap <brief>` | Opus | Once, in an empty folder holding the brief. Interview → brand → GitHub repo, Firebase project and apps, keystore (each outward action after your yes) → docs → V0 tasks → first push. Resumable. |
| `/maker-kit:build [T-xxx \| --only T-xxx \| --dry-run]` | Sonnet | To build the current epic. Launches `maker-kit:planner` and `maker-kit:reviewer` (Opus) itself. Stops at the end of the epic or on an escalation. |
| `/maker-kit:plan-epic [epic]` | Opus | After you approve an epic: interview on the next one, docs update, its tasks. |
| `/maker-kit:grill-with-docs`, `/maker-kit:grill-me` | session | Ad-hoc interviews on a design or a change. |
| `/maker-kit:brand-design` | session | Rebrand an existing project. |

Inside the plugin:

- `skills/grilling`, `skills/domain-modeling`, `skills/grill-with-docs`, `skills/grill-me`: the interview skills.
- `skills/task-format`: how tasks and the index are written (used by app-bootstrap and plan-epic).
- `skills/app-bootstrap/templates/generic`: files rendered with the project's values (CI workflow, WORKFLOW, CI docs, settings and permissions, Firebase config, ownership-only rules, layer checker).
- `skills/app-bootstrap/templates/guided`: document skeletons the bootstrap fills from the interview.
- `skills/app-bootstrap/scripts`: `render.py` (templates), `check_docs.py` (links, BR/ADR ids, task graph, leftovers).
- `skills/brand-design/scripts/contrast_check.py`: WCAG AA check of the colour tokens.
- `agents/planner.md`, `agents/reviewer.md`: the Opus subagents of the build loop.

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
