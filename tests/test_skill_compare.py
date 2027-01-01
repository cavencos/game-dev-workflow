"""Offline release checks with inert, disposable package and project fixtures."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class SkillComparison(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve() / 'Private directory'
        release = self.base / 'Release'
        self.tool = release / 'compare.py'
        self.source = release / 'game-dev'
        self.skill = self.base / 'Installed package'
        self.game = self.base / 'Demo'
        scripts = self.source / 'scripts'
        scripts.mkdir(parents=True)
        shutil.copyfile(ROOT / 'compare.py', self.tool)
        shutil.copyfile(ROOT / 'game-dev/scripts/review_policy.py', scripts / 'review_policy.py')
        (release / 'VERSION').write_text('2.3.4\n', encoding='utf-8')
        (self.source / 'SKILL.md').write_bytes(b'Fixture only\n')
        (self.source / 'asset.bin').write_bytes(b'opaque\r\n')
        (scripts / 'inventory.py').write_bytes(b'raise RuntimeError("private content")\n')
        (scripts / 'preferences.py').write_bytes(b'# fixture\n')
        shutil.copytree(self.source, self.skill)
        shutil.copytree(scripts, self.game / 'tools')
        (self.game / 'workflow').mkdir()
        paths = {p.name: 'tools/' + p.name for p in scripts.iterdir()}
        hashes = {p.name: hashlib.sha256(p.read_bytes().replace(b'\r\n', b'\n')).hexdigest()
                  for p in scripts.iterdir()}
        self.meta = self.game / 'workflow/upstream.json'
        self.meta.write_text(json.dumps(dict(version='2.3.4', shared=dict(paths=paths, sha256=hashes))))

    def compare(self, *flags, code=0, skill=None):
        p = subprocess.run([sys.executable, '-B', str(self.tool), *map(str, flags),
                            '--skill', str(skill or self.skill)], capture_output=True,
                           encoding='utf-8', timeout=20, cwd=self.base)
        output = p.stdout + p.stderr
        self.assertNotIn('private content', output)
        self.assertNotIn('Private directory', output)
        self.assertNotIn('Traceback', output)
        self.assertEqual(p.returncode, code, output)
        return output

    def test_text_cache_and_binary(self):
        (self.skill / 'SKILL.md').write_bytes(b'Fixture only\r\n')
        (self.skill / '.DS_Store').write_bytes(b'ignored')
        cache = self.skill / 'scripts/__pycache__'
        cache.mkdir()
        (cache / 'fixture.pyc').write_bytes(b'ignored')
        self.assertRegex(self.compare(), r'MATCH\s+SKILL.md')
        (self.skill / 'asset.bin').write_bytes(b'opaque\n')
        self.assertRegex(self.compare(code=1), r'DIFFERENT\s+asset.bin')
        (cache / 'extra.py').touch()
        self.assertRegex(self.compare(code=1), r'EXTRA\s+scripts/__pycache__/extra.py')

    def test_independent_results_and_read_only(self):
        self.compare(self.game, '--shared')
        self.meta.write_text(self.meta.read_text().replace('2.3.4', '2.3.3'))
        out = self.compare(self.game, '--shared', code=1)
        self.assertIn('DIFFERENT workflow version', out)
        self.assertRegex(out, r'MATCH\s+SKILL.md')
        self.meta.write_text(self.meta.read_text().replace('2.3.3', '2.3.4'))
        (self.skill / 'scripts/inventory.py').unlink()
        (self.skill / 'scripts/preferences.py').write_bytes(b'private content')
        (self.skill / 'custom.conf').write_bytes(b'private content')

        def files():
            return {p.relative_to(self.base): p.read_bytes() for p in self.base.rglob('*') if p.is_file()}
        before = files()
        out = self.compare(self.game, '--shared', code=1)
        self.assertEqual(files(), before)
        self.assertIn('MATCH workflow version', out)
        self.assertRegex(out, r'MISSING\s+scripts/inventory.py')
        self.assertRegex(out, r'DIFFERENT\s+scripts/preferences.py')
        self.assertRegex(out, r'EXTRA\s+custom.conf')

    def test_managed_icon_requires_an_exact_independent_digest(self):
        for root in (self.source, self.skill):
            (root / 'assets').mkdir()
        (self.source / 'assets/icon.svg').write_bytes(b'<svg/>')
        hosted = b'<svg id="managed"/>'
        icon = self.skill / 'assets/icon.svg'
        icon.write_bytes(hosted)
        flag = ['--managed-icon-sha256', hashlib.sha256(hosted).hexdigest()]
        self.compare(code=1)
        self.compare('--managed-icon-sha256', 'anything', code=2)
        self.assertRegex(self.compare(self.game, '--shared', *flag), r'MANAGED\s+assets/icon.svg')
        icon.write_bytes(b'changed')
        self.compare(*flag, code=1)
        icon.write_bytes(hosted)
        (self.skill / 'scripts/preferences.py').write_bytes(b'changed')
        self.compare(*flag, code=1)
        icon.unlink()
        self.assertRegex(self.compare(*flag, code=1), r'MISSING\s+assets/icon.svg')

    def test_wrong_roots_fail_closed(self):
        self.compare(skill=self.source, code=1)
        self.compare(skill=self.base / 'absent', code=1)
        self.compare(self.base / 'absent', '--shared', code=1)
        self.compare('--shared', code=2)
        (self.skill / 'SKILL.md').unlink()
        self.assertIn('MISSING', self.compare(code=1))

    def test_symlinks_are_never_followed(self):
        alias = self.base / 'Alias'
        try:
            alias.symlink_to(self.skill, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest('Creating symlinks is unavailable')
        self.compare(skill=alias, code=1)
        for name in ('asset.bin', 'SKILL.md'):
            path = self.skill / name
            path.unlink()
            path.symlink_to(self.source / name)
            self.assertIn('INSPECT', self.compare(code=1))
            path.unlink()
            shutil.copyfile(self.source / name, path)
        (self.skill / 'Thumbs.db').symlink_to(self.source / 'asset.bin')
        self.compare(code=1)
