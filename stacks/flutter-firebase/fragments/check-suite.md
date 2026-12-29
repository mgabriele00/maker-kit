```bash
dart run build_runner build -d
{{#ENGINE}}
(cd packages/{{ENGINE_PACKAGE}} && dart run build_runner build -d)
{{/ENGINE}}
dart format --output=none --set-exit-if-changed .
flutter analyze
dart run tool/check_layers.dart
flutter test --coverage
{{#ENGINE}}
(cd packages/{{ENGINE_PACKAGE}} && dart test --coverage=coverage && dart run coverage:format_coverage --lcov -i coverage -o coverage/lcov.info --report-on=lib --check-ignore)
{{/ENGINE}}
# when rules or data paths change:
firebase emulators:exec --only {{EMULATORS}} "npm --prefix test_rules test"
```

`--check-ignore` makes the coverage report honour `// coverage:ignore-file`, which generated files (`*.freezed.dart`) carry; hand-written code never uses `coverage:ignore`.
