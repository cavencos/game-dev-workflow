"""Verify the documented comparison format and limits on an isolated project."""
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

GEN = Path(__file__).resolve().parents[1] / 'game-dev/scripts/gameflow.py'
spec = importlib.util.spec_from_file_location('workflow_fixture', GEN)
flow = importlib.util.module_from_spec(spec)
spec.loader.exec_module(flow)


class Effects(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        source = (GEN.parents[1] / 'references/project.md').read_text(encoding='utf-8')
        comparison = json.loads(source.split('## Code-to-documentation audit')[1]
                                .split('```json')[1].split('```')[0])
        self.obs = comparison['observations'][0]
        self.review = dict(revision='build-2', snapshot='snapshot', verdict='accepted',
                           implemented=['Score shown'], deviations=[], ownerQuestions=[],
                           additionalDecisions=[], noNewDecisions="Uses approved behavior", limits=[], comparison=comparison)
        self.task = dict(id='Display', decisionRefs=['ShowScore'], author='Developer', reviewer='QA',
                         state='done', route='standard', evidence='review.md', review=self.review,
                         tests=[self.obs['check']], writes=['src/results.ts','tests/results.ts'])
        (self.root/'review.md').write_text('build-2 snapshot',encoding='utf-8')

    def validate(self):
        flow.verify_review(self.root,self.task,'snapshot')

    def test_summary_alone_cannot_close_a_code_change(self):
        self.validate()
        del self.review['comparison']
        with self.assertRaisesRegex(ValueError,'comparison baseline'):
            self.validate()

    def test_declared_tests_scope_and_decision_explanation(self):
        with self.assertRaisesRegex(ValueError,'declared test'):
            self.task['tests']=['Unrelated test']
            self.validate()
        self.task['tests']=[self.obs['check']]
        self.task['writes'].append('unchanged.cpp')
        with self.assertRaisesRegex(ValueError,'exact file scope'):
            self.validate()
        self.task['writes'].pop()
        del self.review['noNewDecisions']
        with self.assertRaisesRegex(ValueError,'explain why'):
            self.validate()
        self.review['additionalDecisions']=['Extra']
        self.task['decisionRefs'].append('Extra')
        with self.assertRaisesRegex(ValueError,'Missing observation'):
            self.validate()

    def test_revision_is_a_full_identifier(self):
        (self.root/'review.md').write_text('build-20 snapshot',encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'snapshot and code revision'):
            self.validate()

    def test_second_effect_in_same_file_needs_authority(self):
        second = copy.deepcopy(self.obs)
        second.update(effect='The next round starts automatically.',decisionRefs=['AutoStart'])
        self.review['comparison']['observations'].append(second)
        with self.assertRaisesRegex(ValueError,'Link behavior'):
            self.validate()
        self.review.update(verdict='changes_requested',ownerQuestions=['Approve automatic start?'])
        self.task.update(state='review')
        self.validate()

    def test_unreviewed_file_and_extra_file(self):
        self.obs['files'].pop()
        with self.assertRaisesRegex(ValueError,'Unreviewed'):
            self.validate()
        self.review['comparison']['files'].append('other.ts')
        with self.assertRaisesRegex(ValueError,'beyond the task scope'):
            self.validate()

    def test_routine_detail_without_a_new_decision(self):
        self.obs.pop('decisionRefs')
        self.obs.update(effect='Renamed a local variable.',internalReason='Existing behavior preserved.')
        self.validate()
        self.obs['internalReason']=' '
        with self.assertRaisesRegex(ValueError,'Link behavior'):
            self.validate()
