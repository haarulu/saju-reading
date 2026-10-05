"""v17e expanded authored zodiac cards; no birth or status input."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

import zodiac_topics as zodiac
from flow_topics import prose
from topics import check_topic

PIN='b469ef6c01a3aa532bb70414060b1670ff44004858dec83cf227210f59a8f0bb'
ROOT=Path(__file__).resolve().parent.parent


class ExpandedZodiacTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw=(ROOT/'cards/zodiac-cards-draft-v0.1.json').read_bytes()
        assert hashlib.sha256(raw).hexdigest()==PIN
        cls.cards=json.loads(raw)
        cls.years={branch:[] for branch in cls.cards['branches']}

    def item(self,branch='wu',cards=None):
        return zodiac.assemble_zodiac(branch,cards or self.cards,self.years)

    def test_runtime_pin(self):
        self.assertEqual(zodiac.ZODIAC_HASH,PIN)
        self.assertEqual(zodiac.load_zodiac_cards()['version'],'0.3.1')

    def test_all_twelve_exact_order_both_status_cases_and_units(self):
        for branch,meta in self.cards['branches'].items():
            item=self.item(branch)
            for kind,section,keys in [('personality',self.cards['personality'],('traits','strength','love','work','care')),
                                     ('yearly',self.cards['yearly']['2027'],('text','love','money','work','practice'))]:
                with self.subTest(branch=branch,kind=kind):
                    expected=section['layout'].format(year='2027',label=meta['label'],**section['cards'][branch])
                    self.assertEqual(item[kind],expected)
                    self.assertEqual(prose(item[kind]),' '.join(section['cards'][branch][k] for k in keys))
            for phrase in ('만나는 사람이 있다면','혼자라면','회사에 다닌다면','내 일을 하거나 준비 중이라면'):
                self.assertEqual(item['yearly'].count(phrase),1)
            self.assertTrue(zodiac.check_zodiac(item,branch,self.cards,self.years)['passed'])
            self.assertNotIn('tradition_note',json.dumps(item))

    def test_length_edges_without_accepting_noncard_text(self):
        item=self.item()
        for kind,limits in [('personality',[150,450]),('yearly',[250,650])]:
            self.assertEqual(self.cards['checks']['length'][kind],limits)
            low,high=limits
            for size,valid in [(low-1,False),(low,True),(high,True),(high+1,False)]:
                with self.subTest(kind=kind,size=size):
                    changed=dict(item,**{kind:item[kind].split('\n')[0]+'\n'+'가'*size})
                    result=zodiac.check_zodiac(changed,'wu',self.cards,self.years)
                    self.assertEqual(result[kind]['length_passed'],valid)
                    self.assertFalse(result['passed'])

    def test_only_approved_expansion_and_shared_ui_unchanged(self):
        old=json.loads(subprocess.check_output(['git','show','eb0f842:cards/zodiac-cards-draft-v0.1.json'],cwd=ROOT))
        restored=copy.deepcopy(self.cards)
        for kind,section,prior,added in [
                ('personality',restored['personality'],old['personality'],('strength','love','work')),
                ('yearly',restored['yearly']['2027'],old['yearly']['2027'],('love','money','work'))]:
            section['layout']=prior['layout']
            for card in section['cards'].values():
                for key in added: card.pop(key)
        restored['yearly']['2027'].pop('status_rule')
        restored['checks']['unit']=old['checks']['unit']
        restored['checks']['length']=old['checks']['length']
        restored['version']=old['version'];restored['changelog']=old['changelog']
        self.assertEqual(restored,old)
        for name in ('local_web.html','local_web.py'):
            prior=subprocess.check_output(['git','show','eb0f842:prototype/'+name],cwd=ROOT)
            # Preserve the historical no-UI-change assertion, not a permanent UI freeze.
            approved=subprocess.check_output(['git','show','494f13b:prototype/'+name],cwd=ROOT)
            self.assertEqual(approved,prior)

    def test_subheadings_excluded_from_body_but_never_from_lexical_checks(self):
        item=self.item()
        with patch.object(zodiac,'check_topic',wraps=check_topic) as checker:
            result=zodiac.check_zodiac(item,'wu',self.cards,self.years)
        self.assertTrue(result['passed'])
        self.assertEqual(checker.call_args_list[0].args,(prose(item['personality']),150,450))
        self.assertEqual(checker.call_args_list[1].args,(prose(item['yearly']),250,650))
        for heading in ('99점','반드시','이런가요?','정인 편인 비견'):
            cards=copy.deepcopy(self.cards)
            cards['personality']['layout']=cards['personality']['layout'].replace('**강점**','**'+heading+'**')
            bad=self.item(cards=cards)
            checked=zodiac.check_zodiac(bad,'wu',cards,self.years)
            with self.subTest(heading=heading):
                self.assertTrue(checked['exact_card_passed'])
                self.assertFalse(checked['headings_passed'])
                self.assertFalse(checked['passed'])

    def test_missing_added_field_is_not_silently_omitted(self):
        for section,keys in [('personality',('strength','love','work')),('yearly',('love','money','work'))]:
            for key in keys:
                cards=copy.deepcopy(self.cards)
                target=cards[section] if section=='personality' else cards[section]['2027']
                del target['cards']['wu'][key]
                with self.subTest(section=section,key=key),self.assertRaises(KeyError): self.item(cards=cards)

    def test_appendix_has_every_full_card_in_branch_order(self):
        # Historical full appendix stays tied to its approved v0.3.0 source.
        cards=json.loads(subprocess.check_output(['git','show','494f13b:cards/zodiac-cards-draft-v0.1.json'],cwd=ROOT))
        report=(ROOT/'REPORT-v17e.md').read_text(encoding='utf-8').split('## 부록 — 열두 띠 전문')[1]
        position=-1
        for branch,meta in self.cards['branches'].items():
            marker='## '+meta['label']+' — 성격과 정미년'
            found=report.index(marker)
            self.assertGreater(found,position);position=found
            section=report[found:].split('\n## ',1)[0]
            item=self.item(branch,cards)
            self.assertIn(item['personality'],section)
            self.assertIn(item['yearly'],section)


if __name__=='__main__': unittest.main()
