"""Pinned flow prose from engine observations; no calendar or ten-god calculation."""
import hashlib
import json
import re
from itertools import combinations
from reading import MATERIALS, STEMS, active_ten
from main_qi import MAIN_STEMS
from topics import check_topic, load_topic_cards

FLOW_HASH='75b05ef9a317117d85d0bf5ddad34a0c3665d79dd40b5a059c5dd46c19548ef9'
LABELS={'year':'올해','next_year':'내년','month':'이번 달'}
TOPICS={'love':'연애','money':'돈','work':'일'}
# Reading-only topology, not transformation: 통용 표, 원문 출처 확인 필요.
THREE_COMBINATIONS=({8,0,4},{11,3,7},{2,6,10},{5,9,1})
# Restrict engine punishment observations to the requested 삼형 쌍, excluding 자형/자묘형.
THREE_PUNISHMENTS=({'yin','si','shen'},{'chou','xu','wei'})


def load_flow_cards():
    raw=(MATERIALS/'flow-cards-draft-v0.1.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=FLOW_HASH: raise ValueError('Flow card hash mismatch')
    return json.loads(raw.decode('utf-8'))


def prose(body):
    lines=[]
    for line in body.splitlines():
        if line.startswith('### ') or (line.startswith('**') and line.endswith('**')): continue
        if line.startswith('- '): line=line[2:]
        if line.strip(): lines.append(line.strip())
    return ' '.join(lines)


def check_flow(body, mode, with_topics):
    text=prose(body)
    minimum,maximum=(50,250) if mode=='month' else (80,900 if with_topics else 450)
    checks=check_topic(text,minimum,maximum)
    # Headings are exempt only from sentence endings/length, never lexical safety.
    lexical=check_topic(body,0,10000)
    keys=('forbidden_passed','terms_passed','questions_passed','no_hanja','no_parentheses','no_numeric_score')
    checks['headings_passed']=all(lexical[k] for k in keys)
    checks['flow_words_passed']=not any(w in body for w in ('좋은 해','나쁜 해','대박','조심해야','위험','화두'))
    checks['passed']=checks['passed'] and checks['headings_passed'] and checks['flow_words_passed']
    return checks


def summary_choice(cards,key,year,previous=None):
    """Only the adjacent displayed year in this list can select an alternate."""
    previous=previous or {}
    prior_year=previous.get('year',(previous.get('period') or {}).get('solar_year'))
    alt=bool(type(year) is int and prior_year==year-1 and previous.get('status')=='ok'
             and previous.get('summary_key')==key and not previous.get('summary_alt',False))
    card=cards['year']['summary'][key]; suffix='_alt' if alt else ''
    return dict(headline=card['headline'+suffix],text=card['text'+suffix],summary_alt=alt)


def topic_choice(cards,topic,family,year,previous=None):
    """Alternate only a topic actually shown as original in the adjacent year."""
    previous=previous or {}
    prior_year=previous.get('year',(previous.get('period') or {}).get('solar_year'))
    card_id='year.topic.'+topic+'.'+family
    alt=bool(type(year) is int and prior_year==year-1 and previous.get('status')=='ok'
             and any(f.get('card_id')==card_id and f.get('text')
                     and f['text'] in previous.get('body','')
                     for f in previous.get('fragments',[])))
    return dict(card_id=card_id+('.alt' if alt else ''),
                text=cards['year']['topic_alt' if alt else 'topic'][topic][family])


def assemble_flow(payload, mode, period=None, topics=(), *, annual_monthly=None, include_all_relations=False,
                  previous_year=None):
    cards=load_flow_cards()
    if mode not in LABELS: raise ValueError('Unsupported flow mode')
    topics=list(dict.fromkeys(topics))
    accepted=[t for t in topics if t in TOPICS and mode!='month']
    r=dict(mode=mode,status='abstain',body='',draft_body='',source_hash=FLOW_HASH,
           label=LABELS[mode],period=period,topics=accepted,ignored_topics=[t for t in topics if t not in accepted],
           fragments=[],selected_relations=[],reasons=[],claim_kind='tradition_interpretation',
           source_kind='authored_general',review_status='draft',production_eligible=False,
           relation_table_source='통용 표, 원문 출처 확인 필요 (삼합 구성만)',
           ignored_topics_reason='month_has_no_topic_cards' if mode=='month' and topics else None)
    def stop(reason):
        r['reasons'].append(reason)
        return r
    parents=('calculation',) if annual_monthly is not None else ('calculation','flow','reference_observations')
    if any(payload.get(k,{}).get('status')!='ok' for k in parents):
        r['upstream_reasons']={k:payload.get(k,{}).get('reasons',[]) for k in ('calculation','flow','reference_observations')}
        return stop('upstream_unavailable_or_abstained')
    natal=payload['calculation']['data']['candidates']
    if annual_monthly is not None:
        from kasi_flow import AnnualMonthlyInput
        if (not isinstance(annual_monthly,AnnualMonthlyInput) or annual_monthly.mode!=mode
                or annual_monthly.period!=period or period.get('time_basis')!='kasi_published_term'):
            return stop('invalid_annual_monthly_contract')
        if len({c['pillars']['day']['stem_index0'] for c in natal})!=1:
            return stop('natal_day_stem_candidates_differ')
        refs,rows=annual_monthly.references,annual_monthly.rows
        r['annual_monthly']=dict(references=refs,rows=rows)
        row_root='/annual_monthly/rows'
        ref_root='/annual_monthly/references'
    else:
        refs=payload['reference_observations']['data']['candidates']
        rows=payload['flow']['data']['candidate_results']
        row_root='/flow/data/candidate_results'
        ref_root='/reference_observations/data/candidates'
    key,relation_key=('month','monthly') if mode=='month' else ('year','annual')
    if not rows or not natal or not refs: return stop('missing_candidates')
    nmap={c['candidate_id']:(i,c) for i,c in enumerate(natal)}
    if len(nmap)!=len(natal): return stop('duplicate_natal_candidates')
    expected={(f'r{i+1}',n) for i in range(len(refs)) for n in nmap}
    actual=[(row.get('reference_candidate_id'),row.get('natal_candidate_id')) for row in rows]
    if len(actual)!=len(expected) or set(actual)!=expected: return stop('candidate_coverage_mismatch')
    mapping=load_topic_cards()['selection']['family_of_ten_god']
    families=[]; signatures=[]; relation_sets=[]; evidence=[]
    for index,row in enumerate(rows):
        ni,c=nmap[row['natal_candidate_id']]
        ri=int(row['reference_candidate_id'][1:])-1
        ref=refs[ri]
        target=row['pillars'][key]
        if target!=ref['pillars'][key]: return stop('reference_pillar_mismatch')
        s,b=target.get('stem_index0'),target.get('branch_index0')
        d=c['pillars']['day'].get('stem_index0')
        if not (type(s) is int and 0<=s<10 and type(b) is int and 0<=b<12
                and type(d) is int and 0<=d<10 and s%2==b%2): return stop('invalid_pillar_indices')
        rel=row['relations'][relation_key]
        hidden=rel['branch']['hidden_stems']
        main=[h for h in hidden if h.get('stem_id')==MAIN_STEMS[b]]
        if len(main)!=1: return stop('missing_or_unapproved_ten_god')
        tens=[rel['stem']['ten_god'],main[0]['ten_god']]
        for ten,target_stem in zip(tens,(STEMS[s],MAIN_STEMS[b])):
            if not (active_ten(ten) and ten.get('day_stem_id')==STEMS[d]
                    and ten.get('target_stem_id')==target_stem and ten['ten_god_id'] in mapping):
                return stop('missing_or_unapproved_ten_god')
        if rel.get('day_stem_id')!=STEMS[d]: return stop('day_stem_mismatch')
        families.append(tuple(mapping[t['ten_god_id']] for t in tens))
        signatures.append((s,b))
        prefix=f'{row_root}/{index}'
        evidence.extend([prefix+'/pillars/'+key,prefix+'/relations/'+relation_key])
        observations=[(j,o) for j,o in enumerate(ref['observations'])
                      if o.get('natal_candidate_id')==row['natal_candidate_id'] and o.get('reference_pillar')==key]
        if sorted(o.get('natal_pillar','') for _,o in observations)!=['day','hour','month','year']:
            return stop('missing_or_duplicate_relation_observations')
        found={}
        for j,o in observations:
            pos=o['natal_pillar']; br=o['branch_relations']
            if br.get('rule_status')!='active' or br.get('production_eligible') is not True:
                return stop('unapproved_branch_relations')
            path=f'{ref_root}/{ri}/observations/{j}'
            kinds={v['relation'] for v in br['relations']}
            def hit(name): found[(name,pos)]=[path]
            if pos=='day':
                if o.get('stem_combination_candidate') is True: hit('stem_combines_day_master')
                if 'clash' in kinds: hit('clash_day_branch')
                pair={br['left_branch_id'],br['right_branch_id']}
                if 'punishment' in kinds and len(pair)==2 and any(pair<=g for g in THREE_PUNISHMENTS):
                    hit('punishment_day_branch')
                if o.get('branch_six_combination_candidate') is True: hit('combination_day_branch')
            elif 'clash' in kinds: hit('clash_other')
        for a,z in combinations(('year','month','day','hour'),2):
            pair={c['pillars'][a]['branch_index0'],c['pillars'][z]['branch_index0']}
            if len(pair)==2 and any(pair|{b}==g and b not in pair for g in THREE_COMBINATIONS):
                found[('three_combination_complete',a+'+'+z)]=[
                    prefix+'/pillars/'+key,
                    f'/calculation/data/candidates/{ni}/pillars/{a}',
                    f'/calculation/data/candidates/{ni}/pillars/{z}']
        relation_sets.append(found)
    if len(set(signatures))!=1 or len(set(families))!=1: return stop('period_or_family_candidates_differ')
    if annual_monthly is not None and any(set(x)!=set(relation_sets[0]) for x in relation_sets[1:]):
        return stop('relation_candidates_differ')
    stem,branch=families[0]
    r.update(stem_family=stem,branch_main_family=branch,summary_key=stem+'|'+branch,
             basis='engine_stem_and_branch_main_ten_gods',evidence_refs=evidence)
    shared=set.intersection(*(set(x) for x in relation_sets))
    if include_all_relations:
        r['all_relations']=[dict(kind=name,positions=sorted(k[1] for k in shared if k[0]==name),
            evidence_refs=sorted({p for x in relation_sets for k in shared if k[0]==name for p in x[k]}))
            for name in cards['assembly']['relation_priority'] if any(k[0]==name for k in shared)]
    for name in cards['assembly']['relation_priority']:
        matches=sorted(k for k in shared if k[0]==name)
        if matches:
            r['selected_relations'].append(dict(kind=name,positions=[k[1] for k in matches],
                evidence_refs=sorted({p for x in relation_sets for k in matches for p in x[k]})))
        if len(r['selected_relations'])==(1 if mode=='month' else 2): break
    def fragment(path,text=None):
        value=cards
        for k in path.split('.'): value=value[k]
        value=value if text is None else text
        r['fragments'].append(dict(card_id=path,text=value))
        return value
    practice=cards['year']['practice'][stem]
    relation_names=[x['kind'] for x in r['selected_relations']]
    if mode=='month':
        headline=fragment('month.headline.'+stem)
        opener=fragment('month.opener.'+stem,cards['month']['opener'][stem].format(month_label=LABELS[mode]))
        parts=[opener]+[fragment('month.relations.'+n) for n in relation_names]
        body=f'### {LABELS[mode]} · {headline}\n\n'+ ' '.join(parts)+'\n\n**이렇게 해 보세요**\n'+fragment('year.practice.'+stem)
    else:
        root='year.summary.'+stem+'|'+branch
        summary=summary_choice(cards,r['summary_key'],(period or {}).get('solar_year'),previous_year)
        r['summary_alt']=summary['summary_alt']
        suffix='_alt' if summary['summary_alt'] else ''
        headline=fragment(root+'.headline'+suffix)
        parts=[f'### {LABELS[mode]} · {headline}',fragment(root+'.text'+suffix)]
        if relation_names:
            parts.append('**눈여겨볼 점**\n'+'\n'.join('- '+fragment('year.relations.'+n) for n in relation_names))
        general='\n\n'.join(parts+['**이렇게 해 보세요**\n'+practice])
        for topic in accepted:
            choice=topic_choice(cards,topic,stem,(period or {}).get('solar_year'),previous_year)
            r['fragments'].append(choice)
            parts.append('**'+TOPICS[topic]+'**\n'+choice['text'])
        parts.append('**이렇게 해 보세요**\n'+fragment('year.practice.'+stem))
        body='\n\n'.join(parts)
        r['general_validation']=check_flow(general,mode,False)
    checks=check_flow(body,mode,bool(accepted))
    r.update(draft_body=body,validation=checks)
    if checks['passed'] and r.get('general_validation',{'passed':True})['passed']:
        r.update(status='ok',body=body)
    else: r['reasons']=['flow_checker_failed']
    return r
