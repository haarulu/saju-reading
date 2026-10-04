"""Approved zodiac cards; synthetic fixtures only, no personal inputs."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

import run_reading as cli
from test_v14_web import FORM, running, request


class ZodiacTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import zodiac_topics as zodiac
        cls.z=zodiac
        cli.load_engine()
        cls.cards=zodiac.load_zodiac_cards()
        cls.catalog=zodiac.build_zodiac()

    def test_pin_and_all_twelve(self):
        self.assertEqual(self.cards['version'],'0.3.1')
        self.assertEqual(len(self.catalog['options']),12)
        self.assertIsNone(self.catalog['selected'])
        for branch in self.cards['branches']:
            with self.subTest(branch=branch):
                item=self.catalog['cards'][branch]
                self.assertTrue(self.z.check_zodiac(item,branch)['passed'])
        with patch.object(self.z,'ZODIAC_HASH','0'*64),self.assertRaises(ValueError):
            self.z.load_zodiac_cards()

    def test_nominal_years_are_metadata_not_birth_selection(self):
        from saju_kr_engine.ganzhi import year_ganzhi
        from kasi_flow import KasiPeriods
        foundation=KasiPeriods().foundation
        years=[]
        for branch,item in self.catalog['cards'].items():
            for year in item['nominal_birth_years']:
                self.assertEqual(foundation.branch(year_ganzhi(year).branch_index0).branch_id,branch)
                years.append(year)
        self.assertEqual(sorted(years),list(range(1940,2051)))

    def test_forged_numbers_headers_prose_and_metadata_are_rejected(self):
        original=self.catalog['cards']['wu']
        for key,value in [('yearly',original['yearly'].replace('2027','2028')),
                          ('yearly',original['yearly'].replace('말띠','쥐띠')),
                          ('yearly',original['yearly']+'\n2027년 보장해요.'),
                          ('personality',original['personality']+'\n점수는 99점이에요.'),
                          ('nominal_birth_years',[1990,2051])]:
            with self.subTest(key=key,value=value):
                self.assertFalse(self.z.check_zodiac(dict(original,**{key:value}),'wu')['passed'])

    def test_card_units_and_notices_separate_no_global_relaxation(self):
        from topics import check_topic
        self.assertFalse(check_topic('2027년이에요.',0,10000)['passed'])
        for item in self.catalog['cards'].values():
            checks=self.z.check_zodiac(item,item['branch'])
            self.assertTrue(checks['personality']['passed'])
            self.assertTrue(checks['yearly']['passed'])
        for text in [self.catalog[k] for k in ('intro','period_note','notice_once','notice','disclaimer')]+list(self.cards['zodiac_basis']['states'].values()):
            self.assertTrue(check_topic(text,0,10000)['passed'])

    def test_length_boundaries_and_all_lexical_rules(self):
        original=self.catalog['cards']['wu']
        for key,low,high in [('personality',150,450),('yearly',250,650)]:
            for length,valid in [(low-1,False),(low,True),(high,True),(high+1,False)]:
                body='가'*length
                layout=(original[key].split('\n')[0]+'\n'+body)
                checked=self.z.check_zodiac(dict(original,**{key:layout}),'wu')
                self.assertEqual(checked[key]['length_passed'],valid)
                self.assertFalse(checked['passed'])  # No synthetic prose becomes an approved card.
        from topics import check_topic
        for body in ['반드시 그래요.','이런가요?','정인 편인 비견이에요.',
                     '돌아보세요. 돌아보세요. 돌아보세요.','점수는 90점이에요.']:
            self.assertFalse(check_topic(body,0,10000)['passed'])

    def test_notice_failure_is_not_silently_displayed(self):
        cards=copy.deepcopy(self.cards)
        cards['yearly']['2027']['period_note']+=' 2027년이에요.'
        with patch.object(self.z,'load_zodiac_cards',return_value=cards),self.assertRaises(ValueError):
            self.z.build_zodiac()

    def test_existing_golden_files_are_byte_identical_to_v16b(self):
        root=Path(__file__).resolve().parent.parent
        baseline='0b87e87529a5d44af645ef18019600c06484340f'
        listing=subprocess.check_output(['git','ls-tree','-r','--name-only',baseline,'prototype'],cwd=root,text=True)
        names=[n for n in listing.splitlines() if Path(n).name.startswith('golden') and n.endswith('.json')]
        self.assertEqual(len(names),23)
        for name in names:
            expected=subprocess.check_output(['git','show',baseline+':'+name],cwd=root)
            self.assertEqual(hashlib.sha256((root/name).read_bytes()).hexdigest(),hashlib.sha256(expected).hexdigest(),name)

    def test_existing_response_has_independent_safe_zodiac_projection(self):
        from local_web import build_response
        from test_reading import fixtures
        payload=copy.deepcopy(fixtures()['ordinary'])
        payload['private_sentinel']='PRIVATE_SENTINEL'
        result=build_response(FORM,calculate=lambda req:payload)
        self.assertEqual([s['key'] for s in result['sections']],['temperament','love','money','work','lack','year','next_year','month'])
        self.assertIsNotNone(result['zodiac']['selected'])
        encoded=json.dumps(result['zodiac'])
        for forbidden in ('tradition_note','private_sentinel','PRIVATE_SENTINEL','birth_date','calculation'):
            self.assertNotIn(forbidden,encoded)

    def test_tradition_note_is_not_used_or_exposed(self):
        altered=copy.deepcopy(self.cards)
        for card in altered['yearly']['2027']['cards'].values():
            card['tradition_note']={'PRIVATE_SENTINEL':'999? 반드시'}
        with patch.object(self.z,'load_zodiac_cards',return_value=altered):
            self.assertEqual(self.z.build_zodiac(),self.catalog)
        self.assertNotIn('tradition_note',json.dumps(self.catalog))

    def test_preselection_requires_ok_and_every_candidate_year(self):
        def payload(status,branches):
            return {'calculation':{'status':status,'data':{'candidates':[
                {'pillars':{'year':{'branch_index0':b}}} for b in branches]}}}
        req={'calendar':'gregorian','birth_date':'2000-06-15','birth_time':None}
        for status,branches,selected,state in [('ok',[4,4],'chen','selected'),
                  ('ok',[3,4],None,'undetermined'),('abstain',[4],None,'undetermined'),
                  ('ok',[],None,'undetermined'),('ok',[4,None],None,'undetermined'),
                  ('ok',[True],None,'undetermined')]:
            with self.subTest(status=status,branches=branches):
                result=self.z.build_zodiac(req,payload(status,branches))
                self.assertEqual((result['selected'],result['state']),(selected,state))
                self.assertEqual(len(result['options']),12)

    def test_ipchun_states_original_and_normalized_dates(self):
        from datetime import datetime
        from types import SimpleNamespace
        from kasi_flow import KasiPeriods
        periods=KasiPeriods()
        held={'calculation':{'status':'abstain'}}
        req={'calendar':'gregorian','birth_date':'2000-02-04'}
        self.assertEqual(self.z.preselection(req,held,periods)[1],'ipchun_day')
        periods.terms[2000,1]=SimpleNamespace(year=2000,month=2,day=4,
                                             published=datetime.fromisoformat('2000-02-05T00:00:00+09:00'))
        self.assertEqual(self.z.preselection(dict(req,birth_date='2000-02-05'),held,periods)[1],'ipchun_day')
        lunar={'calendar':'korean_lunisolar','lunar_date':{'year':2000,'month':1,'day':1}}
        self.assertEqual(self.z.preselection(lunar,dict(held,calendar_conversion={'status':'ok','gregorian_date':'2000-02-04'}),periods)[1],'ipchun_day')
        self.assertEqual(self.z.preselection(lunar,held,periods)[1],'undetermined')

    def test_real_engine_birth_boundary_and_range(self):
        calculate=cli.load_engine()
        base=dict(calendar='gregorian',tzid='Asia/Seoul',longitude=126.978,record_uncertainty_seconds=0)
        for day,time,selected,state in [('2000-06-15',None,'chen','selected'),
                ('2000-01-01','12:00','mao','selected'),
                ('2000-02-04','21:39','mao','selected'),
                ('2000-02-04','21:40',None,'ipchun_day'),
                ('2000-02-04','21:41','chen','selected'),
                ('2000-02-04',None,None,'ipchun_day'),
                ('2026-06-15','12:00',None,'out_of_range')]:
            with self.subTest(day=day,time=time):
                req=dict(base,birth_date=day,birth_time=time)
                self.assertEqual(self.z.preselection(req,calculate(req)),(selected,state))

    def test_fixed_preview_ignores_reference_date(self):
        payload={'calculation':{'status':'abstain'}}
        a=self.z.build_zodiac({'birth_date':'2000-06-15','reference_date':'2026-01-01'},payload)
        b=self.z.build_zodiac({'birth_date':'2000-06-15','reference_date':'2040-01-01'},payload)
        self.assertEqual(a,b)

    def test_http_manual_no_input_privacy_and_security(self):
        with running() as server:
            code,headers,raw=request(server,path='/api/zodiac',body={})
            self.assertEqual(code,200)
            self.assertIn('no-store',headers['Cache-Control'])
            self.assertEqual(json.loads(raw),self.catalog)
            self.assertNotIn(b'tradition_note',raw)
            self.assertEqual(request(server,'GET','/api/zodiac')[0],404)
            self.assertEqual(request(server,path='/api/zodiac',body={'year':2000})[0],400)
            for headers in ({'X-Local-Token':''},{'Host':'evil.invalid'},{'Origin':'https://example.invalid'}):
                self.assertEqual(request(server,path='/api/zodiac',body={},headers=headers)[0],403)

    def test_actual_dom_manual_switching_prefill_clear_and_disclaimer(self):
        completed=subprocess.run(['node',str(Path(__file__).with_name('test_v17b_dom.js'))],
                                 input=json.dumps(self.catalog,ensure_ascii=False),text=True,
                                 encoding='utf-8',capture_output=True)
        self.assertEqual(completed.returncode,0,completed.stdout+completed.stderr)


if __name__=='__main__': unittest.main()
