"""Approved reading-only annual/monthly inputs, never a replacement engine payload."""
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta


class FlowUnavailable(ValueError):
    """Only fixed reason codes cross the optional-section boundary."""


@dataclass(frozen=True)
class AnnualMonthlyInput:
    mode: str
    period: dict
    references: list
    rows: list


class KasiPeriods:
    def __init__(self):
        # load_engine selects the trusted checkout before this adapter is called.
        import run_tongyong_birth_demo as birth
        from saju_kr_engine.solar_boundary_review import load_kasi_terms, SOURCE_SHA256, KST
        from saju_kr_engine.solar_terms import JIE_METADATA
        from saju_kr_engine.foundations import FoundationEngine, FoundationRegistry
        from saju_kr_engine.analysis_graph import KRuleRegistry
        self.source=birth.ROOT/'references/KASI-24-terms-1920-2100-20260902.txt'
        self.terms=load_kasi_terms(self.source)
        self.source_hash=SOURCE_SHA256
        self.zone=KST
        self.jie=JIE_METADATA
        self.foundation=FoundationEngine(FoundationRegistry.from_paths(
            birth.ROOT/'rules/J-foundation-registry.json',birth.ROOT/'C-source-registry.json'))
        self.registry=KRuleRegistry.from_paths(birth.ROOT/'rules/K-analysis-input-registry.json',
            birth.ROOT/'rules/J-foundation-registry.json',birth.ROOT/'C-source-registry.json')

    @staticmethod
    def supported(reference):
        try:
            day=date.fromisoformat(reference)
            if reference!=day.isoformat() or not '1940-01-01'<=reference<='2050-12-30':
                raise ValueError()
        except (ValueError,TypeError):
            raise FlowUnavailable('reference_outside_supported_range') from None
        return day

    @staticmethod
    def term_metadata(term):
        return dict(row_id=f'{term.year}:{term.number}',number=term.number,
                    original_date=date(term.year,term.month,term.day).isoformat(),
                    original_time=f'{term.hour:02}:{term.minute:02}',normalized=term.published.isoformat())

    def period(self,reference,mode):
        if mode not in ('year','next_year','month'): raise ValueError('Unsupported flow mode')
        day=self.supported(reference)
        # Inventory is hash-checked in full. Both dates are retained for 24:00.
        terms=[self.terms[y,n] for y in range(day.year-1,day.year+3) for n in range(1,25)]
        jie=sorted((t for t in terms if t.longitude in self.jie),key=lambda t:t.published)
        boundary=[t for t in jie if day in (date(t.year,t.month,t.day),t.published.date())]
        if any(t.number==1 for t in boundary): raise FlowUnavailable('ipchun_boundary_day')
        if boundary and mode=='month': raise FlowUnavailable('jie_boundary_day')
        first=datetime.combine(day,time(),self.zone)
        year=day.year if first>=self.terms[day.year,1].published else day.year-1
        if mode=='next_year':
            year+=1
            probe=(self.terms[year,1].published.date()+timedelta(days=1)).isoformat()
            try: self.supported(probe)
            except FlowUnavailable: raise FlowUnavailable('next_reference_outside_engine_range') from None
        if mode=='month':
            intervals=[(a,b) for a,b in zip(jie,jie[1:]) if a.published<=first<b.published]
            if len(intervals)!=1: raise FlowUnavailable('period_source_unavailable')
            start,end=intervals[0]
        else: start,end=self.terms[year,1],self.terms[year+1,1]
        return dict(start=start.published.isoformat(),end_exclusive=end.published.isoformat(),
                    start_date=start.published.date().isoformat(),
                    end_date=(end.published-timedelta(microseconds=1)).date().isoformat(),
                    solar_year=year,reference_date=reference,time_basis='kasi_published_term',
                    boundary_source=self.source.name,boundary_precision='published_minute',
                    source_hash=self.source_hash,start_term=self.term_metadata(start),end_term=self.term_metadata(end),
                    month_ordinal=self.jie[start.longitude][1] if mode=='month' else None)

    def inputs(self,payload,mode,period):
        from saju_kr_engine.ganzhi import year_ganzhi, month_ganzhi
        from saju_kr_engine.mvp_periods import relations
        from saju_kr_engine.analysis_graph import STEM_COMBINATION_TARGETS, BRANCH_SIX_COMBINATION_PAIRS
        calc=payload.get('calculation') or {}
        if calc.get('status')!='ok': raise FlowUnavailable('natal_unavailable_or_abstained')
        candidates=(calc.get('data') or {}).get('candidates') or []
        if not candidates: raise FlowUnavailable('missing_candidates')
        if len({c['pillars']['day']['stem_index0'] for c in candidates})!=1:
            raise FlowUnavailable('natal_day_stem_candidates_differ')
        rule=self.registry.school_rule('ziping_structure')
        self.registry.require_active(rule.rule_id)
        if self.registry.dependency_blockers(rule): raise FlowUnavailable('unapproved_branch_relations')
        year=year_ganzhi(period['solar_year'])
        key,relation_key=('month','monthly') if mode=='month' else ('year','annual')
        target=(month_ganzhi(year.stem_index0,period['month_ordinal']) if mode=='month' else year).as_dict()
        observations=[]; rows=[]
        foundation=self.foundation
        for c in candidates:
            day=foundation.stem(c['pillars']['day']['stem_index0']).stem_id
            rows.append(dict(reference_candidate_id='r1',natal_candidate_id=c['candidate_id'],
                             pillars={key:target},relations={relation_key:relations(foundation,day,target)}))
            for pos in ('year','month','day','hour'):
                natal=c['pillars'][pos]
                sa,sb=foundation.stem(target['stem_index0']),foundation.stem(natal['stem_index0'])
                ba,bb=foundation.branch(target['branch_index0']),foundation.branch(natal['branch_index0'])
                observations.append(dict(natal_candidate_id=c['candidate_id'],reference_pillar=key,natal_pillar=pos,
                    stem_combination_candidate=frozenset((sa.stem_id,sb.stem_id)) in STEM_COMBINATION_TARGETS,
                    branch_six_combination_candidate=frozenset((ba.branch_id,bb.branch_id)) in BRANCH_SIX_COMBINATION_PAIRS,
                    branch_relations=foundation.branch_relations(ba.branch_id,bb.branch_id),actual_effect=None))
        return AnnualMonthlyInput(mode,period,[dict(pillars={key:target},observations=observations)],rows)
