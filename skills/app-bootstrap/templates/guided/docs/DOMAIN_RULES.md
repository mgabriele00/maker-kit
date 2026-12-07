# <App name> — Domain rules

Every business rule of <App name> V0, numbered so that tasks, tests and reviews can cite them (`BR-xx.y`).
Terms in **bold** are defined in [GLOSSARY.md](../GLOSSARY.md). <!-- fill T:engine: "Rules are implemented in `packages/<engine>` unless they are purely about persistence or UI." or "Rules are implemented in `domain/` entities and services unless they are purely about persistence or UI." -->

When a rule changes: update it here **in the same commit** as the code, keep the number (never reuse a deleted number), and add an ADR if the change is hard to reverse.

---

<!-- fill T:domain: one `## BR-01 <Area>` heading per area, each followed by bullets `- **BR-01.1** <rule>`: precise, testable statements with concrete numbers and edge cases settled in the interview (rounding, limits, what is allowed with a warning vs forbidden, offline behaviour). Order areas as the features are built. Every rule a task cites must exist here. -->
