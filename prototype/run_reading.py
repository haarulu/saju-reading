"""Birth input -> separately installed engine -> reading, stdout only.

No input/output files, network, logging, LLM, or engine code copies.
Use a trusted SAJU_ENGINE_PATH and the engine's pinned Python dependencies.
"""
import sys
sys.dont_write_bytecode = True

import argparse
import contextlib
from datetime import date, datetime, time, timedelta, timezone
import importlib.util
import math
import os
from pathlib import Path
import re

from reading import assemble, validate


class InputError(ValueError):
    """Only fixed, non-personal messages may be passed here."""


class PrivateParser(argparse.ArgumentParser):
    def error(self, message):
        # argparse normally echoes invalid values and therefore birth input.
        raise InputError('입력 형식이 올바르지 않습니다. --help를 확인하세요.')


class Discard:
    def write(self, text):
        return len(text)

    def flush(self):
        pass


def today_korea():
    return datetime.now(timezone(timedelta(hours=9))).date().isoformat()


def parse_request(argv=None, *, include_topics=False, include_flows=False):
    parser = PrivateParser(description=__doc__)
    parser.add_argument('--date', required=True, help='YYYY-MM-DD, selected calendar')
    parser.add_argument('--time', help='HH:MM or HH:MM:SS; omit when unknown')
    parser.add_argument('--calendar', choices=('solar', 'lunar'), default='solar')
    lunar_month = parser.add_mutually_exclusive_group()
    lunar_month.add_argument('--leap', action='store_true', default=None,
                        help='Lunar leap month; omitted means unknown, not forced ordinary month')
    lunar_month.add_argument('--ordinary-month', dest='leap', action='store_false', default=None,
                             help='Explicit ordinary lunar month; omitted remains unknown')
    parser.add_argument('--gender', choices=('male', 'female'), required=True,
                        help='Traditional luck direction only')
    parser.add_argument('--place', required=True,
                        help='Birth longitude in degrees east; numeric only, no city default; Korea only')
    parser.add_argument('--reference-date', default=None, help='YYYY-MM-DD; default today in Korea; none disables')
    parser.add_argument('--topic', nargs='+', action='extend', default=[],
                        choices=('temperament', 'love', 'money', 'work', 'lack'), help='Optional topics; may repeat')
    parser.add_argument('--flow', nargs='+', action='extend', default=[],
                        choices=('year','next_year','month'), help='Solar-term flow; topics apply only to annual sections')
    args = parser.parse_args(argv)
    if not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', args.date):
        raise InputError('날짜는 YYYY-MM-DD 형식으로 입력하세요.')
    year, month, day = map(int, args.date.split('-'))
    if args.calendar == 'lunar' and not (1 <= year <= 9999 and 1 <= month <= 12 and 1 <= day <= 30):
        raise InputError('음력 날짜 형식이 올바르지 않습니다.')
    if args.calendar == 'solar':
        date.fromisoformat(args.date)
        if args.leap is not None:
            raise InputError('--leap은 음력 입력에만 사용할 수 있습니다.')
    if args.time is not None:
        if not re.fullmatch(r'[0-9]{2}:[0-9]{2}(:[0-9]{2})?', args.time):
            raise InputError('시각은 HH:MM 또는 HH:MM:SS 형식으로 입력하세요.')
        time.fromisoformat(args.time)
    longitude = float(args.place)
    if not math.isfinite(longitude) or not -180 <= longitude <= 180:
        raise InputError('출생지 경도를 올바른 숫자로 입력하세요.')
    request = dict(calendar='gregorian' if args.calendar == 'solar' else 'korean_lunisolar',
                   birth_time=args.time, longitude=longitude, tzid='Asia/Seoul',
                   traditional_category='traditional_' + args.gender, record_uncertainty_seconds=0)
    if args.calendar == 'solar':
        request['birth_date'] = args.date
    else:
        request['lunar_date'] = dict(year=year, month=month, day=day, is_leap_month=args.leap)
    reference = args.reference_date if args.reference_date is not None else today_korea()
    if reference != 'none':
        # Optional-date failures belong to the engine's isolated optional blocks.
        request['reference_date'] = reference
    if include_flows: return request,list(dict.fromkeys(args.topic)),list(dict.fromkeys(args.flow))
    return (request, list(dict.fromkeys(args.topic))) if include_topics else request


