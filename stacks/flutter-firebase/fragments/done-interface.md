7. No user-visible string outside ARB files (`lib/l10n/app_{{UI_LOCALE}}.arb`); copy follows the UI_UX copywriting rules.
8. UI follows [UI_UX.md](UI_UX.md): tokens only (no raw colours/sizes), components from the design system, targets ≥ 48 dp, AA contrast, empty/loading/error states.
9. Layers respected (ARCHITECTURE §1, §5, §6, checked by `tool/check_layers.dart`); Firestore accessed only in `data/` and `core/firebase`; the write invariants listed in AGENTS.md respected.
