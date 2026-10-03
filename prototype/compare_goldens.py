"""Read synthetic golden outputs; report exact cross-reading repetition only."""
from itertools import combinations
import json
from pathlib import Path
import re


def sentences(paragraph):
    return re.split(r'(?<=[.!?])\s+', paragraph.strip())


def repetitions(cases):
    paragraphs = [(c['fixture'], i + 1, p, sentences(p))
                  for c in cases for i, p in enumerate(c['reading']['body'].split('\n\n')) if p]
    whole, runs = {}, {}
    pairs = set()
    for a, b in combinations(paragraphs, 2):
        if a[0] == b[0]:
            continue
        members = ((a[0], a[1]), (b[0], b[1]))
        if a[2] == b[2] and len(a[3]) >= 3:
            whole.setdefault(a[2], set()).update(members)
        for i in range(len(a[3])):
            for j in range(len(b[3])):
                if i and j and a[3][i - 1] == b[3][j - 1]:
                    continue  # Count a maximal run, not its overlapping suffixes.
                length = 0
                while i + length < len(a[3]) and j + length < len(b[3]) and a[3][i + length] == b[3][j + length]:
                    length += 1
                if length >= 3:
                    key = tuple(a[3][i:i + length])
                    runs.setdefault(key, set()).update(members)
                    pairs.add(tuple(sorted((a[0], b[0]))))
    return {
        'identical_paragraph_types': len(whole),
        'identical_paragraph_occurrences': sum(len(v) for v in whole.values()),
        'identical_paragraphs': [{'text': p, 'members': sorted(v)} for p, v in sorted(whole.items())],
        'consecutive_sentence_run_types': len(runs),
        'reading_pairs_with_shared_run': len(pairs),
        'shared_runs': [{'sentences': list(p), 'members': sorted(v)} for p, v in sorted(runs.items())],
    }


def main():
    root = Path(__file__).resolve().parent
    results = {}
    for name in ('v05', 'v06'):
        data = json.loads((root / f'goldens-{name}.json').read_text(encoding='utf-8-sig'))
        results[name] = repetitions(data['cases'])
    print(json.dumps({'method': 'Exact paragraphs of >=3 sentences; separately maximal identical sentence runs within paragraphs across different readings. No semantic similarity or cross-paragraph joins.',
                      'results': results}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
