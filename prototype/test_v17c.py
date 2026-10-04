"""v17c authored UI sentences and approved zodiac prose delta only."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

import zodiac_topics as zodiac

PIN='b469ef6c01a3aa532bb70414060b1670ff44004858dec83cf227210f59a8f0bb'
ROOT=Path(__file__).resolve().parent.parent


class ZodiacCopyTests(unittest.TestCase):
    def test_runtime_pin(self):
        self.assertEqual(zodiac.ZODIAC_HASH,PIN)
        self.assertEqual(zodiac.load_zodiac_cards()['version'],'0.3.1')

    def test_only_approved_card_delta(self):
        old=json.loads(subprocess.check_output(['git','show','9111cf8:cards/zodiac-cards-draft-v0.1.json'],cwd=ROOT))
        # Preserve the historical v17c delta; v17e tests the newer expansion separately.
        new=json.loads(subprocess.check_output(['git','show','eb0f842:cards/zodiac-cards-draft-v0.1.json'],cwd=ROOT))
        self.assertEqual(hashlib.sha256((ROOT/'cards/zodiac-cards-draft-v0.1.json').read_bytes()).hexdigest(),PIN)
        prior=copy.deepcopy(old['yearly']['2027']['cards'])
        for key in ('yin','mao','chen','si','wu','shen','you','xu','hai'):
            prior[key]['text']=prior[key]['text'].replace('올해 기운','정미년 기운')
        prior['yin']['practice']=prior['yin']['practice'].replace('올해 꼭','이 해에 꼭')
        prior['wei']['practice']=prior['wei']['practice'].replace('올해의','정미년의')
        self.assertEqual(prior,new['yearly']['2027']['cards'])
        for key in ('personality','branches','zodiac_basis','checks','required_disclaimer','excluded'):
            self.assertEqual(old[key],new[key])

    def test_preview_label_is_projected_and_checked(self):
        with patch.object(zodiac,'ZODIAC_HASH',PIN):
            cards=zodiac.load_zodiac_cards()
            self.assertEqual(zodiac.build_zodiac()['preview_label'],cards['yearly']['2027']['preview_label'])
            cards['yearly']['2027']['preview_label']+=' 99점이에요.'
            with patch.object(zodiac,'load_zodiac_cards',return_value=cards),self.assertRaises(ValueError):
                zodiac.build_zodiac()

    def test_actual_rendered_ui_only_card_sentences(self):
        # Pin substitution only lets the pre-change DOM run for the red phase.
        with patch.object(zodiac,'ZODIAC_HASH',PIN):
            data=dict(catalog=zodiac.build_zodiac(),source=zodiac.load_zodiac_cards())
            data['appendix_source']=json.loads(subprocess.check_output(['git','show','494f13b:cards/zodiac-cards-draft-v0.1.json'],cwd=ROOT))
        result=subprocess.run(['node',str(Path(__file__).with_name('test_v17c_dom.js'))],
                              input=json.dumps(data,ensure_ascii=False),text=True,encoding='utf-8',
                              capture_output=True,timeout=30)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)


if __name__=='__main__': unittest.main()
