"""v13 A: approved card revision, retaining deterministic assembly rules."""
import unittest
from life_topics import LIFE_HASH, load_life_cards, assemble_life
from test_reading import fixtures


class V13LifeTests(unittest.TestCase):
    def test_approved_hash_and_version(self):
        self.assertEqual(LIFE_HASH,'c23335068fecee24814c8b7d0ff68eeec07da3a5485cb62dd85df35912cdd846')
        self.assertEqual(load_life_cards()['version'],'0.2.2')

    def test_updated_wording_keeps_context_specific_meaning(self):
        cards=load_life_cards()
        self.assertEqual(cards['money']['strength']['junghwa_sin_yak'],
                         '힘이 바깥으로 살짝 기운 사주라, 여러 일을 한꺼번에 벌이면 관리가 버거워져요.')
        self.assertTrue(cards['money']['peer_link'][2].endswith('미리 갈라 두면 덜 흔들려요.'))
        self.assertTrue(cards['work']['partnership'][2].startswith('사람을 모아 일을 키우는 데는'))
        self.assertEqual(cards['money']['practice']['none'],
                         '휴대폰 메모장이나 가계부 앱에 한 달 동안 들어온 돈과 나간 돈을 적어 보세요.')

    def test_all_twelve_life_sections_pass(self):
        for key in ('ordinary','unknown_classified','ipchun_before','lunar_1940'):
            for topic in ('love','money','work'):
                with self.subTest(fixture=key,topic=topic):
                    r=assemble_life(fixtures()[key],topic)
                    self.assertEqual(r['status'],'ok')
                    self.assertTrue(r['validation']['passed'])


if __name__=='__main__': unittest.main()
