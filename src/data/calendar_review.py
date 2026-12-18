"""Date diagnostics for all candidates; only signed reviews enter legal fields."""
from datetime import date, timedelta
from functools import lru_cache
import pandas as pd
from src.data.evidence import day
from src.data.timing import roll, annual_deadlines
from src.utils.core import KEY, AUDIT, INTERIM, strings, save, require

OUT=AUDIT/'deadlines'
ONE=timedelta(days=1)
SPECIAL={'2007-01-02':'Ford observance','2018-12-05':'Bush observance',
         '2018-12-24':'EDGAR holiday','2019-12-24':'EDGAR holiday','2020-12-24':'EDGAR holiday',
         '2025-01-09':'Carter observance'}


@lru_cache
def holidays():
    """Federal Monday-Friday observance screen plus documented additional EDGAR closures."""
    closure={day(k):v for k,v in SPECIAL.items()}
    for year in range(1998,2029):
        fixed=[(1,1,'New Year'),(7,4,'Independence Day'),(11,11,'Veterans Day'),(12,25,'Christmas')]
        if year>=2021:
            fixed.append((6,19,'Juneteenth'))
        for m,d,label in fixed:
            when=date(year,m,d)
            closure[when+timedelta(days={5:-1,6:1}.get(when.weekday(),0))]=label
        for m,n,weekday,label in [(1,3,0,'MLK'),(2,3,0,'Washington'),(9,1,0,'Labor'),
                                  (10,2,0,'Columbus'),(11,4,3,'Thanksgiving')]:
            first=date(year,m,1)
            closure[first+timedelta(days=(weekday-first.weekday())%7+7*(n-1))]=label
        may=date(year,5,31)
        closure[may-timedelta(days=may.weekday())]='Memorial'
    return closure


@lru_cache
def scenarios(period):
    ordinary={k:annual_deadlines(period,k,holidays(),eligible=True) for k in ('regular','accelerated','large')}
    return ordinary


def conditional(case,row):
    """Recompute both clocks, require independent sign-off, never infer eligibility from a checkbox."""
    require(row.notice_accession and case.notice_accession==row.notice_accession,'Deadline for unlinked event')
    require(case.period_end==row.report_period and case.eligible in {'0','1'},'Period or eligibility mismatch')
    require(case.filer in {'regular','accelerated','large'},'Unconfirmed filer category')
    period=day(case.period_end)
    require(1999<=period.year<=2024 and (case.filer!='large' or period>=date(2005,12,15))
            and (case.filer=='regular' or period>=date(2002,12,15)),'Unsupported period or historical category')
    relief=day(case.relief_due) if case.relief_due else None
    require(not relief or relief.year<=2026,'Relief outside calendar')
    statutory,due,nt_by,extended=annual_deadlines(period,case.filer,holidays(),
        eligible=case.eligible=='1',relief_due=relief)
    require(statutory==day(case.statutory_due) and due==day(case.effective_due) and
            (extended.isoformat() if extended else '')==case.extended_due,'Independent calendar disagrees')
    require(extended is None or day(row.notice_date)<=nt_by,'Late notice cannot support extension')
    return statutory,due,extended


def review(d):
    rows=[]
    for r in d.itertuples():
        pe=day(r.report_period)
        n=day(r.notice_date)
        due=day(r.provided_deadline)
        filed=day(r.provided_actual_date)
        allowance=int(r.DeadlineDays)
        recorded=int(r.provided_delay)
        require((filed-due).days==recorded and due==pe+timedelta(days=allowance),'Source arithmetic changed')
        options=scenarios(pe)
        deadlines=sorted({s[0] for s in options.values()})
        base=roll(due,holidays())
        end=roll(base+timedelta(days=15),holidays())
        neg=recorded<0
        tail=recorded>365
        weekend=due.weekday()>=5
        possible=[k for k,v in options.items() if v[0]<=filed]
        flags=[]
        for condition,label in [(neg,'negative'),(tail,'over_365'),(weekend,'weekend'),(due in holidays(),'holiday'),
                  (base not in deadlines,'outside_ordinary_schedule'),(n<pe,'notice_before_period'),
                  (n>roll(base+ONE,holidays()),'notice_after_scenario_nt_cutoff'),
                  (date(2020,3,1)<=base<=date(2020,7,1),'covid_relief_review'),
                  (r.AC_FORM_FKEY!='10-K','inspect_historical_or_special_form'),
                  (r.accel_after_notice=='True','future_status_snapshot')]:
            if condition: flags.append(label)
        rows.append(dict(source_record_id=r.source_record_id,gvkey=r.gvkey,period=pe,notice=n,
            supplied_due=due,supplied_actual=filed,recorded_days=recorded,negative=neg,over_365=tail,
            weekend=weekend,holiday=holidays().get(due,''),priority=neg or tail or weekend,
            scenario_due=base,shift=(base-due).days,scenario_nt_by=roll(base+ONE,holidays()),
            scenario_extension_if_eligible=end,scenario_delay=(filed-base).days,
            scenario_label_change=(filed>end)!=(recorded>15),notice_to_resolution=(filed-n).days,
            outside_all_ordinary_delays=not possible,over_year_all_scenarios=(filed-max(deadlines)).days>365,
            regular_due=options['regular'][0],accelerated_due=options['accelerated'][0],large_schedule_due=options['large'][0],
            regimes_with_nonnegative_delay='|'.join(possible),review_reasons='|'.join(flags)))
    return pd.DataFrame(rows)


def run():
    d=strings(INTERIM/'01_nt10k_inventory.csv')
    full=review(d)
    subset=full.loc[full.priority]
    save(full,OUT/'scenarios.csv')
    save(subset,OUT/'priority_cases.csv')
    save(pd.DataFrame(sorted(holidays().items()),columns=['screened_day','reason']),OUT/'calendar.csv')
    save(full.groupby(['negative','over_365','weekend']).size().rename('n').reset_index(),OUT/'overlaps.csv')
    n=full[full.negative]
    t=full[full.over_365]
    w=full[full.weekend]
    summary=dict(scope='scenario_only',rows=len(full),negative=len(n),tail=len(t),weekend=len(w),unique_priority=len(subset),
        priority_firms=subset.gvkey.nunique(),negative_weekend=int(n.weekend.sum()),tail_weekend=int(t.weekend.sum()),
        negative_under_all_schedules=int(n.outside_all_ordinary_delays.sum()),
        extreme_under_all_schedules=int(t.over_year_all_scenarios.sum()),
        weekend_label_changes=int(w.scenario_label_change.sum()),all_label_changes=int(full.scenario_label_change.sum()),
        weekend_shift=w['shift'].value_counts().sort_index().to_dict(),holiday_due=int(full.holiday.ne('').sum()),
        covid_window=int(full.review_reasons.str.contains('covid_relief_review').sum()),
        regime_conflicts=int(full.review_reasons.str.contains('outside_ordinary_schedule').sum()))
    save(summary,OUT/'summary.json')
    print(summary)
