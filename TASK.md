# Current tasks

Scope: **source_a & source_b → destination**. Rules: [BUSINESS.md](BUSINESS.md).

## 1. Connect the work calendars

- [ ] Establish the owner emails and Calendar IDs of the source_a and source_b sources and
  the destination destination; choose the primary or secondary destination calendar.
- [ ] Create an OAuth Desktop app client and log in to the work accounts via auth login.
  source_a and destination limit external sharing to free/busy; the service key
  is installed, but the currently required sharing permissions are unavailable for them. Check
  corporate OAuth permission and source_b's restrictions.
- [ ] Fill in ~/.config/calendar-sync/config.toml from the new template with two routes.
  Keep the key outside the repository. setup does not overwrite an existing config.
- [ ] Run doctor and dry-run; verify that writes are planned only in destination.

## 2. Verify the result and launch

- [ ] Verify destination availability from a real work scenario according to
  [business/validation.md](business/validation.md).
- [ ] Go through creation, repeated pass, move, deletion, recurrences, and
  restart separately for source_a → destination and source_b → destination.
- [ ] Agree on all-day, tentative, the horizon, and how to detect a stop.
- [ ] Measure the delay of up to two minutes with CLI run running. Autostart is deferred for now.

Further releases and scope expansion require a separate request.
The current request authorizes the public RoTorEx/calendar-slot-sync, the first release v0.1.0,
and installation from GitHub with working update and automatic updates.
