"""v0.2 editor regressions; synthetic fixtures only."""
import copy
import unittest
from reading import assemble, validate
from test_reading import fixtures


class RevisionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = fixtures()

    def test_no_developer_phrases_or_unrelated_closing(self):
        result = assemble(self.cases['ordinary'])
        for phrase in ('현재 흐름의 천간 쪽은', '또 하나의 그림으로는', '이미지로 읽어 볼게요', '짧게 적어 보세요'):
            self.assertNotIn(phrase, result['body'])

    def test_image_full_phrase_only_once(self):
        result = assemble(self.cases['ordinary'])
        self.assertEqual(result['body'].count('당신은 큰 강물이에요.'), 1)

    def test_day_combination_used_only_if_observed(self):
        source = copy.deepcopy(self.cases['ordinary'])
        edges = source['calculation']['data']['candidates'][0]['relations']
        edge = copy.deepcopy(next(e for e in edges if e['edge_type'] == 'visible_stem_combination_candidate'))
        edge['from_node_id'] = 'node:day:stem'
        edge['attributes']['day_master_involved'] = True
        edges.append(edge)
        self.assertIn('relations.stem_combination_day_master', assemble(source)['used_card_ids'])
        edge['support_status'] = 'abstain'
        self.assertNotIn('relations.stem_combination_day_master', assemble(source)['used_card_ids'])

    def test_unknown_groups_and_coverage(self):
        result = assemble(self.cases['unknown_classified'])
        self.assertTrue(result['body'].startswith('태어난 시각에 따라 두 가지 결이 있어요'))
        self.assertEqual(result['mode'], 'day_candidates')
        self.assertEqual(len(result['day_candidates']), 2)
        self.assertEqual(result['day_candidates'][0]['civil_intervals'],
                         [{'start': '00:00:00', 'end_inclusive': '00:44:15.583228'}])
        self.assertTrue(all('civil_coverage_percent' not in g for g in result['day_candidates']))
        self.assertIn('day_master.bing', result['used_card_ids'])
        self.assertIn('day_master.ding', result['used_card_ids'])
        checks = validate(self.cases['unknown_classified'], result)
        self.assertTrue(checks['evidence_pointers_valid'])
        self.assertTrue(checks['passed'])  # v05 simplifies cards, not candidate coverage.

    def test_normal_lower_bound_is_400(self):
        result = assemble(self.cases['ipchun_before'])
        self.assertEqual(validate(self.cases['ipchun_before'], result)['minimum_characters'], 400)

    def test_abstained_parent_stays_abstained_even_with_multiple_days(self):
        source = copy.deepcopy(self.cases['unknown_classified'])
        source['calculation']['status'] = 'abstain'
        result = assemble(source)
        self.assertEqual(result['body'], '')
        self.assertFalse(result.get('day_candidates'))

    def test_coverage_does_not_count_duplicate_interval(self):
        source = copy.deepcopy(self.cases['unknown_classified'])
        interval = source['calculation']['data']['candidates'][0]['intervals'][0]
        source['calculation']['data']['candidates'][0]['intervals'].append(copy.deepcopy(interval))
        result = assemble(source)
        self.assertEqual(result['day_candidates'][0]['civil_intervals'],
                         assemble(self.cases['unknown_classified'])['day_candidates'][0]['civil_intervals'])

    def test_coverage_overlap_abstains_not_probability(self):
        source = copy.deepcopy(self.cases['unknown_classified'])
        candidates = source['calculation']['data']['candidates']
        candidates[1]['intervals'].append(copy.deepcopy(candidates[0]['intervals'][0]))
        result = assemble(source)
        self.assertTrue(all(g['civil_intervals'] == [] for g in result['day_candidates']))
        self.assertTrue(all(g['status'] == 'abstain' for g in result['day_candidates']))
        self.assertNotIn('%', result['body'])

    def test_missing_intervals_cannot_get_percentage(self):
        source = copy.deepcopy(self.cases['unknown_classified'])
        source['calculation']['data']['candidates'][0]['intervals'] = []
        result = assemble(source)
        self.assertTrue(all(g['civil_intervals'] == [] for g in result['day_candidates']))

    def test_wall_clock_gap_is_not_added_to_denominator(self):
        from unknown_reading import civil_coverage
        def member(start, end):
            return [(0, {'intervals': [{'local_start': start, 'local_end_inclusive': end}]})]
        groups = [member('2000-01-01T01:00:00+09:00', '2000-01-01T01:59:59.999999+09:00'),
                  member('2000-01-01T03:00:00+09:00', '2000-01-01T03:59:59.999999+09:00')]
        result = civil_coverage(groups)
        self.assertEqual([x['civil_intervals'][0]['start'] for x in result], ['01:00:00', '03:00:00'])
        self.assertEqual(result[0]['civil_intervals'][0]['end_inclusive'], '01:59:59.999999')

    def test_fake_percentage_and_score_rejected(self):
        source = self.cases['unknown_classified']
        result = assemble(source)
        result['body'] += ' 99.99% 80점'
        checks = validate(source, result)
        self.assertFalse(checks['no_numeric_score'])
        self.assertFalse(checks['closed_assembly'])

    def test_aggregate_strength_is_not_rescored_for_day_groups(self):
        source = copy.deepcopy(self.cases['unknown_classified'])
        source['strength']['status'] = 'abstain'
        result = assemble(source)
        self.assertFalse(any(x.startswith('strength_lee2019.') for x in result['used_card_ids']))
        self.assertEqual(len(result['day_candidates']), 2)

    def test_no_representative_hour_inside_large_group(self):
        result = assemble(self.cases['unknown_classified'])
        for section in result['sections']:
            self.assertFalse(any('/pillars/hour' in ref for ref in section['evidence_refs']))

    def test_combination_claim_needs_real_day_endpoint(self):
        source = copy.deepcopy(self.cases['ordinary'])
        edges = source['calculation']['data']['candidates'][0]['relations']
        next(e for e in edges if e['edge_type'] == 'visible_stem_combination_candidate')['attributes']['day_master_involved'] = True
        self.assertNotIn('relations.stem_combination_day_master', assemble(source)['used_card_ids'])

    def test_equal_luck_themes_keep_two_sources_without_repeating_phrase(self):
        source = copy.deepcopy(self.cases['ordinary'])
        relation = source['current_luck']['data']['candidate_results'][0]['intervals'][0]['choices'][0]['relations']
        relation['stem'].pop('ten_god', None)
        relation['branch']['five_group'] = copy.deepcopy(relation['stem']['five_group'])
        result = assemble(source)
        flow = next(s for s in result['sections'] if s['id'] == 'flow')
        self.assertEqual(len(flow['fragments']), 1)
        self.assertEqual(flow['text'].count('나를 세우는 일이'), 1)
        refs = flow['evidence_refs']
        self.assertTrue(any(r.endswith('/relations/stem') for r in refs))
        self.assertTrue(any(r.endswith('/relations/branch') for r in refs))


if __name__ == '__main__':
    unittest.main()
