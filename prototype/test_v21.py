"""v21 contracts use synthetic data only; preserve existing goldens."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

import run_reading as cli
from reading import MATERIALS
from test_reading import fixtures
from manse import load_manse_cards, build_manse, render_manse, Display, age_text
from me import build_me, check_me, load_me_cards
from lack_topics import assemble_lack
from category_menu import load_menu_cards, category_years
from test_v20b import REQUEST, CopyAudit
from local_web import hold_message, build_response
from test_v14_web import FORM
from flow_source import build_flows


class V21Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cli.load_engine()

    def test_pins(self):
        for file,loader,version,want in (
            ('manse',load_manse_cards,'0.1.1','73ac5d057aecdd24dfcbc719e07478a0f7fda158448d6faff205fd39417d0c82'),
            ('me',load_me_cards,'0.1.2','70b4e747c275dce8e57b19ab06e276fff83846fadb1fac9027b37fba71e8261e'),
            ('menu',load_menu_cards,'0.2.0','71faad23fd014e8f0ba01cf7a0aece1b1385ea53bdc0625d964e3f487cf0ee6e')):
            self.assertEqual(loader()['version'],version)
            self.assertEqual(hashlib.sha256((MATERIALS/(file+'-cards-draft-v0.1.json')).read_bytes()).hexdigest(),want)

    def test_age_half_up_same_and_different(self):
        d=Display(load_manse_cards())
        for low,high,want in [('6.60','6.61','약 7세'),('6.49','6.50','약 6~7세'),('0.50','0.50','약 1세')]:
            self.assertIn(want,age_text([low,high],d))
        p=build_manse(REQUEST,fixtures()['ordinary'])
        self.assertEqual(len(p['daeun']),8)
        self.assertEqual(p['daeun_age'],['6.60','6.61'])

    def test_render_grid_bars_row_and_diagram(self):
        cards=load_manse_cards(); p=build_manse(REQUEST,fixtures()['ordinary'])
        text=render_manse(p); audit=CopyAudit(cards);audit.feed(text)
        self.assertEqual(audit.errors,[])
        self.assertIn('class="manse-birth-grid"',text)
        self.assertEqual(text.count('<progress '),10)
        self.assertIn('labels.ten_gods_table.count',text)
        self.assertIn('<tr class="current" aria-current="true">',text)
        self.assertNotIn('<strong class="current"',text)
        self.assertIn('class="diagram-me"',text)
        self.assertEqual(text.count('class="controls"'),5)

    def test_error_ownership(self):
        with patch('manse.KasiPeriods',side_effect=ValueError('source mismatch')):
            p=build_manse(REQUEST,fixtures()['ordinary'])
        self.assertEqual(p['status'],'ok')
        self.assertEqual({y['status'] for y in p['years']},{'flow_data_error'})
        self.assertEqual(p['calendar_status'],'calendar_error')
        self.assertNotIn('status.calc_abstain',render_manse(p))
        bad=copy.deepcopy(fixtures()['ordinary']);bad['calculation']['status']='abstain'
        self.assertIn('status.calc_abstain',render_manse(build_manse(REQUEST,bad)))
        html=Path(__file__).with_name('local_web.html').read_text(encoding='utf-8')
        self.assertIn('MANSE_UI.status.calendar_error',html)
        self.assertNotIn('MANSE_UI.status.calc_abstain',html)

    def test_me_reuses_lack_and_omits_held_heading(self):
        p=fixtures()['ordinary']; r=build_me(p); lack=assemble_lack(p)
        self.assertEqual(r['status'],'ok',r['validation'])
        s=next(s for s in r['sections'] if s['id']=='lack')
        self.assertEqual(s['body'],lack['body']);self.assertEqual(s['label'],'나에게 적은 것')
        self.assertLess(r['body'].index('### 나에게 적은 것'),r['body'].index('### 해 볼 것'))
        self.assertNotIn(lack['label'],r['body'])
        with patch('me.assemble_lack',return_value=dict(status='abstain',body='private draft')):
            held=build_me(p)
        self.assertNotIn('### 나에게 적은 것',held['draft_body'])
        self.assertNotIn('private draft',held['draft_body'])

    def test_lack_checker_and_extended_length(self):
        for count,want in [(449,False),(450,True),(1550,True),(1551,False)]:
            self.assertEqual(check_me([dict(label='',body='가'*count)],'',False)['length_passed'],want)
        self.assertTrue(check_me([dict(label='',body='가'*250)],'',True)['length_passed'])
        for body in ('가'*149,'가'*451,'용신 '+'가'*150):
            check=check_me([dict(id='lack',label='나에게 적은 것',body=body),dict(label='',body='가'*450)],'',False)
            self.assertFalse(check['passed'])

    def test_seven_tiles_and_two_year_projection(self):
        cards=load_menu_cards()
        self.assertEqual([t['id'] for t in cards['tiles']],['manse','me','zodiac','month','newyear','love','money_work'])
        flows=build_flows(REQUEST,fixtures()['ordinary'],['year','next_year','month'],['love','money','work'],None)
        sections={s['mode']:s for s in flows}; p=category_years(sections,hold_message)
        for category,topics in [('love',['love']),('money_work',['money','work'])]:
            self.assertEqual([s['year'] for s in p[category]],[2026,2027])
            for index,s in enumerate(p[category]):
                source=flows[index]
                self.assertEqual(s['label'],cards['year_label']['this_year' if index==0 else 'next_year'].format(year=s['year']))
                self.assertEqual(s['display_fragments'],[f for f in source['fragments'] if any(f['card_id'].startswith('year.topic.'+t+'.') for t in topics)])
                self.assertEqual(s['body'],'\n\n'.join(f['text'] for f in s['display_fragments']))

    def test_held_year_has_no_draft_or_invented_year(self):
        flows=build_flows(dict(REQUEST,reference_date='2026-02-04'),fixtures()['ordinary'],['year','next_year'],['love','money','work'],None)
        p=category_years({s['mode']:s for s in flows},hold_message)
        for rows in p.values():
            self.assertEqual(len(rows),2)
            self.assertTrue(all(s['status']=='abstain' and not s['display_fragments'] and s['year'] is None for s in rows))
            self.assertTrue(all('입춘' in s['body'] for s in rows))

    def test_actual_dom_scroll_mapping_and_timeline_absence(self):
        result=build_response(dict(FORM,reference_date='2026-10-03'),calculate=lambda req:fixtures()['ordinary'])
        completed=subprocess.run(['node',str(Path(__file__).with_name('test_v18_dom.js'))],
            input=json.dumps(result,ensure_ascii=False),text=True,encoding='utf-8',capture_output=True)
        self.assertEqual(completed.returncode,0,completed.stdout+completed.stderr)

    def test_old_goldens_unchanged(self):
        root=MATERIALS.parent
        names=subprocess.check_output(['git','ls-tree','-r','--name-only','0642065'],cwd=root,text=True).splitlines()
        for name in names:
            if 'golden' in Path(name).name and name.endswith('.json'):
                self.assertEqual((root/name).read_bytes(),subprocess.check_output(['git','show','0642065:'+name],cwd=root),name)
