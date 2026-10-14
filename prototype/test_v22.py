"""Synthetic v22 contracts. Engine, original cards and goldens are immutable."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

import run_reading as cli
from day_alias import ALIAS_HASH, AliasCardError, check_alias, day_alias, load_alias_cards
from reading import MATERIALS
from test_reading import fixtures
from test_v20b import REQUEST, CopyAudit
from manse import build_manse, render_manse, load_manse_cards, project_markup
from me import build_me, project_me
from kasi_flow import KasiPeriods


class V22Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cli.load_engine(); cls.cards=load_alias_cards(); cls.periods=KasiPeriods()
        cls.payload=fixtures()['ordinary']

    def test_pins(self):
        self.assertEqual(self.cards['version'],'0.1.0')
        for name,want in [('alias',ALIAS_HASH),
                          ('manse','73ac5d057aecdd24dfcbc719e07478a0f7fda158448d6faff205fd39417d0c82'),
                          ('me','70b4e747c275dce8e57b19ab06e276fff83846fadb1fac9027b37fba71e8261e')]:
            self.assertEqual(hashlib.sha256((MATERIALS/(name+'-cards-draft-v0.1.json')).read_bytes()).hexdigest(),want)
        with patch('day_alias.ALIAS_HASH','bad'),self.assertRaises(AliasCardError): day_alias(self.payload)

    def test_all_sixty_valid_pairs_and_examples(self):
        from saju_kr_engine.ganzhi import ganzhi_from_index
        observed={}
        for i in range(60):
            day=ganzhi_from_index(i).as_dict()
            self.assertEqual(day['stem_index0']%2,day['branch_index0']%2)
            p=copy.deepcopy(self.payload);p['calculation']['data']['candidates'][0]['pillars']['day']=day
            alias=day_alias(p);self.assertIsNotNone(alias);observed[day['hanja']]=alias
            self.assertEqual(alias,self.cards['format'].format(
                color=self.cards['stem_color'][self.cards['stem_hanja'][day['hanja'][0]]],
                animal=self.cards['branch_animal'][day['hanja'][1]]))
        self.assertEqual(len(observed),60)
        for day,want in self.cards['examples'].items(): self.assertEqual(observed[day],want)

    def test_unknown_midnight_disagreement_omits_line_and_help(self):
        p=fixtures()['unknown_classified'];cs=p['calculation']['data']['candidates']
        self.assertTrue(cs[0]['intervals'][0]['local_start'].endswith('00:00:00+09:00'))
        self.assertGreater(len({c['pillars']['day']['hanja'] for c in cs}),1)
        self.assertIsNone(day_alias(p))
        self.assertNotIn('alias',project_me(build_me(p)))
        markup=render_manse(build_manse(dict(REQUEST,birth_time=None),p,periods=self.periods))
        self.assertNotIn('alias.',markup)
        for key in ('what','vs_zodiac'): self.assertNotIn(self.cards['help'][key],markup)

    def test_unknown_same_day_consensus_shows(self):
        # Synthetic projection contract, not a new astronomical/calendar fixture.
        p=copy.deepcopy(fixtures()['unknown_classified'])
        cs=p['calculation']['data']['candidates'];day=copy.deepcopy(cs[-1]['pillars']['day'])
        for c in cs: c['pillars']['day']=copy.deepcopy(day)
        self.assertEqual(day_alias(p),'붉은 토끼')
        markup=render_manse(build_manse(dict(REQUEST,birth_time=None),p,periods=self.periods))
        self.assertIn('일주 별칭: 붉은 토끼',markup)
        self.assertIsNotNone(project_me(build_me(p))['alias'])

    def test_unmapped_missing_and_abstained_omit(self):
        for hanja in ('甲?', '?子', '', None):
            p=copy.deepcopy(self.payload);p['calculation']['data']['candidates'][0]['pillars']['day']['hanja']=hanja
            self.assertIsNone(day_alias(p))
        p=copy.deepcopy(self.payload);p['calculation']['status']='abstain'
        self.assertIsNone(day_alias(p));self.assertNotIn('alias',project_me(build_me(p)))
        self.assertNotIn('alias.',render_manse(build_manse(REQUEST,p,periods=self.periods)))
        self.assertIsNone(day_alias({}))
        p=copy.deepcopy(self.payload);del p['calculation']['data']['candidates'][0]['pillars']['day']
        self.assertIsNone(day_alias(p))

    def test_differing_index_not_concealed_by_stale_same_hanja(self):
        p=copy.deepcopy(self.payload);cs=p['calculation']['data']['candidates'];cs.append(copy.deepcopy(cs[0]))
        cs[-1]['pillars']['day']['stem_index0']=9
        self.assertIsNone(day_alias(p))

    def test_alias_checks_only_forbidden_and_numbers(self):
        self.assertTrue(check_alias('일주 별칭: 검은 말'))
        self.assertTrue(check_alias('이름?'))
        self.assertTrue(check_alias('이름 '*2000))
        self.assertFalse(check_alias('이름 1'))
        from reading import FORBIDDEN
        self.assertFalse(check_alias(FORBIDDEN[0]))
        cards=copy.deepcopy(self.cards);cards['help']['what']='이름 1'
        with patch('day_alias.load_alias_cards',return_value=cards),self.assertRaises(AliasCardError): day_alias(self.payload)

    def test_me_body_budget_and_parents_unchanged(self):
        p=copy.deepcopy(self.payload);before=copy.deepcopy(p)
        with patch('me.day_alias',return_value=None): old=build_me(p)
        new=build_me(p)
        for key in ('body','draft_body','validation','sections','headline','fragments'): self.assertEqual(new[key],old[key])
        self.assertEqual(p,before)
        self.assertEqual(new['alias']['line'],self.cards['labels']['me_line'].format(alias='검은 말'))
        self.assertEqual(new['alias']['help'],self.cards['help']['vs_zodiac'])

    def test_manse_dom_location_copy_trace_and_unchanged_chart(self):
        data=build_manse(REQUEST,self.payload,periods=self.periods)
        markup=render_manse(data);audit=CopyAudit(load_manse_cards());audit.feed(markup)
        self.assertEqual(audit.errors,[])
        tree=project_markup(markup)
        chart=next(s for s in tree if s['attrs'].get('data-manse-section')=='chart')
        nodes=chart['children'];i=next(i for i,n in enumerate(nodes) if isinstance(n,dict) and n['attrs'].get('class')=='table-wrap')
        self.assertEqual([n['tag'] for n in nodes[i+1:i+4]],['p','small','small'])
        self.assertEqual([n['attrs']['data-copy'] for n in nodes[i+1:i+4]],
                         ['alias.labels.manse_line','alias.help.what','alias.help.vs_zodiac'])
        without=project_markup(render_manse(dict(data,alias=None)))
        old=next(s for s in without if s['attrs'].get('data-manse-section')=='chart')
        self.assertEqual(nodes[i],old['children'][i])

    def test_real_page_dom_me_position_and_other_categories(self):
        from local_web import build_response
        from test_v14_web import FORM
        result=build_response(dict(FORM,reference_date='2026-10-03'),calculate=lambda req:self.payload)
        completed=subprocess.run(['node',str(Path(__file__).with_name('test_v18_dom.js'))],
            input=json.dumps(result,ensure_ascii=False),text=True,encoding='utf-8',capture_output=True)
        self.assertEqual(completed.returncode,0,completed.stdout+completed.stderr)

    def test_card_failure_is_not_user_input_error(self):
        from test_v14_web import running,request,FORM
        def broken(form):
            raise AliasCardError('PRIVATE_SENTINEL')
        with running(broken) as server:
            code,_,body=request(server,body=FORM)
        self.assertEqual(code,503);self.assertNotIn(b'PRIVATE_SENTINEL',body)

    def test_all_previous_goldens_unchanged(self):
        root=Path(__file__).resolve().parents[1]
        names=subprocess.check_output(['git','ls-tree','-r','--name-only','7349aa6'],cwd=root,text=True).splitlines()
        for name in names:
            if 'golden' in Path(name).name and name.endswith('.json'):
                self.assertEqual((root/name).read_bytes(),subprocess.check_output(['git','show','7349aa6:'+name],cwd=root),name)
