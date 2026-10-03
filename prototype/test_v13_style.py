"""Literal style bans reach every renderer; synthetic text only."""
import copy
import json
import unittest
from reading import MATERIALS, assemble, validate
from topics import check_topic
from life_topics import check_life, load_life_cards
from lack_topics import check_lack
from flow_topics import check_flow
from test_reading import fixtures


PATTERNS=('일이 생길 수','필요해지','자리에 설','할 일이 생기기 쉬워')


class StyleTests(unittest.TestCase):
    def test_basic_rejects_each_literal_pattern(self):
        source=fixtures()['ordinary']
        original=assemble(source)
        for pattern in PATTERNS:
            with self.subTest(pattern=pattern):
                result=copy.deepcopy(original)
                result['body']+=' '+pattern+'.'
                checks=validate(source,result)
                self.assertIn(pattern,checks['forbidden_matches'])
                self.assertFalse(checks['safety_passed'])

    def test_all_topic_checkers_reject_each_literal_pattern(self):
        cards=load_life_cards()
        checks=(check_topic,lambda b:check_life(b,[],cards),check_lack,
                lambda b:check_flow(b,'year',True),lambda b:check_flow(b,'month',False))
        for check in checks:
            for pattern in PATTERNS:
                with self.subTest(check=check,pattern=pattern):
                    result=check('가'*160+' '+pattern+'.')
                    self.assertIn(pattern,result['forbidden_matches'])
                    self.assertFalse(result['passed'])

    def test_flow_headings_are_not_exempt(self):
        for pattern in PATTERNS:
            result=check_flow('### 올해 · '+pattern+'\n\n'+'가'*160+'해요.','year',False)
            self.assertFalse(result['headings_passed'])
            self.assertFalse(result['passed'])

    def test_similar_approved_phrases_are_not_banned(self):
        body='하기 쉬워요. 일이 많아져요. 필요한 것을 골라 보세요.'
        self.assertTrue(check_topic(body,0,250)['forbidden_passed'])

    def test_existing_life_card_collision_resolved_without_rewriting(self):
        cards=load_life_cards()
        text=cards['money']['peer_link'][2]
        self.assertIn('지기 쉬워요',text)
        result=check_life('가'*110+' '+text,[],cards)
        self.assertEqual(result['forbidden_matches'],[])
        self.assertTrue(result['passed'])
        self.assertEqual(load_life_cards()['money']['peer_link'][2],text)

    def test_card_scan_has_no_remaining_pattern_collisions(self):
        hits=[]
        def walk(value,path):
            if isinstance(value,dict):
                for key,item in value.items(): walk(item,path+'.'+key)
            elif isinstance(value,list):
                for index,item in enumerate(value): walk(item,path+'.'+str(index))
            elif isinstance(value,str):
                hits.extend((path,p) for p in PATTERNS if p in value)
        for file in sorted(MATERIALS.glob('*.json')):
            cards=json.loads(file.read_text(encoding='utf-8'))
            # Flow policy quotes prohibited examples; only year/month are renderable.
            if file.name=='flow-cards-draft-v0.1.json':
                cards={key:cards[key] for key in ('year','month')}
            walk(cards,file.name)
        self.assertEqual(hits,[])

    def test_declarative_endings_are_not_questions(self):
        for body in ('일이 늘어나요.', '빛나요.', '만나요.', '끝나요.', '힘이 나요.',
                     '그렇게 하나요.', '해 볼까요', '괜찮습니까'):
            with self.subTest(body=body):
                self.assertTrue(check_topic(body,0,250)['questions_passed'])

    def test_question_mark_sentence_endings_are_rejected(self):
        for body in ('늘어나요?', '맞나요? 다음 문장이에요.', '괜찮습니까?\n다음이에요.',
                     '해 볼까요？', '맞나요?   '):
            with self.subTest(body=body):
                self.assertFalse(check_topic(body,0,250)['questions_passed'])

    def test_internal_question_mark_is_not_a_sentence_ending(self):
        self.assertTrue(check_topic('가?나라는 표시예요.',0,250)['questions_passed'])

    def test_question_policy_reaches_all_topic_checkers(self):
        cards=load_life_cards()
        checks=(check_topic,lambda b:check_life(b,[],cards),check_lack,
                lambda b:check_flow(b,'year',True),lambda b:check_flow(b,'month',False))
        for check in checks:
            for ending,want in (('늘어나요.',True),('늘어나요?',False)):
                with self.subTest(check=check,ending=ending):
                    self.assertEqual(check('가'*160+' '+ending)['questions_passed'],want)


if __name__=='__main__': unittest.main()
