"""Absence is a scoped count, never required/useful energy or a fortune effect."""
import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from test_reading import fixtures
from lack_topics import assemble_lack, load_lack_cards, choose, check_lack, element_counts, render_symbol


class LackTests(unittest.TestCase):
    def setUp(self): self.p=copy.deepcopy(fixtures()['ordinary'])

    def test_pin_and_version(self):
        self.assertEqual(load_lack_cards()['version'],'0.1.1')
        with patch('lack_topics.LACK_HASH','wrong'),self.assertRaises(ValueError):load_lack_cards()

    def test_priority_zero_and_minimum(self):
        order=('wood','fire','earth','metal','water')
        self.assertEqual(choose(dict(zip(order,(0,0,0,3,5))),order,2),('missing',('wood','fire')))
        self.assertEqual(choose(dict(zip(order,(2,2,1,1,2))),order,2),('none_missing',('earth',)))

    def test_no_missing_uses_correct_symbol(self):
        for c in self.p['calculation']['data']['candidates']:
            c['element_counts']=dict(wood=2,fire=2,earth=1,metal=1,water=2)
        r=assemble_lack(self.p)
        self.assertIn('상대적으로 적은 기운을 한 번 더',r['draft_body'])
        self.assertNotIn('비어 있는 기운을 잊지',r['draft_body'])
        self.assertNotIn('은(는)',r['draft_body'])
        self.assertIn('환절기와 짝을 이뤄요.',r['draft_body'])

    def test_missing_two_only_one_symbol(self):
        self.p['calculation']['data']['candidates'][0]['element_counts']=dict(wood=0,fire=0,earth=2,metal=3,water=3)
        r=assemble_lack(self.p)
        self.assertEqual(r['draft_body'].count('전통에서'),1)
        self.assertIn('전통에서 나무는',r['draft_body'])
        self.assertIn('비어 있는 기운을 잊지',r['draft_body'])

    def test_all_symbol_particles_in_both_templates(self):
        expected=dict(wood='나무는 초록, 동쪽, 봄과',fire='불은 붉은색, 남쪽, 여름과',
                      earth='흙은 황토색, 가운데, 환절기와',metal='쇠는 흰색, 서쪽, 가을과',
                      water='물은 남색, 북쪽, 겨울과')
        for key,phrase in expected.items():
            for missing in (True,False):
                with self.subTest(element=key,missing=missing):
                    cards=load_lack_cards()['symbol']
                    template=cards['template_missing' if missing else 'template_none_missing']
                    text=render_symbol(template,cards['map'][key],key)
                    self.assertIn('전통에서 '+phrase+' 짝을 이뤄요.',text)

    def test_invalid_element_counts_omitted(self):
        self.p['calculation']['data']['candidates'][0]['element_counts']['wood']=-1
        r=assemble_lack(self.p)
        self.assertFalse(any(f['card_id'].startswith(('element.','symbol.')) for f in r['fragments']))

    def test_missing_main_omits_family(self):
        self.p['calculation']['data']['candidates'][0]['facts']['day']['hidden_stems']=[]
        r=assemble_lack(self.p)
        self.assertFalse(any(f['card_id'].startswith('family.') for f in r['fragments']))

    def test_stems_only_omits_family(self):
        with patch('lack_topics.BASIS','stems_only'):
            r=assemble_lack(self.p)
        self.assertFalse(any(f['card_id'].startswith('family.') for f in r['fragments']))

    def test_abstained_parent_no_text(self):
        self.p['calculation']['status']='abstain'
        self.assertEqual(assemble_lack(self.p)['body'],'')

    def test_deterministic_nonmutating_closed_body(self):
        before=copy.deepcopy(self.p)
        r=assemble_lack(self.p)
        self.assertEqual(r,assemble_lack(self.p))
        self.assertEqual(before,self.p)
        self.assertEqual(r['draft_body'],' '.join(f['text'] for f in r['fragments']))

    def test_checker_boundaries_and_prohibited_effect(self):
        self.assertFalse(check_lack('가'*149)['passed'])
        self.assertTrue(check_lack('가'*150)['passed'])
        self.assertTrue(check_lack('가'*450)['passed'])
        self.assertFalse(check_lack('가'*451)['passed'])
        for suffix in (' 질문?',' 맞나요?',' 10년',' 운이 좋아진다',' 운이 트인다',' 운이 막힌다',' 용신',' 희신',' 기신',' 필요한 기운'):
            self.assertFalse(check_lack('가'*150+suffix)['passed'],suffix)

    def unknown_pair(self):
        self.p['strength']['caveats'].append('출생 시각 미상')
        c=self.p['calculation']['data']['candidates'][0]
        d=copy.deepcopy(c)
        self.p['calculation']['data']['candidates'].append(d)
        c['pillars']['hour'].update(stem_index0=0,branch_index0=0,index0=0)
        d['pillars']['hour'].update(stem_index0=2,branch_index0=6,index0=42)
        c['element_counts']=dict(wood=2,fire=1,earth=1,metal=1,water=3)
        d['element_counts']=dict(wood=1,fire=3,earth=1,metal=1,water=2)
        return c,d

    def test_unknown_element_retry_six_counts(self):
        c,d=self.unknown_pair()
        self.assertEqual(element_counts(c,True),element_counts(d,True))
        r=assemble_lack(self.p)
        self.assertTrue(r['parts']['element']['hour_excluded'])
        self.assertEqual(r['parts']['element']['basis'],'visible_six_unweighted')
        self.assertTrue(all(sum(row.values())==6 for row in r['parts']['element']['counts']))

    def test_unknown_still_different_omits_element_and_symbol(self):
        _,d=self.unknown_pair()
        d['element_counts']=dict(wood=2,fire=2,earth=1,metal=1,water=2)
        r=assemble_lack(self.p)
        self.assertFalse(any(f['card_id'].startswith(('element.','symbol.')) for f in r['fragments']))

    def test_known_ambiguity_never_removes_hour(self):
        self.unknown_pair()
        self.p['strength']['caveats']=[]
        r=assemble_lack(self.p)
        self.assertFalse(r['parts']['element']['hour_excluded'])
        self.assertIsNone(r['parts']['element']['selection'])

    def test_family_fallback_golden_and_all_facts_consistent(self):
        r=assemble_lack(fixtures()['unknown_classified'])
        self.assertTrue(r['parts']['family']['hour_excluded'])
        self.assertTrue(all(sum(row.values())==5 for row in r['parts']['family']['counts']))
        r=assemble_lack(self.p)
        self.assertFalse(r['parts']['family']['hour_excluded'])

    def test_saved_four_and_valid_pointers(self):
        from reading import pointer
        saved=json.loads(Path(__file__).with_name('goldens-v11-lack.json').read_text(encoding='utf-8'))['cases']
        self.assertEqual(len(saved),4)
        for c in saved:
            p=fixtures()[c['fixture']]
            # JSON converts tuples to arrays, so compare the serialized projection.
            actual=json.loads(json.dumps(dict(fixture=c['fixture'],**assemble_lack(p)),ensure_ascii=False))
            self.assertEqual(c,actual)
            for fragment in c['fragments']:
                for ref in fragment['evidence_refs']:pointer(p,ref)

    def test_too_short_omits_topic_without_padding(self):
        from copy import deepcopy
        cards=load_lack_cards()
        cards=deepcopy(cards)
        # Mutation is in-memory test data only; pinned source is never edited.
        cards['symbol']['template_missing']=''
        for element in cards['element']['missing'].values():element.update(text='',habit='')
        for family in cards['family']['missing'].values():family.update(text='',practice='')
        with patch('lack_topics.load_lack_cards',return_value=cards):r=assemble_lack(self.p)
        self.assertEqual(r['body'],'')
        self.assertIn('insufficient_information',r['reasons'])


if __name__=='__main__':unittest.main()