def load_engine():
    value = os.environ.get('SAJU_ENGINE_PATH')
    if not value or not value.strip():
        raise InputError('SAJU_ENGINE_PATH 환경변수에 엔진 저장소 경로를 설정하세요.')
    root = Path(value).expanduser().resolve()
    module_path = root / 'scripts' / 'mvp_engine.py'
    if not module_path.is_file() or not (root / 'src' / 'saju_kr_engine').is_dir():
        raise InputError('SAJU_ENGINE_PATH에서 엔진 파일을 찾을 수 없습니다.')
    # Fresh CLI process; dependencies resolve within the user-selected engine.
    sys.path[:0] = [str(root / 'scripts'), str(root / 'src')]
    spec = importlib.util.spec_from_file_location('_reading_mvp_engine', module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.calculate_mvp


def install_readonly_guard():
    """Process-wide CLI guard: no disk writes/cache/network/child processes."""
    def guard(event, args):
        if event == 'open':
            mode, flags = args[1], args[2]
            if ((isinstance(mode, str) and any(c in mode for c in 'wax+')) or
                    (isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND))):
                raise PermissionError('readonly_cli')
        if event in ('os.mkdir', 'os.remove', 'os.rename', 'os.rmdir', 'os.link', 'os.symlink',
                     'os.truncate', 'os.chmod', 'os.utime', 'os.system', 'subprocess.Popen',
                     'socket.connect', 'socket.bind', 'socket.getaddrinfo'):
            raise PermissionError('readonly_cli')
    sys.addaudithook(guard)


def unavailable_message(payload):
    if 'MVP-DATE-RANGE' in payload.get('reasons', []):
        return '사주 계산 지원 범위 밖입니다. 현재 지원 범위는 1940년부터 2025년까지입니다.'
    if payload.get('calendar_conversion', {}).get('status') == 'invalid_input':
        return '음력 날짜나 윤달 입력이 유효하지 않습니다. 날짜와 윤달 여부를 확인하세요.'
    if payload.get('status') == 'abstain':
        return '입력의 불확실성 또는 계산 경계로 풀이를 보류합니다.'
    return '현재 입력 또는 로컬 계산 자료로 풀이를 제공할 수 없습니다.'


def evaluate(request, selected_topics=(), selected_flows=(), *, all_sections=False, calculate=None):
    """One shared CLI/UI orchestration path; return values live in memory only."""
    with contextlib.redirect_stdout(Discard()), contextlib.redirect_stderr(Discard()):
        calculate_mvp = calculate or load_engine()
        payload = calculate_mvp(request)
        output = dict(payload=payload, reading=None, checks=None, sections=[], code=1)
        if payload.get('calculation', {}).get('status') != 'ok':
            return dict(output, message=unavailable_message(payload))
        result = assemble(payload)
        checks = validate(payload, result)
        output.update(reading=result, checks=checks)
        if not checks['passed']:
            return dict(output, message='사용 가능한 풀이가 표현·분량 검사를 통과하지 못해 표시를 보류합니다.')
        parts = [result['body']]
        if selected_topics and (not selected_flows or all_sections):
            from topics import assemble_topic
            for topic in selected_topics:
                if topic == 'temperament':
                    section = assemble_topic(payload, topic)
                elif topic == 'lack':
                    from lack_topics import assemble_lack
                    section = assemble_lack(payload)
                else:
                    from life_topics import assemble_life
                    section = assemble_life(payload, topic)
                output['sections'].append(dict(section, key=topic))
                if section['status'] == 'ok':
                    parts.append(section['label'] + '\n' + section['body'])
        if selected_flows:
            from flow_source import build_flows
            sections = build_flows(request,payload,selected_flows,selected_topics,calculate_mvp)
            output['sections'].extend(dict(section, key=section['mode']) for section in sections)
            parts.extend(section['body'] for section in sections if section['status']=='ok')
        return dict(output, message='\n\n'.join(parts + [result['disclaimer']]), code=0)


def main(argv=None):
    try:
        request, selected_topics, selected_flows = parse_request(argv, include_flows=True)
        output = evaluate(request, selected_topics, selected_flows)
        message, code = output['message'], output['code']
        print(message)
        return code
    except InputError as error:
        print(str(error))
    except Exception:
        # Never interpolate engine exceptions, paths, dates or input values.
        print('입력 형식 또는 엔진 실행 환경을 확인하세요. 개인정보는 오류에 표시하지 않습니다.')
    return 2


if __name__ == '__main__':
    install_readonly_guard()
    raise SystemExit(main())
