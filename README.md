# Calendar Slot Sync

Keep your booking calendar up to date when meetings arrive on other Google
Calendar accounts. Calendar Slot Sync runs on your computer or server and
copies busy intervals in the direction you choose.

For example, you use one account for bookings and two others for meetings.
A meeting on either source calendar from 10:00 to 10:30 creates a private
**Busy** event on the booking calendar. If the meeting moves, its copy moves
on the next sync. If the meeting is cancelled, the next sync removes the
upcoming copy. Both source calendars stay read-only.

## Try it locally

With Git, Python 3.11 or newer and uv installed, try a sync without Google
credentials. The first run installs the CLI and its locked dependencies in
the project's virtual environment. The demo uses only synthetic events.

```sh
git clone https://github.com/RoTorEx/calendar-slot-sync.git
cd calendar-slot-sync
uv run --frozen calendar-slot-sync demo --json
```

The first pass creates 12 simulated copies. The second pass leaves all 12
unchanged. The remaining passes show what happens when a meeting moves or
is cancelled.

## Install the CLI

From the clone, run `sh scripts/install.sh` to install the command at
`~/.calendar-slot-sync/bin/calendar-slot-sync`. Add that directory to
your shell's `PATH` or run the executable directly.

```sh
calendar-slot-sync -V
calendar-slot-sync update --check
calendar-slot-sync update
```

`-V` and `--version` print the installed version. Use `version --json`
for scripts. Lowercase `-v` adds diagnostic output on stderr.

