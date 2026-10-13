# Current tasks

Scope: **source_a & source_b → destination**. Rules: [BUSINESS.md](BUSINESS.md).

## Verify the result and launch

- [ ] Verify destination availability from a real work scenario according to
  [business/validation.md](business/validation.md).
- [ ] Check live movement, deletion, recurrence exceptions, and
  restart separately for source_a → destination and source_b → destination.
- [ ] Agree on all-day, tentative, and how to detect a stop.
- [ ] With a real colleague email configured for source_a → destination, verify invitation
  delivery, acceptance, moving the copy, guest removal, and cancellation; confirm their busy time.
- [ ] Measure synchronization delay with CLI run running at the configured interval (currently ten minutes). Autostart is deferred for now.

Further releases and scope expansion require a separate request.
The current request authorizes the public RoTorEx/calendar-slot-sync, the first release v0.1.0,
and installation from GitHub with working update and automatic updates.
