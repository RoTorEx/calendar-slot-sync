# Calendar Slot Sync

Calendar Slot Sync is a self-hosted command-line application that reflects calendar busy
time between Google accounts selected by its operator. It runs on the operator's
computer or server and uses Google Calendar API with explicit account consent.

The operator configures directed routes, destination calendars, title visibility
and optional prefixes. Source calendars remain read-only. Destination copies
contain the selected title and occupied interval; source descriptions, locations,
conference links, attachments and source guest lists are not copied. Hidden-title
mode remains available. Managed copies preserve stable identities across passes.

The operator controls credentials, local state, audit logs and removal.
For details on how the application handles data, see the
[privacy policy](../PRIVACY.md).

[Source code and releases](https://github.com/RoTorEx/calendar-slot-sync)
