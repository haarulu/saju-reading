"""Authored topic cards selected from explicit engine facts; no recalculation."""
import hashlib
import json
import re

from reading import MATERIALS, STEMS, FORBIDDEN, TERMS, active_ten, check_endings, variant

TOPIC_HASH = '64f1968f7d5787f6a407959c8fa1a5de2c332feeb1e369453975e6fcda7bc176'
FAMILY_ORDER = ('peer', 'output', 'wealth', 'power', 'resource')


def load_topic_cards():
    raw = (MATERIALS / 'topic-cards-draft-v0.1.json').read_bytes()
    if hashlib.sha256(raw).hexdigest() != TOPIC_HASH:
        raise ValueError('Topic card hash mismatch')
    return json.loads(raw.decode('utf-8'))


def select_family(payload, cards):
    # Current calculate_mvp facts expose visible ten_god and hidden_stems, but
    # no principal-qi marker/ten-god field. Never infer it from array position,
    # element counts or a newly invented branch table. Use the approved fallback.
    result = dict(status='abstain', family=None, basis='stems_only', hour_excluded=False,
                  candidate_counts=[], evidence_refs=['/calculation/status'], reasons=[],
                  caveats=['branch_principal_ten_god_not_exposed', 'month_principal_ten_god_not_exposed',
                           'counts_are_not_strength_or_useful_god'])
    calc = payload.get('calculation') or {}
    candidates = (calc.get('data') or {}).get('candidates') or []
    if calc.get('status') != 'ok' or not candidates:
        result['reasons'] = ['calculation_unavailable_or_abstained']
        return result
    unknown = any('출생 시각 미상' in c for c in (payload.get('strength') or {}).get('caveats', []))

    def count(positions):
        rows, refs = [], ['/calculation/status']
        for i, candidate in enumerate(candidates):
            day = candidate.get('pillars', {}).get('day', {}).get('stem_index0')
            if type(day) is not int or not 0 <= day < len(STEMS):
                return None, refs
            counts = dict.fromkeys(FAMILY_ORDER, 0)
            refs.append(f'/calculation/data/candidates/{i}/pillars/day/stem_index0')
            for position in positions:
                ten = candidate.get('facts', {}).get(position, {}).get('ten_god')
                if not active_ten(ten) or ten.get('day_stem_id') != STEMS[day]:
                    return None, refs
                family = cards['selection']['family_of_ten_god'].get(ten['ten_god_id'])
                if family not in counts:
                    return None, refs
                counts[family] += 1
                refs.append(f'/calculation/data/candidates/{i}/facts/{position}/ten_god')
            rows.append(counts)
        return rows, refs

    def winners(rows):
        # Month principal-qi tiebreak is unavailable in this engine's schema.
        return [max(FAMILY_ORDER, key=lambda key: row[key]) for row in rows]

    rows, refs = count(('year', 'month', 'hour'))
    if rows is None:
        result['reasons'] = ['missing_or_unapproved_visible_ten_god']
        return result
    chosen = winners(rows)
    if len(set(chosen)) > 1 and unknown:
        result['hour_excluded'] = True
        rows, refs = count(('year', 'month'))
        chosen = winners(rows)
    result.update(candidate_counts=rows, candidate_families=chosen, evidence_refs=refs)
    if len(set(chosen)) != 1:
        result['reasons'] = ['candidate_families_disagree']
        return result
    result.update(status='ok', family=chosen[0])
    return result


def check_topic(body):
    """Existing lexical/end-word rules, with independent 100..250/no-question budget."""
    forbidden = [word for word in FORBIDDEN if word in body]
    terms = re.findall('|'.join(sorted(map(re.escape, TERMS), key=len, reverse=True)), body)
    # A standalone "나요" in "힘이 나요" is a declarative verb, not a question.
    question = bool(re.search(r'[?？]|[가-힣]+(?:나요|까요|습니까)\s*[.!。]?(?:\s|$)', body))
    endings = check_endings(body)
    checks = dict(length_passed=100 <= len(body) <= 250,
                  forbidden_passed=not forbidden, terms_passed=len(terms) <= 2,
                  questions_passed=not question,
                  no_hanja=not re.search('[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\U00020000-\U000323af]', body),
                  no_parentheses=not re.search(r'[()（）]', body),
                  no_numeric_score=not re.search(r'\d|%|[영일이삼사오육칠팔구십백]+\s*점', body),
                  daman_passed=body.count('다만') <= 1,
                  minute_time_passed=not re.search(r'\d+:\d+:\d+', body),
                  connector_passed='그 곁에서는' not in body,
                  endings_passed=endings['endings_passed'])
    return dict(passed=all(checks.values()), character_count=len(body),
                forbidden_matches=forbidden, term_count=len(terms), **checks,
                repeated_endings=endings['repeated_endings'], consecutive_endings=endings['consecutive_endings'],
                limitation='Lexical/template checks, not personality truth or semantic safety proof')


def assemble_topic(payload, topic, cards=None):
    cards = load_topic_cards() if cards is None else cards
    if topic not in cards['topics']:
        raise ValueError('Unsupported topic')
    selection = select_family(payload, cards)
    result = dict(selection, topic=topic, label=cards['topics'][topic]['label'], body='',
                  card_ids=[], source_hash=TOPIC_HASH, source_kind='authored_general',
                  claim_kind='tradition_interpretation', review_status='draft', production_eligible=False)
    if selection['status'] != 'ok':
        return result
    candidates = payload['calculation']['data']['candidates']
    options = cards['topics'][topic]['opening']
    opening = variant(options, candidates)
    card = cards['cards'][selection['family']][topic]
    fragments = dict(opening=opening, **card)
    body = ' '.join(fragments[name] for name in cards['assembly']['order'])
    checks = check_topic(body)
    result.update(body=body, validation=checks,
                  card_ids=[f'topics.{topic}.opening.{options.index(opening)}', f'cards.{selection["family"]}.{topic}'])
    if not checks['passed']:
        result.update(status='abstain', reasons=['topic_checker_failed'])
    return result
