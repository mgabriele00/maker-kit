# <App name> — Architecture

Decisions behind this shape are in [docs/adr](adr/). Tools and versions: [STACK.md](STACK.md). Data: [DATA_MODEL.md](DATA_MODEL.md). Rules: [DOMAIN_RULES.md](DOMAIN_RULES.md).

## 1. Big picture

<!-- fill T:features: a small text diagram of the components, who calls whom and over what (HTTP, events, database), and where users enter. -->

**Dependency rule**: UI and transport → application (use cases) → domain. Persistence and external services implement interfaces owned by the application or domain code. The domain imports no framework and no I/O.

<!-- fill S: how this stack expresses those layers, with its own conventions (folders, modules, server and client boundaries), and what enforces them in the checks -->

## 2. Repository layout

<!-- fill T:features: the tree, as the generators create it, with one comment per folder; then a table of features or modules with their contents in glossary terms and the dependencies allowed between them. -->

## 3. Domain

<!-- fill T:engine: where entities, value objects and rules live; time, ids and randomness passed in; how rules are tested. -->

## 4. Data and services

<!-- fill S: how data is read and written in this stack: client, transactions, migrations with their generator, generated types, caching and its invalidation -->

| Service | Use |
|---|---|
| <!-- fill T:services: one row per service: what it is used for in V0 --> | |

### Access rules

<!-- fill T:rules: who may do what, where it is enforced, how it is tested; ADR link. -->

### Between components

<!-- fill T:components: with several components: for each call or event, who starts it, the contract file, what happens when the other side is slow, down or answers twice (timeout, retry, idempotency key); which component owns each piece of data. With one component delete this section. -->

## 5. Application layer

- **Use cases**: one public operation, one responsibility, named as verb + noun. They load what the rules need, call the rules, and hand the result to persistence.
- **Failures** are typed values or errors with a stable code; they never carry user-facing text. The boundary (page, handler) maps them to messages or statuses.
- Input is validated at the boundary, before any use case.

## 6. Interface and cross-cutting

| Concern | Choice |
|---|---|
<!-- fill S: rows: UI state or request handling, routing, validation, strings and formats, errors and logging, configuration and secrets, authentication, dependency injection if any, lint and format -->
| <!-- fill T:features: extra libraries the features need, with their use --> | |

## 7. Analytics events (closed list)

<!-- fill T:analytics: the closed list of event names with their non-personal parameters, or "No analytics in V0". -->

## 8. Testing strategy

| Level | Where | Tool | Bar |
|---|---|---|---|
<!-- fill S: rows: domain, application, persistence, interface, end to end, access rules; the tool and folder of each -->
| End to end | | | <!-- fill T:scope: the main end-to-end path --> |

## 9. Environments

<!-- fill T:environments: what runs locally and how, which remote environments exist, how a change reaches them and who triggers it. -->
