"""v04 card-contract regressions; synthetic engine fixtures only."""
import copy
import re
import unittest
from reading import assemble, load_cards, select_element_balance, validate
from test_reading import fixtures


class V04Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = fixtures()

    def test_card_pin_and_version(self):
        self.assertEqual(load_cards()['version'], '0.3.3')

    def test_multiple_dominant_largest_and_tie(self):
        for counts, expected in [([4, 3, 1, 0, 0], 'dominant_wood'),
                                 ([3, 4, 1, 0, 0], 'dominant_fire'),
                                 ([3, 3, 2, 0, 0], 'pair_wood_fire')]:
            c = copy.deepcopy(self.cases['ordinary']['calculation']['data']['candidates'][0])
            c['element_counts'] = dict(zip(('wood', 'fire', 'earth', 'metal', 'water'), counts))
            self.assertEqual(select_element_balance([c], load_cards())[0], expected)

    def test_portrait_and_flow_are_card_templates(self):
        r = assemble(self.cases['ordinary'])
        p = r['sections'][0]['text']
        self.assertIn('볕이 무르익는 여름', p)
        self.assertIn('당신은 큰 강물이에요.', p)
        flow = next(s for s in r['sections'] if s['id'] == 'flow')
        self.assertIn('10년을 지나고 있어요.', flow['text'])
        self.assertTrue(all(x.startswith('flow.themes.') for x in flow['card_ids']))

    def test_minute_labels_approximate_shared_boundary(self):
        r = assemble(self.cases['unknown_classified'])
        self.assertIn('오전 12시부터 12시 44분 무렵 사이에 태어났다면,', r['body'])
        self.assertNotRegex(r['body'], r'\d+:\d+:\d+')
        self.assertNotIn('%', r['body'])

    def test_unknown_differing_balance_omitted_by_v05(self):
        r = assemble(self.cases['unknown_classified'])
        variants = [v for g in r['day_candidates'] for v in g['element_variants']]
        self.assertEqual(variants, [])
        self.assertFalse(any(c.startswith('element_balance.') for c in r['used_card_ids']))

    def test_checker_additions_independently_reported(self):
        p = self.cases['ordinary']
        for suffix, key in [(' 사람이에요. 사람이에요. 사람이에요.', 'endings_passed'),
                            (' 다만 다만', 'daman_passed'), (' 12:34:56', 'minute_time_passed'),
                            (' 정말? 왜?', 'questions_passed'), (' 그 곁에서는,', 'connector_passed')]:
            r = assemble(p)
            r['body'] += suffix
            self.assertFalse(validate(p, r)[key])

    def test_disclaimer_tampering_fails(self):
        p = self.cases['ordinary']
        r = assemble(p)
        r['disclaimer'] = ''
        self.assertFalse(validate(p, r)['disclaimer_passed'])

    def test_variant_index_uses_known_indices_not_hash_or_random(self):
        p = self.cases['ordinary']
        r = assemble(p)
        indices = [v[k] for v in p['calculation']['data']['candidates'][0]['pillars'].values()
                   for k in ('stem_index0', 'branch_index0')]
        card = load_cards()['day_master']['ren']
        closing = next(s for s in r['sections'] if s['id'] == 'closing')
        self.assertTrue(closing['text'].endswith(card['closing_echo'][sum(indices) % 2]))
        self.assertEqual(r, assemble(copy.deepcopy(p)))

    def test_length_removals_order_and_no_padding(self):
        p = self.cases['ordinary']
        cards = copy.deepcopy(load_cards())
        cards['element_balance']['dominant_fire']['shadow'] += ' 긴 문장.' * 120
        r = assemble(p, cards)
        self.assertEqual(r['length_edits'][0]['rule'], 'element_balance.shadow')
        self.assertLessEqual(len(r['body']), 800)

    def test_temperament_card_order(self):
        r = assemble(self.cases['ordinary'])
        t = next(s for s in r['sections'] if s['id'] == 'temperament')
        ids = [f['template_id'] for f in t['fragments']]
        self.assertLess(ids.index('ten_first_v04'), ids.index('ten_second_v04'))
        self.assertLess(ids.index('ten_second_v04'), ids.index('strength_text_v04'))
        self.assertTrue(ids[-1].startswith('element_balance'))

    def test_all_ten_pair_cards_and_order(self):
        order = ('wood', 'fire', 'earth', 'metal', 'water')
        cards = load_cards()
        c = copy.deepcopy(self.cases['ordinary']['calculation']['data']['candidates'][0])
        for a in range(5):
            for b in range(a + 1, 5):
                counts = [0] * 5
                counts[a] = counts[b] = 3
                counts[next(i for i in range(5) if i not in (a, b))] = 2
                c['element_counts'] = dict(zip(order, counts))
                self.assertEqual(select_element_balance([c], cards)[0], f'pair_{order[a]}_{order[b]}')

    def test_all_three_length_steps_in_order(self):
        p = copy.deepcopy(self.cases['ordinary'])
        edges = p['calculation']['data']['candidates'][0]['relations']
        edge = copy.deepcopy(next(e for e in edges if e['edge_type'] == 'visible_stem_combination_candidate'))
        edge['from_node_id'] = 'node:day:stem'
        edge['attributes']['day_master_involved'] = True
        edges.append(edge)
        cards = copy.deepcopy(load_cards())
        cards['element_balance']['dominant_fire']['shadow'] += '가' * 800
        cards['relations']['stem_combination_day_master']['light'] = '가' * 800 + '.'
        cards['strength_lee2019']['sin_yak']['text'] = '힘의 결을 살펴봐요. ' + '가' * 800 + '.'
        r = assemble(p, cards)
        self.assertEqual([e['rule'] for e in r['length_edits']],
                         ['element_balance.shadow', 'combination_sentence', 'strength.second_sentence'])
        self.assertNotIn('relations.stem_combination_day_master', r['used_card_ids'])
        self.assertLessEqual(len(r['body']), 800)
        self.assertTrue(validate(p, r, cards)['closed_assembly'])

    def test_unknown_layout_keeps_all_candidate_members(self):
        p = self.cases['unknown_classified']
        r = assemble(p)
        self.assertLessEqual(len(r['body']), 800)
        self.assertTrue(validate(p, r)['length_passed'])
        shown = [cid for g in r['day_candidates'] for cid in g['member_candidate_ids']]
        self.assertEqual(sorted(shown), sorted(c['candidate_id'] for c in p['calculation']['data']['candidates']))

    def test_same_day_unknown_varying_balance_stays_common_v05(self):
        p = copy.deepcopy(self.cases['unknown_classified'])
        p['calculation']['data']['candidates'] = p['calculation']['data']['candidates'][1:]
        r = assemble(p)
        self.assertEqual(r['mode'], 'common')
        self.assertNotIn('day_candidates', r)
        self.assertFalse(any(c.startswith('element_balance.') for c in r['used_card_ids']))

    def test_unknown_noon_zero_minute_and_floor(self):
        p = copy.deepcopy(self.cases['unknown_classified'])
        c = p['calculation']['data']['candidates'][:2]
        p['calculation']['data']['candidates'] = c
        c[0]['intervals'] = [{'local_start': '1990-03-03T00:00:00+09:00',
                             'local_end_inclusive': '1990-03-03T12:00:59+09:00'}]
        c[1]['intervals'] = [{'local_start': '1990-03-03T12:00:59.000001+09:00',
                             'local_end_inclusive': '1990-03-03T23:59:59+09:00'}]
        body = assemble(p)['body']
        self.assertIn('오후 12시 무렵', body)
        self.assertNotIn('0분', body)
        self.assertNotRegex(body, r'\d+:\d+:\d+')

    def test_llm_disabled_without_reading_keys(self):
        import json
        from pathlib import Path
        cfg = json.loads(Path(__file__).with_name('llm-config.json').read_text(encoding='utf-8'))
        self.assertFalse(cfg['enabled'])
        self.assertEqual(cfg['implementation_status'], 'disabled_by_user_v06')


if __name__ == '__main__':
    unittest.main()
