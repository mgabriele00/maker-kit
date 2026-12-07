# <App name> — Architecture

Flutter app + Firebase, **clean architecture**, **feature-first**, state with **Cubit**<!-- fill T:engine: ", business logic in a pure-Dart engine package" when there is one -->.
Decisions behind this shape are in [docs/adr](adr/). Data layout: [DATA_MODEL.md](DATA_MODEL.md). Rules: [DOMAIN_RULES.md](DOMAIN_RULES.md).

## 1. Big picture

```
┌──────────────────────────── lib/ (Flutter app) ────────────────────────────┐
│  presentation  →  Pages, widgets, Cubits (UI state only)                    │
│        │ calls                                                              │
│  domain        →  Use cases, repository interfaces, entities, failures      │
│        │ implemented by                                                     │
│  data          →  Firestore/Auth/Storage data sources, DTOs, repositories   │
└─────────────────────────────────────────────────────────────────────────────┘
```
<!-- fill T:engine: with an engine package, add its box below lib/ (pure Dart: value objects, entities, services named from the glossary; no Flutter, Firebase, I/O, clock or randomness) and move "entities" out of domain. -->

**Dependency rule**: `presentation → domain`; `data → domain`<!-- fill T:engine: with an engine: "`presentation → domain → engine`; `data → domain, engine`; `engine` imports nothing from the app" -->. `domain` never imports `data` or Flutter UI. Enforced by review and by `tool/check_layers.dart`.

## 2. Repository layout

```
/
├── AGENTS.md · CLAUDE.md · GLOSSARY.md · .maker-kit.json
├── docs/                      product, rules, architecture, ADRs, tasks, plans, reviews
├── firebase.json · .firebaserc · firestore.rules · firestore.indexes.json
├── lib/
│   ├── main.dart              bootstrap: Firebase init, DI, Crashlytics, runApp
│   ├── app/                   app widget, router, theme, shell
│   ├── core/
│   │   ├── di/                get_it + injectable setup
│   │   ├── error/             Failure sealed class, exception→failure mapping
│   │   ├── firebase/          Firestore/Auth/Storage providers, converters, batch writer
│   │   ├── l10n/              extensions (context.l10n), formatters
│   │   ├── analytics/         AnalyticsService + closed event list
│   │   ├── design_system/     tokens, ThemeData, prefixed widgets (see UI_UX.md)
│   │   └── utils/
│   ├── l10n/                  ARB files (template locale), generated localizations
│   └── features/
│       └── <feature>/
│           ├── domain/        usecases/, repositories/ (abstract), entities
│           ├── data/          datasources/, dtos/, repositories/ (impl)
│           └── presentation/  cubit/, pages/, widgets/
├── test/                      mirrors lib/ (unit, cubit, widget tests)
├── integration_test/          flows against the Firebase Emulator Suite
├── test_rules/                Firestore security-rules tests (Node, emulator)
└── tool/check_layers.dart     layer and import rules
```
<!-- fill T:engine: add `packages/<engine>/` to the tree when there is an engine package. -->

### Features

| Feature | Contents |
|---|---|
| <!-- fill T:features: one row per feature folder, contents in glossary terms --> | |

A feature may depend on another feature's **domain** (repositories, use cases), never on its `data` or `presentation`. Shared UI goes to `core/design_system`.

<!-- fill T:engine: with an engine package, add "## 3. The engine (`packages/<engine>`)": value objects, entities, services, validation, ids and time passed in, testing bar 100% lines. Without, add "## 3. Domain model": entities and domain services in `features/*/domain`, pure Dart, where BR are implemented. Renumber the sections below if needed. -->

## 4. Data layer and Firebase

### 4.1 Source of truth and offline

<!-- fill T:offline: keep or adapt: "Firestore is the single source of truth with offline persistence enabled (unlimited cache size on mobile)." -->
- All multi-document writes use **`WriteBatch`**, never transactions (transactions fail offline). Derived counters are updated with `FieldValue.increment` in the same batch as the documents that cause them.
- A batch has a 500-write limit. Operations that may exceed it are **online-only**, chunked and resumable with a progress document.
- Writes return as soon as they are committed to the local cache; the UI never waits for the server.

### 4.2 Reads

<!-- fill T:data: what is kept in memory (small collections, snapshot listeners) and what is queried by range and paginated. -->

### 4.3 Repositories

- Interfaces in `features/*/domain/repositories`, returning `Future<Either<Failure, T>>` or `Stream<Either<Failure, T>>` (`fpdart`).
- Implementations in `data/`, translating Firestore DTOs (`json_serializable`) ↔ domain entities. DTOs never leave `data/`.
<!-- fill T:data: the single writer for derived data, if any. -->

