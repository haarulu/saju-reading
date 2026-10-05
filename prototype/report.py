"""Pinned chapter report. Memory only; no engine edits, predictions or free prose."""
from datetime import datetime, timedelta
from fractions import Fraction
import hashlib
import json
import re

from reading import (MATERIALS, STEMS, LEE_METHOD, active_ten, load_cards,
                     assemble, pointer)
from topics import load_topic_cards, check_topic
from main_qi import FAMILY_ORDER, count_candidate, winner
from lack_topics import choose
from life_topics import assemble_life, load_life_cards
from flow_topics import assemble_flow, load_flow_cards, summary_choice
from kasi_flow import KasiPeriods, FlowUnavailable

REPORT_HASH='ee983554d8cc5a3b68a3b016ac7f9e086e9bb06d235cd1e626a0d2bd676620bb'
HOLD='이 부분은 지금 정보로는 판단하지 않아요.'
HOLDS={
    'candidate':'가능한 사주 후보의 근거가 달라 이 부분은 판단하지 않아요.',
    'checker':'문장 검사를 통과하지 못해 이 부분은 보여 드리지 않아요.',
    'source':'계산 근거를 확인할 수 없어 이 부분은 판단하지 않아요.',
    'card':'카드의 문구나 선택 규칙이 없어 이 부분은 판단하지 않아요.',
}
TIMELINE_ITEMS={'years':None,'strength_years':'strength_use','pressure_years':'pressure',
                'love_years':'love_focus','serious_years':'serious_relationship',
                'money_years':'money_focus','move_years':'change_focus'}
FLOW_FORBIDDEN=('좋은 해','나쁜 해','대박','조심해야','위험','화두','점수',
                '건강','질병','만나는 장소','만날 장소','자녀')


