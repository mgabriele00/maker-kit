# <App name> — Data model

Rules: [DOMAIN_RULES.md](DOMAIN_RULES.md). <!-- fill T:data: link the ADR on data storage if there is one. -->

## Conventions

<!-- fill S: conventions of this database: naming, key type, timestamps with time zone, enums, money type, how migrations are created and applied, where generated types go -->
- Derived data is marked **(derived)** with the only code allowed to write it.

## Overview

<!-- fill T:data: the entities and their relations, as a list or a small diagram; the owner of each when there are several services. -->

## Entities

<!-- fill T:data: one `### name` section per table or collection: fields with types, keys, constraints, access rule, size expectations. -->

## Indexes

<!-- fill T:data: indexes the V0 queries need, or "None beyond the keys". -->

## Atomic operations

<!-- fill T:data: for each operation that writes more than one record: what is written together and how; what is retried and how duplicates are avoided. -->
