# flutter-firebase: notes for the agents

## Planner

- Give signatures, not widget trees. State shapes are `freezed` states of a Cubit; data paths are Firestore paths.
- A new query needs its index in `firestore.indexes.json`: list it in Files.

## Implementer

Checklist before handing back, on top of the general one:

- Page tests cover each state, the semantics labels, target sizes and text contrast, on the real page.
- `Semantics(excludeSemantics: true)` does not hide a button or drop its action. Disabled styling does not push text that must be read below AA.
- Layout holds at large text scale on a narrow phone; floating bars and snackbars do not cover controls.
- No import from another feature's `presentation/`; shared code sits where ARCHITECTURE puts it.
- State that loads from several sources is used only when all the sources it needs are loaded. Streams, cameras and controllers stop or survive correctly when a sheet opens, the page rebuilds or the user goes back.
- A new query has its index in `firestore.indexes.json`.

Cloud resources:

- Use the emulators for tests. Deploy only rules and indexes, only to the project in `.firebaserc`, and only when the task requires it.

MCP servers: `dart` (analysis, tests, pub, running app) and the read-only tools of the Firebase plugin. The CLI commands of AGENTS.md are equivalent when a server is not available.

## Reviewer

Check, on top of the general points:

- **Data integrity**: one `WriteBatch` per operation, no transactions, derived fields written only by their owner, batch size guard, immutable documents where stated.
- **Architecture**: layer rule (`tool/check_layers.dart` plus reading), business logic only where ARCHITECTURE puts it, Firestore only in `data/`/`core/firebase`, DI style, freezed states, `Either<Failure, T>` repositories.
- **Tests**: goldens for new design-system components; coverage is read from the lcov files.
- **UI**: all strings in ARB files.
- **Hygiene**: no `print`; security rules not loosened.
