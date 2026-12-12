import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from calendar_slot_sync import __version__, update
from calendar_slot_sync.cli import _dispatch, parser
from calendar_slot_sync.config import SyncError


class UpdateTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / 'custom install'
        self.root.mkdir()
        self.marker = self.root / '.calendar-slot-sync-install'
        self.marker.touch()
        self.release = dict(tag_name='v0.3.10', draft=False, prerelease=False, assets=[])
        self.assets = {}
        for suffix in ('-py3-none-any.whl', '-requirements.txt'):
            name = 'calendar_slot_sync-0.3.10' + suffix
            self.assets[name] = b'fixture'
            digest = hashlib.sha256(self.assets[name]).hexdigest()
            self.assets[name + '.sha256'] = f'{digest}  {name}\n'.encode()
        self.digests()
        self.fetch = self.enterContext(patch.object(update, 'download', side_effect=self.download))

    def digests(self):
        self.release['assets'] = [dict(name=name, digest='sha256:' + hashlib.sha256(data).hexdigest())
                                  for name, data in self.assets.items()]

    def download(self, url):
        if url == update.LATEST:
            return json.dumps(self.release).encode()
        self.assertTrue(url.startswith(f'https://github.com/{update.REPO}/releases/download/v0.3.10/'))
        return self.assets[url.rsplit('/', 1)[-1]]

    def test_version_flags_help_and_verbosity(self):
        env = dict(os.environ, CALENDAR_SLOT_SYNC_HOME=str(self.root))
        def cli(*args):
            return subprocess.run([sys.executable, '-m', 'calendar_slot_sync', *args],
                                  env=env, capture_output=True, text=True)
        for flag in ('-V', '--version'):
            result = cli(flag)
            self.assertEqual((result.returncode, result.stdout.strip(), result.stderr),
                             (0, 'Calendar Slot Sync ' + __version__, ''))
        help_text = cli('--help').stdout
        self.assertIn('-V, --version', help_text)
        self.assertIn('Calendar Slot Sync ' + __version__, help_text)
        self.assertIn('--check', cli('update', '--help').stdout)
        for args in ([], ['update']):
            self.assertEqual(cli(*args, '-h').returncode, 2)
        normal = cli('version', '--json')
        verbose = cli('-v', 'version', '--json')
        self.assertEqual(normal.returncode, 0)
        self.assertEqual(verbose.returncode, 0)
        self.assertEqual(json.loads(normal.stdout)['version'], __version__)
        self.assertEqual(verbose.stdout, normal.stdout)
        self.assertIn('Calendar Slot Sync config', verbose.stderr)

    def test_explicit_home_updates_only_target_and_verifies_version(self):
        with patch.dict(os.environ, CALENDAR_SLOT_SYNC_HOME=str(self.root)), \
                patch.object(update, 'installed_version', side_effect=['0.3.9', '0.3.10']) as version, \
                patch.object(subprocess, 'run') as install:
            args = parser().parse_args(['update'])
            args.config = args.state = None
            result = _dispatch(args)
        self.assertTrue(result['updated'])
        self.assertEqual(result['current'], '0.3.10')
        self.assertEqual([call.args[0] for call in version.call_args_list], [self.root, self.root])
        install.assert_called_once()
        cmd = install.call_args.args[0]
        self.assertEqual(cmd[cmd.index('--python') + 1], self.root / 'bin/python')
        self.assertIn('--require-hashes', cmd)
        self.assertFalse(Path(cmd[-1]).exists())

    def test_check_only_and_no_downgrades(self):
        for current, check, available in [('0.3.9', True, True), ('0.3.10', False, False),
                                          ('0.4.0', False, False)]:
            with patch.object(update, 'installed_version', return_value=current):
                result = update.update(self.root, check=check)
            self.assertEqual(result['update_available'], available)
            self.assertFalse(result['updated'])
        self.assertEqual(self.fetch.call_count, 3)

    def test_refuse_unmanaged_or_locked_target(self):
        with self.marker.open('rb') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            with self.assertRaisesRegex(SyncError, 'in progress'):
                update.update(self.root)
        self.marker.unlink()
        with self.assertRaisesRegex(SyncError, 'install.sh'):
            update.update(self.root)
        self.assertEqual(update.update(self.root, check=True)['current'], __version__)

    def test_invalid_or_prerelease_metadata(self):
        for fields in [dict(draft=True), dict(prerelease=True), dict(tag_name='v0.4.0-rc.1'),
                       dict(tag_name='v0.3.10/invalid')]:
            with patch.dict(self.release, fields), self.assertRaises(SyncError):
                update.update(self.root, check=True)

    def test_reject_corrupt_or_missing_assets_before_installing(self):
        with patch.object(update, 'installed_version', return_value='0.3.9'), \
                patch.object(subprocess, 'run') as install:
            for name in self.assets:
                with patch.dict(self.assets, {name: b'corrupt'}), self.assertRaisesRegex(SyncError, 'digest'):
                    update.update(self.root)
            checksum = next(n for n in self.assets if n.endswith('.whl.sha256'))
            self.assets[checksum] = b'wrong checksum'
            self.digests()
            with self.assertRaisesRegex(SyncError, 'checksum'):
                update.update(self.root)
            self.release['assets'] = []
            with self.assertRaisesRegex(SyncError, 'Missing'):
                update.update(self.root)
            install.assert_not_called()

    def test_install_failure_or_version_mismatch_is_reported(self):
        with patch.object(update, 'installed_version', return_value='0.3.9'), \
                patch.object(subprocess, 'run') as install:
            with self.assertRaisesRegex(SyncError, 'does not match'):
                update.update(self.root)
            install.side_effect = subprocess.CalledProcessError(1, 'uv')
            with self.assertRaisesRegex(SyncError, 'Installation failed'):
                update.update(self.root)
