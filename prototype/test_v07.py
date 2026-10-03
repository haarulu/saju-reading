"""CLI regressions using only synthetic inputs; never persist user data."""
import contextlib
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

import run_reading as cli
from reading import assemble, load_cards, MATERIALS, validate
from test_reading import fixtures

HERE = Path(__file__).resolve().parent
IDS = ('ordinary', 'unknown_classified', 'ipchun_before', 'lunar_1940')
BALANCE_OLD = '상황에 맞춰 여러 방식을 꺼내 쓰는 힘이 있죠.'
BALANCE_NEW = '어느 자리에 서도 금방 제 몫을 찾아내죠.'


def approved_body(body):
    # Only ordinary uses the changed connector (metal); the other three do not.
    return body.replace(BALANCE_OLD, BALANCE_NEW).replace(
        '그 기운은 이런 모습으로도 나타나요.', '같은 쇠 기운이 이런 모습으로도 나타나요.')


def arguments(request):
    lunar = request.get('calendar') == 'korean_lunisolar'
    d = request.get('lunar_date', {})
    birth = f"{d['year']:04}-{d['month']:02}-{d['day']:02}" if lunar else request['birth_date']
    args = ['--date', birth, '--calendar', 'lunar' if lunar else 'solar',
            '--place', str(request['longitude']), '--gender', 'male',
            '--reference-date', request.get('reference_date', 'none')]
    if request.get('birth_time'):
        args += ['--time', request['birth_time']]
    if d.get('is_leap_month'):
        args += ['--leap']
    return args


class V07UnitTests(unittest.TestCase):
    def parse(self, *extra):
        return cli.parse_request(['--date', '1990-05-17', '--place', '126.978',
                                  '--gender', 'male', *extra])

    def invoke(self, args, payload=None, error=None):
        out, err = io.StringIO(), io.StringIO()
        def engine(request):
            print('private diagnostic must be suppressed')
            print('private warning must be suppressed', file=sys.stderr)
            if error:
                raise error
            return payload
        with patch.object(cli, 'load_engine', return_value=engine), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(args)
        return code, out.getvalue(), err.getvalue()

    def test_card_hash_version(self):
        self.assertEqual(hashlib.sha256((MATERIALS / 'reading-cards-draft-v0.3.json').read_bytes()).hexdigest(),
                         '40a750c4f8bbce0f00214c6c72f69f01d5e036f4eeae73f3ac0b680c88a87f01')
        self.assertEqual(load_cards()['version'], '0.3.3')

    def test_only_approved_golden_body_changes(self):
        old = json.loads((HERE / 'goldens-v06.json').read_text(encoding='utf-8'))
        updated = {c['fixture']: c for c in json.loads((HERE / 'goldens-v07.json').read_text(encoding='utf-8'))['cases']}
        sources = fixtures()
        for case in old['cases']:
            with self.subTest(case=case['fixture']):
                result = assemble(sources[case['fixture']])
                self.assertEqual(result['body'], approved_body(case['reading']['body']))
                self.assertEqual(result, updated[case['fixture']]['reading'])
                self.assertTrue(validate(sources[case['fixture']], result)['passed'])

    def test_same_relative_element_new_connector(self):
        p = copy.deepcopy(fixtures()['ordinary'])
        for c in p['calculation']['data']['candidates']:
            c['facts']['month']['ten_god'] = copy.deepcopy(c['facts']['year']['ten_god'])
        body = assemble(p)['body']
        self.assertIn('같은 ', body)
        self.assertIn('기운이 이런 모습으로도 나타나요.', body)
        self.assertNotIn('그 기운은 이런 모습으로도 나타나요.', body)

    def test_balanced_wording_change_on_synthetic_chart(self):
        p = copy.deepcopy(fixtures()['ordinary'])
        for c in p['calculation']['data']['candidates']:
            c['element_counts'] = dict(wood=2, fire=2, earth=1, metal=1, water=2)
        body = assemble(p)['body']
        self.assertIn(BALANCE_NEW, body)
        self.assertNotIn(BALANCE_OLD, body)

    def test_longitude_forwarded(self):
        self.assertEqual(self.parse()['longitude'], 126.978)
        self.assertEqual(self.parse('--place', '127.5')['longitude'], 127.5)

    def test_unknown_time_is_none(self):
        self.assertIsNone(self.parse()['birth_time'])

    def test_seconds_preserved(self):
        self.assertEqual(self.parse('--time', '17:26:07')['birth_time'], '17:26:07')

    def test_default_today_korea(self):
        with patch.object(cli, 'today_korea', return_value='2026-10-03'):
            self.assertEqual(self.parse()['reference_date'], '2026-10-03')

    def test_reference_none_omits_field(self):
        self.assertNotIn('reference_date', self.parse('--reference-date', 'none'))

    def test_lunar_day_30_not_validated_as_solar_february(self):
        p = self.parse('--calendar', 'lunar', '--date', '2023-02-30', '--leap')
        self.assertEqual(p['lunar_date'], dict(year=2023, month=2, day=30, is_leap_month=True))
        self.assertNotIn('birth_date', p)

    def test_lunar_unspecified_leap_stays_unknown(self):
        self.assertIsNone(self.parse('--calendar', 'lunar')['lunar_date']['is_leap_month'])

    def test_invalid_inputs_do_not_echo_values(self):
        for extra in (['--date', '1990/05/17'], ['--date', '1990-02-30'],
                      ['--time', '25:00'], ['--time', '6:30'], ['--place', 'NaN'],
                      ['--place', '181'], ['--place', 'some-private-place'],
                      ['--gender', 'private-value'], ['--leap'], ['--unknown', 'private-value']):
            with self.subTest(option=extra[0]):
                args = ['--date', '1990-05-17', '--place', '126.978', '--gender', 'male', *extra]
                code, out, err = self.invoke(args)
                self.assertEqual(code, 2)
                self.assertNotIn('1990', out + err)
                self.assertNotIn('private', out + err)

    def test_missing_engine_environment(self):
        with patch.dict(os.environ, {}, clear=True), self.assertRaises(cli.InputError) as error:
            cli.load_engine()
        self.assertIn('SAJU_ENGINE_PATH', str(error.exception))

    def test_missing_place_does_not_assume_city(self):
        code, out, err = self.invoke(['--date', '1990-05-17', '--gender', 'male'])
        self.assertEqual(code, 2)
        self.assertNotIn('1990', out + err)

    def test_missing_engine_path(self):
        with patch.dict(os.environ, {'SAJU_ENGINE_PATH': str(HERE / 'not-an-engine')}), self.assertRaises(cli.InputError):
            cli.load_engine()

    def test_engine_exception_and_diagnostics_are_private(self):
        args = ['--date', '1990-05-17', '--place', '126.978', '--gender', 'male']
        code, out, err = self.invoke(args, error=RuntimeError('private 1990-05-17'))
        self.assertEqual(code, 2)
        self.assertNotIn('1990', out + err)
        self.assertNotIn('private', out + err)

    def test_optional_abstention_preserves_other_sections(self):
        p = copy.deepcopy(fixtures()['ordinary'])
        p['strength']['status'] = 'abstain'
        p['strength']['data'] = None
        p['current_luck'].update(status='unavailable', data=None)
        code, out, err = self.invoke(['--date', '1990-05-17', '--place', '126.978', '--gender', 'male'], p)
        self.assertEqual(code, 0)
        self.assertIn(assemble(p)['body'], out)
        self.assertEqual(err, '')

    def test_parent_abstention_has_no_natal_prose(self):
        code, out, _ = self.invoke(['--date', '1990-05-17', '--place', '126.978', '--gender', 'male'],
                                  {'status': 'abstain', 'calculation': {'status': 'abstain'}})
        self.assertEqual(code, 1)
        self.assertIn('보류', out)

    def test_checker_failure_does_not_publish_body(self):
        with patch.object(cli, 'validate', return_value={'passed': False}):
            code, out, _ = self.invoke(['--date', '1990-05-17', '--place', '126.978', '--gender', 'male'], fixtures()['ordinary'])
        self.assertEqual(code, 1)
        self.assertNotIn(assemble(fixtures()['ordinary'])['body'], out)


