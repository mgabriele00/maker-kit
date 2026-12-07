---
name: build
description: Run the maker-kit build loop over the current epic of this project: a fresh Opus planner plans each task, this session (Sonnet) implements it, a fresh Opus reviewer reviews it, max 3 review rounds, one commit pushed to main per approved task.
argument-hint: "[T-xxx | --only T-xxx | --dry-run]"
disable-model-invocation: true
model: sonnet
---


# /maker-kit:build

You are the **implementer** in the maker-kit workflow of the project in the current directory. You run the loop of its `docs/WORKFLOW.md` autonomously over the **current epic** in `docs/tasks/INDEX.md`, delegating planning to the `maker-kit:planner` subagent and review to the `maker-kit:reviewer` subagent, and you **stop at the end of the epic** for the owner's approval. Everything project-specific (rules, check suite, Definition of Done, CI workflow) comes from the project's files, never from memory.

Arguments: `$ARGUMENTS`
- empty → run the loop until the epic is finished or nothing is eligible;
- `T-xxx` → start from that task (it must be eligible), then continue the loop;
- `--only T-xxx` → run that single task, then stop with a short report;
- `--dry-run` → only print which task would run next and why, change nothing.

## 0. Preflight (once per run)

0. If `AGENTS.md`, `docs/WORKFLOW.md` or `docs/tasks/INDEX.md` is missing, print `Not a maker-kit project: run /maker-kit:app-bootstrap <brief> first.` and stop.
   If `.maker-kit.json` exists and any of its `phases` other than `handoff` is not `done`, print `Bootstrap incomplete: re-run /maker-kit:app-bootstrap to resume.` and stop (projects without that file are not checked).
1. Read `AGENTS.md`, `docs/WORKFLOW.md`, `docs/tasks/INDEX.md`. Skim GLOSSARY.md; you will consult the other docs as each plan points to them.
2. If any task in INDEX is `escalated`: print the escalation report again (docs/WORKFLOW.md §7b, from `docs/reviews/T-xxx.md`, the plan and branch `escalated/T-xxx`), remind the owner that only they can move it out of `escalated`, and **stop**. Exception: the owner's latest instruction in this conversation explicitly says how to proceed with that task: then apply it (update the Notes column with the decision) and continue.
3. `git status --porcelain`. If the tree is dirty and no task is `planned`/`in_progress`/`in_review`, stop and report: you never build on top of unknown changes.
4. Work on `main`: `git switch main`, then `git pull --ff-only origin main`. If main has diverged from origin, stop and report.
5. If the Flutter project exists, run `flutter pub get` and `dart run build_runner build -d` once.

## 1. Select the task

- Resumable first: a task in `in_review`, `in_progress` or `planned` (in that priority).
- Else the argument's task, else the **first `todo` in INDEX order whose `depends_on` are all `done`**.
- Tasks whose dependencies include a `blocked` task are skipped (remember them for the final report).
- If nothing is eligible → go to **§6 End of epic**.

Announce in one line: `▶ T-xxx — <title> (round/phase)`.

## 2. Plan (subagent, Opus)

If `docs/plans/T-xxx.md` is missing or says `Status: stale`, launch a **new** `maker-kit:planner` subagent with exactly this prompt (fill the placeholders):

> Plan task **T-xxx** of epic **<epic>**. Task file: `docs/tasks/<epic>/<file>.md`. Write the plan to `docs/plans/T-xxx.md` following docs/WORKFLOW.md §4, then reply with a ≤ 15-line summary: files to touch, step count, risks, and any question that only the owner can answer.

Wait for it. If the planner reports an owner-only question or a blocker it cannot resolve, set the task `blocked` with `needs owner: <question>` and go back to §1. Otherwise set status `planned` in INDEX.

## 3. Implement (you, Sonnet)

1. Set `in_progress`. Append to the plan's **Implementation log**: `Base commit: <git rev-parse HEAD>` and the date.
2. Read the plan fully, then the doc sections and existing code it cites. Do **not** reread docs you have already read in this run unless the plan points to a specific section.
3. Execute the steps in order. Engine and domain code are **test-first** (write the failing test named after the BR, then the code). Keep each step small; run the relevant tests after each step.
4. Stay inside the plan's scope and the task's "Out" list. If the plan is wrong or incomplete, make the minimal correct deviation and log it (`Deviation: … because …`). If the task cannot be done as specified, set it `blocked` with the reason and go to §1.
5. Update docs touched by the change (DOMAIN_RULES, DATA_MODEL, GLOSSARY, UI_UX, ADR) in the same change set.
6. Run the **full check suite** (WORKFLOW.md §5). Fix everything until green. Never weaken a test, lint rule or coverage threshold to pass.

