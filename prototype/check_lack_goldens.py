"""Four synthetic lack-topic results, stdout only."""
import json
from test_reading import fixtures
from lack_topics import assemble_lack

if __name__=='__main__':
    sources=fixtures()
    cases=[dict(fixture=k,**assemble_lack(sources[k]))
           for k in ('ordinary','unknown_classified','ipchun_before','lunar_1940')]
    print(json.dumps(dict(basis='synthetic_implementation_regression_not_independent_truth',cases=cases),
                     ensure_ascii=False,indent=2))
