"""Synthetic displayed-year alternation and local transition-bound contracts."""
import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import flow_topics
import report
import run_reading as cli
from flow_source import build_flows
from kasi_flow import KasiPeriods, FlowUnavailable
from test_reading import fixtures
from test_v15 import item


class V15cTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cli.load_engine(); cls.periods=KasiPeriods(); cls.payload=fixtures()['ordinary']
        root=Path(__file__).parents[1]/'cards'
        cls.flow=json.loads((root/'flow-cards-draft-v0.1.json').read_text('utf-8'))
        cls.cards=json.loads((root/'report-cards-draft-v0.1.json').read_text('utf-8'))

    def build(self):
        return report.build_report(dict(reference_date='2026-10-03',birth_time='12:00'),
                                   copy.deepcopy(self.payload),periods=self.periods)

    def test_pins_and_versions(self):
        self.assertEqual(flow_topics.load_flow_cards()['version'],'0.5.0')
        self.assertEqual(report.load_report_cards()['version'],'0.3.2')

    def test_two_three_four_consecutive_years_alternate(self):
        previous=None
        for year,alt in zip(range(2026,2030),(False,True,False,True)):
            selected=flow_topics.summary_choice(self.flow,'peer|peer',year,previous)
            self.assertEqual(selected['summary_alt'],alt)
            self.assertEqual(selected['headline'],self.flow['year']['summary']['peer|peer']['headline_alt' if alt else 'headline'])
            previous=dict(year=year,status='ok',summary_key='peer|peer',summary_alt=alt)

    def test_held_missing_nonadjacent_or_different_key_resets(self):
        for previous in (None,dict(year=2025,status='abstain',summary_key='peer|peer'),
                         dict(year=2024,status='ok',summary_key='peer|peer'),
                         dict(year=2025,status='ok',summary_key='power|power')):
            self.assertFalse(flow_topics.summary_choice(self.flow,'peer|peer',2026,previous)['summary_alt'])

    def test_flow_pair_alt_only_when_current_year_is_shown(self):
        # 2028/2029 share power|resource for the ordinary synthetic day master.
        req=dict(reference_date='2028-10-03')
        pair=build_flows(req,self.payload,['year','next_year'],[],None,periods=self.periods)
        self.assertEqual([r['status'] for r in pair],['ok','ok'])
        self.assertEqual(pair[0]['summary_key'],pair[1]['summary_key'])
        self.assertEqual([r['summary_alt'] for r in pair],[False,True])
        alone=build_flows(req,self.payload,['next_year'],[],None,periods=self.periods)
        self.assertFalse(alone[0]['summary_alt'])
        reverse=build_flows(req,self.payload,['next_year','year'],[],None,periods=self.periods)
        self.assertEqual([r['mode'] for r in reverse],['next_year','year'])
        self.assertEqual([r['summary_alt'] for r in reverse],[True,False])
        self.assertIn('.headline_alt',pair[1]['fragments'][0]['card_id'])

    def test_held_current_year_does_not_trigger_next_alt(self):
        real=self.periods.inputs
        def inputs(payload,mode,period):
            if mode=='year': raise FlowUnavailable('period_source_unavailable')
            return real(payload,mode,period)
        with patch.object(self.periods,'inputs',side_effect=inputs):
            rows=build_flows(dict(reference_date='2028-10-03'),self.payload,['year','next_year'],[],None,periods=self.periods)
        self.assertEqual(rows[0]['status'],'abstain')
        self.assertFalse(rows[1]['summary_alt'])

    def test_report_general_and_subject_headlines_follow_adjacent_display(self):
        r=self.build(); years=item(r,'years')['entries']; selected={e['year']:e for e in years}
        self.assertFalse(selected[2028]['summary_alt']); self.assertTrue(selected[2029]['summary_alt'])
        self.assertTrue(selected[2035]['summary_alt'])
        for key,tag in report.TIMELINE_ITEMS.items():
            section=item(r,key)
            if section['status']!='ok': continue
            previous=None
            for ordinal,e in enumerate(section['entries'],1):
                source=next(y for y in r['metadata']['timeline']['years'] if y['year']==e['year'])
                expected=flow_topics.summary_choice(self.flow,source['summary_key'],e['year'],previous)
                self.assertEqual(e['heading'],f"**{e['year']}년 · {expected['headline']}**")
                if tag:
                    card=self.cards['timeline']['tags'][tag]; suffix='_alt' if ordinal%2==0 else ''
                    self.assertEqual(e['shows'],card['shows'+suffix]); self.assertEqual(e['check'],card['check'+suffix])
                    match=next(t for t in source['tags'] if t['id']==tag)
                    self.assertEqual(e['why'],match['why'])
                previous=dict(year=e['year'],status='ok',summary_key=source['summary_key'],summary_alt=expected['summary_alt'])

    def test_report_omitted_year_resets_alt(self):
        real=self.periods.inputs
        def inputs(payload,mode,period):
            if period['solar_year']==2028: raise FlowUnavailable('period_source_unavailable')
            return real(payload,mode,period)
        with patch.object(self.periods,'inputs',side_effect=inputs): r=self.build()
        e=next(y for y in item(r,'years')['entries'] if y['year']==2029)
        self.assertFalse(e['summary_alt'])
        self.assertIn(self.flow['year']['summary']['power|resource']['headline'],e['heading'])

    def test_subject_ordinal_and_calendar_gap_are_independent(self):
        previous=dict(year=2028,status='ok',summary_key='power|resource',summary_alt=False)
        summary=flow_topics.summary_choice(self.flow,'power|resource',2030,previous)
        self.assertFalse(summary['summary_alt'])
        tag=dict(id='serious_relationship',why=self.cards['timeline']['tags']['serious_relationship']['why']['stem_family_power'])
        for ordinal in (1,2,3,4):
            e=report.topic_entry(2030,summary,tag,ordinal,self.cards)
            suffix='_alt' if ordinal%2==0 else ''
            self.assertEqual(e['shows'],self.cards['timeline']['tags'][tag['id']]['shows'+suffix])
            self.assertEqual(e['why'],tag['why'])

    def test_start_month_local_bounds_not_utc(self):
        cases=[('2026-03-01T00:01:00+09:00','2026-03-31T23:59:00+09:00','2026년 3월 무렵'),
               ('2026-03-31T23:59:00+09:00','2026-04-01T00:01:00+09:00','2026년 3~4월 무렵'),
               ('2026-12-31T23:59:00+09:00','2027-01-01T00:01:00+09:00','2026~2027년 무렵')]
        for lower,upper,expected in cases:
            bounds=dict(display_lower=dict(local=lower),display_upper=dict(local=upper))
            self.assertEqual(report.start_label(bounds,self.cards),expected)
        for bounds in (None,{},dict(display_lower=dict(local='PRIVATE'),display_upper=dict(local='PRIVATE')),
                       dict(display_lower=dict(local='2026-03-01T00:00:00'),display_upper=dict(local='2026-03-02T00:00:00'))):
            self.assertEqual(report.start_label(bounds,self.cards),'판단 보류')

    def test_daeun_projection_and_checker_use_actual_bound(self):
        r=self.build(); table=item(r,'daeun_all'); public=item(report.project_report(r),'daeun_all')
        self.assertEqual(table['table_columns'][2],'시작하는 때')
        self.assertEqual(public['rows'][0]['start_time'],'1996년 12월 무렵')
        for row,shown in zip(table['rows'],public['rows']):
            self.assertEqual(shown['start_time'],report.start_label(row['start_bounds'],self.cards))
            self.assertNotIn('start_age',shown); self.assertNotIn('end_year',shown)
        bad=copy.deepcopy(r); item(bad,'daeun_all')['rows'][0]['start_time']='1900년 1월 무렵'
        self.assertFalse(report.check_report(bad)['passed'])

    def test_checker_rejects_wrong_alt_and_topic_parity(self):
        r=self.build()
        for key in ('years','serious_years'):
            bad=copy.deepcopy(r); target=item(bad,key); entry=target['entries'][1]
            old=entry['body']; entry['body']=entry['body'].replace(entry['heading'],'**2029년 · 잘못 고른 제목**')
            target['body']=target['body'].replace(old,entry['body'])
            self.assertFalse(report.check_report(bad)['passed'])
        bad=copy.deepcopy(r); target=item(bad,'strength_years'); entry=target['entries'][1]
        old=entry['body']; entry['body']=entry['body'].replace(entry['shows'],self.cards['timeline']['tags']['strength_use']['shows'])
        target['body']=target['body'].replace(old,entry['body'])
        self.assertFalse(report.check_report(bad)['passed'])


if __name__=='__main__': unittest.main()
