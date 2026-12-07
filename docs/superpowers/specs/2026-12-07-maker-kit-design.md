# maker-kit — design

Date: 2026-12-07 · Owner: Gabriele · Status: draft (builder-checked), awaiting owner approval

## 1. Intent

The owner built **Stokko** (`~/Documents/Development/stokko`) with a method that works:

1. start from a general product document (brief);
2. an interview with `grill-with-docs` that sharpens product and domain while writing GLOSSARY and ADRs;
3. a brand and UI direction chosen from visual proposals;
4. the full doc set (product, domain rules, architecture, data model, UI/UX, ADRs, roadmap, detailed V0 tasks, AGENTS.md);
5. setup: Firebase project, CI that builds a signed APK on every push, permissions;
6. an autonomous build loop: an Opus planner writes each task's plan, the Sonnet main session implements, a fresh Opus reviewer reviews; max 3 review rounds, then everything stops and escalates; every approved task is one commit pushed to `main`.

The owner wants to reuse this method for **every new app**, always with the same stack (Flutter + Firebase, clean architecture, Cubit), and wants improvements made while working on one project to reach the others.

**maker-kit** is a Claude Code **plugin** in its own private GitHub repo (`mgabriele00/maker-kit`), which also acts as its own marketplace.

## 2. Goals, non-goals, anti-goals

Goals
- One command turns a brief into a project ready for the build loop, the same way Stokko was made.
- One command runs the build loop in any project bootstrapped this way.
- One command plans each later epic (V1, V2…) into tasks in the same format, so the method holds beyond V0.
- Installable on any Mac with two `/plugin` commands; versioned; updates reach every project.
- Nothing project-specific inside the plugin's command and agents: they read project facts from the project's own `AGENTS.md`, `docs/WORKFLOW.md`, `docs/tasks/INDEX.md`.

Non-goals
- Other stacks (web, backend-only, React Native). The stack is fixed.
- A fixed questionnaire. The interview is always `grill-with-docs`, generated from the brief each time.
- Generating app code during bootstrap. Code starts with the first task (T-001 scaffold) inside the build loop.
- Migrating Stokko now (see §8).

Anti-goals (failure even if it "works")
- The bootstrap asks a canned list of questions that ignores the brief.
- Templates force Stokko's domain onto other apps (inventory words, BR numbering about stock, an `engine` package where none is needed).
- Agents get more power than in Stokko (force push, secrets, billing, project creation without the owner).

## 3. Constraints

