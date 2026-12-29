# flutter-firebase: build loop

Read by the orchestrator of `/maker-kit:build`.

## Preflight

Once per run, when `pubspec.yaml` exists: run `flutter pub get` and the code generation commands of `docs/WORKFLOW.md` §5, including `dart run build_runner build -d` inside every package under `packages/` that uses `build_runner`.

## Generated files, never committed

`*.g.dart`, `*.freezed.dart`, `*.config.dart`

## What CI produces

A signed APK for every push to `main`: link it in the epic report (`docs/CI.md`).
