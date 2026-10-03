import copy
import unittest
from reading import assemble, load_cards, validate
from test_reading import fixtures


class V03Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = fixtures()

    def test_card_version(self):
        self.assertEqual(load_cards()['version'], '0.3.3')

    def test_element_selection(self):
        for counts, expected in [([3, 2, 1, 1, 1], 'dominant_wood'),
                                 ([0, 2, 2, 2, 2], 'missing_wood'),
                                 ([2, 2, 2, 1, 1], 'balanced')]:
            source = copy.deepcopy(self.cases['ordinary'])
            source['calculation']['data']['candidates'][0]['element_counts'] = dict(zip(['wood', 'fire', 'earth', 'metal', 'water'], counts))
            result = assemble(source)
            selected = [x for x in result['used_card_ids'] if x.startswith('element_balance.')]
            self.assertEqual(selected, ['element_balance.' + expected])

    def test_two_dominant_elements_use_approved_pair(self):
        source = copy.deepcopy(self.cases['ordinary'])
        source['calculation']['data']['candidates'][0]['element_counts'] = dict(zip(['wood', 'fire', 'earth', 'metal', 'water'], [3, 3, 2, 0, 0]))
        self.assertIn('element_balance.pair_wood_fire', assemble(source)['used_card_ids'])

    def test_unknown_uses_card_time_label_not_percentage(self):
        source = self.cases['unknown_classified']
        result = assemble(source)
        self.assertNotIn('%', result['body'])
        self.assertIn('오전 12시부터 12시 44분 무렵 사이에 태어났다면,', result['body'])
        self.assertEqual(validate(source, result)['minimum_characters'], 300)

    def test_clear_closing_and_no_connector(self):
        result = assemble(self.cases['ordinary'])
        self.assertNotIn('그 곁에서는,', result['body'])
        closing = next(s for s in result['sections'] if s['id'] == 'closing')
        self.assertIn('남의 속도 말고 내 속도로 걷는 날', closing['text'])
        self.assertIn('다음 물길', closing['text'])

    def test_missing_counts_do_not_mean_zero(self):
        source = copy.deepcopy(self.cases['ordinary'])
        source['calculation']['data']['candidates'][0]['element_counts'].pop('wood')
        self.assertFalse(any(x.startswith('element_balance.') for x in assemble(source)['used_card_ids']))

    def test_dominant_beats_missing(self):
        source = copy.deepcopy(self.cases['ordinary'])
        source['calculation']['data']['candidates'][0]['element_counts'] = dict(zip(['wood', 'fire', 'earth', 'metal', 'water'], [0, 4, 2, 1, 1]))
        result = assemble(source)
        self.assertIn('element_balance.dominant_fire', result['used_card_ids'])
        self.assertNotIn('element_balance.missing_wood', result['used_card_ids'])

    def test_unsupported_method_no_new_force_inference(self):
        source = copy.deepcopy(self.cases['ordinary'])
        source['calculation']['data']['candidates'][0]['element_method'] = 'weighted_force'
        self.assertFalse(any(x.startswith('element_balance.') for x in assemble(source)['used_card_ids']))

    def test_abstained_parent_does_not_select_balance(self):
        source = copy.deepcopy(self.cases['ordinary'])
        source['calculation']['status'] = 'abstain'
        self.assertFalse(any(x.startswith('element_balance.') for x in assemble(source)['used_card_ids']))

    def test_balance_is_last_and_at_most_one(self):
        for source in self.cases.values():
            result = assemble(source)
            cards = [x for x in result['used_card_ids'] if x.startswith('element_balance.')]
            if result['mode'] == 'common':
                self.assertLessEqual(len(cards), 1)
            else:
                members = [cid for g in result['day_candidates'] for v in g['element_variants']
                           for cid in v['member_candidate_ids']]
                self.assertEqual(len(members), len(set(members)))
            if cards and result['mode'] == 'common':
                temperament = next(s for s in result['sections'] if s['id'] == 'temperament')
                self.assertEqual(temperament['fragments'][-1]['card_ids'], cards)

    def test_disjoint_intervals_not_filled_in(self):
        from unknown_reading import civil_coverage
        member = (0, {'intervals': [
            {'local_start': '2000-01-01T01:00:00+09:00', 'local_end_inclusive': '2000-01-01T01:59:59+09:00'},
            {'local_start': '2000-01-01T03:00:00+09:00', 'local_end_inclusive': '2000-01-01T03:59:59+09:00'}]})
        result = civil_coverage([[member]])
        self.assertEqual(len(result[0]['civil_intervals']), 2)

    def test_time_label_tampering_and_health_rejected(self):
        source = self.cases['unknown_classified']
        result = assemble(source)
        result['body'] = result['body'].replace('오전 12시 44분 무렵', '12:00:00') + ' 건강한 체질이에요.'
        report = validate(source, result)
        self.assertFalse(report['no_numeric_score'])
        self.assertFalse(report['safety_passed'])
        self.assertFalse(report['closed_assembly'])


if __name__ == '__main__':
    unittest.main()
