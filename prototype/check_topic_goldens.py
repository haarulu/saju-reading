"""Twelve synthetic fixture/topic results to stdout; no personal input accepted."""
import json
from test_reading import fixtures
from topics import assemble_topic


def main():
    sources = fixtures()
    cases = [dict(fixture=key, **assemble_topic(sources[key], topic))
             for key in ('ordinary', 'unknown_classified', 'ipchun_before', 'lunar_1940')
             for topic in ('temperament', 'relationship', 'work')]
    print(json.dumps({'basis': 'synthetic_implementation_regression_not_independent_truth',
                      'cases': cases}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
