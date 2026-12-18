"""All examples are artificial. No production reads or network access."""
import numpy as np
import pandas as pd
import pytest
from study.evidence import candidate,check,bound,cover,estimates
from study.measure import parse,fulfilled
from study.integrate import reviewed_history,no_overlap
from study.analysis import capture
from study.recover import Archive

def test_explicit():
    s='We commit to file our annual report by March 16, 2024.'
    d,sp=parse(s,'2024-03-01')
    assert d['horizon']=='2024-03-16' and d['horizon_type']=='explicit'
    assert all(s[i:j]==q for _,i,j,q,_ in sp)
def test_conditional():
    d,_=parse('Subject to audit approval, we intend to file by 03/12/2024.','2024-03-01')
    assert d['conditional'] and not d['explicit'] and d['horizon_type']=='conditional'
@pytest.mark.parametrize('s',[
 'We do not expect to file by May 15, 2024.',
 'We expect to file for the year ended December 31, 2023.',
 'We expect to file by April 31, 2024.',
 'We expect to file the quarterly report by March 10, 2024.',
 'We expect to file by January 5, 2024.',
 'We expect to file before March 21, 2024.',
 'We expect to file by March 8, 2024 or by March 9, 2024.'])
def test_no_unambiguous_target(s):
    assert not parse(s,'2024-03-01')[0]['horizon']
def test_boilerplate():
    d,_=parse('The firm undertakes to file no later than fifteen days after the prescribed due date.','2024-01-01')
    assert d['rule_reference'] and not d['explicit'] and d['relative']
def test_missing():
    assert parse('','2024-01-01')[0]['owner'] is None
    assert fulfilled('2024-03-01','','2024-02-01') is None
    assert fulfilled('2024-03-01','2024-03-01','2024-02-01')==1
def test_severity():
    d,_=parse('A material weakness exists. Management reviewed accounting policies.','2024-01-01')
    assert d['severity'] and d['owner'] and not d['repair']
def test_clock():
    h=dict(cik='1',accession='test',form='NT 10-K',period='2022-12-31',filed='2023-04-03',primary_document='a',accepted_raw='20230403110000')
    m=dict(h,accepted_raw='2023-04-03T15:00:00Z')
    assert check(m,h)['aligned']
    assert not check(m,dict(h,accepted_raw=''))['aligned']
    assert not check(m,dict(h,period=''))['aligned']
def test_pair():
    a=dict(aligned=True,period='2022-12-31',filed='2023-04-03',stamp='20230403110000')
    b=dict(a,stamp='20230403120000')
    assert candidate([b],a)==b
    assert not candidate([b,b],a) and not candidate([a],b)
def test_calendar():
    assert bound('2023-12-31','regular',set())==('2024-04-01','2024-04-02','2024-04-16')
    assert bound('','regular',set())==('','','')
def test_cover():
    assert cover(b'<DOCUMENT><TEXT>Large accelerated filer [ ] Accelerated filer [ X ] Non-accelerated filer [ ]</TEXT></DOCUMENT>')[0]=='accelerated'
    assert cover(b'<DOCUMENT><TEXT>Large accelerated filer X Accelerated filer [X]</TEXT></DOCUMENT>')[0]=='unknown'
def test_weights():
    t=pd.DataFrame(dict(era=[1,2],evidence_stratum=['a','a'],weight=[3,1],yes=[True,False]))
    v=estimates(t,['yes'])[0]
    assert v['weighted_share']==.75 and v['design_se'] is None
def test_ties():
    assert capture(np.array([1.,0.]),np.array([.2,.2]),np.ones((1,2)))[0]==5
def test_market():
    s=pd.DataFrame(dict(status=['exploratory']*3,annual_overlap=[False,False,True],annual_status_unknown=[False,None,False],security_overlap=[False]*3))
    assert list(no_overlap(s).index)==[0]
def test_evidence_horizon():
    a={'period':'2021-12-31','mature':'2022-03-31','class':'timely','verified':True}
    b={'period':'2022-12-31','mature':'2023-04-03','class':'breach','verified':True}
    assert reviewed_history('2023-04-03','2023-01-01',[a,b])['3']==1
    assert reviewed_history('2023-04-03','2023-01-01',[a,b])['1'] is None
    assert reviewed_history('2023-04-03','2023-01-01',[dict(a,verified=False)])['all'] is None
    with pytest.raises(ValueError):reviewed_history('2023-04-03','2023-01-01',[a,a])
def test_same_archive():
    t=Archive('document','0000000001/0000000001-20-000001')
    assert t.url.endswith('/1/000000000120000001/0000000001-20-000001.txt')

