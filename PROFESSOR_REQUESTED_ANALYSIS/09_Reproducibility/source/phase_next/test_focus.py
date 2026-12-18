from types import SimpleNamespace as NS
import numpy as np
import pandas as pd
import pytest
from phase_next.history import snapshot
from phase_next.measurement import extract
from phase_next.reversal import split_cov
from phase_next.evidence import draw,value_check,local_time
from phase_next.forecast import token
from src.features.primary import SETS

def event(k,d,period,form='10-K',accepted=None):
    return NS(cik='1',accession=k,form=form,filed=d,period=period,accepted_raw=accepted or d+'T15:00:00Z')
ORIGIN=event('N','2020-03-01','2019-12-31','NT 10-K')
OLD=event('A','2019-02-01','2018-12-31')

def test_ordinary_is_not_timely():
    x=snapshot(ORIGIN,[OLD])
    assert x['no_notice']==1 and x['prior_reviewed_timely']==0 and x['reviewed_share_all'] is None
    assert x['no_nt_share_1'] is None and x['no_nt_share_3']==1

def test_no_history_unknown():
    assert snapshot(ORIGIN,[])['no_nt_share_all'] is None
    assert snapshot(ORIGIN,[])['first_observed']

def test_future_duplicate_unknown():
    f=event('future','2020-03-01',OLD.period)
    g=event('later','2019-01-01',OLD.period,accepted='2020-03-02T01:00:00Z')
    assert snapshot(ORIGIN,[OLD])==snapshot(ORIGIN,[OLD,f,g])
    assert snapshot(ORIGIN,[OLD,OLD])['ambiguous']==1

def test_known_status_timing():
    z={('1','A',OLD.period):dict(available='2020-03-01',classification='breach')}
    assert snapshot(ORIGIN,[OLD],z)['reviewed_share_all'] is None
    z[('1','A',OLD.period)]['available']='2019-03-01'
    assert snapshot(ORIGIN,[OLD],z)['prior_reviewed_breach']==1

def test_unresolved():
    n=event('other','2019-01-01',OLD.period,'NT 10-K')
    assert snapshot(ORIGIN,[n])['unresolved']==1
    assert snapshot(ORIGIN,[n,OLD])['with_notice']==1

def test_context_offsets():
    s='The audit committee reviewed inventory. We plan to file by May 10.'
    r,sp=extract(s)
    assert r['actor_action']==r['calendar_link']==r['action_issue']==1
    assert all(0<=i<j<=len(s) for k,i,j in sp)
    assert extract('We will not file by May 10.')[0]['calendar_link']==0

def test_boundary():
    r,_=extract('The audit committee met. Valuation was reviewed. We plan a meeting. File copies.')
    assert not r['actor_action'] and not r['plan_local']

def test_projection():
    t=split_cov([0,1,4,5],[1,0,5,4],[0,0,1,1])
    assert t[1]['slope']<0<t[0]['slope'] and abs(t[1]['share']+t[2]['share']-1)<1e-10

def test_draw_reproducible():
    d=pd.DataFrame(dict(cik='1',accession=[str(j) for j in range(60)],form='NT 10-K',notice_year='2000',original_count=['0','1','2']*20))
    a,b=draw(d,10);z,_=draw(d.iloc[::-1],10)
    assert a.draw_key.tolist()==z.draw_key.tolist() and b.n.sum()==10 and b.n.min()>=1
    with pytest.raises(ValueError):draw(d.assign(form='NT 10-Q'),10)

def test_finance():
    d=NS(status='candidate',period_end=OLD.period,selected_form=OLD.form,selected_filed=OLD.filed,selected_accepted_raw=OLD.accepted_raw,
         notice_period=ORIGIN.period,notice_filed=ORIGIN.filed,notice_accepted_raw=ORIGIN.accepted_raw,unit='USD',taxonomy='us-gaap',
         field='assets',start='',tag='Assets',selected_accession='A',value='8')
    facts={('Assets','A',OLD.period,'',OLD.filed,OLD.form):{8}}
    assert value_check(d,facts,OLD,ORIGIN)=='source_clock_value'
    d.value='7'
    assert value_check(d,facts,OLD,ORIGIN)=='source_values'
    d.unit='EUR'
    assert value_check(d,facts,OLD,ORIGIN)=='unit_conflict'

def test_eastern_clock():
    assert local_time('2020-07-01T01:10:30Z')=='20200630211030'

def test_vocabulary():
    train=pd.DataFrame({'text':['work on accounts remains']*6})
    a,b=token(train,pd.DataFrame({'text':['unseen']}))
    c,z=token(train,pd.DataFrame({'text':['new vocabulary']}))
    assert (a!=c).nnz==0 and b.shape==z.shape and list(SETS.values())==['','CTI','CI','TI','CT','C','T','I']

