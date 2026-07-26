# Design notes

Balances are derived from postings instead of stored as mutable counters. This favors correctness and auditability. For larger ledgers, snapshots can accelerate reads while postings remain authoritative.

The event chain records the previous event hash, kind, canonical JSON payload, and timestamp. It makes unauthorized mutation detectable, but it does not prevent a privileged attacker from rebuilding the whole chain. Production anchoring should periodically publish the latest hash to a separately controlled store.

SQLite provides a useful single-process transactional boundary. A PostgreSQL adapter would use the same constraints, `SERIALIZABLE` isolation for posting, and tenant-aware composite keys.
