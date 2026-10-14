"""Single-user, loopback-only review UI. No request/result persistence or dependencies."""
import sys
sys.dont_write_bytecode = True

import contextlib
from datetime import date, time as birth_time
import html
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import re
import secrets
import socket
import time
import math

import run_reading as cli
from reading import active_ten, LEE_METHOD, load_cards
from zodiac_topics import build_zodiac, load_zodiac_ui
from category_menu import menu_ui, display_fragments, category_years
from newyear import build_newyear, project_newyear
from me import build_me, project_me, MeCardError
from day_alias import AliasCardError
from manse import (build_manse, render_manse, calendar_data, render_calendar,
                   load_manse_cards, ManseCardError, CalendarRangeError, project_markup)

HOLD='이 부분은 지금 정보로는 판단하지 않아요'
FLOW_HOLDS={
    'ipchun_boundary_day':'입춘이 바뀌는 날이라 연·월 풀이를 잠시 보류해요. 경계일이 지난 뒤 다시 확인해 주세요.',
    'jie_boundary_day':'절기가 바뀌는 날이라 이번 달 풀이를 잠시 보류해요. 경계일이 지난 뒤 다시 확인해 주세요.',
    'range':'지원하는 기준일 범위 밖이라 이 기간의 풀이는 보여 드리지 않아요. 기준일을 확인해 주세요.',
    'source':'절기 자료나 계산 근거를 확인할 수 없어 이 풀이를 보류해요.',
    'candidate':'가능한 사주 후보의 풀이 근거가 달라 이 부분은 판단하지 않아요.',
    'checker':'문장 검사를 통과하지 못해 이 풀이를 보여 드리지 않아요.',
    'natal':'원국 계산이 보류되어 이 흐름도 판단하지 않아요.',
}


def hold_message(section):
    if section.get('key') not in ('year','next_year','month'): return HOLD
    reasons=section.get('reasons') or []
    if 'ipchun_boundary_day' in reasons: return FLOW_HOLDS['ipchun_boundary_day']
    if 'jie_boundary_day' in reasons: return FLOW_HOLDS['jie_boundary_day']
    if 'flow_checker_failed' in reasons: return FLOW_HOLDS['checker']
    if 'natal_unavailable_or_abstained' in reasons: return FLOW_HOLDS['natal']
    if any(r in ('reference_outside_supported_range','next_reference_outside_engine_range') for r in reasons):
        return FLOW_HOLDS['range']
    if any(r in ('natal_day_stem_candidates_differ','period_or_family_candidates_differ',
                 'relation_candidates_differ') for r in reasons): return FLOW_HOLDS['candidate']
    return FLOW_HOLDS['source'] if reasons else HOLD
TOPICS=('temperament','love','money','work','lack')
FLOWS=('year','next_year','month')
LABELS=dict(zip(TOPICS+FLOWS,('기질','연애','돈','일','빈자리','올해','내년','이번 달')))
CITIES=dict(zip(('서울','인천','수원','춘천','강릉','원주','대전','세종','천안','청주','전주','광주',
                 '대구','포항','울산','부산','창원','제주'),
                (126.98,126.71,127.03,127.73,128.88,127.95,127.38,127.29,127.15,127.49,127.15,126.85,
                 128.60,129.37,129.31,129.08,128.68,126.53)))
FIELD_ERRORS={
    'date':'생년월일을 숫자 여덟 자리 또는 YYYY-MM-DD로 입력하고, 선택한 달력에 맞는 날짜인지 확인해 주세요.',
    'time':'태어난 시각을 시·분으로 입력하거나 시각 모름을 선택해 주세요.',
    'calendar':'양력 또는 음력을 선택해 주세요.',
    'leap':'음력의 평달·윤달·모름 중 하나를 선택해 주세요.',
    'gender':'성별을 선택해 주세요.',
    'city':'출생지를 선택해 주세요.',
    'longitude':'경도를 -180부터 180 사이의 숫자로 입력해 주세요.',
    'reference_date':'기준일을 실제로 존재하는 날짜로 입력해 주세요.',
}


class FormError(cli.InputError):
    def __init__(self,field):
        self.field=field
        super().__init__(FIELD_ERRORS[field])


