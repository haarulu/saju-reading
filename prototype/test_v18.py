"""v18 uses synthetic fixtures only; no personal readings are persisted."""
import copy
from datetime import timedelta
import json
import subprocess
from pathlib import Path
import unittest
from unittest.mock import patch

import run_reading as cli
from test_reading import fixtures
from kasi_flow import KasiPeriods, FlowUnavailable
from flow_source import build_flows
from report import build_report
from newyear import (load_newyear_cards, build_newyear, assemble_year, default_choice,
                     natal_dominant, month_rows, project_newyear)
from category_menu import load_menu_cards


class NewyearTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cli.load_engine()
        cls.periods=KasiPeriods()
        cls.payload=fixtures()['ordinary']
        cls.request={'reference_date':'2026-10-03','birth_time':'12:00'}

    def test_hash_pins(self):
        self.assertEqual(load_newyear_cards()['version'],'0.1.1')
        self.assertEqual(len(load_menu_cards()['tiles']),9)
        with patch('newyear.NEWYEAR_HASH','bad'), self.assertRaises(ValueError): load_newyear_cards()
        with patch('category_menu.MENU_HASH','bad'), self.assertRaises(ValueError): load_menu_cards()

    def test_all_25_meets_and_free_paid_lengths(self):
        flow=build_flows(self.request,self.payload,['year'],[],None,self.periods)[0]
        cards=load_newyear_cards()
        for stem in cards['basis']:
            for natal in cards['basis']:
                f=dict(flow,stem_family=stem,summary_key=stem+'|peer',summary_alt=False,selected_relations=[])
                r=assemble_year(f,natal,[],cards)
                with self.subTest(stem=stem,natal=natal):
                    self.assertEqual(r['status'],'ok',r.get('validation'))
                    self.assertEqual(next(s['body'] for s in r['sections'] if s['id']=='meet'),cards['meet'][stem+'|'+natal])
                    self.assertTrue(80<=r['validation']['free_length']<=450)
                    self.assertTrue(450<=r['validation']['paid_length']<=2200)
            unknown=assemble_year(f,None,[],cards)
            self.assertEqual(unknown['status'],'ok')
            self.assertNotIn('meet',[s['id'] for s in unknown['sections']])
            self.assertIn('why',[s['id'] for s in unknown['sections']])

    def test_default_boundaries(self):
        term=self.periods.terms[2026,1].published.date()
        for day,want in [('2026-09-30','year'),('2026-10-01','next_year'),
                         ((term-timedelta(days=1)).isoformat(),'next_year'),(term.isoformat(),'year')]:
            self.assertEqual(default_choice(day,self.periods),want)
        r=build_newyear(dict(self.request,reference_date=term.isoformat()),self.payload,periods=self.periods)
        self.assertTrue(all(t['status']=='abstain' for t in r['tabs']))

    def test_v15_dominant_and_immutable_parents(self):
        for key,p in fixtures().items():
            before=copy.deepcopy(p)
            r=build_report(self.request,p,periods=self.periods)
            self.assertEqual(natal_dominant(p),r['metadata'].get('dominant'))
            self.assertEqual(p,before)
        p=copy.deepcopy(self.payload); p['flow']['status']='abstain'; p['reference_observations']['status']='abstain'
        before=copy.deepcopy(p)
        r=build_newyear(self.request,p,periods=self.periods)
        self.assertEqual([t['status'] for t in r['tabs']],['ok','ok'])
        self.assertEqual(p,before)

    def test_twelve_months_and_engine_ten_god(self):
        r=build_newyear(self.request,self.payload,periods=self.periods)
        for tab in r['tabs']:
            rows=tab['months']; self.assertEqual(len(rows),12)
            self.assertEqual([x['period']['month_ordinal'] for x in rows],list(range(12)))
            for row in rows:
                self.assertEqual(row['period']['time_basis'],'kasi_published_term')
                source=self.periods.inputs(self.payload,'month',row['period'])
                if row['status']=='ok':
                    self.assertEqual(row['ten_god'],source.rows[0]['relations']['monthly']['stem']['ten_god']['ten_god_id'])

    def test_all_ten_month_texts(self):
        from newyear import assemble_month
        cards=load_newyear_cards()
        self.assertEqual(len(cards['month']),10)
        for god,card in cards['month'].items():
            row=assemble_month(god,{},cards)
            self.assertEqual(row['status'],'ok',row)
            self.assertEqual(row['body'],card['line'])
            self.assertEqual(row['headline'],card['headline'])

    def test_held_month_stays_and_boundary_month_is_held(self):
        p=self.periods
        period=p.period('2026-10-03','year')
        with patch.object(p,'inputs',side_effect=FlowUnavailable('unapproved_branch_relations')):
            rows=month_rows(self.payload,period,'2026-10-03',p)
        self.assertEqual(len(rows),12)
        self.assertTrue(all(r['status']=='abstain' and r['body']==load_newyear_cards()['month_unavailable'] for r in rows))
        day=p.terms[2026,17].published.date().isoformat()
        r=build_newyear(dict(self.request,reference_date=day),self.payload,periods=p)
        self.assertEqual(r['tabs'][0]['status'],'ok')
        held=[m for m in r['tabs'][0]['months'] if 'jie_boundary_day' in m['reasons']]
        self.assertEqual(len(held),1)

    def test_parent_and_source_fail_closed(self):
        p=copy.deepcopy(self.payload); p['calculation']['status']='abstain'
        self.assertTrue(all(t['status']=='abstain' for t in build_newyear(self.request,p,periods=self.periods)['tabs']))
        with patch('newyear.KasiPeriods',side_effect=ValueError('PRIVATE_SENTINEL')):
            r=build_newyear(self.request,self.payload)
        self.assertNotIn('PRIVATE_SENTINEL',json.dumps(r))
        self.assertTrue(all(t['status']=='abstain' for t in r['tabs']))

    def test_checker_is_per_section_and_headings_checked(self):
        flow=build_flows(self.request,self.payload,['year'],[],None,self.periods)[0]
        cards=load_newyear_cards(); cards['sections'][2]['label']='왜 이런가요?'
        self.assertEqual(assemble_year(flow,'peer',[],cards)['status'],'abstain')
        cards=load_newyear_cards(); cards['basis'][flow['stem_family']]='반드시 좋아져요.'
        self.assertEqual(assemble_year(flow,'peer',[],cards)['status'],'abstain')

    def test_projection_removes_private_evidence(self):
        r=project_newyear(build_newyear(self.request,self.payload,periods=self.periods))
        text=json.dumps(r)
        for key in ('evidence_refs','natal_candidate_id','reference_date','birth_date','draft_body','annual_monthly'):
            self.assertNotIn('"'+key+'"',text)
        self.assertEqual(r['default'],'next_year')

    def test_actual_menu_dom_and_category_mapping(self):
        from local_web import build_response
        from test_v14_web import FORM
        result=build_response(dict(FORM,reference_date='2026-10-03'),calculate=lambda req:copy.deepcopy(self.payload))
        completed=subprocess.run(['node',str(Path(__file__).with_name('test_v18_dom.js'))],
            input=json.dumps(result,ensure_ascii=False),text=True,encoding='utf-8',capture_output=True)
        self.assertEqual(completed.returncode,0,completed.stdout+completed.stderr)

    def test_http_preserves_existing_prose_and_bootstraps_pinned_menu(self):
        from local_web import build_response, input_argv
        from test_v14_web import FORM, running, request
        from category_menu import menu_ui
        import re
        form=dict(FORM,reference_date='2026-10-03')
        expected=cli.evaluate(cli.parse_request(input_argv(form)),('temperament','love','money','work','lack'),
                              ('year','next_year','month'),all_sections=True,calculate=lambda req:self.payload)
        with running(lambda f:build_response(f,calculate=lambda req:self.payload)) as server:
            status,headers,body=request(server,body=form)
            self.assertEqual(status,200); self.assertIn('no-store',headers['Cache-Control'])
            result=json.loads(body)
            self.assertEqual(result['base']['body'],expected['reading']['body'])
            for section in expected['sections']:
                if section['status']=='ok':
                    self.assertEqual(next(s['body'] for s in result['sections'] if s['key']==section['key']),section['body'])
            status,headers,body=request(server,'GET','/')
            self.assertEqual(status,200)
            menu=json.loads(re.search(r'const MENU_UI=(.*?);\n',body.decode()).group(1))
            self.assertEqual(menu,menu_ui())
            self.assertEqual(len(menu['tiles']),9)

    def test_summary_alt_and_24_hour_month_boundaries(self):
        from saju_kr_engine.solar_boundary_review import KasiTerm
        from flow_topics import summary_choice,load_flow_cards
        p=copy.copy(self.periods);p.terms=dict(p.terms)
        p.terms[2026,3]=KasiTerm(3,2026,3,5,24,0)
        for day in ('2026-03-05','2026-03-06'):
            r=build_newyear(dict(self.request,reference_date=day),self.payload,periods=p)
            self.assertEqual(len([m for m in r['tabs'][0]['months'] if 'jie_boundary_day' in m['reasons']]),1)
        flow=build_flows(self.request,self.payload,['year'],[],None,p)[0]
        f=dict(flow,mode='next_year',summary_alt=True)
        r=assemble_year(f,'peer',[])
        want=load_flow_cards()['year']['summary'][f['summary_key']]['text_alt']
        self.assertEqual(next(s['body'] for s in r['sections'] if s['id']=='summary'),want)
        self.assertTrue(summary_choice(load_flow_cards(),flow['summary_key'],2027,flow)['summary_alt'])

    def test_month_candidate_and_approval_guards_not_bypassed(self):
        period=self.periods.period('2026-10-03','year')
        original=self.periods.inputs
        for defect in ('coverage','pending','different'):
            def altered(payload,mode,meta):
                source=original(payload,mode,meta)
                if defect=='coverage': source.rows.append(copy.deepcopy(source.rows[0]))
                elif defect=='pending':
                    source.references[0]['observations'][0]['branch_relations']['rule_status']='pending'
                else: source.rows[0]['relations']['monthly']['stem']['ten_god']['day_stem_id']='invalid'
                return source
            with patch.object(self.periods,'inputs',side_effect=altered):
                rows=month_rows(self.payload,period,'2026-10-03',self.periods)
            self.assertEqual(len(rows),12)
            self.assertTrue(all(r['status']=='abstain' for r in rows))

    def test_supported_range_and_middle_terms(self):
        for reference in ('1939-12-31','2050-12-31'):
            r=build_newyear(dict(self.request,reference_date=reference),self.payload,periods=self.periods)
            self.assertTrue(all(t['status']=='abstain' for t in r['tabs']))
        r=build_newyear(dict(self.request,reference_date='2050-10-03'),self.payload,periods=self.periods)
        self.assertEqual(r['tabs'][1]['status'],'abstain')
        self.assertEqual(r['tabs'][0]['months'][-1]['status'],'abstain')
        day=self.periods.terms[2026,18].published.date().isoformat()
        r=build_newyear(dict(self.request,reference_date=day),self.payload,periods=self.periods)
        self.assertFalse(any('jie_boundary_day' in row['reasons'] for tab in r['tabs'] for row in tab['months']))

    def test_existing_golden_files_unchanged(self):
        root=Path(__file__).resolve().parent.parent
        names=subprocess.check_output(['git','ls-tree','-r','--name-only','313424c'],cwd=root,text=True).splitlines()
        goldens=[name for name in names if 'golden' in Path(name).name and name.endswith('.json')]
        self.assertGreaterEqual(len(goldens),20)
        for name in goldens:
            self.assertEqual((root/name).read_bytes(),subprocess.check_output(['git','show','313424c:'+name],cwd=root),name)


if __name__=='__main__': unittest.main()
