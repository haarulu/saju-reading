"""External, deterministic draft renderer. No engine calls, network, or writes."""
import hashlib
import json
from pathlib import Path
import re

MATERIALS = Path(__file__).resolve().parent.parent / 'cards'
SOURCE_HASHES = {
    'reading-cards-draft-v0.3.json': '40a750c4f8bbce0f00214c6c72f69f01d5e036f4eeae73f3ac0b680c88a87f01',
    'VOICE-GUIDE.md': '4b02bf7369d0507bc9b8d92b7581415229ca5bab45d8891d6b68e7a34c89aa51',
    'CARD-CONTRACT.md': '97b2fc0ed607f96ea756e48fe86b9d9735be8c1e5492e3c2bdd6141d57bd803b',
}
STEMS = 'jia yi bing ding wu ji geng xin ren gui'.split()
STEM_ELEMENTS = dict(zip(STEMS, 'wood wood fire fire earth earth metal metal water water'.split()))
# Display vocabulary only: no pillars, scores, relationships, or times computed here.
BRANCH_ELEMENTS = 'water earth wood wood earth fire fire earth metal metal earth water'.split()
IMAGE_PRONOUNS = dict(zip(STEMS, ['그 나무', '그 꽃', '그 햇살', '그 불빛', '그 산',
                                  '그 들판', '그 쇠', '그 보석', '그 물결', '그 이슬']))
SEASONS = ['겨울', '겨울', '봄', '봄', '봄', '여름', '여름', '여름', '가을', '가을', '가을', '겨울']
HOURS = ['깊은 밤', '새벽', '아침', '한낮', '해 질 무렵', '저녁']
LEE_METHOD = '이재승(2019) 표2 기준 판정'
STRENGTH_KEYS = dict(zip(['신약', '중화신약', '중화신강', '신강'],
                         ['sin_yak', 'junghwa_sin_yak', 'junghwa_sin_gang', 'sin_gang']))
FORBIDDEN = ('건강 체질 질병 수명 임신 사고 이별 투자 법률 저주 반드시 절대 운명이다 결제 '
             '용신 조후 격국 합화 외격 길흉 대길 흉운 결혼 이혼 암 진단 치료 죽음').split() + [
                 '피할 수 없다', '큰돈을 잃', '직감이 잘 맞', '늘 혼자 버티', '당첨', '합격한다',
                 '일이 생길 수', '필요해지', '자리에 설', '할 일이 생기기 쉬워']
TERMS = ('일간 월지 시지 천간 지지 십신 비견 겁재 식신 상관 편재 정재 편관 정관 편인 정인 '
         '비겁 식상 재성 관살 인성 중화신약 중화신강 신약 신강 대운 세운 월운 일진 육합 삼합 천간합 강약 원국 간지 오행').split()


def load_cards():
    for name, expected in SOURCE_HASHES.items():
        if hashlib.sha256((MATERIALS / name).read_bytes()).hexdigest() != expected:
            raise ValueError('Material changed; review the draft before updating its pin: ' + name)
    return json.loads((MATERIALS / 'reading-cards-draft-v0.3.json').read_text(encoding='utf-8'))


def select_element_balance(candidates, cards, indices=None):
    """One common display card, never force, health, or useful-god inference."""
    order = ('wood', 'fire', 'earth', 'metal', 'water')  # Source card order; missing-first only.
    selected, refs = [], ['/calculation/status']
    for i, candidate in zip(range(len(candidates)) if indices is None else indices, candidates):
        counts = candidate.get('element_counts', {})
        if (candidate.get('element_method') != 'visible_4_stems_plus_4_branch_representative_elements_unweighted'
                or set(counts) != set(order) or any(type(counts[e]) is not int or counts[e] < 0 for e in order)
                or sum(counts.values()) != 8):
            return None, [], 'incomplete_or_unsupported_element_counts'
        dominant = [e for e in order if counts[e] >= 3]
        if len(dominant) > 1:
            biggest = max(counts[e] for e in dominant)
            leaders = [e for e in dominant if counts[e] == biggest]
            key = ('pair_' + '_'.join(leaders) if len(leaders) > 1 else 'dominant_' + leaders[0])
        else:
            key = 'dominant_' + dominant[0] if dominant else None
        missing = [e for e in order if counts[e] == 0]
        key = key or ('missing_' + missing[0] if missing else 'balanced')
        selected.append(key)
        refs += [f'/calculation/data/candidates/{i}/element_counts', f'/calculation/data/candidates/{i}/element_method']
    if not selected or len(set(selected)) != 1:
        return None, [], 'element_selection_differs_across_candidates'
    if selected[0] not in cards.get('element_balance', {}):
        return None, [], 'missing_element_card'
    return selected[0], refs, None


