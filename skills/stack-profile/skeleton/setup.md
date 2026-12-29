# Outward setup steps

Used by app-bootstrap. The rules of its setup phase apply to every step: check first, show the command, ask, run, record in `setup.*`.

## Setup

<!-- fill S: numbered steps, one per service. Each: the check that it does not exist yet, the official CLI command that creates it, the choices that cannot be changed later (region, plan), the `setup.*` entry. What costs money, billing and secrets are owner actions: give the exact place to click or command to run. When everything runs locally in V0, say "None: V0 runs locally". -->

## Before the first push

<!-- fill S: what must be applied or checked before the first push, and secret files that must not be in git status, or "Nothing" -->

## Hand-off

- sign in to each MCP server of `docs/STACK.md` that needs it: `/mcp` in Claude Code, after the restart;
- set the environment variables named in `.mcp.json` and `.env.example` in your shell or local env file, never in the repository;
<!-- fill S: other actions left to the owner, or delete this marker -->
