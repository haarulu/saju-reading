"""Local-only transport and privacy regressions; synthetic inputs only."""
import contextlib
import copy
import http.client
import io
import json
import os
from pathlib import Path
import threading
import unittest
from unittest.mock import patch

import run_reading as cli
from test_reading import fixtures
from local_web import create_server, input_argv, build_response, summary, HOLD, CITIES, FLOW_HOLDS


FORM=dict(date='1990-05-17',time='12:00:00',unknown_time=False,calendar='solar',
          leap=False,gender='male',city='custom',longitude='126.978',reference_date='2000-01-01')


@contextlib.contextmanager
def running(renderer=None):
    server=create_server(0,renderer)
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    try: yield server
    finally:
        server.shutdown(); server.server_close(); thread.join()


def request(server,method='POST',path='/api/reading',body=None,headers=None):
    base={'Host':server.authority,'Origin':'http://'+server.authority,
          'X-Local-Token':server.token,'Content-Type':'application/json'}
    if headers: base.update(headers)
    conn=http.client.HTTPConnection(*server.server_address,timeout=300)
    try:
        conn.request(method,path,json.dumps(FORM if body is None else body).encode(),base)
        res=conn.getresponse()
        return res.status,dict(res.getheaders()),res.read()
    finally: conn.close()


class WebTests(unittest.TestCase):
    def test_correction_notes_use_smaller_token_without_shrinking_body(self):
        html=Path(__file__).with_name('local_web.html').read_text(encoding='utf-8')
        self.assertIn('--fine:.75rem;',html)
        self.assertIn('.corrections{font-size:var(--fine);',html)
        self.assertIn('--small:.875rem; --normal:1rem; --body:1.125rem;',html)
        self.assertIn('.prose{font-family:var(--reading);font-size:var(--body);',html)
        self.assertNotIn('function renderSummary(',html)
        self.assertIn("mountManse($('summary'),result.manse)",html)

    def test_strength_heading_is_plain_but_method_is_preserved(self):
        html=Path(__file__).with_name('local_web.html').read_text(encoding='utf-8')
        self.assertIn("$('summary-title').textContent=MANSE_UI.labels.page_title",html)
        self.assertNotIn("node('h3',s.strength_method,strength)",html)
        self.assertEqual(summary(fixtures()['ordinary'],False)['strength_method'],
                         '이재승(2019) 표2 기준 판정')

    def test_body_and_heading_match_cli_without_real_engine(self):
        with patch.object(cli,'load_engine',return_value=lambda req:fixtures()['ordinary']):
            result=build_response(FORM)
            with contextlib.redirect_stdout(io.StringIO()) as output:
                code=cli.main(input_argv(FORM)+['--topic','temperament','love','money','work','lack'])
        self.assertEqual(code,0)
        parts=[result['base']['body']]
        parts += [s['label']+'\n'+s['body'] for s in result['sections']
                  if s['key'] not in ('year','next_year','month') and s['status']=='ok']
        self.assertEqual('\n\n'.join(parts+[result['disclaimer']])+'\n',output.getvalue())

    def test_bad_inputs_are_rejected_without_echo(self):
        for change in ({'date':'PRIVATE_SENTINEL'},{'longitude':'nan'},{'gender':'x'},
                       {'city':'missing'},{'leap':'true'},{'unknown_time':1},
                       {'extra':'PRIVATE_SENTINEL'},{'time':'25:00'}, {'reference_date':'bad'}):
            with self.subTest(fields=list(change)), self.assertRaises(ValueError):
                input_argv(dict(FORM,**change))

    def test_cities_unknown_time_and_lunar_follow_cli(self):
        self.assertEqual(len(CITIES),18)
        for city,longitude in CITIES.items():
            p=cli.parse_request(input_argv(dict(FORM,city=city,unknown_time=True)))
            self.assertEqual(p['longitude'],longitude)
            self.assertIsNone(p['birth_time'])
        p=cli.parse_request(input_argv(dict(FORM,calendar='lunar',date='2000-02-30',leap=True)))
        self.assertTrue(p['lunar_date']['is_leap_month'])

    def test_loopback_cache_headers_and_no_query_input(self):
        with running(lambda f:{'status':'ok'}) as server:
            self.assertEqual(server.server_address[0],'127.0.0.1')
            status,headers,body=request(server)
            self.assertEqual(status,200)
            self.assertIn('no-store',headers['Cache-Control'])
            self.assertNotIn('Set-Cookie',headers)
            self.assertEqual(request(server,'GET','/?date=PRIVATE_SENTINEL')[0],404)
            status,headers,body=request(server,'GET','/')
            self.assertEqual(status,200)
            self.assertIn(b'role="tablist"',body)
            for unwanted in (b'localStorage',b'sessionStorage',b'fonts.googleapis',b'console.log'):
                self.assertNotIn(unwanted,body)

    def test_cross_origin_host_and_missing_token_rejected(self):
        with running(lambda f:{'status':'ok'}) as server:
            for headers in ({'Origin':'https://example.invalid'}, {'Host':'evil.invalid'},
                            {'X-Local-Token':''}, {'Content-Type':'text/plain'}):
                self.assertNotEqual(request(server,headers=headers)[0],200)

    def test_oversized_and_malformed_json_do_not_reach_renderer(self):
        def unexpected(form): raise AssertionError('renderer must not run')
        with running(unexpected) as server:
            self.assertEqual(request(server,body={'data':'x'*5000})[0],413)
            self.assertEqual(request(server,body=FORM,headers={'Content-Length':'invalid'})[0],400)
            conn=http.client.HTTPConnection(*server.server_address)
            try:
                conn.request('POST','/api/reading',b'{',{'Origin':'http://'+server.authority,
                             'X-Local-Token':server.token,'Content-Type':'application/json'})
                response=conn.getresponse(); self.assertEqual(response.status,400); response.read()
            finally: conn.close()

    def test_summary_does_not_turn_ambiguous_counts_or_luck_into_one_choice(self):
        p=copy.deepcopy(fixtures()['ordinary'])
        p['calculation']['data']['candidates'].append(copy.deepcopy(p['calculation']['data']['candidates'][0]))
        p['calculation']['data']['candidates'][1]['element_counts']['fire']=4
        self.assertIsNone(summary(p,True)['elements'])
        self.assertIsNone(summary(p,True)['current_luck'])
        p=copy.deepcopy(fixtures()['ordinary'])
        p['current_luck']['data']['candidate_results'][0]['intervals'][0]['status']='abstain'
        self.assertIsNone(summary(p,False)['current_luck'])

    def test_no_input_or_errors_in_logs_or_response(self):
        def broken(form):
            print('PRIVATE_SENTINEL')
            raise RuntimeError('PRIVATE_SENTINEL')
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            with running(broken) as server:
                status,headers,body=request(server,body=dict(FORM,date='PRIVATE_SENTINEL'))
                self.assertEqual(status,500)
                request(server,'GET','/PRIVATE_SENTINEL')
                request(server,'PUT','/PRIVATE_SENTINEL')
        self.assertEqual(out.getvalue(),'')
        self.assertEqual(err.getvalue(),'')
        self.assertNotIn(b'PRIVATE_SENTINEL',body)

    def test_summary_uses_only_common_active_engine_facts(self):
        p=copy.deepcopy(fixtures()['ordinary'])
        s=summary(p,False)
        self.assertEqual([r['key'] for r in s['pillars']],['hour','day','month','year'])
        self.assertEqual(s['pillars'][1]['ko'],'임오')
        self.assertEqual(s['strength'],'신약')
        p['calculation']['data']['candidates'].append(copy.deepcopy(p['calculation']['data']['candidates'][0]))
        p['calculation']['data']['candidates'][1]['pillars']['hour']['ko']='다름'
        self.assertIsNone(summary(p,True)['pillars'][0]['ko'])
        p['strength']['status']='abstain'
        self.assertIsNone(summary(p,False)['strength'])
        p['calculation']['status']='abstain'
        self.assertEqual(summary(p,False)['pillars'],[])

    def test_abstained_drafts_are_not_returned(self):
        p=copy.deepcopy(fixtures()['ordinary']); p['calculation']['status']='abstain'
        r=build_response(FORM,calculate=lambda req:p)
        self.assertEqual(r['base']['body'],HOLD)
        for s in r['sections']:
            self.assertEqual(s['body'],FLOW_HOLDS['natal'] if s['key'] in ('year','next_year','month') else HOLD)
        self.assertNotIn('payload',r)
        self.assertNotIn('draft_body',json.dumps(r))


