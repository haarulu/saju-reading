"""Pinned authored life cards; no LLM, engine recalculation or persistence."""
import hashlib
import json
from reading import MATERIALS, LEE_METHOD, STRENGTH_KEYS, assemble, variant
from topics import check_topic, load_topic_cards, select_family
from main_qi import BASIS, count_candidate

LIFE_HASH='4df7d93ccab6a41b60204a64d5ef80f681f3bc8b046c350faea5ef0100248dc5'


def load_life_cards():
    raw=(MATERIALS/'life-topic-cards-draft-v0.1.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=LIFE_HASH: raise ValueError('Life card hash mismatch')
    return json.loads(raw.decode('utf-8'))


def card_value(cards, path):
    value=cards
    for key in path.split('.'): value=value[int(key)] if isinstance(value,list) else value[key]
    return value


def check_life(body, fragments, cards):
    first,separator,rest=body.partition('\n')
    has_headline=first.startswith('**한 줄로:** ')
    prose=rest.lstrip('\n') if has_headline and separator else body
    checks=check_topic(prose,100,650)
    headlines={cards['assembly']['headline_layout'].format(headline=text)
               for topic,key in (('love','headline_by_family'),('money','headline_by_pattern'),('work','headline_by_autonomy'))
               for text in cards[topic][key].values()}
    checks['headline_passed']=not has_headline or (bool(separator) and first in headlines)
    checks['forbidden_passed']=checks['forbidden_passed'] and check_topic(body,0,10000)['forbidden_passed']
    numeric=body
    # Only exact pinned flow fragments license their own duration, once each.
    for f in fragments:
        path=f['card_id']
        if path.startswith(('love.flow.','work.flow.')):
            try: original=card_value(cards,path)
            except KeyError: continue
            if f['text']==original and original in numeric:
                numeric=numeric.replace(original,original.replace('10년','십년'),1)
    checks['no_numeric_score']=check_topic(numeric,0,10000)['no_numeric_score']
    checks['passed']=all(v for k,v in checks.items() if k.endswith('_passed') or k in
                         ('no_hanja','no_parentheses','no_numeric_score'))
    return checks


def wealth_pattern(tens):
    a,b=tens['pian_cai']>0,tens['zheng_cai']>0
    return 'both' if a and b else 'pian_only' if a else 'zheng_only' if b else 'none'


def candidate_rows(payload, mapping):
    calc=payload.get('calculation') or {}
    candidates=(calc.get('data') or {}).get('candidates') or []
    if calc.get('status')!='ok': candidates=[]
    return candidates,[count_candidate(c,mapping) for c in candidates]


def assemble_life(payload, topic):
    cards=load_life_cards()
    if topic not in ('love','money','work'): raise ValueError('Unsupported life topic')
    candidates,rows=candidate_rows(payload,cards['counting']['family_of_ten_god'])
    r=dict(topic=topic,label=cards[topic]['label'],status='abstain',body='',draft_body='',
           basis=BASIS,source_hash=LIFE_HASH,claim_kind='tradition_interpretation',
           source_kind='authored_general',review_status='draft',production_eligible=False,
           count_details=rows,headline=None,fragments=[],omissions=[],reasons=[],
           caveats=['counts_are_not_strength_or_useful_god','main_table_full_primary_source_unverified'])
    if not candidates:
        r['reasons']=['calculation_unavailable_or_abstained']
        return r
    refs=['/calculation/status']+[f'/calculation/data/candidates/{i}/'+p
                                for i,row in enumerate(rows) if row for p in row['evidence_paths']]

    def omit(path,reason): r['omissions'].append(dict(fragment=path,reason=reason))

    def add(path, evidence, counted=False):
        value=card_value(cards,path)
        metadata={}
        if isinstance(value,list):
            index=variant(range(len(value)),candidates)
            value=value[index]
            metadata['variant_index']=index
        if path=='money.peer_link' and not any(
                f['card_id'].startswith(('money.pattern.','money.output_link.')) for f in r['fragments']):
            value=value.removeprefix('다만 ')
            metadata['text_rule']='money.peer_link_rule'
        r['fragments'].append(dict(card_id=path,text=value,evidence_refs=evidence,
                                   count_based=counted,basis=BASIS if counted else None,**metadata))

    def common(path,values,evidence,counted=False):
        if not values or any(v!=values[0] for v in values): omit(path,'candidate_results_differ')
        elif values[0] is None: omit(path,'condition_not_met_or_unavailable')
        else: add(values[0],evidence,counted)

    def counted(path,rule):
        # Unknown-time fragments use original seven-slot counts, never opener retry counts.
        if any(row is None or not row['complete'] for row in rows):
            omit(path,'incomplete_count_basis')
        else: common(path,[rule(row) for row in rows],refs,True)

    def active_edges(c):
        return [e for e in c.get('relations',[]) if e.get('support_status')=='active'
                and e.get('production_eligible') is True]

    strength=payload.get('strength') or {}
    strength_key=(STRENGTH_KEYS.get((strength.get('data') or {}).get('verdict'))
                  if strength.get('status')=='ok' and strength.get('method')==LEE_METHOD else None)
    strength_refs=['/calculation/status','/strength/status','/strength/method','/strength/data/verdict']
    if topic=='love':
        selection=select_family(payload,load_topic_cards())
        r['dominant_selection']=selection
        if selection['status']=='ok':
            add('love.opener_by_family.'+selection['family'],selection['evidence_refs'],True)
            r['fragments'][-1]['hour_excluded']=selection['hour_excluded']
        else: omit('love.opener_by_family','dominant_family_abstained')
        common('love.combination_day_master',[
            'love.combination_day_master' if any(e.get('edge_type')=='visible_stem_combination_candidate'
                and e.get('attributes',{}).get('day_master_involved') is True
                and 'node:day:stem' in (e.get('from_node_id'),e.get('to_node_id')) for e in active_edges(c))
            else None for c in candidates],['/calculation/status']+
            [f'/calculation/data/candidates/{i}/relations' for i in range(len(candidates))])
        common('love.day_branch',['love.day_branch.'+row['main_families']['day']
               if row and row['main_families'].get('day') else None for row in rows],refs,True)
        def tension(c):
            kinds={e.get('edge_type') for e in active_edges(c)}
            return ('love.tension.clash' if 'branch_clash' in kinds else
                    'love.tension.punishment' if 'branch_punishment' in kinds else None)
        common('love.tension',[tension(c) for c in candidates],['/calculation/status']+
               [f'/calculation/data/candidates/{i}/relations' for i in range(len(candidates))])
    elif topic=='money':
        counted('money.pattern',lambda row:'money.pattern.'+wealth_pattern(row['ten_gods']))
        output_form='after_pattern' if any(f['card_id'].startswith('money.pattern.')
                                          for f in r['fragments']) else 'first'
        counted('money.output_link',lambda row:'money.output_link.'+output_form if row['families']['output']>=1
                and row['families']['wealth']>=1 else None)
        counted('money.peer_link',lambda row:'money.peer_link' if row['families']['peer']>=1 else None)
        if strength_key: add('money.strength.'+strength_key,strength_refs)
        else: omit('money.strength','strength_abstained_or_other_method')
        counted('money.practice',lambda row:'money.practice.'+wealth_pattern(row['ten_gods']))
    else:
        counted('work.output_level',lambda row:'work.output_level.'+
                ('two_plus' if row['families']['output']>=2 else 'one' if row['families']['output']==1 else 'zero'))
        def autonomy(row):
            f=row['families']
            key=('structure' if f['power']>=2 and f['power']>f['peer'] else
                 'independent' if f['peer']>=2 else 'balanced')
            return 'work.autonomy.'+key
        counted('work.autonomy',autonomy)
        counted('work.partnership',lambda row:'work.partnership' if row['ten_gods']['jie_cai']>=1
                or (row['families']['peer']>=1 and row['families']['wealth']>=1) else None)
        counted('work.resource_link',lambda row:'work.resource_link' if row['families']['resource']>=1 else None)
        if strength_key: add('work.finish.'+cards['work']['finish']['map'][strength_key],strength_refs)
        else: omit('work.finish','strength_abstained_or_other_method')
    if topic in ('love','work'):
        # Reuse the existing selector's strict candidate/date-transition/day-stem gates.
        base=assemble(payload)
        flow=next((s for s in base['sections'] if s['id']=='flow'),None)
        ids=[c for c in flow['card_ids'] if c.startswith('flow.themes.')] if flow else []
        if ids: add(topic+'.flow.'+ids[0].split('.')[-1],flow['evidence_refs'])
        else: omit(topic+'.flow','unavailable_abstained_transition_or_noncommon_cycle')
    # New prose follows the already selected facts; it must not change old
    # fragment selection, deterministic variants or money's first-link rule.
    selector,headline_group={'love':('opener_by_family','headline_by_family'),
                             'money':('pattern','headline_by_pattern'),
                             'work':('autonomy','headline_by_autonomy')}[topic]
    selected=next((f for f in r['fragments'] if f['card_id'].startswith(topic+'.'+selector+'.')),None)
    if selected:
        path=topic+'.'+headline_group+'.'+selected['card_id'].split('.')[-1]
        r['headline']=dict(card_id=path,text=cards['assembly']['headline_layout'].format(headline=card_value(cards,path)),
                           evidence_refs=selected['evidence_refs'])
    else: omit(topic+'.'+headline_group,'selection_unavailable_or_noncommon')
    if topic in ('love','work'):
        prefix='love.day_branch.' if topic=='love' else 'work.autonomy.'
        source=next((f for f in r['fragments'] if f['card_id'].startswith(prefix)),None)
        if source:
            path=topic+'.status_pair.'+source['card_id'].split('.')[-1]
            # Unlike authored variants, both indexed strings must be included.
            for index in range(len(card_value(cards,path))): add(path+'.'+str(index),source['evidence_refs'],True)
        else: omit(topic+'.status_pair','selection_unavailable_or_noncommon')
    prose=' '.join(f['text'] for f in r['fragments'])
    body=(r['headline']['text']+'\n\n' if r['headline'] else '')+prose
    checks=check_life(body,r['fragments'],cards)
    r.update(draft_body=body,validation=checks)
    if checks['passed']: r.update(status='ok',body=body)
    else: r['reasons']=['insufficient_information' if len(prose)<100 else 'topic_checker_failed']
    return r
