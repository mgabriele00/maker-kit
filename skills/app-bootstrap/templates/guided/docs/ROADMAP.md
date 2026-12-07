# <App name> — Roadmap

## How the roadmap works

- Work is organised in **epics** (V0, PRE-PROD, V1, …). Only the **current epic** is broken down into detailed, ready-to-implement **tasks** (`docs/tasks/<EPIC>/T-xxx-*.md`, indexed in [tasks/INDEX.md](tasks/INDEX.md)).
- Later epics are described here only as **goals and candidate features**. They are **not commitments**: their content will change with what testing teaches us.
- **When an epic ends**, `/maker-kit:build` stops and reports. The owner reviews the result and approves the closure; only then `/maker-kit:plan-epic` (interview + docs update) revises the next epic here and breaks it into tasks. No agent creates tasks for a future epic on its own.
- Any change of scope is recorded here (and in an ADR when it meets the ADR bar), in the same commit as the updated tasks.

## V0 — <!-- fill T:roadmap: epic name --> (current)

**Goal**: <!-- fill T:roadmap -->
**Content**: see [PRODUCT.md §5](PRODUCT.md#5-v0-scope). **Tasks**: <!-- fill T:roadmap: count and milestones --> in [tasks/INDEX.md](tasks/INDEX.md).
**Exit criteria**: all V0 tasks `done` (or explicitly descoped by the owner), end-to-end test green, test build distributed.

## PRE-PROD — Production hardening (before any public release)

**Goal**: make the app safe to publish. **Candidates**: flavors (`dev`/`prod`) and a second Firebase project, full security rules with schema validation and their tests, App Check, store listings and signing, privacy policy. <!-- fill T:environments: adjust to the interview's environment plan. -->

<!-- fill T:roadmap: one `## V<n> — <name>` section per later epic: goal and candidate features, no tasks. -->

## Open questions (tracked)

| Question | Needed by |
|---|---|
| <!-- fill T:roadmap: questions the interview left open on purpose --> | |
