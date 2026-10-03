"""User-approved reading-only main-qi table; engine ten-god values reused verbatim.

통용 본기 표, 원문 출처 미확인 (full table). See MAIN-QI-SOURCE.md.
No hidden-stem weighting, force estimate, calendar or engine changes.
"""
from reading import STEMS, active_ten

MAIN_STEMS = ('gui', 'ji', 'jia', 'yi', 'wu', 'bing', 'ding', 'ji', 'geng', 'xin', 'wu', 'ren')
FAMILY_ORDER = ('peer', 'output', 'wealth', 'power', 'resource')
BASIS = 'stems_and_branch_main'


def count_candidate(candidate, mapping, exclude_hour=False):
    day = candidate.get('pillars', {}).get('day', {}).get('stem_index0')
    if type(day) is not int or not 0 <= day < 10:
        return None
    families = dict.fromkeys(FAMILY_ORDER, 0)
    tens = dict.fromkeys(mapping, 0)
    refs = ['pillars/day/stem_index0']
    excluded, mains = [], {}

    def usable(ten, target):
        return (active_ten(ten) and ten.get('day_stem_id') == STEMS[day]
                and ten.get('target_stem_id') == target and ten.get('ten_god_id') in mapping)

    def add(ten):
        tens[ten['ten_god_id']] += 1
        families[mapping[ten['ten_god_id']]] += 1

    for pos in ('year', 'month') if exclude_hour else ('year', 'month', 'hour'):
        stem = candidate.get('pillars', {}).get(pos, {}).get('stem_index0')
        ten = candidate.get('facts', {}).get(pos, {}).get('ten_god')
        if type(stem) is not int or not 0 <= stem < 10 or not usable(ten, STEMS[stem]):
            return None
        add(ten)
        refs += [f'facts/{pos}/ten_god', f'pillars/{pos}/stem_index0']
    for pos in ('year', 'month', 'day') if exclude_hour else ('year', 'month', 'day', 'hour'):
        branch = candidate.get('pillars', {}).get(pos, {}).get('branch_index0')
        main = MAIN_STEMS[branch] if type(branch) is int and 0 <= branch < 12 else None
        hidden = candidate.get('facts', {}).get(pos, {}).get('hidden_stems') or []
        matches = [(i, h) for i, h in enumerate(hidden) if h.get('stem_id') == main and main is not None]
        mains[pos] = None
        refs += [f'pillars/{pos}/branch_index0', f'facts/{pos}/hidden_stems']
        if len(matches) != 1 or not usable(matches[0][1].get('ten_god'), main):
            excluded.append(dict(position=pos, branch_index0=branch, expected_stem_id=main,
                                 reason='main_missing_ambiguous_or_unapproved'))
            continue
        index, item = matches[0]
        add(item['ten_god'])
        mains[pos] = mapping[item['ten_god']['ten_god_id']]
        refs.append(f'facts/{pos}/hidden_stems/{index}/ten_god')
    return dict(basis=BASIS, families=families, ten_gods=tens, main_families=mains,
                excluded_branches=excluded, complete=not excluded, hour_excluded=exclude_hour,
                evidence_paths=refs)


def winner(row):
    leaders = [f for f in FAMILY_ORDER if row['families'][f] == max(row['families'].values())]
    month = row['main_families'].get('month')
    return month if month in leaders else leaders[0]