`update --check` compares versions without installing anything. Run
`update` with uv available to install a newer stable release from
[GitHub Releases](https://github.com/RoTorEx/calendar-slot-sync/releases/latest).
The CLI checks the wheel and dependency list against the GitHub digests
and published SHA-256 files, installs with pinned hashes, then checks
the new version. It skips prereleases and never downgrades.

To keep the CLI and its data elsewhere, choose a dedicated directory.

```sh
sh scripts/install.sh --dir "$HOME/Calendar Tools"
"$HOME/Calendar Tools/bin/calendar-slot-sync" home
```

`--dir` takes precedence over `CALENDAR_SLOT_SYNC_INSTALL_DIR`.
The installed command finds its directory using the local
`.calendar-slot-sync-install` marker. Updates target that installation
and keep its configuration and SQLite state. If you set
`CALENDAR_SLOT_SYNC_HOME`, updates target the marked installation there.
For versions without `update`, run the installer once from a current
checkout. Keep using your package manager for unmanaged environments.
If you already store data elsewhere, set `CALENDAR_SLOT_SYNC_HOME` to
that location and check `home` and `config` before syncing.

## Choose what to copy

The [example configuration](config.example.toml) starts with one source
(`source-a`) and one destination (`primary`). A route connects account aliases.
The destination can be the primary calendar of the account you use for
bookings, or a separate calendar for viewing copies.

| Source event | Result with the example settings |
| --- | --- |
| Busy meeting or tentative busy invitation | A private **Busy** block at the same time |
| Meeting you declined or marked free | No block |
| All-day busy event | A block using the source calendar’s day boundaries |
| Recurring meeting moved to another time | The corresponding occurrence moves |
| Meeting cancelled before it starts | Its upcoming block is removed |

The example covers the next seven days. Set `horizon_days` from 1 to 30.
Choose `all_day_policy = "out_of_office_only"` to skip other all-day events.
Past copies and unrelated destination events stay in place.

With `mode = "hidden"`, choose the label with `hidden_title`. With
`mode = "visible"`, the copy uses the meeting title and public visibility.
Both modes support an optional `prefix`. Descriptions, locations, meeting
links, attachments and source guest lists stay on the source calendar.
Leave `attendees = []` to avoid sending invitations. See [Privacy](PRIVACY.md).

## Connect your calendars

Run these commands from the cloned repository. With an installed CLI, omit
`uv run --frozen` from each command.

1. Create a Google OAuth Desktop client with the Calendar API enabled.
   Save the client JSON as `secrets/oauth-client.json` relative to the
   directory containing `config.toml`.
   See [Google Calendar access](business/google-publication.md) for permissions.
2. Create and edit your private configuration.

   ```sh
   uv run --frozen calendar-slot-sync setup --no-edit
   uv run --frozen calendar-slot-sync config --edit
   ```

3. In `config.toml`, choose a unique `namespace` and keep it stable across
   runs. Set each `owner_email` to the Google account you will sign in with.
   Replace `source` and `target` with explicit, distinct calendar IDs.
   The alias `primary` names an account in this example. Use the actual
   calendar ID in `target`.
4. To include a second source, append the following to the example and
   replace the sample email and calendar ID. Both sources now feed the
   same destination.

   ```toml
   [[accounts]]
   name = "source-b"
   owner_email = "source-b@example.com"
   source = "REPLACE-SECOND-SOURCE-CALENDAR-ID"

   [[routes]]
   from = "source-b"
   to = "primary"
   mode = "hidden"
   hidden_title = "Busy"
   attendees = []
   ```

5. Sign in once per configured account. Each sign-in checks the account email.

   ```sh
   uv run --frozen calendar-slot-sync auth login --account source-a
   uv run --frozen calendar-slot-sync auth login --account primary
   ```

   If you added the second source, also run
   `uv run --frozen calendar-slot-sync auth login --account source-b`.
   Check the saved grants with `uv run --frozen calendar-slot-sync auth status --json`.

## Preview, apply and verify

Check access and review the proposed changes before writing any events.

```sh
uv run --frozen calendar-slot-sync doctor --json
uv run --frozen calendar-slot-sync preview --details --json
```

Look for `ready: true` from `doctor`. The preview reports `create`, `update`,
`delete` and `unchanged` counts under `changes`. Check the destinations and
any planned deletions. Detailed output can contain private calendar data.
Both `preview` and plain `sync` leave calendars untouched.

When the plan matches your intended routes, apply one pass and preview again.

```sh
uv run --frozen calendar-slot-sync sync --apply --json
uv run --frozen calendar-slot-sync preview --json
```

With the same source events and time window, the second preview should show
zero creates, updates and deletions. Open your booking tool and check the
meeting time. A secondary calendar can display a copy while the primary
calendar still appears available. See [Calendar validation](business/validation.md).

## Run on a schedule

On Linux, follow the [systemd guide](deploy/README.md). The example timer
runs every 15 minutes. Keep its interval aligned with `poll_seconds`.
Use `status --json` to inspect configured paths and any scheduled health
report. If an account needs to sign in again, follow the
[account recovery steps](deploy/README.md#renew-access-to-a-calendar).

For foreground scheduling, `run` applies changes repeatedly until interrupted.
Use one writer per namespace. Stop the timer before using foreground mode.
All runs for that namespace must share the same SQLite state.

## Configuration and storage

- `setup` preserves an existing config. `config` prints its path and `home`
  prints the data directory. In a checkout, the default config is
  `config.toml` at the repository root. Keep it and `secrets/` private.
- `--config` takes precedence over `CALENDAR_SLOT_SYNC_CONFIG`.
  `CALENDAR_SLOT_SYNC_HOME` selects a directory for the default config,
  state and logs. Relative credential paths resolve beside the config.
- `CALENDAR_SLOT_SYNC_STATE`, `CALENDAR_SLOT_SYNC_LOGS` and
  `CALENDAR_SLOT_SYNC_HEALTH_DIR` select individual storage locations.
  SQLite tracks managed copies across restarts. Keep [local logs](docs/usage-logging.md)
  private.
- `availability --account NAME --start RFC3339 --end RFC3339` compares
  busy intervals on the account’s primary, source and destination calendars.
  `calendar ensure --account NAME` creates a configured named secondary
  calendar if missing. Ordinary sync requires the calendar to exist.

## Development

Use Python 3.11 or newer and uv. Run `make install` to install dependencies,
`make check` for offline checks and `make package-release DIST_DIR=dist` to
build a wheel and source archive. See [sync rules](BUSINESS.md) and
[migration guidance](business/python-migration.md) for existing deployments.

Maintainers prepare a version with the interactive `make release` command.
After reviewing the version and tag, `make release-push` pushes the branch
and that tag. CI tests Linux and macOS and publishes checksummed release files.

## License

[MIT](LICENSE)
