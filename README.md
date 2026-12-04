# SlotSync

Python CLI and scheduled automation for Google Calendar busy-time copies.
The operator selects the source calendars, destinations and directed routes.
Source calendars remain read-only. There is no web server or Docker requirement.

The Python implementation preserves Calendar Slot Sync's TOML format, OAuth credentials
and managed-event identities. See [BUSINESS.md](BUSINESS.md) for calendar
behavior, [deploy/README.md](deploy/README.md) for server installation, and
[business/python-migration.md](business/python-migration.md) for migration rules.

[Privacy information](PRIVACY.md) explains data access, storage and removal.
Google setup and public app information are described in
[Google publication](business/google-publication.md).

## Development

Python 3.11 or newer and uv are required for packaging. The OAuth sync path uses
the standard library; the locked Google Auth dependency supports service-account
keys. The distribution is a portable Python wheel, not a bundled interpreter.

```sh
make install
uv run slot-sync --help
uv run slot-sync demo --json
make check
make package-release
```

Release packages are built under `~/construction_side/slot-sync/dist` by default.

## Configuration and commands

```sh
slot-sync setup --no-edit
slot-sync config --edit
slot-sync auth login --account source-a
slot-sync auth status --json
slot-sync doctor --json
slot-sync preview --details --json
slot-sync sync --apply --json
slot-sync status --json
```

With no command, the CLI displays help. `sync` previews unless `--apply` is
explicit. `preview` always previews. Options `--config`, `--state` and `--json`
work before or after the command. `init` and `setup-config` alias `setup`.
`config --edit` uses VISUAL, EDITOR or vi as a single executable, without shell
interpolation. Setup preserves an existing config.

In a source checkout, the default is `config.toml` at the repository root,
regardless of the working directory. `setup` copies the root
[`config.example.toml`](config.example.toml) with permissions 0600.
Enter the real account aliases and emails, calendar IDs, routes, visibility,
guests and credential paths in that private file. Git ignores `config.toml`
and `secrets/`. Relative credential paths resolve beside the actual config file.

The CLI chooses `--config`, then `SLOT_SYNC_CONFIG`, then the legacy
`CALENDAR_SLOT_SYNC_CONFIG` when set. With none of those set, an explicit `SLOT_SYNC_HOME`
selects its own `config.toml`. A wheel installation defaults to
`~/.slot-sync/config.toml` and brings the same example for `setup`.
Installed services can keep their explicit config paths across package updates.

`calendar ensure --account NAME` explicitly creates a named secondary calendar
if configured and absent. Normal synchronization never creates calendars.
The optional `time_zone` sets the time zone for newly created named calendars
and the CLI's `last_success_local` status field. It defaults to `UTC`.
Existing calendars and the health report's stored timestamps retain their time zones.
`availability --account NAME --start RFC3339 --end RFC3339` compares primary,
source and clone intervals; API results do not prove colleague UI behavior.

OAuth uses a loopback browser callback, PKCE, a random state and verified account
email. Each account has its own 0600 token file under a 0700 token directory.
Refresh does not open a browser. Reauthorization and transient failures have
different health states. Sign in locally, then transfer only the intended token
over SSH while the server writer is stopped. Never revoke a token merely to
remove its local copy: the server may use the same refresh grant.

For local `auth login` and `auth status`, `--client-stdin` accepts a complete
Desktop OAuth client JSON from a private pipe, up to 64 KiB. It uses the
configured `tokens_dir` and keeps the supplied client in memory for the command.

`auth status` validates local token metadata. Scheduled synchronization uses
the OAuth client path in its TOML configuration.

## Scheduling and persistence

On Linux, systemd runs `slot-sync sync --apply --scheduled --json`.
The timer owns the schedule and the process exits after each pass.
Keep the timer cadence and `poll_seconds` in sync when changing either, since
a health monitor uses `poll_seconds` to determine when a pass is overdue.

SQLite contains durable creation IDs and pass outcomes. An uncertain insert
reuses its saved ID; a confirmed deleted event receives a new ID for recreation.
Remote legacy ownership markers remain authoritative for adopting existing copies.
The application does not identify duplicates by title or time alone. Detailed
plans and per-operation audit entries stay in private daily JSONL logs. Audit
failure stops before further writes. No event titles or credentials appear in
public health snapshots.

Applied passes acquire both the legacy config lock and the SQLite state's lock.
All jobs must use the same state path. A preview reads without an apply lock,
never creates state and never advances health. Locks are local to the host;
multiple independent writable servers are unsupported. Use a single writer host.

SLOT_SYNC_STATE, SLOT_SYNC_LOGS and SLOT_SYNC_HEALTH_DIR
select persistent paths. CALENDAR_SLOT_SYNC_HEALTH_DIR remains accepted during migration.
Only `--scheduled` applied passes publish schema-v1 health. Foreground `run`
remains available for manual operation, aligns passes to poll_seconds boundaries
and handles SIGINT/SIGTERM. Do not run it alongside the system timer.

`daemon start|stop|restart|status` controls the installed Linux timer. Systemd
administration permissions are required; stopping also stops an active pass.
No macOS launch agent is installed by the Python project.

The legacy `auto_update` field is accepted for config compatibility, but code
updates are deliberately performed by deployment, never by the running sync.
The old Rust self-updater and macOS daemon installer are replaced by the Python
package and server timer. CLI `update` is not provided. This operational change
keeps rollback and dependencies explicit.

## Release

The initial Python patch continues the upstream 0.2.x version line. Use the
interactive `make release`, enter the exact version at its prompt, then run
`make release-push`. Only the current Python tag is pushed; inherited Calendar Slot Sync
tags are retained locally without publishing old Rust releases in this repository.
CI checks Linux and macOS, builds the wheel/source archive, installs the wheel
in a clean environment, and publishes checksummed assets for release tags.
No PyPI publication is configured.

## Local installation

Install the wheel in an isolated Python environment. Keep configuration,
credentials and state outside the package directory during upgrades.

## Local usage logs

See [usage logging](docs/usage-logging.md) for product events, privacy, paths,
rotation and interpretation limits.
