# Calendar validation

Before enabling a route, use `doctor` to verify source read and destination
write access. Use `preview` to inspect the proposed changes. Keep results
containing real event data, accounts, guests, deployment paths or recovery
instructions in private storage.

- Observe busy availability from a second account or the intended booking tool.
  A copy shown on a secondary calendar does not establish that the destination
  account appears busy. Validate the primary calendar path when account-wide
  availability is required.
- Read back the destination copy and verify its interval, selected title
  visibility and explicitly configured guests. Check guest receipt or RSVP
  independently when that behavior matters.
- Move and cancel test occurrences in an approved test calendar. Confirm a
  later pass reconciles the managed copies without editing source events,
  touching unrelated destination events or creating duplicate invitations.
- For a scheduler change, verify restart, the next successful pass, and the
  health report. Check the intended monitoring consumer when changing its
  installation or health path.

The offline suite covers planning, privacy, ownership, retry behavior and state
recovery. It uses synthetic data and exercises the [product rules](../BUSINESS.md).
