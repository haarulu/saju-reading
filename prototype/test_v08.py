"""Topic selection/checker tests: synthetic charts only."""
import copy
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

import run_reading as cli
from reading import assemble, check_endings
from test_reading import fixtures
from topics import assemble_topic, check_topic, load_topic_cards, select_family


class V08Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = fixtures()
        cls.cards = load_topic_cards()

    def chart(self, groups, unknown=False):
        p = copy.deepcopy(self.sources['ordinary'])
        source = p['calculation']['data']['candidates'][0]
        p['calculation']['data']['candidates'] = []
        ten_ids = dict(peer='bi_jian', output='shi_shen', wealth='pian_cai', power='pian_guan', resource='pian_yin')
        for number, row in enumerate(groups):
            c = copy.deepcopy(source)
            c['candidate_id'] = 'synthetic-' + str(number)
            # Partial fixtures exercise the approved exclusion path, not inferred main qi.
            for facts in c['facts'].values():
                facts['hidden_stems'] = []
            for position, family in zip(('year', 'month', 'hour'), row):
                c['facts'][position]['ten_god']['ten_god_id'] = ten_ids[family]
            p['calculation']['data']['candidates'].append(c)
        if unknown:
            p['strength']['caveats'].append('출생 시각 미상, 후보 범위 판정')
        return p

    def test_hash_gate(self):
        self.assertEqual(self.cards['version'], '0.1.0')
        with patch('topics.TOPIC_HASH', 'wrong'), self.assertRaises(ValueError):
            load_topic_cards()

    def test_excluded_branches_visible_majority_no_day_stem_count(self):
        r = select_family(self.chart([('wealth', 'wealth', 'peer')]), self.cards)
        self.assertEqual(r['family'], 'wealth')
        self.assertEqual(r['basis'], 'stems_and_branch_main')
        self.assertFalse(r['count_details'][0]['complete'])
        self.assertEqual(r['candidate_counts'][0], dict(peer=1, output=0, wealth=2, power=0, resource=0))
        self.assertTrue(all(not v.endswith('/facts/day/ten_god') for v in r['evidence_refs']))

    def test_hidden_stems_never_inferred_as_principal(self):
        p = self.chart([('peer', 'wealth', 'power')])
        before = select_family(p, self.cards)
        for c in p['calculation']['data']['candidates']:
            c['facts']['month']['hidden_stems'] = [{'ten_god': {'ten_god_id': 'pian_guan'}}] * 20
        self.assertEqual(select_family(p, self.cards), before)

    def test_tie_uses_pinned_family_order_without_month_principal(self):
        r = select_family(self.chart([('wealth', 'output', 'resource')]), self.cards)
        self.assertEqual(r['family'], 'output')
        self.assertIsNone(r['count_details'][0]['main_families']['month'])

    def test_unknown_retry_excludes_hour(self):
        p = self.chart([('wealth', 'power', 'wealth'), ('wealth', 'power', 'power')], True)
        r = select_family(p, self.cards)
        self.assertEqual(r['family'], 'wealth')
        self.assertTrue(r['hour_excluded'])
        self.assertEqual([sum(c.values()) for c in r['candidate_counts']], [2, 2])

    def test_unknown_still_disagrees_abstains(self):
        p = self.chart([('wealth', 'wealth', 'peer'), ('resource', 'resource', 'peer')], True)
        self.assertEqual(assemble_topic(p, 'work')['status'], 'abstain')
        self.assertEqual(assemble_topic(p, 'work')['body'], '')

    def test_known_time_disagreement_does_not_drop_hour(self):
        p = self.chart([('wealth', 'power', 'wealth'), ('wealth', 'power', 'power')])
        r = select_family(p, self.cards)
        self.assertEqual(r['status'], 'abstain')
        self.assertFalse(r['hour_excluded'])

    def test_unknown_same_winner_retains_hour(self):
        p = self.chart([('wealth', 'wealth', 'peer'), ('wealth', 'wealth', 'power')], True)
        r = select_family(p, self.cards)
        self.assertEqual(r['family'], 'wealth')
        self.assertFalse(r['hour_excluded'])

    def test_parent_and_missing_data_abstain(self):
        for value in ({'status': 'abstain', 'data': None}, {'status': 'ok', 'data': None}):
            self.assertEqual(select_family({'calculation': value}, self.cards)['status'], 'abstain')

    def test_missing_or_unapproved_ten_god_abstains(self):
        for change in ({'rule_status': 'pending'}, {'production_eligible': False}, {'ten_god_id': 'unrecognized'}):
            p = copy.deepcopy(self.sources['ordinary'])
            p['calculation']['data']['candidates'][0]['facts']['hour']['ten_god'].update(change)
            self.assertEqual(select_family(p, self.cards)['status'], 'abstain')

    def test_day_stem_mismatch_abstains(self):
        p = copy.deepcopy(self.sources['ordinary'])
        p['calculation']['data']['candidates'][0]['facts']['year']['ten_god']['day_stem_id'] = 'wrong'
        self.assertEqual(select_family(p, self.cards)['status'], 'abstain')

    def test_selection_does_not_mutate_engine_output(self):
        p = copy.deepcopy(self.sources['unknown_classified'])
        before = copy.deepcopy(p)
        for topic in self.cards['topics']:
            assemble_topic(p, topic)
        self.assertEqual(p, before)

    def test_all_cards_both_openings_are_safe(self):
        for family in self.cards['cards']:
            for topic in self.cards['topics']:
                for opening in self.cards['topics'][topic]['opening']:
                    c = self.cards['cards'][family][topic]
                    body = ' '.join([opening, c['light'], c['shadow'], c['practice']])
                    self.assertTrue(check_topic(body)['passed'], (family, topic, check_topic(body)))

    def test_checks_reject_forbidden_terms_questions_endings_and_length(self):
        body = assemble_topic(self.sources['ordinary'], 'temperament')['body']
        for suffix in (' 건강', ' 일간 일간 일간', ' 질문?', ' 질문？', ' 맞나요?',
                       ' 똑같아요. 똑같아요. 똑같아요.', ' 다만 다만', ' 01:02:03', ' 甲', ' (추가)'):
            self.assertFalse(check_topic(body + suffix)['passed'], suffix)
        self.assertFalse(check_topic('짧아요.')['passed'])
        self.assertFalse(check_topic('가' * 251)['passed'])
        self.assertEqual(check_topic(body)['endings_passed'], check_endings(body)['endings_passed'])

    def test_cards_only_and_deterministic(self):
        p = self.sources['ordinary']
        r = assemble_topic(p, 'work')
        self.assertEqual(r, assemble_topic(copy.deepcopy(p), 'work'))
        c = self.cards['cards'][r['family']]['work']
        self.assertTrue(any(r['body'] == ' '.join([o, c['light'], c['shadow'], c['practice']])
                            for o in self.cards['topics']['work']['opening']))

    def test_declarative_nayo_is_not_a_question(self):
        c = self.cards['cards']['peer']['work']
        body = ' '.join([self.cards['topics']['work']['opening'][0], c['light'], c['shadow'], c['practice']])
        self.assertIn('힘이 나요.', body)
        self.assertTrue(check_topic(body)['questions_passed'])

    def test_twelve_saved_goldens_match(self):
        saved = json.loads(Path(__file__).with_name('goldens-v09-topics.json').read_text(encoding='utf-8'))['cases']
        self.assertEqual(len(saved), 12)
        self.assertEqual(len({(c['fixture'], c['topic']) for c in saved}), 12)
        for c in saved:
            with self.subTest(fixture=c['fixture'], topic=c['topic']):
                actual = dict(fixture=c['fixture'], **assemble_topic(self.sources[c['fixture']], c['topic']))
                self.assertEqual(c, actual)

    def test_cli_topics_never_forwarded_to_engine(self):
        p = self.sources['ordinary']
        capture = []
        def engine(request):
            capture.append(request)
            return p
        out = io.StringIO()
        with patch.object(cli, 'load_engine', return_value=engine), contextlib.redirect_stdout(out):
            code = cli.main(['--date', '1990-05-17', '--place', '126.978', '--gender', 'male',
                             '--topic', 'temperament', '--topic', 'temperament'])
        self.assertEqual(code, 0)
        self.assertNotIn('topic', capture[0])
        self.assertNotIn('topics', capture[0])
        self.assertTrue(out.getvalue().startswith(assemble(p)['body']))
        self.assertEqual(out.getvalue().count('내 기질 더 깊이'), 1)
        self.assertEqual(out.getvalue().count(self.cards['required_disclaimer']), 1)

    def test_failed_topic_keeps_base_reading(self):
        out = io.StringIO()
        with patch.object(cli, 'load_engine', return_value=lambda _: self.sources['ordinary']), \
                patch('topics.check_topic', return_value={'passed': False}), contextlib.redirect_stdout(out):
            code = cli.main(['--date', '1990-05-17', '--place', '126.978', '--gender', 'male', '--topic', 'temperament'])
        self.assertEqual(code, 0)
        self.assertIn(assemble(self.sources['ordinary'])['body'], out.getvalue())
        self.assertNotIn('내 기질 더 깊이', out.getvalue())


