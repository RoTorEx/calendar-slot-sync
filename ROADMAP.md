# Development direction

Current result: **source_a & source_b → destination** — a busy-time mirror of two
work calendars into a third, without meeting content or reverse synchronization.
We stop at this scope. Queue: [TASK.md](TASK.md).

## Implemented

Rust CLI: setup/config/home/version/update, demo, doctor, dry-run, sync, and run.
TOML can define sources, the destination, and explicit [[routes]].
The new template defines source_a → destination and source_b → destination.
There is service and user OAuth access, separate per-account login,
and automatic refresh of OAuth access tokens. There is recurrence handling, private Busy copies, read-back, and recovery.
Each route can invite configured colleagues to OAuth destination copies.
The existing four-account offline demo is kept as an engine check.

## Remaining for a working result

OAuth login, source reads, and owner/write permission on the destination primary calendar
are verified. The user now requests a separate calendar-slot-sync calendar inside destination;
configure its real ID, then verify actual writes, destination's real availability, colleague invitation delivery,
and both routes with CLI run running. Autostart is deferred.
Applied synchronization and colleague calendar availability are not confirmed yet. Public repository:
[RoTorEx/calendar-slot-sync](https://github.com/RoTorEx/calendar-slot-sync); releases are available on the
[Releases](https://github.com/RoTorEx/calendar-slot-sync/releases) page.

The personal calendar, all-to-all synchronization, a web interface, and other providers
are not part of the current stage. Update and automatic updates are part of the current release delivery.
