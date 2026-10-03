"""Synthetic fixtures only; complete topic results to stdout."""
import json
from test_reading import fixtures
from life_topics import assemble_life

if __name__=='__main__':
    sources=fixtures()
    cases=[dict(fixture=key,**assemble_life(sources[key],topic))
           for key in ('ordinary','unknown_classified','ipchun_before','lunar_1940')
           for topic in ('love','money','work')]
    print(json.dumps(dict(basis='synthetic_implementation_regression_not_independent_truth',cases=cases),
                     ensure_ascii=False,indent=2))
