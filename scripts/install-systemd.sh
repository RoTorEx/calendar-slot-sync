#!/bin/sh
# Stage units only; cutover is an explicit operator step.
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
test "$(id -u)" -eq 0 || { echo 'Run as root' >&2; exit 1; }
for unit in calendar-slot-sync.service calendar-slot-sync.timer; do
  destination="/etc/systemd/system/$unit"
  if [ -e "$destination" ] || [ -L "$destination" ]; then
    printf 'Preserved existing unit %s\n' "$destination"
  else
    install -m 0644 "$root/deploy/$unit" "$destination"
  fi
done
systemctl daemon-reload
echo 'Configure the service and stop any other writer before enabling the timer.'
