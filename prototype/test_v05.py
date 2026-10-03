"""v05 policy regressions. Synthetic fixtures only; no engine execution."""
import copy
import unittest

from reading import assemble, load_cards, validate
from test_reading import fixtures


class V05Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = fixtures()

    def ending_check(self, body):
        p = self.cases['ordinary']
        r = assemble(p)
        r['body'] = body
        return validate(p, r)['endings_passed']

    def test_version(self):
        self.assertEqual(load_cards()['version'], '0.3.3')

    def test_common_endings_seven_pass_eight_fail(self):
        for word in ('있어요', '있죠', '커요', '이에요', '해요', '줘요', '돼요', '나요'):
            separators = [f'구분{i}.' for i in range(8)]
            seven = ' '.join(f'빛이 {word}. {s}' for s in separators[:7])
            eight = seven + f' 빛이 {word}. {separators[7]}'
            self.assertTrue(self.ending_check(seven), word)
            self.assertFalse(self.ending_check(eight), word)

    def test_three_consecutive_common_endings_fail(self):
        self.assertFalse(self.ending_check('빛이 있어요. 결이 있어요. 길이 있어요.'))
        self.assertTrue(self.ending_check('빛이 있어요. 결이 있어요. 쉬어 가요. 길이 있어요.'))

    def test_other_final_word_two_pass_three_fail(self):
        self.assertTrue(self.ending_check('함께 걸어요. 천천히 쉬어요. 다시 걸어요.'))
        self.assertFalse(self.ending_check('함께 걸어요. 천천히 쉬어요. 다시 걸어요. 빛나요. 또 걸어요.'))
        self.assertTrue(self.ending_check('산이에요. 나무이에요. 강물이에요.'))

    def test_unknown_only_portraits_in_day_sections(self):
        r = assemble(self.cases['unknown_classified'])
        self.assertNotIn('또는', r['body'])
        self.assertEqual(r['body'].count('사이에 태어났다면,'), 2)
        self.assertNotIn('오전 12시부터 오전', r['body'])
        self.assertFalse(any(cid.startswith('element_balance.') for cid in r['used_card_ids']))
        for s in r['sections']:
            if s['id'].startswith('day_'):
                self.assertFalse(any(cid.startswith('ten_god.') for cid in s['card_ids']))
        self.assertTrue(r['body'].endswith(load_cards()['uncertainty']['birth_time_unknown']))
        self.assertEqual(validate(self.cases['unknown_classified'], r)['minimum_characters'], 300)

    def test_same_day_unknown_is_not_split_for_element_difference(self):
        p = copy.deepcopy(self.cases['unknown_classified'])
        p['calculation']['data']['candidates'] = p['calculation']['data']['candidates'][1:]
        r = assemble(p)
        self.assertEqual(r['mode'], 'common')
        self.assertNotIn('day_candidates', r)
        self.assertEqual(validate(p, r)['minimum_characters'], 300)
        self.assertFalse(any(f['template_id'] == 'ten_second_v04' for s in r['sections'] for f in s['fragments']))

    def test_historical_same_element_intro(self):
        body = assemble(self.cases['lunar_1940'])['body']
        self.assertIn('보석과 같은 결의 기운이 곁에 있어요.', body)
        self.assertNotIn('쇠 기운이 보석 곁에', body)

    def test_second_same_element_intro(self):
        p = copy.deepcopy(self.cases['lunar_1940'])
        c = p['calculation']['data']['candidates'][0]
        c['facts']['month']['ten_god'] = copy.deepcopy(c['facts']['year']['ten_god'])
        self.assertIn('같은 결의 기운도 곁에 있어요.', assemble(p)['body'])

    def test_common_tension_only_when_all_candidates_agree(self):
        p = copy.deepcopy(self.cases['unknown_classified'])
        edge = copy.deepcopy(next(e for e in self.cases['ordinary']['calculation']['data']['candidates'][0]['relations']
                                  if e['edge_type'] == 'branch_punishment'))
        for c in p['calculation']['data']['candidates']:
            c['relations'] = [copy.deepcopy(edge)]
        r = assemble(p)
        self.assertEqual(sum(s['id'] == 'tension' for s in r['sections']), 1)
        p['calculation']['data']['candidates'][0]['relations'] = []
        self.assertFalse(any(s['id'] == 'tension' for s in assemble(p)['sections']))

    def shared_flow_payload(self):
        from reading import STEMS
        p = copy.deepcopy(self.cases['unknown_classified'])
        luck = copy.deepcopy(self.cases['ordinary']['current_luck'])
        template = luck['data']['candidate_results'][0]
        results = []
        for c in p['calculation']['data']['candidates']:
            r = copy.deepcopy(template)
            r['candidate_id'] = c['candidate_id']
            day = STEMS[c['pillars']['day']['stem_index0']]
            for interval in r['intervals']:
                relations = interval['choices'][0]['relations']
                relations['day_stem_id'] = day
                # Five-group themes agree, while more specific facts can differ.
                relations['stem']['ten_god'] = {'synthetic_variant': day}
            results.append(r)
        luck['data']['candidate_results'] = results
        p['current_luck'] = luck
        return p

    def test_unknown_common_flow_once_and_all_pointers(self):
        p = self.shared_flow_payload()
        r = assemble(p)
        flow = [s for s in r['sections'] if s['id'] == 'flow']
        self.assertEqual(len(flow), 1)
        self.assertTrue(all(cid.startswith('flow.themes.') for cid in flow[0]['card_ids']))
        for i in range(len(p['calculation']['data']['candidates'])):
            self.assertTrue(any(f'/candidate_results/{i}/' in ref for ref in flow[0]['evidence_refs']))
        self.assertTrue(validate(p, r)['evidence_pointers_valid'])

    def test_unknown_noncommon_flow_not_borrowed(self):
        p = self.shared_flow_payload()
        relation = p['current_luck']['data']['candidate_results'][0]['intervals'][0]['choices'][0]['relations']
        relation['stem']['five_group']['code'] = 'different'
        self.assertNotIn('flow', [s['id'] for s in assemble(p)['sections']])

    def test_unknown_flow_wrong_day_or_parent_abstention_not_promoted(self):
        for wrong_day in (True, False):
            p = self.shared_flow_payload()
            if wrong_day:
                p['current_luck']['data']['candidate_results'][0]['intervals'][0]['choices'][0]['relations']['day_stem_id'] = 'xin'
            else:
                p['current_luck']['status'] = 'abstain'
            self.assertNotIn('flow', [s['id'] for s in assemble(p)['sections']])

    def test_unknown_common_balance_once(self):
        p = copy.deepcopy(self.cases['unknown_classified'])
        counts = copy.deepcopy(p['calculation']['data']['candidates'][0]['element_counts'])
        for c in p['calculation']['data']['candidates']:
            c['element_counts'] = copy.deepcopy(counts)
        r = assemble(p)
        self.assertEqual([cid for cid in r['used_card_ids'] if cid.startswith('element_balance.')], ['element_balance.balanced'])
        self.assertEqual(r['body'].count(load_cards()['element_balance']['balanced']['light']), 1)

    def test_unknown_shortfall_not_padded(self):
        p = copy.deepcopy(self.cases['unknown_classified'])
        p['strength']['status'] = 'abstain'
        r = assemble(p)
        self.assertLess(len(r['body']), 300)
        self.assertFalse(validate(p, r)['length_passed'])
        self.assertEqual(r['length_status'], 'outside_budget')

    def test_unknown_length_limits(self):
        p = self.cases['unknown_classified']
        for length, expected in ((299, False), (300, True), (800, True), (801, False)):
            r = assemble(p)
            r['body'] = '가' * length
            check = validate(p, r)
            self.assertEqual(check['length_passed'], expected)
            self.assertFalse(check['closed_assembly'])

    def test_disjoint_portraits_have_separate_labels_not_bridged(self):
        p = copy.deepcopy(self.cases['unknown_classified'])
        members = p['calculation']['data']['candidates'][:2]
        p['calculation']['data']['candidates'] = members
        members[0]['intervals'] = [
            {'local_start': '1990-03-03T00:00:00+09:00', 'local_end_inclusive': '1990-03-03T00:09:59+09:00'},
            {'local_start': '1990-03-03T02:00:00+09:00', 'local_end_inclusive': '1990-03-03T02:09:59+09:00'}]
        members[1]['intervals'] = [
            {'local_start': '1990-03-03T01:00:00+09:00', 'local_end_inclusive': '1990-03-03T01:59:59+09:00'}]
        r = assemble(p)
        self.assertEqual(len(r['day_candidates'][0]['civil_intervals']), 2)
        self.assertEqual(r['body'].count('사이에 태어났다면,'), 3)
        self.assertNotIn('또는', r['body'])
        self.assertNotIn('오전 12시부터 2시 9분', r['body'])


if __name__ == '__main__':
    unittest.main()
