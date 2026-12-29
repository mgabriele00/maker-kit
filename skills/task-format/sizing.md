# Task size

`size` decides how much process a task gets in `/maker-kit:build`. Set it in the front matter of the task file (`size: S`, `M` or `L`). When two sizes seem possible, take the larger.

| Size | When | Planning |
|---|---|---|
| **S** | All of these hold: it follows a pattern that already exists in the repo; one screen, component or service; no new or changed business calculation; no new collection, field, index or write path; no auth, security-rules or signing change | The implementer (Sonnet) writes a mini-plan, at most 3 KB. No planner |
| **M** | The default: a feature that combines existing pieces, or adds a read model, a simple rule or a write through an existing path | Planner (Opus), plan at most 8 KB |
| **L** | Any of these holds: new or changed calculation on money, quantities or limits; new data shape, migration or write path; auth, security rules or deletion of user data; foundations other tasks build on; three or more new screens; a contract between components changed in a way that breaks those that use it | Planner (Opus), plan at most 12 KB |

Every size gets the same independent review and the same Definition of Done.

An L that also has two parts a reviewer could judge separately is two tasks: split it when writing the tasks, never during the build.
