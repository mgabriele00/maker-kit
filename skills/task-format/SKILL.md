---
name: task-format
description: How to write the task index and task files of a maker-kit project (docs/tasks/INDEX.md, docs/tasks/<epic>/T-xxx-*.md). Use when app-bootstrap writes the V0 tasks, adopt the ADOPT ones, or plan-epic writes the tasks of a later epic.
user-invocable: false
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/**)
---

# Task format

Tasks are what `/maker-kit:build` executes: a fresh Opus planner turns one task file into a plan (for size S the implementer writes a mini-plan itself), a fresh Sonnet implementer builds it, a fresh Opus reviewer checks it against the task's acceptance criteria and the Definition of Done in `docs/WORKFLOW.md`. Write each task so that a planner who has never seen the interview can plan it from the task file plus the docs it cites.

## Sizing

- One task = one deliverable a reviewer can approve or reject on its own, about a day of implementer work or less.
- Split where a reviewer could reject one part and approve the other (e.g. a rules service vs. the screen that uses it). Do not split setup, wiring or docs away from the deliverable that needs them.
- Every task gets a `size` (S, M or L), which decides how it is planned. Read `${CLAUDE_PLUGIN_ROOT}/skills/task-format/sizing.md` and apply its table to each task.
- Every acceptance criterion is checkable by a test, a command or reading a named file. "Works well" is not a criterion.
- Ids are `T-001`, `T-002`, … and **continue across epics** (V1 starts after the last V0 id). A deleted id is never reused.
- With several components, a task changes one, or a contract with both its sides when they cannot be separated. Order the work so that it can be checked at every step: contract, provider, consumer.
- Dependencies point only to earlier tasks. Keep the graph shallow: depend on what the task really consumes, so independent work can proceed when something is blocked.

## Order (milestones)

The technology comes from the **stack profile**: `<profile>/tasks.md`, where `<profile>` is `.maker-kit/stack` in the project when that folder exists, otherwise `${CLAUDE_PLUGIN_ROOT}/stacks/<stack>`, where `<stack>` is the `stack` of `.maker-kit.json` (`flutter-firebase` when missing). Read it now: it details T-001 and the other M0 tasks.

Group tasks into milestones `M0, M1, …`, in this order, skipping what the app does not need:

1. **M0 Foundations**
   - **T-001 Project scaffold** (always first), created with the stack's own generators;
   - the other foundation tasks of the profile.
   - with several components: a scaffold task for each (T-001 is the first, with the shared root files), the contracts, and one **thin path through all of them** before any feature.
2. **Rules** (engine or domain services), one task per coherent group of BR, test-first, before the screens that need them.
3. **Account** (auth, onboarding, settings, account deletion) when the app has accounts.
4. **Features** in dependency order: data layer before the screens that read it.
5. **Reports / polish / pilot**: analytics completeness, adaptive layouts, accessibility pass and end-to-end test, release readiness.
6. **Last task of V0: CI hardening** (cache, timing, artifact naming, failure summaries; whatever the epic taught).

## INDEX.md

`docs/tasks/INDEX.md` is the only place where status lives. Layout:

```markdown
# Task index

Single source of truth for task status. Updated by `/maker-kit:build` after every state change; humans may edit it too.
Statuses: `todo` · `planned` · `in_progress` · `in_review` · `done` · `blocked` · `escalated` (review limit hit: loop stopped, owner decides). Rules: [WORKFLOW.md](../WORKFLOW.md).

## Epic V0 — status: `in_progress`

### M0 Foundations

| Task | Title | Depends on | Status | Notes |
|---|---|---|---|---|
| [T-001](V0/T-001-<kebab-title>.md) | <Title> | — | todo | |
| [T-002](V0/T-002-<kebab-title>.md) | <Title> | T-001 | todo | |
```

- Epic status values: `in_progress`, `awaiting owner approval`, `approved`. Only one epic is `in_progress`.
- `Depends on` is `—` or a comma-separated list of ids. New tasks start `todo` with empty Notes.
- A later epic is appended as a new `## Epic <id> — status: …` section below the previous ones; earlier sections stay as history.

## Task file

Path `docs/tasks/<epic>/T-xxx-<kebab-title>.md` (kebab title ≤ 50 characters, ASCII). Exact structure:

```markdown
---
id: T-xxx
title: <Title>
epic: <epic id>
milestone: M<n> <Milestone name>
size: <S|M|L>
components: [<name>]
depends_on: [T-yyy, T-zzz]
rules: [BR-xx, BR-xx.y]
---

# T-xxx — <Title>

**Milestone**: M<n> <Milestone name> · **Size**: <S|M|L> · **Depends on**: T-yyy, T-zzz (or none) · **Rules**: BR-xx, BR-xx.y (or none)

## Goal

<One or two sentences: what exists after this task that did not before, in glossary terms.>

## Scope

### In

- <concrete items: classes/screens/collections/behaviours, with the names the docs use>

### Out

- <what a reasonable implementer might add but must not, with the task that does it: "Reversal and return (T-011)">

## Acceptance criteria

- [ ] <checkable statement; scenario criteria carry concrete numbers from DOMAIN_RULES>
- [ ] Definition of Done of [WORKFLOW.md](../../WORKFLOW.md#definition-of-done) met

## Tests required

- <test cases the reviewer will look for, named after the BR they prove>

## References

- [GLOSSARY.md](../../../GLOSSARY.md) · [DOMAIN_RULES.md](../../DOMAIN_RULES.md) · [ARCHITECTURE.md](../../ARCHITECTURE.md) · [DATA_MODEL.md](../../DATA_MODEL.md) · [UI_UX.md](../../UI_UX.md)

## Notes

<optional: owner decisions, pitfalls, which MCP/CLI to use, actions that need the owner>
```

Rules for the content:

- `components` lists the components of `docs/STACK.md` the task changes; omit it when the project has one component or a bundled profile.
- `rules` lists every BR the task implements or must respect; each must exist in `docs/DOMAIN_RULES.md`. UI tasks cite the UI_UX sections (`UI_UX §6.2`) in Scope.
- Use glossary code names in Scope (classes, fields) and glossary UI terms for screens and copy.
- Anything only the owner can do (billing, store accounts, secrets, new cloud projects) is written in Notes as `needs owner: …`, so the build loop blocks instead of improvising.
- No implementation plan in the task: the planner, or the implementer for size S, writes that.

## After writing

1. `python3 ${CLAUDE_PLUGIN_ROOT}/skills/app-bootstrap/scripts/check_docs.py` from the project root must report 0 findings (links, BR ids, dependency cycles, unknown dependencies, id mismatches, missing sizes).
2. Update `docs/ROADMAP.md` with the epic's task count and milestones.
3. Tell the owner the split by size (how many S, M, L) and the reason for each L.
