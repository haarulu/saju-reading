"""Public, hash-pinned category UI copy; no user data."""
import hashlib
import json
from reading import MATERIALS

MENU_HASH='fe91b277402273c6fc2602685921c55ba106cefac4cf5cd1ea2343bf00d88dfe'


def load_menu_cards():
    raw=(MATERIALS/'menu-cards-draft-v0.1.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=MENU_HASH: raise ValueError('Menu card hash mismatch')
    return json.loads(raw.decode('utf-8'))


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
