"""Single-user, loopback-only review UI. No request/result persistence or dependencies."""
import sys
sys.dont_write_bytecode = True

import contextlib
from datetime import date
import html
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import secrets

import run_reading as cli
from reading import active_ten, LEE_METHOD, load_cards

HOLD='이 부분은 지금 정보로는 판단하지 않아요'
TOPICS=('temperament','love','money','work','lack')
FLOWS=('year','next_year','month')
LABELS=dict(zip(TOPICS+FLOWS,('기질','연애','돈','일','빈자리','올해','내년','이번 달')))
CITIES=dict(zip(('서울','인천','수원','춘천','강릉','원주','대전','세종','천안','청주','전주','광주',
                 '대구','포항','울산','부산','창원','제주'),
                (126.98,126.71,127.03,127.73,128.88,127.95,127.38,127.29,127.15,127.49,127.15,126.85,
                 128.60,129.37,129.31,129.08,128.68,126.53)))


def input_argv(form):
    fields={'date','time','unknown_time','calendar','leap','gender','city','longitude','reference_date'}
    if not isinstance(form,dict) or set(form)!=fields:
        raise cli.InputError('입력 항목을 확인해 주세요.')
    for key,value in form.items():
        if key in ('unknown_time','leap'):
            if type(value) is not bool: raise cli.InputError('선택 항목을 확인해 주세요.')
        elif not isinstance(value,str) or len(value)>40:
            raise cli.InputError('입력 형식을 확인해 주세요.')
    if form['city']!='custom' and form['city'] not in CITIES:
        raise cli.InputError('출생지를 선택해 주세요.')
    longitude=form['longitude'] if form['city']=='custom' else str(CITIES[form['city']])
    reference=form['reference_date'] or cli.today_korea()
    date.fromisoformat(reference)
    args=['--date',form['date'],'--calendar',form['calendar'],'--gender',form['gender'],
          '--place',longitude,'--reference-date',reference]
    if not form['unknown_time']:
        if not form['time']: raise cli.InputError('시각을 입력하거나 모름을 선택해 주세요.')
        args+=['--time',form['time']]
    if form['leap']: args+=['--leap']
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
    # Send no drafts, provenance, input dates, raw traces, or engine exception strings.
    return dict(status='ok' if ok else 'empty',summary=summary(output['payload'],form['unknown_time']),
                base=dict(status='ok' if ok else 'abstain',body=output['reading']['body'] if ok else HOLD),
                sections=[dict(key=k,label=sections.get(k,{}).get('label',LABELS[k]),tab_label=LABELS[k],
                               status=sections.get(k,{}).get('status','abstain'),
                               body=sections[k]['body'] if sections.get(k,{}).get('status')=='ok' else HOLD)
                          for k in TOPICS+FLOWS],disclaimer=load_cards()['required_disclaimer'])


class LocalServer(HTTPServer):
    # Deliberately serial: engine diagnostics redirect process stdout/stderr.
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
        self.reply(code,json.dumps(dict(error='요청을 처리하지 못했어요. 입력을 확인하고 다시 시도해 주세요.'),ensure_ascii=False).encode())

    def valid_host(self):
        return self.headers.get_all('Host')==[self.server.authority]

    def do_GET(self):
        if not self.valid_host(): return self.send_error(403)
        if self.path!='/': return self.send_error(404)
        page=Path(__file__).with_name('local_web.html').read_text(encoding='utf-8')
        options=''.join(f'<option value="{html.escape(k)}">{k} · {v:.2f}° (근사값)</option>' for k,v in CITIES.items())
        page=page.replace('__CITIES__',options).replace('__TODAY__',cli.today_korea()).replace('__TOKEN__',self.server.token)
        self.reply(200,page.encode(),'text/html; charset=utf-8')

    def do_POST(self):
        if not self.valid_host() or self.headers.get('Origin')!='http://'+self.server.authority:
            return self.send_error(403)
        if not secrets.compare_digest(self.headers.get('X-Local-Token',''),self.server.token):
            return self.send_error(403)
        if self.path!='/api/reading': return self.send_error(404)
        if self.headers.get_content_type()!='application/json': return self.send_error(415)
        lengths=self.headers.get_all('Content-Length') or []
        if self.headers.get('Transfer-Encoding') or len(lengths)!=1 or not lengths[0].isdigit():
            return self.send_error(400)
        size=int(lengths[0])
        if not 0<size<=4096: return self.send_error(413)
        try:
            with contextlib.redirect_stdout(cli.Discard()),contextlib.redirect_stderr(cli.Discard()):
                raw=self.rfile.read(size)
                if len(raw)!=size: raise ValueError('incomplete')
                form=json.loads(raw)
                response=self.server.renderer(form)
                body=json.dumps(response,ensure_ascii=False).encode()
            self.reply(200,body)
        except (cli.InputError,ValueError,TypeError):
            self.send_error(400)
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
