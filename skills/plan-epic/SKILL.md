---
name: plan-epic
description: Plan the next epic of a maker-kit project after the owner approved the previous one — interview with grill-with-docs scoped to the epic, update roadmap, rules, data model, UI/UX and ADRs, write the epic's tasks and INDEX section.
argument-hint: "[epic id, e.g. V1 or PRE-PROD]"
disable-model-invocation: true
model: opus
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/**)
---

# /maker-kit:plan-epic

You turn one epic of `docs/ROADMAP.md` into detailed tasks that `/maker-kit:build` can run, the same way app-bootstrap wrote V0. You do not write app code.

Arguments: `$ARGUMENTS` (the epic id; if empty, the first epic after the last one in `docs/tasks/INDEX.md`, confirmed with the owner).

Talk to the owner in their language; repository files follow the project's existing languages.

## 1. Preconditions

1. `AGENTS.md`, `docs/WORKFLOW.md`, `docs/ROADMAP.md`, `docs/tasks/INDEX.md` must exist; otherwise say this is not a maker-kit project and stop.
2. `<branch>` is `vars.BRANCH` of `.maker-kit.json` (`main` when missing), `<base>` is `vars.BASE_BRANCH`. Working tree clean, on `<branch>`, `git pull --ff-only origin <branch>`. When they differ, the previous epic must already be in `<base>` (if it is not, ask the owner to merge it); then `git fetch origin` and `git merge origin/<base>`. Resolve conflicts only in `docs/`; for any other, stop and report.
3. The last epic in INDEX must be `awaiting owner approval` or `approved`. If it is `in_progress`, stop: tasks remain (suggest `/maker-kit:build`). If a task is `escalated`, stop and point to it.
4. Ask the owner to confirm the approval of the previous epic, then set it `approved` in INDEX.

## 2. Context

Read: the stack profile's `tasks.md` (the profile is `.maker-kit/stack` in the project when that folder exists, otherwise `${CLAUDE_PLUGIN_ROOT}/stacks/<stack>`, where `<stack>` is the `stack` of `.maker-kit.json` (`flutter-firebase` when missing)), `docs/STACK.md` if it exists, ROADMAP (the epic's goal and candidates, open questions), INDEX and the previous epic's notes (blocked tasks, deviations), the end-of-epic report if the owner pastes it, PRODUCT, GLOSSARY, DOMAIN_RULES, DATA_MODEL, UI_UX, the ADRs, `docs/interview/*.md`. Look at the code that exists (features, engine services, design-system components) so the tasks build on it.

Play back in ≤ 12 lines: what the epic is for, what exists, what was left open.

## 3. Interview

1. Run the `grill-with-docs` interview on the epic (it is user-only, so do what it does: invoke the Skill tool twice, for `maker-kit:grilling` and `maker-kit:domain-modeling`): scope in and out, new rules and their edge cases, data changes and migrations, UI flows, owner-only actions (new services, billing, store accounts). GLOSSARY and ADRs are updated as decisions settle.
2. Log decisions in `docs/interview/<epic>.md` (`Qn — <title>: <decision>`) after each round.
3. End only when the owner confirms the shared understanding.
4. Then invoke the Skill tool with `maker-kit:stack-profile` for its **Refresh**: newer versions, advisories and official tools for what the epic touches, and any technology or service the interview added.

## 4. Documents

Update in place, keeping numbering stable (never reuse a BR or ADR number): PRODUCT (scope of the epic), DOMAIN_RULES (new `BR-xx` areas or rules), DATA_MODEL (collections, fields, `schemaVersion` bumps and migrations, indexes; also the files the profile names), UI_UX (screens, flows, components), ARCHITECTURE (features, libraries, analytics events), ROADMAP (this epic becomes current; later epics revised only where the interview changed them). For the pre-production epic follow the profile's section "Pre-production epic". Creating cloud projects stays an owner action, written in task Notes as `needs owner: …`.

## 5. Tasks

1. Invoke the Skill tool with `maker-kit:task-format` and follow it: ids continue after the highest existing id; a new `## Epic <id> — status: \`in_progress\`` section in INDEX; task files in `docs/tasks/<epic>/`.
2. Every new or changed BR is cited by a task; every scope item of the epic is covered.
3. Run `python3 ${CLAUDE_PLUGIN_ROOT}/skills/app-bootstrap/scripts/check_docs.py` until it reports 0 findings.

## 6. Commit

`git add -A`, commit `docs(<epic>): plan epic <epic>` with the attribution lines this session requires, and with the owner's yes `git push origin <branch>`. Tell the owner the next step is `/maker-kit:build --dry-run`, then `/maker-kit:build`.
