"""v17f: prose-only delta, pinned runtime, twelve-card validation table."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import unittest

import zodiac_topics as zodiac

PIN='b469ef6c01a3aa532bb70414060b1670ff44004858dec83cf227210f59a8f0bb'
OLD_PIN='2c43deb4ddd88f5e21491b13ca3d9c3149278f14e6d9c33a51c2864b3c65f564'
ROOT=Path(__file__).resolve().parent.parent


def previous(path):
    return subprocess.check_output(['git','show','494f13b:'+path],cwd=ROOT)


class ZodiacProseOnlyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw=(ROOT/'cards/zodiac-cards-draft-v0.1.json').read_bytes()
        assert hashlib.sha256(raw).hexdigest()==PIN
        cls.cards=json.loads(raw)
        cls.old=json.loads(previous('cards/zodiac-cards-draft-v0.1.json'))

    def test_exact_approved_fields_and_prefix_only_changes(self):
        restored=copy.deepcopy(self.cards)
        changed_strength=[]
        for branch in self.cards['branches']:
            old=self.old['personality']['cards'][branch]
            new=self.cards['personality']['cards'][branch]
            if old['strength']!=new['strength']: changed_strength.append(branch)
            self.assertEqual(new['love'],old['love'].removeprefix('연애에서는 '))
            if branch not in ('chen','shen'):
                self.assertEqual(new['work'],old['work'].removeprefix('일에서는 '))
            else:
                self.assertNotEqual(new['work'],old['work'].removeprefix('일에서는 '))
                self.assertFalse(new['work'].startswith('일에서는 '))
            for key in ('strength','love','work'):
                restored['personality']['cards'][branch][key]=old[key]
            old_year=self.old['yearly']['2027']['cards'][branch]
            self.assertEqual(self.cards['yearly']['2027']['cards'][branch]['money'],old_year['money'].removeprefix('돈에서는 '))
            restored['yearly']['2027']['cards'][branch]['money']=old_year['money']
        self.assertEqual(set(changed_strength),set(self.cards['branches'])-{'si'})
        self.assertEqual(self.cards['version'],'0.3.1')
        self.assertEqual(self.cards['changelog'][1:],self.old['changelog'])
        self.assertTrue(self.cards['changelog'][0].startswith('v0.3.1:'))
        restored['version']=self.old['version'];restored['changelog']=self.old['changelog']
        self.assertEqual(restored,self.old,'Unapproved field or structure changed')

    def test_runtime_only_pin_changes(self):
        self.assertEqual(zodiac.ZODIAC_HASH,PIN)
        old=previous('prototype/zodiac_topics.py').decode('utf-8')
        new=(ROOT/'prototype/zodiac_topics.py').read_text(encoding='utf-8')
        self.assertEqual(new,old.replace(OLD_PIN,PIN))
        for name in ('local_web.html','local_web.py'):
            approved=subprocess.check_output(['git','show','313424c:prototype/'+name],cwd=ROOT)
            self.assertEqual(approved,previous('prototype/'+name))

    def test_twelve_cards_and_exact_report_counts(self):
        report=(ROOT/'REPORT-v17f.md').read_text(encoding='utf-8')
        years={branch:[] for branch in self.cards['branches']}
        for branch,meta in self.cards['branches'].items():
            with self.subTest(branch=branch):
                item=zodiac.assemble_zodiac(branch,self.cards,years)
                result=zodiac.check_zodiac(item,branch,self.cards,years)
                self.assertTrue(result['passed'],result)
                p=result['personality']['character_count'];y=result['yearly']['character_count']
                self.assertIn(f"|{meta['label']}|{p}|{y}|통과|",report)
                for key in ('personality','yearly'):
                    self.assertNotIn(item[key],report,'No prose appendix requested')


if __name__=='__main__': unittest.main()
