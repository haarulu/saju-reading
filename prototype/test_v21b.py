"""Synthetic v21b topic alternation; no personal input or engine changes."""
import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import run_reading as cli
from flow_topics import load_flow_cards, topic_choice, assemble_flow
from flow_source import build_flows
from kasi_flow import KasiPeriods, FlowUnavailable
from newyear import build_newyear, project_newyear
from topics import check_topic
from test_reading import fixtures

TOPICS=('love','money','work')
REQUEST=dict(reference_date='2026-10-03',birth_time='12:00')


def topic_fragments(flow):
    return [f for f in flow['fragments'] if f['card_id'].startswith('year.topic.')]


def snapshot():
    rows=build_flows(REQUEST,fixtures()['ordinary'],['year','next_year'],TOPICS,None)
    return dict(basis='synthetic_implementation_regression_not_independent_truth',
                version='0.5.2',cases=[dict(year=r['period']['solar_year'],status=r['status'],
                    fragments=topic_fragments(r)) for r in rows])


class V21bTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cli.load_engine(); cls.cards=load_flow_cards(); cls.payload=fixtures()['ordinary']
        cls.periods=KasiPeriods()

    def pair(self,**kwargs):
        return build_flows(REQUEST,self.payload,['year','next_year'],TOPICS,None,self.periods,**kwargs)

    def test_pin_and_all_fifteen_alternates(self):
        self.assertEqual(self.cards['version'],'0.5.2')
        for topic in TOPICS:
            for family,text in self.cards['year']['topic_alt'][topic].items():
                with self.subTest(topic=topic,family=family):
                    first=topic_choice(self.cards,topic,family,2026)
                    previous=dict(year=2026,status='ok',body=first['text'],fragments=[first])
                    actual=topic_choice(self.cards,topic,family,2027,previous)
                    self.assertEqual(actual,dict(card_id=first['card_id']+'.alt',text=text))
                    self.assertTrue(check_topic(text,0,900)['passed'])

    def test_same_family_three_years_alternate(self):
        previous=None
        for year,suffix in zip(range(2026,2030),('','.alt','','.alt')):
            chosen=topic_choice(self.cards,'love','wealth',year,previous)
            self.assertEqual(chosen['card_id'],'year.topic.love.wealth'+suffix)
            previous=dict(year=year,status='ok',fragments=[chosen],body=chosen['text'])

    def test_topics_are_independent_and_different_family_uses_original(self):
        fragments=[topic_choice(self.cards,t,f,2026) for t,f in zip(TOPICS,('wealth','peer','output'))]
        previous=dict(year=2026,status='ok',fragments=fragments,body=' '.join(f['text'] for f in fragments))
        self.assertEqual([topic_choice(self.cards,t,'wealth',2027,previous)['card_id'] for t in TOPICS],
                         ['year.topic.love.wealth.alt','year.topic.money.wealth','year.topic.work.wealth'])

    def test_held_excluded_missing_and_nonadjacent_reset(self):
        first=topic_choice(self.cards,'love','wealth',2026)
        previous=dict(year=2026,status='ok',fragments=[first],body=first['text'])
        for changed in (None,dict(previous,status='abstain'),dict(previous,fragments=[]),
                        dict(previous,body=''),dict(previous,year=2025)):
            self.assertEqual(topic_choice(self.cards,'love','wealth',2027,changed),first)

    def test_pair_actual_flow_and_cli_share_selection(self):
        pair=self.pair()
        self.assertEqual([r['status'] for r in pair],['ok','ok'])
        self.assertEqual(pair[0]['stem_family'],pair[1]['stem_family'])
        self.assertTrue(all(f['card_id'].endswith('.alt') for f in topic_fragments(pair[1])))
        result=cli.evaluate(REQUEST,TOPICS,['year','next_year'],calculate=lambda req:copy.deepcopy(self.payload))
        self.assertEqual(result['code'],0)
        self.assertEqual([topic_fragments(r) for r in result['sections']], [topic_fragments(r) for r in pair])
        for r in pair:
            for f in topic_fragments(r): self.assertIn(f['text'],result['message'])
        alone=build_flows(REQUEST,self.payload,['next_year'],TOPICS,None,self.periods)[0]
        self.assertFalse(any(f['card_id'].endswith('.alt') for f in topic_fragments(alone)))

    def test_held_ipchun_then_valid_year_uses_original(self):
        real=self.periods.inputs
        def inputs(payload,mode,period):
            if mode=='year': raise FlowUnavailable('ipchun_boundary_day')
            return real(payload,mode,period)
        with patch.object(self.periods,'inputs',side_effect=inputs): pair=self.pair()
        self.assertEqual(pair[0]['status'],'abstain')
        self.assertEqual(pair[1]['status'],'ok')
        self.assertFalse(any(f['card_id'].endswith('.alt') for f in topic_fragments(pair[1])))
        actual=build_flows(dict(REQUEST,reference_date='2026-02-04'),self.payload,
                           ['year','next_year'],TOPICS,None,self.periods)
        self.assertTrue(all(r['status']=='abstain' and not r['body'] for r in actual))

    def test_all_existing_checks_apply_to_alt_assembly(self):
        first=self.pair()[0]; period=self.periods.period(REQUEST['reference_date'],'next_year')
        source=self.periods.inputs(self.payload,'next_year',period)
        bad=(('반드시 그래요.','forbidden_passed'),('1점이에요.','no_numeric_score'),
             ('괜찮나요?','questions_passed'),('가'*901,'length_passed'),
             ('가요. 가요. 가요. 가요. 가요.','endings_passed'))
        for text,key in bad:
            cards=copy.deepcopy(self.cards); cards['year']['topic_alt']['love'][first['stem_family']]=text
            with patch('flow_topics.load_flow_cards',return_value=cards):
                actual=assemble_flow(self.payload,'next_year',period,TOPICS,
                                     annual_monthly=source,previous_year=first)
            with self.subTest(key=key):
                self.assertEqual(actual['status'],'abstain'); self.assertEqual(actual['body'],'')
                self.assertFalse(actual['validation'][key])

    def test_newyear_preserves_own_cards_and_shared_summary_alternation(self):
        request=dict(REQUEST,reference_date='2028-10-03')
        result=build_newyear(request,self.payload,periods=self.periods)
        flows=build_flows(request,self.payload,['year','next_year'],TOPICS,None,self.periods)
        self.assertEqual([r['summary_alt'] for r in result['tabs']],[False,True])
        public=project_newyear(result)
        for tab,flow,shown in zip(result['tabs'],flows,public['tabs']):
            self.assertEqual(tab['status'],'ok')
            for key in ('headline','text'):
                text=self.cards['year']['summary'][flow['summary_key']][key+('_alt' if flow['summary_alt'] else '')]
                self.assertIn(text,shown['body'])
            self.assertEqual([s['id'] for s in shown['sections'] if s['id'] in TOPICS],list(TOPICS))

    def test_new_golden_and_no_unapproved_legacy_delta(self):
        from check_flow_goldens import collect
        from check_v16b_goldens import verify_flow,read
        from check_v21b_goldens import restore_original_topics
        self.assertEqual(snapshot(),json.loads(Path(__file__).with_name('goldens-v21b-topics.json').read_text('utf-8')))
        # A non-alt change must still fail the historical golden comparison.
        cases=collect(); cases[0]['draft_body']+=' 허용하지 않은 변경이에요.'
        with self.assertRaises(AssertionError):
            verify_flow(restore_original_topics(cases),read('goldens-v16b-flow.json')['previous_topic_cards'])
