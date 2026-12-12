# Calendar Slot Sync

Block busy time across Google Calendar accounts with a self-hosted Python CLI.
Choose which calendars send busy intervals and where the copies appear. For
example, you can block time on a booking calendar while showing only “Busy”
for meetings on a separate account. Source calendars stay read-only.

## Try it locally

With Git, Python 3.11 or newer and uv installed, run the demo with synthetic
events. It works without Google credentials.

```sh
git clone https://github.com/RoTorEx/calendar-slot-sync.git
cd calendar-slot-sync
uv run --frozen calendar-slot-sync demo --json
```

The first pass creates 12 simulated copies. The second pass leaves all 12
unchanged. The remaining passes show what happens when a meeting moves or
is cancelled.

Calendar Slot Sync uses TOML, per-account OAuth credentials and stable
managed-event identities. See [BUSINESS.md](BUSINESS.md) for calendar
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
uv run calendar-slot-sync --help
make check
make package-release
```

Release packages are built under `~/construction_side/calendar-slot-sync/dist` by default.

## Configuration and commands

```sh
calendar-slot-sync setup --no-edit
calendar-slot-sync config --edit
calendar-slot-sync auth login --account source-a
calendar-slot-sync auth status --json
calendar-slot-sync doctor --json
calendar-slot-sync preview --details --json
calendar-slot-sync sync --apply --json
calendar-slot-sync status --json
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

The CLI chooses `--config`, then `CALENDAR_SLOT_SYNC_CONFIG`. An explicit `CALENDAR_SLOT_SYNC_HOME`
selects its own `config.toml`. A wheel installation defaults to
`~/.calendar-slot-sync/config.toml` and brings the same example for `setup`.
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

## Re-authorize a server account

A scheduled pass that ends with `OAuth account NAME requires sign-in` and a
health report with `error_kind: reauth_required` means Google rejected that
account's refresh grant (`invalid_grant`). The server cannot open a browser, so
sign in on a workstation and install only that account's token on the server:

1. Copy the server's config to a private temporary directory on the workstation
   (mode 0700) and point `[oauth] tokens_dir` at a directory inside it. Keep the
   accounts and routes identical: they decide the requested scopes.
2. Sign in, streaming the server's OAuth client JSON into the command so it is
   never written locally:
   `ssh SERVER 'sudo cat CLIENT_JSON' | calendar-slot-sync auth login --account NAME --client-stdin --config TMP/config.toml`
   Use the configured account's Google identity; a different identity is rejected.
3. Stop the timer, then install the new `NAME.json` atomically as the service
   user with mode 0600 (write a temporary file in the token directory, then `mv`).
4. As the service user with the service environment, run `doctor --json`
   (expect `ready: true`) and `preview --json`, then restart the timer, run one
   pass and check that the health report has `error_kind: null`.
5. Delete the temporary directory and its token copies. Do not revoke the grant.

`doctor` stops at the first failing account, so repeat for each account it names.
Running `auth login` without a readable config reports
`Invalid or unreadable config`; this also happens when the default config path
does not exist, so pass `--config` explicitly.

If every account expires about seven days after sign-in, the Google Cloud OAuth
app is still in the Testing publishing status, which limits refresh tokens to
seven days. Publish it to Production (see
[Google setup and publication](business/google-publication.md)); Google requires
an app name, support email, home page and privacy policy in Branding before
**Publish app** is enabled. Sign in again after publishing so that no account
keeps a token issued under the Testing limit.

## Scheduling and persistence

On Linux, systemd runs `calendar-slot-sync sync --apply --scheduled --json`.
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

Applied passes acquire both the config lock and the SQLite state's lock.
All jobs must use the same state path. A preview reads without an apply lock,
never creates state and never advances health. Locks are local to the host;
multiple independent writable servers are unsupported. Use a single writer host.

CALENDAR_SLOT_SYNC_STATE, CALENDAR_SLOT_SYNC_LOGS and CALENDAR_SLOT_SYNC_HEALTH_DIR
select persistent paths.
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
`make release-push`. Only the reviewed release tag is pushed.
CI checks Linux and macOS, builds the wheel/source archive, installs the wheel
in a clean environment, and publishes checksummed assets for release tags.
No PyPI publication is configured.

## Local installation

Install the wheel in an isolated Python environment. Keep configuration,
credentials and state outside the package directory during upgrades.

## Local usage logs

See [usage logging](docs/usage-logging.md) for product events, privacy, paths,
rotation and interpretation limits.

## License

[MIT](LICENSE)
