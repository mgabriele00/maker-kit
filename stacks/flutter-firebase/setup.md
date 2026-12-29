# flutter-firebase: outward setup steps

Used by app-bootstrap. The rules of its setup phase apply to every step: check first, show the command, ask, run, record in `setup.*`.

## Setup

1. **Firebase project** (`setup.firebase_project`): `firebase projects:list` to check; if absent `firebase projects:create <FIREBASE_PROJECT> --display-name "<APP_NAME>"`.
2. **Firestore** (`setup.firestore`): `firebase firestore:databases:list --project <FIREBASE_PROJECT>`; if no `(default)`: `firebase firestore:databases:create "(default)" --location <FIRESTORE_REGION> --project <FIREBASE_PROJECT>`. The location cannot be changed later: say so when asking.
3. **Apps** (`setup.android_app`, `setup.ios_app` when `flags.IOS`): `firebase apps:list --project <FIREBASE_PROJECT>`; if absent `firebase apps:create ANDROID "<APP_NAME> Android" --package-name <APP_ID> --project <FIREBASE_PROJECT>` and `firebase apps:create IOS "<APP_NAME> iOS" --bundle-id <APP_ID> --project <FIREBASE_PROJECT>`. T-001 runs `flutterfire configure` with the same ids: it reuses these apps, and registers them itself if this step was skipped. The build loop never creates Firebase projects and never runs `firebase apps:create` directly.
4. **Sign-in providers**: if the interview chose Firebase Auth providers, enable them only if the CLI can do it non-interactively for this project; otherwise add "enable <provider> in Firebase Console → Authentication → Sign-in method" to the hand-off list.
5. **Billing**: never touch it. If Storage, Functions or other Blaze-only services were chosen, add "activate Blaze on <FIREBASE_PROJECT> with a budget alert of <amount>" to the hand-off list.
6. **Signing keystore** (`setup.keystore`): if `<KEYSTORE_DIR>/<KEY_ALIAS>.jks` exists, keep it. Otherwise create `<KEYSTORE_DIR>` (mode 700) and generate a PKCS12 keystore with a random password that is **never printed**, in one command, e.g.:

   ```bash
   KS_DIR="<KEYSTORE_DIR expanded>"; P="$(openssl rand -base64 24 | tr -d '/+=')"; \
   keytool -genkeypair -storetype PKCS12 -keystore "$KS_DIR/<KEY_ALIAS>.jks" -alias <KEY_ALIAS> \
     -keyalg RSA -keysize 4096 -validity 10000 -dname "CN=<APP_NAME> internal" -storepass "$P" -keypass "$P" >/dev/null 2>&1 && \
   umask 077 && printf 'storeFile=%s\nstorePassword=%s\nkeyAlias=%s\nkeyPassword=%s\n' "$KS_DIR/<KEY_ALIAS>.jks" "$P" <KEY_ALIAS> "$P" > "$KS_DIR/key.properties" && \
   chmod 600 "$KS_DIR/key.properties" "$KS_DIR/<KEY_ALIAS>.jks" && echo created
   ```

   Never read `key.properties` back into the conversation.
7. **CI secrets** (`setup.secrets`): agents never set secrets. Print the four `gh secret set` commands (the block in `docs/CI.md` once rendered, or the same commands with the values of `.maker-kit.json`) and ask the owner to run each with `!` in this session. Then verify with `gh secret list --repo <GITHUB_REPO>` that `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS`, `ANDROID_KEY_PASSWORD` exist.

## Before the first push

- `firebase deploy --only firestore:rules,firestore:indexes --project <FIREBASE_PROJECT>` (`setup.rules_deployed`).
- Secrets that must not be in `git status`: `*.jks`, `key.properties`.

## Hand-off

- activate Blaze with a budget alert, enable the sign-in providers: when recorded during setup;
- back up `<KEYSTORE_DIR>` in a password manager (losing it forces testers to uninstall once);
