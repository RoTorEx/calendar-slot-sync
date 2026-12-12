# Local sync logs

Calendar Slot Sync writes logs under the `logs` directory in the application
home. Set `CALENDAR_SLOT_SYNC_LOGS` to use another directory. Keep this
directory private.

- `events.jsonl` records command and sync outcomes, timestamps, durations,
  operation IDs, preview or apply mode, change counts and error categories.
  It excludes event content, credential values and raw command arguments.
  A logging failure produces a warning and lets the command continue.
- `audit.jsonl` records plans and individual calendar operations. It can
  include titles, calendar IDs and guest addresses. If an audit write fails
  or a record exceeds 2 MiB, the sync stops before the affected write.

Each stream rotates across five files of up to 2 MiB each. During writes,
the application checks daily for records older than 90 days. An inactive
installation can retain older records until logging resumes.

The SQLite database stores copy identities used for retries and recovery.
Log rotation only affects the two log streams.
