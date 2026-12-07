"""A complete sample .maker-kit.json state (Stokko's values)."""

SAMPLE_VARS = {
    "APP_NAME": "Stokko",
    "APP_SLUG": "stokko",
    "APP_ID": "it.stokko.mobile",
    "ORG": "it.stokko",
    "FIREBASE_PROJECT": "stokko-app",
    "FIRESTORE_REGION": "europe-west8",
    "GITHUB_REPO": "mgabriele00/stokko",
    "FLUTTER_VERSION": "3.44.6",
    "KEYSTORE_DIR": "~/.stokko",
    "KEY_ALIAS": "stokko-internal",
    "ENGINE_PACKAGE": "stokko_engine",
    "UI_LOCALE": "it",
    "ROOT_COLLECTION": "businesses",
    "EMULATORS": "auth,firestore,storage",
}


def state(engine: bool, ios: bool = True) -> dict:
    return {"version": 1, "vars": dict(SAMPLE_VARS), "flags": {"ENGINE": engine, "IOS": ios}}
