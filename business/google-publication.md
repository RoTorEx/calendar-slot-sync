# Google Calendar access

## Connect accounts with OAuth

Enable the Google Calendar API in your Google Cloud project and create a
Desktop OAuth client. Store the downloaded client JSON at the private path
configured in `[oauth].client`. The [example](../config.example.toml) uses
`secrets/oauth-client.json` relative to `config.toml`. Each account gets
a separate token file under `[oauth].tokens_dir`.

Set up routes before signing in. The CLI requests permissions based on each
account’s role.

| Role | Access |
| --- | --- |
| All connected accounts | Verify the signed-in email and query busy intervals |
| Source only | Read calendar events |
| Destination | Read and write events to manage copies |
| Destination with a named mirror | Also list calendars and create the configured calendar on request |

Run `auth login --account NAME` for each alias. The browser flow verifies the
account and saves its grant. `auth status` checks saved token metadata locally.
`doctor` reads the calendar roles. Use `preview` to check the plan before
running `sync --apply`.

For local `auth login` and `auth status`, `--client-stdin` accepts the Desktop
client JSON through a private pipe (up to 64 KiB). The client stays in memory
for that command. Scheduled runs read the file configured in `[oauth].client`.

If an account needs to sign in again, check the grant and the OAuth app’s
publishing status. Testing can limit refresh tokens to seven days. A revoked
grant or an organization’s policy can also require a new sign-in.
See [Google’s OAuth guidance](https://developers.google.com/identity/protocols/oauth2/production-readiness/sensitive-scope-verification#exceptions-to-verification-requirements)
and [server reauthorization](../deploy/README.md#renew-access-to-a-calendar).

## Service accounts

A service account needs its own key and explicit calendar sharing permissions.
Use the calendar ID even if the calendar does not appear in the account’s
calendar list. Reading source events requires event details. Writing copies
requires write access. For named destinations or guest invitations, configure
OAuth on the destination. See Google’s [calendar sharing](https://developers.google.com/workspace/calendar/api/concepts/sharing)
and [event attendee requirements](https://developers.google.com/workspace/calendar/api/v3/reference/events).

## Changing credentials

Keep the active credentials and token directory separate from a new client
until you have verified its grants. Preserve routes, calendar IDs, privacy
settings and copy identities when changing credentials. Verify the account,
client and required scopes, then check access with `doctor` and inspect
`preview`. Signing in alone never starts a sync.

## Public documentation

Describe synchronization through generic account aliases and sample events.
Keep deployment-specific domains, other project names, local installation
conventions and credential manager commands in private operator documentation.
The [app description](../publication/APP.md) and [privacy policy](../PRIVACY.md)
are the sources for public app information. Update them before publishing
derived pages.

## Repository and release privacy

Before changing repository visibility to public or publishing a public release
artifact, inspect the tracked content, full Git history and intended artifacts
for organization names, account and calendar identifiers, private URLs,
credentials, calendar contents and other user data. Use sanitized placeholders
in public examples. Cleaning only the latest tree is insufficient when sensitive
material remains in history; do not publish until both pass review.

Keep private configuration, state, audit logs and operator recovery details out
of publication. Confirm the intended repository or artifact destination and its
visibility after the authorized change. A request for public visibility does not
by itself authorize exposing the private identifiers or user data found above.
