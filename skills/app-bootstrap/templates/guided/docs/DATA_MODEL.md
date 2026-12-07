# <App name> — Data model (Firestore)

Rules: [DOMAIN_RULES.md](DOMAIN_RULES.md). <!-- fill T:data: link the ADR on data storage if there is one. -->

## Conventions

<!-- fill T:data: keep the stack-level conventions below and add the app-specific ones. -->
- Everything a user owns lives under `<root collection>/{ownerId}`, with `ownerId` = Firebase Auth `uid` (matches the ownership-only security rules).
- Ids are Firestore auto-ids generated on the client (they work offline), except where a deterministic id is stated.
- Field names are `lowerCamelCase` English, matching the domain entity fields.
- Dates of business events → `Timestamp` (the instant chosen by the user); `createdAt`/`updatedAt` → server `Timestamp`.
- Enums are stored as their Dart `name` string.
- Every document carries `schemaVersion: int` (starts at 1). Migrations are lazy (on read) and documented here.
- Derived fields are marked **(derived)** with the only code allowed to write them.

## Tree

```
<!-- fill T:data: the collection tree under the root collection -->
```

## Documents

<!-- fill T:data: one `### \`collection/{id}\`` section per collection: fields with types, derived fields, deterministic ids, size expectations. -->

## Indexes

<!-- fill T:data: composite indexes needed by the V0 queries (also in firestore.indexes.json), or "None in V0". -->

## Atomic write recipes

<!-- fill T:data: for each multi-document operation, the documents written in one WriteBatch and the online-only operations (batch limit 500). -->
