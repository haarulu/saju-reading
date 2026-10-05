"""v17d: pinned UI copy, safe initial bootstrap, unchanged shared screen."""
import copy
import json
from pathlib import Path
import re
import subprocess
import unittest
from unittest.mock import patch

import zodiac_topics as zodiac
from test_v14_web import running, request

PIN='b469ef6c01a3aa532bb70414060b1670ff44004858dec83cf227210f59a8f0bb'
ROOT=Path(__file__).resolve().parent.parent


class ZodiacUiTests(unittest.TestCase):
    def test_pin_and_ui_projection(self):
        self.assertEqual(zodiac.ZODIAC_HASH,PIN)
        cards=zodiac.load_zodiac_cards()
        self.assertEqual(cards['version'],'0.3.1')
        self.assertEqual(zodiac.build_zodiac()['ui_text'],cards['ui_text'])

    def test_ui_units_and_invalid_ui_rejected(self):
        with patch.object(zodiac,'ZODIAC_HASH',PIN):
            cards=zodiac.load_zodiac_cards()
        for key in cards['ui_text']:
            bad=copy.deepcopy(cards);bad['ui_text'][key]+=' 99점이에요.'
            with self.subTest(key=key),patch.object(zodiac,'load_zodiac_cards',return_value=bad),self.assertRaises(ValueError):
                zodiac.load_zodiac_ui()

    def test_initial_html_bootstrap_equals_post_ui_without_birth(self):
        with patch.object(zodiac,'ZODIAC_HASH',PIN),running() as server:
            code,headers,raw=request(server,'GET','/')
            self.assertEqual(code,200)
            self.assertIn('no-store',headers['Cache-Control'])
            page=raw.decode('utf-8')
            match=re.search(r'const ZODIAC_UI=(.*?);\n',page)
            self.assertIsNotNone(match,'No pinned UI before the first POST')
            initial=json.loads(match.group(1))
            code,_,raw=request(server,path='/api/zodiac',body={})
            self.assertEqual(code,200)
            self.assertEqual(initial,json.loads(raw)['ui_text'])
            self.assertEqual(initial,zodiac.load_zodiac_cards()['ui_text'])
            self.assertNotIn('tradition_note',page)

    def test_shared_markup_and_non_ui_cards_unchanged(self):
        previous='0680a24:'
        old_html=subprocess.check_output(['git','show',previous+'prototype/local_web.html'],cwd=ROOT).decode('utf-8')
        # Historical v17d-only delta; v18 explicitly changes the shared menu UI.
        new_html=subprocess.check_output(['git','show','eb0f842:prototype/local_web.html'],cwd=ROOT).decode('utf-8')
        self.assertEqual(old_html.split('<script nonce=')[0],new_html.split('<script nonce=')[0])
        old=json.loads(subprocess.check_output(['git','show',previous+'cards/zodiac-cards-draft-v0.1.json'],cwd=ROOT))
        # Retain the historical v17d-only delta; v17e checks today's authored additions.
        new=json.loads(subprocess.check_output(['git','show','eb0f842:cards/zodiac-cards-draft-v0.1.json'],cwd=ROOT))
        for key,value in old.items():
            if key not in ('version','changelog','ui_text_rule'):
                self.assertEqual(new[key],value,key)

    def test_bootstrap_escapes_script_closing_and_pin_failure_is_private(self):
        ui={'empty':'</script><script>PRIVATE_SENTINEL</script>\u2028&'}
        with patch('local_web.load_zodiac_ui',return_value=ui),running() as server:
            code,_,raw=request(server,'GET','/')
            self.assertEqual(code,200)
            page=raw.decode('utf-8')
            self.assertNotIn('</script><script>PRIVATE_SENTINEL',page)
            match=re.search(r'const ZODIAC_UI=(.*?);\n',page)
            self.assertEqual(json.loads(match.group(1)),ui)
        with patch('local_web.load_zodiac_ui',side_effect=ValueError('PRIVATE_SENTINEL')),running() as server:
            code,_,raw=request(server,'GET','/')
            self.assertEqual(code,500)
            self.assertNotIn(b'PRIVATE_SENTINEL',raw)


if __name__=='__main__': unittest.main()