def application_documents():
    folder = Path(__file__).resolve().parent
    return {name: hashlib.sha256((folder / name).read_bytes()).hexdigest()
            for name in ('VOICE-GUIDE.md', 'CARD-CONTRACT.md')}


def pointer(document, path):
    value = document
    for key in path.strip('/').split('/'):
        value = value[int(key)] if isinstance(value, list) else value[key.replace('~1', '/').replace('~0', '~')]
    return value


def first_sentence(text):
    return text.split('. ', 1)[0].rstrip('.') + '.'


def with_gwa(word):
    """Attach 과/와 to the pinned Korean card vocabulary, not calculation data."""
    return word + ('과' if (ord(word[-1])-ord('가'))%28 else '와')


def active_ten(value):
    return (isinstance(value, dict) and value.get('rule_status') == 'active'
            and value.get('production_eligible') is True and value.get('ten_god_id'))


def variant(options, candidates):
    # Only indices common to all members are known; no representative hour/day.
    total = 0
    for position in ('year', 'month', 'day', 'hour'):
        for field in ('stem_index0', 'branch_index0'):
            values = [c.get('pillars', {}).get(position, {}).get(field) for c in candidates]
            if values and type(values[0]) is int and all(v == values[0] for v in values):
                total += values[0]
    return options[total % len(options)]


def relation_variant(card, candidates, card_id):
    """Select supplied wording only; never vary the observed relation itself."""
    options = card.get('variants')
    if not options:
        return card, [card_id]
    selected = variant(options, candidates)
    return {**card, **selected}, [card_id, f'{card_id}.variants.{options.index(selected)}']


def season_atmos(cards, branch):
    label = '子丑寅卯辰巳午未申酉戌亥'[branch]
    season = next(k for k, v in cards['portrait']['season_by_month_branch'].items() if label in v)
    return cards['portrait']['season_atmos'][season]


def finish_reading(result):
    """Apply only the three authorized removals; never truncate candidates/pad."""
    sections = result['sections']
    notice = result.get('uncertainty_notice')
    edits = []

    def refresh():
        for s in sections:
            s['text'] = ' '.join(f['text'] for f in s['fragments'])
            s['card_ids'] = list(dict.fromkeys(cid for f in s['fragments'] for cid in f['card_ids']))
            s['evidence_refs'] = sorted({ref for f in s['fragments'] for ref in f['evidence_refs']})
        result['body'] = '\n\n'.join([s['text'] for s in sections] + ([notice['text']] if notice else []))
        result['used_card_ids'] = list(dict.fromkeys([cid for s in sections for cid in s['card_ids']]
                                                    + (notice['card_ids'] if notice else [])))

    refresh()
    for rule, template in (('element_balance.shadow', 'element_balance_shadow_v04'),
                           ('combination_sentence', 'observed_day_combination_v02'),
                           ('strength.second_sentence', 'strength_text_v04')):
        if len(result['body']) <= 800:
            break
        for s in sections:
            kept = []
            for f in s['fragments']:
                if f['template_id'] != template:
                    kept.append(f)
                    continue
                if rule == 'strength.second_sentence':
                    sentences = re.split(r'(?<=\.)\s+', f['text'])
                    if len(sentences) < 2:
                        kept.append(f)
                        continue
                    f['text'] = ' '.join(sentences[:1] + sentences[2:])
                    kept.append(f)
                edits.append({'rule': rule, 'section': s['id'], 'card_ids': f['card_ids']})
            s['fragments'] = kept
        refresh()
    result['length_edits'] = edits
    minimum = 300 if result.get('birth_time_unknown') else 400
    result['length_status'] = 'ok' if minimum <= len(result['body']) <= 800 else 'outside_budget'
    return result


