"""Life topics: deterministic authored fragments and explicit abstention."""
import copy
import json
import contextlib
import io
from pathlib import Path
import unittest
from unittest.mock import patch
from test_reading import fixtures
from life_topics import assemble_life, load_life_cards, check_life, wealth_pattern, candidate_rows


class LifeTests(unittest.TestCase):
    def setUp(self):
        self.p = copy.deepcopy(fixtures()['ordinary'])

    def test_hash_pin(self):
        self.assertEqual(load_life_cards()['version'], '0.2.2')
        with patch('life_topics.LIFE_HASH', 'wrong'), self.assertRaises(ValueError): load_life_cards()

    def test_wealth_four_patterns(self):
        for a,b,want in ((0,0,'none'),(1,0,'pian_only'),(0,1,'zheng_only'),(1,1,'both')):
            self.assertEqual(wealth_pattern({'pian_cai':a,'zheng_cai':b}),want)

    def test_parent_abstention(self):
        self.p['calculation']['status']='abstain'
        for topic in ('love','money','work'):
            self.assertEqual(assemble_life(self.p,topic)['body'],'')

    def test_deterministic_closed_fragments_and_input_unchanged(self):
        before=copy.deepcopy(self.p)
        for topic in ('love','money','work'):
            r=assemble_life(self.p,topic)
            self.assertEqual(r,assemble_life(self.p,topic))
            self.assertEqual(r['draft_body'],(r['headline']['text']+'\n\n' if r['headline'] else '')+' '.join(f['text'] for f in r['fragments']))
            self.assertTrue(all(f['basis']=='stems_and_branch_main' for f in r['fragments'] if f['count_based']))
        self.assertEqual(self.p,before)

    def test_numeric_exception_exact_flow_only(self):
        cards=load_life_cards()
        text=cards['love']['flow']['peer']
        f=dict(card_id='love.flow.peer',text=text)
        self.assertTrue(check_life(text,[f],cards)['no_numeric_score'])
        self.assertFalse(check_life(text,[],cards)['no_numeric_score'])
        self.assertFalse(check_life(text+' 20',[f],cards)['no_numeric_score'])
        self.assertFalse(check_life(text,[dict(f,text=text+' changed')],cards)['no_numeric_score'])

    def test_question_forbidden_and_length(self):
        for text in ('짧아요.','가'*651,'가'*150+' 건강','가'*150+' 질문?','가'*150+' 맞나요?'):
            self.assertFalse(check_life(text,[],load_life_cards())['passed'])

    def test_missing_branch_no_false_zero_claim(self):
        c=self.p['calculation']['data']['candidates'][0]
        c['facts']['day']['hidden_stems']=[]
        r=assemble_life(self.p,'money')
        self.assertFalse(any(f['card_id'].startswith('money.pattern') for f in r['fragments']))
        self.assertTrue(any(o['reason']=='incomplete_count_basis' for o in r['omissions']))

    def test_unknown_uses_original_counts_for_nonopener_fragments(self):
        p=copy.deepcopy(fixtures()['unknown_classified'])
        r=assemble_life(p,'work')
        self.assertTrue(all(not row['hour_excluded'] for row in r['count_details'] if row))

    def test_strength_abstention_only_removes_strength(self):
        self.p['strength']['status']='abstain'
        for topic in ('money','work'):
            r=assemble_life(self.p,topic)
            self.assertFalse(any(f['card_id'].startswith(('money.strength','work.finish')) for f in r['fragments']))

    def test_no_luck_no_flow(self):
        self.p['current_luck']={'status':'abstain'}
        for topic in ('love','work'):
            self.assertFalse(any('.flow.' in f['card_id'] for f in assemble_life(self.p,topic)['fragments']))

    def test_work_thresholds_and_partnership(self):
        mapping=load_life_cards()['counting']['family_of_ten_god']
        candidates,original=candidate_rows(self.p,mapping)
        for output,power,peer,wealth,rob,resource,want in (
                (0,3,2,0,0,0,'structure'),(1,2,2,1,0,1,'independent'),(2,1,1,0,1,1,'balanced')):
            row=copy.deepcopy(original[0])
            row['families'].update(output=output,power=power,peer=peer,wealth=wealth,resource=resource)
            row['ten_gods']['jie_cai']=rob
            with patch('life_topics.candidate_rows',return_value=(candidates,[row])):
                ids=[f['card_id'] for f in assemble_life(self.p,'work')['fragments']]
            self.assertIn('work.autonomy.'+want,ids)
            self.assertIn('work.output_level.'+('zero','one','two_plus')[output],ids)
            self.assertEqual('work.partnership' in ids, bool(rob or peer and wealth))
            self.assertEqual('work.resource_link' in ids, bool(resource))

    def test_disagreeing_fragment_is_omitted_without_hour_retry(self):
        mapping=load_life_cards()['counting']['family_of_ten_god']
        candidates,rows=candidate_rows(self.p,mapping)
        rows.append(copy.deepcopy(rows[0]))
        rows[0]['families']['output']=0
        rows[1]['families']['output']=2
        with patch('life_topics.candidate_rows',return_value=(candidates*2,rows)):
            r=assemble_life(self.p,'work')
        self.assertFalse(any(f['card_id'].startswith('work.output_level') for f in r['fragments']))

    def test_transition_flow_omitted(self):
        luck=self.p.get('current_luck',{}).get('data') or {}
        for row in luck.get('candidate_results',[]):
            for interval in row.get('intervals',[]):
                interval['choices']*=2
        self.assertFalse(any('.flow.' in f['card_id'] for f in assemble_life(self.p,'love')['fragments']))

    def test_missing_day_main_only_removes_day_fragment(self):
        self.p['calculation']['data']['candidates'][0]['facts']['day']['hidden_stems']=[]
        r=assemble_life(self.p,'love')
        self.assertFalse(any(f['card_id'].startswith('love.day_branch') for f in r['fragments']))

    def test_saved_twelve_outputs(self):
        saved=json.loads(Path(__file__).with_name('goldens-v19c-life.json').read_text(encoding='utf-8'))['cases']
        self.assertEqual(len(saved),12)
        for c in saved:
            from check_v16_goldens import life_snapshot
            actual=dict(fixture=c['fixture'],**assemble_life(fixtures()[c['fixture']],c['topic']))
            snapshot=life_snapshot(actual)
            self.assertEqual({key:c[key] for key in snapshot},snapshot)
            self.assertEqual(c['card_ids'],[f['card_id'] for f in actual['fragments']])
            self.assertEqual(c['character_count'],len(actual['body']))

    def test_cli_legacy_relationship_rejected_and_failed_life_keeps_base(self):
        import run_reading as cli
        with self.assertRaises(cli.InputError):
            cli.parse_request(['--date','1990-05-17','--place','126.978','--gender','male','--topic','relationship'])
        out=io.StringIO()
        with patch.object(cli,'load_engine',return_value=lambda _:self.p), \
                patch('life_topics.assemble_life',return_value={'status':'abstain'}), contextlib.redirect_stdout(out):
            self.assertEqual(cli.main(['--date','1990-05-17','--place','126.978','--gender','male','--topic','money']),0)
        self.assertNotIn('\n돈\n',out.getvalue())


if __name__=='__main__': unittest.main()
