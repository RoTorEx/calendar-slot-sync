"""One executable for operators and the system scheduler."""
import argparse
from datetime import timezone
from importlib.metadata import PackageNotFoundError, distribution
import json
import os
from pathlib import Path
import signal
import sqlite3
import subprocess
import sys
from tempfile import NamedTemporaryFile
import threading
import time
from . import __version__, oauth
from .config import Config, SyncError, require
from .google import Google, http
from .model import instant, namespace_digest
from .runner import sync


OAUTH_CLIENT_INPUT_LIMIT = 64 * 1024


def checkout_root():
    source = Path(__file__).resolve().parents[1]
    root = source.parent
    if source.name == 'src' and (root / 'pyproject.toml').is_file():
        return root
    return None


def read_example():
    root = checkout_root()
    example = root / 'config.example.toml' if root is not None else None
    if root is None:
        try:
            installed_files = distribution('calendar-slot-sync').files or ()
        except PackageNotFoundError:
            installed_files = ()
        for entry in installed_files:
            if entry.parts[-3:] == ('share', 'calendar-slot-sync', 'config.example.toml'):
                example = entry.locate()
                break
    require(example is not None and example.is_file(), 'Configuration example is missing from this installation')
    return example.read_text(encoding='utf-8')


def installed_home():
    default = Path.home() / '.calendar-slot-sync'
    executable = Path(sys.argv[0]).resolve()
    if executable.parent.name == 'bin':
        root = executable.parent.parent
        marker = root / '.calendar-slot-sync-install'
        if root == default or (marker.is_file() and not marker.is_symlink()):
            return root
    return default


def paths(args):
    configured_home = os.environ.get('CALENDAR_SLOT_SYNC_HOME')
    home = Path(configured_home) if configured_home else installed_home()
    root = None if configured_home else checkout_root()
    default_config = (root if root is not None else home) / 'config.toml'
    config = Path(args.config or os.environ.get('CALENDAR_SLOT_SYNC_CONFIG') or default_config)
    state = Path(args.state or os.environ.get('CALENDAR_SLOT_SYNC_STATE') or home / 'state.sqlite3')
    logs = Path(os.environ.get('CALENDAR_SLOT_SYNC_LOGS', home / 'logs'))
    return home, config, state, logs


class HelpParser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, add_help=False, **kwargs)
        self.add_argument("--help", action="help", help="show this help message and exit")


def parser():
    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument('-v', '--verbose', action='store_true', default=argparse.SUPPRESS,
                        help='show diagnostic context on stderr')
    shared.add_argument('--config', default=argparse.SUPPRESS)
    shared.add_argument('--state', default=argparse.SUPPRESS)
    shared.add_argument('--json', action='store_true', default=argparse.SUPPRESS)
    p = HelpParser(prog='calendar-slot-sync', parents=[shared],
                   description=f'Calendar Slot Sync {__version__} | Synchronize busy time across calendars. Sources stay read-only.')
    p.add_argument('-V', '--version', action='version', version='Calendar Slot Sync ' + __version__,
                   help='print the installed version and exit')
    sub = p.add_subparsers(dest='command')
    for name in ('home', 'version', 'status', 'doctor', 'demo'):
        sub.add_parser(name, parents=[shared])
    update = sub.add_parser('update', parents=[shared], help='install the latest stable GitHub release')
    update.add_argument('--check', action='store_true', help='compare versions without installing')
    setup = sub.add_parser('setup', aliases=['init', 'setup-config'], parents=[shared])
    setup.add_argument('--no-edit', action='store_true')
    config = sub.add_parser('config', parents=[shared])
    config.add_argument('--edit', action='store_true')
    for name in ('sync', 'preview', 'run'):
        s = sub.add_parser(name, parents=[shared])
        group = s.add_mutually_exclusive_group()
        group.add_argument('--apply', action='store_true')
        group.add_argument('--dry-run', action='store_true')
        s.add_argument('--details', action='store_true')
        s.add_argument('--scheduled', action='store_true', help='Publish applied pass health for the system scheduler')
    auth = sub.add_parser('auth', parents=[shared]).add_subparsers(dest='action', required=True)
    auth_status = auth.add_parser('status', parents=[shared])
    login = auth.add_parser('login', parents=[shared])
    for action in (auth_status, login):
        action.add_argument('--client-stdin', action='store_true',
                            help='Read the Desktop OAuth client JSON from a private stdin pipe')
    login.add_argument('--account', required=True)
    login.add_argument('--no-browser', action='store_true')
    cal = sub.add_parser('calendar', parents=[shared]).add_subparsers(dest='action', required=True).add_parser('ensure', parents=[shared])
    cal.add_argument('--account', required=True)
    avail = sub.add_parser('availability', parents=[shared])
    for flag in ('account', 'start', 'end'):
        avail.add_argument('--' + flag, required=True)
    daemon = sub.add_parser('daemon', parents=[shared])
    daemon.add_argument('action', choices=['start', 'stop', 'restart', 'status'])
    return p


