# Dhaba Express Build Plan

## Workflow

- Implement one milestone at a time on a feature branch.
- Run that milestone's tests plus the full suite before opening a pull request.
- Do not modify the provided tests.
- Merge PRs into `main` in milestone order after verification.

## Milestones

1. **Foundation** — validated settings, SQLite initialization and menu seed, request timing middleware, domain error handler, and `/health`.
2. **Schemas** — Pydantic input/output models, validation rules, enums, and ORM serialization.
3. **Menu** — public menu listing, filters, and single-dish lookup.
4. **Authentication** — registration, Argon2 password hashing, JWT login, current-user lookup, and staff authorization.
5. **Orders** — create, list, retrieve, ownership checks, totals, and cancellation.
6. **Kitchen** — weather lookup, retryable payment, background cooking workflow, stove limits, and status transitions.
7. **Live operations** — SSE order events and staff-only sales reporting.

## Acceptance

- All 67 supplied tests pass.
- The existing web page can register, log in, place an order, start cooking as staff, and observe live status changes.
- README contains reproducible setup and demo instructions.
- No secrets, database files, or logs are committed.
