"""Synthetic records only; empirical checks live in the run-time gates."""
from datetime import date, timedelta
from types import SimpleNamespace
import numpy as np
import pandas as pd
import pytest
import statsmodels.api as sm
from statsmodels.stats.sandwich_covariance import cov_cluster
from src.data.inventory import candidates, dates
from src.data.diagnostics import outcomes
from src.data.timing import annual_deadlines, verified_resolution, verified_link, asof_financial, history
from src.utils.core import KEY, checked_join, strings, save, digest
from src.market.study import daily_car
from src.data.descriptive import annual_table, render
from src.econometrics.models import fit, stars, contrast


def test_population_roundtrip(tmp_path):
    raw=pd.DataFrame({'FORM_FKEY':['NT 10-Q',' NT 10-k ','NT 10-K'],'nt_filed':['1']*3,
        'nt_10k':['0','1','1'],'nt_10q':['1','0','0'],'gvkey':['0','001','001'],
        'NARRATIVE_TEXT':['','NA','A, "quote"\n£1.00'],'report_period':['','X','X']})
    nt=candidates(raw)
    assert nt[KEY].tolist()==[2,3]
    assert nt.duplicated(['gvkey','report_period']).sum()==1
    save(nt,tmp_path/'rows.csv')
    pd.testing.assert_frame_equal(strings(tmp_path/'rows.csv')[raw.columns],raw.iloc[1:].reset_index(drop=True))
    with pytest.raises(ValueError):
        candidates(raw.assign(nt_10q='1'))


def test_distinct_years_and_invalid():
    d=pd.DataFrame(dict(FILE_DATE=['1/2/2020','2/30/2020'],PE_DATE_NUM='31-Dec-19',
        StatDeadline='31-Mar-20',AC_FILE_DATE='01-Jan-21',datadate='30-Jun-18',
        ACCEL_FILER_PE_NUM='',MR_FILE_DATE='',MR_NT_FILE_DATE='',DelayDays='276',year='2004'))
    r=dates(d)
    assert [r.loc[0,k] for k in ['notice_year','report_period_year','actual_year','financial_period_year','year']]==[2020,2019,2021,2018,'2004']
    assert pd.isna(r.loc[1,'notice_date'])


def test_id_and_cardinality():
    left=pd.DataFrame({KEY:['01','1'],'value':[10,20]})
    right=pd.DataFrame({KEY:['1','01'],'other':[30,40]})
    assert checked_join(left,right).other.tolist()==[40,30]
    for bad in [right.iloc[:1],pd.concat([right,right]),right.rename(columns={'other':'value'})]:
        with pytest.raises(ValueError):
            checked_join(left,bad)


def test_due_weekend_holiday_and_regime():
    result=annual_deadlines(date(2018,12,31),'regular',set(),eligible=True)
    assert result==(date(2019,4,1),date(2019,4,1),date(2019,4,2),date(2019,4,16))
    assert annual_deadlines(date(2018,12,31),'regular',{date(2019,4,16)},eligible=True)[3]==date(2019,4,17)
    for y,n in [(2002,90),(2003,75),(2005,75),(2006,60)]:
        pe=date(y,12,31)
        due,_,_,extension=annual_deadlines(pe,'large',set(),eligible=False)
        assert n <= (due-pe).days <= n+2 and due.weekday()<5 and extension is None
    with pytest.raises(ValueError):
        annual_deadlines(pe,'unknown',None,eligible=True)


def test_followup_and_competing_promises():
    nt=date(2011,4,1)
    due=nt-timedelta(days=1)
    ext=due+timedelta(days=15)
    observed=verified_resolution(nt,ext,due,ext,ext,nt)
    assert observed['commitment_breach'] and not observed['regulatory_breach'] and observed['duration']==14
    censored=verified_resolution(nt,None,due,ext,nt)
    assert censored['right_censored'] and censored['regulatory_breach'] is None
    with pytest.raises(ValueError):
        verified_resolution(nt,ext,due,ext,None)


def test_no_negative_recoding_or_trust_target():
    due=pd.Timestamp('2012-01-15')
    x=pd.DataFrame(dict(gvkey=['a','b','c','d'],AC_FORM_FKEY=['10-K']*3+['10-K/A'],
        provided_actual_date=due+pd.to_timedelta([-1,15,16,31],unit='D'),
        provided_deadline=due,notice_date=due-timedelta(days=2),report_period=due-timedelta(days=90),
        provided_delay=[-1,15,16,31],provided_delay_mismatch=False,DeadlineDays='90'))
    a=outcomes(x.assign(Trust=0))
    b=outcomes(x.assign(Trust=1))
    assert a.provisional_over_15.equals(b.provisional_over_15)
    assert a.provisional_over_15.dropna().tolist()==[0,1] and a.provided_delay.iloc[0]==-1
    assert a.regulatory_breach.isna().all()


