"""Synthetic-only me-card contracts. Never persist personal inputs."""
import copy
import hashlib
import unittest
from unittest.mock import patch

from reading import assemble, MATERIALS, STEMS
from test_reading import fixtures
from me import load_me_cards, build_me, assemble_me, select_me, check_me, project_me


class MeTests(unittest.TestCase):
    def setUp(self):
        self.payload=copy.deepcopy(fixtures()['ordinary'])
        self.cards=load_me_cards()

    def test_pin_and_existing_nine(self):
        self.assertEqual(self.cards['version'],'0.1.2')
        with patch('me.ME_HASH','bad'),self.assertRaises(ValueError): load_me_cards()
        import subprocess
        names=['reading-cards-draft-v0.3','topic-cards-draft-v0.1','life-topic-cards-draft-v0.1',
               'lack-cards-draft-v0.1','flow-cards-draft-v0.1','report-cards-draft-v0.1',
               'zodiac-cards-draft-v0.1','newyear-cards-draft-v0.1','menu-cards-draft-v0.1']
        approved_v19c={
            'flow-cards-draft-v0.1':'75b05ef9a317117d85d0bf5ddad34a0c3665d79dd40b5a059c5dd46c19548ef9',
            'life-topic-cards-draft-v0.1':'c23335068fecee24814c8b7d0ff68eeec07da3a5485cb62dd85df35912cdd846',
            'menu-cards-draft-v0.1':'71faad23fd014e8f0ba01cf7a0aece1b1385ea53bdc0625d964e3f487cf0ee6e'}
        for name in names:
            if name in approved_v19c:
                self.assertEqual(hashlib.sha256((MATERIALS/(name+'.json')).read_bytes()).hexdigest(),approved_v19c[name])
                continue
            raw=subprocess.check_output(['git','show','80e1b15:cards/'+name+'.json'],cwd=MATERIALS.parent)
            self.assertEqual(hashlib.sha256(raw).digest(),hashlib.sha256((MATERIALS/(name+'.json')).read_bytes()).digest())

    def test_existing_selection_and_immutable_cli(self):
        before=copy.deepcopy(self.payload); base=assemble(self.payload)
        s=select_me(self.payload)
        self.assertEqual((s['first'],s['second'],s['balance'],s['flow']),('pian_yin','zheng_yin','dominant_fire','peer'))
        build_me(self.payload)
        self.assertEqual(self.payload,before);self.assertEqual(assemble(self.payload),base)

    def test_all_ten_days_and_ten_gods(self):
        selection=select_me(self.payload)
        for day in STEMS:
            for god in self.cards['ten_god']:
                s=dict(selection,portraits=[dict(day=day,label='')],first=god,second='zheng_cai')
                r=assemble_me(s,self.cards)
                self.assertIn(self.cards['day_master'][day],r['draft_body'])
                self.assertIn(self.cards['ten_god'][god]['light'],r['draft_body'])
                self.assertEqual(r['status'],'ok',(day,god,r['validation']))

    def test_same_second_omitted_and_relation_priority(self):
        s=select_me(self.payload);s.update(second=s['first'],relations=['branch_punishment','branch_clash','stem_combination_day_master'])
        r=assemble_me(s,self.cards)
        self.assertNotIn('그러면서도',r['draft_body'])
        self.assertEqual(r['selected_relation'],'stem_combination_day_master')
        for kinds,want in [(['branch_punishment','branch_clash'],'branch_clash'),(['branch_punishment'],'branch_punishment')]:
            r=assemble_me(dict(s,relations=kinds),self.cards)
            self.assertEqual(r['selected_relation'],want)
            self.assertEqual(r['relation_text'].count('.'),1)
        r=assemble_me(dict(s,relations=['stem_combination_other','branch_six_combination','branch_three_combination']),self.cards)
        self.assertIsNone(r['selected_relation']);self.assertNotIn('relation_shine',r['fragments'])

    def test_no_current_luck_and_abstained_strength(self):
        self.payload['current_luck']={'status':'abstain'};self.payload['strength']['status']='abstain'
        r=build_me(self.payload)
        self.assertNotIn('### 지금 지나는 10년',r['draft_body'])
        self.assertFalse(any(x.startswith('strength.') for x in r['fragments']))

    def test_unknown_same_and_different_days(self):
        self.payload['strength'].setdefault('caveats',[]).append('출생 시각 미상')
        r=build_me(self.payload)
        self.assertTrue(r['birth_time_unknown']);self.assertNotIn('그러면서도',r['draft_body'])
        self.assertEqual(r['validation']['minimum'],250)
        p=fixtures()['unknown_classified'];s=select_me(p);r=build_me(p)
        self.assertGreater(len({x['day'] for x in s['portraits']}),1)
        self.assertIsNone(s['first']);self.assertIsNone(s['balance'])
        for item in s['portraits']:
            self.assertIn(self.cards['day_master'][item['day']],r['draft_body'])
            self.assertIn(item['label'],r['draft_body'])
        self.assertNotIn('### 이런 사람이에요',r['draft_body'])
        self.assertEqual(r['status'],'ok',r['validation'])
        from me import section_text
        self.assertEqual(r['validation']['character_count'],len('\n\n'.join(section_text(x) for x in r['sections'])))

    def test_length_boundaries_and_unit_checks(self):
        for unknown,minimum in [(False,450),(True,250)]:
            for count,want in [(minimum-1,False),(minimum,True),(1550,True),(1551,False)]:
                self.assertEqual(check_me([dict(label='',body='가'*count)],'',unknown)['length_passed'],want)
        sections=[dict(label='',body='가'*450)]
        self.assertFalse(check_me(sections,'반드시',False)['passed'])
        self.assertFalse(check_me(sections,'첫 10년',False)['passed'])
        self.assertFalse(check_me([dict(label='',body='십신 '+'가'*450)],'',False)['passed'])
        self.assertFalse(check_me([dict(label='',body='왜 그래요? '+'가'*450)],'',False)['passed'])
        self.assertFalse(check_me([dict(label='',body='같은 결이에요. '+'가'*450)],'',False)['passed'])
        r=build_me(self.payload);self.assertTrue(r['validation']['passed'],r['validation'])
        for word in ('결과','결정','결론'):
            self.assertTrue(check_me([dict(label='',body=word+'가'*450)],'',False)['passed'])

    def test_only_existing_selected_relations_and_candidate_agreement(self):
        c=self.payload['calculation']['data']['candidates'][0]
        edge=dict(edge_type='visible_stem_combination_candidate',support_status='active',production_eligible=True,
                  from_node_id='node:day:stem',to_node_id='node:year:stem',attributes={'day_master_involved':True})
        c['relations'].append(edge)
        # Existing reading may trim its combination for its own length budget;
        # me never revives a fragment removed from that source result.
        source=assemble(self.payload)
        expected=any(f['template_id']=='observed_day_combination_v02' for x in source['sections'] for f in x['fragments'])
        self.assertEqual('stem_combination_day_master' in select_me(self.payload)['relations'],expected)
        edge['production_eligible']=False
        self.assertNotIn('stem_combination_day_master',select_me(self.payload)['relations'])
        c2=copy.deepcopy(c);c2['candidate_id']='synthetic-other';c2['relations']=[]
        self.payload['calculation']['data']['candidates'].append(c2)
        self.assertEqual(select_me(self.payload)['relations'],[])

    def test_parent_and_projection(self):
        self.payload['calculation']['status']='abstain'
        r=build_me(self.payload);self.assertEqual(r['status'],'abstain')
        self.assertEqual(set(project_me(r)),{'status','body','headline','sections'})
        self.assertEqual(project_me(r)['sections'],[])

    def test_newyear_display_dates_preserve_metadata(self):
        from newyear import project_newyear
        period=dict(start_date='2026-12-07',end_date='2027-01-05',end_term=dict(normalized='2027-01-05T23:10:00+09:00'))
        month=dict(status='abstain',headline='',body='보류',period=period)
        result=dict(default='year',disclaimer='',tabs=[dict(key='year',label='올해',status='ok',body='',sections=[],months=[month])])
        before=copy.deepcopy(result)
        row=project_newyear(result)['tabs'][0]['months'][0]
        self.assertEqual(row['period_label'],'12월 7일 ~ 1월 4일')
        self.assertEqual(row['end_date'],'2027-01-05');self.assertEqual(result,before)
        period['end_term']['normalized']='2027-01-06T00:00:00+09:00'
        self.assertEqual(project_newyear(result)['tabs'][0]['months'][0]['period_label'],'12월 7일 ~ 1월 5일')


if __name__=='__main__': unittest.main()
