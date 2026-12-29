# Bootstrap outcomes

What must be **decided** before the interview ends, and what must **exist** before the bootstrap ends. This is not a questionnaire: the interview (`maker-kit:grill-with-docs`) derives its questions from the brief. Use this list only to find topics still open when the interview's frontier is empty, then run more `maker-kit:grilling` rounds on them.

## Topics to decide

Each topic id is cited by the guided templates (`<!-- fill T:… -->`). The `outcomes.md` of the stack profile adds the topics, vars, setup steps and files that depend on the technology.

| Topic | Decided means |
|---|---|
| `T:vision` | One-paragraph vision, the problem, the strategy (what V0 validates), 3–6 goals, main risks. |
| `T:target` | Who is in scope, who is out for now, regulatory areas the app explicitly does not handle. |
| `T:scope` | V0 features per area, explicit out-of-V0 list, the main end-to-end path. |
| `T:i18n` | UI locale(s) at launch, currency, whether strings are externalised from day one, copy register (formal/informal). |
| `T:account` | Sign-in methods, one user = one what, multi-device, account deletion, collaborators yes/no. |
| `T:offline` | Works offline or not, what is online-only, sync feedback. |
| `T:costs` | Free/paid in V0, payments, recurring service costs accepted. |
| `T:numbers` | Representation of money, quantities, percentages (fixed-point ints vs none), rounding rule. |
| `T:analytics` | Analytics yes/no, closed event list, what success looks like in numbers. |
| `T:domain` | Glossary terms with code names and avoided synonyms; numbered business rules with edge cases settled; ADRs for hard-to-reverse choices. |
| `T:ux` | Usage context principles, navigation shell and tabs, screen map, key flows, confirm-vs-undo policy, component prefix and app-specific components. |
| `T:components` | Only with several components: who owns each piece of data, what calls or tells whom, what happens when one is down, what the user sees meanwhile. |
| `T:brand` | Chosen brand direction (by `maker-kit:brand-design`). |
| `T:roadmap` | Epics after V0 (goals only), the rule that an epic ends with owner approval, open questions kept on purpose, validation plan. |

## State file `.maker-kit.json`

Written at the project root (committed, no secrets):

```json
{
  "version": 2,
  "stack": "<profile name>",
  "brief": "<brief path>",
  "vars": {
    "APP_NAME": "", "GITHUB_REPO": "", "UI_LOCALE": ""
  },
  "flags": {},
  "phases": {
    "brief": "pending", "stack": "pending", "interview": "pending", "brand": "pending", "setup": "pending",
    "docs": "pending", "tasks": "pending", "check": "pending", "handoff": "pending"
  },
  "setup": {
    "github_repo": "pending"
  }
}
```

Add to `vars`, `flags` and `setup` the entries listed by the profile. `render.py` validates the formats (`GITHUB_REPO` is owner/name; the others are in the profile's `vars.json`) and refuses empty values that a file uses.

## Files that must exist at the end

- Generic (rendered): `CLAUDE.md`, `.claude/settings.json`, `.gitignore`, `docs/WORKFLOW.md`, `docs/plans/.gitkeep`, `docs/reviews/.gitkeep`, and those of the profile.
- Guided (filled): `AGENTS.md`, `README.md`, `GLOSSARY.md`, `docs/PRODUCT.md`, `docs/DOMAIN_RULES.md`, `docs/ARCHITECTURE.md`, `docs/DATA_MODEL.md`, `docs/UI_UX.md`, `docs/ROADMAP.md`, at least one ADR in `docs/adr/`, the interview log `docs/interview/V0.md`.
- Stack: `docs/STACK.md`, and `.maker-kit/stack/` unless the profile is a bundled one.
- Brand (when there is a UI): `docs/design/logo-mark.svg`, `logo-mark-mono.svg`, `app-icon.svg`, `logo-wordmark.svg`, `README.md`.
- Tasks: `docs/tasks/INDEX.md`, `docs/tasks/V0/T-001-…md` and the rest of V0.
- `.maker-kit.json` with every phase `done`.
