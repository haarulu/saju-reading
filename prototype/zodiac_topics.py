"""Pinned authored zodiac preview, independent of natal interpretation gates."""
import hashlib
import json
from datetime import date

from reading import MATERIALS
from topics import check_topic
from flow_topics import prose

ZODIAC_HASH='2c43deb4ddd88f5e21491b13ca3d9c3149278f14e6d9c33a51c2864b3c65f564'


def load_zodiac_cards():
    raw=(MATERIALS/'zodiac-cards-draft-v0.1.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=ZODIAC_HASH:
        raise ValueError('Zodiac card hash mismatch')
    return json.loads(raw.decode('utf-8'))


def load_zodiac_ui(cards=None):
    """Public authored UI only; safe to bootstrap without loading the engine."""
    cards=load_zodiac_cards() if cards is None else cards
    keys=('subtitle','empty','select_hint','loading','error','retry','reload',
          'section_personality','year_list_header')
    ui={key:cards['ui_text'][key] for key in keys}
    if not all(isinstance(text,str) and check_topic(text,0,10000)['passed'] for text in ui.values()):
        raise ValueError('Zodiac UI checker failed')
    return ui


def engine_periods():
    from run_reading import load_engine
    from kasi_flow import KasiPeriods
    load_engine()  # Import trusted engine only; never fabricate a birth request.
    return KasiPeriods()


def nominal_years(periods):
    from saju_kr_engine.ganzhi import year_ganzhi
    result={periods.foundation.branch(i).branch_id:[] for i in range(12)}
    for year in range(1940,2051):
        result[periods.foundation.branch(year_ganzhi(year).branch_index0).branch_id].append(year)
    return result


def preselection(request,payload,periods=None):
    """Common approved year branch only; KASI dates classify holds, not births."""
    if request is None: return None,'manual'
    payload=payload or {}
    if 'MVP-DATE-RANGE' in payload.get('reasons',[]): return None,'out_of_range'
    calc=payload.get('calculation') or {}
    candidates=(calc.get('data') or {}).get('candidates') or []
    branches=[(c.get('pillars') or {}).get('year',{}).get('branch_index0') for c in candidates]
    valid=bool(branches) and all(type(b) is int and 0<=b<12 for b in branches)
    periods=engine_periods() if periods is None else periods
    if calc.get('status')=='ok' and valid and len(set(branches))==1:
        return periods.foundation.branch(branches[0]).branch_id,'selected'
    # Lunar dates are not Gregorian dates; only an approved engine conversion is usable.
    conversion=payload.get('calendar_conversion') or {}
    birth=(conversion.get('gregorian_date') if conversion.get('status')=='ok' else None) \
        if request.get('calendar')=='korean_lunisolar' else request.get('birth_date')
    try:
        day=date.fromisoformat(birth)
        term=periods.terms.get((day.year,1))
        boundary=term is not None and day in (date(term.year,term.month,term.day),term.published.date())
    except (TypeError,ValueError): boundary=False
    if boundary and (calc.get('status')!='ok' or (valid and len(set(branches))>1)):
        return None,'ipchun_day'
    return None,'undetermined'


def assemble_zodiac(branch,cards,years):
    label=cards['branches'][branch]['label']
    personal=cards['personality']['cards'][branch]
    annual=cards['yearly']['2027']
    source=annual['cards'][branch]
    # Explicit projection: author-only relation notes never cross this boundary.
    return dict(branch=branch,label=label,
                personality=cards['personality']['layout'].format(label=label,**personal),
                yearly=annual['layout'].format(year='2027',label=label,headline=source['headline'],
                                                text=source['text'],love=source['love'],money=source['money'],
                                                work=source['work'],practice=source['practice']),
                nominal_birth_years=years[branch])


def check_zodiac(item,branch,cards=None,years=None):
    """Exact authored layout plus per-card checks; no generic digit stripping."""
    cards=load_zodiac_cards() if cards is None else cards
    years=nominal_years(engine_periods()) if years is None else years
    expected=assemble_zodiac(branch,cards,years)
    personal=check_topic(prose(item['personality']),*cards['checks']['length']['personality'])
    annual=check_topic(prose(item['yearly']),*cards['checks']['length']['yearly'])
    title,*rest=item['yearly'].split('\n')
    approved_title=expected['yearly'].split('\n')[0]
    # Compare the entire title first; remove ONLY its approved literal prefix for lexical checks.
    title_ok=title==approved_title and check_topic(title[len('### 2027년 '):],0,10000)['passed']
    headings=[line for line in (item['personality']+'\n'+'\n'.join(rest)).split('\n')
              if line.startswith(('### ','**'))]
    # Check visible heading text: trailing Markdown must not hide a question mark.
    heading_texts=[line[4:] if line.startswith('### ') else
                   line[2:-2] if line.endswith('**') else line for line in headings]
    headings_ok=all(check_topic(line,0,10000)['passed'] for line in heading_texts)
    exact=item==expected and all(type(y) is int for y in item['nominal_birth_years'])
    return dict(passed=exact and title_ok and headings_ok and personal['passed'] and annual['passed'],
                exact_card_passed=exact,title_passed=title_ok,headings_passed=headings_ok,
                personality=personal,yearly=annual)


def build_zodiac(request=None,payload=None):
    cards=load_zodiac_cards()
    ui=load_zodiac_ui(cards)
    periods=engine_periods()
    years=nominal_years(periods)
    selected,state=preselection(request,payload,periods)
    annual=cards['yearly']['2027']
    notices=[annual[k] for k in ('intro','period_note','notice_once','preview_label')]
    notices += [cards['zodiac_basis']['notice'],cards['required_disclaimer'],annual['title']]
    notices += list(cards['zodiac_basis']['states'].values())
    if not all(check_topic(text,0,10000)['passed'] for text in notices):
        raise ValueError('Zodiac notice checker failed')
    items={branch:assemble_zodiac(branch,cards,years) for branch in cards['branches']}
    if not all(check_zodiac(item,branch,cards,years)['passed'] for branch,item in items.items()):
        raise ValueError('Zodiac card checker failed')
    return dict(key='zodiac',tab_label='띠운세',label='띠운세',status='ok',ui_text=ui,
                state=state,selected=selected,message=cards['zodiac_basis']['states'].get(state,''),
                options=[dict(branch=b,label=c['label']) for b,c in cards['branches'].items()],
                cards=items,title=annual['title'],preview_label=annual['preview_label'],intro=annual['intro'],period_note=annual['period_note'],
                notice_once=annual['notice_once'],notice=cards['zodiac_basis']['notice'],
                disclaimer=cards['required_disclaimer'])
