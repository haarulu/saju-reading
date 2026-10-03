"""Unweighted visible absences; approved main-qi counts, never useful-god selection."""
import hashlib
import json
from reading import MATERIALS, STEMS, STEM_ELEMENTS, BRANCH_ELEMENTS, with_gwa
from topics import check_topic, load_topic_cards
from main_qi import BASIS, FAMILY_ORDER, count_candidate
from life_topics import candidate_rows

LACK_HASH='6cd7121e2882d98953f7b3b980736ec47e6a6c0fe99073ab4c086ced93aeca26'
ELEMENTS=('wood','fire','earth','metal','water')
ELEMENT_METHOD='visible_4_stems_plus_4_branch_representative_elements_unweighted'


def load_lack_cards():
    raw=(MATERIALS/'lack-cards-draft-v0.1.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=LACK_HASH: raise ValueError('Lack card hash mismatch')
    return json.loads(raw.decode('utf-8'))


def choose(counts,order,limit):
    missing=tuple(k for k in order if counts[k]==0)
    return ('missing',missing[:limit]) if missing else ('none_missing',(min(order,key=lambda k:counts[k]),))


def render_symbol(template,symbols,key):
    word=symbols['word']
    # Approved typo correction at assembly time; keep the pinned card unchanged.
    template=template.replace('{season}과',with_gwa(symbols['season']))
    text=template.format(element_word=word,**{k:v for k,v in symbols.items() if k!='word'})
    return text.replace('은(는)','는' if key in ('wood','metal') else '은')


def check_lack(body):
    checks=check_topic(body,150,450)
    forbidden=('운이 좋아진다','트인다','막힌다','용신','희신','기신','필요한 기운')
    checks['effect_or_useful_god_matches']=[w for w in forbidden if w in body]
    checks['effect_passed']=not checks['effect_or_useful_god_matches']
    checks['passed']=checks['passed'] and checks['effect_passed']
    return checks


def element_counts(c,exclude_hour):
    counts=c.get('element_counts') or {}
    if (c.get('element_method')!=ELEMENT_METHOD or set(counts)!=set(ELEMENTS)
            or any(type(v) is not int or v<0 for v in counts.values()) or sum(counts.values())!=8):
        return None
    counts=dict(counts)
    if exclude_hour:
        hour=c.get('pillars',{}).get('hour',{})
        s,b=hour.get('stem_index0'),hour.get('branch_index0')
        if type(s) is not int or type(b) is not int or not 0<=s<10 or not 0<=b<12:return None
        counts[STEM_ELEMENTS[STEMS[s]]]-=1
        counts[BRANCH_ELEMENTS[b]]-=1
        if min(counts.values())<0:return None
    return counts


def assemble_lack(payload):
    cards=load_lack_cards()
    mapping=load_topic_cards()['selection']['family_of_ten_god']
    candidates,_=candidate_rows(payload,mapping)
    r=dict(topic='lack',label=cards['section_title'],status='abstain',body='',draft_body='',
           source_hash=LACK_HASH,source_kind='authored_general',claim_kind='tradition_interpretation',
           review_status='draft',production_eligible=False,fragments=[],omissions=[],reasons=[],parts={},
           caveats=['unweighted_counts_not_needed_energy_or_useful_god','symbols_do_not_change_fortune'])
    if not candidates:
        r['reasons']=['calculation_unavailable_or_abstained']
        return r
    unknown=any('출생 시각 미상' in c for c in (payload.get('strength') or {}).get('caveats',[]))

    def pick(part,exclude):
        rows=[]
        for c in candidates:
            if part=='element': counts=element_counts(c,exclude)
            else:
                row=count_candidate(c,mapping,exclude)
                counts=row['families'] if BASIS=='stems_and_branch_main' and row and row['complete'] else None
            if counts is None:return None,rows,'incomplete_or_unsupported_counts'
            rows.append(counts)
        selections=[choose(row,ELEMENTS if part=='element' else FAMILY_ORDER,2 if part=='element' else 1) for row in rows]
        if any(s!=selections[0] for s in selections):return None,rows,'candidate_results_differ'
        return selections[0],rows,None

    def add(path,text,part):
        r['fragments'].append(dict(card_id=path,text=text,basis=r['parts'][part]['basis'],
                                   hour_excluded=r['parts'][part]['hour_excluded'],
                                   evidence_refs=r['parts'][part]['evidence_refs']))

    selected={}
    for part in ('element','family'):
        choice,rows,reason=pick(part,False)
        excluded=False
        if reason=='candidate_results_differ' and unknown:
            excluded=True
            choice,rows,reason=pick(part,True)
        refs=['/calculation/status']
        for i,c in enumerate(candidates):
            root=f'/calculation/data/candidates/{i}/'
            if part=='element':
                refs += [root+'element_counts',root+'element_method']
                if excluded: refs.append(root+'pillars/hour')
            else:
                row=count_candidate(c,mapping,excluded)
                if row: refs += [root+p for p in row['evidence_paths']]
        r['parts'][part]=dict(basis=('visible_six_unweighted' if excluded else ELEMENT_METHOD)
                             if part=='element' else BASIS,hour_excluded=excluded,counts=rows,
                             selection=choice,evidence_refs=refs)
        if reason:
            r['omissions'].append(dict(part=part,reason=reason))
            continue
        selected[part]=choice
        kind,keys=choice
        for key in keys:
            if part=='element':
                text=(cards['element']['missing'][key]['text'] if kind=='missing' else
                      cards['element']['none_missing'].format(element_word=cards['symbol']['map'][key]['word']))
                path='element.missing.'+key+'.text' if kind=='missing' else 'element.none_missing'
                add(path,text,part)
                add('element.missing.'+key+'.habit',cards['element']['missing'][key]['habit'],part)
            else:
                text=(cards['family']['missing'][key]['text'] if kind=='missing' else
                      cards['family']['none_missing'].format(family_label=cards['family']['labels'][key]))
                path='family.missing.'+key+'.text' if kind=='missing' else 'family.none_missing'
                add(path,text,part)
                add('family.missing.'+key+'.practice',cards['family']['missing'][key]['practice'],part)
    if 'element' in selected:
        kind,keys=selected['element']
        key=keys[0]  # Same approved element priority; one symbol for at most two absences.
        symbols=cards['symbol']['map'][key]
        path='symbol.template_'+kind
        template=cards['symbol']['template_'+kind]
        text=render_symbol(template,symbols,key)
        add(path,text,'element')
        r['fragments'][-1]['symbol_key']=key
    body=' '.join(f['text'] for f in r['fragments'])
    checks=check_lack(body)
    r.update(draft_body=body,validation=checks)
    if checks['passed']:r.update(status='ok',body=body)
    else:r['reasons']=['insufficient_information' if len(body)<150 else 'topic_checker_failed']
    return r
