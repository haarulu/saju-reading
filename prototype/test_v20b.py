"""Synthetic-only manse display contracts; never persist personal calculations."""
import copy
import hashlib
from html.parser import HTMLParser
import unittest
from unittest.mock import patch

import run_reading as cli
from reading import MATERIALS
from test_reading import fixtures
from kasi_flow import KasiPeriods
from manse import load_manse_cards, build_manse, calendar_data, render_manse, render_calendar
from day_alias import load_alias_cards


REQUEST=dict(birth_date='1990-05-17',birth_time='12:00',longitude=126.978,
             tzid='Asia/Seoul',traditional_category='traditional_male',reference_date='2026-10-05')


class CopyAudit(HTMLParser):
    def __init__(self,cards):
        super().__init__(); self.cards=dict(cards,alias=load_alias_cards()); self.stack=[]; self.errors=[]

    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs); self.stack.append((tag,attrs))

    def handle_endtag(self,tag):
        if self.stack: self.stack.pop()

    def handle_data(self,text):
        if not text.strip(): return
        sources=[a for _,a in self.stack if 'data-copy' in a or 'data-value' in a]
        if not sources: self.errors.append(text); return
        source=sources[-1]
        if 'data-copy' not in source: return
        value=self.cards
        for key in source['data-copy'].split('.'):
            value=value[int(key)] if isinstance(value,list) else value[key]
        if '{' not in value and text!=value: self.errors.append(text)


class ManseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cli.load_engine(); cls.periods=KasiPeriods(); cls.cards=load_manse_cards()

    def build(self,payload=None,**changes):
        return build_manse(dict(REQUEST,**changes),copy.deepcopy(payload or fixtures()['ordinary']),
                           city='서울',periods=self.periods)

    def test_pin(self):
        self.assertEqual(self.cards['version'],'0.1.1')
        self.assertEqual(hashlib.sha256((MATERIALS/'manse-cards-draft-v0.1.json').read_bytes()).hexdigest(),
                         '73ac5d057aecdd24dfcbc719e07478a0f7fda158448d6faff205fd39417d0c82')
        with patch('manse.MANSE_HASH','bad'),self.assertRaises(ValueError): load_manse_cards()

    def test_known_counts_chart_and_strength(self):
        r=self.build()
        self.assertEqual(r['elements'],dict(wood=0,fire=5,earth=0,metal=2,water=1))
        self.assertEqual(sum(r['counts']['ten_gods'].values()),7)
        self.assertEqual({k:v for k,v in r['counts']['ten_gods'].items() if v},
                         dict(pian_cai=2,zheng_cai=3,pian_yin=1,zheng_yin=1))
        self.assertEqual([c['position'] for c in r['chart']],['hour','day','month','year'])
        self.assertEqual(r['chart'][1]['branch']['hanja'],'午')
        self.assertEqual(r['chart'][1]['branch_ten_god'],'정재')
        self.assertEqual(r['strength'],'신약')
        self.assertNotIn('strength_score',str(r))
        self.assertEqual(len(r['daeun']),8)
        self.assertEqual(r['birth']['correction'],'−28분')

    def test_year_month_values_and_boundaries(self):
        r=self.build(); y=r['years'][0]
        self.assertEqual(y['pillar']['hanja'],'丙午')
        self.assertEqual((y['stem_ten_god'],y['branch_ten_god']),('편재','정재'))
        self.assertEqual(len(y['months']),12)
        self.assertEqual([m['pillar']['hanja'] for m in y['months']],
                         ['庚寅','辛卯','壬辰','癸巳','甲午','乙未','丙申','丁酉','戊戌','己亥','庚子','辛丑'])
        self.assertEqual(y['months'][0]['start'],'2026-02-04 05:02')
        self.assertEqual([m['ordinal'] for m in y['months'] if m['current']],[7])
        self.assertTrue(all(y['status']=='year_unavailable' for y in self.build(reference_date='2026-02-04')['years']))
        y=self.build(reference_date='2026-10-08')['years'][0]
        self.assertEqual(y['status'],'ok')
        self.assertEqual(y['months'][8]['status'],'month_unavailable')

    def test_counts_incomplete_and_no_category(self):
        p=copy.deepcopy(fixtures()['ordinary']); c=p['calculation']['data']['candidates'][0]
        c['facts']['day']['hidden_stems']=[]
        self.assertIsNone(self.build(p)['counts'])
        r=self.build(traditional_category=None)
        self.assertEqual(r['daeun_status'],'daeun_category_missing')

    def test_candidate_disagreement_and_no_representative(self):
        p=copy.deepcopy(fixtures()['ordinary']); c=p['calculation']['data']['candidates'][0]
        other=copy.deepcopy(c); other['candidate_id']='c2';other['element_counts']['fire']=4
        other['pillars']['day']['stem_index0']=0
        p['calculation']['data']['candidates'].append(other)
        r=self.build(p,birth_time=None)
        self.assertIsNone(r['elements']);self.assertIsNone(r['birth'].get('solar_time'))
        self.assertIsNone(r['chart'][0]['stem']);self.assertIsNone(r['chart'][1]['stem'])
        self.assertTrue(all(y['status']=='flow_day_master_differs' for y in r['years']))

    def test_calendar_range_and_24_hour_term(self):
        for year,month,prev,next_ in [(1940,1,None,'1940-02'),(2050,12,'2050-11',None)]:
            r=calendar_data(year,month,self.periods)
            self.assertEqual((r['prev'],r['next']),(prev,next_))
        for y,m in [(1939,12),(2051,1),(2026,13)]:
            with self.assertRaises(ValueError): calendar_data(y,m,self.periods)
        t=self.periods.terms[2030,2]
        r=calendar_data(t.published.year,t.published.month,self.periods)
        d=next(d for d in r['days'] if d and d['date']==t.published.date().isoformat())
        self.assertTrue(any(term['original_time']=='24:00' for term in d['terms']))
        self.assertEqual(next(d for d in calendar_data(2026,10,self.periods)['days'] if d and d['day']==3)['pillar']['hanja'],'庚戌')

    def test_render_copy_trace_and_no_score(self):
        r=self.build(); html=render_manse(r); audit=CopyAudit(self.cards);audit.feed(html)
        self.assertEqual(audit.errors,[])
        self.assertEqual(html.count(self.cards['required_disclaimer']),1)
        self.assertIn('<svg',html);self.assertNotIn('strength_score',html)
        for group in ('help','notes','status'):
            from topics import check_topic
            import re
            for key,body in self.cards[group].items():
                for sentence in re.split(r'(?<=[.!?])\s+',body):
                    self.assertTrue(check_topic(sentence,0,10000)['passed'],(group,key))

    def test_parent_and_input_immutable(self):
        p=copy.deepcopy(fixtures()['ordinary']);p['calculation']['status']='abstain'
        before=copy.deepcopy(p);r=self.build(p)
        self.assertEqual(p,before);self.assertEqual(r['status'],'calc_abstain')
        self.assertFalse(r['chart']);self.assertFalse(r['years'])

    def test_unknown_thirteen_candidates_common_cells(self):
        p=fixtures()['unknown_classified'];cs=p['calculation']['data']['candidates']
        self.assertEqual(len(cs),13)
        r=self.build(p,birth_time=None)
        self.assertIsNone(r['birth']['solar_time']);self.assertIsNone(r['birth']['correction'])
        self.assertIsNone(r['chart'][0]['branch']);self.assertIsNone(r['chart'][1]['stem'])
        self.assertEqual(r['chart'][2]['branch']['hanja'],cs[0]['pillars']['month']['hanja'][1])
        text=render_manse(r)
        self.assertIn(self.cards['labels']['hour_unknown_cell'],text)
        self.assertIn(self.cards['labels']['differs_cell'],text)
        self.assertNotIn('data-copy="labels.birth.solar_time"',text)

    def test_main_qi_requires_unique_active_match(self):
        p=copy.deepcopy(fixtures()['ordinary']); c=p['calculation']['data']['candidates'][0]
        from main_qi import MAIN_STEMS
        target=MAIN_STEMS[c['pillars']['day']['branch_index0']]
        row=next(h for h in c['facts']['day']['hidden_stems'] if h['stem_id']==target)
        c['facts']['day']['hidden_stems'].append(copy.deepcopy(row))
        self.assertIsNone(self.build(p)['chart'][1]['branch_ten_god'])
        c['facts']['day']['hidden_stems'].pop(); row['ten_god']['production_eligible']=False
        self.assertIsNone(self.build(p)['chart'][1]['branch_ten_god'])

    def test_three_combination_payload_contract_and_inactive_filter(self):
        from manse import candidate_relations
        c=copy.deepcopy(fixtures()['ordinary']['calculation']['data']['candidates'][0])
        frame=dict(node_type='branch_three_meeting_candidate',support_status='active',production_eligible=True,
                   attributes=dict(normalized_topology_kind='three_combination',member_pillars=['year','month','day']))
        c['three_combination_frames']=[frame]
        rows=candidate_relations(c,self.periods.foundation,False)
        self.assertEqual(len([r for r in rows if r['kind']=='three_combination']),1)
        frame['production_eligible']=False
        self.assertFalse(any(r['kind']=='three_combination' for r in candidate_relations(c,self.periods.foundation,False)))

    def test_birth_rounding_date_rollover_offset_and_lunar(self):
        from manse import rounded
        self.assertEqual((rounded(12.5),rounded(-12.5)),(13,-13))
        p=copy.deepcopy(fixtures()['ordinary']);c=p['calculation']['data']['candidates'][0]
        c['intervals'][0].update(local_start='1990-05-17T00:10:00+09:00',local_end_inclusive='1990-05-17T00:10:00+09:00')
        c['calculation_trace']['apparent_solar'].update(local_apparent_date='1990-05-16',second_of_day=85800)
        c['calculation_trace']['offset_seconds']=30600
        r=self.build(p);self.assertEqual(r['birth']['solar_time'],'1990-05-16 23:50')
        self.assertEqual(r['birth']['correction'],'−20분');self.assertTrue(r['birth']['offset_note'])
        p=fixtures()['lunar_1940']
        r=self.build(p,calendar='korean_lunisolar',lunar_date=dict(year=1940,month=1,day=1,is_leap_month=False))
        self.assertIn(self.cards['notes']['lunar_input'],render_manse(r))

    def test_render_malicious_city_is_escaped(self):
        r=build_manse(REQUEST,fixtures()['ordinary'],city='<script>alert(1)</script>',periods=self.periods)
        text=render_manse(r)
        self.assertNotIn('<script>',text);self.assertIn('&lt;script&gt;',text)

    def test_calendar_endpoint_security_no_input_logs(self):
        from test_v14_web import running,request
        import contextlib,io,json
        with contextlib.redirect_stdout(io.StringIO()) as stdout,contextlib.redirect_stderr(io.StringIO()) as stderr:
            with running() as server:
                code,headers,body=request(server,path='/api/manse-calendar',body=dict(year=2026,month=10))
                self.assertEqual(code,200);self.assertIn('no-store',headers['Cache-Control'])
                self.assertIn('庚戌',json.dumps(json.loads(body)['tree'],ensure_ascii=False))
                for args in (dict(year=2051,month=1),dict(year=2026,month=10,date='PRIVATE_SENTINEL')):
                    self.assertEqual(request(server,path='/api/manse-calendar',body=args)[0],400)
                for headers in ({'X-Local-Token':''},{'Host':'other.invalid'},{'Origin':'https://other.invalid'}):
                    self.assertEqual(request(server,path='/api/manse-calendar',body=dict(year=2026,month=10),headers=headers)[0],403)
        self.assertEqual(stdout.getvalue(),'');self.assertEqual(stderr.getvalue(),'')

    def test_kasi_failure_preserves_natal_and_never_reports_boundary(self):
        p=copy.deepcopy(fixtures()['ordinary']);before=copy.deepcopy(p)
        with patch('manse.KasiPeriods',side_effect=ValueError('source hash mismatch')):
            r=build_manse(REQUEST,p)
        self.assertEqual(p,before);self.assertEqual(r['status'],'ok')
        self.assertEqual(r['elements']['fire'],5)
        self.assertTrue(all(y['status']=='flow_data_error' for y in r['years']))
        self.assertIsNone(r['calendar']);self.assertEqual(r['calendar_status'],'calendar_error')

    def test_current_luck_disagreement_not_forced_and_age_is_start_only(self):
        p=copy.deepcopy(fixtures()['ordinary'])
        p['current_luck']['status']='abstain'
        r=self.build(p)
        self.assertTrue(all(x['current'] is None for x in r['daeun']))
        self.assertEqual(r['daeun_age'],['6.60','6.61'])
        self.assertIn('약 7세',render_manse(r))
        p['luck_calculation']['status']='abstain'
        self.assertEqual(self.build(p)['daeun_status'],'daeun_abstain')

    def test_reference_range_and_non_boundary_source_failure_messages(self):
        r=self.build(reference_date='2050-12-31')
        self.assertTrue(all(y['status']=='out_of_range' for y in r['years']))
        self.assertIsNotNone(r['calendar'])  # Date-label calendar is separately approved through December.
        with patch('manse.assemble_flow',return_value=dict(status='abstain',reasons=['relation_candidates_differ'])):
            r=self.build()
        self.assertTrue(all(y['status']=='flow_data_error' for y in r['years']))

    def test_all_display_text_sources_even_when_held(self):
        payloads=[fixtures()[k] for k in ('ordinary','unknown_classified','unknown_abstain','lunar_1940')]
        for p in payloads:
            for reference in ('2026-02-04','2026-10-08'):
                r=self.build(p,birth_time=None,reference_date=reference)
                audit=CopyAudit(self.cards);audit.feed(render_manse(r));self.assertEqual(audit.errors,[])
        text=render_manse(self.build(reference_date='2026-10-08'))
        self.assertEqual(text.count(self.cards['status']['month_unavailable']),1)


if __name__=='__main__': unittest.main()
