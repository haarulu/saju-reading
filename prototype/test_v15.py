"""v15 synthetic-only contracts; never persist personal inputs or results."""
import contextlib
import copy
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import run_reading as cli
from test_reading import fixtures
from kasi_flow import KasiPeriods
from report import (build_report, load_report_cards, tag_triggers, choose_tags,
                    check_section, check_report, render_report, HOLD, project_report)


def item(report, key):
    return next(i for c in report['chapters'] for i in c['items'] if i['id']==key)


class ReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cli.load_engine()
        cls.periods=KasiPeriods()
        cls.cards=load_report_cards()
        cls.payloads=fixtures()

    def report(self, key='ordinary', reference='2026-10-03', payload=None):
        return build_report({'reference_date':reference,'birth_time':'12:00'},
                            copy.deepcopy(payload or self.payloads[key]),periods=self.periods)

    def test_card_hash_and_chapter_order(self):
        with patch('report.REPORT_HASH','wrong'), self.assertRaises(ValueError): load_report_cards()
        r=self.report()
        self.assertEqual([c['id'] for c in r['chapters']],['ch1','ch2','ch3','ch4','special'])
        self.assertEqual([[i['id'] for i in c['items']] for c in r['chapters']],
                         [[i['id'] for i in c['items']] for c in self.cards['chapters']])

    def test_known_synthetic_cases_and_payload_unchanged(self):
        for key in ('ordinary','lunar_1940'):
            p=copy.deepcopy(self.payloads[key]); before=copy.deepcopy(p)
            r=self.report(payload=p)
            self.assertEqual(r['status'],'ok')
            self.assertTrue(check_report(r)['passed'])
            self.assertEqual(r,self.report(payload=p))
            self.assertEqual(p,before)

    def test_natal_and_different_day_master_abstain_whole_report(self):
        p=copy.deepcopy(self.payloads['ordinary']); p['calculation']['status']='abstain'
        for source in (p,self.payloads['unknown_classified']):
            r=self.report(payload=source)
            self.assertEqual(r['status'],'abstain')
            self.assertFalse(r['chapters'])
            self.assertEqual(r['body'],HOLD)

    def test_same_master_unknown_counts_are_not_retried_without_hour(self):
        p=copy.deepcopy(self.payloads['ordinary'])
        c=p['calculation']['data']['candidates'][0]
        other=copy.deepcopy(c); other['candidate_id']='synthetic-other'
        # Preserve the same master but alter the approved hour ten god target.
        other['pillars']['hour']=copy.deepcopy(c['pillars']['month'])
        other['facts']['hour']=copy.deepcopy(c['facts']['month'])
        p['calculation']['data']['candidates'].append(other)
        p['strength']['caveats'].append('출생 시각 미상')
        with patch('topics.select_family',side_effect=AssertionError('no fallback')):
            r=self.report(payload=p)
        self.assertEqual(r['status'],'ok')
        self.assertNotIn('hour',[row['position'] for row in item(r,'chart')['rows']])
        counts=r['metadata']['counts']
        self.assertNotEqual(counts[0],counts[1])
        if counts[0]['resource']!=counts[1]['resource']:
            self.assertEqual(item(r,'study')['status'],'abstain')

    def test_dominant_and_least_ties_reuse_existing_order(self):
        from main_qi import winner, FAMILY_ORDER
        from lack_topics import choose
        row=dict(families=dict(zip(FAMILY_ORDER,(2,2,1,1,1))),main_families={'month':'output'})
        self.assertEqual(winner(row),'output')
        self.assertEqual(choose(row['families'],FAMILY_ORDER,1),('none_missing',('wealth',)))
        row['families'].update(peer=0,output=0)
        self.assertEqual(choose(row['families'],FAMILY_ORDER,1),('missing',('peer',)))

    def test_january_year_and_ten_year_kasi_only(self):
        with patch('flow_source.EnginePeriods',side_effect=AssertionError('old engine path')):
            r=self.report(reference='2026-01-10')
        self.assertEqual(r['metadata']['timeline']['start_year'],2025)
        self.assertEqual([e['year'] for e in r['metadata']['timeline']['years']],list(range(2025,2035)))
        self.assertTrue(all(e['period']['time_basis']=='kasi_published_term' for e in r['metadata']['timeline']['years']))

    def test_full_engine_relation_observations_are_reused_before_priority_limit(self):
        from flow_topics import assemble_flow
        p=copy.deepcopy(self.payloads['ordinary'])
        period=self.periods.period('2026-10-03','year')
        source=self.periods.inputs(p,'year',period)
        for observation in source.references[0]['observations']:
            observation['stem_combination_candidate']=True
            observation['branch_six_combination_candidate']=True
            observation['branch_relations']['relations']=[{'relation':'clash'}]
        original=assemble_flow(p,'year',period,annual_monthly=source)
        full=assemble_flow(p,'year',period,annual_monthly=source,include_all_relations=True)
        self.assertEqual({k:v for k,v in full.items() if k!='all_relations'},original)
        self.assertNotIn('all_relations',original)
        triggers=tag_triggers(full['stem_family'],full['branch_main_family'],full['all_relations'],'wealth')
        self.assertTrue(triggers['change_focus']['clash_month_branch'])
        self.assertFalse(triggers['pressure']['clash_other'])

    def test_same_master_relation_disagreement_omits_year_not_intersection(self):
        p=copy.deepcopy(self.payloads['ordinary']); c=p['calculation']['data']['candidates'][0]
        other=copy.deepcopy(c); other['candidate_id']='synthetic-other'
        p['calculation']['data']['candidates'].append(other)
        real=self.periods.inputs
        def conflicting(payload,mode,period):
            source=real(payload,mode,period)
            observation=source.references[0]['observations'][-2]
            observation['stem_combination_candidate']=not observation['stem_combination_candidate']
            return source
        with patch.object(self.periods,'inputs',side_effect=conflicting): r=self.report(payload=p)
        self.assertEqual(r['metadata']['timeline']['years'],[])
        self.assertTrue(all(e['reasons']==['relation_candidates_differ'] for e in r['metadata']['timeline']['omitted']))
        self.assertEqual(item(r,'charm')['status'],'ok')

    def test_unapproved_main_ten_god_omits_year(self):
        real=self.periods.inputs
        def unapproved(payload,mode,period):
            source=real(payload,mode,period)
            for h in source.rows[0]['relations']['annual']['branch']['hidden_stems']:
                h['ten_god']['production_eligible']=False
            return source
        with patch.object(self.periods,'inputs',side_effect=unapproved): r=self.report()
        self.assertFalse(r['metadata']['timeline']['years'])
        self.assertTrue(all(e['reasons']==['missing_or_unapproved_ten_god'] for e in r['metadata']['timeline']['omitted']))

    def test_ipchun_boundary_is_not_shifted_to_next_day(self):
        r=self.report(reference=self.periods.terms[2026,1].published.date().isoformat())
        self.assertFalse(r['metadata']['timeline']['years'])
        self.assertEqual(item(r,'years')['status'],'abstain')
        choose=self.cards['choose_now']
        self.assertEqual(item(r,'choose_now')['body'],' '.join([choose['lead']]+choose['checks']))

    def test_2050_boundary_omits_outside_years(self):
        r=self.report(reference='2048-10-03')
        self.assertEqual([e['year'] for e in r['metadata']['timeline']['years']],[2048,2049,2050])
        self.assertEqual([e['year'] for e in r['metadata']['timeline']['omitted']],list(range(2051,2058)))
        self.assertEqual(self.report(reference='2050-12-31')['metadata']['timeline']['years'],[])

    def test_all_relations_before_flow_priority_cap_and_pressure_exclusion(self):
        rels=[dict(kind='stem_combines_day_master',positions=['day']),
              dict(kind='combination_day_branch',positions=['day']),
              dict(kind='clash_other',positions=['month','year'])]
        triggers=tag_triggers('power','wealth',rels,'peer')
        self.assertTrue(triggers['change_focus']['clash_month_branch'])
        self.assertFalse(triggers['pressure']['clash_other'])
        rels.append(dict(kind='punishment_day_branch',positions=['day']))
        self.assertTrue(tag_triggers('power','wealth',rels,'peer')['pressure']['punishment_day_branch'])
        tags=choose_tags(triggers,self.cards)
        self.assertEqual([t['id'] for t in tags],['love_focus','serious_relationship'])

    def test_why_first_true_key_and_money_branch_main(self):
        triggers=tag_triggers('wealth','wealth',[],None)
        selected=choose_tags(triggers,self.cards)
        self.assertEqual(selected[0]['trigger'],'stem_family_wealth')
        triggers=tag_triggers('peer','wealth',[],None)
        self.assertEqual(choose_tags(triggers,self.cards)[0]['trigger'],'branch_family_wealth')
        rels=[dict(kind='clash_day_branch',positions=['day']),dict(kind='stem_combines_day_master',positions=['day'])]
        self.assertEqual(choose_tags(tag_triggers('output','output',rels,None),self.cards)[0]['trigger'],
                         'stem_combines_day_master')

    def test_year_without_tags_is_retained_without_invented_why(self):
        r=self.report()
        years=r['metadata']['timeline']['years']
        self.assertTrue(any(not e['tags'] for e in years))
        for e in years:
            self.assertLessEqual(len(e['tags']),2)
            if not e['tags']:
                self.assertEqual(e['body'],e['heading']+'\n'+HOLD)
                self.assertEqual(e['reasons'],['no_tag_prose_card'])

    def test_notice_once_disclaimer_and_move_intro(self):
        r=self.report(); body=render_report(r)
        self.assertEqual(body.count(self.cards['timeline']['notice_once']),1)
        self.assertEqual(body.count(self.cards['required_disclaimer']),1)
        self.assertTrue(body.endswith(self.cards['required_disclaimer']))
        self.assertTrue(item(r,'move_years')['body'].startswith(self.cards['timeline']['tags']['change_focus']['intro_move']))
        bad=copy.deepcopy(r); item(bad,'years')['body']+='\n'+self.cards['timeline']['notice_once']
        self.assertFalse(check_report(bad)['passed'])

    def test_only_exact_year_title_and_pinned_duration_are_numeric_exceptions(self):
        headline='나를 돌아보는 시간'
        title='**2026년 · '+headline+'**'
        self.assertTrue(check_section(title+'\n마음을 살펴보세요.',headings=[title])['passed'])
        for text in (title+'\n2026년에 살펴보세요.', '**2026년 · 99점**\n살펴보세요.',
                     '**2026년 · 제목**\n살펴보세요.'):
            self.assertFalse(check_section(text,headings=[title])['passed'])
        theme=self.cards['daeun_list']['theme']['peer']
        self.assertTrue(check_section(theme,durations=[theme])['passed'])
        self.assertFalse(check_section('새로운 10년')['passed'])
        self.assertFalse(check_section('10년 '+theme,durations=[theme])['passed'])

    def test_checker_forbidden_terms_questions_endings_and_excluded(self):
        for text in ('좋은 해예요.','나쁜 해예요.','점수가 높아요.','자녀 인연이에요.',
                     '만나는 장소예요.','건강 시기를 봐요.','일간 천간 지지예요.',
                     '살펴볼까요?','살펴볼까요？','똑같아요. 똑같아요. 똑같아요.',
                     '그 곁에서는 살펴봐요.','화두예요.','반드시 그래요.'):
            self.assertFalse(check_section(text)['passed'],text)
        self.assertTrue(check_section('무엇을 바꿀지 살펴보세요.')['passed'])
        r=self.report()
        self.assertFalse(any(i['id'] in self.cards['excluded'] for c in r['chapters'] for i in c['items']))

    def test_daeun_whole_list_current_and_strength_method(self):
        r=self.report(reference='2000-01-01'); rows=item(r,'daeun_all')['rows']
        self.assertEqual(len(rows),len(self.payloads['ordinary']['luck_calculation']['data']['pillars']))
        self.assertEqual(sum(row['current'] is True for row in rows),1)
        self.assertEqual(rows[0]['current_mark'],self.cards['daeun_list']['current_mark'])
        p=copy.deepcopy(self.payloads['ordinary']); p['strength']['method']='other'
        r=self.report(payload=p)
        for text in self.cards['environment']['strength_note'].values():
            self.assertNotIn(text,item(r,'environment')['body'])

    def test_current_daeun_ambiguity_does_not_pick_first_choice(self):
        p=copy.deepcopy(self.payloads['ordinary'])
        p['current_luck']['status']='abstain'
        r=self.report(payload=p)
        self.assertEqual(len(item(r,'daeun_all')['rows']),8)
        self.assertTrue(all(row['current'] is None and not row['current_mark'] for row in item(r,'daeun_all')['rows']))

    def test_source_card_checker_conflicts_are_held_without_rewriting(self):
        r=self.report()
        self.assertEqual(item(r,'chart')['validation']['repeated_endings'],{'봐요':4})
        self.assertEqual(item(r,'chart')['status'],'abstain')
        self.assertEqual(len(item(r,'chart')['rows']),4)
        self.assertFalse(item(r,'pattern')['validation']['daman_passed'])
        self.assertEqual(item(r,'pattern')['status'],'abstain')

    def test_published_range_edge_and_successfully_empty_are_distinct(self):
        r=self.report(reference='2050-12-30')
        self.assertEqual([e['year'] for e in r['metadata']['timeline']['years']],[2050])
        self.assertEqual(len(r['metadata']['timeline']['omitted']),9)

    def test_life_reuse_without_new_prose(self):
        from life_topics import assemble_life
        r=self.report()
        for key,topic in (('work_style','work'),('money_style','money')):
            self.assertEqual(item(r,key)['body'],assemble_life(self.payloads['ordinary'],topic)['body'])
        fragments=assemble_life(self.payloads['ordinary'],'money')['fragments']
        self.assertEqual(item(r,'money_way')['body'],' '.join(f['text'] for f in fragments if f['card_id'].startswith('money.pattern.')))

    def test_source_exception_does_not_escape_or_leak(self):
        with patch('report.KasiPeriods',side_effect=RuntimeError('PRIVATE_SENTINEL')):
            r=build_report({'reference_date':'2026-10-03'},copy.deepcopy(self.payloads['ordinary']))
        self.assertNotIn('PRIVATE_SENTINEL',json.dumps(r))
        self.assertEqual(item(r,'years')['status'],'abstain')
        public=project_report(r)
        self.assertNotIn('metadata',public)
        self.assertNotIn('evidence_refs',json.dumps(public))

    def test_all_years_held_is_not_a_claim_that_no_year_matches(self):
        with patch('report.assemble_flow',return_value=dict(status='abstain',reasons=['relation_candidates_differ'])):
            r=self.report()
        self.assertEqual(len(r['metadata']['timeline']['omitted']),10)
        for key in ('years','love_years','money_years'):
            self.assertEqual(item(r,key)['status'],'abstain')
            self.assertNotIn(self.cards['timeline']['list_empty'],item(r,key)['body'])

    def test_checker_covers_table_labels_and_exact_disclaimer(self):
        r=self.report()
        for key in ('chart','daeun_all'):
            bad=copy.deepcopy(r)
            item(bad,key)['rows'][0]['pillar']['ko']='자녀'
            self.assertFalse(check_report(bad)['passed'])
        bad=copy.deepcopy(r); bad['disclaimer']='미래를 보장해요.'
        self.assertFalse(check_report(bad)['passed'])

    def test_report_checker_rejects_forged_timeline_title(self):
        r=self.report(); bad=copy.deepcopy(r)
        section=item(bad,'years'); entry=section['entries'][0]
        old=entry['heading']; new='**1900년 · 근거 없는 제목**'
        entry['heading']=new; entry['body']=entry['body'].replace(old,new)
        section['body']=section['body'].replace(old,new)
        self.assertFalse(check_report(bad)['passed'])

    def test_resource_raw_count_difference_with_same_bucket_abstains(self):
        from main_qi import count_candidate
        from topics import load_topic_cards
        p=copy.deepcopy(self.payloads['ordinary']); c=p['calculation']['data']['candidates'][0]
        other=copy.deepcopy(c); other['candidate_id']='synthetic-other'
        p['calculation']['data']['candidates'].append(other)
        mapping=load_topic_cards()['selection']['family_of_ten_god']
        rows=[count_candidate(c,mapping),count_candidate(other,mapping)]
        rows[0]['families']['resource']=2; rows[1]['families']['resource']=3
        with patch('report.count_candidate',side_effect=rows): r=self.report(payload=p)
        self.assertEqual(item(r,'study')['status'],'abstain')
        self.assertEqual(item(r,'charm')['status'],'ok')

    def test_dominant_and_least_disagreement_hold_only_dependent_sections(self):
        from main_qi import count_candidate
        from topics import load_topic_cards
        p=copy.deepcopy(self.payloads['ordinary']); c=p['calculation']['data']['candidates'][0]
        other=copy.deepcopy(c); other['candidate_id']='synthetic-other'
        p['calculation']['data']['candidates'].append(other)
        mapping=load_topic_cards()['selection']['family_of_ten_god']
        rows=[count_candidate(c,mapping),count_candidate(other,mapping)]
        rows[0]['families']=dict(zip(('peer','output','wealth','power','resource'),(3,0,1,2,1)))
        rows[1]['families']=dict(zip(('peer','output','wealth','power','resource'),(0,3,1,2,1)))
        with patch('report.count_candidate',side_effect=rows): r=self.report(payload=p)
        for key in ('environment','caution','clash_person','pattern','strength_years','match','helper'):
            self.assertEqual(item(r,key)['status'],'abstain',key)
        for key in ('charm','study','money_way'):
            self.assertEqual(item(r,key)['status'],'ok',key)

    def test_empty_tag_list_has_card_intro_and_empty_text(self):
        with patch('report.choose_tags',return_value=[]): r=self.report()
        target=item(r,'move_years')
        self.assertEqual(target['body'],self.cards['timeline']['tags']['change_focus']['intro_move']+
                         '\n\n'+self.cards['timeline']['list_empty'])

    def test_report_http_no_logs_and_no_raw_metadata(self):
        from local_web import build_response
        from test_v14_web import FORM, running, request
        with contextlib.redirect_stdout(io.StringIO()) as out,contextlib.redirect_stderr(io.StringIO()) as err:
            with running(lambda f:build_response(f,calculate=lambda _:copy.deepcopy(self.payloads['ordinary']))) as server:
                status,headers,raw=request(server,body=FORM)
                self.assertEqual(request(server,'GET','/api/reading')[0],404)
        result=json.loads(raw)['report']
        self.assertEqual(status,200)
        self.assertIn('no-store',headers['Cache-Control'])
        self.assertEqual(out.getvalue()+err.getvalue(),'')
        for token in ('candidate_results','evidence_refs','source_hash','birth_date','draft_body','metadata'):
            self.assertNotIn(token,json.dumps(result))

    def test_report_tab_gothic_and_safe_dom(self):
        from local_web import build_response
        from test_v14_web import FORM
        result=build_response(FORM,calculate=lambda _:copy.deepcopy(self.payloads['ordinary']))
        self.assertEqual(result['report']['key'],'report')
        self.assertEqual(result['report']['status'],'ok')
        page=Path(__file__).with_name('local_web.html').read_text(encoding='utf-8')
        self.assertIn('function renderReport(',page)
        self.assertIn('--reading:var(--ui)',page)
        self.assertIn('Malgun Gothic',page)
        self.assertNotIn('innerHTML',page)
        for token in ('localStorage','sessionStorage','console.log','fonts.googleapis'):
            self.assertNotIn(token,page)

    def test_actual_page_script_dom_render_switch_and_clear(self):
        import subprocess
        report=project_report(self.report())
        result=dict(report=report,summary=dict(pillars=[]),base=dict(body='합성 기본 본문'),status='ok',
                    sections=[dict(key='temperament',label='기질',tab_label='기질',status='ok',body='합성 주제 본문')],
                    disclaimer=report['disclaimer'])
        run=subprocess.run(['node',str(Path(__file__).with_name('test_v15_dom.js'))],
                           input=json.dumps(result,ensure_ascii=False),capture_output=True,text=True,encoding='utf-8',timeout=30)
        self.assertEqual(run.returncode,0,run.stderr)
        self.assertIn('PASS:',run.stdout)


if __name__=='__main__': unittest.main()
