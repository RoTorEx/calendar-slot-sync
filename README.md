# calendar-slot-sync

A Rust CLI that mirrors busy time **source_a & source_b → destination**.
Originals stay in the two sources; destination receives Busy copies with a title
selected by each route's visibility mode.
Moves and deletions are reflected in the copies; nothing is written back.

Routes are defined in `~/.config/calendar-sync/config.toml`. Run `calendar-slot-sync setup`
for a new template or `calendar-slot-sync config --edit` for an existing one.
Setup preserves an existing config; the new template is [calendar-slot-sync.example.toml](calendar-slot-sync.example.toml).
source_a and source_b set `source` and `owner_email`; destination sets `target` and `owner_email`.
The exact IDs, access, and destination type still have to be configured and verified.

```toml
[[routes]]
from = "source_a"
to = "destination"
mode = "visible"
hidden_title = "Busy"
prefix = "[source_a] "

[[routes]]
from = "source_b"
to = "destination"
mode = "visible"
hidden_title = "Busy"
prefix = "[source_b] "
```

`mode = "visible"` copies the source meeting title and sets Google visibility to
`public`, so anyone who can view the destination calendar can see that title, even
with free/busy-only access. If the destination calendar is shared publicly, these
titles may be visible outside the organization; review calendar sharing before
using this mode. `visible` is the default for an explicit route when `mode` is
omitted. `mode = "hidden"` uses `hidden_title` (default `Busy`)
instead and sets visibility to `private`. Invited guests can still see the hidden
title. Both modes keep `transparency = opaque` and block time; Google's
`transparent` means Free and would defeat the availability goal. Source
descriptions, attendees, locations and links are never copied. Changing mode or
`hidden_title` updates existing future copies within the configured window at the
next pass, preserving their IDs and guest responses. Past copies remain untouched.
Old configs using `masked` or `title` still load with the same behavior.
Legacy `original` also keeps its old Google `default` visibility until the route
is explicitly changed to `visible`. Existing explicit routes with no `mode` now
switch from hidden to visible when upgraded; set `mode = "hidden"` explicitly if
their titles must stay masked. Configs with no `[[routes]]` retain their legacy
hidden all-to-all behavior.

Each route also accepts `prefix`, empty by default. It is prepended literally in
both modes: `prefix = "[source_a] "` with an original title `Standup` displays
`[source_a] Standup`. Include the desired space or separator in the prefix. Changing
or removing a prefix updates existing copies without changing their identities
or the source events; invited colleagues see the same resulting title.

Use the destination **primary calendar** to block availability when colleagues add the
destination email in Google Calendar's Find a time. A secondary calendar's busy blocks
are not automatically aggregated into the primary account. This was confirmed by
separate Google free/busy reads and a colleague's scheduling view.

```toml
# Root section: omit mirror_calendar_name for explicit destinations.
horizon_days = 14 # Rolling window from now; configurable from 1 to 30 days.
poll_seconds = 1800 # Every half hour, at :00 and :30.

[[accounts]]
name = "destination"
owner_email = "you@your-work-domain.example"
target = "you@your-work-domain.example" # Explicit primary Calendar ID.
# Optional migration from an old secondary destination:
# retired_targets = ["calendar-example-02@example.invalid"]
```

Keep the source_a and source_b accounts as sources only, and both routes into destination.
The current work routes use `mode = "visible"` with the prefixes `[source_a] ` and
`[source_b] `. The retained `hidden_title = "Busy"` applies if a route switches to
hidden mode. Configured colleagues
are invited only to destination copies; no source guests or events are changed.
The primary destination is the organizer. Configured account addresses remain
excluded from route attendees to prevent invitation feedback loops.

### Migrate an existing secondary destination

Remove the root `mirror_calendar_name`, set the destination `target` to its explicit
primary Calendar ID, and put the old secondary Calendar ID in that destination's
`retired_targets`. Keep the namespace stable. Stop a running CLI before editing.

Every pass reads both sources, the active destination and all retired destinations
before writing. The CLI creates/updates and verifies active copies before deleting
old copies. Cleanup requires ownership and removes only future events in this
instance's namespace; past copies, unrelated events and the calendar itself remain.
Retired calendars permit deletion only, never creation or updates. Source calendars,
account primary IDs, active destinations and duplicate cleanup IDs are rejected.
Interrupted passes reconcile without duplicating verified copies. Old guest invitations
are cancelled and replacements send new invitations; their old RSVPs do not transfer.
Keep `retired_targets` while cleanup is pending; remove it after a successful apply
and a subsequent preview with no pending cleanup. No migration happens during dry-run.

