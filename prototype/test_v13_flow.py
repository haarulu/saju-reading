"""Synthetic flow-contract regressions; no personal inputs."""
import copy
import contextlib
import io
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch
from test_reading import fixtures
from flow_topics import load_flow_cards, assemble_flow, check_flow
from flow_source import build_flows


class FlowTests(unittest.TestCase):
    def setUp(self):
        self.p=copy.deepcopy(fixtures()['ordinary'])
        self.period=dict(start='1999-02-04T15:00:00+09:00',end_exclusive='2000-02-04T15:00:00+09:00',
                         solar_year=1999,reference_date='2000-01-01')

    def test_hash_pin(self):
        self.assertEqual(load_flow_cards()['version'],'0.4.3')
        self.assertEqual(load_flow_cards()['assembly']['length'],
                         'year_general 본문(제목 제외) 80~450자, 주제 포함 최대 650자, month 50~250자')
        with patch('flow_topics.FLOW_HASH','wrong'),self.assertRaises(ValueError): load_flow_cards()

    def test_month_ignores_topics(self):
        a=assemble_flow(self.p,'month',self.period,['love','money','work'])
        b=assemble_flow(self.p,'month',self.period)
        self.assertEqual(a['body'],b['body'])
        self.assertEqual(a['ignored_topics'],['love','money','work'])
        self.assertFalse(any('.topic.' in f['card_id'] for f in a['fragments']))

    def test_engine_abstention_never_rendered(self):
        for key in ('calculation','flow','reference_observations'):
            p=copy.deepcopy(self.p)
            p[key]['status']='abstain'
            r=assemble_flow(p,'year',self.period)
            self.assertEqual(r['status'],'abstain')
            self.assertEqual(r['body'],'')

    def test_engine_ten_gods_not_recalculated(self):
        p=copy.deepcopy(self.p)
        for row in p['flow']['data']['candidate_results']:
            row['relations']['annual']['branch']['hidden_stems']=[]
        r=assemble_flow(p,'year',self.period)
        self.assertEqual(r['status'],'abstain')
        self.assertIn('missing_or_unapproved_ten_god',r['reasons'])

    def test_unknown_or_missing_reference_candidate_abstains(self):
        self.p['flow']['data']['candidate_results'][0]['reference_candidate_id']='missing'
        self.assertEqual(assemble_flow(self.p,'year',self.period)['body'],'')

    def test_unapproved_ten_god_and_wrong_day_abstain(self):
        for change in ({'rule_status':'disabled'}, {'day_stem_id':'jia'}, {'target_stem_id':'bing'}):
            p=copy.deepcopy(self.p)
            p['flow']['data']['candidate_results'][0]['relations']['annual']['stem']['ten_god'].update(change)
            self.assertEqual(assemble_flow(p,'year',self.period)['body'],'')

    def test_disagreeing_period_and_duplicate_coverage_abstain(self):
        p=copy.deepcopy(self.p)
        p['flow']['data']['candidate_results']*=2
        self.assertEqual(assemble_flow(p,'year',self.period)['reasons'],['candidate_coverage_mismatch'])
        p=copy.deepcopy(self.p)
        p['flow']['data']['candidate_results'][0]['pillars']['year']['stem_index0']=0
        self.assertEqual(assemble_flow(p,'year',self.period)['reasons'],['reference_pillar_mismatch'])

    def test_missing_observation_never_fabricates_absence(self):
        self.p['reference_observations']['data']['candidates'][0]['observations']=[]
        self.assertIn('missing_or_duplicate_relation_observations',assemble_flow(self.p,'year',self.period)['reasons'])

    def test_relation_priority_and_year_month_caps(self):
        for ref in self.p['reference_observations']['data']['candidates']:
            for o in ref['observations']:
                o['stem_combination_candidate']=True
                o['branch_six_combination_candidate']=True
                o['branch_relations']['relations']=[{'relation':'clash'}]
        for mode,expected in [('year',['stem_combines_day_master','clash_day_branch']),
                              ('month',['stem_combines_day_master'])]:
            r=assemble_flow(self.p,mode,self.period)
            self.assertEqual([x['kind'] for x in r['selected_relations']],expected)

    def test_noncommon_hour_clash_is_not_used(self):
        p=self.p
        for ref in p['reference_observations']['data']['candidates']:
            for o in ref['observations']:
                o['stem_combination_candidate']=False
                o['branch_six_combination_candidate']=False
                o['branch_relations']['relations']=[]
        ref=p['reference_observations']['data']['candidates'][0]
        for o in ref['observations']:
            if o['reference_pillar']=='year' and o['natal_pillar']=='hour':
                o['branch_relations']['relations']=[{'relation':'clash'}]
        r=assemble_flow(p,'year',self.period)
        self.assertNotIn('clash_other',[x['kind'] for x in r['selected_relations']])

    def test_three_combination_requires_three_distinct_members(self):
        # Existing annual branch is mao; supply its other two members in a synthetic topology.
        for c in self.p['calculation']['data']['candidates']:
            c['pillars']['year']['branch_index0']=11
            c['pillars']['month']['branch_index0']=7
        for ref in self.p['reference_observations']['data']['candidates']:
            for o in ref['observations']:
                o['stem_combination_candidate']=False
                o['branch_six_combination_candidate']=False
                o['branch_relations']['relations']=[]
        r=assemble_flow(self.p,'year',self.period)
        self.assertEqual([x['kind'] for x in r['selected_relations']],['three_combination_complete'])
        for c in self.p['calculation']['data']['candidates']:
            c['pillars']['month']['branch_index0']=11
        r=assemble_flow(self.p,'year',self.period)
        self.assertFalse(r['selected_relations'])
        self.assertNotIn('눈여겨볼 점',r['draft_body'])

    def test_self_punishment_is_not_requested_three_punishment_pair(self):
        for ref in self.p['reference_observations']['data']['candidates']:
            for o in ref['observations']:
                o['stem_combination_candidate']=False
                o['branch_six_combination_candidate']=False
                o['branch_relations'].update(left_branch_id='wu',right_branch_id='wu',relations=[{'relation':'punishment'}])
        self.assertNotIn('punishment_day_branch',[x['kind'] for x in assemble_flow(self.p,'year',self.period)['selected_relations']])

    def test_short_general_is_omitted_without_padding(self):
        cards=load_flow_cards()
        for summary in cards['year']['summary'].values(): summary['text']='짧아요.'
        for name in cards['year']['relations']: cards['year']['relations'][name]='짧아요.'
        for name in cards['year']['practice']: cards['year']['practice'][name]='해 보세요.'
        with patch('flow_topics.load_flow_cards',return_value=cards):
            r=assemble_flow(self.p,'year',self.period,['love','money','work'])
        self.assertEqual(r['body'],'')
        self.assertFalse(r['general_validation']['length_passed'])
        self.assertTrue(r['draft_body'])

    def test_month_matches_layout_and_has_no_dates(self):
        cards=load_flow_cards()
        r=assemble_flow(self.p,'month',self.period,['love'])
        self.assertEqual(r['status'],'ok')
        self.assertEqual(r['body'],r['draft_body'])
        self.assertEqual(len(r['fragments']),4)
        self.assertTrue(r['body'].endswith(cards['year']['practice'][r['stem_family']]))
        self.assertNotIn(self.period['start'],r['body'])

    def test_optional_error_isolated_and_not_echoed(self):
        class Broken:
            def period(self,*args): raise ValueError('PRIVATE_INPUT_SENTINEL')
        r=build_flows({'reference_date':'2000-01-01'},self.p,['year','month'],['work'],None,Broken())
        self.assertTrue(all(x['status']=='abstain' for x in r))
        self.assertNotIn('PRIVATE_INPUT_SENTINEL',str(r))

    def test_cli_flow_and_topic_dedup_and_no_forwarding(self):
        import run_reading as cli
        args=['--date','1990-05-17','--time','12:00','--gender','male','--place','126.978',
              '--reference-date','2000-01-01','--flow','month','--flow','month','--topic','love','love']
        request,topics,modes=cli.parse_request(args,include_flows=True)
        self.assertEqual((topics,modes),(['love'],['month']))
        self.assertNotIn('flow',request)
        with patch.object(cli,'load_engine',return_value=lambda req:self.p), \
             patch('flow_source.build_flows',return_value=[{'mode':'month','status':'ok','body':'MONTH_SENTINEL'}]), \
             patch('life_topics.assemble_life',side_effect=AssertionError('life topic should be ignored')), \
             contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(cli.main(args),0)
        self.assertIn('MONTH_SENTINEL',out.getvalue())

    def test_flow_source_skips_parent_abstention_without_loading_periods(self):
        self.p['flow']['status']='abstain'
        with patch('flow_source.EnginePeriods',side_effect=AssertionError('unexpected kernel')):
            r=build_flows({},self.p,['month'],['love'],None)
        self.assertEqual(r[0]['ignored_topics'],['love'])


    def test_same_inputs_are_deterministic_and_unchanged(self):
        before=copy.deepcopy(self.p)
        a=assemble_flow(self.p,'year',self.period,['love','money','work'])
        self.assertEqual(a,assemble_flow(self.p,'year',self.period,['love','money','work']))
        self.assertEqual(self.p,before)
        self.assertLessEqual(len(a['selected_relations']),2)
        self.assertNotRegex(a['draft_body'],r'\d')
        self.assertIn('### 올해 ·',a['draft_body'])
        self.assertLess(a['draft_body'].index('**연애**'),a['draft_body'].index('**이렇게 해 보세요**'))

    def test_title_and_markdown_not_endings_but_digits_still_rejected(self):
        text='### 올해 · 제목\n\n'+('마음을 돌아봐요. '*8)+'\n\n**이렇게 해 보세요**\n작게 시작해 보세요.'
        self.assertFalse(check_flow(text,'year',False)['passed'])
        for word in ('좋은 해','나쁜 해','대박','조심해야','위험','화두','2027','질문?'):
            self.assertFalse(check_flow(text+word,'year',False)['passed'])

    def test_exact_length_boundaries_and_valid_year_without_topics(self):
        for mode,has_topics,low,high in [('year',False,80,450),('year',True,80,650),('month',False,50,250)]:
            for size,want in [(low-1,False),(low,True),(high,True),(high+1,False)]:
                body='### 올해 · 제목\n\n'+'가'*(size-3)+'해요.'
                self.assertEqual(check_flow(body,mode,has_topics)['passed'],want)
        c=load_flow_cards()
        body='### 올해 · '+c['year']['summary']['peer|peer']['headline']+'\n\n'+c['year']['summary']['peer|peer']['text']
        body+='\n\n**눈여겨볼 점**\n- '+c['year']['relations']['stem_combines_day_master']
        body+='\n- '+c['year']['relations']['clash_day_branch']
        body+='\n\n**이렇게 해 보세요**\n'+c['year']['practice']['peer']
        self.assertTrue(check_flow(body,'year',False)['passed'])


