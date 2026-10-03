"""Summaries of existing synthetic fixtures only; no personal input/output."""
import json
from reading import assemble, validate
from test_reading import fixtures


def main():
    cases = fixtures()
    summaries = []
    for key in ('ordinary', 'unknown_classified', 'ipchun_before', 'lunar_1940'):
        result = assemble(cases[key])
        summaries.append({'fixture': key, 'validation': validate(cases[key], result),
                          'reading': result,
                          'used_card_ids': result['used_card_ids'], 'omissions': result['omissions'],
                          'day_candidates': result.get('day_candidates', [])})
    print(json.dumps({'basis': 'synthetic_implementation_regression_not_independent_truth',
                      'cases': summaries}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
