# AGENTS.md — <App name>

Instructions for every coding agent working in this repo. Read this file first, then the docs it points to for the task at hand.

## What <App name> is

<!-- fill T:vision: two or three sentences: what the app is, for whom, platforms (T:platforms), backend (Firebase project and Firestore region from T:firebase), UI language vs code language (T:i18n). Link docs/PRODUCT.md. -->

## Read before working

| Need | File |
|---|---|
| Domain vocabulary (mandatory names) | [GLOSSARY.md](GLOSSARY.md) |
| Business rules, numbered `BR-xx.y` | [docs/DOMAIN_RULES.md](docs/DOMAIN_RULES.md) |
| Layers, folders, libraries, testing | [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) |
| Firestore documents and atomic writes | [docs/DATA_MODEL.md](docs/DATA_MODEL.md) |
| Design system, components, flows, copy | [docs/UI_UX.md](docs/UI_UX.md) |
| Why things are the way they are | [docs/adr/](docs/adr/) |
| Tasks and status | [docs/tasks/INDEX.md](docs/tasks/INDEX.md) |
| Plan → implement → review loop, Definition of Done | [docs/WORKFLOW.md](docs/WORKFLOW.md) |
| Epics and future scope | [docs/ROADMAP.md](docs/ROADMAP.md) |
| CI (APK on every push), signing | [docs/CI.md](docs/CI.md) |

## Non-negotiable rules

1. **Glossary names everywhere.** Code uses the code names, UI uses the UI terms of [GLOSSARY.md](GLOSSARY.md). Never a synonym listed under "Avoid". A new concept is added to GLOSSARY.md first.
2. **Business rules live in one place.** <!-- fill T:engine: with an engine package: "Business rules live only in `packages/<engine>` (pure Dart: no Flutter, Firebase, I/O, `DateTime.now()` or randomness). Use cases orchestrate, Cubits hold UI state, widgets render." Without: "Business rules live in `domain/` entities and services; use cases orchestrate, Cubits hold UI state, widgets render; no rule in widgets or Cubits." -->
3. **Numbers.** <!-- fill T:numbers: how money, quantities and percentages are represented (e.g. int cents, int thousandths, basis points; never `double` in domain or persistence) or "no monetary or measured values" if none. -->
4. **Writes.** Multi-document writes use one `WriteBatch`; no Firestore transactions (they fail offline). <!-- fill T:data: the write invariants of this app (derived counters with `FieldValue.increment`, immutable documents, the single writer class if any). -->
5. <!-- fill T:domain: the one or two domain rules a newcomer would most likely break, each with its ADR or BR id. Delete this item if there are none. -->
6. **Layers**: `presentation → domain`<!-- fill T:engine: append " → engine" and "`data → domain, engine`" with an engine package; otherwise "`data → domain`" -->. Firestore only in `data/` and `core/firebase`. Check with `dart run tool/check_layers.dart`.
7. **UI**: only design-system tokens and the app's prefixed components; targets ≥ 48 dp; AA contrast; every string in `lib/l10n/app_<locale>.arb`. <!-- fill T:ux: name the component prefix and any larger targets for primary flows; set the ARB file name from T:i18n. -->
8. **Security rules** stay ownership-only until the pre-production epic: do not open them, do not add validation yet. <!-- fill T:rules: cite the ADR that records this stance. -->
9. **Docs move with code**: a change in behaviour, data or rules updates the matching doc in the same commit.

## Stack

Flutter <!-- fill T:git-ci: Flutter and Dart versions pinned for CI --> · `flutter_bloc` (Cubit only) · `go_router` · `get_it` + `injectable` · `freezed` + `json_serializable` · `fpdart` · Firebase (<!-- fill T:firebase: services used -->) · `very_good_analysis` · tests with `test`, `flutter_test`, `bloc_test`, `mocktail`, `fake_cloud_firestore`, Firebase Emulator Suite.

## Commands

```bash
flutter pub get
dart run build_runner build -d                       # codegen (generated files are git-ignored)
dart format --output=none --set-exit-if-changed .    # formatting check
flutter analyze                                      # must be zero issues
dart run tool/check_layers.dart                      # layer/import rules; --root <dir> checks another tree
flutter test --coverage                              # app tests
firebase emulators:start                             # local Auth/Firestore/Storage (+ UI)
flutter run --dart-define=USE_EMULATORS=true         # app against emulators
firebase emulators:exec --only auth,firestore,storage "npm --prefix test_rules test"   # rules tests
```

<!-- fill T:engine: with an engine package add `(cd packages/<engine> && dart pub get)` to the first line and an engine test line `(cd packages/<engine> && dart test --coverage=coverage)   # engine tests, 100% coverage required`. -->

<!-- fill T:firebase: set the `--only` lists of the emulator lines above to the services this app uses (EMULATORS in .maker-kit.json), and drop the Storage/Auth wording if unused. -->

Prefer the **Dart MCP server** (`.mcp.json`) for analysis, tests, pub and running-app inspection when available; the CLI commands above are equivalent.

## Boundaries

- Never: `git push` except `git push origin {{BRANCH}}` by `/maker-kit:build` right after an approved task, a CI repair or a blocked marker (never `--force`, never other branches), setting repository secrets, deleting branches you did not create, committing to `{{BRANCH}}` outside the build loop, deploying anything except Firestore/Storage rules and indexes, touching billing, creating Firebase projects (registering this app's Android/iOS apps with `flutterfire configure` in the existing Firebase project is allowed), creating other Firebase apps, committing secrets or signing keys.
- Ask the owner (or mark the task `blocked` with `needs owner:`) for anything outside the task's scope or listed above.
- Do not create tasks for future epics; see docs/WORKFLOW.md §7.

## Repo map

```
lib/app                  app widget, router, shell
lib/core                 DI, errors, firebase helpers, l10n formatters, analytics, design_system
lib/features/<feature>   domain / data / presentation
test, integration_test   app tests;  test_rules  security-rules tests
docs                     product, rules, architecture, data model, UI/UX, ADRs, tasks, plans, reviews
```
<!-- fill T:engine: add `packages/<engine>   pure-Dart business rules` as the first line when there is an engine package. -->
