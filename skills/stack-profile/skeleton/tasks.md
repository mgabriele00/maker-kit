# Tasks of this stack

Read by `maker-kit:task-format` and plan-epic.

## M0 Foundations

- **T-001 Project scaffold** (always first): for each component, the `scaffold` and `foundation` commands of `.maker-kit/stack/stack.json` exactly as written, then the files of `.maker-kit/stack/proof/<component>/`; the folder skeleton of ARCHITECTURE §2; versions locked; `.env.example`; `python3 tool/checks.py` passes locally and in CI. A generator never overwrites the documents already in the repository: when it refuses a folder that is not empty, or brings its own README, AGENTS.md or .gitignore, run it in a temporary folder and merge. Out: feature code.
<!-- fill S: the other foundation tasks in order, one bullet each: local services, database and first migration, access rules and their tests, design system when there is a UI, authentication wiring, logging and errors -->

## Documents of a new epic

<!-- fill S: which files change with the data model or the configuration (migrations, generated types, .env.example) -->

## Pre-production epic

<!-- fill S: production environment, complete access rules, backups, monitoring, hardening for these services. Creating cloud projects stays an owner action. -->