- Claude Code plugin layout: `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `skills/<name>/SKILL.md`, `commands/*.md`, `agents/*.md`. Plugin components are namespaced: `/maker-kit:build`, skill `maker-kit:grilling`, subagent `maker-kit:planner`.
- Private repo: install and update use the owner's git credentials (`gh` is logged in as `mgabriele00`). Background auto-update of a private marketplace needs a `GITHUB_TOKEN` in the environment; otherwise `/plugin marketplace update maker-kit`.
- Models: `app-bootstrap` and `plan-epic` run as **Opus** (`model: opus` in frontmatter) and do the whole job, interview included; `build` runs as Sonnet (`model: sonnet`), planner and reviewer as Opus.
- Repo files in English; the conversation with the owner follows the owner's language. Each project's UI language is decided in its interview.
- Same security posture as Stokko (its `.claude/settings.json`, AGENTS.md "Boundaries", WORKFLOW §9).

## 4. Approaches considered

| Approach | Trade-off | Verdict |
|---|---|---|
| **Plugin in its own GitHub repo** (also its marketplace) | Installable anywhere, versioned, one place to improve; namespaced names | **Chosen by the owner** |
| Files copied into `~/.claude` | Fastest; only this Mac, no versions, improvements drift | Rejected |
| GitHub template repo | Good skeleton; every project carries a diverging copy of the loop | Rejected |

Interview skills: export `grill-with-docs`, `grilling`, `domain-modeling`, `grill-me` **as they are** (separate skills) rather than merging them into one. They stay identical to the originals and usable alone; the only change is that `grill-with-docs` and `grill-me` call the namespaced names (`maker-kit:grilling`, `maker-kit:domain-modeling`). Chosen by the owner ("use always grill-with-docs with the skills it calls; include them or export them to the repo").

## 5. Design

### 5.1 Repo layout

```
maker-kit/
  .claude-plugin/
    plugin.json                 name maker-kit, semver version, description, author
    marketplace.json            marketplace "maker-kit" listing the plugin at source "./"
  skills/
    grill-with-docs/            exported; calls maker-kit:grilling + maker-kit:domain-modeling
    grilling/                   exported verbatim
    domain-modeling/            exported with GLOSSARY-FORMAT.md, ADR-FORMAT.md
    grill-me/                   exported; calls maker-kit:grilling
    app-bootstrap/
      SKILL.md                  the orchestrator (5.2)
      outcomes.md               what must exist and be decided at the end (no questions)
      templates/                skeletons with {{placeholders}} and "fill from interview" sections
      scripts/check_docs.py     cross-reference checker (links, BR ids, ADR ids, glossary terms)
    plan-epic/
      SKILL.md                  later epics: interview + ROADMAP + INDEX + task files (5.6)
    task-format/              shared reference, not user-invocable: how to write INDEX and task files
      SKILL.md
    brand-design/
      SKILL.md                  brand proposals on a canvas, choice, tokens, logo (5.4)
      scripts/contrast_check.py AA contrast over a token table
  commands/
    build.md                    the generic loop (5.3)
  agents/
    planner.md                  Opus, writes only docs/plans/T-xxx.md
    reviewer.md                 Opus, writes only docs/reviews/T-xxx.md
  docs/superpowers/specs/       this design
  README.md                     install, use, update, what each piece does
  CHANGELOG.md
```

### 5.2 `/maker-kit:app-bootstrap <brief>`

Run in an empty (or brief-only) folder. Phases, in Stokko's order:

1. **Read the brief** (docx, pdf, md; uses the docx/pdf skills when needed). Summarise it back in a few lines.
2. **Interview**: invoke `maker-kit:grill-with-docs` with the brief as context. Questions come from the brief every time, in rounds, with recommendations. `outcomes.md` lists only the **topics that must be decided** before closing (vision and target, V0 scope and out-of-scope, platforms and form factors, app id, languages and currency, account model, offline needs, environments and flavors, Firebase services and region, security-rule stance until pre-prod, cost limits, whether a pure-Dart engine package is needed, analytics, brand direction, roadmap shape and epic approval rule, git and CI). If one is still open when the frontier empties, `grilling` runs another round on it. GLOSSARY and ADRs are written during the interview by `domain-modeling`. The phase ends only when the owner confirms the shared understanding.
3. **Brand and UI**: invoke `maker-kit:brand-design`. Output: brand section and tokens of `docs/UI_UX.md`, logo SVGs in `docs/design/`.
4. **Generate the doc set** from templates + interview: `docs/PRODUCT.md`, `docs/DOMAIN_RULES.md` (BR-xx.y), `docs/ARCHITECTURE.md`, `docs/DATA_MODEL.md`, `docs/UI_UX.md` (rest), `docs/ROADMAP.md`, `docs/WORKFLOW.md`, `docs/CI.md`, `docs/tasks/INDEX.md` + detailed V0 task files (T-001 is always the Flutter scaffold + Firebase wiring + signing; the last V0 task is CI hardening), `AGENTS.md`, `CLAUDE.md`, `README.md`, `docs/plans/.gitkeep`, `docs/reviews/.gitkeep`.
5. **Setup**, each outward step confirmed by the owner first:
   - `git init`, `.gitignore`, GitHub private repo via `gh repo create` (owner confirms name);
   - Firebase, **run by app-bootstrap itself** (Opus, owner present) with the `firebase` CLI, each command shown and run only after the owner's yes: `firebase projects:create`, Firestore database in the chosen region, `firebase apps:create ANDROID` and `IOS` with the app id; then `firebase.json`, `.firebaserc`, ownership-only `firestore.rules`, empty indexes, deploy rules. Blaze/billing stays the owner's action. One Firebase project until the pre-production epic (flavors), unless the interview decides otherwise. These permissions exist only for the bootstrap session: the project's `.claude/settings.json` keeps denying project/app creation to the build loop, so T-001 finds the apps already registered and only runs `flutterfire configure` against them;
   - Android signing: generate the internal keystore in `~/.<project>/` (never in the repo), then print the `gh secret set` commands for the owner to run with `!` (agents never set secrets);
   - `.github/workflows/android-apk.yml`, `.claude/settings.json` (permissions as Stokko + `enabledPlugins`/`extraKnownMarketplaces` for maker-kit), `.mcp.json` (dart MCP), `tool/check_layers.dart` deferred to T-001 if no Flutter project yet.
6. **Check**: `scripts/check_docs.py` must pass; then the first commit and `git push -u origin main` (owner confirms).
7. **Hand-off**: print the owner's to-do list (Blaze, backup keystore, restart Claude Code, run `/maker-kit:build --dry-run`).

V0 is fully written (ROADMAP with all epics, detailed V0 tasks) before the build loop starts; task files follow `maker-kit:task-format`.

Resumable: each phase writes its outputs to disk; re-running the skill detects what exists and continues from the first incomplete phase.

### 5.3 `/maker-kit:build [T-xxx | --only T-xxx | --dry-run]`

Stokko's `stokko-build.md` made generic:
- reads `AGENTS.md`, `docs/WORKFLOW.md`, `docs/tasks/INDEX.md` of the current repo (refuses to run, with a hint to run app-bootstrap, if they are missing);
- launches a **fresh** `maker-kit:planner` per task and a **fresh** `maker-kit:reviewer` per round;
- same states, same 3-round hard limit and escalation (local `escalated/T-xxx` branch, never pushed), same one-commit-per-task + `git push origin main`, same red-CI-first rule, same end-of-epic stop;
- project-specific bits (check suite, coverage thresholds, layer rules, engine package or not) come from the project's WORKFLOW §5 and Definition of Done, never hard-coded in the command;
- the commit attribution trailer is whatever the session instructions require (not hard-coded).

Planner and reviewer are Stokko's agents with "Stokko" removed: they read the project's AGENTS.md, WORKFLOW §4/§5, GLOSSARY, task file; same write boundaries, same output formats.

### 5.3b End of epic

`build`'s end-of-epic report tells the owner to approve and then run `/maker-kit:plan-epic`.

### 5.4 `maker-kit:brand-design`

The procedure used for Stokko, made a skill:
1. ask for the brand's personality in the owner's words (one open question), plus any colour or logo dislikes;
2. publish a canvas artifact with 3–4 directions (palette light/dark, type pairing, logo mark, app icon, a sample screen) via the artifacts server;
3. iterate until one direction is chosen;
4. write the token tables (Material 3 roles, light and dark), check AA contrast with `contrast_check.py` (fail = adjust), write the logo/app-icon SVGs and `docs/design/README.md`.

### 5.5 Templates: generic vs filled

Generic (copied, only names substituted): WORKFLOW (states, loop, 3-round rule, plan/review formats, git, escalation report, owner-only actions), CI.md + `android-apk.yml`, `.claude/settings.json`, `.gitignore`, ownership-only `firestore.rules`, AGENTS.md skeleton (rule list header, commands, boundaries), task file format, ADR format.

Filled from the interview: PRODUCT, GLOSSARY, DOMAIN_RULES, ARCHITECTURE feature table and optional engine section, DATA_MODEL, UI_UX screens/flows, ROADMAP, the tasks, AGENTS.md "non-negotiable rules" specific to the domain.

The Stokko files are the source for the templates; Stokko-specific content (inventory, implicit production, cost snapshot, Italian glossary terms) is removed, not generalised.

### 5.6 `/maker-kit:plan-epic [epic]` (Opus)

For every epic after V0, once the owner approved the previous one:
1. read ROADMAP, INDEX, the end-of-epic report, GLOSSARY, DOMAIN_RULES, open questions;
2. `maker-kit:grill-with-docs` focused on that epic (scope, rules, UI, data changes);
3. update ROADMAP, DOMAIN_RULES/DATA_MODEL/UI_UX/ADRs as decided, write the epic's task files and INDEX rows following `maker-kit:task-format`, set the epic as current;
4. run `check_docs.py`, commit and push `main` (owner confirms).

## 6. Install and update

```
/plugin marketplace add mgabriele00/maker-kit
/plugin install maker-kit@maker-kit
/plugin marketplace update maker-kit      # pull new versions
```
Every bootstrapped project's `.claude/settings.json` declares the marketplace and enables the plugin, so opening it on a Mac without maker-kit prompts the install.

Improving the method: change maker-kit, bump `version` in `plugin.json`, add a CHANGELOG line, push. Project docs generated from templates (WORKFLOW, CI) do not auto-update; a future `maker-kit:sync-docs` could diff them against the templates (not in v1).

## 7. Decided by the owner

- Plugin in its own repo (approach 1); repo folder `~/Documents/Development/maker-kit`.
- Always `grill-with-docs` and the skills it calls, exported into the plugin; no canned questions.
- Two entry points: `app-bootstrap` once, then `build`; the agents ship in the plugin and are launched by `build`.
- Same stack (Flutter + Firebase, clean architecture, Cubit), same agentic workflow, structures, UI design procedure.
- app-bootstrap runs on Opus, does everything and writes the whole V0 epic before the build loop starts.
- Firebase project creation and Android/iOS app registration are done by app-bootstrap with the CLI, each command after the owner's yes; the build loop never gets that power.

## 8. Calls made by Claude (correct if wrong)

- Name `maker-kit`; GitHub repo `mgabriele00/maker-kit`, private.
- Stokko keeps its local command/agents until the end of its V0 epic, then migrates to the plugin.
- After maker-kit works, the duplicate user-level copies in `~/.claude/skills` (grill-with-docs, grilling, domain-modeling, grill-me) are removed, with the owner's confirmation.
- The pure-Dart engine package is optional, decided in the interview.
- Bootstrap never writes app code; T-001 creates the Flutter project.
- A third entry point `/maker-kit:plan-epic` (Opus) for epics after V0, sharing the task-writing rules with app-bootstrap through `maker-kit:task-format`.

## 9. Left to the builder

- Exact template wording, placeholder syntax, check_docs.py rules.
- How app-bootstrap detects completed phases (file presence vs a `docs/.bootstrap-state` marker).
- Verifying plugin namespacing of subagents and `model:` frontmatter on plugin skills/commands against the current Claude Code docs.