def edit(path):
    command = os.environ.get('VISUAL') or os.environ.get('EDITOR') or 'vi'
    require(subprocess.run([command, str(path)]).returncode == 0, 'Editor exited unsuccessfully')


def dispatch(args):
    from . import usage
    _, config_path, state_path, logs = paths(args)
    if getattr(args, "verbose", False):
        print(f"Calendar Slot Sync config: {config_path}", file=sys.stderr)
        print(f"Calendar Slot Sync state: {state_path}", file=sys.stderr)
    operation_id = usage.uuid.uuid4().hex
    started = time.monotonic()
    usage.event(logs, 'command', 'started', {'mode': args.command or 'help'}, operation_id)
    try:
        result = _dispatch(args)
    except Exception:
        usage.event(logs, 'command', 'error', {'mode': args.command or 'help', 'error_code': 'command_failed'}, operation_id, round((time.monotonic() - started) * 1000))
        raise
    usage.event(logs, 'command', 'success', {'mode': args.command or 'help'}, operation_id, round((time.monotonic() - started) * 1000))
    return result


def _dispatch(args):
    home, path, state, logs = paths(args)
    command = args.command
    if command in ('home', 'version'):
        return {'home': str(home)} if command == 'home' else {'name': 'Calendar Slot Sync', 'version': __version__}
    if command == 'update':
        from .update import update
        return update(home, check=args.check)
    if command in ('setup', 'init', 'setup-config'):
        created = False
        if not path.exists():
            contents = read_example()
            path.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, suffix='.lock.tmp') as f:
                f.write(contents)
                f.flush()
                os.fsync(f.fileno())
                try:
                    # Publish the complete file without replacing an existing config.
                    os.link(f.name, path)
                except FileExistsError:
                    pass
                else:
                    created = True
        require(path.is_file(), 'Config path does not name a regular file')
        if not args.no_edit and not getattr(args, 'json', False) and sys.stdin.isatty():
            edit(path)
        return {'config': str(path), 'created': created, 'existing_config_preserved': not created}
    if command == 'config':
        if args.edit:
            require(path.is_file(), 'Config missing; run setup')
            edit(path)
        return {'config': str(path)}
    if command == 'status':
        health_dir = os.environ.get('CALENDAR_SLOT_SYNC_HEALTH_DIR')
        try:
            health = json.loads((Path(health_dir) / 'health.json').read_text()) if health_dir else None
        except (OSError, ValueError):
            health = None
        result = {'name': 'Calendar Slot Sync', 'version': __version__, 'config': str(path), 'state': str(state), 'health': health}
        if health and health.get('last_success_at'):
            try:
                time_zone = Config.load(path, validate=False).time_zone
            except SyncError:
                time_zone = timezone.utc
            local = instant(health['last_success_at']).astimezone(time_zone)
            result['last_success_local'] = local.strftime('%Y-%m-%d %H:%M:%S %Z (UTC%z)')
        return result
    if command == 'daemon':
        require(sys.platform.startswith('linux'), 'Use the installed Linux systemd timer; no Mac background writer is installed')
        action = args.action
        argv = ['systemctl', '--user'] if os.environ.get('CALENDAR_SLOT_SYNC_USER_SERVICE') else ['systemctl']
        if action == 'status':
            out = subprocess.run(argv + ['show', 'calendar-slot-sync.timer', '-p', 'ActiveState', '-p', 'UnitFileState'], capture_output=True, text=True)
        else:
            op = {'start': ['enable', '--now'], 'stop': ['disable', '--now'], 'restart': ['restart']}[action]
            out = subprocess.run(argv + op + ['calendar-slot-sync.timer'], capture_output=True, text=True)
            if action == 'stop' and out.returncode == 0:
                out = subprocess.run(argv + ['stop', 'calendar-slot-sync.service'], capture_output=True, text=True)
        require(out.returncode == 0, 'Systemd operation failed; run with the intended service administration permissions')
        return {'action': action, 'service': 'calendar-slot-sync.timer', 'state': out.stdout.strip()}
    if command == 'demo':
        from .demo import run
        return run()
    if command in ('sync', 'preview', 'run'):
        apply = command != 'preview' and not args.dry_run and (args.apply or command == 'run')
        require(not args.scheduled or apply, '--scheduled requires an applied synchronization')
        kwargs = dict(apply=apply, scheduled=args.scheduled or command == 'run',
                      health_dir=os.environ.get('CALENDAR_SLOT_SYNC_HEALTH_DIR'), details=args.details)
        if command != 'run':
            return sync(path, state, logs, **kwargs)
        stop = threading.Event()
        for sig in (signal.SIGINT, signal.SIGTERM):
            signal.signal(sig, lambda *_: stop.set())
        while not stop.is_set():
            try:
                print(json.dumps(sync(path, state, logs, **kwargs)), flush=True)
            except SyncError as error:
                print('calendar-slot-sync: ' + str(error), file=sys.stderr, flush=True)
            interval = Config.load(path).poll_seconds
            stop.wait(interval - time.time() % interval)
        return {'stopped': True}
    cfg = Config.load(path, validate=not (command == 'auth'))
    if command == 'auth':
        client_override = None
        if args.client_stdin:
            require(not sys.stdin.isatty(), 'Supply the OAuth client over a private pipe')
            data = sys.stdin.buffer.read(OAUTH_CLIENT_INPUT_LIMIT + 1)
            require(len(data) <= OAUTH_CLIENT_INPUT_LIMIT, 'OAuth client JSON is too large')
            client_override = oauth.client(cfg, data)
        if args.action == 'status':
            result = oauth.status(cfg, client_override=client_override)
            if client_override is not None:
                result['oauth_client_source'] = 'stdin'
            return result
        return oauth.login(cfg, cfg.account(args.account), http, args.no_browser,
                           client_override=client_override)
    if command == 'calendar':
        require(cfg.mirror_name, 'Set mirror_calendar_name first')
        a = cfg.account(args.account)
        require(a in cfg.targets(), 'Calendar ensure is allowed only for a route destination')
        api = Google(cfg)
        calendar, created = api.named_calendar(a['name'], cfg.mirror_name, True)
        return {'account': a['name'], 'calendar_id': calendar, 'created': created, 'events_created': 0}
    api = Google(cfg).resolve()
    if command == 'doctor':
        checks, ready = [], True
        for a in cfg.sources():
            role = api.source(a['source'], cfg.window())['accessRole']
            readable = role in ('reader', 'writer', 'writerWithoutPrivateAccess', 'owner')
            checks.append({'account': a['name'], 'source_role': role, 'source_readable': readable})
            ready &= readable
        for a in cfg.targets():
            role = api.clones(a['target'], namespace_digest(cfg))['accessRole']
            writable = role in ('writer', 'writerWithoutPrivateAccess', 'owner')
            checks.append({'account': a['name'], 'target_role': role, 'target_writable': writable})
            ready &= writable
        require(ready, 'Insufficient calendar permissions')
        return {'ready': ready, 'checks': checks, 'google_writes_tested': False, 'account_availability_validated': False}
    if command == 'availability':
        a = cfg.account(args.account)
        start, end = instant(args.start), instant(args.end)
        require(end > start, 'end must be later than start')
        return {'account': a['name'], 'primary_busy': api.availability(a['owner_email'], start, end),
                'source_busy': api.availability(a['source'], start, end) if a['source'] else None,
                'clone_busy': api.availability(a['target'], start, end) if a['target'] else None,
                'account_aggregation_proven': False}
    raise SyncError('Unsupported command')


def main():
    p = parser()
    args = p.parse_args()
    for field in ('config', 'state'):
        if not hasattr(args, field):
            setattr(args, field, None)
    if args.command is None:
        p.print_help()
        return
    try:
        value = dispatch(args)
        print(json.dumps(value, ensure_ascii=False, indent=None if getattr(args, 'json', False) else 2))
    except KeyboardInterrupt:
        raise SystemExit(130) from None
    except (SyncError, OSError, ValueError, KeyError, TypeError, sqlite3.Error) as error:
        message = str(error) if isinstance(error, SyncError) else 'Operation failed; inspect configuration and private service diagnostics (values omitted)'
        print('calendar-slot-sync: ' + message, file=sys.stderr)
        raise SystemExit(1) from None
