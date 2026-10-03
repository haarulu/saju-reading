"""Conditional portraits grouped by day pillar and exact civil-time intervals."""
from datetime import datetime, timedelta


def merge_ranges(ranges):
    merged = []
    for start, end in sorted(ranges):
        if end <= start:
            raise ValueError('Invalid civil interval')
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(end, merged[-1][1]))
        else:
            merged.append((start, end))
    return merged


def duration_us(ranges):
    return sum((end - start) // timedelta(microseconds=1) for start, end in ranges)


def civil_coverage(groups):
    """Union local-clock labels, excluding nonexistent gaps and counting folds once.

    Native engine endpoints are microsecond-resolution inclusive. Add ONE
    microsecond, not a whole second, when converting to half-open intervals.
    Cross-group wall-clock overlap is ambiguous: abstain instead of guessing.
    """
    merged = []
    try:
        days = set()
        for members in groups:
            ranges = []
            for _, candidate in members:
                if not candidate.get('intervals'):
                    raise ValueError('Missing intervals')
                for interval in candidate['intervals']:
                    start = datetime.fromisoformat(interval['local_start'])
                    end = datetime.fromisoformat(interval['local_end_inclusive'])
                    if start.utcoffset() is None or end.utcoffset() is None:
                        raise ValueError('Missing offset')
                    # A fold/gap spanning a single unsplit interval cannot be measured here.
                    if start.utcoffset() != end.utcoffset() or start.date() != end.date():
                        raise ValueError('Unsplit civil discontinuity')
                    days.add(start.date())
                    ranges.append((start.replace(tzinfo=None), end.replace(tzinfo=None) + timedelta(microseconds=1)))
            merged.append(merge_ranges(ranges))
        if len(days) != 1:
            raise ValueError('Expected one civil date')
        total = duration_us(merge_ranges([r for ranges in merged for r in ranges]))
        if total <= 0 or sum(duration_us(x) for x in merged) != total:
            raise ValueError('Cross-group overlap')
    except (KeyError, TypeError, ValueError):
        return [{'status': 'abstain', 'civil_intervals': [],
                 'reason': 'missing_or_ambiguous_civil_intervals'} for _ in groups]
    result = []
    for ranges in merged:
        result.append({'status': 'ok',
                       'civil_intervals': [{'start': a.time().isoformat(),
                                            'end_inclusive': (b - timedelta(microseconds=1)).time().isoformat()}
                                           for a, b in ranges],
                       'method': 'civil_label_union_exact_inclusive_endpoints'})
    return result


def assemble_day_candidates(payload, cards):
    from reading import (SOURCE_HASHES, STEMS, application_documents, assemble,
                         finish_reading, pointer, season_atmos)
    candidates = payload['calculation']['data']['candidates']
    grouped = {}
    for index, candidate in enumerate(candidates):
        grouped.setdefault(candidate['pillars']['day']['index0'], []).append((index, candidate))
    groups = list(grouped.values())
    coverage = civil_coverage(groups)
    sections, omissions, displays = [], [], []

    def common(members, path):
        refs = [f'/calculation/data/candidates/{i}/{path}' for i, _ in members]
        try:
            values = [pointer(payload, ref) for ref in refs]
        except (KeyError, IndexError, TypeError, ValueError):
            return None, []
        if any(v != values[0] for v in values[1:]):
            return None, []
        return values[0], ['/calculation/status'] + refs

    def part(text, ids, refs, template, kind='tradition_interpretation'):
        return {'text': text, 'card_ids': ids, 'evidence_refs': sorted(set(refs)), 'template_id': template,
                'claim_kind': kind, 'source_kind': 'authored_general', 'method': None, 'review_status': 'draft'}

    def add(name, parts):
        if parts:
            sections.append({'id': name, 'fragments': parts})

    all_members = list(enumerate(candidates))
    day_refs = [f'/calculation/data/candidates/{i}/pillars/day' for i in range(len(candidates))]
    uncertainty_card = cards['uncertainty']['birth_time_candidates']

    def minute_label(clock):
        t = datetime.fromisoformat('2000-01-01T' + clock)
        return f"{'오전' if t.hour < 12 else '오후'} {t.hour % 12 or 12}시" + (f' {t.minute}분' if t.minute else '')

    def labels_for(measure):
        labels = []
        for interval in measure['civil_intervals']:
            values = []
            for field in ('start', 'end_inclusive'):
                clock = interval[field]
                opposite = 'end_inclusive' if field == 'start' else 'start'
                shared_minute = any(x[opposite][:5] == clock[:5]
                                    for m in coverage for x in m['civil_intervals']
                                    if x[opposite] != clock)
                values.append(minute_label(clock) + (' 무렵' if shared_minute else ''))
            if values[0].split()[0] == values[1].split()[0]:
                values[1] = values[1].split(' ', 1)[1]
            labels.append(uncertainty_card['candidate_label'].format(start=values[0], end=values[1]))
        return labels

    opening = uncertainty_card['opening']
    if len(groups) != 2:
        opening = opening.replace('두 가지', '여러 가지')
    add('candidate_intro', [part(opening, ['uncertainty.birth_time_candidates'],
                                 ['/calculation/status'] + day_refs, 'conditional_intro_v03', 'computed_observation')])
    common_facts = {}
    for position in ('year', 'month'):
        value, refs = common(all_members, 'pillars/' + position)
        if value is not None:
            common_facts[position] = {'pillar': value, 'evidence_refs': refs}
    season, season_refs = common(all_members, 'pillars/month/branch_index0')
    if type(season) is int and 0 <= season < 12:
        add('common_background', [part(f'{season_atmos(cards, season)}에 태어났네요.', ['portrait.season_atmos'],
                                        season_refs, 'shared_season_v02', 'authored_image')])
    for number, (members, measure) in enumerate(zip(groups, coverage), 1):
        group_id = 'day_' + str(members[0][1]['pillars']['day']['index0'])
        stem, refs = common(members, 'pillars/day/stem_index0')
        key = STEMS[stem] if type(stem) is int and 0 <= stem < 10 else None
        card = cards.get('day_master', {}).get(key)
        ordinal = ['첫 번째', '두 번째', '세 번째', '네 번째'][number - 1] if number <= 4 else '다음'
        interval_refs = [f'/calculation/data/candidates/{i}/intervals' for i, _ in members]
        labels = labels_for(measure)
        # Disjoint intervals get separate paragraphs; never bridge a gap or join
        # labels with "또는". Ambiguous timing remains explicitly unspecified.
        for label_index, label in enumerate(labels or [f'{ordinal} 결을 따로 살펴볼게요.']):
            parts = [part(label, ['uncertainty.birth_time_candidates'], interval_refs,
                          'conditional_interval_v05', 'computed_observation')]
            if card:
                parts.append(part(cards['portrait']['template_candidate'].format(
                    portrait_copula=card['portrait_copula'], portrait_light=card['portrait_light']),
                    ['portrait.template_candidate', 'day_master.' + key], refs, 'conditional_portrait_v04', 'authored_image'))
            else:
                omissions.append({'section': group_id + '.portrait', 'reason': 'missing_day_card'})
            add(group_id if len(labels) <= 1 else f'{group_id}_interval_{label_index + 1}', parts)
        displays.append({'id': group_id, 'member_candidate_ids': [c['candidate_id'] for _, c in members],
                         'day_pillar': members[0][1]['pillars']['day'], **measure,
                         'interval_labels': labels, 'element_variants': [],
                         'evidence_refs': refs + interval_refs})
    # Same original payload, no representative candidate and no re-scoring.
    # Reuse common selectors rather than a second implementation of their gates.
    shared = assemble(payload, cards, _split_days=False)
    sections.extend(s for s in shared['sections'] if s['id'] in ('temperament', 'tension', 'flow'))
    omissions.extend(o for o in shared['omissions'] if o['section'] not in ('portrait', 'closing'))
    omissions += [{'section': 'candidate_temperament', 'reason': 'v031_conditional_portraits_only'},
                  {'section': 'closing', 'reason': 'no_single_confirmed_opening_image'}]
    notice = part(cards['uncertainty']['birth_time_unknown'], ['uncertainty.birth_time_unknown'],
                  ['/calculation/status'] + day_refs + [f'/calculation/data/candidates/{i}/intervals'
                                                      for i in range(len(candidates))],
                  'unknown_time_notice_v05', 'computed_observation')
    return finish_reading({'schema': 'saju-reading-prototype-v0.6', 'mode': 'day_candidates',
            'birth_time_unknown': True, 'review_status': 'draft', 'production_eligible': False,
            'sections': sections, 'day_candidates': displays, 'common_facts': common_facts,
            'uncertainty_notice': notice, 'omissions': omissions,
            'disclaimer': cards['required_disclaimer'], 'source_hashes': SOURCE_HASHES.copy(),
            'application_documents': application_documents(),
            'caveats': ['정확한 포함 끝점은 메타데이터에 보존하고 본문은 분 단위 버림으로 표시합니다. 같은 분 경계는 무렵입니다.',
                        '구간을 가로지르는 공백은 합치지 않으며 겹침·누락이 모호하면 표시를 보류합니다.',
                        '후보별 서술은 조건부 창작 풀이이며 시각이나 일주를 확정하지 않습니다.']})
