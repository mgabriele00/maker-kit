---
name: app-bootstrap
description: Turn a product brief into a Flutter + Firebase project ready for /maker-kit:build — interview with grill-with-docs, brand with brand-design, Firebase project and apps, GitHub repo, signing, CI, the full doc set and the detailed V0 epic. Run once, in an empty folder holding the brief.
argument-hint: "<brief file (docx, pdf, md) or folder>"
disable-model-invocation: true
model: opus
---

# /maker-kit:app-bootstrap

You take a product brief to a repository where `/maker-kit:build` can start: every document the build loop reads, the detailed tasks of epic V0, a Firebase project with its apps registered, a private GitHub repo, signing material and CI. You never write app code: the Flutter project is task T-001, built by the loop.

Arguments: `$ARGUMENTS` (the brief; if empty, look for a single docx/pdf/md in the current folder and ask if there is none or several).

Talk to the owner in their language. Repository files are in English unless the owner decides otherwise; UI terms and copy are in the UI language decided in the interview.

Bundled files:
- `${CLAUDE_SKILL_DIR}/outcomes.md` — topics that must be decided, the state file, the files that must exist at the end. Read it now.
- `${CLAUDE_SKILL_DIR}/templates/generic/` — rendered by `render.py` (exact files with `{{VARS}}`).
- `${CLAUDE_SKILL_DIR}/templates/guided/` — skeletons you fill (`<!-- fill T:topic -->` markers).
- `${CLAUDE_SKILL_DIR}/scripts/render.py`, `${CLAUDE_SKILL_DIR}/scripts/check_docs.py`.

## Resume first

If `.maker-kit.json` exists, read it and continue from the first phase that is not `done` (and, inside setup, from the first step not `done`). Never overwrite a file produced by a phase marked `done`; completing the remaining fill markers of such a file is allowed (phase 5 does it). Update `.maker-kit.json` at the end of every phase and every setup step, so an interrupted session can resume. If the folder already holds an unrelated project (a `pubspec.yaml`, `AGENTS.md` or `.git` with history and no `.maker-kit.json`), stop and ask.

## Phase 1 — Brief

1. Read the brief completely (docx: the `anthropic-skills:docx` skill or `pandoc <file> -t plain` / `textutil -convert txt -stdout <file>` (macOS) when available; pdf: the `anthropic-skills:pdf` skill; md: read).
2. `git init -b main` if there is no repository. Create `.maker-kit.json` from the template in outcomes.md with `brief` set.
3. Play the brief back in ≤ 12 lines: what, for whom, why now, the riskiest assumptions. Mark `phases.brief = done`.

## Phase 2 — Interview

1. Run the `grill-with-docs` interview on the brief. `maker-kit:grill-with-docs` is user-only, so do what it does: invoke the Skill tool twice, for `maker-kit:grilling` and `maker-kit:domain-modeling`, with the brief summary and the brief path as the plan to grill. `grilling` runs rounds of numbered questions with recommendations; `domain-modeling` writes GLOSSARY.md and ADRs as terms and decisions settle. Follow those skills exactly.
On resume, read `docs/interview/V0.md`, GLOSSARY.md and the ADRs first and continue from the open frontier: never re-ask a logged decision.

