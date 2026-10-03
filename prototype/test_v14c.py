"""Published-term annual/monthly contract; synthetic fixtures only."""
import copy
from datetime import date, timedelta
import unittest
import io
import contextlib
from unittest.mock import patch

import run_reading as cli
from test_reading import fixtures
from flow_source import build_flows
from kasi_flow import KasiPeriods, FlowUnavailable, AnnualMonthlyInput
from flow_topics import assemble_flow


class PublishedFlowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cli.load_engine()
        cls.periods=KasiPeriods()

    def flows(self,day='2026-10-03',payload=None,periods=None):
        return build_flows({'reference_date':day},payload or copy.deepcopy(fixtures()['ordinary']),
                           ['year','next_year','month'],['love','money','work'],None,
                           periods or self.periods)

    def test_future_parent_is_preserved_while_three_flows_show(self):
        payload=copy.deepcopy(fixtures()['ordinary'])
        payload['flow']['status']='abstain'
        payload['reference_observations']['status']='abstain'
        original=copy.deepcopy(payload)
        rows=build_flows({'reference_date':'2026-10-03'},payload,
                         ['year','next_year','month'],['love','money','work'],None)
        self.assertEqual([r['status'] for r in rows],['ok']*3)
        for row in rows:
            self.assertEqual(row['period']['time_basis'],'kasi_published_term')
            self.assertEqual(row['basis'],'engine_stem_and_branch_main_ten_gods')
        self.assertEqual(payload,original)

    def test_all_twelve_jie_before_on_after_and_all_middle_terms(self):
        p=self.periods
        for n in range(1,25):
            term=p.terms[2026,n]
            day=term.published.date()
            for offset in (-1,0,1):
                ref=(day+timedelta(days=offset)).isoformat()
                for mode in ('year','next_year','month'):
                    blocked=offset==0 and n%2==1 and (n==1 or mode=='month')
                    with self.subTest(term=n,offset=offset,mode=mode):
                        if blocked:
                            with self.assertRaisesRegex(FlowUnavailable,'ipchun_boundary_day' if n==1 else 'jie_boundary_day'):
                                p.period(ref,mode)
                        else: self.assertEqual(p.period(ref,mode)['time_basis'],'kasi_published_term')

    def test_boundary_rules_reach_sections_not_only_period_provider(self):
        p=self.periods
        for n in (1,3,17):
            rows=self.flows(p.terms[2026,n].published.date().isoformat())
            if n==1: self.assertEqual([r['reasons'] for r in rows],[['ipchun_boundary_day']]*3)
            else:
                self.assertTrue(all('jie_boundary_day' not in r['reasons'] for r in rows[:2]))
                self.assertEqual(rows[2]['reasons'],['jie_boundary_day'])

    def test_original_and_normalized_24_hour_jie_and_ipchun_dates(self):
        from saju_kr_engine.solar_boundary_review import KasiTerm
        p=copy.copy(self.periods)
        p.terms=dict(p.terms)
        for n,month,day in ((1,2,3),(3,3,5)):
            p.terms[2026,n]=KasiTerm(n,2026,month,day,24,0)
            term=p.terms[2026,n]
            for d in (date(2026,month,day),term.published.date()):
                for mode in (('year','next_year','month') if n==1 else ('month',)):
                    with self.assertRaises(FlowUnavailable): p.period(d.isoformat(),mode)
            after=term.published.date()+timedelta(days=1)
            meta=p.period(after.isoformat(),'year' if n==1 else 'month')['start_term']
            self.assertEqual(meta['original_time'],'24:00')
            self.assertNotEqual(meta['original_date'],meta['normalized'][:10])

    def test_real_2030_middle_term_24_hour_does_not_block(self):
        t=self.periods.terms[2030,2]
        self.assertEqual(t.hour,24)
        for d in (date(t.year,t.month,t.day),t.published.date()):
            for mode in ('year','next_year','month'): self.periods.period(d.isoformat(),mode)

    def test_jie_changes_month_and_only_ipchun_changes_year(self):
        p=self.periods
        for n in range(1,25,2):
            term=p.terms[2026,n]
            before=(term.published.date()-timedelta(days=1)).isoformat()
            after=(term.published.date()+timedelta(days=1)).isoformat()
            a,b=p.period(before,'month'),p.period(after,'month')
            self.assertEqual(b['month_ordinal'],p.jie[term.longitude][1])
            self.assertEqual((a['month_ordinal']+1)%12,b['month_ordinal'])
            self.assertEqual(b['solar_year']-a['solar_year'],int(n==1))
            for day,period in ((before,a),(after,b)):
                source=p.inputs(fixtures()['ordinary'],'month',period)
                self.assertEqual(source.rows[0]['pillars']['month']['branch_index0'],
                                 (period['month_ordinal']+2)%12)

    def test_published_path_does_not_call_numerical_kernel(self):
        with patch('run_tongyong_birth_demo.make_kernel',side_effect=AssertionError('numerical kernel forbidden')), \
             patch('flow_source.EnginePeriods',side_effect=AssertionError('legacy path forbidden')):
            rows=build_flows({'reference_date':'2026-10-03'},fixtures()['ordinary'],
                             ['year','next_year','month'],[],None)
        self.assertEqual([r['status'] for r in rows],['ok']*3)

    def test_new_evidence_pointers_resolve_without_rewriting_parent(self):
        p=copy.deepcopy(fixtures()['ordinary'])
        for row in self.flows(payload=p):
            document=dict(p,annual_monthly=row['annual_monthly'])
            paths=row['evidence_refs']+[path for r in row['selected_relations'] for path in r['evidence_refs']]
            for path in paths:
                value=document
                for token in path.strip('/').split('/'):
                    value=value[int(token)] if isinstance(value,list) else value[token]
                self.assertIsNotNone(value)

    def test_january_next_year_and_supported_range(self):
        p=self.periods
        self.assertEqual(p.period('2026-01-01','year')['solar_year'],2025)
        self.assertEqual(p.period('2026-01-01','next_year')['solar_year'],2026)
        for day in ('1939-12-31','2050-12-31',None,'invalid'):
            self.assertTrue(all(r['reasons']==['reference_outside_supported_range'] for r in self.flows(day)))
        p.period('1940-01-01','year')
        p.period('2050-12-30','month')
        self.assertEqual(self.flows('2050-12-30')[1]['reasons'],['next_reference_outside_engine_range'])

    def test_natal_hold_and_unknown_day_master_are_not_rescued(self):
        p=copy.deepcopy(fixtures()['ordinary']); p['calculation']['status']='abstain'
        self.assertTrue(all(r['reasons']==['natal_unavailable_or_abstained'] for r in self.flows(payload=p)))
        rows=self.flows(payload=fixtures()['unknown_classified'])
        self.assertTrue(all(r['reasons']==['natal_day_stem_candidates_differ'] for r in rows))

    def test_missing_and_bad_hash_data_fail_closed_without_echo(self):
        for error in (FileNotFoundError('PRIVATE_SENTINEL'),ValueError('PRIVATE_SENTINEL')):
            with patch('saju_kr_engine.solar_boundary_review.load_kasi_terms',side_effect=error):
                rows=build_flows({'reference_date':'2026-10-03'},fixtures()['ordinary'],['year','month'],[],None)
            self.assertTrue(all(r['reasons']==['period_source_unavailable'] for r in rows))
            self.assertNotIn('PRIVATE_SENTINEL',str(rows))
        from saju_kr_engine.solar_boundary_review import load_kasi_terms
        with patch('pathlib.Path.read_bytes',return_value=b'corrupt'):
            with self.assertRaisesRegex(ValueError,'hash mismatch'): load_kasi_terms(self.periods.source)
        with patch('flow_topics.load_flow_cards',side_effect=ValueError('PRIVATE_SENTINEL')):
            self.assertTrue(all(r['status']=='abstain' for r in self.flows()))

    def source(self,payload=None):
        payload=payload or copy.deepcopy(fixtures()['ordinary'])
        period=self.periods.period('2026-10-03','year')
        return payload,self.periods.inputs(payload,'year',period)

    def test_engine_functions_reused_and_no_daily_pillars(self):
        from saju_kr_engine import ganzhi, mvp_periods
        with patch.object(ganzhi,'year_ganzhi',wraps=ganzhi.year_ganzhi) as year, \
             patch.object(ganzhi,'month_ganzhi',wraps=ganzhi.month_ganzhi) as month, \
             patch.object(mvp_periods,'relations',wraps=mvp_periods.relations) as relations:
            rows=self.flows()
        self.assertEqual(year.call_count,3)
        self.assertEqual(month.call_count,1)
        self.assertEqual(relations.call_count,3)
        for row in rows:
            for ref in row['annual_monthly']['references']:
                self.assertTrue(set(ref['pillars'])<= {'year','month'})
            self.assertEqual(row['period']['source_hash'],self.periods.source_hash)
        with self.assertRaises(ValueError): self.periods.period('2026-10-03','day')

    def test_new_contract_keeps_old_parent_guard_and_rejects_malformed_inputs(self):
        p,s=self.source()
        p['flow']['status']='abstain'
        self.assertEqual(assemble_flow(p,'year')['status'],'abstain')
        self.assertEqual(assemble_flow(p,'year',s.period,annual_monthly=s)['status'],'ok')
        bad=AnnualMonthlyInput('month',s.period,s.references,s.rows)
        self.assertEqual(assemble_flow(p,'year',s.period,annual_monthly=bad)['reasons'],['invalid_annual_monthly_contract'])
        for mutate,want in (
            (lambda x:x.rows.clear(),'missing_candidates'),
            (lambda x:x.rows[0]['relations']['annual']['branch']['hidden_stems'].clear(),'missing_or_unapproved_ten_god'),
            (lambda x:x.references[0]['observations'][0]['branch_relations'].update(production_eligible=False),'unapproved_branch_relations'),
            (lambda x:x.rows[0]['pillars'].update(year={}), 'reference_pillar_mismatch')):
            p,s=self.source(); s=copy.deepcopy(s); mutate(s)
            self.assertEqual(assemble_flow(p,'year',s.period,annual_monthly=s)['reasons'],[want])

    def test_candidate_relation_disagreement_is_not_intersected_away(self):
        p=copy.deepcopy(fixtures()['ordinary'])
        natal=p['calculation']['data']['candidates']
        natal.append(copy.deepcopy(natal[0])); natal[-1]['candidate_id']='different_candidate'
        p,s=self.source(p)
        s.references[0]['observations'][-2]['stem_combination_candidate']=True
        # Both candidates have the same day stem, but their supplied observations conflict.
        self.assertEqual(assemble_flow(p,'year',s.period,annual_monthly=s)['reasons'],['relation_candidates_differ'])

    def test_checker_failure_still_hides_body(self):
        with patch('flow_topics.check_flow',return_value={'passed':False}): rows=self.flows()
        self.assertTrue(all(r['body']=='' and r['reasons']==['flow_checker_failed'] for r in rows))

    def test_fixed_web_hold_messages_have_no_exception_or_input(self):
        from local_web import build_response, hold_message, FLOW_HOLDS
        from test_v14_web import FORM
        p=copy.deepcopy(fixtures()['ordinary'])
        day=self.periods.terms[2026,1].published.date().isoformat()
        result=build_response(dict(FORM,reference_date=day),calculate=lambda _:p)
        sections=[s for s in result['sections'] if s['key'] in ('year','next_year','month')]
        self.assertTrue(all(s['body']==FLOW_HOLDS['ipchun_boundary_day'] for s in sections))
        for reason in ('PRIVATE_SENTINEL','natal_day_stem_candidates_differ','flow_checker_failed',
                       'reference_outside_supported_range','unapproved_branch_relations','natal_unavailable_or_abstained'):
            text=hold_message(dict(key='year',reasons=[reason]))
            self.assertIn(text,FLOW_HOLDS.values())
            self.assertNotIn(reason,text)

    def test_full_runner_rejects_skips_and_missing_engine_path(self):
        import run_tests
        result=unittest.TestResult()
        self.assertTrue(run_tests.successful(result))
        result.skipped.append(('synthetic','skip'))
        self.assertFalse(run_tests.successful(result))
        with patch.dict('os.environ',{'SAJU_ENGINE_PATH':''}), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(run_tests.main(),1)


class PublishedFlowEngineTests(unittest.TestCase):
    def test_seam_and_extrapolation_preserve_engine_payload(self):
        from local_web import input_argv
        from test_v14_web import FORM
        calculate=cli.load_engine()
        for day in ('2027-08-14','2036-10-03'):
            with self.subTest(reference=day):
                req=cli.parse_request(input_argv(dict(FORM,reference_date=day)))
                payload=calculate(req)
                before=copy.deepcopy(payload)
                self.assertNotEqual(payload['reference_observations']['status'],'ok')
                rows=build_flows(req,payload,['year','next_year','month'],['love','money','work'],calculate)
                self.assertEqual([r['status'] for r in rows],['ok']*3)
                self.assertEqual(payload,before)


if __name__=='__main__': unittest.main()