def test_observable_history_no_premature_labels_or_revisions():
    d=pd.DataFrame(dict(source_record_id=list(range(1,6)),gvkey='a',
        notice_date=pd.to_datetime(['2000-02-01','2000-03-01','2000-03-01','2000-03-03','2000-03-05']),
        report_period=pd.to_datetime(['1999-01-01','1999-02-01','1999-03-01','1999-04-01','1999-01-01']),
        provided_actual_date=pd.to_datetime(['2000-03-01','2000-04-01','2000-04-02','2000-04-03','2000-04-04']),
        provisional_over_15=[1,0,1,1,1],provided_delay=[25,1,17,18,19],
        commitment_available_date=pd.Timestamp('2000-03-02'),commitment_breach=[False,None,None,None,None],
        legal_available_date=pd.NaT,regulatory_breach=pd.NA))
    d['outcome_available_date']=d.provided_actual_date
    r=history(d)
    assert r.prior_nt_count.tolist()==[0,1,1,3,3]
    assert r.prior_observed_count.tolist()==[0,0,0,1,0]
    assert r.prior_commitment_reliability.iloc[3]==1 and pd.isna(r.prior_mean_delay.iloc[1])
    pd.testing.assert_frame_equal(history(d.iloc[:4]),r.iloc[:4])


def test_asof_no_same_day_or_cross_firm():
    d=pd.DataFrame(dict(gvkey=['a','b'],notice_date=pd.Timestamp('2008-02-10')))
    v=pd.DataFrame(dict(gvkey=['a']*3,period_end=pd.Timestamp('2007-10-10'),
        published_at=pd.to_datetime(['2008-02-09','2008-02-10','2008-03-10']),assets=[15,16,17]))
    x=asof_financial(d,v)
    assert x.assets.iloc[0]==15 and pd.isna(x.assets.iloc[1])
    with pytest.raises(ValueError):
        asof_financial(d,pd.concat([v,v]))


def test_link_requires_period_and_unique_source():
    r=SimpleNamespace(gvkey='f',notice_date='2015-03-01',report_period='2014-12-31',
                      provided_actual_date='2015-03-17',AC_FORM_FKEY='10-K')
    j=pd.DataFrame([dict(gvkey='f',verified=True,cik='123',start='2014',end='2016')])
    filings=pd.DataFrame(dict(cik='123',period=r.report_period,form=['NT 10-K','10-K','10-K/A'],
        filed=[r.notice_date,r.provided_actual_date,'2015-06-01'],accession=['n','a','b']))
    assert verified_link(r,j,filings)[1]==('n','a')
    assert verified_link(r,j,filings.assign(period='2013-12-31'))[1] is None
    assert verified_link(r,pd.concat([j,j]),filings)[1] is None


def test_within_against_explicit_dummy_model():
    rng=np.random.default_rng(61)
    firm=pd.Series(np.repeat(np.arange(20),4))
    year=pd.Series(np.tile(np.arange(4),20))
    x=pd.get_dummies(year,drop_first=True,dtype=float).assign(z=rng.normal(size=len(firm)))
    y=firm*3+year+2*x.z+rng.normal(size=len(firm))
    keep=~((firm%3==1)&(year==2))
    y,x,firm,year=[a[keep] for a in (y,x,firm,year)]
    m,V,df=fit(y,x,firm,year,'within')
    full=sm.OLS(y,pd.concat([x,pd.get_dummies(firm,prefix='id',dtype=float)],axis=1)).fit()
    np.testing.assert_allclose(m.params,full.params.iloc[:x.shape[1]],atol=1e-10)
    np.testing.assert_allclose(V,cov_cluster(full,firm)[:4,:4],atol=1e-10)
    k=contrast(m.params,V,df,np.array([0,0,0,1]))
    assert k['lower']<k['estimate']<k['upper'] and k['stars']=='***'
    assert [stars(p) for p in [.009,.01,.05,.1]]==['***','**','*','']


def test_daily_window_and_factor_model():
    p=pd.DataFrame({'t':range(-8,3),'ret':np.arange(11)*.002+.001,'rf':0.,'market':np.arange(11)*.002})
    p.loc[p.t==0,'ret']+=.1
    assert daily_car(p,-1,1)==pytest.approx(.103)
    assert daily_car(p,-1,1,['market'],(-8,-2))==pytest.approx(.1)
    with pytest.raises((ValueError,KeyError)):
        daily_car(p[p.t!=0],-1,1)


def test_descriptives_reproduce(tmp_path):
    d=pd.DataFrame(dict(FORM_FKEY='NT 10-K',notice_year=[2000,2000,2001],source_record_id=[1,2,3],
        gvkey=['X','Y','X'],negative_provided_delay=[True,False,False],missing_narrative=False,
        eligible_econometrics=[0,1,1],eligible_prediction=[0,1,0]))
    a=annual_table(d)
    pd.testing.assert_frame_equal(a,annual_table(d.iloc[::-1]))
    assert a.notices.tolist()==[2,1]
    dist=pd.DataFrame(dict(bin=['Negative','Zero'],notices=[1,2]))
    render(a,dist,tmp_path)
    h=digest(tmp_path/'11_population.svg')
    render(a,dist,tmp_path)
    assert digest(tmp_path/'11_population.svg')==h
