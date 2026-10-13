"""Approved v19c prose and page-local identity deduplication; synthetic only."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

LIFE='c23335068fecee24814c8b7d0ff68eeec07da3a5485cb62dd85df35912cdd846'
MENU='71faad23fd014e8f0ba01cf7a0aece1b1385ea53bdc0625d964e3f487cf0ee6e'


class V19cTests(unittest.TestCase):
    def test_approved_pins(self):
        from life_topics import LIFE_HASH,load_life_cards
        from category_menu import MENU_HASH,load_menu_cards
        self.assertEqual((LIFE_HASH,MENU_HASH),(LIFE,MENU))
        self.assertEqual(load_life_cards()['version'],'0.2.2')
        self.assertEqual(load_menu_cards()['version'],'0.2.0')

    def test_actual_page_dedupe_and_mapping(self):
        import run_reading as cli
        from local_web import build_response
        from test_reading import fixtures
        from test_v14_web import FORM
        cli.load_engine()
        with patch('life_topics.LIFE_HASH',LIFE),patch('category_menu.MENU_HASH',MENU):
            result=build_response(dict(FORM,reference_date='2026-10-03'),calculate=lambda req:fixtures()['ordinary'])
        completed=subprocess.run(['node',str(Path(__file__).with_name('test_v18_dom.js'))],
            input=json.dumps(result,ensure_ascii=False),text=True,encoding='utf-8',capture_output=True)
        self.assertEqual(completed.returncode,0,completed.stdout+completed.stderr)
        for section in result['sections']:
            for fragment in section.get('display_fragments',[]):
                self.assertEqual(set(fragment),{'card_id','text'})
        self.assertTrue(next(s for s in result['sections'] if s['key']=='work')['display_fragments'])
        self.assertNotIn('evidence_refs',json.dumps(result))

    def test_new_goldens_only_change_flow_prose(self):
        from check_v19c_goldens import life_cases,read
        self.assertEqual(life_cases(),read('goldens-v19c-life.json'))

    def test_unapproved_fragment_change_fails(self):
        import check_v19c_goldens as golden
        from life_topics import assemble_life
        def altered(payload,topic):
            result=copy.deepcopy(assemble_life(payload,topic))
            result['fragments'][0]['text']+=' 허용하지 않은 문장'
            return result
        with patch.object(golden,'assemble_life',side_effect=altered),self.assertRaises(AssertionError):
            golden.life_cases()

    def test_all_ten_flow_fragments_pass_without_changing_other_fragments(self):
        from life_topics import assemble_life,load_life_cards
        from test_reading import fixtures
        cards=load_life_cards()
        for topic in ('love','work'):
            retained=None
            for family,text in cards[topic]['flow'].items():
                base=dict(sections=[dict(id='flow',card_ids=['flow.themes.'+family],evidence_refs=[])])
                with patch('life_topics.assemble',return_value=base): result=assemble_life(fixtures()['ordinary'],topic)
                self.assertEqual(result['status'],'ok',(topic,family,result['validation']))
                selected=[f for f in result['fragments'] if f['card_id'].startswith(topic+'.flow.')]
                self.assertEqual([(f['card_id'],f['text']) for f in selected],[(topic+'.flow.'+family,text)])
                other=[f for f in result['fragments'] if f not in selected]
                if retained is not None: self.assertEqual(other,retained)
                retained=other

    def test_card_diff_is_only_ten_flow_strings_and_revision_metadata(self):
        from life_topics import load_life_cards
        root=Path(__file__).resolve().parent.parent
        old=json.loads(subprocess.check_output(['git','show','bbd0ac8:cards/life-topic-cards-draft-v0.1.json'],cwd=root))
        current=load_life_cards()
        for topic in ('love','work'):
            self.assertEqual(set(old[topic]['flow']),set(current[topic]['flow']))
            self.assertEqual(len(current[topic]['flow']),5)
            for family in old[topic]['flow']: self.assertNotEqual(old[topic]['flow'][family],current[topic]['flow'][family])
            current[topic]['flow']=old[topic]['flow']
        current['version']=old['version'];current['changelog']=old['changelog']
        self.assertEqual(current,old)

    def test_old_goldens_and_other_cards_unchanged(self):
        root=Path(__file__).resolve().parent.parent
        names=subprocess.check_output(['git','ls-tree','-r','--name-only','bbd0ac8'],cwd=root,text=True).splitlines()
        changed={'cards/life-topic-cards-draft-v0.1.json','cards/menu-cards-draft-v0.1.json'}
        approved_v21={
            'cards/me-cards-draft-v0.1.json':'70b4e747c275dce8e57b19ab06e276fff83846fadb1fac9027b37fba71e8261e',
            'cards/flow-cards-draft-v0.1.json':'75b05ef9a317117d85d0bf5ddad34a0c3665d79dd40b5a059c5dd46c19548ef9'}
        for name in names:
            if name in approved_v21:
                self.assertEqual(hashlib.sha256((root/name).read_bytes()).hexdigest(),approved_v21[name]);continue
            if name.endswith('.json') and ('golden' in Path(name).name or name.startswith('cards/')) and name not in changed:
                self.assertEqual((root/name).read_bytes(),subprocess.check_output(['git','show','bbd0ac8:'+name],cwd=root),name)
        for name,want in zip(sorted(changed),(LIFE,MENU)):
            self.assertEqual(hashlib.sha256((root/name).read_bytes()).hexdigest(),want)


if __name__=='__main__': unittest.main()