def input_argv(form):
    fields={'date','time','unknown_time','calendar','leap','gender','city','longitude','reference_date'}
    if not isinstance(form,dict) or set(form)!=fields:
        raise cli.InputError('입력 항목을 확인해 주세요.')
    for key,value in form.items():
        if key=='leap':
            if type(value) is not bool and value not in ('ordinary','leap','unknown'):
                raise FormError('leap')
        elif key=='unknown_time':
            if type(value) is not bool: raise cli.InputError('선택 항목을 확인해 주세요.')
        elif not isinstance(value,str) or len(value)>40:
            raise cli.InputError('입력 형식을 확인해 주세요.')
    if form['city']!='custom' and form['city'] not in CITIES:
        raise FormError('city')
    if form['calendar'] not in ('solar','lunar'): raise FormError('calendar')
    if form['gender'] not in ('female','male'): raise FormError('gender')
    birth=form['date'].strip()
    if re.fullmatch(r'[0-9]{8}',birth): birth=birth[:4]+'-'+birth[4:6]+'-'+birth[6:]
    try:
        if not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}',birth): raise ValueError()
        if form['calendar']=='solar': date.fromisoformat(birth)
        else:
            year,month,day=map(int,birth.split('-'))
            if not (1<=year<=9999 and 1<=month<=12 and 1<=day<=30): raise ValueError()
    except ValueError: raise FormError('date') from None
    longitude=form['longitude'] if form['city']=='custom' else str(CITIES[form['city']])
    try:
        value=float(longitude)
        if not math.isfinite(value) or not -180<=value<=180: raise ValueError()
    except ValueError: raise FormError('longitude') from None
    reference=form['reference_date'] or cli.today_korea()
    try: date.fromisoformat(reference)
    except ValueError: raise FormError('reference_date') from None
    args=['--date',birth,'--calendar',form['calendar'],'--gender',form['gender'],
          '--place',longitude,'--reference-date',reference]
    if not form['unknown_time']:
        try:
            if not re.fullmatch(r'[0-9]{2}:[0-9]{2}(:[0-9]{2})?',form['time']): raise ValueError()
            birth_time.fromisoformat(form['time'])
        except ValueError: raise FormError('time') from None
        args+=['--time',form['time']]
    # Legacy boolean false remains unknown. The new UI sends explicit three-state values.
    if form['leap'] is True or form['leap']=='leap': args+=['--leap']
    if form['leap']=='ordinary': args+=['--ordinary-month']
    if form['calendar']=='solar' and (form['leap'] is True or form['leap'] in ('ordinary','leap')):
        raise FormError('leap')
    cli.parse_request(args)  # The same server-side input checks as the CLI.
    return args


def common(values):
    return values[0] if values and all(v==values[0] for v in values) else None


def summary(payload,unknown):
    """Project only common engine fields; never select one uncertain candidate."""
    calc=payload.get('calculation') or {}
    candidates=(calc.get('data') or {}).get('candidates',[]) if calc.get('status')=='ok' else []
    result=dict(pillars=[],elements=None,strength=None,strength_method=LEE_METHOD,current_luck=None,
                candidate_count=len(candidates),unknown_time=unknown,corrections=[])
    if not candidates: return result
    for key,label in (('hour','시'),('day','일'),('month','월'),('year','년')):
        values=[c.get('pillars',{}).get(key,{}) for c in candidates]
        ko=common([v.get('ko') for v in values]); hanja=common([v.get('hanja') for v in values])
        tens=[c.get('facts',{}).get(key,{}).get('ten_god') for c in candidates]
        ten=common([t.get('ko') if active_ten(t) else None for t in tens])
        if unknown and key=='hour': ko=hanja=ten=None
        result['pillars'].append(dict(key=key,label=label,ko=ko,hanja=hanja,ten_god=ten))
    if all(c.get('element_method')=='visible_4_stems_plus_4_branch_representative_elements_unweighted'
           for c in candidates):
        result['elements']=common([c.get('element_counts') for c in candidates])
    strength=payload.get('strength') or {}
    if strength.get('status')=='ok' and strength.get('method')==LEE_METHOD:
        result['strength']=(strength.get('data') or {}).get('verdict')
    luck=payload.get('current_luck') or {}
    rows=(luck.get('data') or {}).get('candidate_results') or []
    choices=[]
    valid=luck.get('status')=='ok' and sorted(r.get('candidate_id','') for r in rows)==sorted(c.get('candidate_id','') for c in candidates)
    for row in rows:
        intervals=row.get('intervals') or []
        valid=valid and row.get('status')=='ok' and bool(intervals)
        for interval in intervals:
            options=interval.get('choices') or []
            if interval.get('status')!='ok' or len(options)!=1 or options[0].get('state')!='active':
                valid=False
            else:
                option=options[0]
                choices.append(dict(ordinal=option.get('ordinal1'),ko=option.get('pillar',{}).get('ko'),
                                    hanja=option.get('pillar',{}).get('hanja')))
    if valid: result['current_luck']=common(choices)
    traces=[c.get('calculation_trace') or {} for c in candidates]
    for label,ready in (
        ('표준시·서머타임: 엔진 시간대 이력 사용',all('offset_seconds' in t for t in traces)),
        ('경도 보정: 엔진 진태양시 결과 사용',all(t.get('apparent_solar') for t in traces)),
        ('균시차: 엔진 계산값 반영',all('equation_of_time_seconds' in (t.get('apparent_solar') or {}) for t in traces))):
        result['corrections'].append(label if ready else label.split(':')[0]+': 적용 정보 확인 불가')
    return result


