"""v16b only changes approved card prose, never selection or inputs."""
import unittest
import copy
from unittest.mock import patch
from life_topics import load_life_cards
from flow_topics import load_flow_cards
from report import load_report_cards


class V16bTests(unittest.TestCase):
    def test_life_pin_and_version(self):
        self.assertEqual(load_life_cards()['version'],'0.2.2')

    def test_flow_pin_and_version(self):
        self.assertEqual(load_flow_cards()['version'],'0.5.1')

    def test_report_pin_and_version(self):
        self.assertEqual(load_report_cards()['version'],'0.3.3')

    def test_life_deltas_match_new_goldens(self):
        from check_v16b_goldens import life_cases, read
        from check_v19c_goldens import previous_life
        with previous_life(): self.assertEqual(life_cases(),read('goldens-v16b-life.json'))

    def test_unapproved_life_difference_is_rejected(self):
        import check_v16b_goldens as goldens
        from life_topics import assemble_life
        def altered(payload,topic):
            result=copy.deepcopy(assemble_life(payload,topic))
            result['headline']['text']+=' 허용 밖 문장'
            return result
        from check_v19c_goldens import previous_life
        with previous_life(),patch.object(goldens,'assemble_life',side_effect=altered),self.assertRaises(AssertionError):
            goldens.life_cases()

    def test_report_only_approved_prose_changes(self):
        import run_reading as cli
        from test_reading import fixtures
        from test_v15 import item
        from check_v16b_goldens import report_case
        cli.load_engine()
        result=report_case(fixtures()['ordinary'])
        entries=item(result,'serious_years')['entries']
        self.assertEqual([e['year'] for e in entries],[2028,2029])
        cards=load_report_cards()['timeline']['tags']['serious_relationship']
        self.assertEqual(entries[0]['check'],cards['check'])
        self.assertEqual(entries[1]['check'],cards['check_alt'])


if __name__=='__main__': unittest.main()
