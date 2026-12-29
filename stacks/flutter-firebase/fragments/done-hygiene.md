11. No untracked `TODO` (every TODO cites a task id), no commented-out code, no `print`, no secrets.
12. Security rules: until the pre-production epic the **ownership-only** rules (AGENTS.md) are intended; do not add validation rules (that is PRE-PROD) but do not open them further either. Rule tests run when a task touches `firestore.rules`/`storage.rules` or adds a top-level collection.
