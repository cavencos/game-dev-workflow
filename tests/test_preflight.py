"""Read-only compatibility checks on disposable project roots."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(__file__).resolve().parents[1] / 'compare.py'


class Compatibility(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.game = Path(tmp.name) / 'Existing game'
        self.journal = self.game / 'workflow/progress.json'
        self.journal.parent.mkdir(parents=True)

    def inspect(self):
        def contents():
            return {p.relative_to(self.game): p.read_bytes() for p in self.game.rglob('*') if p.is_file()}
        before = contents()
        result = subprocess.run([sys.executable, '-B', str(TOOL), str(self.game)], cwd=self.game.parent,
                                capture_output=True, encoding='utf-8', check=True, timeout=30)
        self.assertEqual(contents(), before)
        self.assertNotIn('private content', result.stdout + result.stderr)
        self.assertIn('AGENTS.md', result.stdout)
        return result.stdout

    def test_existing_v4_with_custom_tool(self):
        self.journal.write_text('{"format":"game-dev/v4","history":[{},{"summary":"private content"}]}')
        (self.game / 'tools').mkdir()
        (self.game / 'tools/workflow.py').write_text('raise RuntimeError("private content")')
        out = self.inspect()
        self.assertIn('CUSTOM', out)
        self.assertIn('LEGACY', out)

    def test_v5_and_unlinked_history(self):
        self.journal.write_text('{"format":"game-dev/v5","history":[{},{"noDecisions":true}]}')
        result = self.inspect()
        self.assertIn('SCHEMA', result)
        self.assertIn('INSPECT', result)
        self.journal.write_text('{"format":"game-dev/v5","history":[{}],"implementationBase":"digest"}')
        (self.journal.parent / 'implementation.json').write_text('{}')
        self.assertIn('BASELINE', self.inspect())
        self.journal.write_text('{"format":"game-dev/v5","history":[{},{"batch":"missing"}]}')
        self.assertIn('INSPECT', self.inspect())

    def test_unknown_ambiguous_or_malformed(self):
        self.assertIn('UNKNOWN', self.inspect())
        for body in ('{"format":"private content"}', '{"format":"a","format":"game-dev/v5"}', '{'):
            self.journal.write_text(body)
            self.assertIn('UNKNOWN', self.inspect())

    def test_linked_journal(self):
        external = self.game.parent / 'other.json'
        external.write_text('{"format":"game-dev/v4"}')
        try:
            self.journal.symlink_to(external)
        except (OSError, NotImplementedError):
            self.skipTest('Creating symlinks is unavailable')
        self.assertIn('SKIP_LINK', self.inspect())
