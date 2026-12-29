"""A complete sample .maker-kit.json state (a fictional app)."""

SAMPLE_VARS = {
    "APP_NAME": "Demo",
    "APP_SLUG": "demo",
    "APP_ID": "com.example.demo",
    "ORG": "com.example",
    "FIREBASE_PROJECT": "demo-app",
    "FIRESTORE_REGION": "europe-west8",
    "GITHUB_REPO": "octocat/demo",
    "FLUTTER_VERSION": "3.44.6",
    "KEYSTORE_DIR": "~/.demo",
    "KEY_ALIAS": "demo-internal",
    "ENGINE_PACKAGE": "demo_engine",
    "UI_LOCALE": "it",
    "ROOT_COLLECTION": "businesses",
    "EMULATORS": "auth,firestore,storage",
}


def state(engine: bool, ios: bool = True) -> dict:
    return {"version": 2, "stack": "flutter-firebase", "vars": dict(SAMPLE_VARS), "flags": {"ENGINE": engine, "IOS": ios}}
