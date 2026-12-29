---
name: adopt
description: Bring an existing project to maker-kit without changing its code — survey, state of its checks, stack profile and documents deduced from the code, an interview with grilling on every doubt, and a first epic for the gaps, so that /maker-kit:build and /maker-kit:plan-epic work on it.
argument-hint: "[notes on the project or on what comes next]"
disable-model-invocation: true
model: opus
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/**) Bash(python3 ${CLAUDE_PLUGIN_ROOT}/skills/adopt/scripts/adopt.py *)
---

# /maker-kit:adopt

You take a project that already exists to the point where `/maker-kit:build` can work on it. You read its code; you never change it: problems become tasks. What maker-kit needs is **deduced from the code and settled by the owner**.

Arguments: `$ARGUMENTS` (the owner's notes, may be empty). Talk to the owner in their language; files are in the language the project's documents already use, English if there are none.

`<adopt>` is `python3 ${CLAUDE_PLUGIN_ROOT}/skills/adopt/scripts/adopt.py`; `<scripts>` is `${CLAUDE_PLUGIN_ROOT}/skills/app-bootstrap/scripts`. Read `${CLAUDE_PLUGIN_ROOT}/skills/app-bootstrap/outcomes.md` now: topics, state file and final files are the same, except what this file says.

## The rule that comes first: never guess

The code says what happens, not what was wanted. **Whenever you doubt a deduction, in any phase, you ask the owner with a `grilling` interview**: invoke the Skill tool with `maker-kit:grilling` (the engine of `/maker-kit:grill-me`) on that doubt. You do not write the doubtful statement in a document, pick the likelier reading, or leave a "probably" behind.

Every deduction is an entry of `.maker-kit/deductions.json` (format: `<adopt>` docstring; read the first 25 lines of the script):

- **`fact`**: what the code *is*, read directly, with file and line. No question needed, unless you doubt it.
- **`intent`**: what it is *for*: business rules, who may do what, reasons, priorities, whether a behaviour is wanted. **Always** settled by the owner, even when it looks obvious.

It is a doubt, among others, when: code, tests, comments and documents disagree; the same thing is done in two ways; a number or a condition has no explanation; a name does not match what it does; code looks dead or unfinished; an access check is missing or differs from its neighbours; you would write "seems", "probably" or "presumably".

How to ask, on top of the `grilling` format:

- Show the evidence (`file:line`) and what happens today, with an example in the owner's words, not in code. Recommend an answer and say why.
- One doubt, one question. Rules that are clear, tested and coherent may be confirmed together: one question that lists them all, so that the owner can correct any.
- Offer the outcomes that exist: it is wanted, it should be different (how?), it is a bug, I do not know.
- An answer that opens new doubts leads to another round. Do not stop at a number of questions: stop when `<adopt> doubts` prints 0 and the owner confirms the shared understanding.
- If the owner is tired, save and stop: the command resumes from here. Never close the rest by yourself.

After each round append `Qn — <title>: <decision>` to `docs/interview/ADOPT.md` and update the entries: `confirmed`, `corrected` (statement rewritten as the owner said), `bug` (`goes_to`: its task), `unknown` (`goes_to`: the open question in ROADMAP), with `answer: "Qn"`.

## Resume first

`.maker-kit.json` with `"adopted": true` → go on from the first phase not `done`; never re-ask a logged decision. If it exists without `adopted`, or `docs/tasks/INDEX.md` exists already, this is a maker-kit project: say so and stop. No code in the folder → `/maker-kit:app-bootstrap`. Several repositories → adopt one at a time; say that work across them is not covered.

## Phase 1 — Survey (`phases.survey`)

1. `<adopt> survey`. Then read the README, the documents, the agent instructions, the manifests, the CI, and enough code to know the components, the entry points and the main flows. In a large repository read by component, structure before bodies.
2. The tree must be clean: with uncommitted work ask the owner to commit or stash it, never do it for them.
3. Files that may hold secrets: tell the owner the paths, never the contents. Rotating and removing them is an owner action and a task.
4. Settle with the owner, through `grilling`:
   - **What does a push to the default branch start?** Integrations may live outside the repository. If it deploys or publishes, if the branch is protected, or if other people work on it: working branch `maker-kit`, one pull request per epic (`flags.PR` true, only with a repository on GitHub; otherwise the owner merges the branch). Otherwise the default branch, only if the owner prefers it.
   - What this adoption is for and what comes next.
5. `git switch -c maker-kit` from the default branch (`maker-kit-adopt` when the working branch will be the default one). Note the starting commit in the state as `adopted_from`. Create `.maker-kit.json`: the template of outcomes.md with `"adopted": true`, `flags.ADOPTED` true, `vars.BRANCH`, `vars.BASE_BRANCH`, `flags.PR`, `flags.UI`, no `brief`, and the phases of this file (`survey, stack, interview, documents, files, tasks, check, handoff`).

## Phase 2 — Stack and checks (`phases.stack`)

Invoke the Skill tool with `maker-kit:stack-profile`, saying it is an **existing project**: it follows its section of that name. The result describes the stack and the architecture the project **has**, not the ones maker-kit would choose, and records the errors that are already there.

## Phase 3 — Deductions and interview (`phases.interview`)

1. Go through the topics of both outcomes files. For each write the deductions you can draw, with evidence. Look for rules in validation, conditions, database constraints, access checks, scheduled jobs, tests, and error messages.
2. Draft with `maker-kit:domain-modeling` the glossary the code already speaks: two names for one thing, or one name for two, is a doubt.
3. `<adopt> doubts`, then `grilling` until it prints 0, as the rule above says. Include what the code cannot contain: who uses it, what hurts today, what comes next.
4. ADRs only for choices whose reason the owner told you; never invent a reason.

## Phase 4 — Documents (`phases.documents`)

1. `python3 <scripts>/render.py --kind guided --state .maker-kit.json --out . --incoming .maker-kit/incoming`. Files that exist are left alone; their new version waits in `.maker-kit/incoming/`.
2. Fill the markers from the settled deductions only. A gap you find while writing is a new doubt: record it, ask, then write. Describe what exists: ARCHITECTURE is today's structure, DATA_MODEL today's schema, UI_UX today's look and tokens (brand-design is not run). Rules are written as they should be; one that the code breaks today says so and names its task.
3. Existing documents stay where they are and are linked; do not write twice what they already say well.

## Phase 5 — Files (`phases.files`)

1. The same command with `--kind generic`.
2. For each file in `.maker-kit/incoming/` merge by hand into the existing one, then delete the incoming copy. The project's own instructions, permission rules, MCP servers and ignores are **kept**; what maker-kit adds goes next to them. Two that contradict each other are a doubt. `README.md` is never changed: delete its incoming copy.
3. CI: the project's workflows stay as they are. Add the profile's `ci.yml` only if nothing runs the same checks, and only with the owner's yes; otherwise remove it and describe the existing CI in `docs/CI.md`, or write there that the project has no CI: the loop then relies on the local checks. CI must run on pushes to `vars.BRANCH`: if it does not, propose the one-line change.
4. Show the owner the differences of the files that existed and wait for a yes. Say plainly what `.claude/settings.json` will allow without asking. If writing it is refused, the owner copies it from the incoming folder: do not look for a way around.

## Phase 6 — Roadmap and first epic (`phases.tasks`)

1. Invoke the Skill tool with `maker-kit:task-format`. The first epic is `ADOPT`, in `docs/tasks/ADOPT/`; there is no scaffold task. Candidates, most dangerous first: secrets in the repository, `bug` deductions, missing access checks, tests that fix today's behaviour before it is changed, checks that do not run, errors in `allow`, a rule without tests.
2. Ask the owner which of these belong in the epic, with a recommendation: small, about 3 to 8 tasks. The rest and what comes next goes to ROADMAP; existing backlogs are linked, not copied.
3. A task that fixes errors in `allow` shortens or removes that entry in `stack.json`, nothing else: `docs/STACK.md` does not change. Tasks use only commands of the project, never scripts of the plugin, which the implementer may not run. Work on files the permissions deny (`.env*`, `.env.example` included) is an owner action, written in Notes as `needs owner: …`.
4. ROADMAP open questions hold every `unknown`.

## Phase 7 — Check (`phases.check`)

All three must report 0 findings. Fix the documents, never the scripts:

- `<adopt> check --base <adopted_from>`: no open doubt, no code changed, no rule lost, nothing left to merge;
- `python3 ${CLAUDE_PLUGIN_ROOT}/skills/stack-profile/scripts/stack_profile.py check`;
- `python3 <scripts>/check_docs.py`. Findings in documents that existed before are listed to the owner, not fixed.

Then set the phase `done` and commit on the adoption branch `docs: adopt maker-kit`, with the attribution lines this session requires. No push yet.

## Phase 8 — Hand-off (`phases.handoff`)

1. Show: what was deduced, confirmed and corrected; bugs and secrets found; errors already there, by check; owner actions; the tasks of the epic.
2. Ask whether to push the branch. Working branch `maker-kit`: push it, that is where the loop works. Working branch = default branch: the owner merges `maker-kit-adopt` or tells you to; warn again about what a push starts.
3. Restart Claude Code, accept the plugin and the MCP servers, then `/maker-kit:build --dry-run` and `/maker-kit:build --only <first task>` before the whole epic.
