"""v06 assembly policies; synthetic fixtures, no personal data or engine runs."""
import copy
import unittest
from reading import assemble, load_cards, variant, validate
from test_reading import fixtures


class V06Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = fixtures()
        cls.cards = load_cards()

    def section(self, p, name, cards=None):
        return next(s for s in assemble(p, cards)['sections'] if s['id'] == name)

    def test_card_version(self):
        self.assertEqual(self.cards['version'], '0.3.3')

    def test_punishment_variant_is_deterministic(self):
        for key in ('ordinary', 'ipchun_before', 'lunar_1940'):
            p = self.cases[key]
            selected = variant(self.cards['relations']['branch_punishment']['variants'], p['calculation']['data']['candidates'])
            tension = self.section(p, 'tension')
            self.assertIn(selected['shadow'], tension['text'])
            self.assertIn(selected['turn'], tension['text'])
            self.assertEqual(assemble(p), assemble(copy.deepcopy(p)))
            self.assertTrue(any('.variants.' in x for x in tension['card_ids']))

    def test_clash_variant_retains_question_and_priority(self):
        p = copy.deepcopy(self.cases['ordinary'])
        c = p['calculation']['data']['candidates'][0]
        e = copy.deepcopy(next(x for x in c['relations'] if x['edge_type'] == 'branch_punishment'))
        e['edge_type'] = 'branch_clash'
        c['relations'].append(e)
        selected = variant(self.cards['relations']['branch_clash']['variants'], [c])
        s = self.section(p, 'tension')
        self.assertIn(selected['shadow'], s['text'])
        self.assertIn(selected['turn'], s['text'])
        self.assertIn(self.cards['relations']['branch_clash']['question_option'], s['text'])
        self.assertNotIn('relations.branch_punishment', s['card_ids'])
        self.assertLessEqual(validate(p, assemble(p))['question_count'], 1)

    def test_no_variants_retains_original_fields(self):
        cards = copy.deepcopy(self.cards)
        cards['relations']['branch_punishment'].pop('variants')
        t = self.section(self.cases['ordinary'], 'tension', cards)
        self.assertIn(cards['relations']['branch_punishment']['shadow'], t['text'])
        self.assertFalse(any('.variants.' in x for x in t['card_ids']))

    def test_combination_lead_and_alternate_connector(self):
        t = self.section(self.cases['ipchun_before'], 'temperament')
        self.assertIn('그리고 한번 마음을 준', t['text'])
        self.assertIn('또 흙 기운이', t['text'])
        self.assertEqual(t['text'].count('그리고 '), 1)

    def test_without_combination_keeps_normal_connector(self):
        p = copy.deepcopy(self.cases['ipchun_before'])
        for c in p['calculation']['data']['candidates']:
            c['relations'] = [e for e in c['relations'] if e['edge_type'] != 'visible_stem_combination_candidate']
        t = self.section(p, 'temperament')
        self.assertIn('그리고 흙 기운이', t['text'])
        self.assertNotIn('또 흙 기운이', t['text'])

    def test_flow_theme_precedes_strength(self):
        p = self.cases['ordinary']
        closing = self.section(p, 'closing')
        self.assertIn('closing.practice.peer', closing['card_ids'])
        self.assertFalse(any(x.startswith('closing.practice_by_strength.') for x in closing['card_ids']))

    def test_all_four_strength_practices_preserve_method_gate(self):
        for verdict, key in (('신약', 'sin_yak'), ('중화신약', 'junghwa_sin_yak'),
                             ('중화신강', 'junghwa_sin_gang'), ('신강', 'sin_gang')):
            p = copy.deepcopy(self.cases['lunar_1940'])
            p['strength']['data']['verdict'] = verdict
            closing = self.section(p, 'closing')
            expected = variant(self.cards['closing']['practice_by_strength'][key], p['calculation']['data']['candidates'])
            self.assertEqual(closing['fragments'][0]['text'], expected)
            self.assertIn('closing.practice_by_strength.' + key, closing['card_ids'])
            self.assertIn('/strength/status', closing['evidence_refs'])
            self.assertIn('/strength/method', closing['evidence_refs'])

    def test_unavailable_or_wrong_method_strength_uses_default(self):
        for change in ({'status': 'abstain'}, {'method': 'other-school'}):
            p = copy.deepcopy(self.cases['lunar_1940'])
            p['strength'].update(change)
            closing = self.section(p, 'closing')
            self.assertIn('closing.practice.default', closing['card_ids'])
            self.assertFalse(any(x.startswith('closing.practice_by_strength.') for x in closing['card_ids']))

    def test_missing_strength_practice_falls_back_without_invention(self):
        cards = copy.deepcopy(self.cards)
        cards['closing']['practice_by_strength'].pop('sin_yak')
        self.assertIn('closing.practice.default', self.section(self.cases['lunar_1940'], 'closing', cards)['card_ids'])

    def test_unknown_no_single_day_closing(self):
        r = assemble(self.cases['unknown_classified'])
        self.assertNotIn('closing', [s['id'] for s in r['sections']])
        self.assertTrue(r['body'].endswith(self.cards['uncertainty']['birth_time_unknown']))

    def test_repetition_counts_types_occurrences_and_pairs(self):
        from compare_goldens import repetitions
        cases = [{'fixture': k, 'reading': {'body': '첫째예요. 둘째예요. 셋째예요.'}} for k in ('a', 'b', 'c')]
        result = repetitions(cases)
        self.assertEqual(result['identical_paragraph_types'], 1)
        self.assertEqual(result['identical_paragraph_occurrences'], 3)
        self.assertEqual(result['consecutive_sentence_run_types'], 1)
        self.assertEqual(result['reading_pairs_with_shared_run'], 3)

    def test_variants_cover_supplied_options_and_ignore_unknown_indices(self):
        from reading import relation_variant
        for key in ('branch_clash', 'branch_punishment'):
            card = self.cards['relations'][key]
            for index, expected in enumerate(card['variants']):
                candidates = [{'pillars': {'year': {'stem_index0': index}, 'hour': {'stem_index0': 0}}},
                              {'pillars': {'year': {'stem_index0': index}, 'hour': {'stem_index0': 9}}}]
                selected, ids = relation_variant(card, candidates, 'relations.' + key)
                self.assertEqual(selected['shadow'], expected['shadow'])
                self.assertEqual(selected['turn'], expected['turn'])
                self.assertIn(f'relations.{key}.variants.{index}', ids)

    def test_unknown_body_unchanged_from_v05(self):
        import json
        from pathlib import Path
        old = json.loads(Path(__file__).with_name('goldens-v05.json').read_text(encoding='utf-8'))
        previous = next(c for c in old['cases'] if c['fixture'] == 'unknown_classified')['reading']['body']
        self.assertEqual(assemble(self.cases['unknown_classified'])['body'], previous)

    def test_repetition_partial_run_not_counted_as_whole_paragraph(self):
        from compare_goldens import repetitions
        cases = [{'fixture': 'a', 'reading': {'body': '처음. 하나. 둘. 셋. 넷.'}},
                 {'fixture': 'b', 'reading': {'body': '다름. 하나. 둘. 셋. 넷. 끝.'}}]
        result = repetitions(cases)
        self.assertEqual(result['identical_paragraph_types'], 0)
        self.assertEqual(result['consecutive_sentence_run_types'], 1)
        self.assertEqual(len(result['shared_runs'][0]['sentences']), 4)

    def test_repetition_does_not_join_paragraphs_or_count_single_reading(self):
        from compare_goldens import repetitions
        cases = [{'fixture': k, 'reading': {'body': '하나. 둘.\n\n셋. 넷.'}} for k in ('a', 'b')]
        self.assertEqual(repetitions(cases)['consecutive_sentence_run_types'], 0)
        one = [{'fixture': 'a', 'reading': {'body': '하나. 둘. 셋.\n\n하나. 둘. 셋.'}}]
        self.assertEqual(repetitions(one)['consecutive_sentence_run_types'], 0)


if __name__ == '__main__':
    unittest.main()