@unittest.skipUnless(os.environ.get('SAJU_ENGINE_PATH'), 'Set SAJU_ENGINE_PATH for topic integration')
class V08EngineTests(unittest.TestCase):
    def test_four_real_engine_runs_with_current_topics(self):
        from test_v07 import arguments
        folder = Path(__file__).resolve().parent
        requests = {}
        for filename in ('MVP-v1.json', 'MVP-historical-v1.json'):
            for case in json.loads((folder / 'fixtures' / filename).read_text(encoding='utf-8'))['cases']:
                requests[case['id']] = case['input']
        base = json.loads((folder / 'goldens-v07.json').read_text(encoding='utf-8'))['cases']
        saved = json.loads((folder / 'goldens-v09-topics.json').read_text(encoding='utf-8'))['cases']
        life = json.loads((folder / 'goldens-v19c-life.json').read_text(encoding='utf-8'))['cases']
        lack = json.loads((folder / 'goldens-v11-lack.json').read_text(encoding='utf-8'))['cases']
        for case in base:
            key = case['fixture']
            with self.subTest(fixture=key):
                run = subprocess.run([sys.executable, '-B', '-s', '-X', 'utf8', str(folder / 'run_reading.py'),
                                      *arguments(requests[key]), '--topic', 'temperament', 'love', 'money', 'work', 'lack'],
                                     capture_output=True, text=True, encoding='utf-8', timeout=240)
                parts = [case['reading']['body']]
                parts += [c['label'] + '\n' + c['body'] for c in saved if c['fixture'] == key
                          and c['topic']=='temperament' and c['status'] == 'ok']
                parts += [c['label'] + '\n' + c['body'] for c in life if c['fixture']==key and c['status']=='ok']
                parts += [c['label'] + '\n' + c['body'] for c in lack if c['fixture']==key and c['status']=='ok']
                parts += [case['reading']['disclaimer']]
                self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
                self.assertEqual(run.stderr, '')
                self.assertEqual(run.stdout, '\n\n'.join(parts) + '\n')


if __name__ == '__main__':
    unittest.main()
