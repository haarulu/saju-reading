"""Read-only adapter to the installed engine's solar terms and flow layer."""
from datetime import date, datetime, time, timedelta
from flow_topics import assemble_flow, LABELS, FLOW_HASH


class EnginePeriods:
    def __init__(self):
        # load_engine has already selected the trusted engine and its import paths.
        import run_tongyong_birth_demo as birth
        from saju_kr_engine.mvp_historical import historical_kernel, term_utc, MODERN_START
        from saju_kr_engine.mvp_reference import reference_kernel
        from saju_kr_engine.solar_boundary_review import load_kasi_terms
        self.base=birth.make_kernel()
        self.historical_kernel=historical_kernel
        self.reference_kernel=reference_kernel
        self.term_utc=term_utc
        self.modern_start=MODERN_START
        self.source=birth.ROOT/'references/KASI-24-terms-1920-2100-20260902.txt'
        self.load_terms=load_kasi_terms
        self.cache={}

    def kernel(self,day):
        kind='historical' if day<self.modern_start else 'future' if day>'2025-12-31' else 'observed'
        if kind not in self.cache:
            self.cache[kind]=(self.historical_kernel(self.base) if kind=='historical' else
                              self.reference_kernel(self.base,self.load_terms(self.source)) if kind=='future' else self.base)
        return self.cache[kind],kind

    def period(self,reference,mode,solar_year=None):
        day=date.fromisoformat(reference)
        kernel,kind=self.kernel(reference)
        resolver=kernel.timezone_resolver
        bounds=[]
        for value in (day,day+timedelta(days=1)):
            candidates=resolver.resolve(datetime.combine(value,time()),'Asia/Seoul',fold_preference='both')
            if len(candidates)!=1: raise ValueError('ambiguous_reference_midnight')
            bounds.append(candidates[0].utc)
        first,end=bounds
        zone=resolver._load_zone('Asia/Seoul')
        def term(y,deg): return self.term_utc(kernel,kernel.solar_terms.term(y,deg).root)
        if mode=='month':
            cuts=sorted(self.term_utc(kernel,b.tdb_jd) for b in kernel.solar_terms.month_boundaries_around(day.year))
            intervals=[(a,b) for a,b in zip(cuts,cuts[1:]) if a<=first and end<=b]
            if len(intervals)!=1: raise ValueError('reference_crosses_solar_term')
            start,finish=intervals[0]
            year=day.year if first>=term(day.year,315) else day.year-1
        else:
            year=solar_year if solar_year is not None else day.year if first>=term(day.year,315) else day.year-1
            start,finish=term(year,315),term(year+1,315)
            if solar_year is None and not (start<=first and end<=finish):
                raise ValueError('reference_crosses_ipchun')
        return dict(start=start.astimezone(zone).isoformat(),end_exclusive=finish.astimezone(zone).isoformat(),
                    start_date=start.astimezone(zone).date().isoformat(),
                    end_date=(finish-timedelta(microseconds=1)).astimezone(zone).date().isoformat(),
                    solar_year=year,reference_date=reference,
                    boundary_source='engine_solar_term_provider',time_mode=kind,
                    boundary_precision='published_minute' if kind=='future' else 'engine_numerical_root')


def unavailable(mode,topics,reason):
    return dict(mode=mode,label=LABELS[mode],status='abstain',body='',draft_body='',period=None,
                source_hash=FLOW_HASH,fragments=[],selected_relations=[],reasons=[reason],
                ignored_topics=list(dict.fromkeys(topics)) if mode=='month' else [],
                ignored_topics_reason='month_has_no_topic_cards' if mode=='month' and topics else None)


def build_flows(request,payload,modes,topics,calculate,periods=None):
    """No persistence. Optional failures must not discard natal/life readings."""
    from flow_topics import load_flow_cards
    load_flow_cards()
    modes=list(dict.fromkeys(modes))
    if any(m not in LABELS for m in modes): raise ValueError('Unsupported flow mode')
    if payload.get('flow',{}).get('status')!='ok':
        results=[]
        for mode in modes:
            r=unavailable(mode,topics,'upstream_unavailable_or_abstained')
            r['upstream_reasons']=payload.get('flow',{}).get('reasons',[])
            results.append(r)
        return results
    try:
        reference=request['reference_date']
        if payload['flow']['data']['reference_date']!=reference: raise ValueError('reference_mismatch')
        periods=EnginePeriods() if periods is None else periods
    except Exception:
        return [unavailable(m,topics,'period_source_unavailable') for m in modes]
    results=[]
    for mode in modes:
        try:
            target=payload
            if mode=='next_year':
                current=periods.period(reference,'year')
                # Use a whole civil day inside the next Ipchun year, never a boundary-day sample.
                probe=(date.fromisoformat(current['end_exclusive'][:10])+timedelta(days=1)).isoformat()
                if not '1940-01-01'<=probe<='2050-12-30':
                    results.append(unavailable(mode,topics,'next_reference_outside_engine_range'))
                    continue
                target=calculate(dict(request,reference_date=probe))
                if target.get('flow',{}).get('status')!='ok':
                    r=unavailable(mode,topics,'next_period_engine_abstained')
                    r['upstream_reasons']=target.get('flow',{}).get('reasons',[])
                    results.append(r)
                    continue
                if target['flow']['data']['reference_date']!=probe: raise ValueError('next_reference_mismatch')
                period=periods.period(probe,'year')
                if period['solar_year']!=current['solar_year']+1: raise ValueError('next_year_mismatch')
                period['requested_reference_date']=reference
            else: period=periods.period(reference,mode)
            results.append(assemble_flow(target,mode,period,topics))
        except Exception:
            # Do not leak exception strings containing input dates/paths.
            results.append(unavailable(mode,topics,'flow_source_or_boundary_unavailable'))
    return results