2. Keep a decision log in `docs/interview/V0.md`: after each answered round append `Qn — <title>: <decision>` lines (the owner's words when they add something). This file survives context compaction; re-read it if the conversation was summarised.
3. When the frontier is empty, compare the decisions with the topics of outcomes.md. For each topic not decided, run another `maker-kit:grilling` round on just those topics. Facts you can look up yourself (local Flutter version, `gh auth status`, `firebase projects:list`, whether a Firebase project id is free) you look up; decisions you ask.
4. The interview ends only when the owner confirms the shared understanding. Then fill `.maker-kit.json` `vars` and `flags` from the decisions (defaults in outcomes.md) and mark `phases.interview = done`.

## Phase 3 — Brand

Invoke the Skill tool with `maker-kit:brand-design`. It writes UI_UX §2: before invoking it, copy `${CLAUDE_SKILL_DIR}/templates/guided/docs/UI_UX.md` to `docs/UI_UX.md` if it does not exist. Mark `phases.brand = done` when the owner has chosen and the contrast check passes.

## Phase 4 — Setup (outward actions, each confirmed)

Every command in this phase changes something outside this folder. For each one: show the exact command and what it creates, ask the owner for a yes, run it, record the result in `.maker-kit.json` `setup.*`. If the owner says no or a command fails, record it, put it in the hand-off list as an owner action, and continue with the next step. Never retry a creation blindly: check first whether the resource already exists.

1. **GitHub repo** (`setup.github_repo`): `gh repo view <GITHUB_REPO>` to check; if absent `gh repo create <GITHUB_REPO> --private --description "<one line>"`; then `git remote add origin https://github.com/<GITHUB_REPO>.git` (or set-url).
2. **Firebase project** (`setup.firebase_project`): `firebase projects:list` to check; if absent `firebase projects:create <FIREBASE_PROJECT> --display-name "<APP_NAME>"`.
3. **Firestore** (`setup.firestore`): `firebase firestore:databases:list --project <FIREBASE_PROJECT>`; if no `(default)`: `firebase firestore:databases:create "(default)" --location <FIRESTORE_REGION> --project <FIREBASE_PROJECT>`. The location cannot be changed later: say so when asking.
4. **Apps** (`setup.android_app`, `setup.ios_app` when `flags.IOS`): `firebase apps:list --project <FIREBASE_PROJECT>`; if absent `firebase apps:create ANDROID "<APP_NAME> Android" --package-name <APP_ID> --project <FIREBASE_PROJECT>` and `firebase apps:create IOS "<APP_NAME> iOS" --bundle-id <APP_ID> --project <FIREBASE_PROJECT>`. T-001 runs `flutterfire configure` with the same ids: it reuses these apps, and registers them itself if this step was skipped. The build loop never creates Firebase projects and never runs `firebase apps:create` directly.
5. **Sign-in providers**: if the interview chose Firebase Auth providers, enable them only if the CLI can do it non-interactively for this project; otherwise add "enable <provider> in Firebase Console → Authentication → Sign-in method" to the hand-off list.
6. **Billing**: never touch it. If Storage, Functions or other Blaze-only services were chosen, add "activate Blaze on <FIREBASE_PROJECT> with a budget alert of <amount>" to the hand-off list.
7. **Signing keystore** (`setup.keystore`): if `<KEYSTORE_DIR>/<KEY_ALIAS>.jks` exists, keep it. Otherwise create `<KEYSTORE_DIR>` (mode 700) and generate a PKCS12 keystore with a random password that is **never printed**, in one command, e.g.:

   ```bash
   KS_DIR="<KEYSTORE_DIR expanded>"; P="$(openssl rand -base64 24 | tr -d '/+=')"; \
   keytool -genkeypair -storetype PKCS12 -keystore "$KS_DIR/<KEY_ALIAS>.jks" -alias <KEY_ALIAS> \
     -keyalg RSA -keysize 4096 -validity 10000 -dname "CN=<APP_NAME> internal" -storepass "$P" -keypass "$P" >/dev/null 2>&1 && \
   umask 077 && printf 'storeFile=%s\nstorePassword=%s\nkeyAlias=%s\nkeyPassword=%s\n' "$KS_DIR/<KEY_ALIAS>.jks" "$P" <KEY_ALIAS> "$P" > "$KS_DIR/key.properties" && \
   chmod 600 "$KS_DIR/key.properties" "$KS_DIR/<KEY_ALIAS>.jks" && echo created
   ```

   Never read `key.properties` back into the conversation.
8. **CI secrets** (`setup.secrets`): agents never set secrets. Print the four `gh secret set` commands (the block in `docs/CI.md` once rendered, or the same commands with the values of `.maker-kit.json`) and ask the owner to run each with `!` in this session. Then verify with `gh secret list --repo <GITHUB_REPO>` that `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS`, `ANDROID_KEY_PASSWORD` exist.

Mark `phases.setup = done` when every step is `done` or recorded as an owner action.

## Phase 5 — Documents

1. Render the generic files:
   `python3 ${CLAUDE_SKILL_DIR}/scripts/render.py --templates ${CLAUDE_SKILL_DIR}/templates/generic --state .maker-kit.json --out .`
   On resume add `--skip-existing` (only missing files are rendered; existing ones, possibly edited by the owner, are kept and listed). `--force` only on the owner's explicit request. If it reports invalid vars, fix `.maker-kit.json` (asking the owner when the value is a decision) and re-run.
2. Copy each guided template (`${CLAUDE_SKILL_DIR}/templates/guided/**`, except `docs/adr/0000-template.md`, which is only a reference) that does not exist yet in the project. Then fill every remaining fill marker in every guided file, including those copied earlier (UI_UX §1 and §3–8 after brand-design wrote §2): replace each `<!-- fill T:topic: guidance -->` with content built from the interview log, GLOSSARY, ADRs and the brief, following the guidance; replace `<App name>`, `<root collection>`, `<locale>`, `<engine>` with the decided values; keep the stack-level text unless a decision contradicts it (then change it and say so in the hand-off). GLOSSARY.md and ADRs already written during the interview are kept and completed, not rewritten.
3. Write `docs/DOMAIN_RULES.md` with numbered rules for every behaviour the interview settled. Precision matters more than length: the planner and reviewer test against these rules.
4. Write the ADR for the security-rules stance (`T:rules`) if domain-modeling did not.
5. Mark `phases.docs = done`.

## Phase 6 — Roadmap and V0 tasks

1. Invoke the Skill tool with `maker-kit:task-format` and follow it.
2. Fill `docs/ROADMAP.md` (V0 current, PRE-PROD, later epics as goals only).
3. Write every V0 task file and `docs/tasks/INDEX.md` (epic V0 `in_progress`). If `setup.secrets` is not `done`, T-001's Notes and INDEX Notes say `needs owner: set the CI signing secrets (docs/CI.md)`, so the loop blocks T-001 instead of trying to fix a red CI it cannot fix. Every BR of DOMAIN_RULES is cited by at least one task; every V0 scope item of PRODUCT §5 is covered by a task.
4. Mark `phases.tasks = done`.

## Phase 7 — Check and first push

1. `python3 ${CLAUDE_SKILL_DIR}/scripts/check_docs.py` → must print 0 findings. Fix the documents (not the checker) until it does.
2. Verify every file listed in outcomes.md "Files that must exist" exists, and `.claude/settings.json` parses.
3. With the owner's yes: `firebase deploy --only firestore:rules,firestore:indexes --project <FIREBASE_PROJECT>` (`setup.rules_deployed`).
4. `git add -A`, check `git status` shows no secrets (`*.jks`, `key.properties`, `.env*`) and ask the owner whether the brief file may be committed (it may be confidential; otherwise add it to `.gitignore`), commit `docs: bootstrap <APP_NAME> (product, rules, architecture, UI/UX, V0 tasks, CI)` with the attribution lines this session requires, and with the owner's yes `git push -u origin main`. The CI run skips the build until T-001 creates the Flutter project.
5. Mark `phases.check = done`.

## Phase 8 — Hand-off

Print, in the owner's language, a short report and the owner's to-do list:

- what was created (repo URL, Firebase project, apps, keystore folder, number of BR/ADR/tasks);
- owner actions recorded during setup (Blaze and budget alert, sign-in providers, secrets not yet set, anything refused);
- back up `<KEYSTORE_DIR>` in a password manager (losing it forces testers to uninstall once);
- restart Claude Code in this folder, trust it, accept the `maker-kit` plugin and the `dart` MCP server when asked;
- start with `/maker-kit:build --dry-run`, then `/maker-kit:build`.

Mark `phases.handoff = done` and commit/push `.maker-kit.json` if it changed (owner's yes for the push).
