"""Explicit synthetic ordinary fixture only; print appendix prose, never save inputs."""
import contextlib
import json
from pathlib import Path

from run_reading import load_engine, Discard
from report import build_report, render_report


def example():
    fixture=json.loads((Path(__file__).parent/'fixtures/MVP-v1.json').read_text(encoding='utf-8'))
    request=dict(next(c['input'] for c in fixture['cases'] if c['id']=='ordinary'))
    request['reference_date']='2026-10-03'
    with contextlib.redirect_stdout(Discard()),contextlib.redirect_stderr(Discard()):
        payload=load_engine()(request)
        report=build_report(request,payload)
    return report


if __name__=='__main__':
    print(render_report(example()))