```bash
calendar-slot-sync doctor
calendar-slot-sync sync --dry-run --details
calendar-slot-sync run
```

`run` writes immediately and repeats at `poll_seconds`; Ctrl-C stops it.
`run --dry-run` previews periodically. One-shot `sync` previews unless `--apply`
is supplied. No availability acknowledgement flags or additional OAuth logins are
needed when the destination already has calendar event write permission.

`availability --account destination --start RFC3339 --end RFC3339` now always returns
`primary_busy` for the owner's explicit primary ID, even when destination is only a
destination. `source_busy` remains the configured source diagnostic, and `clone_busy`
reports the destination. These API diagnostics do not replace an observer's real
Find a time check.

### Local macOS daemon

`calendar-slot-sync status` shows a readable local overview: CLI version, daemon state and
its actual running version/PID, autostart, routes, authentication mode, window,
interval, automatic updates, latest applied periodic result and config/log paths.
Use `calendar-slot-sync status --json` for structured output. This command does not contact
Google or trigger an update. Human timestamps use Europe/Warsaw with the actual
CET/CEST offset; JSON retains UTC. The daemon version comes from its startup journal
matched to the current PID and config; unavailable evidence is shown as unknown.

```bash
calendar-slot-sync status
calendar-slot-sync daemon start
calendar-slot-sync daemon status
calendar-slot-sync daemon stop
```

`start` registers a per-user launchd agent, begins applied synchronization immediately
and enables autostart at the next macOS login, including after a reboot. Closing the
terminal does not stop it. Repeated start with the same config does not spawn another
worker; another config or an active foreground run requires stopping that worker first.
`stop` unloads the job and removes its autostart plist. Repeated stop is harmless.
`status` distinguishes autostart enabled, job loaded and actual running PID; registration
is not proof that Google synchronization succeeded. `sync.last_pass`, `sync.last_success`
and `sync.last_failure` report applied periodic-pass outcomes for the active config,
including timestamps, duration and errors; previews and other configs are excluded.
A historical failure can remain listed after recovery: inspect last_pass for the current
outcome. Timestamps in JSON retain UTC. Review the private daily JSONL logs.

The worker runs the installed `~/.config/calendar-sync/bin/calendar-slot-sync`, with an absolute config
path. `--config PATH daemon start` selects a different config. `daemon status/stop` work
without reading a valid config. Install the CLI before starting its daemon.
The same run loop uses `poll_seconds` (currently 1800 seconds), starts immediately and
rereads configuration before each pass. Edits take effect at the next pass; an edited
interval cannot shorten an already-running wait. Invalid config stops the worker before
further writes; launchd retries it. Source, destination and logging protections are shared
with foreground synchronization. Background errors also go to private
`logs/daemon.stderr.log`; console output goes to `logs/daemon.stdout.log`.

The agent plist is `~/Library/LaunchAgents/com.rotorex.calendar-slot-sync.plist`, mode 0600.
launchd restarts a failed worker with a 30-second throttle, preventing crash loops;
SIGTERM permits graceful shutdown, with a 120-second launchd exit timeout, after which
an interrupted pass is reconciled on the next start. `stop` waits up to 125 seconds
(the exit timeout plus five seconds for launchd to unregister the job). These are supervisor timings,
not the synchronization interval. No root service or VPS deployment is involved.
This is a login agent: it does not run before login or while the Mac is asleep.
Manual and automatic updates, and the installers, request a graceful restart of a
matching loaded daemon after replacing its binary. Its plist, config path and autostart
remain unchanged. The current pass finishes before launchd relaunches the installed
binary; its 30-second throttle may delay relaunch. A stopped daemon stays stopped.
`calendar-slot-sync daemon restart` explicitly requests the same reload for a loaded job. Do not start a separate foreground run alongside it.

### Hide mirrored copies in Dato

Dato 5.8.2's shipped exclusion settings support title equality, contains, starts-with,
ends-with and regex matching. Matching ignores case and surrounding whitespace.
Open **Settings → Events → Exclude events** and add these title rules:

