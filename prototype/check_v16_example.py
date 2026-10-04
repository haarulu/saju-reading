"""Only the existing synthetic ordinary fixture; appendix for v16 review."""
import contextlib
import json
from pathlib import Path

from run_reading import load_engine, Discard
from life_topics import assemble_life
from flow_source import build_flows, KasiPeriods
from report import build_report, render_report


def example():
    fixture=json.loads((Path(__file__).parent/'fixtures/MVP-v1.json').read_text(encoding='utf-8'))
    request=dict(next(c['input'] for c in fixture['cases'] if c['id']=='ordinary'))
    request['reference_date']='2026-10-03'
    with contextlib.redirect_stdout(Discard()),contextlib.redirect_stderr(Discard()):
        calculate=load_engine(); payload=calculate(request)
        life=[assemble_life(payload,topic) for topic in ('love','money','work')]
        flow=build_flows(request,payload,['year'],['love','money','work'],calculate,KasiPeriods())[0]
        report=build_report(request,payload)
    assert all(r['status']=='ok' for r in [*life,flow,report]),'Synthetic appendix unexpectedly abstained'
    parts=['## 부록 — 합성 ordinary (기준일 2026-10-03)',
           '기존 ordinary 합성 사례를 같은 엔진으로 재계산했다. 개인 입력이나 실제 인물 결과가 아니다.']
    for result in life: parts.extend(['### 생활 풀이 · '+result['label'],result['body']])
    parts.extend(['### 올해 흐름 전문',flow['body']])
    selected=dict(report,chapters=[chapter for chapter in report['chapters'] if chapter['id'] in ('ch3','ch4')])
    parts.extend(['### 리포트 ch3·ch4 전문',render_report(selected)])
    return '\n\n'.join(parts)


if __name__=='__main__': print(example())
