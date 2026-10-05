"""Allow only the ten approved life flow replacements; keep old goldens intact."""
import copy
from contextlib import contextmanager
from unittest.mock import patch

import life_topics
from life_topics import assemble_life,load_life_cards,check_life
from check_v16_goldens import read,life_snapshot
from test_reading import fixtures


@contextmanager
def previous_life():
    # Load legacy import bindings before patching, so no mock survives the context.
    import check_v16b_goldens
    previous=read('goldens-v19c-previous-flow.json')
    cards=load_life_cards()
    for topic,flow in previous['flow'].items(): cards[topic]['flow']=flow
    cards['version']=previous['previous_version']
    with patch.object(life_topics,'load_life_cards',side_effect=lambda:copy.deepcopy(cards)), \
         patch.object(life_topics,'LIFE_HASH',previous['previous_pin']), \
         patch('check_v16_goldens.load_life_cards',side_effect=lambda:copy.deepcopy(cards)), \
         patch('check_v16b_goldens.load_life_cards',side_effect=lambda:copy.deepcopy(cards)):
        yield cards


def life_cases():
    saved=read('goldens-v16b-life.json')['cases']; cases=[]; changes=[]
    for baseline in saved:
        key,topic=baseline['fixture'],baseline['topic']; payload=fixtures()[key]
        current=dict(fixture=key,**assemble_life(payload,topic))
        with previous_life() as cards:
            old=dict(fixture=key,**life_topics.assemble_life(payload,topic))
            assert life_snapshot(old)==baseline,'previous v16b baseline changed'
        restored=copy.deepcopy(current); changed=[]
        assert len(restored['fragments'])==len(old['fragments']),'fragment count changed'
        for fragment,prior in zip(restored['fragments'],old['fragments']):
            assert fragment['card_id']==prior['card_id'],'fragment selection/order changed'
            if fragment['text']!=prior['text']:
                assert fragment['card_id'].startswith(('love.flow.','work.flow.')),'non-flow fragment changed'
                for field in ('body','draft_body'):
                    assert restored[field].count(fragment['text'])==1,'missing/ambiguous flow text'
                    restored[field]=restored[field].replace(fragment['text'],prior['text'],1)
                changed.append(fragment['card_id']);fragment['text']=prior['text']
        restored['source_hash']=old['source_hash']
        restored['validation']=check_life(restored['draft_body'],restored['fragments'],cards)
        assert restored==old,'unexpected non-flow content/metadata change'
        assert current['validation']==check_life(current['draft_body'],current['fragments'],load_life_cards())
        assert current['status']=='ok' and current['validation']['passed'],'new prose failed checker'
        cases.append(dict(life_snapshot(current),card_ids=[f['card_id'] for f in current['fragments']],
                          character_count=len(current['body'])))
        changes.append(dict(case=key+'/'+topic,changed_fragments=changed,other_changes=False))
    return dict(basis='synthetic_implementation_regression_not_independent_truth',cases=cases,changes=changes)


if __name__=='__main__':
    import json
    print(json.dumps(life_cases(),ensure_ascii=False,indent=2))