- **Starts with**: `[source_a]`
- **Starts with**: `[source_b]`

Keep the original source_a and source_b calendars and the destination primary enabled;
hide the retired Calendar Slot Sync calendar. Apply exclusions to the event list and any
notification surfaces offered in the rule editor. Check the result on one actual
copy and its original before relying on it. The matching options were verified
from the installed artifact; the rule editor and actual hiding were not exercised
through automation. Exclusions affect Dato's display, not Google's busy status.
Other calendar apps need their own display rules; there is no global hide flag.

### Optional named secondary destinations

`mirror_calendar_name = "Calendar Slot Sync"` remains supported for explicit use cases that
do not require automatic primary availability. It resolves one uniquely named,
owned secondary destination; there is no fallback to the primary. Destination OAuth
needs calendar-list read and calendar-management scopes. `calendar ensure --account
destination` explicitly reuses or creates the named calendar in Europe/Warsaw and never
creates events. Missing or ambiguous calendars stop synchronization. Named mode
cannot be combined with `retired_targets`.

`from` and `to` refer to a `name` in `[[accounts]]`. Only route sources are
read; copies are managed only in their destinations. An empty route list,
unknown names, duplicates, and self-routes are rejected. Without `routes`, old
configs keep the previous "all to all" behavior; for the current scope, define
both routes explicitly. If a route is removed, its future copies are deleted on
the next successful pass as long as the destination remains in another route. If a destination
is excluded entirely, it is no longer read and its old copies remain;
plan their cleanup separately. Keep the namespace stable.

## Install from GitHub

```bash
curl -fsSL https://github.com/RoTorEx/calendar-slot-sync/releases/latest/download/calendar-slot-sync-install.sh -o /tmp/calendar-slot-sync-install.sh
sh /tmp/calendar-slot-sync-install.sh
rm /tmp/calendar-slot-sync-install.sh
calendar-slot-sync version
calendar-slot-sync update
```

The installer preserves an existing config and verifies the binary's SHA-256 and version.

## Quick start

```bash
make build-local
./calendar-slot-sync demo
make run ARGS=demo
make install-local
calendar-slot-sync --help
calendar-slot-sync version
calendar-slot-sync demo
```

`demo` runs without keys or network: four synthetic sources produce 12 copies,
a repeated pass makes zero changes, a move makes three updates, and a deletion makes three
deletions. It checks privacy and stopping before any write on a read error.
This demonstrates the engine; it does not confirm Google behavior.

`make install-local` installs the binary into `~/.config/calendar-sync/bin`, preserves
an existing config, and adds PATH to the shell profile, like the neighbouring CLIs.
For an already open terminal: `export PATH="$HOME/.config/calendar-sync/bin:$PATH"`.

## Basic commands

- `setup` (aliases `init`, `setup-config`) — creates the template and, in an interactive terminal, opens
  it in an editor; `setup --no-edit` suits scripts. An existing config
  is preserved. `EDITOR`/`VISUAL` sets the path to the editor executable.
