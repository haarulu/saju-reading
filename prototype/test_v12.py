"""Retained v0.1.1 selection regressions on the current approved cards."""
import copy
import unittest
from unittest.mock import patch
from test_reading import fixtures
from life_topics import assemble_life, load_life_cards, card_value, candidate_rows
from reading import variant

PIN='4df7d93ccab6a41b60204a64d5ef80f681f3bc8b046c350faea5ef0100248dc5'


class V12Tests(unittest.TestCase):
    def setUp(self):
        # Exercise the new schema even before the implementation's pin is updated.
        pin=patch('life_topics.LIFE_HASH',PIN)
        pin.start()
        self.addCleanup(pin.stop)
        self.cards=load_life_cards()
        self.p=copy.deepcopy(fixtures()['ordinary'])

    def test_arrays_use_base_variant_and_record_index(self):
        seen=set()
        for key in ('ordinary','unknown_classified','ipchun_before','lunar_1940'):
            p=fixtures()[key]
            candidates=p['calculation']['data']['candidates']
            for topic in ('love','money','work'):
                r=assemble_life(p,topic)
                for f in r['fragments']:
                    value=card_value(self.cards,f['card_id'])
                    if isinstance(value,list):
                        seen.add(f['card_id'])
                        expected=variant(value,candidates)
                        self.assertEqual(f['text'],expected)
                        self.assertEqual(value[f['variant_index']],expected)
        self.assertTrue({'love.tension.punishment','money.peer_link','work.partnership'}<=seen)

    def test_all_variant_indices_follow_known_pillar_sum(self):
        for index in range(3):
            p=copy.deepcopy(fixtures()['ipchun_before'])
            for c in p['calculation']['data']['candidates']:
                for pillar in c['pillars'].values():
                    pillar.update(stem_index0=0,branch_index0=0)
                c['pillars']['year']['stem_index0']=index
            seen=0
            for topic in ('love','money','work'):
                for f in assemble_life(p,topic)['fragments']:
                    options=card_value(self.cards,f['card_id'])
                    if isinstance(options,list):
                        self.assertEqual(f['variant_index'],index % len(options))
                        self.assertEqual(f['text'],options[index % len(options)])
                        seen+=1
            self.assertGreater(seen,0)

    def test_unknown_variant_ignores_noncommon_hour_and_candidate_order(self):
        p=copy.deepcopy(fixtures()['unknown_classified'])
        before=[assemble_life(p,t) for t in ('love','money','work')]
        p['calculation']['data']['candidates'].reverse()
        after=[assemble_life(p,t) for t in ('love','money','work')]
        for a,b in zip(before,after):
            self.assertEqual(a['body'],b['body'])
        candidates=p['calculation']['data']['candidates']
        options=self.cards['money']['peer_link']
        without_hour=copy.deepcopy(candidates)
        for c in without_hour: c['pillars'].pop('hour',None)
        self.assertEqual(variant(options,candidates),variant(options,without_hour))

    def test_output_first_when_pattern_abstains(self):
        r=assemble_life(fixtures()['unknown_classified'],'money')
        self.assertEqual(r['fragments'][0]['card_id'],'money.output_link.first')
        self.assertTrue(r['body'].startswith(self.cards['money']['output_link']['first']))

    def test_output_after_pattern(self):
        r=assemble_life(fixtures()['ipchun_before'],'money')
        ids=[f['card_id'] for f in r['fragments']]
        self.assertTrue(ids[0].startswith('money.pattern.'))
        self.assertIn('money.output_link.after_pattern',ids)

    def test_peer_first_removes_only_approved_prefix(self):
        candidates,rows=candidate_rows(self.p,self.cards['counting']['family_of_ten_god'])
        a=copy.deepcopy(rows[0])
        b=copy.deepcopy(a)
        for row in (a,b):
            row['families'].update(peer=1,output=0)
            row['ten_gods'].update(pian_cai=0,zheng_cai=0)
        b['ten_gods']['pian_cai']=1
        with patch('life_topics.candidate_rows',return_value=(candidates*2,[a,b])):
            r=assemble_life(self.p,'money')
        f=r['fragments'][0]
        self.assertEqual(f['card_id'],'money.peer_link')
        original=self.cards['money']['peer_link'][f['variant_index']]
        self.assertEqual(f['text'],original.removeprefix('다만 '))
        self.assertEqual(f['text_rule'],'money.peer_link_rule')

    def test_peer_keeps_prefix_after_output_without_pattern(self):
        r=assemble_life(fixtures()['unknown_classified'],'money')
        f=next(f for f in r['fragments'] if f['card_id']=='money.peer_link')
        self.assertTrue(f['text'].startswith('다만 '))
        self.assertNotIn('text_rule',f)

    def test_clash_priority_and_both_variants(self):
        for index in range(2):
            p=copy.deepcopy(self.p)
            c=p['calculation']['data']['candidates'][0]
            for pillar in c['pillars'].values(): pillar.update(stem_index0=0,branch_index0=0)
            c['pillars']['year']['stem_index0']=index
            c['relations']=[dict(edge_type=kind,support_status='active',production_eligible=True,
                                 from_node_id='node:year:branch',to_node_id='node:month:branch')
                            for kind in ('branch_clash','branch_punishment')]
            f=next(f for f in assemble_life(p,'love')['fragments'] if f['card_id'].startswith('love.tension'))
            self.assertEqual(f['card_id'],'love.tension.clash')
            self.assertEqual(f['text'],self.cards['love']['tension']['clash'][index])


if __name__=='__main__': unittest.main()
