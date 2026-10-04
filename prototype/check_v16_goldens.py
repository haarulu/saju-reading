"""Allow only pinned v16 prose additions/replacements in synthetic regressions."""
import hashlib
import json
from pathlib import Path

from life_topics import assemble_life, load_life_cards, card_value
from test_reading import fixtures
from check_flow_goldens import fingerprints
from flow_topics import load_flow_cards

ROOT=Path(__file__).parent


def read(name):
    return json.loads((ROOT/name).read_text(encoding='utf-8'))


def life_snapshot(result):
    snapshot={key:result[key] for key in ('fixture','topic','label','status','body')}
    snapshot['result_sha256']=hashlib.sha256(json.dumps(result,ensure_ascii=False,sort_keys=True).encode('utf-8')).hexdigest()
    return snapshot


def life_cases():
    old=read('goldens-v13-life.json')['cases']
    cards=load_life_cards()
    cases=[]; changes=[]
    for previous in old:
        current=dict(fixture=previous['fixture'],**assemble_life(fixtures()[previous['fixture']],previous['topic']))
        label=previous['fixture']+'/'+previous['topic']
        pairs=[f for f in current['fragments'] if '.status_pair.' in f['card_id']]
        retained=[f for f in current['fragments'] if '.status_pair.' not in f['card_id']]
        assert retained==previous['fragments'],label+': unexpected fragment change'
        assert current['fragments']==retained+pairs,label+': unexpected fragment order'
        assert ' '.join(f['text'] for f in retained)==previous['draft_body'],label+': unexpected old prose'
        assert current['status']==previous['status'],label+': unexpected status change'
        assert current['reasons']==previous['reasons'],label+': unexpected abstention change'
        headline=current['headline']
        if headline:
            assert headline['text']==cards['assembly']['headline_layout'].format(headline=card_value(cards,headline['card_id'])),label
        for fragment in pairs:
            assert fragment['text']==card_value(cards,fragment['card_id']),label
        expected=(headline['text']+'\n\n' if headline else '')+previous['draft_body']
        expected+=''.join(' '+f['text'] for f in pairs)
        assert current['draft_body']==expected,label+': unexplained body difference'
        assert current['body']==(expected if previous['status']=='ok' else ''),label
        changes.append(dict(case=label,headline=headline['card_id'] if headline else None,
                            status_pair=[f['card_id'] for f in pairs],other_changes=False))
        cases.append(life_snapshot(current))
    return dict(basis='synthetic_implementation_regression_not_independent_truth',cases=cases,changes=changes)


def verify_flow(cases,previous_topics):
    previous=read('goldens-v15c-flow-hashes.json')
    older=read('goldens-v13-flow-v042-hashes.json')
    assert previous==older,'v15c baseline unexpectedly differs from v0.4.2'
    assert len(cases)==len(previous)
    cards=load_flow_cards(); changes=[]
    for current,old in zip(cases,previous):
        label=current['fixture']+'/'+current['mode']
        assert (current['fixture'],current['mode'],current['status'])==(old['fixture'],old['mode'],old['status']),label
        body=current['draft_body']; replacements=[]
        for fragment in current['fragments']:
            path=fragment['card_id'].split('.')
            if len(path)==4 and path[:2]==['year','topic'] and path[2] in ('love','work'):
                topic,key=path[2:]
                assert fragment['text']==cards['year']['topic'][topic][key],label
                assert body.count(fragment['text'])==1,label+': ambiguous topic replacement'
                body=body.replace(fragment['text'],previous_topics[topic][key],1)
                replacements.append(fragment['card_id'])
        assert hashlib.sha256(body.encode('utf-8')).hexdigest()==old['sha256'],label+': unexpected non-topic difference'
        assert current['body']==(current['draft_body'] if current['status']=='ok' else ''),label
        changes.append(dict(case=label,topic=replacements,other_changes=False))
    return dict(basis='synthetic_implementation_regression_not_independent_truth',
                previous_topic_cards=previous_topics,cases=fingerprints(cases),changes=changes)


if __name__=='__main__':
    import argparse
    import subprocess
    parser=argparse.ArgumentParser()
    parser.add_argument('kind',choices=['life','flow'])
    parser.add_argument('--previous-ref')
    args=parser.parse_args()
    if args.kind=='life': result=life_cases()
    else:
        from check_flow_goldens import collect
        if args.previous_ref:
            raw=subprocess.check_output(['git','show',args.previous_ref+':cards/flow-cards-draft-v0.1.json'])
            assert hashlib.sha256(raw).hexdigest()=='9d9e1f9d4e6351bb6e6e1dcb10011c6cad97aab84808a99919cc44108f92eba5'
            card=json.loads(raw)
            topics={key:card['year']['topic'][key] for key in ('love','work')}
        else: topics=read('goldens-v16-flow.json')['previous_topic_cards']
        result=verify_flow(collect(),topics)
    print(json.dumps(result,ensure_ascii=False,indent=2))
