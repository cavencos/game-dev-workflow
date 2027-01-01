"""Verify implementation and report integrity in disposable generated games."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


GEN = Path(__file__).resolve().parents[1] / 'game-dev/scripts/gameflow.py'
SOURCE = 'src/input.cpp'


class Integrity(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / 'Review fixture'
        subprocess.run([sys.executable, '-B', str(GEN), '--root', str(self.root),
                        'init', '--title', 'Fixture'], capture_output=True, check=True, timeout=30)
        self.save('decisions', dict(id='Radius', topic='Input', status='proposed',
                                    outcome='Use a 42 pixel radius', scope='Pointer', impact='Selection'))
        self.cmd('present', 'Input', 'Batch', '--scope', 'ordinary')
        self.cmd('resolve', 'Batch', '--approve', 'Radius', '--authority', 'Synthetic fixture')
        labels = dict(ru='Выбор', en='Selection')
        self.save('architecture', dict(id='Input', kind='system', name=labels,
                                        description=labels, decision='Radius'))
        self.cmd('record', '--rev', '0', '--role', 'architect', '--stage', 'design',
                 '--summary', 'Fixture only', '--next', 'Verify selection', '--batch', 'Batch')
        self.save('planning/milestones', dict(id='Demo', goal='Selection', features=['Pick'],
                                               approval='Synthetic fixture'))
        self.behavior = dict(id='Select', feature='Pick', mode='specified', decisionRefs=['Radius'],
                             situation='Press 42 pixels from a target.', expected='The target is selected.',
                             questions=[])
        self.save('planning/behavior', self.behavior)
        (self.root / SOURCE).parent.mkdir(exist_ok=True)

    def save(self, section, data):
        path = self.root / 'docs' / section / (data['id'] + '.json')
        path.write_text(json.dumps(data), encoding='utf-8')
        return path

    def cmd(self, *args, fail=False):
        result = subprocess.run([sys.executable, '-B', 'tools/gameflow.py', *args], cwd=self.root,
                                capture_output=True, encoding='utf-8', timeout=30)
        self.assertNotIn('Traceback', result.stderr)
        self.assertEqual(result.returncode == 0, not fail, (args, result.stdout, result.stderr))
        return result.stdout

    def submit(self, key='Display'):
        first = key == 'Display'
        task = dict(id=key, milestone='Demo', feature='Pick', behaviorRef='Select', system='Input',
                    outcome='Set radius' if first else 'Rename constant', excludes='Other input',
                    uses=['Input'], decisionRefs=['Radius'], writes=[SOURCE], accept=['Radius 42'],
                    tests=['Check radius'], after=[] if first else ['Display'],
                    state='planned', route='standard', reviewed=None)
        self.save('planning/tasks', task)
        self.cmd('build')
        plan = json.loads((self.root / 'docs/generated/plan.json').read_text(encoding='utf-8'))
        snapshot = plan['tasks'][key]['snapshot']
        task.update(reviewed=snapshot, author='Developer', state='working')
        self.save('planning/tasks', task)
        code = b'const int radius = 42;\n' if first else b'const int hitRadius = 42;\n'
        (self.root / SOURCE).write_bytes(code)
        self.cmd('build')
        self.cmd('check', fail=True)
        revision = 'build-1' if first else 'build-2'
        report = key + '.md'
        (self.root / report).write_bytes(f'{revision} {snapshot}\nAccepted.\n'.encode())
        observation = dict(files=[SOURCE], check='Check radius', effect=task['outcome'])
        if first:
            observation['decisionRefs'] = ['Radius']
        else:
            observation['internalReason'] = 'Preserve the approved value.'
        comparison = dict(base='build-0' if first else 'build-1', files=[SOURCE], observations=[observation])
        review = dict(verdict='accepted', snapshot=snapshot, revision=revision, comparison=comparison,
                      implemented=[task['outcome']], additionalDecisions=[], deviations=[], ownerQuestions=[],
                      limits=['Source fixture only'], noNewDecisions='The brief covers the submitted work.')
        task.update(state='review', reviewer='QA', evidence=report)
        self.save('planning/tasks', task)
        review['submission'] = json.loads(self.cmd('submission', key))
        task['review'] = review
        self.save('planning/tasks', task)
        self.cmd('build')
        self.cmd('check', fail=True)
        review['seal'] = json.loads(self.cmd('changes', key))['seal']
        task['state'] = 'done'
        return task

    def accept(self, task):
        path = self.save('planning/tasks', task)
        self.cmd('build')
        self.cmd('check')
        plan = json.loads((self.root / 'docs/generated/plan.json').read_text(encoding='utf-8'))
        self.assertEqual(plan['tasks'][task['id']]['availability'], 'DONE')
        return path

    def blocked(self):
        # A stale generated view by itself cannot explain all three failures.
        self.cmd('check', fail=True)
        self.cmd('status', fail=True)
        self.cmd('build', fail=True)
        self.cmd('check', fail=True)

    def test_new_proposal_cannot_rewrite_sealed_work_or_clear_new_tasks(self):
        task = self.submit()
        self.accept(task)
        self.save('decisions', dict(id='Miss', topic='Input', behaviorRef='Select',
                                    outcome='Choose the nearest target.', scope='Miss', impact='Selection'))
        self.cmd('behavior', 'Select', fail=True)
        self.cmd('check')
        self.assertIn('Display DONE', self.cmd('build'))
        self.save('planning/tasks', dict(task, state='historical'))
        self.cmd('build')
        self.cmd('check')
        path = self.save('planning/behavior', dict(self.behavior, expected='Select the nearest target.'))
        self.blocked()
        path.unlink()
        self.blocked()
        self.save('planning/behavior', self.behavior)
        self.cmd('check')

    def test_changed_behavior_invalidates_the_stage_snapshot_and_review_seal(self):
        self.accept(self.submit())
        batch = json.loads(self.cmd('present', 'Demo', 'End', '--scope', 'stage-close', '--empty'))
        review = ('review-summary', 'End', '--reviewer', 'Independent', '--source', 'Fixture tasks',
                  '--note', 'Compared the completed work', '--snapshot', batch['snapshot'])
        self.cmd(*review)
        journal = self.root / 'workflow/progress.json'
        before = journal.read_bytes()
        self.save('planning/behavior', dict(self.behavior, situation='Press 50 pixels from a target.'))
        self.cmd(*review, fail=True)
        self.cmd('record', '--rev', '1', '--stage', 'design', '--role', 'architect',
                 '--summary', 'Check completed work', '--next', 'Continue', '--batch', 'End', fail=True)
        self.assertEqual(journal.read_bytes(), before)
        self.blocked()
        self.save('planning/behavior', self.behavior)
        self.cmd('check')

    def test_old_v5_seal_replays_without_authorizing_future_work(self):
        # Fixed snapshot and evidence from the 1.2.0 release's Display fixture.
        # Do not synthesize a replacement seal with the validator under test.
        prior = '099dbf154e26cc96acf04f215f134c2bdb871475f072321238d8b01ca5a0febd'
        snapshot = 'ac02e91d9bfa084b5d0e'
        submission = dict(order=1, previous=prior,
                          report='3e978fea62cf551509d4a6134ccc135edc84afe9512ed7a0498a26100984f6db',
                          changes={SOURCE: dict(before=None,
                              after='c3ceadbb623ad1171a724b79d8e25dd422250c42243881d238a37705bc7fbfaf')})
        seal = dict(submission, digest='a885cabf2aefa69fa211e23cfc5b2d4e105b6d12294e5e8a407357224c41ca74')
        task = self.submit()
        del task['behaviorRef']
        task.update(reviewed=snapshot)
        task['review'].update(snapshot=snapshot, submission=submission, seal=seal)
        (self.root / task['evidence']).write_bytes(f'build-1 {snapshot}\nAccepted.\n'.encode())
        self.save('planning/tasks', task)
        self.cmd('build', fail=True)
        folder = self.root / 'docs/planning/behavior'
        for path in folder.iterdir():
            path.unlink()
        folder.rmdir()
        journal = self.root / 'workflow/progress.json'
        data = json.loads(journal.read_bytes())
        journal.write_text(json.dumps(dict(data, implementationBase=prior)), encoding='utf-8')
        baseline = self.root / 'workflow/implementation.json'
        baseline.write_text(json.dumps(dict(files={}, historical={}, origin='init')), encoding='utf-8')
        path = self.accept(task)
        evidence = path.read_bytes()
        planned = dict(task, id='Next', state='planned', after=['Display'])
        del planned['review'], planned['evidence']
        self.save('planning/tasks', planned)
        self.assertIn('Next OPEN_INPUT', self.cmd('build'))
        self.cmd('task', 'Next', fail=True)
        self.cmd('check')
        self.assertEqual(evidence, path.read_bytes())
        self.save('planning/tasks', dict(planned, state='working'))
        self.cmd('build', fail=True)
        self.save('planning/tasks', planned)
        self.save('planning/tasks', dict(task, state='historical'))
        self.cmd('build')
        self.cmd('check')
        (self.root / task['evidence']).write_bytes(b'changed')
        self.blocked()

    def test_reviewed_code_change_still_requires_fresh_stage_review(self):
        self.accept(self.submit())
        batch = json.loads(self.cmd('present', 'Demo', 'End', '--scope', 'stage-close', '--empty'))
        review = ('review-summary', 'End', '--reviewer', 'Independent', '--source', 'Fixture tasks',
                  '--note', 'Compared the completed work', '--snapshot')
        self.cmd(*review, batch['snapshot'])
        # Both tasks have valid independent implementation reviews and no new decisions.
        self.accept(self.submit('Rename'))
        close = ('record', '--rev', '1', '--stage', 'design', '--role', 'architect',
                 '--summary', 'Check completed work', '--next', 'Continue', '--batch', 'End')
        self.cmd(*close, fail=True)
        current = self.cmd('status').split('Unfinished batch End ', 1)[1].split()[0]
        self.assertNotEqual(current, batch['snapshot'])
        self.cmd(*review, current)
        self.cmd(*close)
        self.cmd('build')
        self.cmd('check')

    def test_reviewer_inputs_are_bound_before_the_planner_seals(self):
        task = self.submit()
        del task['review']['seal']
        task['state'] = 'review'
        self.save('planning/tasks', task)
        for path in (self.root / SOURCE, self.root / task['evidence']):
            old = path.read_bytes()
            path.write_bytes(old+b'changed')
            self.cmd('changes','Display',fail=True)
            path.write_bytes(old)
        self.cmd('changes','Display')
        task['review']['submission']['order']=True
        self.save('planning/tasks',task)
        self.cmd('changes','Display',fail=True)

    def test_preexisting_v5_history_stays_bound_to_the_upgraded_project(self):
        # Reconstruct the old v5 checkpoint layout without inventing review receipts.
        journal = self.root/'workflow/progress.json'
        data=json.loads(journal.read_text(encoding='utf-8'))
        row=data['history'][1]
        del row['receipt'], row['definitions']
        journal.write_text(json.dumps(data))
        (self.root/'workflow/upstream.json').unlink()
        base=(self.root/'workflow/implementation.json').read_bytes()
        self.cmd('check',fail=True)
        preview=json.loads(self.cmd('upgrade'))
        self.cmd('upgrade','--confirm','stale',fail=True)
        self.cmd('upgrade','--confirm',preview['digest'])
        self.assertEqual((self.root/'workflow/implementation.json').read_bytes(),base)
        self.cmd('upgrade',fail=True)
        self.accept(self.submit())
        data=json.loads(journal.read_text(encoding='utf-8'))
        data['reviews']['Batch']['answer']['authority']='Altered'
        journal.write_text(json.dumps(data))
        self.cmd('check',fail=True)

    def test_early_review_or_seal_is_invalid(self):
        task=self.submit()
        for state in ('planned','working','review'):
            self.save('planning/tasks',dict(task,state=state))
            self.cmd('build',fail=True)

    def test_detect_file_and_report_drift_without_losing_identifiers(self):
        task = self.submit()
        task_path = self.accept(task)
        source = self.root / SOURCE
        report = self.root / task['evidence']
        for label, path, replacement in (
                ('radius', source, source.read_bytes().replace(b'42', b'84')),
                ('rejection', report, report.read_bytes().replace(b'Accepted.', b'Rejected.')),
                ('extra source', source.parent / 'extra.cpp', b'int extra;\n'),
                ('removed source', source, None),
                ('edited review', task_path, task_path.read_bytes().replace(b'Source fixture only', b'All tests passed'))):
            with self.subTest(case=label):
                original = path.read_bytes() if path.exists() else None
                self.assertNotEqual(original, replacement)
                try:
                    if replacement is None:
                        path.unlink()
                    else:
                        path.write_bytes(replacement)
                    self.blocked()
                finally:
                    if original is None:
                        path.unlink()
                    else:
                        path.write_bytes(original)
        self.cmd('check')
        for path in (source, report):
            path.write_bytes(path.read_bytes().replace(b'\n', b'\r\n'))
        self.cmd('check')

    def test_preview_cannot_authorize_a_later_edit_or_a_missing_seal(self):
        task = self.submit()
        seal = task['review'].pop('seal')
        self.save('planning/tasks', task)
        self.blocked()
        task['review']['seal'] = seal
        self.save('planning/tasks', task)
        source = self.root / SOURCE
        source.write_bytes(source.read_bytes().replace(b'42', b'84'))
        self.blocked()

    def test_replay_second_change_in_clean_clone(self):
        first = self.submit()
        self.accept(first)
        self.accept(self.submit('Rename'))
        for args in (['init', '-q'], ['add', '.'],
                     ['-c', 'user.name=Fixture', '-c', 'user.email=test@example.invalid',
                      'commit', '-qm', 'Fixture'], ['clone', '-q', '--no-local', '.', '../Copy']):
            subprocess.run(['git', *args], cwd=self.root, check=True, capture_output=True, timeout=30)
        self.root = self.root.parent / 'Copy'
        self.cmd('check')
        report = self.root / first['evidence']
        report.write_bytes(report.read_bytes().replace(b'Accepted.', b'Rejected.'))
        self.blocked()

    def test_strict_check_requires_current_authority_or_explicit_retirement(self):
        task = self.submit()
        self.accept(task)
        path = self.root / 'docs/planning/milestones/Demo.json'
        milestone = json.loads(path.read_text(encoding='utf-8'))
        for field in ('goal', 'approval'):
            self.save('planning/milestones', dict(milestone, **{field: '' if field == 'approval' else 'Other'}))
            self.cmd('build')
            self.cmd('check', fail=True)
        self.save('planning/tasks', dict(task, state='historical'))
        self.cmd('build')
        self.cmd('check')
        self.cmd('task', task['id'], fail=True)
        (self.root / SOURCE).write_bytes(b'unapproved')
        self.blocked()

    def test_parallel_reviews_are_scoped_and_unassigned_paths_still_fail(self):
        task = self.submit()
        task['state'] = 'review'
        del task['review']['seal']
        self.save('planning/tasks', task)
        second = dict(task, id='Other', writes=['src/other.cpp'], reviewed=None, state='planned')
        for name in ('review', 'reviewer', 'evidence'):
            del second[name]
        self.save('planning/tasks', second)
        self.cmd('build')
        plan = json.loads((self.root / 'docs/generated/plan.json').read_text(encoding='utf-8'))
        second.update(reviewed=plan['tasks']['Other']['snapshot'], state='working')
        self.save('planning/tasks', second)
        (self.root / 'src/other.cpp').write_bytes(b'int other;')
        preview = json.loads(self.cmd('changes', 'Display'))
        self.assertEqual(preview['otherPending'], ['src/other.cpp'])
        self.assertEqual(list(preview['seal']['changes']), [SOURCE])
        (self.root / 'src/unassigned.cpp').write_bytes(b'int outside;')
        self.cmd('changes', 'Display', fail=True)

    def test_existing_v5_cutover_detects_changed_preview_and_preserves_history(self):
        task = self.submit()
        del task['review']['seal']
        self.save('planning/tasks', task)
        # Simulate the v5 preview, which had structured evidence but no sealed inventory.
        journal = self.root / 'workflow/progress.json'
        original = json.loads(journal.read_text(encoding='utf-8'))
        del original['implementationBase']
        journal.write_text(json.dumps(original), encoding='utf-8')
        (self.root / 'workflow/implementation.json').unlink()
        self.cmd('build', fail=True)
        args = ['baseline', '--revision', 'verified-fixture']
        token = json.loads(self.cmd(*args))['digest']
        source = self.root / SOURCE
        initial = source.read_bytes()
        source.write_bytes(b'changed')
        self.cmd(*args, '--confirm', token, fail=True)
        source.write_bytes(initial)
        self.cmd(*args, '--confirm', token)
        self.cmd(*args, '--confirm', token, fail=True)
        self.cmd('build')
        self.cmd('check')
        rows = json.loads(journal.read_text(encoding='utf-8'))
        del rows['implementationBase']
        self.assertEqual(rows, original)
        self.assertNotIn('seal', task['review'])
        report = self.root / task['evidence']
        report.write_bytes(report.read_bytes().replace(b'Accepted.', b'Rejected.'))
        self.blocked()

    def test_explicit_rejection_and_wrong_evidence_are_blocked(self):
        task = self.submit()
        self.accept(task)
        task['review']['verdict'] = 'changes_requested'
        self.save('planning/tasks', task)
        self.blocked()
        task['review']['verdict'] = 'accepted'
        (self.root / 'Different.md').write_bytes((self.root / task['evidence']).read_bytes())
        self.save('planning/tasks', dict(task, evidence='Different.md'))
        self.blocked()
        self.save('planning/tasks', dict(task, readiness='DONE'))
        self.blocked()
        self.save('planning/tasks', task)
        self.cmd('check')

    def test_missing_or_changed_baseline_does_not_self_repair(self):
        path = self.root / 'workflow/implementation.json'
        original = path.read_bytes()
        path.unlink()
        self.blocked()
        self.cmd('baseline', '--revision', 'new', fail=True)
        self.assertFalse(path.exists())
        path.write_text('{"files":{}}', encoding='utf-8')
        self.blocked()
        path.write_bytes(original)
        self.cmd('build')
        self.cmd('check')


if __name__ == '__main__':
    unittest.main()
