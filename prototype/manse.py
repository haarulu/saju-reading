"""Pinned manse display projection. No engine changes or input/result persistence."""
import calendar
from datetime import date, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import html
from html.parser import HTMLParser
import json
import math
import re

from reading import MATERIALS, STEMS, LEE_METHOD, active_ten
from main_qi import MAIN_STEMS, count_candidate
from topics import load_topic_cards, check_topic
from report import common, daeun_rows, load_report_cards
from kasi_flow import KasiPeriods, FlowUnavailable
from flow_topics import assemble_flow
from newyear import month_rows
from day_alias import day_alias, load_alias_cards

MANSE_HASH='73ac5d057aecdd24dfcbc719e07478a0f7fda158448d6faff205fd39417d0c82'
POSITIONS=('hour','day','month','year')
ELEMENTS=('wood','fire','earth','metal','water')
RELATIONS={'visible_stem_combination_candidate':'stem_combination',
           'branch_clash':'branch_clash','branch_punishment':'branch_punishment',
           'branch_six_combination_candidate':'six_combination'}


class ManseCardError(ValueError):
    pass


class CalendarRangeError(ValueError):
    pass


def project_markup(markup):
    """Transport a closed element tree, never ask the browser to parse HTML strings."""
    class Tree(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True);self.root=[];self.stack=[self.root]

        def handle_starttag(self,tag,attrs):
            if tag not in {'section','h3','h4','p','span','small','strong','div','table','thead','tbody',
                           'tr','th','td','button','progress','svg','title','defs','marker','path','line','g','circle','text','tspan'}:
                raise ValueError('Unsupported display element')
            node=dict(tag=tag,attrs=dict(attrs),children=[])
            self.stack[-1].append(node);self.stack.append(node['children'])

        def handle_endtag(self,tag): self.stack.pop()

        def handle_data(self,text): self.stack[-1].append(text)
    tree=Tree();tree.feed(markup)
    return tree.root


