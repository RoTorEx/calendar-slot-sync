# Run Calendar Slot Sync with systemd

The example units run one synchronization pass per timer activation. The
example cadence is 15 minutes, matching `poll_seconds = 900` in the root
[configuration example](../config.example.toml). Configure a single writer
for each namespace.

## New installation

1. Create a dedicated `calendar-slot-sync` system user and group. Install the verified
   wheel in an isolated environment. The example unit expects its executable
   at `/opt/calendar-slot-sync/venv/bin/calendar-slot-sync`.
2. Create the private state directory, `/var/lib/calendar-slot-sync` on a standard
   system installation, with mode 0700 and ownership for the service user.
   Set up `config.toml` there as that user and enter the actual account and
   route settings. Store OAuth files or service keys in its protected
   `secrets/` directory. The service creates state and logs in its state
   directory and publishes health under `health/`.
3. Run `scripts/install-systemd.sh` as an administrator to stage missing
   units. Use local systemd drop-ins for a different user, a different
   executable or config path, a health consumer, or a different cadence.
   Align the timer and `poll_seconds` when scheduling at another interval.
4. Run `doctor` and `preview` as the service user with the same config and
   environment the service will use. After verifying read/write roles and the
   proposed actions, stop other writers, enable the timer and inspect the
   next pass and health report.

Use the published hashed requirements with `--require-hashes`, then install
the wheel with `--no-deps`. The published wheel checksum covers the wheel
bytes. Keep installer tooling outside the service environment.

## Existing installation

The installer preserves existing units in `/etc/systemd/system` and their
settings. Keep the current service identity, explicit `CALENDAR_SLOT_SYNC_CONFIG`,
credentials, state, and health paths when replacing the wheel. Keep any
site-specific units and drop-ins outside the repository. For a unit change,
review the installed unit and drop-ins before staging it.

Stop the timer and its active pass before replacing the release or its
credentials. Verify the installed version and run an offline demo, then
`doctor` and `preview` with the configured service identity. Check a
successful pass and fresh health when restarting. For rollback, install an
earlier compatible wheel while retaining the current config, OAuth grants and
SQLite state. Back up SQLite using its online backup API or while the writer
is stopped.