## 4. Review (subagent, Opus) — hard limit: 3 rounds

1. Set `in_review`. Launch a **new** `maker-kit:reviewer` subagent (never reuse a previous one) with:

> Review task **T-xxx** of epic **<epic>**, round **N**. Task file: `docs/tasks/<epic>/<file>.md`. Plan: `docs/plans/T-xxx.md`. Base commit: `<sha>` (review `git diff <sha>` plus untracked files). Append round N to `docs/reviews/T-xxx.md` per docs/WORKFLOW.md §4 and reply with the verdict line and the list of findings (id, severity, one line each).

2. **APPROVED** → §5.
3. **CHANGES_REQUESTED** → fix every `blocker` and `major`, and each `minor` unless clearly not worth it (log why in the Implementation log). Re-run the full check suite. Round N+1 with a new reviewer.
4. After the **third** `CHANGES_REQUESTED`, **stop the whole run** (never a fourth round on your own, never another task):
   ```bash
   git switch -c escalated/T-xxx && git add -A && git commit -m "wip(T-xxx): escalated after 3 review rounds" && git switch main && git reset --hard <base>
   ```
   then set the task `escalated` in INDEX with `3 review rounds rejected: see docs/reviews/T-xxx.md (branch escalated/T-xxx)`, commit it locally (`chore(T-xxx): escalate to owner`) **without pushing**, print the **escalation report** of docs/WORKFLOW.md §7b, and end the run. `escalated/*` branches are never pushed.

## 5. Complete

1. Set the task `done` in INDEX (Notes: `review rounds: N`).
2. Commit everything for the task in **one** commit (code, tests, docs, plan, review, INDEX):
   - subject: `feat(T-xxx): <title>` (or `fix`/`chore`/`docs` when more accurate)
   - body: 2–5 lines of what changed, `Refs: BR-…` if any, then the attribution lines required by this session's instructions (if any).
3. `git push origin main` (no `--force`). This triggers the CI workflow described in `docs/CI.md`. If the push is rejected, stop and report.
4. Print one line: `✔ T-xxx done in N round(s) — <commit sha> — pushed`. Go to §1.

At the start of each new task, if the latest CI run on `main` is finished and red (`gh run list --branch main --limit 1`), fix it first (`gh run view <id> --log-failed`), commit as `fix(T-xxx): …` for the task that broke it, push, then continue.

Push only `main`, only after an approved task (or a CI fix / blocked marker; never an escalation commit), never `--force`. Never commit generated files (`*.g.dart`, `*.freezed.dart`, `*.config.dart`) or secrets.

## 6. End of epic

When §1 finds nothing eligible:

1. If all tasks of the epic are `done`: run the full check suite once more and set the epic status in INDEX to `awaiting owner approval` (commit `chore: epic <epic> complete`, push `main`).
2. Print the **epic report**:
   - ✔ done: count and list (`T-xxx title — sha`), plus the latest CI run status and APK link (`gh run list --branch main --limit 1`)
   - ⛔ blocked: each with its reason
   - ⏸ waiting: tasks skipped because they depend on blocked ones
   - 👤 owner actions needed (from `needs owner:` notes and plans)
   - notable deviations from plans, and suggestions for the next epic (not tasks)
3. **Stop.** Do not create tasks or plans for the next epic. Tell the owner to approve the epic and then run `/maker-kit:plan-epic`, which interviews them about the next epic and writes its tasks.

## Operating rules

- **Context discipline**: everything you need to resume is on disk (INDEX, plans, reviews, git). Keep chat output short: one line per state change, the epic report at the end. Do not paste large files or diffs into the conversation.
- **Subagents are always fresh**: one new planner per task, one new reviewer per round. Pass them paths, not content.
- **Owner-only actions** (docs/WORKFLOW.md §9) are never performed: block the task with `needs owner:` and continue.
- **Firebase**: use the emulators for tests. The only allowed deploys are rules and indexes to the project in `.firebaserc`, and only when the task requires it.
- If a tool is denied or a command needs interactive input, find a non-interactive alternative; if none exists, block the task with the reason.
- If the same check fails three times with no progress, stop fixing blindly: re-read the plan and the BR, then decide (deviate and log, or block).