@unittest.skipUnless(os.environ.get('SAJU_ENGINE_PATH'), 'Set SAJU_ENGINE_PATH for real engine end-to-end tests')
class V07EngineTests(unittest.TestCase):
    def run_cli(self, args):
        return subprocess.run([sys.executable, '-B', '-s', '-X', 'utf8', str(HERE / 'run_reading.py'), *args],
                              cwd=HERE.parent, capture_output=True, text=True, encoding='utf-8', timeout=240)

    def test_four_actual_engine_goldens(self):
        requests = {}
        for filename in ('MVP-v1.json', 'MVP-historical-v1.json'):
            for case in json.loads((HERE / 'fixtures' / filename).read_text(encoding='utf-8'))['cases']:
                requests[case['id']] = case['input']
        expected = json.loads((HERE / 'goldens-v06.json').read_text(encoding='utf-8'))
        for case in expected['cases']:
            key = case['fixture']
            with self.subTest(fixture=key):
                result = self.run_cli(arguments(requests[key]))
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(result.stderr, '')
                self.assertEqual(result.stdout, approved_body(case['reading']['body']) + '\n\n' + case['reading']['disclaimer'] + '\n')

    def test_out_of_range_date_short_message(self):
        result = self.run_cli(['--date', '1930-01-01', '--place', '126.978', '--gender', 'male'])
        self.assertEqual(result.returncode, 1)
        self.assertIn('범위', result.stdout)
        self.assertNotIn('1930', result.stdout + result.stderr)

    def test_nonexistent_lunar_leap_month(self):
        result = self.run_cli(['--date', '2023-03-01', '--calendar', 'lunar', '--leap', '--place', '126.978', '--gender', 'female'])
        self.assertEqual(result.returncode, 1)
        self.assertIn('음력', result.stdout)
        self.assertNotIn('2023', result.stdout + result.stderr)

    def test_unavailable_reference_keeps_natal_reading(self):
        result = self.run_cli(['--date', '1990-05-17', '--time', '12:00', '--place', '126.978',
                               '--gender', 'male', '--reference-date', '2099-01-01'])
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(result.stdout.startswith('볕이 무르익는 여름'))
        self.assertNotIn('10년', result.stdout)
        self.assertIn('자기 성찰용 풀이', result.stdout)

    def test_file_write_guard(self):
        code = "import run_reading as r; r.install_readonly_guard(); open('must-not-exist.txt','w')"
        result = subprocess.run([sys.executable, '-B', '-c', code], cwd=HERE, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((HERE / 'must-not-exist.txt').exists())


if __name__ == '__main__':
    unittest.main()
