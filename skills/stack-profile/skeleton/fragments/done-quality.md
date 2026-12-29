2. Formatting, static analysis and type checks are clean (`python3 tool/checks.py`), with zero warnings.
3. All tests pass. Coverage: **≥ 90%** of the domain and application code touched.
4. Every new page or endpoint has tests of its own: each state or response, the main interactions, errors, and for pages the accessible names.
5. Every business rule touched is cited by id in tests (`BR-xx.y …`) and implemented in the domain code, not in UI components, controllers or handlers.