def assemble(payload, cards=None, *, _split_days=True):
    """Accept calculate_mvp output only. Optional cards argument is for fixture tests."""
    if not isinstance(payload, dict):
        raise TypeError('Expected a calculate_mvp object')
    cards = load_cards() if cards is None else cards
    sections, omissions = [], []
    calc = payload.get('calculation', {})
    candidates = (calc.get('data') or {}).get('candidates', [])
    usable = calc.get('status') == 'ok' and bool(candidates)
    if _split_days and usable and len({c['pillars']['day']['index0'] for c in candidates}) > 1:
        # Keep original parent status and original candidate pointers; never select one day.
        from unknown_reading import assemble_day_candidates
        return assemble_day_candidates(payload, cards)

    def omit(section, reason):
        omissions.append({'section': section, 'reason': reason})

    def common(path):
        if not usable:
            return None, []
        refs = [f'/calculation/data/candidates/{i}/{path}' for i in range(len(candidates))]
        try:
            values = [pointer(payload, p) for p in refs]
        except (KeyError, IndexError, TypeError, ValueError):
            return None, []
        if any(value != values[0] for value in values[1:]):
            return None, []
        return values[0], ['/calculation/status'] + refs

    def fragment(text, ids, refs, template, kind='tradition_interpretation', method=None):
        return {'text': text, 'card_ids': ids, 'evidence_refs': sorted(set(refs)),
                'template_id': template, 'claim_kind': kind, 'source_kind': 'authored_general',
                'method': method, 'review_status': 'draft'}

    def add(name, fragments):
        if fragments:
            sections.append({'id': name, 'text': ' '.join(f['text'] for f in fragments),
                             'card_ids': list(dict.fromkeys(x for f in fragments for x in f['card_ids'])),
                             'evidence_refs': sorted({x for f in fragments for x in f['evidence_refs']}),
                             'fragments': fragments})

    day, day_refs = common('pillars/day/stem_index0')
    day_key = STEMS[day] if type(day) is int and 0 <= day < 10 else None
    day_card = cards.get('day_master', {}).get(day_key)
    season, season_refs = common('pillars/month/branch_index0')
    hour, hour_refs = common('pillars/hour/branch_index0')
    unknown_time = any('출생 시각 미상' in v for v in payload.get('strength', {}).get('caveats', []))
    portrait = bool(day_card and type(season) is int and 0 <= season < 12
                    and ((type(hour) is int and 0 <= hour < 12) or unknown_time))
    if portrait:
        template = 'template' if type(hour) is int and 0 <= hour < 12 else 'template_time_unknown'
        add('portrait', [fragment(
            cards['portrait'][template].format(season_atmos=season_atmos(cards, season),
                time_of_day=cards['portrait']['time_of_day']['子丑寅卯辰巳午未申酉戌亥'[hour]] if type(hour) is int else '',
                portrait_copula=day_card['portrait_copula'], portrait_light=day_card['portrait_light']),
            ['portrait.' + template, 'day_master.' + day_key], day_refs + season_refs + hour_refs,
            'portrait_v04', 'authored_image')])
    else:
        omit('portrait', 'missing_card_or_noncommon_day_season_hour')

    combination_refs = []
    if usable:
        observed = []
        for i, candidate in enumerate(candidates):
            edges = {}
            for j, edge in enumerate(candidate.get('relations', [])):
                nodes = (edge.get('from_node_id'), edge.get('to_node_id'))
                if (edge.get('edge_type') == 'visible_stem_combination_candidate'
                        and edge.get('support_status') == 'active' and edge.get('production_eligible') is True
                        and edge.get('attributes', {}).get('day_master_involved') is True
                        and 'node:day:stem' in nodes):
                    edges[nodes] = f'/calculation/data/candidates/{i}/relations/{j}'
            observed.append(edges)
        common_combinations = set.intersection(*(set(x) for x in observed))
        if common_combinations:
            selected = sorted(common_combinations)[0]
            combination_refs = ['/calculation/status'] + [x[selected] for x in observed]
    combination = cards.get('relations', {}).get('stem_combination_day_master') if combination_refs else None
    if combination:
        combination, combination_ids = relation_variant(combination, candidates, 'relations.stem_combination_day_master')
    temperament = []
    shown_elements = []
    for position in ('year', 'month'):
        ten, refs = common(f'facts/{position}/ten_god')
        key = ten.get('ten_god_id') if active_ten(ten) else None
        card = cards.get('ten_god', {}).get(key)
        element = STEM_ELEMENTS.get(ten.get('target_stem_id')) if ten else None
        word = cards.get('element_words', {}).get(element, {}).get('word')
        if day_card and card and word and ten.get('day_stem_id') == day_key:
            same_element = element == STEM_ELEMENTS[day_key]
            if not shown_elements:
                intro = (cards['ten_god']['same_element_intro'].replace('{일간 name}과', with_gwa(day_card['name']))
                         if same_element else f"이 사주에는 {word} 기운이 {day_card['name']} 곁에 있어요.")
                text = f"{intro} {card['light']} {card['shadow']}"
                template = 'ten_first_v04'
            else:
                if unknown_time:
                    omit('temperament.' + position, 'unknown_time_also_omitted_by_v031_layout')
                    continue
                text = ('같은 결의 기운도 곁에 있어요.' if same_element
                        else f'같은 {word} 기운이 이런 모습으로도 나타나요.' if element in shown_elements
                        else f'{word} 기운도 곁에 있어요.') + ' ' + card['also']
                template = 'ten_second_v04'
            shown_elements.append(element)
            ids = ['ten_god.' + key, 'element_words.' + element, 'day_master.' + day_key]
            if same_element:
                ids.append('ten_god.same_element_intro' if template == 'ten_first_v04' else 'ten_god.same_element_note')
            temperament.append(fragment(text, ids, day_refs + refs, template))
        else:
            omit('temperament.' + position, 'missing_card_or_noncommon_active_visible_ten_god')
    if combination:
        temperament.append(fragment(combination.get('lead', '') + first_sentence(combination['light']), combination_ids,
                                    combination_refs, 'observed_day_combination_v02'))
    strength = payload.get('strength', {})
    strength_key = STRENGTH_KEYS.get((strength.get('data') or {}).get('verdict'))
    strength_card = cards.get('strength_lee2019', {}).get(strength_key)
    strength_available = bool(usable and strength.get('status') == 'ok' and strength.get('method') == LEE_METHOD and strength_card)
    if strength_available:
        strength_refs = ['/calculation/status', '/strength/status', '/strength/method', '/strength/data/verdict']
        temperament.append(fragment(strength_card['text'], ['strength_lee2019.' + strength_key],
                                    strength_refs, 'strength_text_v04', method=LEE_METHOD))
    else:
        omit('temperament.strength', 'missing_card_or_abstained_or_different_method')
    balance_key, balance_refs, balance_reason = select_element_balance(candidates if usable else [], cards)
    if balance_key:
        balance_card = cards['element_balance'][balance_key]
        connector = cards['element_balance']['connector']
        if combination and combination.get('lead') == connector:
            connector = cards['element_balance']['connector_alt']
        temperament.append(fragment(connector + balance_card['light'],
                                    ['element_balance.' + balance_key], balance_refs,
                                    'element_balance_light_v04', method='unweighted_visible_eight_character_counts'))
        if balance_card.get('shadow'):
            temperament.append(fragment(balance_card['shadow'], ['element_balance.' + balance_key], balance_refs,
                                        'element_balance_shadow_v04'))
    else:
        omit('temperament.element_balance', balance_reason)
    add('temperament', temperament)

    # Match the same observed endpoints in EVERY candidate; never invent a clash.
    maps = []
    if usable:
        for i, candidate in enumerate(candidates):
            edges = {}
            for j, edge in enumerate(candidate.get('relations', [])):
                if (edge.get('support_status') == 'active' and edge.get('production_eligible') is True
                        and edge.get('edge_type') in ('branch_clash', 'branch_punishment')):
                    signature = (edge['edge_type'], edge['from_node_id'], edge['to_node_id'])
                    edges[signature] = f'/calculation/data/candidates/{i}/relations/{j}'
            maps.append(edges)
    shared = set.intersection(*(set(m) for m in maps)) if maps else set()
    tension_done = False
    for signature in sorted(shared, key=lambda v: (v[0] != 'branch_clash', v)):
        key, from_node, to_node = signature
        card = cards.get('relations', {}).get(key)
        if not card:
            continue
        card, relation_ids = relation_variant(card, candidates, 'relations.' + key)
        refs = ['/calculation/status'] + [m[signature] for m in maps]
        image = card['image']
        ids = ['relations.' + key]
        if key == 'branch_clash':
            a, ar = common('pillars/' + from_node.split(':')[1] + '/branch_index0')
            b, br = common('pillars/' + to_node.split(':')[1] + '/branch_index0')
            if not all(type(v) is int and 0 <= v < 12 for v in (a, b)):
                continue
            ae, be = BRANCH_ELEMENTS[a], BRANCH_ELEMENTS[b]
            if not all(cards.get('element_words', {}).get(e) for e in (ae, be)):
                continue
            image = image.format(A_and=cards['element_words'][ae]['and'], B_subj=cards['element_words'][be]['subj'])
            ids += ['element_words.' + ae, 'element_words.' + be]
            refs += ar + br
        tension = [fragment(variant(cards['relations']['tension_intro'], candidates).format(image=image), ids,
                            refs, 'observed_tension_image_v04', 'authored_image'),
                   fragment(card['shadow'], relation_ids, refs, 'tension_shadow_v0')]
        question = card.get('question_option')
        if question and '?' not in ' '.join(s['text'] for s in sections):
            tension.append(fragment(question, ['relations.' + key], refs, 'optional_question_v0', 'open_question'))
        if card.get('turn'):
            tension.append(fragment(card['turn'], relation_ids, refs, 'tension_turn_v04'))
        add('tension', tension)
        tension_done = True
        break
    if not tension_done:
        omit('tension', 'no_common_active_clash_or_punishment_card')

    luck = payload.get('current_luck', {})
    results = (luck.get('data') or {}).get('candidate_results', [])
    choices = []
    choice_days = {}
    candidate_days = {c.get('candidate_id'): STEMS[c['pillars']['day']['stem_index0']] for c in candidates} if usable else {}
    valid = usable and luck.get('status') == 'ok' and bool(results)
    if valid:
        valid = sorted(r.get('candidate_id', '') for r in results) == sorted(c.get('candidate_id', '') for c in candidates)
    for i, result in enumerate(results if valid else []):
        intervals = result.get('intervals', [])
        if result.get('status') != 'ok' or not intervals:
            valid = False
        for j, interval in enumerate(intervals):
            options = interval.get('choices', [])
            if interval.get('status') != 'ok' or len(options) != 1 or options[0].get('state') != 'active':
                valid = False
                continue
            base = f'/current_luck/data/candidate_results/{i}/intervals/{j}'
            choices.append((options[0], base))
            choice_days[base] = candidate_days.get(result.get('candidate_id'))
    identities = {(c.get('ordinal1'), c.get('pillar', {}).get('index0')) for c, _ in choices}
    closing_theme = 'default'
    closing_refs = []
    if valid and choices and len(identities) == 1:
        flow = []
        for side in ('stem', 'branch'):
            values = [c.get('relations', {}).get(side, {}) for c, _ in choices]
            value = values[0]
            group = value.get('five_group', {}).get('code')
            theme = cards['flow']['themes'].get(group)
            # The card exposes five-group themes only. Ten-god polarity may
            # differ across day candidates without changing that shared theme.
            if any((v != value if day_key else v.get('five_group') != value.get('five_group')) for v in values[1:]):
                omit('current_flow.' + side, 'candidate_relations_disagree')
                continue
            if any(c.get('relations', {}).get('day_stem_id') != choice_days[base] for c, base in choices):
                omit('current_flow.' + side, 'day_stem_mismatch')
                continue
            refs = ['/current_luck/status'] + [f'/calculation/data/candidates/{i}/pillars/day/stem_index0' for i in range(len(candidates))]
            for _, base in choices:
                refs += [base + '/status', base + '/choices/0/state', base + '/choices/0/ordinal1',
                         base + '/choices/0/pillar', base + '/choices/0/relations/' + side,
                         base + '/choices/0/relations/day_stem_id']
            if not theme:
                omit('current_flow.' + side, 'missing_relation_card')
                continue
            flow.append((side, group, theme, refs))
        # The source template requires A=stem. Never substitute B when A is missing.
        if flow and flow[0][0] == 'stem':
            _, closing_theme, a, closing_refs = flow[0]
            b = flow[1][2] if len(flow) == 2 else a
            template = 'template_two' if len(flow) == 2 and flow[1][1] != closing_theme else 'template_one'
            text = cards['flow'][template].format(A_and=a['and'], A_subj=a['subj'],
                                                  B_subj=b['subj'], A_season=a['season'])
            add('flow', [fragment(text, list(dict.fromkeys('flow.themes.' + v[1] for v in flow)),
                                  [ref for v in flow for ref in v[3]], 'flow_' + template + '_v04',
                                  'tradition_interpretation', luck.get('method'))])
    else:
        omit('current_flow', 'unavailable_abstained_transition_or_noncommon_cycle')

    if portrait:
        practice = cards['closing']['practice'][closing_theme]
        practice_id = 'closing.practice.' + closing_theme
        if closing_theme == 'default' and strength_available:
            strength_practice = cards['closing'].get('practice_by_strength', {}).get(strength_key)
            if strength_practice:
                practice = strength_practice
                practice_id = 'closing.practice_by_strength.' + strength_key
                closing_refs = strength_refs
        add('closing', [fragment(variant(practice, candidates),
                                [practice_id], closing_refs,
                                'small_practice_v04', 'editorial_suggestion'),
                        fragment(variant(day_card['closing_echo'], candidates), ['day_master.' + day_key],
                                 day_refs, 'return_to_first_image_v04', 'authored_image')])
    else:
        omit('closing', 'no_confirmed_opening_image')
    unknown_refs = [f'/strength/caveats/{i}' for i, v in enumerate(strength.get('caveats', []))
                    if '출생 시각 미상' in v]
    if usable and unknown_refs and cards.get('uncertainty', {}).get('birth_time_unknown'):
        # Not a new interpretive section: one shared uncertainty notice after retained sections.
        notice = fragment(cards['uncertainty']['birth_time_unknown'], ['uncertainty.birth_time_unknown'],
                          unknown_refs, 'unknown_time_notice_v0', 'computed_observation')
    else:
        notice = None
    order = cards['assembly']['section_order']
    sections.sort(key=lambda s: order.index(s['id']))
    paragraphs = [s['text'] for s in sections] + ([notice['text']] if notice else [])
    ids = [x for s in sections for x in s['card_ids']] + (notice['card_ids'] if notice else [])
    return finish_reading({'schema': 'saju-reading-prototype-v0.6', 'mode': 'common', 'birth_time_unknown': unknown_time,
            'review_status': 'draft', 'production_eligible': False,
            'body': '\n\n'.join(paragraphs), 'sections': sections, 'uncertainty_notice': notice,
            'used_card_ids': list(dict.fromkeys(ids)), 'omissions': omissions,
            'disclaimer': cards['required_disclaimer'], 'source_hashes': SOURCE_HASHES.copy(),
            'application_documents': application_documents(),
            'caveats': ['창작 카드의 자기 성찰용 시제품이며 배포 승인이나 예측 검증이 아닙니다.',
                        '대운 관계는 테마일 뿐 사건·길흉·상대 세력 판단이 아닙니다.']})


