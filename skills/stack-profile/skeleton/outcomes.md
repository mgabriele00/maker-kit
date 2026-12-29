# Outcomes of this stack

Read by app-bootstrap together with its own outcomes.md.

## Topics to decide

| Topic | Decided means |
|---|---|
| `T:features` | Feature or module folders of each component, extra libraries needed. |
| `T:platforms` | Browsers, devices, operating systems and minimum versions; or API only. |
| `T:app-id` | Display name (exact spelling), package and repository names, domain names. |
| `T:environments` | Which environments exist now and when others arrive; what runs locally. |
| `T:services` | For each external service: account and project, region, plan, spending alert, what it is used for. |
| `T:rules` | Who may read and write what, enforced where, recorded in an ADR. |
| `T:engine` | Whether business rules get a module or package of their own, free of framework and I/O, and its name. |
| `T:data` | Entities, tables or collections, keys, derived fields and their single writer, write invariants, indexes, migrations. |
| `T:git-ci` | GitHub repo (owner/name, private), what CI produces, how it is deployed and by whom. |

<!-- fill S: extra topics these services need decided, as table rows above, or delete this marker -->

## State file entries

- `vars`: <!-- fill S: names used by this profile's files, with defaults, or "none" -->
- `flags`: `UI` (default true; false when no component has a user interface: the brand phase is skipped and UI_UX says so).
- `setup`: <!-- fill S: one entry per step of setup.md -->

## Files that must exist at the end

- Generic (rendered): `.mcp.json`, `.github/workflows/ci.yml`, `tool/checks.py`, `docs/CI.md`.
- `docs/STACK.md`, written by `stack_profile.py write`.
- The ADR on access rules (`T:rules`) and the one on the choice of the stack.
