"""Synthetic flow goldens to stdout only; full prose belongs in REPORT-v13.md."""
import hashlib
import json
from pathlib import Path
from run_reading import load_engine, install_readonly_guard
from flow_source import build_flows, EnginePeriods


def collect():
    calculate=load_engine()
    periods=EnginePeriods()
    inputs={}
    for name in ('MVP-v1.json','MVP-historical-v1.json'):
        for c in json.loads((Path(__file__).parent/'fixtures'/name).read_text(encoding='utf-8'))['cases']:
            inputs[c['id']]=c['input']
    cases=[]
    for key in ('ordinary','unknown_classified','ipchun_before','lunar_1940'):
        request=dict(inputs[key])
        request.setdefault('reference_date','2024-06-15')
        payload=calculate(request)
        for r in build_flows(request,payload,['year','next_year','month'],['love','money','work'],calculate,periods):
            cases.append(dict(fixture=key,**r))
    return cases


def fingerprints(cases):
    return [dict(fixture=c['fixture'],mode=c['mode'],status=c['status'],
                 sha256=hashlib.sha256(c['draft_body'].encode('utf-8')).hexdigest())
            for c in cases]


if __name__=='__main__':
    install_readonly_guard()
    print(json.dumps(collect(),ensure_ascii=False))