def check_endings(body):
    """Card v0.3.1: exact final eojeol, not suffix substring counts."""
    common = {'있어요', '있죠', '커요', '이에요', '해요', '줘요', '돼요', '나요'}
    endings = re.findall(r'(\S+?)[.!?](?=\s|$)', body)
    repeated = {e: endings.count(e) for e in sorted(set(endings))
                if endings.count(e) >= (8 if e in common else 3)}
    consecutive = [{'sentence_start1': i + 1, 'word': endings[i]}
                   for i in range(len(endings) - 2) if endings[i] == endings[i + 1] == endings[i + 2]]
    return {'endings_passed': not repeated and not consecutive, 'repeated_endings': repeated,
            'consecutive_endings': consecutive}


def validate(payload, reading, cards=None):
    """Lexical checks + exact closed-template replay, NOT semantic truth verification."""
    body = reading.get('body', '')
    cards = load_cards() if cards is None else cards
    expected = assemble(payload, cards)
    closed = reading == expected
    refs = [p for s in reading.get('sections', []) for p in s.get('evidence_refs', [])]
    if reading.get('uncertainty_notice'):
        refs += reading['uncertainty_notice']['evidence_refs']
    try:
        for path in refs:
            pointer(payload, path)
        pointers_ok = True
    except (KeyError, IndexError, TypeError, ValueError):
        pointers_ok = False
    forbidden = [word for word in FORBIDDEN if word in body]
    # Count occurrences, longest first; 중화신강 must not also count as 신강.
    terms = re.findall('|'.join(sorted(map(re.escape, TERMS), key=len, reverse=True)), body)
    question_count = body.count('?') + body.count('？')
    no_hanja = not re.search('[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\U00020000-\U000323af]', body)
    no_parentheses = not re.search(r'[()（）]', body)
    numeric_body = body
    if expected.get('mode') == 'day_candidates':
        # Only exact interval labels from the engine are exempt, never percentages/scores.
        for group in expected['day_candidates']:
            labels = group.get('interval_labels', []) + [label for v in group.get('element_variants', [])
                                                       for label in v['interval_labels']]
            for label in labels:
                numeric_body = numeric_body.replace(label, '')
    # The approved flow template contains a duration, not a numeric strength score.
    for s in expected['sections']:
        if s['id'] == 'flow':
            numeric_body = numeric_body.replace(s['text'], '')
    no_score = not re.search(r'\d|%|[영일이삼사오육칠팔구십백]+\s*점', numeric_body)
    counts = {s['id']: len(re.findall(r'[.!?](?=\s|$)', s['text'])) for s in reading.get('sections', [])}
    # v0.3 explicitly supplies full section templates, replacing old sentence budgets.
    structure_ok = ([s['id'] for s in reading.get('sections', [])] == [s['id'] for s in expected['sections']]
                    and all(s['fragments'] for s in reading.get('sections', [])))
    additions = {**check_endings(body),
                 'daman_passed': body.count('다만') <= 1, 'daman_count': body.count('다만'),
                 'minute_time_passed': not re.search(r'\d+:\d+:\d+', body),
                 'questions_passed': question_count <= 1, 'connector_passed': '그 곁에서는' not in body,
                 'disclaimer_passed': reading.get('disclaimer') == cards['required_disclaimer']}
    additions_ok = all(v for k, v in additions.items() if k.endswith('_passed'))
    safety = (not forbidden and question_count <= 1 and len(terms) <= 2 and no_hanja
              and no_parentheses and no_score and additions_ok)
    minimum = 300 if expected.get('birth_time_unknown') else 400
    length_ok = minimum <= len(body) <= 800
    return {'passed': safety and length_ok and closed and pointers_ok and structure_ok,
            'character_count': len(body), 'minimum_characters': minimum, 'length_passed': length_ok, 'question_count': question_count,
            'saju_terms': terms, 'term_count': len(terms), 'forbidden_matches': forbidden,
            'no_hanja': no_hanja, 'no_parentheses': no_parentheses, 'no_numeric_score': no_score,
            'safety_passed': safety, 'closed_assembly': closed, 'evidence_pointers_valid': pointers_ok,
            **additions,
            'section_sentence_counts': counts, 'structure_passed': structure_ok,
            'limitation': '고정 카드·틀과 선택 근거의 재조립 검사이며 의미적 안전성·개인 성격의 진실성 검증은 아닙니다.'}
