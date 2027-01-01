"""Exercise both CLI output modes on a disposable v5 game."""
import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


GEN = Path(__file__).resolve().parents[1] / 'game-dev/scripts/gameflow.py'


class CompactTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / 'Temporary game'
        self.root.mkdir()
        self.run_cli('--root', str(self.root), 'init', '--title', 'Tiny Game', tool=GEN)
        self.plan = self.root / 'docs/generated/plan.json'
        self.labels = {'ru': 'Очки', 'en': 'Score, "current"'}
        self.choice = dict(id='Count', topic='Scoring', outcome='Count points',
                           scope='Current round', impact='Feedback', status='proposed')

    def run_cli(self, *args, tool='tools/gameflow.py', error=None):
        p = subprocess.run([sys.executable, '-B', str(tool), *args], cwd=self.root,
                           capture_output=True, encoding='utf-8', timeout=30)
        self.assertNotIn('Traceback', p.stderr)
        if error is None:
            self.assertEqual(p.returncode, 0, (args, p.stderr, p.stdout))
        else:
            self.assertNotEqual(p.returncode, 0, args)
            self.assertIn(error, p.stderr)
            self.assertNotIn('OK Tiny Game', p.stdout)
        return p

    def save(self, section, data):
        path = self.root / 'docs' / section / (data['id'] + '.json')
        path.write_text(json.dumps(data), encoding='utf-8')
        return path

    def tree(self):
        return {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob('*') if p.is_file()}

    def prepare(self):
        self.save('decisions', self.choice)
        self.run_cli('present', 'Scoring', 'Start', '--scope', 'ordinary')
        self.run_cli('resolve', 'Start', '--approve', 'Count', '--authority', 'Test fixture')
        card = dict(id='Score', kind='system', name=self.labels, description=self.labels, decision='Count')
        self.save('architecture', card)
        field = dict(name=self.labels, description=self.labels, mode='config', status='open',
                     type='integer', domain='positive', unit=None, value=None)
        self.save('architecture', dict(card, id='Bonus', fields={'Amount': field}))
        self.run_cli('record', '--rev', '0', '--stage', 'design', '--role', 'architect',
                     '--batch', 'Start', '--summary', 'Scoring fixture', '--next', 'Review the scoring tests')
        self.save('planning/milestones', dict(id='Demo', goal='Feedback', features=['Points'],
                                               approval='Fixture'))
        return dict(id='Display', feature='Points', milestone='Demo', system='Score',
                    outcome='Show score', excludes='Restart', uses=['Score'], writes=[],
                    accept=['Visible'], tests=['End round'], after=[], state='planned',
                    route='standard', reviewed=None, decisionRefs=['Count'])

    def test_brief_delta_includes_snapshot_changes_and_removals(self):
        task = self.prepare()
        path = self.save('planning/tasks', task)
        output = self.run_cli('build', '--brief').stdout
        self.assertIn('+Display NEEDS_REVISION', output)
        self.save('planning/tasks', dict(task, outcome='Show final score'))
        old = self.plan.read_bytes()
        preview = self.run_cli('check', '--brief', error='Rebuild needed for plan.json')
        self.assertIn('Display NEEDS_REVISION (inputs)', preview.stdout)
        self.assertEqual(old, self.plan.read_bytes())
        self.assertIn('Display NEEDS_REVISION (inputs)', self.run_cli('build', '--brief').stdout)
        snapshot = json.loads(self.plan.read_bytes())['tasks']['Display']['snapshot']
        self.save('planning/tasks', dict(task, outcome='Show final score', reviewed=snapshot))
        out = self.run_cli('build', '--brief').stdout
        self.assertIn('Display NEEDS_REVISION->READY', out)
        self.assertNotIn(snapshot, out)
        self.assertIn('Display READY ' + snapshot, self.run_cli('check').stdout)
        path.unlink()
        self.assertIn('-Display READY', self.run_cli('build', '--brief').stdout)

    def test_all_blockers_survive_unchanged_build_and_check(self):
        task = self.prepare()
        self.save('decisions', dict(self.choice, id='Later', status='deferred'))
        for item in (task, dict(task, id='Waiting', decisionRefs=['Later']),
                     dict(task, id='Unknown', uses=['Bonus']), dict(task, id='Outside', feature='Other'),
                     dict(task, id='Child', after=['Display'])):
            self.save('planning/tasks', item)
        self.run_cli('build')
        snapshot = json.loads(self.plan.read_bytes())['tasks']['Child']['snapshot']
        self.save('planning/tasks', dict(task, id='Child', after=['Display'], reviewed=snapshot))
        self.run_cli('build')
        before = self.tree()
        for cmd in ('build', 'check', 'status'):
            output = self.run_cli(cmd, '--brief').stdout
            self.assertIn('Tasks 5 AWAITING_DECISION=1 BLOCKED=1 NEEDS_REVISION=1 OPEN_INPUT=1 UNAUTHORIZED=1', output)
            for pair in ('BLOCKED Child', 'AWAITING_DECISION Waiting', 'NEEDS_REVISION Display',
                         'OPEN_INPUT Unknown', 'UNAUTHORIZED Outside'):
                self.assertIn(pair, output)
            if cmd != 'status':
                self.assertIn('Task changes 0', output)
        self.assertEqual(before, self.tree())

    def test_unknown_or_unsafe_prior_plan(self):
        self.plan.unlink()
        for cmd in ('check', 'build'):
            result = self.run_cli(cmd, '--brief', error='Rebuild needed' if cmd == 'check' else None)
            self.assertIn('Task changes unknown', result.stdout)
            self.assertNotIn('Task changes 0', result.stdout)
        owned = json.loads(self.plan.read_bytes())
        self.plan.write_text(json.dumps(dict(owned, tasks={'malformed': {}})), encoding='utf-8')
        self.assertIn('Task changes unknown', self.run_cli('build', '--brief').stdout)
        for body, error in [('{}', 'Unmanaged file'), ('{"tasks":{},"tasks":{}}', 'Duplicate JSON key')]:
            self.plan.write_text(body, encoding='utf-8')
            self.run_cli('build', '--brief', error=error)
            self.assertEqual(self.plan.read_text(encoding='utf-8'), body)
        self.plan.unlink()
        outside = self.root.parent / 'foreign.json'
        outside.write_text('broken foreign input', encoding='utf-8')
        try:
            self.plan.symlink_to(outside)
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks unavailable")
        for cmd in ('build', 'check'):
            self.run_cli(cmd, '--brief', error='Unsafe path')
        self.assertEqual(outside.read_text(encoding='utf-8'), 'broken foreign input')

    def test_index_pagination_preserves_search_rank_and_csv_escaping(self):
        self.prepare()
        for i in range(12):
            self.save('development', dict(id='Example'+str(i), name=self.labels,
                                          description=self.labels, status='DRAFT'))
        before = self.tree()
        legacy = json.loads(self.run_cli('find', 'Score').stdout)
        self.assertEqual(len(legacy), 10)
        self.assertEqual(legacy[0], {'id': 'Score', 'name': self.labels, 'status': 'RULE'})
        first = self.run_cli('find', 'Score', '--index')
        self.assertIn('total=14 offset=0 shown=10 next=10', first.stderr)
        self.assertEqual(list(csv.DictReader(io.StringIO(first.stdout))),
                         [dict(item, name=item['name']['en']) for item in legacy])
        tail = self.run_cli('find', 'Score', '--index', '--offset', '10', '--limit', '4')
        self.assertIn('total=14 offset=10 shown=4 next=none', tail.stderr)
        whole = self.run_cli('find', 'Score', '--index', '--all')
        self.assertEqual(whole.stdout, first.stdout + tail.stdout.partition('\n')[2])
        self.assertIn('dev:Example0,DRAFT', whole.stdout)
        miss = self.run_cli('find', 'nothing', '--index')
        self.assertEqual(miss.stdout, 'id,status,name\n')
        self.assertIn('total=0 offset=0 shown=0 next=none', miss.stderr)
        self.run_cli('find', 'Score', '--index', '--offset', '-1', error='non-negative')
        self.run_cli('find', 'Score', '--index', '--all', '--limit', '1', error='not allowed')
        self.assertEqual(before, self.tree())

    def test_status_preserves_pending_choices_gaps_and_checkpoint(self):
        self.prepare()
        self.save('development', dict(id='Display', name=self.labels, description=self.labels, status='DRAFT'))
        self.save('decisions', dict(self.choice, id='More', status='settled'))
        self.save('decisions', dict(self.choice, id='Another'))
        (self.root / 'workflow/PENDING.md').write_text('Pending note', encoding='utf-8')
        batch = json.loads(self.run_cli('present', 'Scoring', 'Second', '--scope', 'large').stdout)
        before = self.tree()
        out = self.run_cli('status', '--brief').stdout
        self.assertEqual(self.tree(), before)
        checkpoint = self.root / 'PROJECT_STATE.md'
        self.assertEqual(out.count(checkpoint.read_text(encoding='utf-8')), 1)
        for text in ('Review the scoring tests', 'workflow/PENDING.md', 'dev:Display',
                     'Unresolved choices: Another, More', 'Unfinished batch Second '+batch['snapshot'],
                     'topic=Scoring scope=large items=Another,More review=pending',
                     'Independent summary review pending'):
            self.assertIn(text, out)
        self.run_cli('review-summary', 'Second', '--reviewer', 'Independent', '--snapshot', batch['snapshot'],
                     '--source', 'Fixture excerpt', '--note', 'Comparison finding', '--gap', 'Missing condition')
        out = self.run_cli('status', '--brief').stdout
        self.assertIn('Resolve summary gaps', out)
        self.assertIn('Missing condition', out)
        self.assertNotIn('Fixture excerpt', out)
        self.assertIn('Fixture excerpt', self.run_cli('status').stdout)
        checkpoint.write_text('Divergent handoff', encoding='utf-8')
        self.run_cli('status', '--brief', error='State differs')
        self.assertEqual(checkpoint.read_text(encoding='utf-8'), 'Divergent handoff')

    def test_scope_growth_and_long_draft_list(self):
        task = self.prepare()
        self.save('decisions', dict(self.choice, id='More'))
        self.run_cli('present', 'Scoring', 'Ordinary', '--scope', 'ordinary')
        self.save('planning/tasks', dict(task, size='large', decisionRefs=['Count', 'More']))
        for i in range(12):
            self.save('development', dict(id='Display'+str(i), name=self.labels,
                                         description=self.labels, status='DRAFT'))
        out = self.run_cli('status', '--brief').stdout
        self.assertIn('Blocked: Re-present as large', out)
        self.assertNotIn('review=not-required', out)
        self.assertIn('Development drafts: 12', out)
        self.assertIn('find DRAFT --index --all', out)
        self.assertIn('Unresolved choices: More', out)
        self.assertEqual(self.run_cli('find', 'DRAFT', '--index', '--all').stdout.count(',DRAFT,'), 12)

    def test_saved_answer_and_stale_review_remain_visible(self):
        self.save('decisions', self.choice)
        batch = json.loads(self.run_cli('present', 'Scoring', 'Finish', '--scope', 'stage-close').stdout)
        self.run_cli('review-summary', 'Finish', '--reviewer', 'Independent', '--snapshot', batch['snapshot'],
                     '--source', 'Discussion', '--note', 'Checked sources')
        self.run_cli('resolve', 'Finish', '--defer', 'Count', '--authority', 'Fixture')
        self.save('planning/milestones', dict(id='Later', goal='New scope', features=['More']))
        before = self.tree()
        out = self.run_cli('status', '--brief').stdout
        for text in ('review=stale', 'Saved response deferred=Count', 'Response awaits recording'):
            self.assertIn(text, out)
        self.assertEqual(before, self.tree())

    def test_implementation_error_is_identical_in_both_modes(self):
        (self.root / 'unexpected.cpp').write_bytes(b'// new')
        before = self.tree()
        for cmd in ('build', 'check', 'status'):
            detail = self.run_cli(cmd, error='Unreviewed implementation changes')
            brief = self.run_cli(cmd, '--brief', error='unexpected.cpp')
            self.assertEqual(detail.stderr, brief.stderr)
        self.assertEqual(before, self.tree())


if __name__ == '__main__':
    unittest.main()
