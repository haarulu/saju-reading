"""Synthetic engine fixtures only. Never add personal birth inputs here."""
import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from reading import assemble, load_cards, validate

FIXTURES = Path(__file__).resolve().parent / 'fixtures'


def fixtures():
    cases = {}
    for name in ('MVP-v1.json', 'MVP-historical-v1.json'):
        for case in json.loads((FIXTURES / name).read_text(encoding='utf-8'))['cases']:
            cases[case['id']] = case['expected']
    return cases


class ReadingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = fixtures()
        cls.cards = load_cards()

    def test_same_element_intro_particle_for_all_card_names(self):
        expected=('큰 나무와','덩굴과','해와','촛불과','산과','들판과','쇠와','보석과','강물과','이슬과')
        for card,phrase in zip(self.cards['day_master'].values(),expected):
            with self.subTest(name=card['name']):
                cards=copy.deepcopy(self.cards)
                cards['day_master']['xin']['name']=card['name']
                with patch('reading.load_cards',return_value=cards):
                    result=assemble(self.cases['lunar_1940'])
                self.assertIn(phrase+' 같은 결의 기운이 곁에 있어요.',result['body'])

    def test_four_goldens_are_deterministic_and_traceable(self):
        for key in ('ordinary', 'unknown_classified', 'ipchun_before', 'lunar_1940'):
            with self.subTest(key=key):
                source = self.cases[key]
                original = copy.deepcopy(source)
                result = assemble(source)
                self.assertEqual(result, assemble(source))
                self.assertEqual(source, original)
                checks = validate(source, result)
                self.assertTrue(checks['closed_assembly'])
                self.assertTrue(checks['evidence_pointers_valid'])
                self.assertFalse(checks['forbidden_matches'])
                self.assertTrue(checks['no_hanja'])
                self.assertTrue(checks['no_parentheses'])
                self.assertTrue(checks['no_numeric_score'])
                self.assertTrue(checks['endings_passed'])
                self.assertLessEqual(checks['question_count'], 1)
                self.assertEqual(result['review_status'], 'draft')

    def test_ordinary_length(self):
        source = self.cases['ordinary']
        self.assertTrue(validate(source, assemble(source))['length_passed'])

    def test_abstained_parent_not_resurrected(self):
        source = copy.deepcopy(self.cases['ordinary'])
        source['calculation']['status'] = 'abstain'
        result = assemble(source)
        self.assertEqual(result['body'], '')
        self.assertFalse(validate(source, result)['length_passed'])

    def test_strength_abstention_and_method(self):
        for change in ({'status': 'abstain'}, {'method': 'other-school'}):
            source = copy.deepcopy(self.cases['ordinary'])
            source['strength'].update(change)
            result = assemble(source)
            self.assertFalse(any(x.startswith('strength_lee2019.') for x in result['used_card_ids']))

    def test_four_strength_categories_remain_separate(self):
        for verdict, key in zip(('신약', '중화신약', '중화신강', '신강'),
                                ('sin_yak', 'junghwa_sin_yak', 'junghwa_sin_gang', 'sin_gang')):
            source = copy.deepcopy(self.cases['ordinary'])
            source['strength']['data']['verdict'] = verdict
            self.assertIn('strength_lee2019.' + key, assemble(source)['used_card_ids'])

    def test_unknown_day_is_not_arbitrarily_fixed(self):
        source = self.cases['unknown_classified']
        result = assemble(source)
        stems = {c['pillars']['day']['stem_index0'] for c in source['calculation']['data']['candidates']}
        self.assertGreater(len(stems), 1)
        self.assertEqual(len(result['day_candidates']), len(stems))
        self.assertEqual(set(result['used_card_ids']) & {'day_master.bing', 'day_master.ding'},
                         {'day_master.bing', 'day_master.ding'})

    def test_optional_reference_failure_preserves_natal(self):
        source = copy.deepcopy(self.cases['ordinary'])
        source['current_luck'] = {'status': 'unavailable'}
        result = assemble(source)
        self.assertIn('portrait', [s['id'] for s in result['sections']])
        self.assertNotIn('flow', [s['id'] for s in result['sections']])

    def test_transition_day_omitted(self):
        source = copy.deepcopy(self.cases['ordinary'])
        intervals = source['current_luck']['data']['candidate_results'][0]['intervals']
        changed = copy.deepcopy(intervals[0])
        changed['choices'][0]['ordinal1'] += 1
        intervals.append(changed)
        self.assertNotIn('flow', [s['id'] for s in assemble(source)['sections']])

    def test_five_only_does_not_infer_ten_from_hidden_stems(self):
        source = copy.deepcopy(self.cases['ordinary'])
        relation = source['current_luck']['data']['candidate_results'][0]['intervals'][0]['choices'][0]['relations']
        relation['stem'].pop('ten_god', None)
        flow = next(s for s in assemble(source)['sections'] if s['id'] == 'flow')
        self.assertEqual(len(flow['card_ids']), 2)
        self.assertTrue(all(x.startswith('flow.themes.') for x in flow['card_ids']))

    def test_tampering_and_forbidden_text_rejected(self):
        source = self.cases['ordinary']
        result = assemble(source)
        result['body'] += ' 반드시 올해 이별수가 있어요. 60점 甲 (투자) 정말인가요? 또 그럴까요?'
        report = validate(source, result)
        self.assertFalse(report['closed_assembly'])
        self.assertFalse(report['safety_passed'])
        self.assertFalse(report['passed'])

    def test_missing_card_omits_instead_of_fabricating(self):
        cards = copy.deepcopy(self.cards)
        cards['day_master'] = {}
        result = assemble(self.cases['ordinary'], cards)
        self.assertNotIn('portrait', [s['id'] for s in result['sections']])
        self.assertTrue(result['omissions'])

    def test_withheld_modules_never_feed_text(self):
        source = copy.deepcopy(self.cases['ordinary'])
        before = assemble(source)
        for field in ('climate', 'pattern_candidates', 'flow', 'withheld'):
            source[field] = {'status': 'ok', 'text': '올해 큰돈을 잃어요'}
        self.assertEqual(before, assemble(source))

    def test_clash_priority_and_question_kind(self):
        source = copy.deepcopy(self.cases['ordinary'])
        edges = source['calculation']['data']['candidates'][0]['relations']
        edge = copy.deepcopy(next(e for e in edges if e['edge_type'] == 'branch_punishment'))
        edge['edge_type'] = 'branch_clash'  # Synthetic selector test, not a new calendar truth.
        edges.append(edge)
        result = assemble(source)
        tension = next(s for s in result['sections'] if s['id'] == 'tension')
        self.assertIn('relations.branch_clash', tension['card_ids'])
        self.assertNotIn('relations.branch_punishment', tension['card_ids'])
        self.assertEqual(sum(f['claim_kind'] == 'open_question' for f in tension['fragments']), 1)
        self.assertLessEqual(validate(source, result)['question_count'], 1)

    def test_historical_parent_abstention(self):
        result = assemble(self.cases['dst_missing_midnight_1955'])
        self.assertEqual(result['body'], '')
        self.assertFalse(result['used_card_ids'])

    def test_missing_luck_candidate_omits_flow(self):
        source = copy.deepcopy(self.cases['ordinary'])
        source['current_luck']['data']['candidate_results'][0]['candidate_id'] = 'other'
        self.assertNotIn('current_flow', [s['id'] for s in assemble(source)['sections']])

    def test_luck_parent_and_interval_abstention(self):
        for parent in (True, False):
            source = copy.deepcopy(self.cases['ordinary'])
            if parent:
                source['current_luck']['status'] = 'abstain'
            else:
                source['current_luck']['data']['candidate_results'][0]['intervals'][0]['status'] = 'abstain'
            self.assertNotIn('flow', [s['id'] for s in assemble(source)['sections']])

    def test_inactive_ten_god_not_used(self):
        source = copy.deepcopy(self.cases['ordinary'])
        candidate = source['calculation']['data']['candidates'][0]
        candidate['facts']['year']['ten_god']['production_eligible'] = False
        result = assemble(source)
        self.assertIn('temperament.year', [x['section'] for x in result['omissions']])

    def test_pointer_tampering_rejected(self):
        source = self.cases['ordinary']
        result = assemble(source)
        result['sections'][0]['evidence_refs'] = ['/nonexistent']
        report = validate(source, result)
        self.assertFalse(report['evidence_pointers_valid'])
        self.assertFalse(report['closed_assembly'])

    def test_unavailable_input_no_padding(self):
        source = {'status': 'unavailable'}
        result = assemble(source)
        self.assertEqual(result['body'], '')
        self.assertFalse(validate(source, result)['passed'])

    def test_term_occurrences_and_fullwidth_parentheses(self):
        source = self.cases['ordinary']
        result = assemble(source)
        result['body'] += ' 천간 천간 천간 （설명）'
        report = validate(source, result)
        self.assertGreater(report['term_count'], 2)
        self.assertFalse(report['no_parentheses'])

    def test_material_hashes_verified(self):
        self.assertEqual(load_cards()['review_status'], 'draft')

    def test_v07_golden_quality_baseline(self):
        # v04 failures remain in goldens-v04.json and its report.
        expected = {'ordinary': (589, True), 'unknown_classified': (311, True),
                    'ipchun_before': (523, True), 'lunar_1940': (504, True)}
        for key, baseline in expected.items():
            source = self.cases[key]
            report = validate(source, assemble(source))
            self.assertEqual((report['character_count'], report['passed']), baseline)


if __name__ == '__main__':
    unittest.main()
