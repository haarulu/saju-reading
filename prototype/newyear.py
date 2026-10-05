"""Pinned new-year sections using existing KASI/flow contracts. Memory only."""
from datetime import date, datetime, timedelta
from types import SimpleNamespace
import hashlib
import json

from reading import MATERIALS
from main_qi import count_candidate, winner
from topics import load_topic_cards, check_topic
from report import common, load_report_cards, FLOW_FORBIDDEN
from flow_topics import assemble_flow, load_flow_cards, LABELS
from flow_source import build_flows
from kasi_flow import KasiPeriods, FlowUnavailable

NEWYEAR_HASH='b7235e71b0ce1fe3c1535665f7814e40b9261659c6faaae53a740310c1ecb9bc'


def load_newyear_cards():
    raw=(MATERIALS/'newyear-cards-draft-v0.1.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=NEWYEAR_HASH: raise ValueError('Newyear card hash mismatch')
    return json.loads(raw.decode('utf-8'))


def natal_dominant(payload):
    calc=payload.get('calculation') or {}
    candidates=(calc.get('data') or {}).get('candidates') or []
    if calc.get('status')!='ok' or not candidates: return None
    if len({c['pillars']['day']['stem_index0'] for c in candidates})!=1: return None
    mapping=load_topic_cards()['selection']['family_of_ten_god']
    rows=[count_candidate(c,mapping) for c in candidates]
    return common([winner(r) for r in rows]) if all(r and r['complete'] for r in rows) else None


def default_choice(reference,periods):
    day=KasiPeriods.supported(reference)
    ipchun=periods.terms[day.year,1]
    # Date-only selection is not a permission to display an Ipchun boundary day.
    return 'next_year' if day>=date(day.year,10,1) or day<ipchun.published.date() else 'year'


def unit_check(body,label=''):
    checks=check_topic(body,0,10000)
    heading=check_topic(label.strip('#* '),0,10000)
    keys=('forbidden_passed','terms_passed','questions_passed','no_hanja','no_parentheses','no_numeric_score')
    checks['headings_passed']=all(heading[k] for k in keys)
    checks['flow_words_passed']=not any(w in body+label for w in FLOW_FORBIDDEN)
    checks['passed']=checks['passed'] and checks['headings_passed'] and checks['flow_words_passed']
    return checks


def assemble_month(god,period,cards=None):
    cards=cards or load_newyear_cards()
    card=cards['month'][god]
    check=unit_check(card['line'],card['headline'])
    return dict(status='ok' if check['passed'] else 'abstain',period=period,ten_god=god,
                headline=card['headline'] if check['passed'] else '',
                body=card['line'] if check['passed'] else cards['month_unavailable'],
                reasons=[] if check['passed'] else ['newyear_month_checker_failed'],
                fragments=['month.'+god+'.headline','month.'+god+'.line'],validation=check)


def month_rows(payload,annual,reference,periods):
    cards=load_newyear_cards()
    year=annual['solar_year']
    start,end=periods.terms[year,1].published,periods.terms[year+1,1].published
    cuts=sorted((t for t in periods.terms.values() if t.longitude in periods.jie
                 and start<=t.published<=end),key=lambda t:t.published)
    if len(cuts)!=13: raise FlowUnavailable('period_source_unavailable')
    rows=[]
    for a,b in zip(cuts,cuts[1:]):
        # Dates remain in metadata even if this row cannot be displayed.
        meta=dict(start_date=a.published.date().isoformat(),
                  end_date=(b.published-timedelta(microseconds=1)).date().isoformat(),
                  month_ordinal=periods.jie[a.longitude][1],solar_year=year,
                  time_basis='kasi_published_term',start_term=periods.term_metadata(a),
                  end_term=periods.term_metadata(b))
        row=dict(status='abstain',period=meta,headline='',body=cards['month_unavailable'],
                 reasons=[],fragments=[])
        try:
            boundary_days=(date(a.year,a.month,a.day).isoformat(),a.published.date().isoformat())
            if reference in boundary_days:
                raise FlowUnavailable('ipchun_boundary_day' if a.number==1 else 'jie_boundary_day')
            probe=(a.published.date()+timedelta(days=1)).isoformat()
            meta=periods.period(probe,'month')
            source=periods.inputs(payload,'month',meta)
            existing=assemble_flow(payload,'month',meta,annual_monthly=source)
            if existing['status']!='ok':
                row.update(period=meta,reasons=existing['reasons'])
            else:
                god=common([r['relations']['monthly']['stem']['ten_god']['ten_god_id'] for r in source.rows])
                if god not in cards['month']: raise FlowUnavailable('month_ten_god_candidates_differ')
                row=assemble_month(god,meta,cards)
        except FlowUnavailable as exc: row['reasons']=[str(exc)]
        except (ValueError,KeyError,TypeError,IndexError): row['reasons']=['period_source_unavailable']
        rows.append(row)
    return rows


def year_hold(flow):
    body=load_report_cards()['timeline']['years']['year_unavailable']
    return dict(key=flow['mode'],label=LABELS[flow['mode']],status='abstain',body=body,
                sections=[],months=[],period=flow.get('period'),reasons=flow.get('reasons',[]))


def assemble_year(flow,dominant,months,cards=None):
    cards=cards or load_newyear_cards()
    if flow['status']!='ok': return year_hold(flow)
    f=load_flow_cards(); stem=flow['stem_family']; key=flow['summary_key']
    suffix='_alt' if flow.get('summary_alt') else ''
    summary=f['year']['summary'][key]
    relations=[r['kind'] for r in flow['selected_relations']]
    values=dict(title=cards['sections'][0]['layout'].format(year_label=LABELS[flow['mode']],
                    summary=SimpleNamespace(headline=summary['headline'+suffix])),
                summary=summary['text'+suffix],why=cards['basis'][stem],
                meet=cards['meet'].get(stem+'|'+str(dominant)),
                love=cards['love'][stem],money=cards['money'][stem],work=cards['work'][stem],
                notice=' '.join(f['year']['relations'][r] for r in relations),
                practice=f['year']['practice'][stem]+' '+cards['practice2'][stem])
    fragments=dict(title=['flow.year.summary.'+key+'.headline'+suffix],
        summary=['flow.year.summary.'+key+'.text'+suffix],why=['basis.'+stem],
        meet=['meet.'+stem+'|'+str(dominant)],love=['love.'+stem],money=['money.'+stem],
        work=['work.'+stem],notice=['flow.year.relations.'+r for r in relations],
        practice=['flow.year.practice.'+stem,'practice2.'+stem])
    sections=[]
    for spec in cards['sections']:
        name=spec['id']
        if name in ('meet','notice') and not values.get(name): continue
        body=spec.get('ui','') if name=='paywall' else values.get(name,'')
        section=dict(id=name,access=spec['access'],label=spec.get('label',''),body=body,
                     fragments=fragments.get(name,[]))
        section['validation']=unit_check('' if name=='title' else body,
                                        body if name=='title' else section['label'])
        sections.append(section)
    free=' '.join(s['body'] for s in sections if s['id'] in ('summary','why'))
    paid=' '.join(s['body'] for s in sections if s['access']=='paid' and s['id']!='months')
    check=dict(free_length=len(free),paid_length=len(paid),
               length_passed=80<=len(free)<=450 and 450<=len(paid)<=2200,
               sections_passed=all(s['validation']['passed'] for s in sections))
    check['passed']=check['length_passed'] and check['sections_passed']
    result=dict(key=flow['mode'],label=LABELS[flow['mode']],status='ok',sections=sections,
                months=months,period=flow['period'],stem_family=stem,natal_dominant=dominant,
                summary_key=key,summary_alt=flow.get('summary_alt',False),
                selected_relations=flow['selected_relations'],basis=flow['basis'],
                source_hash=NEWYEAR_HASH,validation=check,reasons=[])
    result['body']='\n\n'.join(s['body'] for s in sections if s['body'])
    if not check['passed']:
        result.update(status='abstain',sections=[],months=[],body=year_hold(flow)['body'],
                      reasons=['newyear_checker_failed'])
    return result


def build_newyear(request,payload,*,periods=None):
    cards=load_newyear_cards()
    result=dict(default='year',tabs=[],source_hash=NEWYEAR_HASH,disclaimer=cards['required_disclaimer'])
    try:
        periods=periods or KasiPeriods()
        reference=request.get('reference_date')
        result['default']=default_choice(reference,periods)
        flows=build_flows(request,payload,('year','next_year'),(),None,periods)
        dominant=natal_dominant(payload)
        for flow in flows:
            if flow['status']!='ok': result['tabs'].append(year_hold(flow)); continue
            rows=month_rows(payload,flow['period'],reference,periods)
            result['tabs'].append(assemble_year(flow,dominant,rows,cards))
    except (ValueError,KeyError,TypeError,IndexError,OSError):
        result['tabs']=[year_hold(dict(mode=m,reasons=['period_source_unavailable'])) for m in ('year','next_year')]
    return result


def project_newyear(result):
    """Only rendered fields and public period dates leave the server."""
    out=dict(default=result['default'],tabs=[],disclaimer=result['disclaimer'])
    for tab in result['tabs']:
        row={k:tab[k] for k in ('key','label','status','body')}
        row['year']=(tab.get('period') or {}).get('solar_year')
        row['sections']=[{k:s[k] for k in ('id','access','label','body')} for s in tab['sections']]
        row['months']=[dict(status=m['status'],headline=m['headline'],body=m['body'],
                            start_date=m['period']['start_date'],end_date=m['period']['end_date'],
                            period_label=month_period_label(m['period'])) for m in tab['months']]
        out['tabs'].append(row)
    return out


def month_period_label(period):
    start=date.fromisoformat(period['start_date'])
    end=datetime.fromisoformat(period['end_term']['normalized']).date()-timedelta(days=1)
    return f'{start.month}월 {start.day}일 ~ {end.month}월 {end.day}일'
