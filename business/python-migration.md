# Python migration

Calendar Slot Sync preserves route direction, privacy settings, OAuth token
format and stable managed-event identities during deployment changes.
Operators can retain the canonical config path and relative credential paths
when replacing the executable. Config and SQLite state locks prevent overlapping
cooperating writers on a single host.

A deployment rename may set `namespace_id` to the verified digest of its
previous namespace. Before starting the writer, reconcile the ownership
metadata on existing copies and confirm their event IDs and SQLite keys.

Before cutover, compare old and new plans against the same unchanged source
data. Check destination access, event identity and privacy read-back, then
stop the old writer before enabling the Python timer. Verify that repeated
passes preserve existing managed event IDs, that the state survives restart,
and that health still reaches the configured consumer. Use the
[deployment guide](../deploy/README.md) for setup and rollback.

Keep live checks, provider identifiers, account data and deployment recovery
details in private storage. The [validation guide](validation.md) describes
which behavior to verify with the intended calendars.
