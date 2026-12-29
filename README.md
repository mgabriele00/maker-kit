# maker-kit

A Claude Code plugin that takes a product brief, or **a project you already have**, and builds it on any stack, from a mobile app to a set of microservices, with an autonomous agent loop: an Opus planner writes the plan of each medium or large task, a fresh Sonnet implementer builds it, a fresh Opus reviewer reviews it (at most 3 rounds, then the owner decides), and every approved task is one commit, pushed to the working branch and checked by your CI.

It packages a complete way of working: a stack researched on the web and proven before you approve it, a relentless interview that writes the glossary and ADRs as it goes, a brand chosen from visual proposals, a full documentation set the agents follow, detailed tasks per epic, and the build loop.

## Requirements

Works on macOS, Linux and Windows (Windows: run Claude Code inside WSL, or with Git Bash, because the bootstrap and the CI helpers use POSIX shell commands).

| Needed | For |
|---|---|
| [Claude Code](https://claude.com/claude-code) | the plugin host |
| `git` | everything |
| The GitHub CLI `gh` (logged in: `gh auth login`) | the repository, CI status and pull requests; an existing project without GitHub can do without it |
| Python 3.9+ | the plugin's scripts and the projects' `tool/checks.py` |
| The tools of your stack | proving its commands and building the app; the bootstrap tells you what is missing |

For the bundled Flutter + Firebase profile:

| Needed | For |
|---|---|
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

Projects created or adopted with maker-kit declare the plugin in `.claude/settings.json`, so Claude Code offers to install it when anyone opens them on another machine.

## Use

| Command | Model | When |
|---|---|---|
| `/maker-kit:app-bootstrap <brief>` | Opus | Once, in an empty folder holding the brief. Stack → interview → brand → GitHub repo and cloud services (each outward action after your yes) → docs → V0 tasks → first push. Resumable. |
| `/maker-kit:adopt [notes]` | Opus | Once, in a project that already exists. Survey → stack and checks as they are → rules and documents deduced from the code, with an interview on every doubt → first epic. It changes no code of the app. Resumable. |
| `/maker-kit:build [T-xxx \| --only T-xxx \| --dry-run]` | Sonnet | To build the current epic. Orchestrates `maker-kit:planner` (Opus), `maker-kit:implementer` (Sonnet) and `maker-kit:reviewer` (Opus), each with a clean context, and moves from task to task by itself. At the end of the epic it fixes the minor findings the reviews left open, then stops. It also stops on an escalation. |
| `/maker-kit:plan-epic [epic]` | Opus | After you approve an epic: interview on the next one, docs update, its tasks. |
| `/maker-kit:grill-with-docs`, `/maker-kit:grill-me` | session | Ad-hoc interviews on a design or a change. |
| `/maker-kit:stack-profile` | session | Research and prove a stack, or refresh the one of a project. |
| `/maker-kit:brand-design` | session | Rebrand an existing project. |

## Existing projects

`/maker-kit:adopt` brings a project you already have to the same way of working:

- **It never guesses.** What the code *is* (versions, tables, routes) is read with file and line. What it is *for* (rules, permissions, whether a behaviour is wanted) is always confirmed by you, and every doubt goes through the `grill-me` interview. A script refuses to close the adoption while one is open.
- **It changes no code of the app.** It works on a branch and writes only documents, settings and its check runner (`tool/checks.py`), next to what you have. Before you approve them, it shows the changes to files that existed, permissions included. Bugs and gaps become the tasks of a first epic.
- **It accepts the state of things.** Checks run on a clean clone. Errors that are already there are recorded in `.maker-kit/stack/stack.json`: they do not stop the loop, and they can only decrease.
- **It respects your releases.** When a push to the default branch deploys, or the branch is protected, the loop works on a `maker-kit` branch and you bring each epic to the default branch: with a pull request the loop opens on GitHub, or with a merge of your own.

Start with `/maker-kit:build --only <task>` on a small task before running a whole epic. If you stop halfway, the same command resumes.

One repository at a time.

## Any stack

Right after the brief, `stack-profile`:

1. **Chooses** the technologies with you, from the brief or from 2–3 options with a recommendation.
2. **Researches** them on the vendors' own pages: current versions, official generators, linters, tests, practices.
3. **Finds the official MCP servers** of the services you use (Supabase, Stripe…) and asks you the configuration. A server the vendor does not document is never used; packages have an exact version; secrets stay in your environment, never in a file.
4. **Proves the commands**: it creates the project in a throwaway folder with the generators (`create-next-app`, `flutter create`, `supabase migration new`…) and runs lint, tests and build. Nothing is created in the cloud. What cannot run on your machine is listed with the reason.
5. Shows you the result to **approve**, and saves it in the project: `.maker-kit/stack/` and `docs/STACK.md`.

From then on the agents create files with those generators and the reviewer rejects boilerplate written by hand. `/maker-kit:plan-epic` repeats the research for what each new epic touches.

**Several components** (a frontend and its API, microservices) live in one repository. Each has its own stack, checks and CI job; contracts between them (OpenAPI, protobuf, events) are files that come before the code; a change is checked in the components it touches and in those that depend on them; at least one check runs them together.

Inside the plugin:

- `skills/grilling`, `skills/domain-modeling`, `skills/grill-with-docs`, `skills/grill-me`: the interview skills.
- `skills/task-format`: how tasks and the index are written (used by app-bootstrap, adopt and plan-epic).
- `skills/app-bootstrap/templates/generic`: technology-neutral files rendered with the project's values (WORKFLOW, settings and permissions).
- `skills/app-bootstrap/templates/guided`: document skeletons the bootstrap fills from the interview.
- `stacks/<stack>`: a **stack profile**, everything that depends on the technology. `flutter-firebase` is bundled; for other stacks the bootstrap writes one with the same shape in the project.
  - `outcomes.md`, `setup.md`, `tasks.md`: topics to decide, cloud setup steps, foundation tasks (read by the bootstrap and by plan-epic);
  - `build.md`, `agents.md`: preflight and generated files for the loop, rules for planner, implementer and reviewer;
  - `generic/`, `guided/`: files added to the core templates (CI workflow, Firebase config, layer checker, architecture, UI/UX…);
  - `fragments/`: the passages the core templates include with `{{> name}}`; `vars.json`: formats of the profile's variables.
- `skills/app-bootstrap/scripts`: `render.py` (templates), `check_docs.py` (links, BR/ADR ids, task graph, leftovers).
- `skills/adopt/scripts/adopt.py`: what is in an existing repository, the deductions still to settle, and the checks that close an adoption.
- `skills/stack-profile/skeleton`: the empty profile; `scripts/stack_profile.py`: registry lookup, proof and checks of a profile.
- `skills/brand-design/scripts/contrast_check.py`: WCAG AA check of the colour tokens.
- `skills/task-format/sizing.md`: how a task gets its size (S, M or L). S skips the Opus planner; tasks without a size get one when the loop reaches them.
- `agents/planner.md`, `agents/implementer.md`, `agents/reviewer.md`: the subagents of the build loop.

Safety: the build loop pushes only the working branch (`main` in new projects), never forces, never merges pull requests, never sets secrets, never creates cloud projects, deploys nothing (with Firebase: only rules and indexes, and it may register the app's own Android/iOS apps with `flutterfire configure`). Only `app-bootstrap` creates cloud resources, one confirmed command at a time; billing and secrets stay with the owner.

## Update

`/plugin marketplace update maker-kit` (or turn on auto-update for the marketplace in `/plugin`). Projects keep the docs and settings they were generated with; the skills and agents update for all projects.

## Develop

```bash
claude --plugin-dir .                     # try the working copy in a session (/reload-plugins after edits)
python3 -m unittest discover tests        # script and template tests
claude plugin validate . --strict         # manifest, skills, agents
```

Release: bump `version` in `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json`, add a line to `CHANGELOG.md`, commit, `claude plugin tag .`, push with tags.

## License

[MIT](LICENSE).
