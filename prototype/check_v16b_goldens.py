"""Synthetic v16b deltas: only status pairs, money/wealth and serious check_alt."""
import copy
import json
from unittest.mock import patch

import check_v16_goldens as legacy
from check_v16_goldens import read, life_snapshot
from life_topics import assemble_life, load_life_cards, check_life
from flow_topics import load_flow_cards
from check_flow_goldens import fingerprints
from test_reading import fixtures


def previous_life_cards():
    cards=load_life_cards()
    for topic,pairs in read('goldens-v16b-previous-prose.json')['life'].items():
        cards[topic]['status_pair']=pairs
    return cards


def life_cases():
    result=legacy.life_cases()
    prior=read('goldens-v16-life.json')['cases']
    previous=read('goldens-v16b-previous-prose.json')
    cards=previous_life_cards(); changes=[]
    for saved in prior:
        current=dict(fixture=saved['fixture'],**assemble_life(fixtures()[saved['fixture']],saved['topic']))
        restored=copy.deepcopy(current); changed=[]
        for fragment in restored['fragments']:
            path=fragment['card_id'].split('.')
            if len(path)==4 and path[1]=='status_pair':
                topic,_,key,index=path
                old=previous['life'][topic][key][int(index)]
                if fragment['text']!=old:
                    for field in ('body','draft_body'):
                        assert restored[field].count(fragment['text'])==1,'ambiguous status pair'
                        restored[field]=restored[field].replace(fragment['text'],old,1)
                    changed.append(fragment['card_id']); fragment['text']=old
        restored['source_hash']=previous['previous_pins']['life']
        restored['validation']=check_life(restored['draft_body'],restored['fragments'],cards)
        assert life_snapshot(restored)==saved,saved['fixture']+'/'+saved['topic']+': unexpected non-pair difference'
        changes.append(dict(case=saved['fixture']+'/'+saved['topic'],changed_fragments=changed,other_changes=False))
    result['v16b_changes']=changes
    return result


def verify_flow(cases,previous_topics):
    restored=copy.deepcopy(cases)
    previous=read('goldens-v16b-previous-prose.json')['flow']
    current=load_flow_cards()['year']['topic']['money']['wealth']; changes=[]
    for case in restored:
        changed=[]
        for fragment in case['fragments']:
            if fragment['card_id']=='year.topic.money.wealth':
                assert fragment['text']==current,'unapproved money prose'
                for field in ('body','draft_body'):
                    assert case[field].count(current)==1,'ambiguous money topic'
                    case[field]=case[field].replace(current,previous,1)
                fragment['text']=previous; changed.append(fragment['card_id'])
        changes.append(dict(case=case['fixture']+'/'+case['mode'],changed_fragments=changed,other_changes=False))
    assert legacy.verify_flow(restored,previous_topics)==read('goldens-v16-flow.json'),'unexpected non-money difference'
    return dict(basis='synthetic_implementation_regression_not_independent_truth',
                previous_topic_cards=previous_topics,cases=fingerprints(cases),changes=changes)


def report_case(payload):
    from report import build_report, load_report_cards, render_report
    request=dict(reference_date='2026-10-03',birth_time='12:00')
    current=build_report(request,payload)
    cards=load_report_cards(); previous=read('goldens-v16b-previous-prose.json')
    new_check=cards['timeline']['tags']['serious_relationship']['check_alt']
    cards['timeline']['tags']['serious_relationship']['check_alt']=previous['report']
    with patch('report.load_report_cards',return_value=cards),patch('life_topics.load_life_cards',side_effect=previous_life_cards):
        old=build_report(request,payload)
    restored=render_report(current)
    assert restored.count(new_check)==1,'ordinary serious alt must appear once'
    restored=restored.replace(new_check,previous['report'],1)
    for topic in ('love','work'):
        for key,pair in load_life_cards()[topic]['status_pair'].items():
            for new_text,old_text in zip(pair,previous['life'][topic][key]):
                restored=restored.replace(new_text,old_text)
    assert restored==render_report(old),'unexpected report prose or selection difference'
    assert [(s['id'],s['status']) for c in current['chapters'] for s in c['items']]==[
        (s['id'],s['status']) for c in old['chapters'] for s in c['items']],'report status changed'
    return current


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(); parser.add_argument('kind',choices=['life','flow'])
    args=parser.parse_args()
    if args.kind=='life': result=life_cases()
    else:
        from check_flow_goldens import collect
        result=verify_flow(collect(),read('goldens-v16-flow.json')['previous_topic_cards'])
    print(json.dumps(result,ensure_ascii=False,indent=2))