def load_report_cards():
    raw=(MATERIALS/'report-cards-draft-v0.1.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=REPORT_HASH: raise ValueError('Report card hash mismatch')
    return json.loads(raw.decode('utf-8'))


def common(values):
    return values[0] if values and all(v==values[0] for v in values) else None


def check_section(body, *, headings=(), durations=()):
    """New layouts have no card length budget; all existing lexical rules remain.

    Only an exact expected timeline title licenses its four-digit year. Durations
    license exact pinned card occurrences, never arbitrary '10년' substitutions.
    """
    numeric=body
    prose=body
    for heading in headings:
        if not re.fullmatch(r'\*\*[0-9]{4}년 · [^\d\n]+\*\*',heading): continue
        lines=numeric.splitlines()
        if heading in lines:
            lines[lines.index(heading)]=heading[6:]  # Remove **YYYY only.
            numeric='\n'.join(lines)
            prose='\n'.join(line for line in prose.splitlines() if line!=heading)
    cards=load_report_cards(); life=load_life_cards()
    allowed=set(cards['daeun_list']['theme'].values())|{cards['daeun_list']['current_mark']}
    allowed.update(v for topic in ('work','love') for v in life[topic]['flow'].values())
    for text in durations:
        if text in allowed: numeric=numeric.replace(text,text.replace('10년','십년'),1)
    checks=check_topic(prose,0,10000)
    checks['no_numeric_score']=check_topic(numeric,0,10000)['no_numeric_score']
    # Headings do not bypass lexical checks or count against sentence endings.
    lexical=check_topic(body,0,10000)
    checks['headings_passed']=all(lexical[k] for k in
        ('forbidden_passed','terms_passed','questions_passed','no_hanja','no_parentheses'))
    checks['report_words_passed']=not any(word in body for word in FLOW_FORBIDDEN)
    checks['passed']=all(v for k,v in checks.items() if k.endswith('_passed') or
                         k in ('no_numeric_score','no_hanja','no_parentheses'))
    return checks


def tag_triggers(stem,branch,relations,dominant):
    found={r['kind']:set(r['positions']) for r in relations}
    day_clash='clash_day_branch' in found
    month_clash='month' in found.get('clash_other',set())
    change=day_clash or month_clash
    return {
        'strength_use':{'stem_family_match':dominant is not None and stem==dominant},
        'love_focus':{'stem_combines_day_master':'stem_combines_day_master' in found,
                      'combination_day_branch':'combination_day_branch' in found,'clash_day_branch':day_clash},
        'serious_relationship':{'stem_family_power':stem=='power',
                                'combination_day_branch':'combination_day_branch' in found},
        'money_focus':{'stem_family_wealth':stem=='wealth','branch_family_wealth':branch=='wealth'},
        'change_focus':{'clash_day_branch':day_clash,'clash_month_branch':month_clash},
        'pressure':{'punishment_day_branch':'punishment_day_branch' in found,
                    'clash_other':bool(found.get('clash_other')) and not change},
    }


def choose_tags(triggers,cards):
    selected=[]
    for tag in cards['timeline']['tag_order']:
        for trigger in cards['timeline']['tags'][tag]['why']:
            if triggers[tag].get(trigger):
                selected.append(dict(id=tag,trigger=trigger))
                break
        if len(selected)==2: break
    return selected


def annual_body(year,summary,tags,cards):
    layout=cards['timeline']['years']
    text=layout['item_layout'].replace('{flow 연간 요약 제목}',summary['headline']).replace(
        '{flow 연간 요약 text}',summary['text']).format(year=year)
    if tags:
        labels=' · '.join(cards['timeline']['tags'][t['id']]['label'] for t in tags)
        text+='\n'+layout['tag_line'].format(labels=labels)
    return text


def first_shadow(base):
    for section in base['sections']:
        for fragment in section['fragments']:
            if fragment['template_id']=='ten_first_v04':
                return next((p.removeprefix('ten_god.') for p in fragment['card_ids']
                             if p.startswith('ten_god.')),None)
    return None


def topic_entry(year,summary,tag,ordinal,cards):
    card=cards['timeline']['tags'][tag['id']]; suffix='_alt' if ordinal%2==0 else ''
    shows,check=card['shows'+suffix],card['check'+suffix]
    heading=f"**{year}년 · {summary['headline']}**"
    body=cards['timeline']['item_layout'].replace('{flow 연간 요약 제목}',summary['headline']).format(
        year=year,why=tag['why'],shows=shows,check=check)
    return dict(year=year,heading=heading,body=body,summary_alt=summary['summary_alt'],
                why=tag['why'],shows=shows,check=check)


def timeline(payload,reference,dominant,cards,periods):
    result=dict(years=[],omitted=[],start_year=None,reasons=[],time_basis='kasi_published_term')
    try: first=periods.period(reference,'year')
    except FlowUnavailable as exc:
        reason=str(exc)
        result['reasons']=[reason if reason in ('reference_outside_supported_range','ipchun_boundary_day')
                           else 'period_source_unavailable']
        return result
    except Exception:
        result['reasons']=['period_source_unavailable']; return result
    result['start_year']=first['solar_year']
    flow_cards=load_flow_cards()
    for year in range(first['solar_year'],first['solar_year']+10):
        try:
            if year==first['solar_year']: period=first
            else:
                probe=(periods.terms[year,1].published.date()+timedelta(days=1)).isoformat()
                period=periods.period(probe,'year')
            source=periods.inputs(payload,'year',period)
            previous=result['years'][-1] if result['years'] else None
            flow=assemble_flow(payload,'year',period,annual_monthly=source,include_all_relations=True,
                               previous_year=previous)
            if flow['status']!='ok':
                result['omitted'].append(dict(year=year,reasons=flow['reasons'])); continue
            triggers=tag_triggers(flow['stem_family'],flow['branch_main_family'],flow['all_relations'],dominant)
            tags=choose_tags(triggers,cards)
            summary=summary_choice(flow_cards,flow['summary_key'],year,previous)
            headline=summary['headline']
            heading=f'**{year}년 · {headline}**'
            for tag in tags:
                card=cards['timeline']['tags'][tag['id']]
                why=card['why'][tag['trigger']].format(family_short=cards['family_short'].get(dominant,''))
                tag.update(label=card['label'],why=why,shows=card['shows'],check=card['check'])
                tag['body']=cards['timeline']['item_layout'].replace('{flow 연간 요약 제목}',headline).format(
                    year=year,why=why,shows=card['shows'],check=card['check'])
            body=annual_body(year,summary,tags,cards)
            if (not check_section(body,headings=[heading])['passed'] or
                    any(not check_section(t['body'],headings=[heading])['passed'] for t in tags)):
                result['omitted'].append(dict(year=year,reasons=['report_checker_failed'])); continue
            result['years'].append(dict(year=year,status='ok',summary_alt=summary['summary_alt'],
                headline=headline,heading=heading,summary_key=flow['summary_key'],
                period=period,tags=tags,triggers=triggers,relations=flow['all_relations'],
                stem_family=flow['stem_family'],branch_main_family=flow['branch_main_family'],
                evidence_refs=flow['evidence_refs'],
                body=body,reasons=[]))
        except FlowUnavailable as exc:
            result['omitted'].append(dict(year=year,reasons=[
                'reference_outside_supported_range' if str(exc)=='reference_outside_supported_range'
                else 'period_source_unavailable']))
        except Exception:
            result['omitted'].append(dict(year=year,reasons=['period_source_unavailable']))
    return result


def start_label(bounds,cards):
    try:
        lower=datetime.fromisoformat(bounds['display_lower']['local'])
        upper=datetime.fromisoformat(bounds['display_upper']['local'])
        if lower.utcoffset() is None or upper.utcoffset() is None or lower>upper: return '판단 보류'
    except (KeyError,TypeError,ValueError): return '판단 보류'
    formats=cards['daeun_list']['start_format']
    # Compare the engine's LOCAL calendar fields, not their UTC conversion.
    if lower.year!=upper.year:
        return formats['two_years'].format(year1=lower.year,year2=upper.year)
    if lower.month!=upper.month:
        return formats['two_months'].format(year=lower.year,month1=lower.month,month2=upper.month)
    return formats['same_month'].format(year=lower.year,month=lower.month)


def daeun_rows(payload,candidates,cards,foundation,mapping):
    luck=payload.get('luck_calculation') or {}
    if luck.get('status')!='ok': return [],['luck_calculation_abstained']
    data=luck.get('data') or {}; pillars=data.get('pillars') or []
    sources=data.get('candidate_results') or []
    if not pillars or not sources or any(s.get('pillars')!=pillars or s.get('start_age_range')!=data.get('start_age_range')
                                       for s in sources):
        return [],['luck_candidates_differ']
    current=payload.get('current_luck') or {}
    rows=(current.get('data') or {}).get('candidate_results') or []
    coverage=sorted(r.get('candidate_id','') for r in rows)==sorted(c['candidate_id'] for c in candidates)
    transitions=common([r.get('transition_bounds') for r in rows]) if coverage else None
    choices=[]; valid=current.get('status')=='ok' and coverage and bool(rows)
    for row in rows:
        valid=valid and row.get('status')=='ok' and bool(row.get('intervals'))
        for interval in row.get('intervals',[]):
            options=interval.get('choices') or []
            if interval.get('status')!='ok' or len(options)!=1 or options[0].get('state')!='active': valid=False
            else: choices.append(options[0].get('ordinal1'))
    ordinal=common(choices) if valid else None
    ages=[Fraction(**v) for v in data['start_age_range']]
    master=STEMS[candidates[0]['pillars']['day']['stem_index0']]
    output=[]
    for index,pillar in enumerate(pillars):
        ten=foundation.ten_god(master,STEMS[pillar['stem_index0']]).as_dict()
        if not active_ten(ten) or ten.get('day_stem_id')!=master or ten.get('target_stem_id')!=STEMS[pillar['stem_index0']]:
            return [],['unapproved_luck_ten_god']
        family=mapping[ten['ten_god_id']]
        start=[a+10*index for a in ages]; end=[a+10*(index+1) for a in ages]
        def exact(values): return [dict(numerator=v.numerator,denominator=v.denominator) for v in values]
        def age_label(values):
            # Display enclosure, rounded outwards to hundredths; exact fractions retained.
            lo=values[0]*100//1; hi=-(-values[1]*100//1)
            return f'{lo//100}.{lo%100:02}~{hi//100}.{hi%100:02}'
        def years(i):
            if not transitions or len(transitions)!=len(pillars)+1: return None
            t=transitions[i]
            return [int(t[k]['local'][:4]) for k in ('display_lower','display_upper')]
        current_flag=(index+1==ordinal) if ordinal is not None else None
        start_bounds=transitions[index] if transitions and len(transitions)==len(pillars)+1 else None
        output.append(dict(ordinal=index+1,pillar=pillar,stem_family=family,
            start_age=exact(start),end_age=exact(end),start_age_label=age_label(start),end_age_label=age_label(end),
            start_years=years(index),end_years=years(index+1),current=current_flag,
            start_bounds=start_bounds,start_time=start_label(start_bounds,cards),
            theme=cards['daeun_list']['theme'][family],
            current_mark=cards['daeun_list']['current_mark'] if current_flag else '',
            evidence_refs=['/luck_calculation/data/pillars/'+str(index),'/luck_calculation/data/start_age_range',
                           '/current_luck/status','/current_luck/data/candidate_results']))
    return output,([] if ordinal is not None else ['current_cycle_unavailable'])


def build_report(request,payload,*,periods=None):
    cards=load_report_cards()
    result=dict(key='report',label='리포트',tab_label='리포트',status='abstain',body=HOLD,
                chapters=[],reasons=[],metadata={},disclaimer=cards['required_disclaimer'],source_hash=REPORT_HASH,
                review_status='draft',production_eligible=False,claim_kind='tradition_interpretation')
    calc=payload.get('calculation') or {}; candidates=(calc.get('data') or {}).get('candidates') or []
    if calc.get('status')!='ok' or not candidates:
        result['reasons']=['natal_unavailable_or_abstained']; return result
    if len({c['pillars']['day']['stem_index0'] for c in candidates})!=1:
        result['reasons']=['natal_day_stem_candidates_differ']; return result
    mapping=load_topic_cards()['selection']['family_of_ten_god']
    rows=[count_candidate(c,mapping) for c in candidates]
    complete=all(row and row['complete'] for row in rows)
    dominant=common([winner(row) for row in rows]) if complete else None
    least=common([choose(row['families'],FAMILY_ORDER,1)[1][0] for row in rows]) if complete else None
    resource=common([row['families']['resource'] for row in rows]) if complete else None
    unknown=request.get('birth_time','known') is None or any('출생 시각 미상' in v for v in
        (payload.get('strength') or {}).get('caveats',[]))
    result['metadata'].update(counts=[row['families'] if row else None for row in rows],
                               dominant=dominant,least=least,resource_count=resource,hour_excluded=False)
    try: periods=periods or KasiPeriods()
    except Exception: periods=None
    track=(timeline(payload,request.get('reference_date'),dominant,cards,periods) if periods else
           dict(years=[],omitted=[],start_year=None,reasons=['period_source_unavailable'],time_basis='kasi_published_term'))
    result['metadata']['timeline']=track
    base=assemble(payload); reading_cards=load_cards()
    life={t:assemble_life(payload,t) for t in ('work','money')}
    # Explicit allowlist: excluded card IDs can never be dispatched.
    sections={}

    def hold(key,reason,kind='candidate'):
        body=cards['timeline']['years']['year_unavailable'] if key=='years' else HOLDS[kind]
        sections[key]=dict(id=key,status='abstain',body=body,reasons=[reason],rows=[],entries=[])

    def add(key,text,fragments=(),durations=(),rows=()):
        checks=check_section(text,durations=durations)
        if not checks['passed']:
            hold(key,'report_checker_failed','checker'); sections[key]['validation']=checks; return
        sections[key]=dict(id=key,status='ok',body=text,reasons=[],fragments=list(fragments),
                           durations=list(durations),rows=list(rows),entries=[],validation=checks)

    # Four pillars: omit the unknown hour, not an arbitrarily selected candidate.
    chart=[]; chart_parts=[]
    for pos in ('year','month','day','hour'):
        if unknown and pos=='hour': continue
        pillar=common([c['pillars'][pos] for c in candidates])
        if pos=='day': family=common([row['main_families'].get(pos) if row else None for row in rows])
        else:
            values=[]
            for c in candidates:
                ten=c.get('facts',{}).get(pos,{}).get('ten_god')
                values.append(mapping.get(ten['ten_god_id']) if active_ten(ten)
                              and ten.get('day_stem_id')==STEMS[c['pillars']['day']['stem_index0']]
                              and ten.get('target_stem_id')==STEMS[c['pillars'][pos]['stem_index0']] else None)
            family=common(values)
        text=cards['four_pillars'][pos]
        chart.append(dict(position=pos,pillar=pillar,family_short=cards['family_short'].get(family,'판단 보류')))
        chart_parts.append(text)
    add('chart','\n\n'.join(chart_parts),rows=chart)
    # A prose rejection does not invalidate the independently sourced chart cells.
    sections['chart']['rows']=chart
    sections['chart']['table_columns']=list(cards['four_pillars']['table_columns'])

    # Reuse only cards actually selected by the base renderer, preserving variants.
    lights=[]; ids=set()
    for section in base['sections']:
        for fragment in section['fragments']:
            if fragment['template_id'] in ('ten_first_v04','ten_second_v04'):
                path=next((v for v in fragment['card_ids'] if v.startswith('ten_god.') and v not in ids),None)
                if path:
                    card=pointer(reading_cards,'/'+path.replace('.','/')); ids.add(path)
                    lights.append(card['light'])
            elif fragment['template_id']=='element_balance_light_v04':
                path=fragment['card_ids'][0]
                lights.append(pointer(reading_cards,'/'+path.replace('.','/'))['light'])
    if lights: add('strength',' '.join(lights))
    else: hold('strength','base_light_unavailable')
    # Reuse the base selector independently for every candidate; do not let a
    # noncommon year disappear and silently select the common month instead.
    shadow_keys=[]
    for candidate in candidates:
        single=dict(payload,calculation=dict(calc,data=dict(calc['data'],candidates=[candidate])))
        shadow_keys.append(first_shadow(assemble(single,_split_days=False)))
    shadow=common(shadow_keys)
    if shadow!=first_shadow(base): shadow=None
    result['metadata']['pattern_ten_god']=shadow
    if shadow in cards['pattern']['cards']:
        add('pattern',cards['pattern']['layout'].format(**cards['pattern']['cards'][shadow]))
    else: hold('pattern','first_shadow_candidates_differ_or_missing')
    if dominant:
        caution=cards['lifelong_caution'][dominant]
        add('caution',caution)
        add('clash_person',cards['clash_person']['text'][dominant])
        text=cards['environment']['good'][dominant]+' '+cards['environment']['hard'][dominant]
        strength=payload.get('strength') or {}
        if strength.get('status')=='ok' and strength.get('method')==LEE_METHOD:
            verdict=(strength.get('data') or {}).get('verdict')
            side=('weak_side' if verdict in ('신약','중화신약') else 'strong_side'
                  if verdict in ('중화신강','신강') else None)
            if side: text+=' '+cards['environment']['strength_note'][side]
        add('environment',text)
    else:
        for key in ('caution','clash_person','environment'): hold(key,'dominant_candidates_differ_or_missing')
    for key in ('match','helper'):
        if least:
            c=cards['match_person']
            text=(c['love_lead']+' '+c['text'][least] if key=='match' else cards['helper']['text'][least])
            add(key,text+' '+c['why'].format(family_short=cards['family_short'][least]))
        else: hold(key,'least_candidates_differ_or_missing')
    add('charm',cards['charm'][STEMS[candidates[0]['pillars']['day']['stem_index0']]])
    if resource is not None: add('study',cards['study']['two_plus' if resource>=2 else 'one' if resource else 'zero'])
    else: hold('study','resource_counts_differ_or_missing')
    for key,topic in (('work_style','work'),('money_style','money')):
        source=life[topic]
        if source['status']!='ok': hold(key,'life_topic_abstained','source'); continue
        fragments=source['fragments']
        # The life headline is separate metadata; reuse its full prose only.
        if not fragments: hold(key,'life_pattern_unavailable'); continue
        add(key,' '.join(f['text'] for f in fragments),fragments=fragments,
            durations=[f['text'] for f in fragments if f['card_id'].startswith('work.flow.')])
    chosen=cards['choose_now']; parts=[chosen['lead']]
    this_year=next((e for e in track['years'] if e['year']==track['start_year']),None)
    if this_year: parts.append(chosen['body'].format(year_headline=this_year['headline']))
    add('choose_now',' '.join(parts+chosen['checks']))
    try: luck_rows,why=daeun_rows(payload,candidates,cards,periods.foundation,mapping)
    except Exception: luck_rows,why=[],['luck_source_unavailable']
    if luck_rows:
        # Check each table theme separately; repeated rows are not one paragraph.
        if all(check_section(row['theme'],durations=[row['theme']])['passed'] and
               check_section(row['current_mark'],durations=[row['current_mark']])['passed'] for row in luck_rows):
            add('daeun_all','',rows=luck_rows); sections['daeun_all']['reasons']=why
        else: hold('daeun_all','report_checker_failed','checker')
    else: hold('daeun_all',why[0],'source')
    sections['daeun_all']['table_columns']=list(cards['daeun_list']['table_columns'])
    for key,tag in TIMELINE_ITEMS.items():
        if track['reasons']:
            hold(key,track['reasons'][0],'source'); continue
        if not track['years'] and track['omitted']:
            hold(key,'all_years_abstained','source'); continue
        if key=='strength_years' and dominant is None:
            hold(key,'dominant_candidates_differ_or_missing'); continue
        entries=[]; previous=None; entry_failed=False
        for year in track['years']:
            if tag is None:
                entries.append(dict(year=year['year'],heading=year['heading'],body=year['body'],
                                    summary_alt=year['summary_alt']))
            else:
                for match in year['tags']:
                    if match['id']==tag:
                        summary=summary_choice(load_flow_cards(),year['summary_key'],year['year'],previous)
                        entry=topic_entry(year['year'],summary,match,len(entries)+1,cards)
                        if not check_section(entry['body'],headings=[entry['heading']])['passed']:
                            entry_failed=True; break
                        entries.append(entry)
                        previous=dict(year=year['year'],status='ok',summary_key=year['summary_key'],
                                      summary_alt=summary['summary_alt'])
            if entry_failed: break
        if entry_failed:
            hold(key,'report_checker_failed','checker'); continue
        intro=(cards['timeline']['tags'][tag]['intro_move' if key=='move_years' else 'intro']
               if tag else cards['timeline']['years']['intro'])
        text=intro+'\n\n'+('\n\n'.join(e['body'] for e in entries) if entries else cards['timeline']['list_empty'])
        if tag is None and track['omitted']: text+='\n\n'+cards['timeline']['years']['year_unavailable']
        sections[key]=dict(id=key,status='ok',body=text,entries=entries,rows=[],intro=intro,
                            reasons=[])
    notice_used=False
    for chapter in cards['chapters']:
        items=[]
        for definition in chapter['items']:
            key=definition['id']; section=sections[key]
            section['label']=definition['label']
            if key in TIMELINE_ITEMS and section['status']=='ok' and not notice_used:
                section['notice']=cards['timeline']['notice_once']; notice_used=True
            items.append(section)
        result['chapters'].append(dict(id=chapter['id'],title=chapter['title'],items=items))
    result.update(status='ok',body='')
    checks=check_report(result); result['validation']=checks
    if not checks['passed']:
        result.update(status='abstain',body=HOLD,chapters=[],reasons=['report_checker_failed'])
    return result


def check_report(report):
    cards=load_report_cards(); checks=[]
    flat=[i for c in report['chapters'] for i in c['items']]
    text=render_report(report)
    expected=[(c['id'],c['title'],[(i['id'],i['label']) for i in c['items']]) for c in cards['chapters']]
    actual=[(c['id'],c['title'],[(i['id'],i['label']) for i in c['items']]) for c in report['chapters']]
    flow_cards=load_flow_cards()
    years={e['year']:e for e in report['metadata'].get('timeline',{}).get('years',[])}
    for section in flat:
        if section['id'] in TIMELINE_ITEMS and section['status']=='ok':
            checks.append(check_section(section['intro'])['passed'])
            checks.append(len({e['year'] for e in section['entries']})==len(section['entries']))
            previous=None
            for ordinal,entry in enumerate(section['entries'],1):
                source=years.get(entry['year'])
                summary=summary_choice(flow_cards,source['summary_key'],entry['year'],previous) if source else None
                expected_heading=f"**{entry['year']}년 · {summary['headline']}**" if summary else None
                checks.append(entry['heading']==expected_heading)
                checks.append(check_section(entry['body'],headings=[entry['heading']])['passed'])
                checks.append(bool(summary) and entry.get('summary_alt')==summary['summary_alt'])
                if section['id']=='years' and source:
                    checks.append(entry['body']==annual_body(entry['year'],summary,source['tags'],cards))
                elif source:
                    tag=TIMELINE_ITEMS[section['id']]
                    match=next((t for t in source['tags'] if t['id']==tag),None)
                    checks.append(bool(match) and entry==topic_entry(entry['year'],summary,match,ordinal,cards))
                if source:
                    previous=dict(year=entry['year'],status='ok',summary_key=source['summary_key'],
                                  summary_alt=summary['summary_alt'])
            rebuilt=section['intro']+'\n\n'+('\n\n'.join(e['body'] for e in section['entries'])
                                            if section['entries'] else cards['timeline']['list_empty'])
            if section['id']=='years':
                checks.append([e['year'] for e in section['entries']]==list(years))
                if report['metadata']['timeline']['omitted']:
                    rebuilt+='\n\n'+cards['timeline']['years']['year_unavailable']
            checks.append(section['body']==rebuilt)
        elif section['id']=='daeun_all' and section['status']=='ok':
            for row in section['rows']:
                checks.append(row['start_time']==start_label(row.get('start_bounds'),cards))
                checks.append(check_section(row['theme'],durations=[row['theme']])['passed'])
                checks.append(check_section(row['current_mark'],durations=[row['current_mark']])['passed'])
        else: checks.append(check_section(section['body'],durations=section.get('durations',()))['passed'])
        if section['id'] in ('chart','daeun_all'):
            key='four_pillars' if section['id']=='chart' else 'daeun_list'
            checks.append(section.get('table_columns')==cards[key]['table_columns'])
        for row in section.get('rows',[]):
            if section['id']=='chart':
                checks.append(row.get('family_short') in [*cards['family_short'].values(),'판단 보류'])
            pillar=row.get('pillar')
            if pillar:
                checks.append(bool(re.fullmatch('[가-힣]{2}',pillar.get('ko',''))) and
                              check_section(pillar['ko'])['passed'])
    notice=cards['timeline']['notice_once']
    expected_notice=1 if any(i['id'] in TIMELINE_ITEMS and i['status']=='ok' for i in flat) else 0
    fields=dict(sections_passed=all(checks),structure_passed=actual==expected,
                notice_passed=text.count(notice)==expected_notice,
                disclaimer_passed=report['disclaimer']==cards['required_disclaimer'] and
                    text.count(cards['required_disclaimer'])==1 and text.endswith(cards['required_disclaimer']),
                excluded_passed=not any(v in text for v in FLOW_FORBIDDEN),
                ids_passed=not any(i['id'] in cards['excluded'] for i in flat))
    return dict(passed=all(fields.values()),**fields)


def render_report(report):
    if report['status']!='ok': return report['body']+'\n\n'+report['disclaimer']
    parts=[]
    for chapter in report['chapters']:
        parts.append('## '+chapter['title'])
        for section in chapter['items']:
            parts.append('### '+section['label'])
            if section.get('notice'): parts.append(section['notice'])
            if section['body']: parts.append(section['body'])
            if section['id']=='chart' and section['rows']:
                names={'year':'년','month':'월','day':'일','hour':'시'}
                parts.append('| '+' | '.join(section['table_columns'])+' |\n|---|---|---|\n'+'\n'.join(
                    '| '+names[r['position']]+' | '+(r['pillar']['ko'] if r['pillar'] else '판단 보류')+' | '+r['family_short']+' |'
                    for r in section['rows']))
            if section['id']=='daeun_all' and section['rows']:
                lines=['| '+' | '.join(section['table_columns'])+' |','|---|---|---|---|---|']
                for r in section['rows']:
                    lines.append('| '+' | '.join((str(r['ordinal']),r['pillar']['ko'],r['start_time'],r['theme'],
                        r['current_mark'] if r['current'] is not None else '판단 보류'))+' |')
                parts.append('\n'.join(lines))
    return '\n\n'.join(parts+[report['disclaimer']])


def project_report(report):
    """HTTP allowlist: display fields only, never raw payload, traces or reasons."""
    from category_menu import display_fragments
    result={key:report[key] for key in ('key','label','tab_label','status','body','disclaimer')}
    result['chapters']=[]
    for chapter in report['chapters']:
        c=dict(id=chapter['id'],title=chapter['title'],items=[])
        for section in chapter['items']:
            s={key:section[key] for key in ('id','label','status','body')}
            s['display_fragments']=display_fragments(section)
            s['notice']=section.get('notice',''); s['rows']=[]
            if 'table_columns' in section: s['table_columns']=list(section['table_columns'])
            if section['id']=='daeun_all':
                for row in section['rows']:
                    s['rows'].append(dict(ordinal=row['ordinal'],pillar=row['pillar']['ko'],
                        start_time=row['start_time'],
                        theme=row['theme'],current_mark=row['current_mark'] if row['current'] is not None else '판단 보류'))
            elif section['id']=='chart':
                s['rows']=[dict(position=r['position'],pillar=r['pillar']['ko'] if r['pillar'] else '판단 보류',
                                family_short=r['family_short'])
                           for r in section['rows']]
            c['items'].append(s)
        result['chapters'].append(c)
    return result
