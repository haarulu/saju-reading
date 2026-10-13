"""Approved me-card refresh and HTTP error ownership; synthetic inputs only."""
import contextlib
import copy
import io
import http.client
import json
import unittest
from unittest.mock import patch

import me
from local_web import build_response
from reading import MATERIALS, assemble
from test_reading import fixtures
from test_v14_web import FORM, request, running


class MeRefreshTests(unittest.TestCase):
    def cards(self):
        return json.loads((MATERIALS/'me-cards-draft-v0.1.json').read_text(encoding='utf-8'))

    def test_approved_pin(self):
        self.assertEqual(me.load_me_cards()['version'],'0.1.2')

    def test_unknown_note_once_before_portrait_without_changing_reading(self):
        payload=fixtures()['unknown_classified']; before=assemble(payload)
        result=me.assemble_me(me.select_me(payload),self.cards())
        note=self.cards()['time_unknown_note']
        self.assertEqual(result['draft_body'].count(note),1)
        self.assertLess(result['draft_body'].index(note),result['draft_body'].index('### 타고난 바탕'))
        self.assertIn('자정부터 오전 12시',result['draft_body'])
        self.assertEqual(result['status'],'ok')
        self.assertEqual(assemble(payload),before)
        self.assertIn('time_unknown_note',result['fragments'])

    def test_known_and_unknown_same_day_have_no_note(self):
        payload=copy.deepcopy(fixtures()['ordinary'])
        for unknown in (False,True):
            if unknown: payload['strength'].setdefault('caveats',[]).append('출생 시각 미상')
            result=me.assemble_me(me.select_me(payload),self.cards())
            self.assertNotIn(self.cards()['time_unknown_note'],result['draft_body'])

    def test_midnight_label_only_changes_exact_zero(self):
        cases={
            '오전 12시부터 12시 44분 무렵 사이에 태어났다면,':'자정부터 오전 12시 44분 무렵 사이에 태어났다면,',
            '오전 12시부터 1시 사이에 태어났다면,':'자정부터 오전 1시 사이에 태어났다면,',
            '오전 12시 3분부터 12시 44분 사이에 태어났다면,':'오전 12시 3분부터 12시 44분 사이에 태어났다면,',
            '오후 12시부터 1시 사이에 태어났다면,':'오후 12시부터 1시 사이에 태어났다면,',
        }
        for label,want in cases.items(): self.assertEqual(me.me_time_label(label),want)

    def test_notice_is_checked_and_counted(self):
        sections=[dict(label='',body='가'*250,notice='왜 그래요?')]
        check=me.check_me(sections,'',True,cards=self.cards())
        self.assertEqual(check['character_count'],len('왜 그래요?\n\n'+'가'*250))
        self.assertFalse(check['passed'])

    def test_synthetic_endpoint_success(self):
        renderer=lambda form:build_response(form,calculate=lambda req:fixtures()['ordinary'])
        with running(renderer) as server:
            status,headers,raw=request(server)
        self.assertEqual(status,200,raw)
        self.assertEqual(json.loads(raw)['me']['status'],'ok')
        self.assertIn('no-store',headers['Cache-Control'])

    def test_card_mismatch_is_not_input_error_and_is_private(self):
        log=io.StringIO()
        with contextlib.redirect_stdout(log),contextlib.redirect_stderr(log),patch('me.ME_HASH','bad'):
            with running(lambda form:me.load_me_cards()) as server:
                status,headers,raw=request(server)
        self.assertEqual(status,503)
        body=json.loads(raw)
        self.assertIn('카드',body['error']);self.assertNotIn('field',body)
        self.assertNotIn('hash',body['error']);self.assertNotIn(FORM['date'],raw.decode())
        self.assertEqual(log.getvalue(),'');self.assertIn('no-store',headers['Cache-Control'])

    def test_internal_errors_are_not_input_errors(self):
        for error in (ValueError,TypeError):
            def fail(form): raise error('PRIVATE_SENTINEL')
            with running(fail) as server: status,_,raw=request(server)
            self.assertEqual(status,500)
            self.assertNotIn(b'PRIVATE_SENTINEL',raw)

    def test_invalid_input_still_has_field_error(self):
        with running() as server:
            status,_,raw=request(server,body=dict(FORM,date='invalid'))
            self.assertEqual((status,json.loads(raw)['field']),(400,'date'))
            self.assertEqual(request(server,body=[])[0],400)
            self.assertEqual(request(server,path='/api/zodiac',body={'extra':True})[0],400)

    def test_malformed_json_is_input_error_without_rendering(self):
        def fail(form): self.fail('Malformed input must not reach the renderer')
        with running(fail) as server:
            for raw in (b'{invalid',b'\xff'):
                conn=http.client.HTTPConnection(*server.server_address,timeout=10)
                try:
                    conn.request('POST','/api/reading',raw,{'Host':server.authority,
                        'Origin':'http://'+server.authority,'X-Local-Token':server.token,
                        'Content-Type':'application/json'})
                    response=conn.getresponse()
                    self.assertEqual(response.status,400);response.read()
                finally: conn.close()


if __name__=='__main__': unittest.main()
