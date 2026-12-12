"""Explicit upgrades for installations created by scripts/install.sh."""
import fcntl
import hashlib
from http.client import HTTPException
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen

from . import __version__
from .config import SyncError, require


REPO = 'RoTorEx/calendar-slot-sync'
LATEST = f'https://api.github.com/repos/{REPO}/releases/latest'
VERSION = r'(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)'


def download(url):
    request = Request(url, headers={'User-Agent': 'calendar-slot-sync/' + __version__})
    try:
        with urlopen(request, timeout=30) as response:
            require(response.geturl().startswith('https://'), 'Expected HTTPS for release download')
            limit = 8 * 1024 * 1024
            data = response.read(limit + 1)
            require(len(data) <= limit, 'Release download exceeds 8 MiB')
            return data
    except (OSError, HTTPException) as exc:
        raise SyncError('Cannot download release from GitHub. Check connectivity and API limits.') from exc


def latest_release():
    try:
        release = json.loads(download(LATEST))
    except ValueError as exc:
        raise SyncError('Invalid GitHub release metadata') from exc
    require(isinstance(release, dict) and release.get('draft') is False
            and release.get('prerelease') is False, 'Expected a stable GitHub release')
    tag = release.get('tag_name')
    require(isinstance(tag, str) and re.fullmatch('v' + VERSION, tag, re.ASCII),
            'Invalid stable release tag')
    return tag[1:], release.get('assets')


def verified_file(assets, version, name):
    def fetch(filename):
        entries = [a for a in assets if isinstance(a, dict) and a.get('name') == filename]
        require(len(entries) == 1, 'Missing or duplicate release asset: ' + filename)
        data = download(f'https://github.com/{REPO}/releases/download/v{version}/{filename}')
        digest = hashlib.sha256(data).hexdigest()
        require(entries[0].get('digest') == 'sha256:' + digest, 'GitHub digest mismatch: ' + filename)
        return data, digest

    contents, digest = fetch(name)
    checksum, _ = fetch(name + '.sha256')
    require(checksum.strip() == f'{digest}  {name}'.encode(), 'Invalid checksum: ' + name)
    return contents, digest


def installed_version(home):
    executable = home / 'bin/calendar-slot-sync'
    require(not (home / 'bin').is_symlink() and not executable.is_symlink()
            and executable.is_file() and (home / 'pyvenv.cfg').is_file()
            and (home / 'bin/python').is_file(), 'Incomplete installation. Reinstall with scripts/install.sh.')
    try:
        result = subprocess.run([executable, '-V'], check=True, capture_output=True, text=True, timeout=15)
    except (OSError, subprocess.SubprocessError) as exc:
        raise SyncError('Cannot run the installed command with -V') from exc
    match = re.fullmatch(r'Calendar Slot Sync (' + VERSION + ')', result.stdout.strip(), re.ASCII)
    require(match, 'Cannot determine installed version')
    return match[1]


def install(home, version, assets):
    require(isinstance(assets, list), 'Missing release assets')
    prefix = 'calendar_slot_sync-' + version
    wheel_name = prefix + '-py3-none-any.whl'
    package, digest = verified_file(assets, version, wheel_name)
    requirements, _ = verified_file(assets, version, prefix + '-requirements.txt')
    with TemporaryDirectory() as directory:
        wheel = Path(directory).resolve() / wheel_name
        wheel.write_bytes(package)
        lock = wheel.parent / 'requirements.txt'
        lock.write_bytes(requirements + f'\n{wheel.as_uri()} --hash=sha256:{digest}\n'.encode())
        try:
            subprocess.run(['uv', 'pip', 'install', '--python', home / 'bin/python',
                            '--require-hashes', '-r', lock], check=True, capture_output=True)
        except FileNotFoundError as exc:
            raise SyncError('Install uv to update Calendar Slot Sync') from exc
        except subprocess.CalledProcessError as exc:
            raise SyncError('Installation failed. Check the Python environment and run -V before retrying.') from exc
    require(installed_version(home) == version, 'Installed version does not match the release')


def update(home, *, check=False):
    home = home.resolve()
    marker = home / '.calendar-slot-sync-install'
    managed = marker.is_file() and not marker.is_symlink()
    require(managed or check, 'Use scripts/install.sh to install the CLI first, or run update --check')
    latest, assets = latest_release()

    def compare(current):
        newer = tuple(map(int, latest.split('.'))) > tuple(map(int, current.split('.')))
        result = dict(current=current, latest=latest, updated=False, update_available=newer)
        if newer and not check:
            install(home, latest, assets)
            result.update(previous=current, current=latest, updated=True, update_available=False)
        return result

    if check:
        return compare(installed_version(home) if managed else __version__)
    with marker.open('rb') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise SyncError('Another update is in progress') from exc
        return compare(installed_version(home))
