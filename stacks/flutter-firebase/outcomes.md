# flutter-firebase: outcomes

Read by app-bootstrap together with its own outcomes.md.

## Topics to decide

| Topic | Decided means |
|---|---|
| `T:features` | Feature folders (`lib/features/<feature>`), extra libraries needed, app-wide Cubits. |
| `T:platforms` | iOS and/or Android, minimum versions, phone/tablet, orientations, web/desktop yes or no. |
| `T:app-id` | Display name (exact spelling), Dart package name, bundle/application id, org. |
| `T:environments` | One Firebase project until pre-production or dev/prod now; when flavors arrive. |
| `T:firebase` | Project id, Firestore region, services (Auth, Firestore, Storage, Analytics, Crashlytics, Functions), root owned collection, Blaze needed and budget alert. |
| `T:rules` | Security-rules stance until the pre-production epic (default: ownership-only, no validation), recorded in an ADR. |
| `T:engine` | Whether business rules get a pure-Dart engine package (yes when rules are numerous or numeric), its package name. |
| `T:data` | Collections and documents, derived fields and their single writer, write invariants, indexes, online-only operations. |
| `T:git-ci` | GitHub repo (owner/name, private), Flutter version to pin, internal keystore folder and alias, APK on every push. |

If strings are externalised from day one (`T:i18n`), that means ARB files with `intl`.

Look up instead of asking: the local Flutter version, `firebase projects:list`, whether a Firebase project id is free.

## State file entries

- `vars`: `APP_SLUG`, `APP_ID`, `ORG`, `FIREBASE_PROJECT`, `FIRESTORE_REGION`, `ROOT_COLLECTION`, `EMULATORS`, `FLUTTER_VERSION`, `KEYSTORE_DIR`, `KEY_ALIAS`, `ENGINE_PACKAGE`.
- `flags`: `ENGINE` (default false), `IOS` (default true).
- `setup`: `firebase_project`, `firestore`, `android_app`, `ios_app` (`skipped` without iOS), `rules_deployed`, `keystore`, `secrets`.

`ENGINE_PACKAGE` may be empty when `flags.ENGINE` is false. `KEYSTORE_DIR` is `~/.<APP_SLUG>` and `KEY_ALIAS` is `<APP_SLUG>-internal` unless decided otherwise. `FLUTTER_VERSION` is the local `flutter --version` unless decided otherwise. `EMULATORS` lists the emulators of the services used (e.g. `auth,firestore`, plus `storage` if Storage is used). `APP_SLUG` and `ENGINE_PACKAGE` must be Dart package names, `APP_ID` reverse-DNS, `FLUTTER_VERSION` x.y.z (checked by `render.py` with `vars.json`).

## Files that must exist at the end

- Generic (rendered): `.mcp.json`, `firebase.json`, `.firebaserc`, `firestore.rules`, `firestore.indexes.json`, `.github/workflows/android-apk.yml`, `tool/check_layers.dart`, `docs/CI.md`.
- The ADR on the security-rules stance (`T:rules`).
- Outside the repo: `<KEYSTORE_DIR>/<KEY_ALIAS>.jks` and `<KEYSTORE_DIR>/key.properties` (mode 600).
