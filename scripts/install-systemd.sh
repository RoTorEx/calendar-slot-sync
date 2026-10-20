#!/usr/bin/env sh
set -eu

if [ "${1:-}" = --help ]; then
    echo "Usage: sudo sh scripts/install-systemd.sh /path/to/calendar-slot-sync"
    echo "Install the Linux binary and unit; preserve config/tokens; do not start synchronization."
    exit 0
fi
[ "$(uname -s)" = Linux ] || { echo "ERROR: systemd installation requires Linux" >&2; exit 1; }
[ "$(id -u)" = 0 ] || { echo "ERROR: run this installer as root" >&2; exit 1; }
binary="${1:?binary path is required}"
[ -x "$binary" ] || { echo "ERROR: executable binary is missing" >&2; exit 1; }
"$binary" --version
root="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
id calendar-slot-sync >/dev/null 2>&1 || useradd --system --home-dir /srv/example-calendar-sync --shell /usr/sbin/nologin calendar-slot-sync
install -d -o calendar-slot-sync -g calendar-slot-sync -m 0755 /srv/example-calendar-sync /srv/example-calendar-sync/health
install -d -o calendar-slot-sync -g calendar-slot-sync -m 0700 /srv/example-calendar-sync/.config/calendar-sync
install -d -o calendar-slot-sync -g calendar-slot-sync -m 0755 /srv/example-calendar-sync/.config/calendar-sync/bin
temporary="/srv/example-calendar-sync/.config/calendar-sync/bin/.calendar-slot-sync-install-$$"
trap 'rm -f "$temporary"' EXIT HUP INT TERM
install -o calendar-slot-sync -g calendar-slot-sync -m 0755 "$binary" "$temporary"
mv "$temporary" /srv/example-calendar-sync/.config/calendar-sync/bin/calendar-slot-sync
install -o root -g root -m 0644 "$root/deploy/calendar-slot-sync.service" /etc/systemd/system/calendar-slot-sync.service
systemctl daemon-reload
echo "Installed calendar-slot-sync.service; configure OAuth and disable auto_update before starting."
echo "Stop every other writer first, then: sudo systemctl enable --now calendar-slot-sync.service"
