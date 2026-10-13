"""Public, hash-pinned category UI copy; no user data."""
import hashlib
import json
from reading import MATERIALS

MENU_HASH='71faad23fd014e8f0ba01cf7a0aece1b1385ea53bdc0625d964e3f487cf0ee6e'


def load_menu_cards():
    raw=(MATERIALS/'menu-cards-draft-v0.1.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=MENU_HASH: raise ValueError('Menu card hash mismatch')
    return json.loads(raw.decode('utf-8'))


def display_fragments(section):
    """Only public card identity/text; never drafts or personal evidence paths."""
    if section.get('status')!='ok': return []
    fragments=([section['headline']] if section.get('headline') else [])+section.get('fragments',[])
    return [dict(card_id=f['card_id'],text=f['text']) for f in fragments
            if isinstance(f,dict) and f.get('card_id') and f.get('text') in section.get('body','')]


def menu_ui():
    cards=load_menu_cards()
    result={key:cards[key] for key in ('tiles','ui','year_label')}
    # Public calendar metadata only. No birth calculation or personal input.
    from run_reading import load_engine, today_korea
    from newyear import default_choice
    from kasi_flow import KasiPeriods
    try:
        load_engine()
        periods=KasiPeriods(); reference=today_korea()
        mode=default_choice(reference,periods)
        result['newyear_year']=periods.period(reference,mode)['solar_year']
    except (ValueError,KeyError,TypeError,OSError): result['newyear_year']=None
    return result


def category_years(sections,hold_message):
    """Project only approved topic fragments from the existing two flow results."""
    cards=load_menu_cards(); result={}
    from flow_topics import LABELS
    for category,topics in (('love',('love',)),('money_work',('money','work'))):
        rows=[]
        for mode,label_key in (('year','this_year'),('next_year','next_year')):
            flow=sections.get(mode) or dict(status='abstain',reasons=['flow_checker_failed'])
            year=(flow.get('period') or {}).get('solar_year')
            ready=flow.get('status')=='ok' and type(year) is int
            selected=[f for f in display_fragments(flow) if
                      any(f['card_id'].startswith('year.topic.'+t+'.') for t in topics)] if ready else []
            ready=ready and len(selected)==len(topics)
            label=cards['year_label'][label_key].format(year=year) if type(year) is int else LABELS[mode]
            rows.append(dict(key=mode+'_'+category,label=label,tab_label=label,year=year,
                status='ok' if ready else 'abstain',body='\n\n'.join(f['text'] for f in selected) if ready else hold_message(dict(flow,key=mode)),
                display_fragments=selected if ready else []))
        result[category]=rows
    return result
