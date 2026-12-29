# Projects with several components

Read when the project has more than one component: a frontend with its API, or microservices. Everything lives in **one repository**; the build loop commits each task on one `main`.

## Decide with the owner

- **Why each component is separate**: team, scaling, release cycle, technology or isolation. Without a reason it is a module of another component.
- **Who owns each piece of data.** One component writes it; the others ask or listen. Never a shared table.
- **How they talk**: request/response when the caller needs the answer now; events when it does not. One style per need, not one of each kind.
- **What stays consistent and when**: which operations span components, and what the user sees while they complete or when one fails.

## In `stack.json`

- `uses`: the components this one calls or listens to. A change to those checks this one too.
- `contracts`: the files both sides are built from, in `contracts/`:

  ```json
  "contracts": [{"name": "orders API", "path": "contracts/orders.yaml", "format": "OpenAPI 3.1", "provider": "orders", "used_by": ["web"]}]
  ```

  The code on both sides is generated from the file, or tested against it, with the format's official tools; the command is a `prepare` step or a check of each side, and a linter or breaking-change check of the format runs too. When a dependency needs no contract (a shared library), give the reason in the component: `"no_contract": {"<name>": "<reason>"}`.
- `checks` (top level): the checks of the whole project, run from the root: at least one real call or event through the components, started by one command that also cleans up after itself (e.g. a script around `docker compose up --wait` and `down`). Required with more than one component. Every component is already prepared when it runs.
- `.maker-kit/stack/proof/project/`: the shared root files they need (contracts, `compose.yaml`, the script).

Research each technology on its own (§2 of the skill), and also: the contract tooling for both sides, the local environment, tracing across components.

## Practices to put in the profile

- Every component builds, tests and starts alone; the others are replaced by a fake that follows the contract.
- Contracts change compatibly: add, do not rename or remove. A breaking change is a new version, with the old one kept until nobody uses it.
- Calls have a timeout and a limited retry only when repeating is safe; writes that may be repeated carry an idempotency key.
- An event and the data change that causes it are saved together (outbox) and handled so that receiving it twice does no harm.
- Health endpoint, structured logs and one correlation or trace id passed along every call and event.
- Images from the official base of each language, exact version, not running as root.

Keep what this project needs: two components do not need a broker, a gateway or a service mesh.
