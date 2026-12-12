# Calendar Slot Sync changelog

## [Unreleased]

## [0.3.2] - 2026-12-12

- Add `update --check` and `update` for verified stable GitHub releases.
- Show the installed version in `--help` and document `-V` and `--version`.
- Install the CLI under `~/.calendar-slot-sync` or a custom directory
  selected with `--dir` or `CALENDAR_SLOT_SYNC_INSTALL_DIR`.
- Add the MIT license and a quick start for the offline calendar demo.

## [0.3.1] - 2026-12-05

- Use -V for version, -v for diagnostics on stderr, and --help for help.

## [0.3.0] - 2026-12-04

- Use Calendar Slot Sync names for the package, CLI, services and managed-copy
  metadata. Preserve copy identity through a verified `namespace_id` on rename.
- Read Desktop OAuth client JSON from stdin for local `auth login` and
  `auth status`, allowing a credential manager to supply it directly.
- Display the account name in uppercase above the OAuth authorization URL.

- Accept both CLI version flags and publish only the reviewed Python release tag.

## [0.2.15] - 2026-11-30

- Use a private root `config.toml` in source checkouts and ship the same neutral
  example in the wheel. Preserve explicit config paths on installed services.
- Configure the named-calendar and CLI status time zone in TOML. The formatted
  status timestamp is now `last_success_local`.
- Publish generic systemd units and preserve existing local units on install.
- Remove live account, routing and deployment details from the examples and docs.

## [0.2.14] - 2026-10-31

- Keep installation tooling outside the service environment; do not retain
  unused pip and its vendored dependencies in the calendar runtime.

- Refresh locked pyasn1 to 0.6.5 for ASN.1 decoder security fixes; retain
  calendar routes, credentials and synchronization semantics.
- Publish the hashed locked requirements and checksum alongside each wheel;
  exercise that exact dependency set in the release package smoke check.

## [0.2.13] - 2026-10-31

- Add bounded, metadata-only local product usage evidence; preserve business and recovery state.

## [0.2.12] - 2026-10-28

- Move custom installations to a dedicated per-application directory and update path references.

## [0.2.11] - 2026-10-23

- Keep archive packaging compatible with the CI host Python while retaining one prepared package version.

## [0.2.10] - 2026-10-23

- Consolidate the system installation into a single virtual environment.

## [0.2.9] - 2026-10-21

- Fix runtime directory permissions during systemd installation so the service
  can create its state and logs.

## [0.2.8] - 2026-10-20

- Rename the product, repository, CLI and Python package while preserving
  existing calendar ownership identities.

- Select Python 3.13 explicitly in the GitHub publisher so TOML version checks
  also run on runners whose system Python predates tomllib.

## [0.2.7] - 2026-10-20

- Replace the Rust runtime with a modular Python CLI and a systemd oneshot timer.
- Preserve current routes, legacy event identities, title modes, guests, OAuth
  credentials, privacy boundaries and schema-v1 monitoring.
- Persist creation IDs in SQLite to reconcile uncertain insert outcomes without
  choosing a new ID on each retry; retain local single-writer locking.
- Publish portable Python wheel/source artifacts with checksums and retain the
  original deployment for rollback.


## [0.2.6] - 2026-10-20

- Add Linux x86_64 release builds and a dedicated hardened systemd service.
- Publish safe atomic applied-sync health for independent monitoring,
  preserving last success across worker restarts.
- Identify invalid OAuth refresh grants and the account requiring sign-in,
  without treating temporary network/server failures as expired authorization.
- Document sole-writer server migration, reauthorization and Mac rollback.

- Default new explicit routes to `visible` and use it in the config template.
  Explicit routes that omitted `mode` now publish source titles; specify `hidden`
  to keep masking. Legacy configs without routes retain hidden all-to-all behavior.

## [0.2.5] - 2026-10-14

- Add explicit `visible` and `hidden` route modes. Visible copies publish source
  titles to calendar readers; hidden copies use `hidden_title` and private
  visibility. Both remain Busy. Legacy route settings keep their previous
  behavior until changed explicitly.
- Reconcile existing future copies in place when route mode changes, while
  leaving ended copies untouched.

- Align periodic synchronization to clock boundaries after the immediate first pass;
  the new 30-minute template runs at :00 and :30 and skips missed boundaries.

## [0.2.4] - 2026-10-13

- Add a `status` command with a readable local overview, actual running daemon
  version, latest synchronization result and Warsaw timestamps; support `--json`.

## [0.2.3] - 2026-10-13

- Original-title copies now inherit destination calendar visibility instead of being
  forced private, repairing existing managed copies in place while preserving source
  protection, IDs and guest responses. Masked copies remain private.
- Include applied periodic-pass success/failure history in daemon status, excluding
  previews and other configs. Align route template ordering and current documentation.

- Restart a matching loaded macOS daemon after successful manual or automatic updates
  and installation, preserving its configuration and autostart. Stopped jobs remain stopped.
- Check automatic updates before periodic passes, respecting the existing daily limit
  and reloaded config. Add `daemon restart` for explicit graceful reloads.