def build_response(form,calculate=None):
    request=cli.parse_request(input_argv(form))
    output=cli.evaluate(request,TOPICS,FLOWS,all_sections=True,calculate=calculate)
    ok=output['code']==0
    sections={s['key']:s for s in output['sections']}
    if not ok:
        reason=('natal_unavailable_or_abstained' if output['payload'].get('calculation',{}).get('status')!='ok'
                else 'flow_checker_failed')
        for key in FLOWS:
            sections.setdefault(key,dict(key=key,status='abstain',reasons=[reason]))
    from report import build_report, project_report
    with contextlib.redirect_stdout(cli.Discard()),contextlib.redirect_stderr(cli.Discard()):
        report=project_report(build_report(request,output['payload']))
        zodiac=build_zodiac(request,output['payload'])
        newyear=project_newyear(build_newyear(request,output['payload']))
        me=project_me(build_me(output['payload']))
        manse=project_markup(render_manse(build_manse(request,output['payload'],
                           city=None if form['city']=='custom' else form['city'])))
    # Manse explicitly displays birth values in memory; no raw traces, drafts or exception strings.
    return dict(status='ok' if ok else 'empty',summary=summary(output['payload'],form['unknown_time']),
                base=dict(status='ok' if ok else 'abstain',body=output['reading']['body'] if ok else HOLD),
                sections=[dict(key=k,label=sections.get(k,{}).get('label',LABELS[k]),tab_label=LABELS[k],
                               status=sections.get(k,{}).get('status','abstain'),
                               display_fragments=display_fragments(sections.get(k,{})),
                               body=sections[k]['body'] if sections.get(k,{}).get('status')=='ok'
                               else hold_message(sections.get(k,{})))
                          for k in TOPICS+FLOWS],report=report,zodiac=zodiac,newyear=newyear,me=me,manse=manse,
                category_years=category_years(sections,hold_message),
                disclaimer=load_cards()['required_disclaimer'])


