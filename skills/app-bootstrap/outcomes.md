# Bootstrap outcomes

What must be **decided** before the interview ends, and what must **exist** before the bootstrap ends. This is not a questionnaire: the interview (`maker-kit:grill-with-docs`) derives its questions from the brief. Use this list only to find topics still open when the interview's frontier is empty, then run more `maker-kit:grilling` rounds on them.

## Topics to decide

Each topic id is cited by the guided templates (`<!-- fill T:… -->`).

| Topic | Decided means |
|---|---|
| `T:vision` | One-paragraph vision, the problem, the strategy (what V0 validates), 3–6 goals, main risks. |
| `T:target` | Who is in scope, who is out for now, regulatory areas the app explicitly does not handle. |
| `T:scope` | V0 features per area, explicit out-of-V0 list, the main end-to-end path. |
| `T:features` | Feature folders (`lib/features/<feature>`), extra libraries needed, app-wide Cubits. |
| `T:platforms` | iOS and/or Android, minimum versions, phone/tablet, orientations, web/desktop yes or no. |
| `T:app-id` | Display name (exact spelling), Dart package name, bundle/application id, org. |
| `T:i18n` | UI locale(s) at launch, currency, whether ARB/intl from day one, copy register (formal/informal). |
| `T:account` | Sign-in methods, one user = one what, multi-device, account deletion, collaborators yes/no. |
| `T:offline` | Works offline or not, what is online-only, sync feedback. |
| `T:environments` | One Firebase project until pre-production or dev/prod now; when flavors arrive. |
| `T:firebase` | Project id, Firestore region, services (Auth, Firestore, Storage, Analytics, Crashlytics, Functions), root owned collection, Blaze needed and budget alert. |
| `T:rules` | Security-rules stance until the pre-production epic (default: ownership-only, no validation), recorded in an ADR. |
| `T:costs` | Free/paid in V0, payments, recurring service costs accepted. |
| `T:engine` | Whether business rules get a pure-Dart engine package (yes when rules are numerous or numeric), its package name. |
| `T:numbers` | Representation of money, quantities, percentages (fixed-point ints vs none), rounding rule. |
| `T:analytics` | Analytics yes/no, closed event list, what success looks like in numbers. |
| `T:domain` | Glossary terms with code names and avoided synonyms; numbered business rules with edge cases settled; ADRs for hard-to-reverse choices. |
| `T:data` | Collections and documents, derived fields and their single writer, write invariants, indexes, online-only operations. |
| `T:ux` | Usage context principles, navigation shell and tabs, screen map, key flows, confirm-vs-undo policy, component prefix and app-specific components. |
| `T:brand` | Chosen brand direction (by `maker-kit:brand-design`). |
| `T:roadmap` | Epics after V0 (goals only), the rule that an epic ends with owner approval, open questions kept on purpose, validation plan. |
| `T:git-ci` | GitHub repo (owner/name, private), Flutter version to pin, internal keystore folder and alias, APK on every push. |

## State file `.maker-kit.json`

Written at the project root (committed, no secrets):

```json
{
  "version": 1,
  "brief": "<brief path>",
  "vars": {
    "APP_NAME": "", "APP_SLUG": "", "APP_ID": "", "ORG": "",
    "FIREBASE_PROJECT": "", "FIRESTORE_REGION": "", "ROOT_COLLECTION": "", "EMULATORS": "",
    "GITHUB_REPO": "", "FLUTTER_VERSION": "", "KEYSTORE_DIR": "", "KEY_ALIAS": "",
    "ENGINE_PACKAGE": "", "UI_LOCALE": ""
  },
  "flags": { "ENGINE": false, "IOS": true },
  "phases": {
    "brief": "pending", "interview": "pending", "brand": "pending", "setup": "pending",
    "docs": "pending", "tasks": "pending", "check": "pending", "handoff": "pending"
  },
  "setup": {
    "github_repo": "pending", "firebase_project": "pending", "firestore": "pending",
    "android_app": "pending", "ios_app": "pending | skipped", "rules_deployed": "pending",
    "keystore": "pending", "secrets": "pending"
  }
}
```

`ENGINE_PACKAGE` may be empty when `flags.ENGINE` is false. `KEYSTORE_DIR` is `~/.<APP_SLUG>` and `KEY_ALIAS` is `<APP_SLUG>-internal` unless decided otherwise. `FLUTTER_VERSION` is the local `flutter --version` unless decided otherwise. `EMULATORS` lists the emulators of the services used (e.g. `auth,firestore`, plus `storage` if Storage is used). `render.py` validates the formats (`APP_SLUG` and `ENGINE_PACKAGE` must be Dart package names, `APP_ID` reverse-DNS, `FLUTTER_VERSION` x.y.z, `GITHUB_REPO` owner/name) and refuses empty values that a file uses.

## Files that must exist at the end

- Generic (rendered): `CLAUDE.md`, `.claude/settings.json`, `.mcp.json`, `.gitignore`, `firebase.json`, `.firebaserc`, `firestore.rules`, `firestore.indexes.json`, `.github/workflows/android-apk.yml`, `tool/check_layers.dart`, `docs/WORKFLOW.md`, `docs/CI.md`, `docs/plans/.gitkeep`, `docs/reviews/.gitkeep`.
- Guided (filled): `AGENTS.md`, `README.md`, `GLOSSARY.md`, `docs/PRODUCT.md`, `docs/DOMAIN_RULES.md`, `docs/ARCHITECTURE.md`, `docs/DATA_MODEL.md`, `docs/UI_UX.md`, `docs/ROADMAP.md`, at least one ADR in `docs/adr/` (the security-rules stance), the interview log `docs/interview/V0.md`.
- Brand: `docs/design/logo-mark.svg`, `logo-mark-mono.svg`, `app-icon.svg`, `logo-wordmark.svg`, `README.md`.
- Tasks: `docs/tasks/INDEX.md`, `docs/tasks/V0/T-001-…md` and the rest of V0.
- `.maker-kit.json` with every phase `done`.
- Outside the repo: `<KEYSTORE_DIR>/<KEY_ALIAS>.jks` and `<KEYSTORE_DIR>/key.properties` (mode 600).
