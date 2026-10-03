"""Approved main-qi lookup: synthetic fixtures, no recalculated ten gods."""
import copy
import unittest
from test_reading import fixtures
from topics import load_topic_cards, select_family
from main_qi import MAIN_STEMS, count_candidate


class MainQiTests(unittest.TestCase):
    def setUp(self):
        self.p = copy.deepcopy(fixtures()['ordinary'])
        self.c = self.p['calculation']['data']['candidates'][0]
        self.mapping = load_topic_cards()['selection']['family_of_ten_god']

    def test_exact_approved_table(self):
        self.assertEqual(MAIN_STEMS, ('gui','ji','jia','yi','wu','bing','ding','ji','geng','xin','wu','ren'))

    def test_seven_and_five_counts(self):
        for excluded, total in ((False, 7), (True, 5)):
            r = count_candidate(self.c, self.mapping, excluded)
            self.assertEqual(sum(r['families'].values()), total)
            self.assertEqual(sum(r['ten_gods'].values()), total)
            self.assertTrue(r['complete'])

    def test_missing_main_excluded_not_guessed(self):
        self.c['facts']['month']['hidden_stems'] = []
        r = count_candidate(self.c, self.mapping)
        self.assertEqual(sum(r['families'].values()), 6)
        self.assertFalse(r['complete'])
        self.assertEqual(r['excluded_branches'][0]['position'], 'month')
        self.assertIsNone(r['main_families']['month'])

    def test_hidden_order_irrelevant(self):
        before = count_candidate(self.c, self.mapping)
        for facts in self.c['facts'].values():
            facts['hidden_stems'].reverse()
        after = count_candidate(self.c, self.mapping)
        self.assertEqual(before['families'], after['families'])

    def test_duplicate_and_pending_main_excluded(self):
        for mode in ('duplicate', 'pending', 'target', 'day'):
            c = copy.deepcopy(self.c)
            main = MAIN_STEMS[c['pillars']['day']['branch_index0']]
            item = next(h for h in c['facts']['day']['hidden_stems'] if h['stem_id'] == main)
            if mode == 'duplicate': c['facts']['day']['hidden_stems'].append(copy.deepcopy(item))
            if mode == 'pending': item['ten_god']['rule_status'] = 'pending'
            if mode == 'target': item['ten_god']['target_stem_id'] = 'wrong'
            if mode == 'day': item['ten_god']['day_stem_id'] = 'wrong'
            self.assertIsNone(count_candidate(c, self.mapping)['main_families']['day'])

    def test_month_breaks_tie_only_among_leaders(self):
        from main_qi import winner
        row = dict(families=dict(peer=2, output=2, wealth=1, power=1, resource=1),
                   main_families={'month':'output'})
        self.assertEqual(winner(row), 'output')
        row['main_families']['month'] = 'wealth'
        self.assertEqual(winner(row), 'peer')

    def test_payload_unchanged_and_basis(self):
        before = copy.deepcopy(self.p)
        r = select_family(self.p, load_topic_cards())
        self.assertEqual(r['basis'], 'stems_and_branch_main')
        self.assertEqual(before, self.p)


if __name__ == '__main__': unittest.main()
