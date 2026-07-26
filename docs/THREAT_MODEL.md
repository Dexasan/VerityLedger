# Threat model

Protected assets include posting integrity, customer separation, business-reference uniqueness, and audit evidence.

Important production controls:

- authenticated actors and per-ledger authorization;
- immutable operator identity on every event;
- database encryption and managed backups;
- dual control for high-value entries;
- signed exports and external hash anchoring;
- rate limits and bounded descriptions;
- reconciliation against bank or processor statements.

The hash chain detects local mutation; it is not a substitute for access control or independent reconciliation.