class LocalServer(HTTPServer):
    # Deliberately serial: engine diagnostics redirect process stdout/stderr.
    def shutdown_request(self,request):
        # E-001: deliver the response before discarding late POST bytes. Bounded
        # disposal only: no parsing, logging, persistence or unbounded waits.
        try:
            request.shutdown(socket.SHUT_WR)
            deadline=time.monotonic()+0.25
            remaining=65536
            while remaining:
                timeout=deadline-time.monotonic()
                if timeout<=0: break
                request.settimeout(timeout)
                chunk=request.recv(min(4096,remaining))
                if not chunk: break
                remaining-=len(chunk)
        except OSError: pass
        finally: request.close()

    def handle_error(self,request,client_address):
        pass  # Never print tracebacks or request contents.


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(10)

    def reply(self,status,body,content_type='application/json; charset=utf-8'):
        self.send_response(status)
        self.send_header('Content-Type',content_type)
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store, max-age=0')
        self.send_header('Pragma','no-cache')
        self.send_header('Expires','0')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        nonce=self.server.token
        self.send_header('Content-Security-Policy',
            f"default-src 'none'; script-src 'nonce-{nonce}'; style-src 'nonce-{nonce}'; "
            "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.send_header('Connection','close')
        self.end_headers()
        self.wfile.write(body)
        self.close_connection=True

    def send_error(self,code,message=None,explain=None):
        messages={400:'입력 형식을 확인해 주세요.',403:'화면 연결 정보가 만료되었거나 요청이 허용되지 않았어요. 화면을 새로 열어 주세요.',
                  413:'입력 크기가 허용 범위를 넘었어요.',415:'지원하지 않는 요청 형식이에요.',
                  500:'로컬 계산 중 오류가 났어요. 다시 시도해 주세요.',
                  503:'풀이 카드 버전 확인이 필요해요. 입력 문제가 아니에요. 카드 반영 후 화면을 새로 열어 주세요.'}
        self.reply(code,json.dumps(dict(error=messages.get(code,'요청한 화면을 찾거나 처리할 수 없어요.')),ensure_ascii=False).encode())

    def valid_host(self):
        return self.headers.get_all('Host')==[self.server.authority]

    def do_GET(self):
        if not self.valid_host(): return self.send_error(403)
        if self.path!='/': return self.send_error(404)
        try:
            ui=json.dumps(load_zodiac_ui(),ensure_ascii=False)
            menu=json.dumps(menu_ui(),ensure_ascii=False)
            manse=json.dumps({k:v for k,v in load_manse_cards().items()
                              if k in ('labels','help','notes','status','required_disclaimer')},ensure_ascii=False)
        except (OSError,ValueError,KeyError,TypeError):
            return self.send_error(500)
        # Only public card copy, never user input; prevent script-element breakouts.
        for char,escaped in (('<',r'\u003c'),('>',r'\u003e'),('&',r'\u0026'),
                             ('\u2028',r'\u2028'),('\u2029',r'\u2029')):
            ui=ui.replace(char,escaped)
            menu=menu.replace(char,escaped)
            manse=manse.replace(char,escaped)
        page=Path(__file__).with_name('local_web.html').read_text(encoding='utf-8')
        options=''.join(f'<option value="{html.escape(k)}">{k} · {v:.2f}° (근사값)</option>' for k,v in CITIES.items())
        page=page.replace('__CITIES__',options).replace('__TODAY__',cli.today_korea()).replace('__TOKEN__',self.server.token)
        page=page.replace('__ZODIAC_UI__',ui)
        page=page.replace('__MENU_UI__',menu)
        page=page.replace('__MANSE_UI__',manse)
        self.reply(200,page.encode(),'text/html; charset=utf-8')

    def do_POST(self):
        if not self.valid_host() or self.headers.get('Origin')!='http://'+self.server.authority:
            return self.send_error(403)
        if not secrets.compare_digest(self.headers.get('X-Local-Token',''),self.server.token):
            return self.send_error(403)
        if self.path not in ('/api/reading','/api/zodiac','/api/manse-calendar'): return self.send_error(404)
        if self.headers.get_content_type()!='application/json': return self.send_error(415)
        lengths=self.headers.get_all('Content-Length') or []
        if self.headers.get('Transfer-Encoding') or len(lengths)!=1 or not lengths[0].isdigit():
            return self.send_error(400)
        size=int(lengths[0])
        if not 0<size<=4096: return self.send_error(413)
        try:
            with contextlib.redirect_stdout(cli.Discard()),contextlib.redirect_stderr(cli.Discard()):
                raw=self.rfile.read(size)
                if len(raw)!=size: raise cli.InputError('incomplete')
                try: form=json.loads(raw)
                except (ValueError,UnicodeError): raise cli.InputError('Invalid JSON') from None
                if self.path=='/api/zodiac':
                    if form!={}: raise cli.InputError('No input accepted')
                    response=build_zodiac()
                elif self.path=='/api/manse-calendar':
                    if not isinstance(form,dict) or set(form)!={'year','month'}:
                        raise cli.InputError('Invalid calendar request')
                    cli.load_engine()
                    try: data=calendar_data(form['year'],form['month'])
                    except CalendarRangeError: raise cli.InputError('Calendar outside range') from None
                    response=dict(tree=project_markup(render_calendar(data)))
                else: response=self.server.renderer(form)
                body=json.dumps(response,ensure_ascii=False).encode()
            self.reply(200,body)
        except FormError as error:
            self.reply(400,json.dumps(dict(error=FIELD_ERRORS[error.field],field=error.field),ensure_ascii=False).encode())
        except cli.InputError:
            self.send_error(400)
        except (MeCardError,ManseCardError,AliasCardError):
            self.send_error(503)
        except Exception:
            self.send_error(500)


def create_server(port=8765,renderer=None):
    server=LocalServer(('127.0.0.1',port),Handler)
    server.authority='127.0.0.1:'+str(server.server_port)
    server.token=secrets.token_urlsafe(32)
    server.renderer=renderer or build_response
    return server


def main():
    # This workspace's existing runtime/engine, or the explicit trusted CLI setting.
    if not os.environ.get('SAJU_ENGINE_PATH'):
        root=Path(__file__).resolve().parents[3]
        os.environ['SAJU_ENGINE_PATH']=str(root/'restored-20260924/dhsm/work/saju-kr-engine-resume-20260915')
    try:
        server=create_server()
        cli.install_readonly_guard()  # Listener already bound; no new binds, outbound network or writes.
        print('로컬 검토 화면: http://127.0.0.1:8765 (종료: Ctrl+C)',flush=True)
        try: server.serve_forever()
        except KeyboardInterrupt: pass
        finally: server.server_close()
    except Exception:
        print('로컬 서버를 시작하지 못했어요. 포트와 실행 환경을 확인해 주세요.')
        return 1
    return 0


if __name__=='__main__': raise SystemExit(main())
