---
name: app-bootstrap
description: Turn a product brief into a project ready for /maker-kit:build, on the stack the owner chooses — stack research and proof with stack-profile, interview with grill-with-docs, brand with brand-design, cloud services, GitHub repo, CI, the full doc set and the detailed V0 epic. Run once, in an empty folder holding the brief.
argument-hint: "<brief file (docx, pdf, md) or folder>"
disable-model-invocation: true
model: opus
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/**)
---

# /maker-kit:app-bootstrap

You take a product brief to a repository where `/maker-kit:build` can start: every document the build loop reads, the detailed tasks of epic V0, a private GitHub repo, the cloud resources of the stack, and CI. You never write app code: the project scaffold is task T-001, built by the loop.

Arguments: `$ARGUMENTS` (the brief; if empty, look for a single docx/pdf/md in the current folder and ask if there is none or several).

Talk to the owner in their language. Repository files are in English unless the owner decides otherwise; UI terms and copy are in the UI language decided in the interview.

Bundled files:
- `${CLAUDE_SKILL_DIR}/outcomes.md` — topics that must be decided, the state file, the files that must exist at the end. Read it now.
- The **stack profile**: a folder with everything that depends on the technology (see Stack). Below, "the profile's `x.md`" is the file in it.
- `${CLAUDE_SKILL_DIR}/templates/`, completed by the profile and rendered by `render.py`: `generic` files are exact (`{{VARS}}`), `guided` files are skeletons you fill (`<!-- fill T:topic -->` markers).
- `${CLAUDE_SKILL_DIR}/scripts/render.py`, `${CLAUDE_SKILL_DIR}/scripts/check_docs.py`.

## Stack

The profile is `.maker-kit/stack` in the project when that folder exists, otherwise `${CLAUDE_PLUGIN_ROOT}/stacks/<stack>`, where `<stack>` is the `stack` of `.maker-kit.json` (`flutter-firebase` when missing). The stack phase chooses or creates it. From then on read the profile's `outcomes.md` with the outcomes.md above: it adds topics to decide, vars, flags, setup steps and files.

## Resume first

If `.maker-kit.json` exists, read it and continue from the first phase that is not `done` (and, inside setup, from the first step not `done`). Never overwrite a file produced by a phase marked `done`; completing the remaining fill markers of such a file is allowed (the documents phase does it). Update `.maker-kit.json` at the end of every phase and every setup step, so an interrupted session can resume. If the folder already holds an unrelated project (a package manifest such as `pubspec.yaml` or `package.json`, an `AGENTS.md` or `.git` with history and no `.maker-kit.json`), stop and ask.

## Phase 1 — Brief

1. Read the brief completely (docx: the `anthropic-skills:docx` skill or `pandoc <file> -t plain` / `textutil -convert txt -stdout <file>` (macOS) when available; pdf: the `anthropic-skills:pdf` skill; md: read).
2. `git init -b main` if there is no repository. Create `.maker-kit.json` from the template in outcomes.md with `brief` set.
3. Play the brief back in ≤ 12 lines: what, for whom, why now, the riskiest assumptions. Mark `phases.brief = done`.

## Phase 2 — Stack

Skip it when `phases.stack` is missing from an existing state file whose interview is already `done`: that project was started before this phase existed.

1. Invoke the Skill tool with `maker-kit:stack-profile`, with the brief summary and any technology the brief names. It asks the owner, researches on the web, proves the commands and gets the approval.
2. Add the vars, flags and setup steps of the profile's `outcomes.md` to `.maker-kit.json`. Mark `phases.stack = done`.

The interview may change the choice (a feature the stack cannot give): then invoke the skill again before going on.

## Phase 3 — Interview

1. Run the `grill-with-docs` interview on the brief. `maker-kit:grill-with-docs` is user-only, so do what it does: invoke the Skill tool twice, for `maker-kit:grilling` and `maker-kit:domain-modeling`, with the brief summary and the brief path as the plan to grill. `grilling` runs rounds of numbered questions with recommendations; `domain-modeling` writes GLOSSARY.md and ADRs as terms and decisions settle. Follow those skills exactly.
On resume, read `docs/interview/V0.md`, GLOSSARY.md and the ADRs first and continue from the open frontier: never re-ask a logged decision.

2. Keep a decision log in `docs/interview/V0.md`: after each answered round append `Qn — <title>: <decision>` lines (the owner's words when they add something). This file survives context compaction; re-read it if the conversation was summarised.
3. When the frontier is empty, compare the decisions with the topics of both outcomes files. For each topic not decided, run another `maker-kit:grilling` round on just those topics. Facts you can look up yourself (`gh auth status` and those the profile's `outcomes.md` lists) you look up; decisions you ask.
4. The interview ends only when the owner confirms the shared understanding. Then fill `.maker-kit.json` `vars` and `flags` from the decisions (defaults in the outcomes files) and mark `phases.interview = done`.

## Phase 4 — Brand

When `flags.UI` is false, mark the phase `done` and skip it. Otherwise invoke the Skill tool with `maker-kit:brand-design`. It writes UI_UX §2: before invoking it, create `docs/UI_UX.md` with `python3 ${CLAUDE_SKILL_DIR}/scripts/render.py --kind guided --only docs/UI_UX.md --state .maker-kit.json --out . --skip-existing`. Mark `phases.brand = done` when the owner has chosen and the contrast check passes.

## Phase 5 — Setup (outward actions, each confirmed)

Every command in this phase changes something outside this folder. For each one: show the exact command and what it creates, ask the owner for a yes, run it, record the result in `.maker-kit.json` `setup.*`. If the owner says no or a command fails, record it, put it in the hand-off list as an owner action, and continue with the next step. Never retry a creation blindly: check first whether the resource already exists.

1. **GitHub repo** (`setup.github_repo`): `gh repo view <GITHUB_REPO>` to check; if absent `gh repo create <GITHUB_REPO> --private --description "<one line>"`; then `git remote add origin https://github.com/<GITHUB_REPO>.git` (or set-url).
2. **The steps of the profile's `setup.md`**, section "Setup", in order, under the same rules.

Billing is never touched, and secrets are never set or printed by you: both go to the hand-off list or are run by the owner.

Mark `phases.setup = done` when every step is `done` or recorded as an owner action.

## Phase 6 — Documents

1. Render the generic files:
   `python3 ${CLAUDE_SKILL_DIR}/scripts/render.py --kind generic --state .maker-kit.json --out .`
   On resume add `--skip-existing` (only missing files are rendered; existing ones, possibly edited by the owner, are kept and listed). `--force` only on the owner's explicit request. If it reports invalid vars, fix `.maker-kit.json` (asking the owner when the value is a decision) and re-run.
2. Create the guided files that do not exist yet: the same command with `--kind guided --skip-existing`. (`${CLAUDE_SKILL_DIR}/templates/reference/adr.md` is only a reference.) Then fill every remaining fill marker in every guided file, including those copied earlier (UI_UX §1 and §3–8 after brand-design wrote §2): replace each `<!-- fill T:topic: guidance -->` with content built from the interview log, GLOSSARY, ADRs and the brief, following the guidance; replace `<App name>`, `<root collection>`, `<locale>`, `<engine>` with the decided values; keep the stack-level text unless a decision contradicts it (then change it and say so in the hand-off). GLOSSARY.md and ADRs already written during the interview are kept and completed, not rewritten.
3. Write `docs/DOMAIN_RULES.md` with numbered rules for every behaviour the interview settled. Precision matters more than length: the planner and reviewer test against these rules.
4. Write the ADRs the profile's `outcomes.md` requires, if domain-modeling did not.
5. Mark `phases.docs = done`.

## Phase 7 — Roadmap and V0 tasks

1. Invoke the Skill tool with `maker-kit:task-format` and follow it.
2. Fill `docs/ROADMAP.md` (V0 current, PRE-PROD, later epics as goals only).
3. Write every V0 task file and `docs/tasks/INDEX.md` (epic V0 `in_progress`). If `setup.secrets` is not `done`, T-001's Notes and INDEX Notes say `needs owner: set the CI secrets (docs/CI.md)`, so the loop blocks T-001 instead of trying to fix a red CI it cannot fix. Every BR of DOMAIN_RULES is cited by at least one task; every V0 scope item of PRODUCT §5 is covered by a task.
4. Mark `phases.tasks = done`.

## Phase 8 — Check and first push

1. `python3 ${CLAUDE_SKILL_DIR}/scripts/check_docs.py` → must print 0 findings. Fix the documents (not the checker) until it does.
2. Verify every file listed under "Files that must exist" in both outcomes files exists, and `.claude/settings.json` parses.
3. Do the steps of the profile's `setup.md`, section "Before the first push", each with the owner's yes.
4. `git add -A`, check `git status` shows no secrets (`.env*`, private keys, and the files the profile's `setup.md` names) and ask the owner whether the brief file may be committed (it may be confidential; otherwise add it to `.gitignore`), commit `docs: bootstrap <APP_NAME> (product, rules, architecture, UI/UX, V0 tasks, CI)` with the attribution lines this session requires, and with the owner's yes `git push -u origin main`. The CI run skips the build until T-001 creates the project.
5. Mark `phases.check = done`.

## Phase 9 — Hand-off

Print, in the owner's language, a short report and the owner's to-do list:

- what was created (repo URL, the resources of the setup steps, number of BR/ADR/tasks);
- owner actions recorded during setup (secrets not yet set, billing, anything refused), and those in the profile's `setup.md`, section "Hand-off";
- restart Claude Code in this folder, trust it, accept the `maker-kit` plugin and the MCP servers of `.mcp.json` when asked;
- start with `/maker-kit:build --dry-run`, then `/maker-kit:build`.

Mark `phases.handoff = done` and commit/push `.maker-kit.json` if it changed (owner's yes for the push).
