"""Portable behavior record validation. No game project or network is needed."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'game-dev/scripts'))
from review_policy import behavior


class BehaviorPolicy(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.path = self.root / 'docs/planning/behavior/Select.json'
        self.path.parent.mkdir(parents=True)
        self.spec = dict(id='Select', feature='Pick', mode='specified',
                         situation='The player taps a target.', expected='Highlight the target.',
                         decisionRefs=['Selection'], questions=[])

    def problems(self, spec, approved=('Selection',), **kwargs):
        self.path.write_text(json.dumps(spec), encoding='utf-8')
        actual, problems = behavior(self.root, 'Select', approved, **kwargs)
        self.assertEqual(actual, spec)
        return ' '.join(problems)

    def test_exact_record_and_task_links(self):
        self.assertFalse(self.problems(self.spec, feature='Pick', refs=['Other', 'Selection']))
        self.assertIn('wrong feature', self.problems(self.spec, feature='Other'))
        self.assertIn('missing task links Selection', self.problems(self.spec, refs=['Other']))
        self.assertIn('approval required for Selection', self.problems(self.spec, approved=()))
        self.assertIn('valid mode', self.problems(dict(self.spec, mode='skip')))
        for field in ('mode', 'feature', 'situation', 'expected', 'questions', 'decisionRefs'):
            with self.subTest(field=field):
                record = self.spec.copy()
                del record[field]
                self.assertTrue(self.problems(record))

    def test_covered_fix_needs_a_baseline_and_recorded_authority(self):
        fix = dict(self.spec, mode='preserve', baseline='Selection requirement 1, tap regression')
        self.assertFalse(self.problems(fix))
        self.assertTrue(self.problems(dict(fix, baseline=' ')))
        self.assertTrue(self.problems(fix, approved=()))

    def test_only_approved_bounded_experiments_and_delegations(self):
        trial = dict(variable='Radius, 30 or 42 pixels', setup='Replay a single tap at 36 pixels.',
                     observe='Was the target selected?', decide='Compare misclicks with the owner.',
                     authority='Trial')
        delegation = dict(scope='Choose the halo color.', limits='Use colors from the palette.',
                          authority='Palette')
        for mode, name, extra in [('playtest', 'trial', trial), ('delegated', 'delegation', delegation)]:
            with self.subTest(mode=mode):
                grants = ['Selection', extra['authority']]
                record = dict(self.spec, mode=mode, decisionRefs=grants, **{name: extra})
                self.assertFalse(self.problems(record, grants))
                self.assertIn('approval required', self.problems(record))
                self.assertIn('link explicit', self.problems(dict(record, decisionRefs=['Selection']), grants))
                self.assertIn('open question', self.problems(dict(record, questions=['What happens on miss?']), grants))
                for field in extra:
                    reduced = extra.copy()
                    del reduced[field]
                    self.assertIn(name + '.' + field, self.problems(dict(record, **{name: reduced}), grants))

    def test_ambiguous_malformed_or_unsafe_inputs_are_refused(self):
        with self.assertRaisesRegex(ValueError, 'ID mismatch'):
            self.problems(dict(self.spec, id='Other'))
        with self.assertRaisesRegex(ValueError, 'distinct'):
            self.problems(dict(self.spec, decisionRefs=['Selection', 'Selection']))
        with self.assertRaisesRegex(ValueError, 'unexpected field'):
            self.problems(dict(self.spec, approved=True))
        self.path.write_text('{"id":"Other", "id":"Select"}', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'Duplicate behavior field'):
            behavior(self.root, 'Select', [])
        with self.assertRaisesRegex(ValueError, 'Invalid behaviorRef'):
            behavior(self.root, '../Select', [])
        self.path.write_text(json.dumps(self.spec), encoding='utf-8')
        other = self.path.with_name('select.json')
        if not other.exists():
            other.write_text(json.dumps(dict(self.spec, id='select')), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'Ambiguous|incorrectly cased'):
            behavior(self.root, 'select', [])


if __name__ == '__main__':
    unittest.main()
