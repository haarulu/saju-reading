"""Free me category, reusing the existing reading's selected fragments only."""
import hashlib
import json
import re

from reading import MATERIALS, STEMS, assemble, first_sentence, variant
from topics import check_topic
from report import HOLD, FLOW_FORBIDDEN
from lack_topics import assemble_lack, check_lack
from day_alias import day_alias, load_alias_cards

ME_HASH='70b4e747c275dce8e57b19ab06e276fff83846fadb1fac9027b37fba71e8261e'
RELATIONS=('stem_combination_day_master','branch_clash','branch_punishment')


class MeCardError(ValueError):
    pass


def load_me_cards():
    raw=(MATERIALS/'me-cards-draft-v0.1.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=ME_HASH: raise MeCardError('Me card hash mismatch')
    return json.loads(raw.decode('utf-8'))


def me_time_label(label):
    # Only this category changes midnight wording; preserve the reading labels.
    if re.match(r'^오전 12시(?! \d+분)',label):
        label=re.sub(r'^오전 12시','자정',label)
        label=re.sub(r'부터 (\d+시)',r'부터 오전 \1',label)
    return label


def select_me(payload):
    base=assemble(payload)
    candidates=(payload.get('calculation',{}).get('data') or {}).get('candidates',[])
    s=dict(first=None,second=None,balance=None,strength=None,flow=None,relations=[],portraits=[],
           unknown=base['birth_time_unknown'],candidates=candidates,evidence_refs=[])
    if payload.get('calculation',{}).get('status')!='ok' or not candidates: return s
    for section in base['sections']:
        for f in section['fragments']:
            ids=f['card_ids']; template=f['template_id']
            def key(prefix):
                return next((v[len(prefix):] for v in ids if v.startswith(prefix)),None)
            if template=='ten_first_v04': s['first']=key('ten_god.')
            if template=='ten_second_v04': s['second']=key('ten_god.')
            if template=='element_balance_light_v04': s['balance']=key('element_balance.')
            if template=='strength_text_v04': s['strength']=key('strength_lee2019.')
            if section['id']=='flow': s['flow']=key('flow.themes.')
            if template in ('observed_day_combination_v02','tension_shadow_v0'):
                relation=key('relations.')
                if relation in RELATIONS: s['relations'].append(relation)
            s['evidence_refs'].extend(f['evidence_refs'])
    if base.get('mode')=='day_candidates':
        for group in base['day_candidates']:
            for label in group['interval_labels']:
                s['portraits'].append(dict(day=STEMS[group['day_pillar']['stem_index0']],label=me_time_label(label)))
    else:
        days=[c['pillars']['day']['stem_index0'] for c in candidates]
        if len(set(days))==1: s['portraits']=[dict(day=STEMS[days[0]],label='')]
    return s


def check_me(sections,headline,unknown,*,cards=None):
    cards=cards or load_me_cards()
    # Conditional interval labels are body text, not section headings. They are
    # the original reading's engine-derived labels, not new numeric predictions.
    count=len('\n\n'.join(section_text(s) for s in sections))
    units=[]
    for s in sections:
        body=s['body']
        # Only this exact, pinned flow fragment gets the approved numeric exception.
        if s.get('id')=='flow' and body in cards['flow'].values(): body=body.replace('10년','열 해')
        body='\n\n'.join(filter(None,[s.get('notice',''),body]))
        check=check_lack(body) if s.get('id')=='lack' else check_topic(body,0,10000)
        label=s['label']
        if s.get('id')=='flow' and label=='지금 지나는 10년': label=label.replace('10년','열 해')
        label_check=check_topic(label,0,10000)
        check['style_passed']=not (check['term_count'] or any(w in body for w in FLOW_FORBIDDEN)
                                  or re.search(r'(?<![가-힣])결(?:[을은이의도과로]|이라는|이라|이에요)?(?![가-힣])',body))
        check['label_passed']=all(label_check[k] for k in ('forbidden_passed','no_numeric_score','questions_passed'))
        check['passed']=check['passed'] and check['style_passed'] and check['label_passed']
        units.append(check)
    head=check_topic(headline,0,10000)
    minimum=250 if unknown else 450
    length=minimum<=count<=1550
    headline_ok=head['forbidden_passed'] and head['no_numeric_score'] and not any(w in headline for w in FLOW_FORBIDDEN)
    return dict(passed=length and headline_ok and all(c['passed'] for c in units),
                length_passed=length,character_count=count,minimum=minimum,maximum=1550,
                headline_passed=headline_ok,units=units)


def section_text(section,include_notice=True):
    body=section['body']
    if 'paragraphs' in section:
        body='\n\n'.join((p['label']+'\n' if p['label'] else '')+p['body'] for p in section['paragraphs'])
    return '\n\n'.join(filter(None,[section.get('notice','') if include_notice else '',body]))


def assemble_me(selection,cards=None):
    cards=cards or load_me_cards();s=selection
    first=cards['ten_god'].get(s['first'],{});second=cards['ten_god'].get(s['second'],{})
    fragments=[];sections=[]
    def text(path):
        value=cards
        for part in path.split('.'): value=value[part]
        fragments.append(path)
        return value
    balance=text('element_balance.'+s['balance']) if s['balance'] else ''
    portraits=[]
    for p in s['portraits']:
        portraits.append(dict(label=p['label'],body=' '.join(filter(None,[text('day_master.'+p['day']),balance]))))
    values=dict(day_master='',element_balance='',relation_shine='',relation_tangle='',strength='',flow='',lack='')
    lack=s.get('lack') or {}
    if lack.get('status')=='ok' and check_lack(lack.get('body',''))['passed']:
        values['lack']=lack['body']
        fragments.extend('lack:'+f['card_id'] for f in lack.get('fragments',[]))
    relation=next((k for k in RELATIONS if k in s['relations']),None)
    if relation:
        card=cards['relations'][relation]
        if 'tangle_variants' in card:
            options=text('relations.'+relation+'.tangle_variants')
            values['relation_tangle']=first_sentence(variant(options,s['candidates']))
        else: values['relation_tangle']=first_sentence(text('relations.'+relation+'.tangle'))
    if s['strength']: values['strength']=text('strength.'+s['strength'])
    if s['flow']: values['flow']=text('flow.'+s['flow'])
    for field in ('light','shine','tangle','practice'):
        values['first.'+field]=text('ten_god.'+s['first']+'.'+field) if first else ''
    values['second.also']=(text('ten_god.'+s['second']+'.also')
                           if second and s['second']!=s['first'] else '')
    headline=text('ten_god.'+s['first']+'.headline') if first else ''
    # Labels and connective wording come from the pinned layout, not authored UI copy.
    layouts=cards['layout'].split('\n\n### ')[1:]
    for index,chunk in enumerate(layouts):
        label,template=chunk.split('\n',1)
        if index==0:
            if portraits: sections.append(dict(id='portrait',label=label,body='\n\n'.join(p['body'] for p in portraits),paragraphs=portraits))
            elif balance: sections.append(dict(id='portrait',label=label,body=balance))
            continue
        if not values['second.also']: template=template.replace(' 그러면서도 {second.also}','')
        body=re.sub(r'\{([^}]+)\}',lambda m:values[m[1]],template)
        body=values['lack'] if template=='{lack}' else ' '.join(body.split())
        if body: sections.append(dict(id=('person','shine','tangle','flow','lack','practice')[index-1],label=label,body=body))
    if s['unknown'] and len({p['day'] for p in s['portraits']})>1:
        sections[0]['notice']=text('time_unknown_note')
    check=check_me(sections,headline,s['unknown'],cards=cards)
    pieces=[cards['layout'].split('\n\n')[0].replace('{first.headline}',headline)] if headline else []
    for section in sections:
        if section.get('notice'): pieces.append(section['notice'])
        pieces.append('### '+section['label']+'\n'+section_text(section,include_notice=False))
    draft='\n\n'.join(pieces)
    ready=any(x['id'] in ('portrait','person') for x in sections) and check['passed']
    return dict(status='ok' if ready else 'abstain',body=draft if ready else HOLD,draft_body=draft,
                headline=headline,sections=sections,fragments=fragments,selected_relation=relation,
                relation_text=values['relation_tangle'],birth_time_unknown=s['unknown'],validation=check,
                reasons=[] if ready else ['me_checker_failed_or_missing_core'],source_hash=ME_HASH)


def build_me(payload):
    result=assemble_me(dict(select_me(payload),lack=assemble_lack(payload)))
    alias=day_alias(payload)
    cards=load_alias_cards()
    result['alias']=(dict(line=cards['labels']['me_line'].format(alias=alias),help=cards['help']['vs_zodiac'])
                     if alias and result['status']=='ok' else None)
    return result


def project_me(result):
    ready=result['status']=='ok'
    public=dict(status=result['status'],body=result['body'],headline=result['headline'] if ready else '',
                sections=result['sections'] if ready else [])
    if ready and result.get('alias'): public['alias']=result['alias']
    return public
