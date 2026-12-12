from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import urlopen
from calendar_slot_sync.cli import _dispatch, parser, paths
from calendar_slot_sync.config import Config, SyncError
from calendar_slot_sync import oauth
import test_sync


class CliTests(unittest.TestCase):
    def test_installed_home_selection(self):
        args = parser().parse_args(['home'])
        args.config = args.state = None
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, {'HOME': d}, clear=True):
            root = Path(d).resolve() / 'custom install'
            binary = root / 'bin' / 'calendar-slot-sync'
            binary.parent.mkdir(parents=True)
            binary.touch()
            link = Path(d) / 'command'
            link.symlink_to(binary)
            with patch.object(sys, 'argv', [str(link)]), patch('calendar_slot_sync.cli.checkout_root', return_value=None):
                os.environ['CALENDAR_SLOT_SYNC_HOME'] = ''
                self.assertEqual(paths(args)[0], Path(d) / '.calendar-slot-sync')
                marker = root / '.calendar-slot-sync-install'
                marker.touch()
                self.assertEqual(paths(args), (root, root / 'config.toml', root / 'state.sqlite3', root / 'logs'))
                override = Path(d) / 'override'
                os.environ['CALENDAR_SLOT_SYNC_HOME'] = str(override)
                self.assertEqual(paths(args)[0:2], (override, override / 'config.toml'))

    def test_global_options_before_and_after_subcommand(self):
        p = parser()
        for argv in [['--config', '/tmp/a', '--json', 'sync'], ['sync', '--config', '/tmp/a', '--json']]:
            a = p.parse_args(argv)
            self.assertEqual(a.config, '/tmp/a')
            self.assertTrue(a.json)
            self.assertFalse(a.apply)

    def test_auth_status_checks_piped_client_and_keeps_it_off_disk(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            path = root / 'config.toml'
            path.write_text('''
auth = "oauth"
[oauth]
client = "absent-client.json"
tokens_dir = "tokens"
[[accounts]]
name = "source"
owner_email = "source@example.invalid"
[[accounts]]
name = "destination"
owner_email = "destination@example.invalid"
auth = "service_account"
[[routes]]
from = "source"
to = "destination"
''')
            cfg = Config.load(path, validate=False)
            account = cfg.account('source')
            token = oauth.token_path(cfg, account)
            token.parent.mkdir()
            client_id = 'synthetic.apps.googleusercontent.com'
            token.write_text(json.dumps({'client_id': client_id, 'email': account['owner_email'],
                                         'refresh_token': 'fixture-refresh', 'scopes': oauth.scopes(cfg, account)}))
            payload = json.dumps({'installed': {'client_id': client_id, 'client_secret': 'fixture-client-secret'}})
            command = [sys.executable, '-m', 'calendar_slot_sync', 'auth', 'status', '--client-stdin', '--json', '--config', str(path)]
            env = dict(os.environ, CALENDAR_SLOT_SYNC_HOME=d, CALENDAR_SLOT_SYNC_LOGS=str(root / 'logs'))
            result = subprocess.run(command, input=payload, text=True, capture_output=True, env=env, check=True)
            status = json.loads(result.stdout)
            self.assertEqual(status['oauth_client_source'], 'stdin')
            self.assertTrue(status['accounts'][0]['credentials_present'])
            self.assertFalse(status['accounts'][0]['remote_validity_checked'])
            self.assertNotIn('fixture-client-secret', result.stdout + result.stderr)
            self.assertFalse((root / 'absent-client.json').exists())
            invalid = subprocess.run(command, input='{"web":"fixture-client-secret"}', text=True,
                                     capture_output=True, env=env)
            self.assertNotEqual(invalid.returncode, 0)
            self.assertIn('Invalid or missing Desktop OAuth client JSON', invalid.stderr)
            self.assertNotIn('fixture-client-secret', invalid.stdout + invalid.stderr)

    def test_installed_style_setup_preserves_configuration(self):
        with tempfile.TemporaryDirectory() as d:
            env = dict(os.environ, CALENDAR_SLOT_SYNC_HOME=d)
            command = [sys.executable, '-m', 'calendar_slot_sync', 'setup', '--no-edit', '--json']
            first = json.loads(subprocess.check_output(command, env=env, text=True))
            path = Path(first['config'])
            original = path.read_bytes()
            second = json.loads(subprocess.check_output(command, env=env, text=True))
            self.assertFalse(second['created'])
            self.assertEqual(path.read_bytes(), original)
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    def test_setup_rejects_directory_config_path(self):
        with tempfile.TemporaryDirectory() as d:
            args = parser().parse_args(['setup', '--no-edit', '--config', d, '--state', 'state.sqlite3'])
            with self.assertRaisesRegex(SyncError, 'Config path does not name a regular file'):
                _dispatch(args)

    def test_setup_write_failure_does_not_publish_a_config(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'config.toml'
            args = parser().parse_args(['setup', '--no-edit', '--config', str(path), '--state', 'state.sqlite3'])
            with patch('calendar_slot_sync.cli.os.fsync', side_effect=OSError('simulated write failure')):
                with self.assertRaises(OSError):
                    _dispatch(args)
            self.assertEqual(list(Path(d).iterdir()), [])
            self.assertTrue(_dispatch(args)['created'])

    def test_checkout_config_is_relative_to_source_root(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as d:
            env = dict(os.environ, PYTHONPATH=str(root / 'src'), CALENDAR_SLOT_SYNC_LOGS=d)
            for variable in ('CALENDAR_SLOT_SYNC_HOME', 'CALENDAR_SLOT_SYNC_CONFIG'):
                env.pop(variable, None)
            command = [sys.executable, '-m', 'calendar_slot_sync', 'config', '--json']
            default = json.loads(subprocess.check_output(command, cwd=d, env=env, text=True))
            self.assertEqual(default['config'], str(root / 'config.toml'))
            env['CALENDAR_SLOT_SYNC_CONFIG'] = str(Path(d) / 'custom.toml')
            explicit = json.loads(subprocess.check_output(command, cwd=d, env=env, text=True))
            self.assertEqual(explicit['config'], env['CALENDAR_SLOT_SYNC_CONFIG'])

    def test_status_uses_configured_time_zone_and_keeps_stored_timestamp(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            path = root / 'config.toml'
            path.write_text('time_zone = "Asia/Tokyo"\n')
            health = {'last_success_at': '2026-01-01T00:00:00+00:00'}
            (root / 'health.json').write_text(json.dumps(health))
            args = parser().parse_args(['status', '--config', str(path), '--state', str(root / 'state.sqlite3')])
            with patch.dict(os.environ, CALENDAR_SLOT_SYNC_HOME=d, CALENDAR_SLOT_SYNC_HEALTH_DIR=d):
                result = _dispatch(args)
            self.assertEqual(result['health'], health)
            self.assertEqual(result['last_success_local'], '2026-01-01 09:00:00 JST (UTC+0900)')


class LoginTests(unittest.TestCase):
    def setUp(self):
        test_sync.OAuthTests.setUp(self)

    # Execute the real local HTTP callback below.
    def test_pkce_login_ignores_forged_callback_and_verifies_owner(self):
        result, errors, threads = {}, [], []
        def visit(url):
            query = parse_qs(urlsplit(url).query)
            result['challenge'] = query['code_challenge'][0]
            redirect = query['redirect_uri'][0]
            def browser():
                try:
                    try:
                        urlopen(redirect + '?' + urlencode({'state': 'forged', 'code': 'bad'}), timeout=5)
                    except HTTPError as e:
                        self.assertEqual(e.code, 400)
                    with urlopen(redirect + '?' + urlencode({'state': query['state'][0], 'code': 'accepted-code'}), timeout=5) as response:
                        self.assertEqual(response.status, 200)
                except Exception as e:
                    errors.append(e)
            t = threading.Thread(target=browser)
            threads.append(t); t.start()
        def transport(method, url, **kwargs):
            if url == oauth.TOKEN_URL:
                import base64, hashlib
                form = kwargs['form']
                self.assertEqual(form['code'], 'accepted-code')
                self.assertEqual(base64.urlsafe_b64encode(hashlib.sha256(form['code_verifier'].encode()).digest()).decode().rstrip('='), result['challenge'])
                return 200, {'access_token': 'access', 'refresh_token': 'new-offline', 'scope': ' '.join(oauth.scopes(self.cfg, self.a))}
            return 200, {'email': self.a['owner_email'], 'email_verified': True}
        output = StringIO()
        with patch('calendar_slot_sync.oauth.open_browser', side_effect=visit), redirect_stdout(output):
            oauth.login(self.cfg, self.a, transport)
        self.assertIn(f'\nGoogle account · {self.a["name"].upper()}\n', output.getvalue())
        for t in threads:
            t.join(5)
            self.assertFalse(t.is_alive())
        self.assertFalse(errors)
        self.assertEqual(json.loads(self.path.read_text())['refresh_token'], 'new-offline')

    def test_auth_alias_path_traversal_rejected_before_lock_creation(self):
        with self.assertRaises(SyncError):
            oauth.token_path(self.cfg, dict(self.a, name='../outside'))


if __name__ == '__main__':
    unittest.main()