def load_manse_cards():
    raw=(MATERIALS/'manse-cards-draft-v0.1.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=MANSE_HASH: raise ManseCardError('Manse card hash mismatch')
    cards=json.loads(raw.decode('utf-8'))
    for group in ('help','notes','status'):
        for body in cards[group].values():
            for sentence in re.split(r'(?<=[.!?])\s+',body):
                if not check_topic(sentence,0,10000)['passed']: raise ManseCardError('Manse copy check failed')
    return cards


def rounded(value):
    # Display only: decimal half-up, including negative half minutes. Never change engine values.
    return int(Decimal(str(value)).quantize(Decimal('1'),rounding=ROUND_HALF_UP))


def glyph(foundation,index,kind):
    item=(foundation.stem if kind=='stem' else foundation.branch)(index)
    return dict(hanja=item.hanja,ko=item.ko,polarity=item.polarity,
                element=item.element if kind=='stem' else item.primary_element)


def ten_name(ten,day,target):
    if (active_ten(ten) and ten.get('day_stem_id')==day and ten.get('target_stem_id')==target):
        return ten.get('ko')
    return None


def main_ten(hidden,branch,day):
    target=MAIN_STEMS[branch]
    matches=[h for h in hidden if h.get('stem_id')==target]
    return ten_name(matches[0].get('ten_god'),day,target) if len(matches)==1 else None


def chart_column(candidate,pos,foundation):
    p=candidate['pillars'][pos]; facts=candidate.get('facts',{}).get(pos,{})
    day=STEMS[candidate['pillars']['day']['stem_index0']]
    hidden=facts.get('hidden_stems') or []
    return dict(stem=glyph(foundation,p['stem_index0'],'stem'),
                branch=glyph(foundation,p['branch_index0'],'branch'),
                stem_ten_god=ten_name(facts.get('ten_god'),day,STEMS[p['stem_index0']]),
                branch_ten_god=main_ten(hidden,p['branch_index0'],day),
                hidden_stems=[glyph(foundation,h['stem_id'],'stem') for h in hidden] or None,
                hidden_ten_gods=[ten_name(h.get('ten_god'),day,h['stem_id']) for h in hidden] or None)


def birth_values(request,candidates,city,unknown,payload):
    lunar=request.get('calendar')=='korean_lunisolar'
    value=request.get('lunar_date') or {}
    birth=(f"{value['year']:04}-{value['month']:02}-{value['day']:02}" if lunar else request.get('birth_date'))
    result=dict(calendar='lunar' if lunar else 'solar',date=birth,
                leap=value.get('is_leap_month') is True,city=city or str(request.get('longitude',''))+'°',
                time=None if unknown else (request.get('birth_time') or '')[:5],
                converted=(payload.get('calendar_conversion') or {}).get('gregorian_date') if lunar else None,
                offset_note=False,solar_time=None,correction=None)
    traces=[c.get('calculation_trace') or {} for c in candidates]
    result['offset_note']=any(t.get('offset_seconds') is not None and t['offset_seconds']!=32400 for t in traces)
    if unknown or not candidates: return result
    used=[]; corrections=[]
    for c,t in zip(candidates,traces):
        solar=t.get('apparent_solar') or {}; intervals=c.get('intervals') or []
        try:
            # Only exact instants; a representative trace of an interval is not a birth time.
            if len(intervals)!=1 or intervals[0]['local_start']!=intervals[0]['local_end_inclusive']: raise ValueError()
            civil=datetime.fromisoformat(intervals[0]['local_start']).replace(tzinfo=None)
            apparent=datetime.fromisoformat(solar['local_apparent_date'])+timedelta(seconds=solar['second_of_day'])
            used.append(apparent.strftime('%Y-%m-%d %H:%M' if apparent.date()!=civil.date() else '%H:%M'))
            minutes=rounded((apparent-civil).total_seconds()/60)
            corrections.append(('+' if minutes>=0 else '−')+str(abs(minutes))+'분')
        except (KeyError,TypeError,ValueError): used.append(None);corrections.append(None)
    result.update(solar_time=common(used),correction=common(corrections))
    return result


def candidate_relations(candidate,foundation,unknown):
    def member(pos,kind):
        return dict(position=pos,kind=kind,glyph=glyph(foundation,candidate['pillars'][pos][kind+'_index0'],kind))
    result=[]
    for edge in candidate.get('relations',[]):
        kind=RELATIONS.get(edge.get('edge_type'))
        if not kind or edge.get('support_status')!='active' or edge.get('production_eligible') is not True: continue
        members=[]
        for key in ('from_node_id','to_node_id'):
            parts=edge.get(key,'').split(':')
            if len(parts)!=3 or parts[1] not in POSITIONS or parts[2] not in ('stem','branch'): break
            members.append(member(parts[1],parts[2]))
        if len(members)!=2: continue
        if unknown and any(m['position']=='hour' for m in members): continue
        result.append(dict(kind=kind,members=members,directed=bool(edge.get('attributes',{}).get('directed'))))
    for frame in candidate.get('three_combination_frames',[]):
        if frame.get('support_status')!='active' or frame.get('production_eligible') is not True: continue
        attrs=frame.get('attributes',{})
        if attrs.get('normalized_topology_kind')!='three_combination': continue
        positions=attrs.get('member_pillars') or []
        if not positions or any(p not in POSITIONS for p in positions): continue
        if unknown and 'hour' in positions: continue
        result.append(dict(kind='three_combination',members=[member(p,'branch') for p in positions],directed=False))
    return result


def period_values(source,key,foundation):
    relation_key='annual' if key=='year' else 'monthly'
    values=[]
    for row in source.rows:
        pillar=row['pillars'][key]; rel=row['relations'][relation_key]
        ten=rel['stem']['ten_god']; day=ten['day_stem_id']
        values.append(dict(pillar=pillar,stem_ten_god=ten_name(ten,day,STEMS[pillar['stem_index0']]),
                           branch_ten_god=main_ten(rel['branch']['hidden_stems'],pillar['branch_index0'],day)))
    result=common(values)
    if not result or not result['stem_ten_god'] or not result['branch_ten_god']:
        raise FlowUnavailable('period_or_family_candidates_differ')
    return result


def flow_status(reason):
    if reason=='ipchun_boundary_day': return 'year_unavailable'
    if reason=='jie_boundary_day': return 'month_unavailable'
    if reason=='natal_day_stem_candidates_differ': return 'flow_day_master_differs'
    if reason in ('reference_outside_supported_range','next_reference_outside_engine_range'): return 'out_of_range'
    return 'flow_data_error'


def annual_rows(request,payload,periods):
    from saju_kr_engine.solar_boundary_review import NAMES
    output=[]; reference=request.get('reference_date')
    for mode in ('year','next_year'):
        row=dict(mode=mode,status='flow_data_error',months=[])
        try:
            period=periods.period(reference,mode); source=periods.inputs(payload,mode,period)
            flow=assemble_flow(payload,mode,period,annual_monthly=source)
            if flow['status']!='ok': raise FlowUnavailable((flow.get('reasons') or ['checker'])[0])
            row.update(period_values(source,'year',periods.foundation),year=period['solar_year'],status='ok',period=period)
            # Reuse v18's exact 13-cut, 24:00 and reference-boundary handling.
            for index,item in enumerate(month_rows(payload,period,reference,periods)):
                meta=item['period']; term=meta['start_term']
                m=dict(status=flow_status((item.get('reasons') or ['checker'])[0]),ordinal=index,
                       term=NAMES[term['number']-1],start=term['original_date']+' '+term['original_time'],
                       current=False,period=meta)
                if item['status']=='ok':
                    m.update(period_values(periods.inputs(payload,'month',meta),'month',periods.foundation),status='ok')
                    ref=datetime.fromisoformat(reference).replace(tzinfo=periods.zone)
                    m['current']=datetime.fromisoformat(meta['start'])<=ref<datetime.fromisoformat(meta['end_exclusive'])
                row['months'].append(m)
        except FlowUnavailable as exc: row['status']=flow_status(str(exc))
        except (KeyError,ValueError,TypeError,IndexError): row['status']='flow_data_error'
        output.append(row)
    return output


def luck_rows(request,payload,candidates,foundation,mapping):
    if not request.get('traditional_category'): return [],None,'daeun_category_missing'
    if not candidates or len({c['pillars']['day']['stem_index0'] for c in candidates})!=1:
        return [],None,'daeun_abstain'
    rows,_=daeun_rows(payload,candidates,load_report_cards(),foundation,mapping)
    if len(rows)!=8: return [],None,'daeun_abstain'
    from saju_kr_engine.mvp_periods import relations
    day=STEMS[candidates[0]['pillars']['day']['stem_index0']]
    output=[]
    for row in rows:
        p=row['pillar']; rel=relations(foundation,day,p)
        output.append(dict(ordinal=row['ordinal'],current=row['current'],years=row['start_years'],
                           stem=glyph(foundation,p['stem_index0'],'stem'),branch=glyph(foundation,p['branch_index0'],'branch'),
                           stem_ten_god=ten_name(rel['stem']['ten_god'],day,STEMS[p['stem_index0']]),
                           branch_ten_god=main_ten(rel['branch']['hidden_stems'],p['branch_index0'],day)))
    # The existing start_age_label already encloses the START age. end_age_label is ten years later.
    start=rows[0]['start_age_label'].split('~')
    return output,start,'ok'


def calendar_data(year,month,periods=None):
    if type(year) is not int or type(month) is not int or not 1940<=year<=2050 or not 1<=month<=12:
        raise CalendarRangeError('calendar_out_of_range')
    from saju_kr_engine.calendar_math import gregorian_to_jdn
    from saju_kr_engine.ganzhi import day_ganzhi_from_jdn
    from saju_kr_engine.solar_boundary_review import NAMES
    periods=periods or KasiPeriods(); terms={}
    for t in periods.terms.values():
        # 24:00 belongs to the normalized following date; preserve original display alongside it.
        if (t.published.year,t.published.month)!=(year,month): continue
        terms.setdefault(t.published.day,[]).append(dict(name=NAMES[t.number-1],
            original_date=date(t.year,t.month,t.day).isoformat(),original_time=f'{t.hour:02}:{t.minute:02}',
            normalized=t.published.isoformat()))
    days=[]
    for week in calendar.Calendar(firstweekday=6).monthdayscalendar(year,month):
        for d in week:
            days.append(None if not d else dict(day=d,date=date(year,month,d).isoformat(),
                pillar=day_ganzhi_from_jdn(gregorian_to_jdn(year,month,d)).as_dict(),terms=terms.get(d,[])))
    index=year*12+month-1
    def adjacent(n): return f'{n//12:04}-{n%12+1:02}' if 1940*12<=n<2051*12 else None
    return dict(year=year,month=month,prev=adjacent(index-1),next=adjacent(index+1),days=days,
                basis='civil_calendar_date',time_basis='kasi_published_term')


def build_manse(request,payload,*,city=None,periods=None):
    load_manse_cards()
    result=dict(status='calc_abstain',unknown=request.get('birth_time') is None,chart=[],elements=None,
                counts=None,diagram=None,strength=None,relations=[],relations_differ=False,daeun=[],
                daeun_age=None,daeun_status='daeun_abstain',years=[],calendar=None,calendar_status='out_of_range',ten_names={})
    calc=payload.get('calculation') or {}; candidates=(calc.get('data') or {}).get('candidates') or []
    if calc.get('status')!='ok': candidates=[]
    result['birth']=birth_values(request,candidates,city,result['unknown'],payload)
    if not candidates:
        conversion=payload.get('calendar_conversion') or {}
        if conversion.get('candidates') and conversion.get('status')=='abstain': result['status']='lunar_abstain'
        return result
    try: periods=periods or KasiPeriods()
    except (OSError,ValueError,KeyError,TypeError): periods=None
    if periods is None: result['calendar_status']='calendar_error'
    if periods is not None: foundation=periods.foundation
    else:
        # Missing annual/monthly source must not erase valid natal facts.
        import run_tongyong_birth_demo as birth
        from saju_kr_engine.foundations import FoundationEngine, FoundationRegistry
        foundation=FoundationEngine(FoundationRegistry.from_paths(
            birth.ROOT/'rules/J-foundation-registry.json',birth.ROOT/'C-source-registry.json'))
    result['status']='ok'
    result['alias']=day_alias(payload)
    for pos in POSITIONS:
        rows=[chart_column(c,pos,foundation) for c in candidates]
        result['chart'].append(dict(position=pos,**{k:None if result['unknown'] and pos=='hour'
                                                   else common([r[k] for r in rows]) for k in rows[0]}))
    if all(c.get('element_method')=='visible_4_stems_plus_4_branch_representative_elements_unweighted' for c in candidates):
        counts=common([c.get('element_counts') for c in candidates])
        if (counts and set(counts)==set(ELEMENTS) and all(type(v) is int and 0<=v<=8 for v in counts.values())
                and sum(counts.values())==8): result['elements']=counts
    masters=[c['pillars']['day']['stem_index0'] for c in candidates]; master=common(masters)
    if master is not None:
        element=foundation.stem(master).element
        result['diagram']=dict(master=element,families={e:foundation.element_relation(element,e) for e in ELEMENTS})
    mapping=load_topic_cards()['selection']['family_of_ten_god']
    counts=[count_candidate(c,mapping,exclude_hour=False) for c in candidates]
    if all(c and c['complete'] for c in counts):
        result['counts']=common([dict(families=c['families'],ten_gods=c['ten_gods']) for c in counts])
    for c in candidates:
        for facts in c['facts'].values():
            tens=[facts.get('ten_god')]+[h.get('ten_god') for h in facts.get('hidden_stems',[])]
            for ten in tens:
                if active_ten(ten): result['ten_names'][ten['ten_god_id']]=ten['ko']
    # All ten names from the existing engine, even when a count is zero.
    for stem in range(10):
        ten=foundation.ten_god(0,stem).as_dict()
        if active_ten(ten): result['ten_names'][ten['ten_god_id']]=ten['ko']
    strength=payload.get('strength') or {}
    if strength.get('status')=='ok' and strength.get('method')==LEE_METHOD:
        result['strength']=(strength.get('data') or {}).get('verdict')
    relations=[candidate_relations(c,foundation,False) for c in candidates]
    agreed=[r for r in relations[0] if all(r in rs for rs in relations)]
    result['relations']=[r for r in agreed if not (result['unknown'] and any(m['position']=='hour' for m in r['members']))]
    result['relations_differ']=(any(rs!=relations[0] for rs in relations[1:]) or len(agreed)!=len(result['relations']))
    result['daeun'],result['daeun_age'],result['daeun_status']=luck_rows(request,payload,candidates,foundation,mapping)
    result['years']=(annual_rows(request,payload,periods) if periods is not None else
                     [dict(mode=m,status='flow_data_error',months=[]) for m in ('year','next_year')])
    try:
        reference=date.fromisoformat(request['reference_date'])
        if periods is not None: result['calendar']=calendar_data(reference.year,reference.month,periods)
    except (KeyError,ValueError,TypeError): pass
    return result


def esc(value): return html.escape(str(value),quote=True)


class Display:
    """Every visible text node declares a card path or a calculated/input value."""
    def __init__(self,cards): self.cards=cards

    def text(self,path,tag='span',**values):
        text=self.cards
        for key in path.split('.'): text=text[int(key)] if isinstance(text,list) else text[key]
        return f'<{tag} data-copy="{esc(path)}">{esc(text.format(**values) if values else text)}</{tag}>'

    def value(self,value,tag='span'):
        return self.text('labels.differs_cell',tag) if value is None else f'<{tag} data-value="true">{esc(value)}</{tag}>'

    def glyph(self,g):
        if not g: return self.text('labels.differs_cell')
        return (f'<span class="manse-glyph el-{esc(g["element"])}">'+self.value(g['hanja']+' '+g['ko'])+
                self.text('labels.'+g['polarity'],'small')+'</span>')

    def table(self,headers,rows,current_rows=()):
        return ('<div class="table-wrap"><table class="manse-table"><thead><tr>'+''.join('<th scope="col">'+h+'</th>' for h in headers)+
                '</tr></thead><tbody>'+''.join(('<tr class="current" aria-current="true">' if n in current_rows else '<tr>')+''.join(
                    ('<td colspan="'+str(len(headers)-len(row)+1)+'">' if i==len(row)-1 and len(row)<len(headers) else '<td>')+c+'</td>'
                    for i,c in enumerate(row))+'</tr>' for n,row in enumerate(rows))+'</tbody></table></div>')


def age_text(bounds,d):
    low,high=map(rounded,bounds)
    return (d.text('labels.daeun.start_age_single','p',age=low) if low==high else
            d.text('labels.daeun.start_age_range','p',age_low=low,age_high=high))


def render_calendar(data,cards=None):
    cards=cards or load_manse_cards(); d=Display(cards)
    out='<div class="manse-calendar-nav">'
    for key in ('prev','next'):
        target=data[key]
        out+=f'<button type="button" class="secondary" data-calendar="{esc(target or "")}"'+(' disabled' if not target else '')+'>'+d.text('labels.calendar.'+key)+'</button>'
    out+=d.text('labels.calendar.month_title','h4',year=data['year'],month=data['month'])+'</div>'
    rows=[]
    for offset in range(0,len(data['days']),7):
        row=[]
        for day in data['days'][offset:offset+7]:
            if not day: row.append('');continue
            p=day['pillar']; cell=d.value(day['day'],'strong')+d.value(p['hanja']+' '+p['ko'],'div')
            for term in day['terms']:
                stamp=term['original_time']
                if stamp=='24:00': stamp=term['original_date']+' '+stamp
                cell+=d.value(term['name']+' '+stamp,'small')
            row.append(cell)
        rows.append(row)
    return out+d.table([d.text('labels.calendar.weekdays.'+str(i)) for i in range(7)],rows)


def render_diagram(data,d):
    if not data['elements'] or not data['diagram']: return d.text('status.counts_time_unknown','p')
    # Coordinates are presentation only; relationship families come from FoundationEngine.
    points=[(200,55),(338,155),(286,320),(114,320),(62,155)]
    out='<svg class="manse-diagram" viewBox="0 -16 400 400" role="img" aria-labelledby="manse-diagram-title">'
    out+=d.text('labels.sections.elements','title').replace('<title ','<title id="manse-diagram-title" ',1)
    out+='<defs><marker id="manse-arrow" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z"></path></marker></defs>'
    for step,cls in ((1,'generates'),(2,'controls')):
        for i,(x,y) in enumerate(points):
            a,b=points[(i+step)%5];dx,dy=a-x,b-y
            inset=42/math.hypot(dx,dy)
            out+=f'<line class="{cls}" x1="{x+dx*inset}" y1="{y+dy*inset}" x2="{a-dx*inset}" y2="{b-dy*inset}" marker-end="url(#manse-arrow)"></line>'
    for element,(x,y) in zip(ELEMENTS,points):
        out+=f'<g class="el-{element}" transform="translate({x} {y})"><circle r="42"></circle>'
        text=d.text('labels.elements.'+element)+d.value(' '+str(data['elements'][element]))
        if element==data['diagram']['master']:
            out+='<text class="diagram-me" text-anchor="middle" y="-48">'+d.text('labels.diagram.me','tspan')+'</text>'
        # HTML spans become SVG tspans; all copy/value attribution remains explicit.
        out+='<text text-anchor="middle" y="-4">'+text.replace('<span','<tspan').replace('</span>','</tspan>')+'</text>'
        text=d.text('labels.families.'+data['diagram']['families'][element])
        out+='<text text-anchor="middle" y="20">'+text.replace('<span','<tspan').replace('</span>','</tspan>')+'</text></g>'
    return out+'</svg><div class="manse-legend"><span class="generate-legend">'+d.text('labels.diagram.generate')+'</span><span class="control-legend">'+d.text('labels.diagram.control')+'</span></div>'+d.text('help.diagram','p')


def render_manse(data,cards=None):
    cards=cards or load_manse_cards();d=Display(cards);out=[]
    def section(key,body):
        out.append(f'<section class="manse-block" data-manse-section="{key}">'+d.text('labels.sections.'+key,'h3')+
                   d.text('help.'+key,'p')+body+'</section>')
    b=data['birth'];unknown=data['unknown']
    def pair(label,value): return '<div>'+d.text('labels.birth.'+label)+value+'</div>'
    birth='<div class="manse-birth-grid">'+pair(b['calendar'],d.value(b['date'],'p')+(d.text('labels.birth.lunar_leap') if b['leap'] else ''))
    if b['calendar']=='lunar': birth+=pair('solar',d.value(b['converted'],'p'))
    birth+=pair('time',d.text('labels.birth.time_unknown','p') if unknown else d.value(b['time'],'p'))
    birth+=pair('place',d.value(b['city'],'p'))
    if not unknown and data['status']=='ok':
        birth+=pair('solar_time',d.value(b['solar_time'],'p'))+pair('correction',d.value(b['correction'],'p'))
    birth+='</div>'
    if b['calendar']=='lunar': birth+=d.text('notes.lunar_input','p')
    if b['offset_note']: birth+=d.text('notes.offset_not_standard','p')
    section('birth',birth)
    if data['status']!='ok': return ''.join(out)+d.text('status.'+data['status'],'p')+d.text('required_disclaimer','p')
    headers=[d.text('labels.sections.chart')]+[d.text('labels.columns.'+p)+d.text('labels.palace.'+p,'small') for p in POSITIONS]
    rows=[]
    for key in ('stem_ten_god','stem','branch','branch_ten_god','hidden_stems','hidden_ten_gods'):
        row=[d.text('labels.rows.'+key)]
        for col in data['chart']:
            v=col[key]
            if unknown and col['position']=='hour': cell=d.text('labels.hour_unknown_cell')
            elif key=='stem_ten_god' and col['position']=='day': cell=d.text('labels.day_master')
            elif key in ('stem','branch'): cell=d.glyph(v)
            elif key=='hidden_stems': cell=''.join(d.glyph(g) for g in v) if v else d.value(None)
            elif key=='hidden_ten_gods': cell=''.join(d.value(t,'div') for t in v) if v else d.value(None)
            else: cell=d.value(v)
            row.append(cell)
        rows.append(row)
    alias=''
    if data.get('alias'):
        a=Display({'alias':load_alias_cards()})
        alias=(a.text('alias.labels.manse_line','p',alias=data['alias'])+
               a.text('alias.help.what','small')+a.text('alias.help.vs_zodiac','small'))
    chart=(d.text('notes.time_unknown','p') if unknown else '')+d.text('help.palace','p')+d.table(headers,rows)+alias+d.text('help.ten_god','p')+d.text('help.hidden_stems','p')
    section('chart',chart)
    counts=data['elements'];body=''
    if counts:
        for key,count in counts.items():
            body+=f'<div class="manse-meter el-{key}">'+d.text('labels.elements.'+key)+d.text('labels.element_words.'+key)+d.value(f'{count}개 · {rounded(count*100/8)}%')+f'<progress max="8" value="{count}" aria-label="{esc(cards["labels"]["elements"][key])}"></progress></div>'
    else: body=d.text('status.counts_time_unknown','p')
    section('elements',body+render_diagram(data,d))
    counts=data['counts'];body=''
    if counts:
        total=sum(counts['ten_gods'].values())
        for key,count in counts['families'].items():
            body+='<div class="manse-meter">'+d.text('labels.families.'+key)+d.value(f'{count}개 · {rounded(count*100/total)}%')+f'<progress max="{total}" value="{count}" aria-label="{esc(cards["labels"]["families"][key])}"></progress></div>'
        body+=d.table([d.text('labels.ten_gods_table.name'),d.text('labels.ten_gods_table.count')],
                      [[d.value(data['ten_names'].get(key)),d.value(f'{count}개 · {rounded(count*100/total)}%')] for key,count in counts['ten_gods'].items()])
    else: body=d.text('status.counts_time_unknown','p')
    section('ten_gods',body)
    body=''
    if data['strength'] in cards['labels']['strength_scale'].values():
        body='<div class="manse-strength">'+''.join('<div'+(' class="current" aria-current="true"' if text==data['strength'] else '')+'>'+d.text('labels.strength_scale.'+key)+'</div>' for key,text in cards['labels']['strength_scale'].items())+'</div>'
    else: body=d.text('status.strength_time_unknown' if unknown else 'status.strength_abstain','p')
    section('strength',body)
    body=''
    for kind in cards['labels']['relations']:
        rows=[r for r in data['relations'] if r['kind']==kind]
        if not rows: continue
        body+=d.text('labels.relations.'+kind,'h4')
        for r in rows:
            members=[d.text('labels.columns.'+m['position'])+d.text('labels.rows.'+m['kind'])+d.glyph(m['glyph']) for m in r['members']]
            body+='<p>'+d.value(' → ' if r['directed'] else ' — ').join(members)+'</p>'
    if data['relations_differ']: body+=d.text('labels.differs_cell','p')
    if not body: body=d.text('status.relations_none','p')
    section('relations',body)
    body=''
    if data['daeun_status']=='ok':
        body=d.text('labels.daeun.start_age')+age_text(data['daeun_age'],d)
        body+='<div class="table-wrap"><div class="manse-daeun">'
        for r in reversed(data['daeun']):
            body+='<div'+(' class="current" aria-current="true"' if r['current'] else '')+'>'
            if r['current']: body+=d.text('labels.daeun.current','strong')
            years=r['years']
            body+=(d.text('labels.daeun.start_year' if years[0]==years[1] else 'labels.daeun.start_year_approx','p',year=years[0]) if years else d.text('status.daeun_abstain','p'))
            body+=d.value(r['stem_ten_god'],'p')+d.glyph(r['stem'])+d.glyph(r['branch'])+d.value(r['branch_ten_god'],'p')+'</div>'
        body+='</div></div>'
    else: body=d.text('status.'+data['daeun_status'],'p')
    section('daeun',body)
    body='<div class="manse-year-tabs">'
    for i,y in enumerate(data['years']):
        body+=f'<button type="button" class="secondary" data-manse-year="{i}" aria-pressed="{str(i==0).lower()}">'+d.text('labels.year_month.'+('this_year' if i==0 else 'next_year'))+'</button>'
    body+='</div>'
    for i,y in enumerate(data['years']):
        body+=f'<div data-manse-panel="{i}"'+(' hidden' if i else '')+'>'
        if y['status']!='ok': body+=d.text('status.'+y['status'],'p')
        else:
            body+=d.text('labels.year_month.year_title','h4',year=y['year'],ganzhi_ko=y['pillar']['ko'])+d.value(y['pillar']['hanja']+' '+y['pillar']['ko'])+d.value(y['stem_ten_god']+' · '+y['branch_ten_god'],'p')
            headers=[d.text('labels.year_month.month_col_'+k) for k in ('term','start','ganzhi','stem','branch')]
            rows=[]
            for m in y['months']:
                values=[d.value(m['term']),d.value(m['start'])]
                if m['status']!='ok': values+=[d.text('status.'+m['status'])]
                else: values+=[d.value(m['pillar']['hanja']+' '+m['pillar']['ko']),d.value(m['stem_ten_god']),d.value(m['branch_ten_god'])]
                rows.append(values)
            body+=d.table(headers,rows,[n for n,m in enumerate(y['months']) if m['current']])
        body+='</div>'
    section('year_month',body)
    section('calendar','<div id="manse-calendar">'+(render_calendar(data['calendar'],cards) if data['calendar'] else d.text('status.'+data['calendar_status'],'p'))+'</div>')
    return ''.join(out)+d.text('required_disclaimer','p')