### 4.4 Other Firebase services

| Service | Use |
|---|---|
| <!-- fill T:firebase: Auth, Storage, Analytics, Crashlytics, Functions: what each is used for, or "not used in V0" --> | |

### 4.5 Security rules

Until the pre-production epic, `firestore.rules` contains only the **ownership rule**: a signed-in user can read and write `<root collection>/{uid}/**`. No schema validation. Rule tests in `test_rules/` cover ownership only. <!-- fill T:rules: ADR link. -->

## 5. Domain layer

- **Use cases**: one public `call` method, one responsibility, named as verb + noun. They load what the rules need, call the rules<!-- fill T:engine: " in the engine" when there is one -->, and hand the result to a repository.
- **Failures**: `sealed class Failure` with `network`, `permissionDenied`, `notFound`, `validation(code, details)`, `conflict`, `unexpected(error, stack)`. Cubits map failures to localised messages; failures never carry user-facing text.
- **No business rule in use cases, Cubits or widgets**: an `if` that encodes a BR belongs <!-- fill T:engine: "in the engine" or "in a domain entity or service" -->.

## 6. Presentation layer

- **Cubit only** (`flutter_bloc`), no `Bloc` with events. One Cubit per screen (or per self-contained panel); app-wide Cubits only for session and the few global states listed here: <!-- fill T:features -->.
- **State**: `freezed` sealed unions for screens with distinct phases (`initial | loading | loaded(data) | failure(failure)`); a single `freezed` data class with a `status` enum for forms and wizards. States are immutable and comparable.
- Cubits receive use cases via constructor injection, never repositories directly for writes. Cubits never import `cloud_firestore` or `firebase_*`.
- Widgets are dumb: they render state and call Cubit methods. No formatting logic in widgets beyond `core/l10n` formatters.
- `BlocProvider` at the route level (go_router builder), `BlocListener` for one-shot effects (snackbars, navigation).

## 7. Cross-cutting

| Concern | Choice |
|---|---|
| DI | `get_it` + `injectable`; modules for Firebase instances; `@lazySingleton` repositories and services, `@injectable` use cases and Cubits |
| Routing | `go_router` with `StatefulShellRoute.indexedStack` for the tabs; auth/onboarding redirects; typed routes (`go_router_builder`) |
| Models | `freezed` + `json_serializable`; generated files (`*.g.dart`, `*.freezed.dart`, `*.config.dart`) are git-ignored and rebuilt with `build_runner` after checkout and before every analyze/test |
| i18n | `flutter_localizations` + `intl`, ARB in `lib/l10n`, `context.l10n`; no hard-coded user-visible strings; plurals via ICU |
| Errors | `runZonedGuarded` + `FlutterError.onError` → Crashlytics; `Failure.unexpected` logged as non-fatal |
| Logging | `logging` package, no `print` |
| Lints | `very_good_analysis`, plus `dart format` with default line length |
| Tests | `test`, `flutter_test`, `bloc_test`, `mocktail`, `fake_cloud_firestore` for repository unit tests, Emulator Suite for integration |
| <!-- fill T:features: extra libraries the features need (camera, files, images, charts, numbers) with their use --> | |

Exact versions are pinned by T-001 (latest stable compatible with the pinned Flutter).

## 8. Analytics events (closed list)

<!-- fill T:analytics: the closed list of event names with their non-personal parameters, or "No analytics in V0". End with: "No names, amounts or free text in parameters. Adding an event requires updating this list." -->

## 9. Testing strategy

| Level | Where | Tool | Bar |
|---|---|---|---|
| Use cases and domain | `test/features/*/domain` | `test`, `mocktail` | ≥ 90%; every BR has at least one test named after it |
| Repositories | `test/features/*/data` | `fake_cloud_firestore` | main paths + batch content |
| Cubits | `test/features/*/presentation` | `bloc_test` | ≥ 90%, every state transition |
| Widgets | `test/features/*/presentation` | `flutter_test` | every page: renders each state, main interactions, semantics labels |
| Goldens | `test/golden` | `alchemist` or `golden_toolkit` | design-system components, light + dark |
| Integration | `integration_test/` | emulators | <!-- fill T:scope: the main end-to-end path --> |
| Rules | `test_rules/` | `@firebase/rules-unit-testing` | ownership |
<!-- fill T:engine: with an engine package add the row "Engine | `packages/<engine>/test` | `dart test` | 100% lines; every BR has at least one test named after it". -->

## 10. Environments

<!-- fill T:environments: e.g. "One Firebase project (`<id>`) for everything until PRE-PROD. Before the public release, epic PRE-PROD introduces `dev`/`prod` flavors, a second Firebase project, App Check and the full security rules." -->
