# Notes for the agents

The commands, versions and sources are in `docs/STACK.md`.

`python3 tool/checks.py` prints one line per step and the end of the log of what fails. Run it as it is, from the repository root, without redirecting its output or joining other commands to it: that is the form the permissions allow.

## Planner

- For every file to create, look for a generator in `docs/STACK.md` first and put its command in Steps.
<!-- fill S: 2-5 decisions a plan must state in this stack (e.g. server or client component, transaction, migration, access rule) -->

## Implementer

- Create files with the generators of `docs/STACK.md` whenever one applies, then edit. Dependencies are added with the package manager's command, never by editing the manifest.
- The library's documentation for the installed version wins over memory: <!-- fill S: where to read it (local docs, MCP server, official site) -->

With several components, change only those in the task's `components`; run `python3 tool/checks.py --base <base commit>`, which also covers those that use them.

Checklist before handing back, on top of the general one:

<!-- fill S: 6-12 checkable items: the mistakes these tools make easy (stale cache, missing await, secrets reaching the client, missing index, N+1 queries, access rule forgotten…) and, with a UI, states, accessible names, contrast and layout at small widths -->

Cloud resources:

<!-- fill S: what may be run (local emulators and databases) and what may not -->

## Reviewer

Check, on top of the general points:

- **Generators**: a file that a generator of `docs/STACK.md` creates was made with it. Boilerplate written by hand in its place is `major`.
- **Boundaries** (several components): the contract changed before the code, generated code matches it, a change that breaks its users is versioned or updates them all, calls have a timeout, repeated messages do no harm, no component reads another's data store.
<!-- fill S: bullets for data integrity, architecture, security, tests and performance in this stack, each checkable by reading or by a command -->
