"""Decision-capture trial. Only throwaway fixtures are used."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

GEN = Path(__file__).resolve().parents[1] / 'game-dev/scripts/gameflow.py'


class Capture(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / 'Test Game'
        subprocess.run([sys.executable, '-B', str(GEN), '--root', str(self.root), 'init',
                        '--title', 'Fixture'], capture_output=True, check=True)
        self.record = ['record','--rev','0','--role','architect','--stage','design',
                       '--summary','Fixture only. Owner approved a round counter on the results screen.',
                       '--next','Verify results']
        self.labels = dict(ru='Итоги', en='Results')

    def cmd(self, *args, error=None):
        p = subprocess.run([sys.executable,'-B','tools/gameflow.py',*args],cwd=self.root,
                           capture_output=True, encoding='utf-8',timeout=10)
        if error is None:
            self.assertEqual(p.returncode,0,p.stderr)
        else:
            self.assertNotEqual(p.returncode,0,p.stdout)
            self.assertIn(error,p.stderr)
        return p.stdout

    def write(self,section,**obj):
        path = self.root / 'docs' / section / (obj['id']+'.json')
        path.write_text(json.dumps(obj),encoding='utf-8')
        return path

    def choice(self,key='Count',**extra):
        return self.write('decisions',id=key,topic='Result',outcome='Show '+key,scope='Result',impact='Display',**extra)

    def card(self,refs=None):
        return self.write('architecture',id='Result',name=self.labels,description=self.labels,kind='system',
                          decision='Count',decisionRefs=refs or [])

    def test_text_alone_and_orphan_approval(self):
        self.cmd(*self.record,error='--batch')
        path = self.choice()
        raw = json.loads(path.read_text())
        rev = json.loads(self.cmd('summary','Result'))['items'][0]['revision']
        raw.update(status='approved',approval='Test fixture',reviewed=rev)
        self.write('decisions',**raw)
        self.cmd('build')
        self.cmd('check',error='Unrecorded approval')
        self.card()
        self.cmd(*self.record,'--no-decisions',error='Unrecorded approval')

    def test_recover_partial_reply_and_require_link(self):
        path = self.choice()
        original = path.read_bytes()
        self.choice('Retry')
        self.cmd('present','Result','First','--scope','ordinary')
        self.cmd('resolve','First','--approve','Count','--defer','Retry','--authority','Fixture')
        path.write_bytes(original)  # Simulate interruption between reply and decision writes.
        self.assertIn('Unfinished batch First',self.cmd('status'))
        self.cmd('resolve','First')
        self.assertEqual(json.loads(path.read_text())['status'],'approved')
        self.assertIn('deferred',self.cmd('summary','Result'))
        self.cmd(*self.record,'--no-decisions',error='Response awaits recording')
        self.cmd(*self.record,'--batch','First',error='Missing linked')
        self.assertIn('r0',self.cmd('status'))
        self.card()
        self.cmd(*self.record,'--batch','First')
        self.cmd('build')
        self.cmd('check')
        self.assertIn('docs/decisions/Count.json',self.cmd('status'))
        path.unlink()
        self.cmd('check',error='Missing handoff input')

    def test_revised_item_and_unknown_response(self):
        self.choice()
        self.cmd('present','Result','First','--scope','ordinary')
        self.cmd('resolve','First','--approve','Retry','--authority','Test',error='Unknown item')
        self.choice(rationale='New condition')
        self.cmd('resolve','First','--approve','Count','--authority','Test',error='changed since presentation')

    def test_one_missing_of_two_then_shared_target_and_fresh_clone(self):
        self.choice()
        self.choice('Title')
        self.cmd('present','Result','First','--scope','ordinary')
        self.cmd('resolve','First','--approve','Count','--approve','Title','--authority','Test')
        self.card()
        self.cmd(*self.record,'--batch','First',error='Missing linked architecture or development card · Title')
        self.card(['Title'])
        self.cmd(*self.record,'--batch','First')
        self.cmd('build')
        self.cmd('check')
        for args in (['init','-q'],['add','.'],['-c','user.name=Fixture','-c','user.email=test@example.invalid',
                     'commit','-qm','Fixture'],['clone','-q','--no-local','.','../Copy']):
            subprocess.run(['git',*args],cwd=self.root,check=True,capture_output=True)
        self.root=self.root.parent/'Copy'
        self.cmd('check')
        self.assertIn('docs/decisions/Title.json', self.cmd('status'))
        self.card()
        self.cmd('build',error='Unrecorded definition change')
        self.cmd('check',error='Missing linked architecture or development card · Title')

    def test_only_linked_work_can_start(self):
        self.choice()
        self.cmd('present','Result','First','--scope','ordinary')
        self.cmd('resolve','First','--approve','Count','--authority','Fixture')
        self.card()
        self.write('planning/behavior',id='FinalCount',feature='Count',mode='specified',
                   situation='The round ends.',expected='Show the count.',decisionRefs=['Count'],questions=[])
        waiting=json.loads(self.cmd('behavior','FinalCount',error='approval required for Count'))
        self.assertFalse(waiting['ready'])
        self.write('planning/milestones',id='Round',goal='Show results',features=['Count'],approval='Test')
        task=dict(id='Display',feature='Count',behaviorRef='FinalCount',system='Result',milestone='Round',outcome='Show count',
                  excludes='Restart',uses=['Result'],writes=[],accept=['Visible'],tests=['End round'],
                  after=[],state='planned',route='standard',reviewed=None)
        self.write('planning/tasks',**task)
        self.cmd('build',error='Missing decisionRefs')
        task['decisionRefs']=['Count']
        self.write('planning/tasks',**task)
        self.cmd('build')
        plan=json.loads((self.root/'docs/generated/plan.json').read_text())['tasks']['Display']
        self.assertEqual(plan['pending'],{'Count':'unrecorded'})
        task['reviewed']=plan['snapshot']
        self.write('planning/tasks',**task)
        self.cmd('task','Display',error='No active brief')
        self.cmd(*self.record,'--batch','First')
        self.assertTrue(json.loads(self.cmd('behavior','FinalCount'))['ready'])
        self.cmd('build')
        self.assertIn('READY',self.cmd('task','Display'))
        self.assertIn('Recorded approvals: 1',self.cmd('check'))

    def test_project_guide_covers_the_entire_cycle(self):
        guide = (self.root / 'workflow/project.md').read_text(encoding='utf-8')
        for section in ('Decision summaries', 'Summary review', 'Private preferences', 'Default records for new projects',
                        'Development records', 'Default planning and review', 'Implementation review'):
            self.assertIn('## '+section, guide)
        for command in ('present TOPIC BATCH','review-summary BATCH','review-mode all','resolve BATCH','record --batch','record --no-decisions'):
            self.assertIn(command,guide)

    def prepare(self,name,scope='ordinary',*flags):
        return json.loads(self.cmd('present','Result',name,'--scope',scope,*flags))

    def review(self,batch,*flags,reviewer='Independent',error=None):
        return self.cmd('review-summary',batch['batch'],'--snapshot',batch['snapshot'],
                        '--reviewer',reviewer,'--source','Discussion fixture, turns 1-3',
                        '--note','Compared the scope and choices.',*flags,error=error)

    def test_replay_interrupted_deferral_and_rejection_before_record(self):
        self.choice()
        deferred=self.choice('Retry')
        rejected=self.choice('Title')
        originals={path:path.read_bytes() for path in (deferred,rejected)}
        self.prepare('First')
        self.cmd('resolve','First','--approve','Count','--defer','Retry','--reject','Title',
                 '--authority','Fixture')
        self.card()
        for path,expected in ((deferred,'deferred'),(rejected,'rejected')):
            with self.subTest(disposition=expected):
                path.write_bytes(originals[path])
                self.cmd(*self.record,'--batch','First',error='Replay resolve')
                self.assertIn('Unfinished batch First',self.cmd('status'))
                self.cmd('resolve','First')
                self.assertEqual(json.loads(path.read_text(encoding='utf-8'))['status'],expected)
        self.cmd(*self.record,'--batch','First')
        self.cmd('build')
        self.assertIn('Open batches: none',self.cmd('check'))

    def test_clean_report_cannot_erase_gaps_on_same_snapshot(self):
        self.choice()
        original=self.prepare('First','large')
        self.review(original,'--gap','Missing title')
        self.review(original,reviewer='SecondReviewer',error='replacement batch')
        self.cmd('resolve','First','--approve','Count','--authority','Fixture',error='Resolve summary gaps')
        self.choice('Title')
        revised=self.prepare('Second','large','--replaces','First')
        self.review(revised)
        self.cmd('resolve','Second','--approve','Count','--defer','Title','--authority','Fixture')
        self.card()
        self.cmd(*self.record,'--batch','Second')
        self.cmd('build')
        self.cmd('check')

    def test_selective_with_one_explicit_review_and_persistent_override(self):
        self.choice()
        a=self.prepare('One','ordinary','--review')
        self.assertTrue(a['reviewRequired'])
        self.cmd('resolve','One','--defer','Count','--authority','Fixture',error='Independent summary review required')
        self.review(a)
        self.cmd('resolve','One','--defer','Count','--authority','Fixture')
        self.cmd(*self.record,'--batch','One')
        self.choice('Again')
        b=self.prepare('Two')
        self.assertFalse(b['reviewRequired'])
        self.cmd('review-mode','all')
        self.assertIn('Summary review mode: all',self.cmd('status'))
        c=self.prepare('Three','ordinary','--replaces','Two')
        self.assertTrue(c['reviewRequired'])
        self.cmd('review-mode','selective')
        self.assertIn('Summary review mode: selective',self.cmd('status'))
        self.cmd('resolve','Three','--approve','Again','--authority','Fixture',error='Independent summary review required')

    def test_large_review_gaps_replacement_and_no_self_review(self):
        self.choice()
        original=self.prepare('First','large','--author','Architect')
        self.assertTrue(original['reviewRequired'])
        self.assertIn('Independent summary review pending',self.cmd('status'))
        self.review(original,reviewer=' ARCHITECT ',error='author cannot review')
        self.review(original,'--gap','Missing title')
        self.cmd('resolve','First','--approve','Count','--authority','Fixture',error='Resolve summary gaps')
        self.choice('Title')
        self.review(original,error='Choices changed')
        revised=self.prepare('Second','ordinary','--replaces','First')
        self.assertTrue(revised['reviewRequired'])
        self.review(dict(revised,snapshot=original['snapshot']),error='Review snapshot mismatch')
        self.cmd('resolve','First','--approve','Count','--authority','Fixture',error='replacement batch')
        self.review(revised)
        self.cmd(*self.record,'--batch','Second',error='Save the response first')
        self.cmd('resolve','Second','--approve','Count','--defer','Title','--authority','Fixture')
        self.card()
        self.cmd(*self.record,'--batch','Second')
        self.cmd('build')
        self.assertIn('Open batches: none',self.cmd('check'))
        path=self.root/'workflow/progress.json'
        data=json.loads(path.read_text())
        data['reviews']['Second']['reports']=[]
        path.write_text(json.dumps(data))
        self.cmd('check',error='Independent summary review required')

    def test_stage_end_with_no_new_choices_still_needs_review(self):
        draft=self.prepare('End','stage-close','--empty')
        self.assertTrue(draft['reviewRequired'])
        self.cmd(*self.record,'--batch','End',error='Independent summary review required')
        self.review(draft)
        self.cmd(*self.record,'--batch','End')
        self.cmd('build')
        self.assertIn('Recorded approvals: 0',self.cmd('check'))
        self.assertEqual(list((self.root/'docs/decisions').glob('*.json')),[])

    def test_another_topic_invalidates_stage_review_until_rechecked(self):
        closing = self.prepare('End', 'stage-close', '--empty')
        self.review(closing)
        self.write('decisions', id='Next', topic='Round', outcome='Offer another round',
                   scope='Round', impact='Display')
        self.cmd('present', 'Round', 'New', '--scope', 'ordinary')
        self.cmd('resolve', 'New', '--approve', 'Next', '--authority', 'Fixture')
        self.write('architecture', id='Round', name=self.labels, description=self.labels,
                   kind='system', decision='Next')
        self.cmd(*self.record, '--batch', 'New')
        close = self.record.copy()
        close[2] = '1'
        journal = self.root / 'workflow/progress.json'
        before = journal.read_bytes()
        self.cmd(*close, '--batch', 'End', error='Stale stage review')
        self.assertEqual(journal.read_bytes(), before)
        # A reviewer must use the current snapshot, even for an empty stage summary.
        current = self.cmd('status').split('Unfinished batch End ', 1)[1].split()[0]
        self.assertNotEqual(current, closing['snapshot'])
        self.review(dict(closing, snapshot=current), reviewer='SecondReviewer')
        self.cmd(*close, '--batch', 'End')
        self.assertEqual(json.loads(journal.read_bytes())['history'][-1]['stageReview'], 'complete')
        # Later work must not invalidate the historical review.
        self.save_choice('Count', 2)

    def test_task_input_change_blocks_review_and_response_before_writing(self):
        self.choice()
        batch = self.prepare('End', 'stage-close')
        milestone = self.write('planning/milestones', id='Result', goal='Show results',
                               features=['Count'], approval='Fixture')
        self.review(batch, error='snapshot mismatch')
        milestone.unlink()
        self.review(batch)
        self.write('planning/milestones', id='Result', goal='New goal',
                   features=['Count'], approval='Fixture')
        journal = self.root / 'workflow/progress.json'
        before = journal.read_bytes()
        self.cmd('resolve', 'End', '--approve', 'Count', '--authority', 'Fixture', error='Stale stage review')
        self.assertEqual(journal.read_bytes(), before)

    def test_behavior_draft_changes_invalidate_stage_review_before_task_creation(self):
        draft=dict(id='Result',feature='Count',situation='The round ends.',expected='Show the count.',
                   mode='specified',decisionRefs=[],questions=['Should the team score be included?'])
        self.write('planning/behavior',**draft)
        batch=self.prepare('End','stage-close','--empty')
        self.review(batch)
        self.write('planning/behavior',**dict(draft,questions=['Which players see the score?']))
        self.review(batch,error='snapshot mismatch')
        self.cmd(*self.record,'--batch','End',error='Stale stage review')

    def test_progress_alone_does_not_invalidate_stage_review(self):
        closing = self.prepare('End', 'stage-close', '--empty')
        self.review(closing)
        self.cmd('record', '--rev', '0', '--stage', 'design', '--role', 'architect',
                 '--summary', 'Progress note', '--next', 'Continue', '--no-decisions')
        close = self.record.copy()
        close[2] = '1'
        self.cmd(*close, '--batch', 'End')
        self.cmd('build')
        self.cmd('check')

    def test_record_the_answer_before_a_fresh_review_of_new_definitions(self):
        self.choice()
        stage = self.prepare('Decide', 'stage-close')
        self.review(stage)
        self.cmd('resolve', 'Decide', '--approve', 'Count', '--authority', 'Fixture')
        self.card()
        self.cmd(*self.record, '--batch', 'Decide', error='Stale stage review')
        self.cmd(*self.record, '--batch', 'Decide', '--keep-open')
        self.cmd('build')
        self.assertIn('Recorded approvals: 1', self.cmd('check'))
        self.review(self.prepare('End', 'stage-close', '--empty'))
        close = self.record.copy()
        close[2] = '1'
        self.cmd(*close, '--batch', 'End')
        self.cmd('build')
        self.cmd('check')
        rows = json.loads((self.root / 'workflow/progress.json').read_bytes())['history']
        self.assertEqual([row['stageReview'] for row in rows[-2:]], ['open', 'complete'])

    def test_unfinished_legacy_stage_review_needs_a_current_snapshot(self):
        journal = self.root / 'workflow/progress.json'
        data = json.loads(journal.read_bytes())
        # Captured from a 1.1.1 project. Its snapshot covered the empty summary only.
        data.setdefault('reviews', {})['End'] = dict(
            author='lead', items=[], mode='selective', requested=False, scope='stage-close',
            topic='Result', reports=[dict(gaps=[], note='Compared the scope and choices.',
                                         reviewer='Independent', snapshot='0150910cb777b892d362',
                                         source='Discussion fixture, turns 1-3')])
        journal.write_text(json.dumps(data), encoding='utf-8')
        self.cmd(*self.record, '--batch', 'End', error='Stale stage review')
        current = self.cmd('status').split('Unfinished batch End ', 1)[1].split()[0]
        self.review(dict(batch='End', snapshot=current), reviewer='SecondReviewer')
        self.cmd(*self.record, '--batch', 'End')
        self.cmd('build')
        self.cmd('check')

    def test_material_omissions_invalidate_review_before_owner_response(self):
        self.choice()
        batch=self.prepare('One','stage-close')
        self.review(batch)
        self.choice('New')
        self.cmd('resolve','One','--approve','Count','--authority','Fixture',error='changed since presentation')

    def test_linked_large_task_upgrades_ordinary_scope(self):
        self.choice()
        self.write('planning/tasks',id='Feature',size='large',decisionRefs=['Count'])
        draft=self.prepare('ResultCheck')
        self.assertEqual(draft['scope'],'large')
        self.assertTrue(draft['reviewRequired'])

    def save_choice(self,key,n,**extra):
        self.choice(key,**extra)
        batch='Revision'+str(n)
        self.prepare(batch)
        self.cmd('resolve',batch,'--approve',key,'--authority','Fixture')
        self.write('architecture',id='Result',name=self.labels,description=self.labels,kind='system',decision=key)
        self.cmd('record','--rev',str(n),'--role','architect','--stage','design','--batch',batch,
                 '--summary','Fixture','--next','Check')
        self.cmd('build')
        self.cmd('check')

    def test_receipt_and_source_drift_cannot_be_rebuilt_or_passed_on(self):
        self.save_choice('Count',0)
        journal=self.root/'workflow/progress.json'
        card=self.root/'docs/architecture/Result.json'
        for path,error in [(journal,'decision receipt'),(card,'Unrecorded')]:
            before=path.read_bytes()
            data=json.loads(before)
            if path==journal:
                data['reviews']['Revision0']['answer']['authority']='Rewritten'
            else:
                data['description']['en']='New behavior'
            path.write_text(json.dumps(data))
            for op in ('check','build'):
                self.cmd(op,error=error)
            self.cmd('record','--rev','1','--no-decisions','--stage','design','--role','planner',
                     '--summary','Progress','--next','Continue',error=error)
            path.write_bytes(before)
            self.cmd('check')

    def test_partial_response_preserves_every_presented_choice(self):
        self.choice()
        others=[self.choice(k) for k in ('Skip','Later','Open')]
        self.prepare('Partial')
        self.cmd('resolve','Partial','--approve','Count','--defer','Later','--reject','Skip','--authority','Fixture')
        self.card()
        self.cmd(*self.record,'--batch','Partial')
        self.cmd('build')
        for path in others:
            before=path.read_bytes()
            path.unlink()
            self.cmd('check',error='Missing or changed presented')
            path.write_bytes(before)
        card=json.loads(others[-1].read_bytes())
        self.write('decisions',**dict(card,status='deferred'))
        self.cmd('check',error='no recorded outcome')
        self.write('decisions',**card)
        self.cmd('check')

    def test_partial_stage_review_must_stay_open(self):
        self.choice()
        self.choice('Second')
        b=self.prepare('End','stage-close')
        self.review(b)
        self.cmd('resolve','End','--approve','Count','--authority','Fixture')
        self.card()
        self.cmd(*self.record,'--batch','End',error='open choices')
        self.cmd(*self.record,'--batch','End','--keep-open')
        self.cmd('build')
        self.cmd('check')
        self.assertIn('Second',self.cmd('status'))
        journal=self.root/'workflow/progress.json'
        data=json.loads(journal.read_bytes())
        data['history'][-1]['stageReview']='complete'
        journal.write_text(json.dumps(data))
        self.cmd('check',error='decision receipt')

    def test_stage_end_cannot_bypass_an_active_milestone(self):
        self.write('planning/milestones',id='Round',goal='Show results',features=['Count'],approval='Test')
        draft=self.prepare('End','stage-close','--empty')
        self.review(draft)
        self.cmd(*self.record,'--batch','End',error='active milestone')

    def test_ordinary_summary_cannot_shrink_a_large_task_after_presentation(self):
        self.choice()
        self.prepare('First')
        self.write('planning/tasks',id='Feature',size='large',decisionRefs=['Count'])
        self.cmd('resolve','First','--defer','Count','--authority','Fixture',error='large')

    def test_decision_history_only_on_demand(self):
        self.save_choice('First',0)
        before=(self.root/'docs/decisions/First.json').read_bytes()
        self.choice('Second',supersedes='First',rationale='Fixture change')
        self.assertIn('First',[r['id'] for r in json.loads(self.cmd('summary','Result'))['items']])
        self.save_choice('Second',1,supersedes='First',rationale='Fixture change')
        self.save_choice('Third',2,supersedes='Second',rationale='Playtest')
        self.assertEqual(before,(self.root/'docs/decisions/First.json').read_bytes())
        self.assertEqual(['Third'],[r['id'] for r in json.loads(self.cmd('summary','Result'))['items']])
        rows=json.loads(self.cmd('history','Second'))['history']
        self.assertEqual([(r['id'],r['status']) for r in rows],
                         [('First','superseded'),('Second','superseded'),('Third','approved')])
        self.assertEqual(rows[-1]['rationale'],'Playtest')
        self.choice('Fourth',supersedes='First',rationale='Stale proposal')
        self.prepare('Invalid')
        self.cmd('resolve','Invalid','--approve','Fourth','--authority','Fixture',error='one replacement')
        self.write('planning/milestones',id='Round',goal='Show results',features=['Count'],approval='Test')
        self.write('planning/behavior',id='FinalCount',feature='Count',mode='specified',
                   situation='The round ends.',expected='Show the count.',decisionRefs=['First'],questions=[])
        self.cmd('behavior','FinalCount',error='approval required for First')
        self.write('planning/tasks',id='Display',feature='Count',behaviorRef='FinalCount',system='Result',milestone='Round',outcome='Show count',
                   excludes='Restart',uses=['Result'],writes=[],accept=['Visible'],tests=['End round'],
                   after=[],state='planned',route='standard',reviewed=None,decisionRefs=['First'])
        self.assertIn('superseded',self.cmd('task','Display',error='No active brief'))

    def test_invalid_predecessor_and_absent_rationale(self):
        self.save_choice('First',0)
        self.choice('New',supersedes='Unknown',rationale='Test')
        self.cmd('check',error='recorded predecessor')
        self.choice('New',supersedes='First')
        self.cmd('check',error='Explain why')
