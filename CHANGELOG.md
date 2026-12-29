# Changelog

## 0.5.0 — unreleased

- New command `/maker-kit:adopt`: brings an existing project to maker-kit without changing its code. Rules and documents are deduced from the code; every intent and every doubt is settled by the owner with the `grilling` interview, recorded in `.maker-kit/deductions.json`, and checked by a script.
- `stack.json` can describe an existing project (`existing`), proven on a clean clone, and the errors it already has (`allow`), which may only decrease.
- The build loop can work on a branch other than `main` (`vars.BRANCH`) and open a pull request per epic, for projects where a push to `main` deploys or is not allowed. Without GitHub the owner merges the branch; pushing the base branch is denied in both cases.
- The loop works in projects without CI, relying on the local checks.
- New projects no longer get contradictory instructions about pushing blocked markers and CI repairs.
- `render.py --incoming` writes the new version of existing files aside, to be merged.

## 0.4.0 — 2026-12-29

Projects with several components: a frontend with its API, or microservices in different languages, in one repository.

- `stack.json` describes each component with its own generators and checks, the **contracts** between them, and the checks of the whole project. Several components without contracts, or without a check that runs them together, cannot be approved.
- `tool/checks.py --base <commit>` checks the components a change touches, both sides of a changed contract, and everything that depends on them.
- CI runs one job per component in parallel, plus one for the whole project.
- Tasks name the components they change (`components:`), checked by `check_docs.py`. Foundation tasks include a thin path through all the components before any feature.
- Guide for the choices that matter with several components: data ownership, compatible contracts, retries, events.

## 0.3.0 — 2026-12-29

Projects on any stack.

- New skill `stack-profile`, used by a new phase of app-bootstrap right after the brief: it chooses the stack with the owner, researches current versions, generators, practices and official MCP servers on the web, and writes the project's own profile in `.maker-kit/stack/`, with `docs/STACK.md` generated from it. The bundled Flutter + Firebase profile is still used when that is the choice.
- Commands are proven before the owner approves them: `stack_profile.py prove` creates the project in a throwaway folder and runs scaffold, generators and checks. A command that did not run, or changed since, cannot be approved without a written reason.
- MCP servers must be the vendor's own: documented on the vendor's domain, https or an exact package version, no secret in any file. `stack_profile.py check` refuses anything else.
- Projects on their own profile run their checks with `tool/checks.py`, locally and in CI.
- Files that a generator can create are created with it: the implementer and the reviewer check it.
- plan-epic refreshes the research for what the epic touches.
- brand-design no longer assumes Material 3, and is skipped for projects without a UI.

## 0.2.0 — 2026-12-29

First step towards projects on any stack. What maker-kit generates for Flutter + Firebase does not change.

- Everything that depends on the technology moved out of the core (skills, agents, templates) into a **stack profile**, `stacks/flutter-firebase/`. A test keeps technology names out of the core templates, the build loop and the agents' instructions.
- `.maker-kit.json` has a `stack` field. Projects without it keep working as `flutter-firebase`.
- `render.py` completes the core templates with the profile (`--kind generic|guided`, `--only <path>`) and now also creates the guided files.
- The implementer and the reviewer can use MCP servers. Their tool list left them out before.
- The loop may read the plugin's own files and run its end-of-epic script without a permission prompt, which stopped unattended runs. Subagents run in the foreground so that this permission lasts for the whole run.

## 0.1.6 — 2026-12-17

- `/maker-kit:build` resumes by itself after an interruption while a plan was being written, while task files were being updated, or just before the commit of an approved task. Before, it stopped and reported unknown changes. It still stops when it finds code it cannot account for.

## 0.1.5 — 2026-12-17

- End-of-epic cleanup: when every task of an epic is done, `epic_cleanup.py` collects the minor findings still open in the reviews, and the follow-ups noted in the plans, into cleanup tasks (at most 25 items each). The loop builds and reviews them before it asks for the epic's approval. It also picks up tasks finished with earlier versions.

## 0.1.4 — 2026-12-16

Lower token use in the build loop:

- `/maker-kit:build` is now an orchestrator. A new `maker-kit:implementer` subagent (Sonnet) builds each task and each round of fixes with a clean context; the loop still moves from task to task by itself.
- Tasks have a `size` (S, M, L), set when they are written or, in older projects, when the loop reaches them. Size S skips the Opus planner.
- Plans are limited to 8 KB (M) or 12 KB (L) and point to code and docs instead of copying them.
- Review rounds 2 and 3 cover only what changed. The reviewer runs the full suite once, right before approving.
- The implementer goes through a checklist of the most common rejection causes before review.
- The agents set their own effort.

Fixes:

- Partial work of a blocked task goes to a local `blocked/T-xxx` branch instead of staying in the tree.
- The escalation report reads the review from the escalation branch.
- The check suite and the preflight generate the engine package's code.
- The steps of the loop live only in the plugin; `docs/WORKFLOW.md` keeps what is specific to the project. Older projects keep working: the plugin wins where the two differ.

## 0.1.3 — 2026-12-08

- MIT license.

## 0.1.2 — 2026-12-08

- README is product-neutral and lists requirements for macOS, Linux and Windows (WSL/Git Bash); templates no longer say "Mac"; test fixtures use a fictional app.

## 0.1.1 — 2026-12-07

- The build loop may register the app's own Android/iOS apps with `flutterfire configure` (non-interactive flags in T-001); creating Firebase projects stays with the owner.
- Review fixes: var validation and `--skip-existing` in render.py, fill markers in code fences, keystore read denied, no assumed Firebase services, resume and preflight safety nets.

## 0.1.0 — 2026-12-07

- First version: app-bootstrap, build, plan-epic, brand-design, task-format, interview skills, planner and reviewer agents.
