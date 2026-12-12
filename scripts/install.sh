#!/bin/sh
set -eu
umask 077

dir=${CALENDAR_SLOT_SYNC_INSTALL_DIR:-"$HOME/.calendar-slot-sync"}
if [ "$#" -ne 0 ]; then
    if [ "$#" -ne 2 ] || [ "$1" != --dir ] || [ -z "$2" ]; then
        echo 'Usage: sh scripts/install.sh [--dir PATH]' >&2
        exit 2
    fi
    dir=$2
fi

source_dir=$(CDPATH= cd -- "$(dirname "$0")/.." && pwd -P)
mkdir -p -- "$dir"
dir=$(CDPATH= cd -- "$dir" && pwd -P)
marker="$dir/.calendar-slot-sync-install"
if [ -L "$marker" ] || [ -L "$dir/bin" ]; then
    echo 'Choose an installation directory with a local marker and bin directory.' >&2
    exit 1
fi
if [ -f "$marker" ]; then
    test -f "$dir/pyvenv.cfg" && test -x "$dir/bin/python" || {
        echo 'Incomplete Python environment. Choose a new directory.' >&2
        exit 1
    }
else
    if [ -e "$dir/bin" ] || [ -e "$dir/pyvenv.cfg" ] || [ -e "$marker" ]; then
        echo 'Choose a dedicated directory without an existing runtime.' >&2
        exit 1
    fi
    uv venv --python '>=3.11' --allow-existing "$dir"
    touch "$marker"
fi

uv pip install --python "$dir/bin/python" --require-hashes -r "$source_dir/requirements.lock"
uv pip install --python "$dir/bin/python" --no-deps --reinstall "$source_dir"
"$dir/bin/calendar-slot-sync" --version
printf 'Executable: %s/bin/calendar-slot-sync\n' "$dir"