@unittest.skipUnless(os.environ.get('SAJU_ENGINE_PATH'),'Set SAJU_ENGINE_PATH for flow integration')
class FlowEngineTests(unittest.TestCase):
    def test_real_cli_month_ignores_topics(self):
        import subprocess,sys
        script=Path(__file__).with_name('run_reading.py')
        run=subprocess.run([sys.executable,'-B','-s','-X','utf8',str(script),
                            '--date','1990-05-17','--time','12:00','--gender','male','--place','126.978',
                            '--reference-date','2000-01-01','--flow','month','--topic','love','money','work'],
                           capture_output=True,text=True,encoding='utf-8',timeout=180)
        self.assertEqual(run.returncode,0,run.stdout+run.stderr)
        self.assertEqual(run.stderr,'')
        self.assertIn('### 이번 달 ·',run.stdout)
        self.assertNotIn('\n연애\n',run.stdout)
        self.assertNotIn('**연애**',run.stdout)

    def test_twelve_flow_goldens_replay(self):
        from check_flow_goldens import collect, fingerprints
        expected=json.loads(Path(__file__).with_name('goldens-v15c-flow-hashes.json').read_text(encoding='utf-8'))
        cases=collect()
        self.assertEqual(fingerprints(cases),expected)
        legacy=json.loads(Path(__file__).with_name('goldens-v13-flow-v042-hashes.json').read_text(encoding='utf-8'))
        import hashlib
        cards=load_flow_cards()
        for case,old,new in zip(cases,legacy,expected):
            body=case['draft_body']
            if case.get('summary_alt'):
                summary=cards['year']['summary'][case['summary_key']]
                body=body.replace(summary['headline_alt'],summary['headline'],1).replace(summary['text_alt'],summary['text'],1)
            else: self.assertEqual(new,old)
            self.assertEqual(hashlib.sha256(body.encode('utf-8')).hexdigest(),old['sha256'])
        self.assertEqual(sum(c['status']=='ok' for c in cases),9)
        self.assertEqual([(c['fixture'],c['mode']) for c in cases
                          if c['reasons']==['natal_day_stem_candidates_differ']],
                         [('unknown_classified',mode) for mode in ('year','next_year','month')])
        rejected=[c for c in cases if c['reasons']==['flow_checker_failed']]
        self.assertEqual(rejected,[])
        self.assertTrue(all(c['body']=='' for c in cases if c['status']=='abstain'))

    def test_engine_solar_term_boundaries_and_january_next_year(self):
        from run_reading import load_engine
        from flow_source import EnginePeriods
        from datetime import date,timedelta
        load_engine()
        periods=EnginePeriods()
        current=periods.period('2000-01-01','year')
        self.assertEqual(current['solar_year'],1999)
        probe=(date.fromisoformat(current['end_exclusive'][:10])+timedelta(days=1)).isoformat()
        self.assertEqual(periods.period(probe,'year')['solar_year'],2000)
        for day,mode in [('2000-02-04','year'),('2000-01-06','month')]:
            with self.assertRaises(ValueError): periods.period(day,mode)
        self.assertEqual(periods.period('2000-02-03','year')['solar_year'],1999)
        self.assertEqual(periods.period('2000-02-05','year')['solar_year'],2000)
        self.assertEqual(periods.period('2000-01-05','month')['end_date'],'2000-01-06')
        self.assertEqual(periods.period('2000-01-07','month')['start_date'],'2000-01-06')


if __name__=='__main__': unittest.main()
