"""Replay historical snapshots with only the approved v21b topic delta removed."""
import copy
from flow_topics import load_flow_cards


def restore_original_topics(cases):
    cards=load_flow_cards()['year']
    restored=copy.deepcopy(cases)
    for case in restored:
        for fragment in case['fragments']:
            path=fragment['card_id'].split('.')
            if len(path)!=5 or path[:2]!=['year','topic'] or path[-1]!='alt': continue
            topic,family=path[2:4]
            alternate=cards['topic_alt'][topic][family]
            original=cards['topic'][topic][family]
            assert fragment['text']==alternate,'unapproved alternate prose'
            for field in ('body','draft_body'):
                if field=='body' and case['status']!='ok': continue
                assert case[field].count(alternate)==1,'ambiguous alternate replacement'
                case[field]=case[field].replace(alternate,original,1)
            fragment.update(card_id='.'.join(path[:-1]),text=original)
    return restored