- `config` — config path; `config --edit` opens it in an editor.
- `home` — the application home directory `~/.config/calendar-sync`.
- `version`, `-V`, `--version` — installed version; `--help` — help.
- `update` — updates the current binary from the latest public
  [GitHub Release](https://github.com/RoTorEx/calendar-slot-sync/releases) with
  SHA-256 and version verification, atomic replacement, and no downgrades.
  Config and keys are preserved. `--repo OWNER/REPO` and `CALENDAR_SLOT_SYNC_RELEASE_REPO`
  explicitly select another repository.

Automatic updates are enabled via `auto_update = true` at the TOML root (the
default for old configs is also true). When doctor, sync, run,
or availability starts with a valid config, and before each periodic run pass, the
installed CLI launches a background
check at most once per 24 hours through the public latest-release page,
without a GitHub API token. The release number is checked; the archive is downloaded
only for a new version. Errors do not interfere with the main command and are saved to
`~/.config/calendar-sync/update.log`; an attempt counts even on error, so the
network request is not repeated on every start. `auto_update = false` disables
this behavior. Help, version/home/config/setup, and the offline demo do not access
the network. Local development binaries are not updated automatically.
A running local daemon gracefully restarts after successful binary replacement,
using its existing config and autostart settings. An update that is already current,
a failed download or a failed replacement does not request a restart. A restart error
after installation is reported explicitly; inspect `daemon status` and the logs.
A foreground run uses the new binary on its next start. Automatic updates do not
create or enable a daemon.



## Authorization: service key or OAuth

Both methods are supported. An old config without `auth` uses the service key;
an existing `service_account_key` is preserved. At the TOML root, choose:

```toml
auth = "service_account"
service_account_key = "secrets/service-account.json"
```

This mode requires sharing sources with event-detail read access and the destination with write access.
In the checked source_a and destination settings, external sharing is limited to free/busy;
in that case the service key does not suit the current reading of events and writing
of copies. The key was verified successfully, but calendar access is not confirmed.

For user OAuth, create in the same Cloud project, in Google Auth platform:
[Branding](https://console.cloud.google.com/auth/branding) → Get started,
audience External; [Audience](https://console.cloud.google.com/auth/audience) →
Test users for the first login or In production for regular operation.
In [Clients](https://console.cloud.google.com/auth/clients), choose Create client →
Desktop app and download the JSON. This is a different file from the service account key.
Store it in `~/.config/calendar-sync/secrets/oauth-client.json` with permissions 0600.
API access may require approval from the work organization's administrator.

In an existing config, change the root `auth` and add `[oauth]` before
the first `[[accounts]]`. Other root parameters must stay above `[oauth]`:

```toml
auth = "oauth"
# Other root parameters, including service_account_key, namespace, and horizon_days.

[oauth]
client = "secrets/oauth-client.json"
tokens_dir = "secrets/oauth"

# Followed by the existing [[accounts]] and [[routes]].
```

Relative paths are resolved from the config.toml directory. Fill in the real
`owner_email` for the three accounts and keep the explicit routes. Login is possible before
the Calendar IDs are filled in; doctor/sync/run require valid IDs.

```bash
calendar-slot-sync auth login --account source_a
calendar-slot-sync auth login --account source_b
calendar-slot-sync auth login --account destination
calendar-slot-sync auth status
calendar-slot-sync doctor
calendar-slot-sync sync --dry-run
```

In each browser window that opens, choose the corresponding work account.
The CLI checks the email and granted scopes before saving. Sources request
event read access, destinations request event write access; free/busy
and email verification are also required. OAuth uses PKCE, state, and a local callback on 127.0.0.1.
`--no-browser` prints the link without opening a browser; it must be opened on the same
computer. Waiting for login is limited to 180 seconds. Cancellation, a wrong account,
or insufficient scopes keep the previous local tokens.

For mixed access, set `auth = "oauth"` or `auth = "service_account"`
inside the relevant `[[accounts]]`: this overrides the root mode for that account only.
`auth status` checks the presence and consistency of local credentials; it does not
verify that Google access is valid. It prints no secrets and does not access the network.

Each account is stored in a separate file `tokens_dir/<name>.json` (0600),
the directory is 0700. The refresh token is used to obtain a new access token on
each pass; the browser is not opened again. Logging in to another account keeps
the other tokens. In Testing mode, Google limits the Calendar refresh token
to seven days; In production removes this limit, but access revocation and corporate
restrictions may require logging in again.
[Google expiration rules](https://developers.google.com/identity/protocols/oauth2#expiration).

To move to a server, log in on the Mac and transfer the OAuth client,
the token directory, and the TOML over SSH, keeping permissions and relative paths. Do not run two
writers of the same namespace at the same time. Release builds support Apple Silicon
and Linux x86_64. For server installation, boot autostart, health notifications,
reauthorization and rollback, follow [Linux VPS operation](deploy/README.md).
A foreground `run` works while the process is alive. Start synchronization:

```bash
calendar-slot-sync run
```

Optional colleagues are configured independently for each route:

```toml
[[routes]]
from = "source_a"
to = "destination"
mode = "visible"
attendees = ["colleague@example.com", "another@example.com"]
```

Keep the separate source_b route; leaving its attendees empty keeps its copies without guests.
`attendees = []` is the default. Only these configured emails are invited to destination copies;
original meetings and their guest lists are untouched. Use the explicit destination primary Calendar ID as `target` to block account availability;
secondary destinations are optional and do not automatically block the account.
The current secondary design failed account availability; use the prepared primary destination.
The existing destination OAuth login already
has the required event-write scope; no colleague login or key is needed. Destination OAuth is
required because this service-account mode does not implement domain-wide delegation.
Plain email addresses are required; duplicates and configured account addresses are rejected
(the latter prevents invitation feedback into source calendars).

On the next applied pass, new colleagues are invited to every copy in the current window,
including existing copies. Removing an email removes that guest. Source moves, cancellations,
and deletion of future copies beyond the window send updates or cancellations to guests. Google
requests use `sendUpdates=all` whenever guests are involved; without guests they keep `none`.
Unchanged copies send no repeated invitations. Existing RSVP values are preserved during
updates, and a decline is not forcibly accepted. Google invitation settings and the colleague's
response determine whether the event appears and blocks their calendar:
[Google Calendar invitation behavior](https://developers.google.com/workspace/calendar/api/v3/reference/events/insert).
Guests see the configured mirrored title and interval; no Google Meet link is added.

After editing the TOML, review `calendar-slot-sync sync --dry-run`, then use the existing applied-sync
command after the availability check. A running worker loads changes before its next pass.

## Reference Google guide for the earlier experiment

This guide is kept for reference on Google Cloud and sharing setup.
Its two-way TOML and personal experiment belong to the earlier scope.
For the current scenario, use the new template above: read source_a/source_b,
write only destination, and verify with [business/validation.md](business/validation.md).

We start with two personal Google accounts A and B. If there is no second personal account
yet, it will be needed to check availability from another user's side.
Work accounts are added after the first experiment. External access is not
configured yet; the commands below are run by the owner in their own accounts.

### 1. Check the local binary

In the project directory:

```bash
make build-local
./calendar-slot-sync --version
./calendar-slot-sync demo
```

This is an optimized build for the current Mac, without a release commit, tag, or
publication. The `./calendar-slot-sync` file is not included in Git. To install into PATH:

```bash
make install-local
export PATH="$HOME/.config/calendar-sync/bin:$PATH"
calendar-slot-sync --version
```

After source changes, `make build-local` updates `./calendar-slot-sync`, and
`make install-local` updates the installed copy. The commands below use `calendar-slot-sync`;
`./calendar-slot-sync` from the project can be used instead. Both copies share the config.

### 2. Create a Google Cloud project and enable the API

Open the [Google Cloud Console](https://console.cloud.google.com/) as personal
account A. In the project picker, choose New project, set a name, for example
`calendar-slot-sync-personal`, create the project, and make sure it is selected.

In APIs & Services → Library, find **Google Calendar API** and click Enable.
[API page](https://console.cloud.google.com/apis/library/calendar-json.googleapis.com).
The CLI itself runs locally; there is no need to create a VM or Cloud Run for this step.
[API enablement documentation](https://developers.google.com/workspace/calendar/api/quickstart/python#enable_the_api).

### 3. Create a service account and download the JSON

Open IAM & Admin → Service Accounts → Create service account.
Set a name, for example `calendar-slot-sync-sync`, and finish creation. Leave additional
Cloud project access roles empty at this stage: event access
is granted in Google Calendar. Copy the new account's email, of the form
`calendar-example-01@example.invalid`.
[Creating a service account](https://docs.cloud.google.com/iam/docs/service-accounts-create).

Open this account → Keys → Add key → Create new key → JSON → Create.
The browser downloads a JSON file. It contains a private key: keep it local,
do not send it in chat, and do not include it in Git.
[Creating a JSON key](https://docs.cloud.google.com/iam/docs/keys-create-delete).

If creating a service account or key is forbidden by organization policy,
save the error text and stop this step. This is a concrete blocker;
do not change corporate restrictions just to continue the guide.

### 4. Put the key in the application directory

In the terminal, replacing the file name with the one actually downloaded:

```bash
mkdir -p "$HOME/.config/calendar-sync/secrets"
chmod 700 "$HOME/.config/calendar-sync/secrets"
mv -n "$HOME/Downloads/DOWNLOADED_KEY_NAME.json" \
  "$HOME/.config/calendar-sync/secrets/service-account.json"
chmod 600 "$HOME/.config/calendar-sync/secrets/service-account.json"
```

`mv -n` keeps an already existing key. If one exists, make sure the correct
service account is selected before using another key. The config path
may be absolute; `~` is not expanded in TOML. The path
`secrets/service-account.json` is resolved from the `config.toml` directory.

### 5. Prepare calendars in both accounts

Open [Google Calendar](https://calendar.google.com/) in the browser separately
as A and B. In each account, on the left next to Other calendars, click `+` → Create new
calendar. Name the calendar, for example `calendar-slot-sync Busy — A` / `calendar-slot-sync Busy — B`.
Create it as the account owner so that the calendar belongs to them.
[Creating a calendar](https://support.google.com/calendar/answer/37095).

Then, in each account, open Settings and sharing of the relevant calendar →
Shared with / Share with specific people or groups → Add people and groups.
Add the **service account email** from step 3 and grant:

| Calendar | Permission for the service account |
|---|---|
| Primary calendar with originals | See all event details — read events |
| New copies calendar | Make changes to events — change events |

Repeat for A and B. The service account does not require a manual Gmail login;
the CLI uses the downloaded key. Actual access is verified in step 7.
[Sharing permissions](https://support.google.com/calendar/answer/37082?hl=en).

In the settings of each of the four calendars, open **Integrate calendar →
Calendar ID** and copy the ID. The primary ID often equals the owner's email;
a secondary calendar ID usually ends with `@group.calendar.google.com`.
Use exactly the Calendar ID field, not the iCal URL or the browser link.
[Where to find the Calendar ID](https://support.google.com/calendar/answer/44105?hl=en-GB).

For the experiment, additionally share A's primary calendar with account B,
and B's primary with A, with the **See only free/busy** permission. These are viewer permissions,
separate from the service account's permissions. They are needed to compare guest availability.
[Checking another user's availability](https://support.google.com/calendar/answer/6294878).

### 6. Fill in the local config

```bash
calendar-slot-sync setup --no-edit
calendar-slot-sync config
nano "$HOME/.config/calendar-sync/config.toml"
```

If the config already exists, setup preserves it. Fill it in following the sample,
replacing all `REPLACE` values with real emails and Calendar IDs:

```toml
service_account_key = "secrets/service-account.json"
namespace = "calendar-slot-sync-personal"
horizon_days = 7
poll_seconds = 600
all_day_policy = "out_of_office_only"

[[accounts]]
name = "personal-a"
owner_email = "calendar-example-03@example.invalid"
source = "calendar-example-03@example.invalid"
target = "calendar-example-04@example.invalid"

[[accounts]]
name = "personal-b"
owner_email = "calendar-example-05@example.invalid"
source = "calendar-example-05@example.invalid"
target = "calendar-example-06@example.invalid"
```

owner_email is the person's email, not the service account's. source is that person's
originals calendar; target is their separate copies calendar. Do not use
`primary`: for a service account it refers to a different calendar.

Ordinary events with timed start and end suit the first test.
`out_of_office_only` skips ordinary all-day events and keeps all-day events
only of the Out of Office type. If ordinary Busy all-day events need to be copied, the
operator explicitly chooses `busy`; the birthday and workingLocation types are still
excluded. The values 7 days and 600 seconds (10 minutes) are configurable parameters.
Keep the namespace stable after synchronization starts.

By default, the config is at `~/.config/calendar-sync/config.toml`.
`CALENDAR_SLOT_SYNC_CONFIG` sets another path, and `--config PATH` takes precedence over it.

### 7. Check the integration without writing

```bash
calendar-slot-sync doctor
calendar-slot-sync sync --dry-run
```

Expected: `ready: true`, source_readable and target_writable for both accounts.
A source may have reader; a destination needs writer or owner
(writerWithoutPrivateAccess is also supported). doctor checks roles,
but does not create events yet and does not prove account availability.

Dry-run shows create/update/delete/unchanged. These are events from both sources
over the whole selected horizon, so create may be more than one.
Before writing, check that the correct source calendars and destinations are configured.
Original content does not appear in the output.

Typical causes of errors:

| Result | What to check |
|---|---|
| Config error / placeholders | All REPLACE values, emails, explicit Calendar IDs, and required fields are filled in |
| Cannot read service-account key | The file exists, the path is resolved from the config, TOML does not use `~` |
| Invalid service-account JSON | The downloaded JSON is the service account's |
| Authorization error | The key is valid, the service account is enabled, the system clock is correct |
| HTTP 403 when reading events | Calendar API is enabled in the key's project; source/target have the correct permissions |
| HTTP 404 | The Calendar ID is correct; the calendar is shared with the right service account |
| ready: false | The source has event read access and the target has event change access |
| Another calendar-slot-sync process | Stop run for this config before a separate sync |

For an unknown error, save the command output without the JSON key content;
do not infer integration readiness from UI settings alone.

### 8. Check the availability hypothesis

Choose a free future interval within the horizon. Create a draft
event in A, add B as a guest, and open Find a time; do not send the invitation.
Check B's row specifically, not the combined calendar grid.

First create a temporary Busy in B's primary calendar: A should see B
as busy. Delete the control event and make sure B is free again.
Then create the same temporary `Busy` only in B's copies calendar and repeat
the observation from A. Check hiding the copies calendar, moving, and deleting the block;
repeat in the opposite direction. Booking pages in use are checked
separately. Full protocol: [business/validation.md](business/validation.md).

If B stays free, this is a NO-GO for secondary calendars: authorization may
work, but the main product result is not achieved. Reconsider the destination of the Busy copies.

Remove the manual test blocks before synchronization. The CLI does not manage manually
created events without its private markers. Success of this check on personal
accounts does not replace checking the work accounts.

### 9. Check writing and enable periodic operation

For the route lifecycle check, create an ordinary Busy event in source A, without guests,
in a free future interval. Review the dry-run and then apply:

```bash
calendar-slot-sync sync --dry-run
calendar-slot-sync sync --apply
```

`Busy` should appear in B's copies calendar; the source keeps the original.
The CLI confirms read-back; additionally look at the event in Google Calendar
and at B's availability from the other account. A repeated sync does not create a duplicate.
Move the original, repeat sync, and check that the copy moved; delete the original,
repeat sync, and check that its copy disappeared. Repeat B → A.

After that, run in the terminal:

```bash
calendar-slot-sync run
```

The foreground process works while it is open and running; Ctrl-C stops it.
Use `calendar-slot-sync daemon start` for local background operation and autostart after login.

The availability diagnostic command requires --account NAME and --start/--end
in RFC3339 with an explicit UTC offset. For user times, use
Europe/Warsaw and the offset for the selected date. It shows source busy time
and copies busy time separately, without proving the combined account availability.

`--json` gives machine-readable JSON for diagnostics and paths/version; run emits one
JSON object per line. update and opening the editor do not support this flag.

## Synchronization and hypothesis check

Manual experiment: [business/validation.md](business/validation.md).
Current checks and ambiguities: [TASK.md](TASK.md).
After the external availability check, the write commands are available:

```bash
calendar-slot-sync sync --apply
calendar-slot-sync run
```

The flag confirms the check performed by the operator; the CLI cannot prove
"Find a time" behavior on behalf of a colleague. Without `--apply`, both modes only read and
show change counts. `run` starts passes at the configured interval,
writes errors to stderr, and retries on the next pass; Ctrl-C ends the process.
The authorization key is refreshed at the start of each pass.

`availability --account NAME --start RFC3339 --end RFC3339` shows the busy time
of the source and of the copies calendar separately. Times require an explicit UTC offset;
this request does not confirm the combined account availability.

The engine expands recurrences through the Google API, accounts for moved and cancelled
occurrences, and does not copy Free events, invitations declined by the owner, birthday, or
workingLocation. Tentative events and the owner's "maybe" response are allowed
if the event is not Free. All-day events require an explicit policy:
`out_of_office_only` or `busy` (the second option includes ordinary Busy all-day events).
All-day copies are represented as a timed interval from midnight to midnight in the
source's time zone, so that different destination calendar time zones do not shift busy time.

Mapping state is stored in private markers on the Google copies with hashes,
without source IDs or content; the copy title is set by the route. A repeated pass finds previously saved
copies after a lost response or a restart. Only copies of its own
namespace are managed; source and unrelated events are not changed.

All sources and destinations are read with all pages before writing. A read
error cancels the whole plan. After each write, the result is read back;
on error, the pass stops, already saved changes remain, and the next
pass restores the mappings. New busy time is created before stale
copies are deleted. Run one instance on one host with one config:
a file lock prevents parallel runs of this config; there is no distributed
lock between VPSs.

The protected window runs from the current moment `horizon_days` ahead. Past
copies are left unchanged. Future managed copies beyond the window are deleted
on a successful pass. Set `horizon_days` to an integer from 1 to 30;
the template starts with 14 days. Values outside that range are rejected before Google access.
`poll_seconds` sets a positive integer interval aligned to UTC clock boundaries;
the template uses 1800 seconds, so passes start at :00 and :30 in Warsaw as well.
The first pass starts immediately. After each pass, the worker waits for the next
boundary, skipping any missed boundaries instead of running back-to-back.
Configuration is reread before each pass; changing the interval does not shorten
an existing wait. A source change can wait up to the configured interval plus
pass duration under normal operation; real delay remains to be measured.

## Local logs

Every operational command automatically appends a private JSONL journal to
`~/.config/calendar-sync/logs/YYYY-MM-DD.jsonl`. File dates and timestamps use UTC;
records include session and pass IDs, PID, command outcome, effective routes/window,
full action plans (including titles and configured guests), each mutation attempt,
verified result, failures, retry timing and graceful Ctrl-C shutdown. This happens
without `--details`, redirection or a background launcher. OAuth tokens, client
secrets, private keys and authorization URLs are not journaled. HTTP bodies and
headers are not captured. Help/version flags parsed by Clap do not create a session.

The directory is 0700 and files are 0600. Each record is locked and synced to disk
before proceeding; failed logging stops the process before the next mutation.
A failed mutation or a missing completion record may indicate an uncertain remote
outcome; reconcile again rather than recreating copies manually. Daily files are
retained until explicitly removed by the owner; no history is silently deleted.
The existing updater keeps its additional diagnostics in `update.log`.

To follow today's journal:

```bash
tail -f "$HOME/.config/calendar-sync/logs/$(date -u +%F).jsonl"
```

## Checks and build

```bash
make install       # dependencies from Cargo.lock
make check         # fmt-check, check, clippy, tests, release build, shell syntax
make build
make build-release
make build-local   # optimized binary in ./calendar-slot-sync without publication
make test
make lint
make fmt
make version
make smoke-install # archive + SHA-256 + install into an isolated directory
```

Builds and packages are in `~/construction_side/calendar-slot-sync` by default;
`CARGO_TARGET_DIR` and `DIST_DIR` can be overridden. After the build, the release binary
is at `~/construction_side/calendar-slot-sync/target/release/calendar-slot-sync`.

## Releases

Public repository: [RoTorEx/calendar-slot-sync](https://github.com/RoTorEx/calendar-slot-sync).
After committing changes and a separate release
request, run interactively:

```bash
make release
# Enter the MAJOR.MINOR.PATCH version at the command prompt.
make release-push
```

As with the neighbours: `make release` checks for a clean `main`, fetches tags, runs
checks, updates Cargo.toml/Cargo.lock and CHANGELOG, creates a separate commit
and an annotated tag. It does not publish by itself. `make release-push` pushes `main`
and annotated tags without force; the release tag must point to HEAD.

The current release build scope is macOS Apple Silicon (M chips),
`aarch64-apple-darwin` and Linux `x86_64-unknown-linux-gnu`. Intel Mac and Linux ARM are deferred; adding platforms requires
separate agreement. Previously published assets remain available.
A push to main and a manual run check the build without publishing. A tag runs
version verification, packaging, smoke install, and a GitHub Release with the archive
`calendar-slot-sync-macos-aarch64.tar.gz`, `calendar-slot-sync-linux-x86_64.tar.gz`, SHA-256 files,
and `calendar-slot-sync-install.sh`.
The public installer uses `RoTorEx/calendar-slot-sync` by default and accepts `--version`, `--archive`, `--install-dir`,
`--config-dir`, `--no-path-update`; the repository can be overridden
via `CALENDAR_SLOT_SYNC_INSTALL_REPO=OWNER/REPO`. Configs are preserved on update.

## Documents and Kernel

- [BUSINESS.md](BUSINESS.md) — product purpose, behavior, and boundaries.
- [ROADMAP.md](ROADMAP.md) — development state and remaining stages.
- [CHANGELOG.md](CHANGELOG.md) — notable changes.
- [AGENTS.md](AGENTS.md) — routing of working instructions.

```bash
make vibe-pull
# If the Kernel path has changed:
make vibe-kernel-set KERNEL=/absolute/path/to/vibecoding-kernel
make vibe-pull
```
