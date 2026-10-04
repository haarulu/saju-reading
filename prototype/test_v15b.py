"""Approved v0.3.0 report contracts, using synthetic fixtures only."""
import copy
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import run_reading as cli
from test_reading import fixtures
from test_v15 import item
from reading import assemble
from kasi_flow import KasiPeriods
from flow_topics import load_flow_cards
from report import build_report, load_report_cards, check_report, project_report, render_report


class ReportV15bTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cli.load_engine()
        cls.periods=KasiPeriods()
        cls.payload=fixtures()['ordinary']
        cls.cards=json.loads((Path(__file__).parents[1]/'cards/report-cards-draft-v0.1.json').read_text('utf-8'))

    def report(self,payload=None,reference='2026-10-03'):
        return build_report(dict(reference_date=reference,birth_time='12:00'),
                            copy.deepcopy(payload or self.payload),periods=self.periods)

    def test_approved_pin(self):
        raw=(Path(__file__).parents[1]/'cards/report-cards-draft-v0.1.json').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),'dcf0fb96b99d6274efcdf5f274c179a9e6c855b84e382f7f10bfaa62d5e9793d')
        self.assertEqual(load_report_cards()['version'],'0.3.1')

    def test_four_pillars_prose_and_family_cells(self):
        r=self.report(); chart=item(r,'chart')
        self.assertEqual(chart['status'],'ok')
        self.assertEqual(chart['body'],'\n\n'.join(self.cards['four_pillars'][p] for p in ('year','month','day','hour')))
        self.assertEqual(chart['table_columns'],self.cards['four_pillars']['table_columns'])
        for row in chart['rows']:
            self.assertIn(row['family_short'],self.cards['family_short'].values())
            self.assertNotIn(row['family_short'],chart['body'])

    def test_pattern_only_first_actual_shadow(self):
        base=assemble(self.payload)
        first=next(f for s in base['sections'] for f in s['fragments'] if f['template_id']=='ten_first_v04')
        key=next(p.removeprefix('ten_god.') for p in first['card_ids'] if p.startswith('ten_god.'))
        r=self.report(); target=item(r,'pattern')
        self.assertEqual(target['status'],'ok')
        self.assertEqual(target['body'],self.cards['pattern']['layout'].format(**self.cards['pattern']['cards'][key]))
        self.assertEqual(r['metadata']['pattern_ten_god'],key)

    def test_pattern_different_candidate_shadow_not_common_fallback(self):
        p=copy.deepcopy(self.payload); a=p['calculation']['data']['candidates'][0]
        b=copy.deepcopy(a); b['candidate_id']='synthetic-shadow-other'
        b['facts']['year']=copy.deepcopy(a['facts']['month'])
        b['pillars']['year']=copy.deepcopy(a['pillars']['month'])
        self.assertNotEqual(a['facts']['year']['ten_god']['ten_god_id'],b['facts']['year']['ten_god']['ten_god_id'])
        p['calculation']['data']['candidates'].append(b)
        p['strength']['caveats'].append('출생 시각 미상')
        r=self.report(payload=p)
        self.assertEqual(item(r,'pattern')['status'],'abstain')
        self.assertIsNone(r['metadata']['pattern_ten_god'])

    def test_general_years_exact_summary_labels_and_unique_years(self):
        r=self.report(); section=item(r,'years'); flow=load_flow_cards()
        self.assertEqual(section['intro'],self.cards['timeline']['years']['intro'])
        self.assertEqual(len(section['entries']),10)
        self.assertEqual(len({e['year'] for e in section['entries']}),10)
        self.assertTrue(any(not e['tags'] for e in r['metadata']['timeline']['years']))
        for source,entry in zip(r['metadata']['timeline']['years'],section['entries']):
            summary=flow['year']['summary'][source['summary_key']]
            expected=source['heading']+'\n'+summary['text_alt' if source['summary_alt'] else 'text']
            if source['tags']:
                expected+='\n'+self.cards['timeline']['years']['tag_line'].format(labels=' · '.join(t['label'] for t in source['tags']))
            self.assertEqual(entry['body'],expected)
            self.assertEqual(entry['body'].count(source['heading']),1)
            for tag in source['tags']:
                self.assertNotIn(tag['why'],entry['body'])
                self.assertNotIn(tag['shows'],entry['body'])
                self.assertNotIn(tag['check'],entry['body'])

    def test_year_unavailable_and_partial_supported_range(self):
        r=self.report(reference='2048-10-03')
        self.assertEqual([e['year'] for e in item(r,'years')['entries']],[2048,2049,2050])
        self.assertEqual(item(r,'years')['body'].count(self.cards['timeline']['years']['year_unavailable']),1)
        with patch('report.assemble_flow',return_value=dict(status='abstain',reasons=['relation_candidates_differ'])):
            r=self.report()
        self.assertEqual(item(r,'years')['status'],'abstain')
        self.assertEqual(item(r,'years')['body'],self.cards['timeline']['years']['year_unavailable'])

    def test_helper_new_text_and_special_six(self):
        r=self.report(); least=r['metadata']['least']; c=self.cards
        self.assertEqual(item(r,'helper')['body'],c['helper']['text'][least]+' '+c['match_person']['why'].format(family_short=c['family_short'][least]))
        special=r['chapters'][-1]
        self.assertEqual(special['title'],'자주 묻는 질문')
        self.assertEqual(len(special['items']),6)
        self.assertFalse({'money_way','change_years'}&{i['id'] for i in special['items']})

    def test_daeun_display_five_columns_only_metadata_keeps_ranges(self):
        r=self.report(); table=item(r,'daeun_all'); public=item(project_report(r),'daeun_all')
        self.assertEqual(table['table_columns'],self.cards['daeun_list']['table_columns'])
        self.assertEqual(public['table_columns'],table['table_columns'])
        self.assertIn('end_years',table['rows'][0]); self.assertIn('end_age',table['rows'][0])
        for row in public['rows']:
            self.assertEqual(set(row),{'ordinal','pillar','start_time','theme','current_mark'})
        text=render_report(r)
        self.assertIn('| 순서 | 간지 | 시작하는 때 | 테마 | 현재 |',text)
        self.assertNotIn('종료',text); self.assertNotIn('나이 범위',text)

    def test_checker_rejects_duplicate_year_and_noncard_summary_or_tag(self):
        r=self.report()
        for mutation in ('duplicate','summary','tag','family','columns'):
            bad=copy.deepcopy(r); section=item(bad,'years')
            if mutation=='duplicate':
                section['entries'].append(copy.deepcopy(section['entries'][0]))
                section['body']+='\n\n'+section['entries'][0]['body']
            elif mutation in ('summary','tag'):
                entry=section['entries'][0]; old=entry['body']; entry['body']+='\n근거 없는 문장이에요.'
                section['body']=section['body'].replace(old,entry['body'])
            elif mutation=='family': item(bad,'chart')['rows'][0]['family_short']='자녀'
            else: item(bad,'daeun_all')['table_columns'].append('종료 연도')
            self.assertFalse(check_report(bad)['passed'],mutation)


if __name__=='__main__': unittest.main()