## [0.2.2] - 2026-10-13

- Added local macOS `daemon start/stop/status` using a persistent login LaunchAgent,
  the installed binary and an absolute config path. Start is idempotent; stop removes
  autostart. launchd supervises crashes while the existing config lock prevents overlap.
- Periodic runs now reload config before each pass and handle SIGTERM gracefully.
  Daemon timing uses poll_seconds; private launchd output logs accompany daily JSONL logs.

## [0.2.1] - 2026-10-13

- Added destination `retired_targets` for recoverable migration from secondary
  mirrors to an explicit primary calendar. Read all calendars before writing,
  verify new copies before deleting old managed copies, and preserve foreign events.
  Retired calendars permit deletion only; source, primary and active IDs are excluded.
- Fixed availability diagnostics to query the account primary even for
  destination-only accounts. Documented primary and secondary availability
  checks, invitation replacement and optional mirrored-title prefixes.

## [0.2.0] - 2026-10-13

- Simplified launch with `run` and writes enabled by default; `--dry-run`
  previews and one-shot `sync` still needs `--apply`. Removed availability acknowledgement
  and live-trial flags without changing destination-only write protection.
- Added private daily JSONL logs in CLI home with command/pass identities, full action
  plans, per-operation attempts and verified results, errors, retries and graceful stops.
  Durable logging failures stop further writes; credentials and authorization URLs are excluded.

- Added per-route literal title prefixes for original and masked modes; changing
  a prefix updates the existing copy and preserves its identity and guest responses.

- Set the template polling interval to 600 seconds (10 minutes); `poll_seconds`
  accepts positive integer seconds instead of the former 120-second limit.
  Restart a running CLI after changing the interval.

- Enforced one-way account separation for named calendars and destination-only
  writes at the Google HTTP boundary. Added create/update/delete and original-guest
  preservation checks so named-calendar mode cannot write to source accounts or primary calendars.

- Fixed live Google read-back: omitted transparency means the documented opaque
  default, preventing false mismatches and repeated repairs of already busy copies.

- Added an explicit live-trial apply mode restricted to named secondary calendars;
  it records unacknowledged availability without marking the scheduling check accepted.

- Added global `mirror_calendar_name` for an owned secondary destination found by
  exact name on every pass; missing, duplicate or primary matches stop sync without
  writes. Added explicit idempotent `calendar ensure` and `sync --details` previews.
  Named destinations request additional OAuth scopes only for destination accounts.

- Added per-route colleague email lists (`attendees`) for destination OAuth copies.
  Guest changes update existing copies; invitation updates and cancellations are sent,
  existing RSVP values are preserved, and unchanged passes do not re-invite guests.
  Source attendees are never copied. Service-account destinations and invitation
  feedback into configured accounts are rejected when guests are configured.

- Start with a configurable 7-day rolling synchronization window and reject
  horizons outside 1–30 days before accessing Google.

- Added per-account OAuth Desktop login: auth login/status, PKCE and state,
  email and scope verification, separate private refresh tokens and their refresh.
  TOML selects oauth/service_account globally or per account; the service key
  and existing configs are preserved. Synchronization uses the calendar token.

- Future release builds are limited to macOS Apple Silicon (M chips);
  Intel Mac and Linux were removed from the CI matrix. Published releases are unchanged.

## [0.1.1] - 2026-10-13

- Fixed automatic updates: the version check uses the public GitHub Releases
  redirect instead of the API, so it does not depend on the anonymous API request limit
  and does not require a GitHub token.

## [0.1.0] - 2026-10-13

- Configured the update command and installer to use the project's release
  repository. Added a daily background update check when working commands
  start (auto_update in TOML), an error log, a lock against parallel
  updates, and a ban on downgrades. Config and keys are preserved.
- Added build and install checks on main without publishing; a tag releases
  assets for macOS Apple Silicon, Intel, and Linux x86_64.

- Added explicit [[routes]] in TOML and a template for directed sync. Doctor and sync
  use only the roles of the selected routes. Old configs without routes
  keep the previous behavior. Each route supports masked with a configured
  title and original with the source title. Changing the mode updates copies.

- Added a local build via `make build-local` and a step-by-step
  guide for connecting Google Cloud and two personal Google Calendar accounts.

- Added a working Rust CLI: setup/config/home/version/update, demo, doctor,
  dry-run, sync, run, and free/busy diagnostics.
- Added Busy copies with private markers, invitation filtering, handling of
  expanded recurrences and exceptions, read-back, and recovery after failures.
- Added native Rust checks, local installation, packaging and smoke install,
  interactive release/release-push, and a GitHub Release workflow like the neighbouring CLIs.

- Recorded the Cross-calendar Busy Sync requirements from the original MVP and ANNEX 01.
- Added a queue for the hypothesis check and ambiguities, development stages,
  a manual GO / NO-GO protocol, and ten acceptance scenarios.
- Refined the first experiment: two personal accounts; access is not configured yet.
- Kept the document whitespace check in the extended `make check`.