@unittest.skipUnless(os.environ.get('SAJU_ENGINE_PATH'),'Set SAJU_ENGINE_PATH for HTTP/CLI integration')
class WebEngineTests(unittest.TestCase):
    def test_current_reference_parent_abstains_but_published_flows_show(self):
        # Synthetic ordinary fixture, not a person's input. Preserve engine policy.
        form=dict(FORM,reference_date='2026-10-03')
        payload=cli.load_engine()(cli.parse_request(input_argv(form)))
        self.assertEqual(payload['flow']['status'],'abstain')
        self.assertIn('reference_predicted_or_extrapolated_time',payload['flow']['reasons'])
        result=build_response(form,calculate=lambda req:payload)
        self.assertEqual(result['base']['status'],'ok')
        for section in result['sections']:
            with self.subTest(section=section['key']):
                if section['key'] in ('year','next_year','month'):
                    self.assertNotEqual(section['body'],HOLD)
                    self.assertEqual(section['status'],'ok')
                else:self.assertEqual(section['status'],'ok')

    def test_four_golden_inputs_http_equal_cli(self):
        inputs={}
        for name in ('MVP-v1.json','MVP-historical-v1.json'):
            for c in json.loads((Path(__file__).parent/'fixtures'/name).read_text(encoding='utf-8'))['cases']:
                inputs[c['id']]=c['input']
        for key in ('ordinary','unknown_classified','ipchun_before','lunar_1940'):
            with self.subTest(fixture=key):
                source=inputs[key]; lunar=source.get('lunar_date')
                form=dict(FORM,date=source.get('birth_date') or '{year:04}-{month:02}-{day:02}'.format(**lunar),
                          time=source.get('birth_time') or '',unknown_time=source.get('birth_time') is None,
                          calendar='lunar' if lunar else 'solar',leap=bool(lunar and lunar['is_leap_month']),
                          reference_date=source.get('reference_date','2024-06-15'))
                with running() as server:
                    status,headers,raw=request(server,body=form)
                self.assertEqual(status,200)
                result=json.loads(raw)
                args=input_argv(form)
                for modes in ([],['--flow','year','next_year','month']):
                    with contextlib.redirect_stdout(io.StringIO()) as output:
                        code=cli.main(args+['--topic','temperament','love','money','work','lack']+modes)
                    self.assertEqual(code,0)
                    parts=[result['base']['body']]
                    for section in result['sections']:
                        is_flow=section['key'] in ('year','next_year','month')
                        if is_flow==bool(modes) and section['status']=='ok':
                            parts.append(section['body'] if is_flow else section['label']+'\n'+section['body'])
                    parts.append(result['disclaimer'])
                    self.assertEqual('\n\n'.join(parts)+'\n',output.getvalue())


if __name__=='__main__': unittest.main()
