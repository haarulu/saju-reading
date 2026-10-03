"""Synthetic input and bounded connection-close regressions."""
import json
import socket
import unittest
from pathlib import Path
from unittest.mock import Mock, call, patch

import local_web as web
import run_reading as cli
from test_v14_web import FORM, running, request


class InputTests(unittest.TestCase):
    def test_compact_date_matches_dashed_without_mutating_input(self):
        form=dict(FORM,date='19900517')
        self.assertEqual(web.input_argv(form),web.input_argv(FORM))
        self.assertEqual(form['date'],'19900517')

    def test_explicit_lunar_states(self):
        for state,expected in (('ordinary',False),('leap',True),('unknown',None)):
            p=cli.parse_request(web.input_argv(dict(FORM,calendar='lunar',leap=state)))
            self.assertIs(p['lunar_date']['is_leap_month'],expected)

    def test_cli_ordinary_month_does_not_change_omitted_default(self):
        args=['--date','2000-02-03','--calendar','lunar','--gender','male','--place','126.98']
        self.assertIsNone(cli.parse_request(args)['lunar_date']['is_leap_month'])
        self.assertIs(cli.parse_request(args+['--ordinary-month'])['lunar_date']['is_leap_month'],False)
        with self.assertRaises(cli.InputError): cli.parse_request(args+['--leap','--ordinary-month'])

    def test_field_errors_are_fixed_and_private(self):
        cases=[({'date':'19900230'},'date'),({'time':'29:00'},'time'),
               ({'longitude':'nan'},'longitude'),({'gender':''},'gender'),
               ({'reference_date':'bad'},'reference_date'),({'city':''},'city')]
        with running(lambda f: {'args':web.input_argv(f)}) as server:
            for values,field in cases:
                status,headers,body=request(server,body=dict(FORM,**values))
                self.assertEqual(status,400)
                self.assertEqual(json.loads(body)['field'],field)
                self.assertIn('no-store',headers['Cache-Control'])

    def test_minute_input_and_markup(self):
        p=cli.parse_request(web.input_argv(dict(FORM,time='12:34')))
        self.assertEqual(p['birth_time'],'12:34')
        source=Path(web.__file__).with_suffix('.html').read_text(encoding='utf-8')
        self.assertIn('type="time" step="60"',source)
        self.assertIn('value="ordinary"',source)
        self.assertNotIn('type="time" step="1"',source)


class CloseTests(unittest.TestCase):
    def test_write_half_close_before_bounded_drain(self):
        server=object.__new__(web.LocalServer); conn=Mock()
        conn.recv.side_effect=[b'late body',b'']
        server.shutdown_request(conn)
        self.assertEqual(conn.mock_calls[0],call.shutdown(socket.SHUT_WR))
        self.assertEqual(conn.recv.call_count,2)
        conn.close.assert_called_once()

    def test_drain_byte_and_total_time_limits(self):
        server=object.__new__(web.LocalServer); conn=Mock()
        conn.recv.side_effect=lambda n:b'x'*n
        server.shutdown_request(conn)
        self.assertEqual(sum(c.args[0] for c in conn.recv.call_args_list),65536)
        conn=Mock(); conn.recv.return_value=b'x'
        with patch.object(web.time,'monotonic',side_effect=[10,10,10.1,11]):
            server.shutdown_request(conn)
        self.assertEqual(conn.recv.call_count,2)
        conn.close.assert_called_once()

    def test_timeout_reset_and_failed_shutdown_close(self):
        server=object.__new__(web.LocalServer)
        for error in (TimeoutError(),ConnectionResetError()):
            conn=Mock(); conn.recv.side_effect=error
            server.shutdown_request(conn); conn.close.assert_called_once()
        conn=Mock(); conn.shutdown.side_effect=OSError()
        server.shutdown_request(conn); conn.recv.assert_not_called(); conn.close.assert_called_once()

    def test_repeated_rejections_return_complete_response(self):
        with running(Mock(side_effect=AssertionError('must not calculate'))) as server:
            for i in range(24):
                for headers,status in (({'Origin':'https://example.invalid'},403),
                                       ({'Host':'evil.invalid'},403),({'X-Local-Token':''},403),
                                       ({'Content-Type':'text/plain'},415)):
                    with self.subTest(iteration=i,kind=next(iter(headers))):
                        actual,_,body=request(server,headers=headers)
                        self.assertEqual(actual,status)
                        self.assertIn('error',json.loads(body))
            server.renderer.assert_not_called()


if __name__=='__main__': unittest.main()
