"""Print only the existing synthetic ordinary example requested for v16b."""
import contextlib
import json
from pathlib import Path
from run_reading import load_engine, Discard
from life_topics import assemble_life
from check_v16b_goldens import report_case


def example():
    fixture=json.loads((Path(__file__).parent/'fixtures/MVP-v1.json').read_text(encoding='utf-8'))
    request=dict(next(c['input'] for c in fixture['cases'] if c['id']=='ordinary'))
    request['reference_date']='2026-10-03'
    with contextlib.redirect_stdout(Discard()),contextlib.redirect_stderr(Discard()):
        payload=load_engine()(request)
        life=[assemble_life(payload,topic) for topic in ('love','work')]
        report=report_case(payload)
    assert all(r['status']=='ok' for r in [*life,report]),'synthetic example abstained'
    parts=['## 부록 — 합성 ordinary',
           '기존 ordinary 합성 입력을 기준일 2026-10-03으로 재계산했다. 실제 인물의 출생 입력이 아니다.']
    for result in life: parts.extend(['### 생활 풀이 · '+result['label'],result['body']])
    section=next(s for c in report['chapters'] for s in c['items'] if s['id']=='serious_years')
    parts.append('### 리포트 · '+section['label'])
    entries=[entry for entry in section['entries'] if entry['year'] in (2028,2029)]
    assert [entry['year'] for entry in entries]==[2028,2029]
    parts.extend(entry['body'] for entry in entries)
    parts.append(report['disclaimer'])
    return '\n\n'.join(parts)


if __name__=='__main__': print(example())
