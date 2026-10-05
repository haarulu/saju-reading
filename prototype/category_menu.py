"""Public, hash-pinned category UI copy; no user data."""
import hashlib
import json
from reading import MATERIALS

MENU_HASH='b3554e7e8ef0ee5564dacdec31e3646f89a71dd8f5e85ef890d330ec46c9abe7'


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
    result={key:cards[key] for key in ('tiles','ui')}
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
