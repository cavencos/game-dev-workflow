"""Release checks using only temporary game data and the Python standard library."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / 'game-dev/scripts/gameflow.py'


class WorkflowTests(unittest.TestCase):
    def invoke(self, tool, *args, failure=None):
        p = subprocess.run([sys.executable, '-B', str(tool), *args], cwd=self.temp,
                           capture_output=True, encoding='utf-8', timeout=30,
                           env={**os.environ, 'GAME_DEV_PRIVATE_DIR': str(self.temp / 'private')})
        if failure is None:
            self.assertEqual(p.returncode, 0, p.stderr)
        else:
            self.assertNotEqual(p.returncode, 0)
            self.assertIn(failure, p.stderr)
        return p.stdout

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.temp = Path(tmp.name)
        self.game = self.temp / 'Новая игра'
        self.tool = self.game / 'tools/gameflow.py'
        self.invoke(GEN, '--root', str(self.game), 'init', '--title', 'Tiny Game')

    def test_create_and_resume(self):
        self.invoke(self.tool, 'check')
        self.assertEqual(len(list((self.game / '.codex/agents').glob('*.toml'))), 6)
        self.assertNotIn('@@DATA@@', (self.game / 'Start.html').read_text(encoding='utf-8'))
        self.invoke(GEN, '--root', str(self.game), 'init', '--title', 'Another', failure='Existing')
        args = ('record', '--rev', '0', '--stage', 'design', '--role', 'architect',
                '--no-decisions', '--summary', 'First discussion', '--next', 'Review the starting position')
        self.invoke(self.tool, *args)
        self.invoke(self.tool, *args, failure='Stale')
        self.assertIn('Review the starting position', self.invoke(self.tool, 'status'))

    def files(self):
        return {p.relative_to(self.game): p.read_bytes() for p in self.game.rglob('*') if p.is_file()}

    def test_both_entry_points_reach_the_same_update_procedure(self):
        ref = ROOT / 'game-dev/references/updates.md'
        guide = (self.game / 'workflow/UPDATES.md').read_bytes()
        self.assertEqual(guide.replace(b'\r\n', b'\n'), ref.read_bytes().replace(b'\r\n', b'\n'))
        config = json.loads((self.game / 'workflow/upstream.json').read_bytes())
        self.assertEqual(config['version'], (ROOT / 'VERSION').read_text().strip())
        self.assertEqual(config['updateTargets'], ['project', 'game-dev'])
        self.assertNotEqual(config['checkRequest'], config['updateRequest'])
        for path, target in [(self.game / 'AGENTS.md', 'workflow/UPDATES.md'),
                             (ROOT / 'game-dev/SKILL.md', 'references/updates.md')]:
            text = path.read_text(encoding='utf-8')
            self.assertIn(config['updateRequest'], text)
            self.assertIn(config['checkRequest'], text)
            self.assertIn(target, text)
        self.assertIn(b'--shared --skill', guide)

    def test_compare_without_writes(self):
        tool = ROOT / 'compare.py'
        result = self.invoke(tool, str(self.game))
        self.assertEqual(result.count('MATCH '), 17, result)
        (self.game / '.gitattributes').write_text('*.asset -text\n', encoding='utf-8')
        (self.game / 'AGENTS.md').write_text('Local rules', encoding='utf-8')
        (self.game / 'workflow/design.md').unlink()
        (self.game / 'tools/gameflow.py').write_text('raise RuntimeError()', encoding='utf-8')
        before = self.files()
        result = self.invoke(tool, str(self.game))
        self.assertRegex(result, r'DIFFERENT\s+AGENTS.md')
        self.assertRegex(result, r'DIFFERENT\s+\.gitattributes')
        self.assertRegex(result, r'MISSING\s+workflow/design.md')
        self.assertEqual(self.files(), before)

    def test_shared_adapter_check_is_read_only_and_detects_drift(self):
        tool=ROOT/'compare.py'
        path=self.game/'workflow/upstream.json'
        data=json.loads(path.read_text(encoding='utf-8'))
        self.invoke(tool,str(self.game),'--shared')
        old=self.game/'tools/inventory.py'
        custom=self.game/'tools/local_adapter_core.py'
        old.rename(custom)
        data['shared']['paths']['inventory.py']='tools/local_adapter_core.py'
        path.write_text(json.dumps(data))
        self.invoke(tool,str(self.game),'--shared')
        custom.write_text('raise RuntimeError("do not import target files")')
        before=self.files()
        p=subprocess.run([sys.executable,'-B',str(tool),str(self.game),'--shared'],capture_output=True,encoding='utf-8')
        self.assertEqual(p.returncode,1)
        self.assertIn('DIFFERENT inventory.py',p.stdout)
        self.assertEqual(before,self.files())

    def test_private_preferences(self):
        tool = self.game / 'tools/preferences.py'
        before = self.files()
        self.invoke(tool, 'propose', 'Explain', '--topic', 'Discussion', '--text', 'One example')
        self.assertEqual(json.loads(self.invoke(tool, 'list')), {})
        self.invoke(tool, 'accept', 'Explain')
        self.assertIn('Explain', json.loads(self.invoke(tool, 'list')))
        self.assertEqual(self.files(), before)
        self.invoke(tool, 'forget', 'Explain')
        self.assertEqual(json.loads(self.invoke(tool, 'list')), {})

    def test_partial_approval_and_independent_review(self):
        def save(folder, data):
            path = self.game / 'docs' / folder / (data['id'] + '.json')
            path.write_text(json.dumps(data), encoding='utf-8')

        def approve(item, revision):
            save('decisions', dict(item, status='proposed'))
            batch = item['id'] + 'Review'
            self.invoke(self.tool, 'present', 'Score', batch, '--scope', 'ordinary')
            self.invoke(self.tool, 'resolve', batch, '--approve', item['id'], '--authority', 'Test fixture')
            item.update(json.loads((self.game / 'docs/decisions' / (item['id'] + '.json')).read_text()))
            labels = {'ru': 'Очки', 'en': 'Score'}
            if revision:
                save('development', dict(id='Restart', name=labels, description=labels, status='APPROVED',
                                         decisions=[revision + 1], decision=item['id']))
            else:
                save('architecture', dict(id='Score', kind='system', name=labels, description=labels, decision=item['id']))
            self.invoke(self.tool, 'record', '--rev', str(revision), '--role', 'architect', '--stage', 'design',
                        '--summary', 'Fixture', '--next', 'Review', '--batch', batch)

        def plan():
            self.invoke(self.tool, 'build')
            path = self.game / 'docs/generated/plan.json'
            return json.loads(path.read_text(encoding='utf-8'))['tasks']

        show = dict(id='Show', topic='Score', outcome='Show score', scope='End', impact='Feedback')
        retry = dict(show, id='Retry', outcome='Prompt to retry', status='deferred')
        approve(show, 0)
        save('decisions', retry)
        labels = {'ru': 'Очки', 'en': 'Score'}
        save('architecture', dict(id='Score', kind='system', name=labels, description=labels, decision='Show'))
        save('planning/milestones', dict(id='Round', goal='Feedback', features=['Score'], approval='Fixture'))
        for key, result in [('Show', 'Show score'), ('Retry', 'Prompt to retry')]:
            save('planning/behavior', dict(id=key, feature='Score', mode='specified',
                                            situation='The round ends.', expected=result,
                                            decisionRefs=[key], questions=[]))
        task = dict(id='Display', feature='Score', behaviorRef='Show', system='Score', milestone='Round', outcome='Show score',
                    excludes='Restart', uses=['Score'], writes=[], accept=['Visible'], tests=['End round'],
                    after=[], state='planned', route='standard', reviewed=None, decisionRefs=['Show'])
        save('planning/tasks', task)
        save('planning/tasks', dict(task, id='Again', behaviorRef='Retry', outcome='Prompt to retry', decisionRefs=['Retry']))
        task['reviewed'] = plan()['Display']['snapshot']
        save('planning/tasks', task)
        rows = plan()
        self.assertEqual(rows['Display']['availability'], 'READY')
        self.assertEqual(rows['Again']['availability'], 'AWAITING_DECISION')
        approve(retry, 1)
        self.assertEqual(plan()['Display'], rows['Display'])
        save('decisions', dict(retry, scope='Every screen'))
        status = self.invoke(self.tool, 'task', 'Again', failure='No active brief')
        self.assertEqual(json.loads(status)['pending'], {'Retry': 'needs_confirmation'})
        self.invoke(self.tool, 'build', failure='Expected approved decision')

        self.invoke(self.tool, 'check', failure='Missing or changed approved decision')
        save('decisions', retry)
        report = self.game / 'review.md'
        report.write_text('build-1 ' + task['reviewed'], encoding='utf-8')
        review = dict(verdict='accepted', snapshot=task['reviewed'], revision='build-1',
                      implemented=['Score visible'], additionalDecisions=[], deviations=[], ownerQuestions=[], limits=[])
        task.update(state='review', author='dev', reviewer='qa', evidence=report.name)
        save('planning/tasks', task)
        review.update(noNewDecisions='Already approved scope',
                      submission=json.loads(self.invoke(self.tool, 'submission', 'Display')))
        task.update(state='done', review=review)
        for key in ('deviations', 'ownerQuestions'):
            save('planning/tasks', dict(task, review=dict(review, **{key: ['Unresolved']})))
            self.invoke(self.tool, 'build', failure='Resolve deviations')
        save('planning/tasks', dict(task, review=dict(review, additionalDecisions=['Unknown'])))
        self.invoke(self.tool, 'build', failure='unlinked decision')
        incomplete = dict(review)
        del incomplete['additionalDecisions']
        save('planning/tasks', dict(task, review=incomplete))
        self.invoke(self.tool, 'build', failure='review.additionalDecisions')
        task['state'] = 'review'
        save('planning/tasks', task)
        review['seal'] = json.loads(self.invoke(self.tool, 'changes', 'Display'))['seal']
        task['state'] = 'done'
        save('planning/tasks', task)
        self.assertEqual(plan()['Display']['availability'], 'DONE')
        self.invoke(self.tool, 'check')


if __name__ == '__main__':
    unittest.main()
