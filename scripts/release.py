"""Interactive kernel-compliant release preparation and explicit push."""
from datetime import date
from pathlib import Path
import re
import subprocess
import sys
import tomllib


def git(*args):
    return subprocess.check_output(['git', *args], text=True).strip()


def run(*args):
    subprocess.run(args, check=True)


if git('branch', '--show-current') != 'main' or git('status', '--porcelain'):
    raise SystemExit('Release requires a clean main branch')
current = tomllib.loads(Path('pyproject.toml').read_text())['project']['version']
if sys.argv[1:] == ['--push']:
    tag = 'refs/tags/v' + current
    if git('cat-file', '-t', tag) != 'tag':
        raise SystemExit('Release requires an annotated tag')
    if git('rev-parse', tag + '^{commit}') != git('rev-parse', 'HEAD'):
        raise SystemExit('Release tag must point to HEAD')
    run('git', 'push', '--atomic', '--no-follow-tags', 'origin',
        'refs/heads/main:refs/heads/main', f'{tag}:{tag}')
elif sys.argv[1:]:
    raise SystemExit('Use make release or make release-push')
else:
    run('git', 'fetch', 'origin', 'main', '--tags')
    run('git', 'merge-base', '--is-ancestor', 'origin/main', 'HEAD')
    version = input(f'Current version: {current}\nRelease version (MAJOR.MINOR.PATCH): ').strip()
    if not re.fullmatch(r'(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)', version):
        raise SystemExit('Invalid version')
    if tuple(map(int, version.split('.'))) <= tuple(map(int, current.split('.'))):
        raise SystemExit('Release version must increase')
    if subprocess.run(['git', 'rev-parse', '--verify', 'refs/tags/v' + version], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
        raise SystemExit('Tag already exists')
    run('make', 'check')
    p = Path('pyproject.toml')
    p.write_text(p.read_text().replace(f'version = "{current}"', f'version = "{version}"', 1))
    p = Path('src/calendar_slot_sync/__init__.py')
    p.write_text(p.read_text().replace(f'__version__ = "{current}"', f'__version__ = "{version}"'))
    p = Path('CHANGELOG.md')
    text = p.read_text()
    if text.count('## [Unreleased]') != 1:
        raise SystemExit('Expected one Unreleased section')
    release_date = date.today().isoformat()
    p.write_text(text.replace('## [Unreleased]', f'## [Unreleased]\n\n## [{version}] - {release_date}', 1))
    run('uv', 'lock')
    run('make', 'check')
    run('git', 'add', 'pyproject.toml', 'uv.lock', 'src/calendar_slot_sync/__init__.py', 'CHANGELOG.md')
    run('git', 'commit', '-m', 'build: release v' + version)
    run('git', 'tag', '-a', 'v' + version, '-m', 'Release ' + version)
    print('Prepared v' + version + '; run make release-push')
