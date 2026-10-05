"""v16 synthetic state-pair/headline contracts; never ask for user states."""
import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from test_reading import fixtures
from life_topics import assemble_life, load_life_cards, check_life, candidate_rows
from flow_topics import check_flow, load_flow_cards
from report import build_report, load_report_cards
from test_v15 import item
import run_reading as cli


class V16Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cli.load_engine(); cls.payload=fixtures()['ordinary']

    def test_approved_versions(self):
        self.assertEqual(load_life_cards()['version'],'0.2.2')
        self.assertEqual(load_flow_cards()['version'],'0.5.1')
        self.assertEqual(load_report_cards()['version'],'0.3.3')

    def test_life_goldens_only_allow_headline_and_status_pair(self):
        from check_v16b_goldens import life_cases, read
        from check_v19c_goldens import previous_life
        with previous_life(): self.assertEqual(life_cases(),read('goldens-v16b-life.json'))

    def test_headline_and_both_pair_items_in_order(self):
        cards=load_life_cards()
        for topic,prefix in (('love','opener_by_family'),('money','pattern'),('work','autonomy')):
            r=assemble_life(copy.deepcopy(self.payload),topic)
            self.assertEqual(r['status'],'ok')
            source=next(f for f in r['fragments'] if f['card_id'].startswith(topic+'.'+prefix+'.'))
            key=source['card_id'].split('.')[-1]
            group={'love':'headline_by_family','money':'headline_by_pattern','work':'headline_by_autonomy'}[topic]
            expected=cards['assembly']['headline_layout'].format(headline=cards[topic][group][key])
            self.assertEqual(r['headline']['text'],expected)
            self.assertEqual(r['body'],expected+'\n\n'+' '.join(f['text'] for f in r['fragments']))
            if topic!='money':
                pairkey=(next(f['card_id'].split('.')[-1] for f in r['fragments'] if f['card_id'].startswith('love.day_branch.'))
                         if topic=='love' else key)
                pair=[f for f in r['fragments'] if '.status_pair.' in f['card_id']]
                self.assertEqual([f['text'] for f in pair],cards[topic]['status_pair'][pairkey])
                self.assertEqual(r['fragments'][-2:],pair)
                self.assertFalse(any('variant_index' in f for f in pair))

    def test_missing_day_family_omits_love_pair(self):
        p=copy.deepcopy(self.payload); p['calculation']['data']['candidates'][0]['facts']['day']['hidden_stems']=[]
        r=assemble_life(p,'love')
        self.assertFalse(any('.status_pair.' in f['card_id'] for f in r['fragments']))
        self.assertTrue(any(o['fragment']=='love.status_pair' for o in r['omissions']))

    def test_candidate_day_family_disagreement_does_not_pick_one_pair(self):
        cards=load_life_cards(); candidates,rows=candidate_rows(self.payload,cards['counting']['family_of_ten_god'])
        rows=[copy.deepcopy(rows[0]),copy.deepcopy(rows[0])]
        rows[0]['main_families']['day']='peer'; rows[1]['main_families']['day']='wealth'
        with patch('life_topics.candidate_rows',return_value=(candidates*2,rows)):
            r=assemble_life(self.payload,'love')
        self.assertFalse(any('.status_pair.' in f['card_id'] for f in r['fragments']))

    def test_unknown_autonomy_disagreement_omits_headline_and_pair(self):
        p=copy.deepcopy(self.payload); p['strength']['caveats'].append('출생 시각 미상')
        cards=load_life_cards(); candidates,rows=candidate_rows(p,cards['counting']['family_of_ten_god'])
        rows=[copy.deepcopy(rows[0]),copy.deepcopy(rows[0])]
        rows[0]['families'].update(power=3,peer=0); rows[1]['families'].update(power=0,peer=3)
        with patch('life_topics.candidate_rows',return_value=(candidates*2,rows)):
            r=assemble_life(p,'work')
        self.assertIsNone(r['headline'])
        self.assertFalse(any('.status_pair.' in f['card_id'] for f in r['fragments']))

    def test_life_body_length_excludes_headline_and_has_650_cap(self):
        cards=load_life_cards(); headline=cards['assembly']['headline_layout'].format(headline=cards['love']['headline_by_family']['peer'])
        for length,want in ((99,False),(100,True),(650,True),(651,False)):
            checks=check_life(headline+'\n\n'+'가'*length,[],cards)
            self.assertEqual(checks['length_passed'],want)
            self.assertEqual(checks['character_count'],length)

    def test_headline_endings_excluded_but_forbidden_and_digits_checked(self):
        cards=load_life_cards(); headline=cards['assembly']['headline_layout'].format(headline=cards['love']['headline_by_family']['peer'])
        prose='가'*110+' 사람이에요. 사람이에요.'
        self.assertTrue(check_life(headline+'\n\n'+prose,[],cards)['endings_passed'])
        for text,key in (('**한 줄로:** 반드시 그래요.','forbidden_passed'),('**한 줄로:** 100점이에요.','no_numeric_score')):
            self.assertFalse(check_life(text+'\n\n'+prose,[],cards)[key])
        self.assertFalse(check_life('**한 줄로:** 승인되지 않은 문장이에요.\n\n'+prose,[],cards)['passed'])

    def test_flow_900_cap_and_general_450_unchanged(self):
        for length in (899,900,901):
            self.assertEqual(check_flow('가'*length,'year',True)['length_passed'],length<=900)
        self.assertFalse(check_flow('가'*451,'year',False)['length_passed'])

    def test_report_life_has_no_headline_and_keeps_pair(self):
        r=build_report(dict(reference_date='2026-10-03',birth_time='12:00'),copy.deepcopy(self.payload))
        for topic,key in (('work','work_style'),('money','money_style')):
            life=assemble_life(self.payload,topic)
            expected=life['body'].split('\n\n',1)[1]
            self.assertEqual(item(r,key)['body'],expected)
            self.assertNotIn('한 줄로',item(r,key)['body'])
        serious=item(r,'serious_years')['entries']
        self.assertTrue(all('만나는 사람이 있다면' in e['shows'] and '혼자라면' in e['shows'] for e in serious))

    def test_no_state_inputs_added(self):
        from local_web import input_argv
        from test_v14_web import FORM
        before=copy.deepcopy(FORM)
        argv=input_argv(FORM)
        self.assertEqual(FORM,before)
        self.assertFalse(any('status' in v or 'relationship' in v or 'employment' in v for v in argv))
        page=Path(__file__).with_name('local_web.html').read_text('utf-8')
        for field in ('relationship_status','employment_status','love_status','work_status'):
            self.assertNotIn(field,page)


if __name__=='__main__': unittest.main()
