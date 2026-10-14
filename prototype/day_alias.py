"""Card-only nickname of the engine's agreed day pillar; not a reading."""
import hashlib
import json
import re

from reading import MATERIALS
from topics import check_topic
from report import FLOW_FORBIDDEN

ALIAS_HASH='ab5061dab645b182cd845a90c9dbdd8b3b018495ab4aaeaa3ce9df6553b8987a'


class AliasCardError(ValueError):
    pass


def load_alias_cards():
    raw=(MATERIALS/'alias-cards-draft-v0.1.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=ALIAS_HASH:
        raise AliasCardError('Alias card hash mismatch')
    return json.loads(raw.decode('utf-8'))


def check_alias(text):
    # Like a headline: no body length, ending, question or terminology budget.
    check=check_topic(text,0,10000)
    return (check['forbidden_passed'] and check['no_numeric_score']
            and not any(w in text for w in FLOW_FORBIDDEN)
            and not re.search(r'(?<![가-힣])결(?:[을은이의도과로]|이라는|이라|이에요)?(?![가-힣])',text))


def day_alias(payload):
    cards=load_alias_cards()
    calc=payload.get('calculation') or {}
    candidates=(calc.get('data') or {}).get('candidates') or []
    if calc.get('status')!='ok' or not candidates: return None
    days=[(c.get('pillars') or {}).get('day') or {} for c in candidates]
    # Include indices so disagreement is never hidden by a shared color/name.
    keys=[(d.get('hanja'),d.get('stem_index0'),d.get('branch_index0')) for d in days]
    if any(key!=keys[0] for key in keys): return None
    hanja=keys[0][0]
    if not isinstance(hanja,str) or len(hanja)!=2: return None
    color=cards['stem_color'].get(cards['stem_hanja'].get(hanja[0]))
    animal=cards['branch_animal'].get(hanja[1])
    if not color or not animal: return None
    alias=cards['format'].format(color=color,animal=animal)
    texts=[cards['labels'][k].format(alias=alias) for k in ('manse_line','me_line')]
    texts.extend(cards['help'][k] for k in ('what','vs_zodiac'))
    if not all(check_alias(t) for t in texts): raise AliasCardError('Alias copy check failed')
    return alias
