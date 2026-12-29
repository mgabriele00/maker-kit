# flutter-firebase: tasks

Read by `maker-kit:task-format` and plan-epic.

## M0 Foundations

- **T-001 Flutter project scaffold and Firebase wiring** (always first): `flutter create` with org, project name and app id from `.maker-kit.json`, platforms, min versions and orientations; folder skeleton of ARCHITECTURE §2; dependencies pinned; `analysis_options.yaml` with `very_good_analysis`; l10n set-up; `build_runner`; `flutterfire configure --project=<FIREBASE_PROJECT> --platforms=android,ios --android-package-name=<APP_ID> --ios-bundle-id=<APP_ID> --yes` (non-interactive: it reuses the apps registered by app-bootstrap and registers them if missing; never a new Firebase project; check `firebase apps:list --project <FIREBASE_PROJECT>` before and after); `main.dart` bootstrap (Firebase init, offline persistence if decided, Crashlytics hooks); Android release signing reading `android/key.properties`, else `<KEYSTORE_DIR>/key.properties`, else debug with a warning; Firebase client config files committed; `tool/check_layers.dart` passes and gets a test; CI on `main` publishes an APK. Out: feature screens, flavors.
- with an engine package: **engine package scaffold and value objects** (no dependency on T-001, so it can start in parallel);
- **core infrastructure** (DI, failures, router and shell) and **design system** (theme from UI_UX §2 tokens, typography, base components with goldens, app icon from docs/design) right after T-001;
- **Firebase infrastructure** (emulators, rules tests for ownership) when the app uses Firestore.

T-001 goes in `docs/tasks/V0/T-001-flutter-project-scaffold-and-firebase-wiring.md`.

## Documents of a new epic

New composite indexes go in DATA_MODEL and in `firestore.indexes.json`. Persisted documents evolve with `schemaVersion` bumps and lazy migrations.

## Pre-production epic

Plan flavors, the second Firebase project and full security rules. Creating Firebase projects stays an owner action (registering this app's apps with `flutterfire configure` is allowed) written in task Notes as `needs owner: …`.
