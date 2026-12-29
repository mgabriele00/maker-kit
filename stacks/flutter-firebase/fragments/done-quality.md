2. `dart format`, `flutter analyze` (zero issues) and `tool/check_layers.dart` are clean.
3. All tests pass. Coverage: {{#ENGINE}}**100%** of `packages/{{ENGINE_PACKAGE}}/lib`; {{/ENGINE}}**≥ 90%** of each touched `domain/` and `presentation/cubit/` folder.
4. Every new page has widget tests (each state renders, main interactions, semantics labels); new design-system components have light/dark goldens.
5. Every business rule touched is cited by id in tests (`test('BR-xx.y ...')`) and implemented {{#ENGINE}}in the engine package{{/ENGINE}}{{^ENGINE}}in `domain/` entities and services{{/ENGINE}}, not in Cubits or widgets.
