import pytest
from .cases import CASES,test_case as check_case
from .labels import *
from . import evidence,review,forecast
@pytest.mark.parametrize('case',CASES,ids=[x[0] for x in CASES])
def test_semantics(case):
    a=check_case(case)
    assert a['passed'] and a==check_case(case)
@pytest.mark.parametrize('when,kind,n',[('2003-12-14','accelerated',90),('2003-12-15','accelerated',75),('2006-12-14','large',75),('2006-12-15','large',60),('2023-12-31','regular',90)])
def test_history(when,kind,n):assert term(date.fromisoformat(when),kind)==n
def test_roll():
    assert calendar(date(2023,12,31),90)==(date(2024,3,30),date(2024,4,1),date(2024,4,2),date(2024,4,16))
    assert roll(date(2021,7,4))==date(2021,7,6)
    assert roll(date(2018,12,5))==date(2018,12,6)
    assert roll(date(2021,6,18))==date(2021,6,21)
    due=date(2022,6,17)
    assert conditional(due,date(2022,6,21),True)==date(2022,7,5)
    assert conditional(due,date(2022,6,21),False) is None
    assert conditional(due,date(2022,6,22),True) is None
def test_no_future():
    q=pd.DataFrame([{KEY:str(i),'gvkey':'a','report_period':str(y-1)+'-12-31','notice_date':str(y)+'-03-31','provided_actual_date':d,'late':i%2,'main':True,'days_ordinary':20} for i,(y,d) in enumerate([(2017,'2020-03-31'),(2019,'2019-04-05'),(2020,'2020-05-06')])])
    v=historical(q)
    assert v['T'].isna().sum()==2 and v['T'].iloc[-1]==0
    q['year']=q.notice_date.str[:4].astype(int)
    a,b=forecast.split(q,2020,2025,[])
    assert a[KEY].tolist()==['1'] and b[KEY].tolist()==['2']
    assert forecast.fingerprint(b)==forecast.fingerprint(b.copy())
def test_reviewed():
    r={k:'proof' if k.endswith('_hash') else '' for k in evidence.FIELDS}
    r.update(issuer='0000000001',period='2023-12-31',form='10-K',filer='regular',ordinary='2024-04-01',
        original_accession='0000000001-24-000002',original_filed='2024-04-10',notice_accession='0000000001-24-000001',
        notice_filed='2024-04-02',extension_eligible='yes',extension_end='2024-04-16',promise_target='2024-04-09',
        voluntary_unique='yes',continuous_through='2024-04-20',available='2024-04-21T00:00:00Z',signed_on='2024-04-22',reviewer='A',second_reviewer='B')
    rows=evidence.validate([r],{'proof'})
    assert [v['outcome'] for v in rows]==[0,1,0]
    def snap(when):return evidence.snapshot(rows,r['issuer'],when,'2024-12-31',True)
    assert all(z['periods']==0 for z in snap(r['available']))
    assert any(z['shared_periods']==1 and z['T']==1/3 for z in snap('2025-01-01T00:00:00Z'))
    for edit in [dict(extension_eligible='unknown'),dict(form='10-K/A'),dict(available='2024-04-02T00:00:00Z'),dict(second_reviewer='a'),dict(ordinary='2024-03-30'),dict(notice_filed='2024-04-03')]:
        with pytest.raises(ValueError):evidence.validate([{**r,**edit}],{'proof'})
    with pytest.raises(ValueError):evidence.validate([r,r],{'proof'})
@pytest.mark.parametrize('spec',SETS)
def test_m(spec):
    d=pd.DataFrame(dict(C=[1.,2.,3.],T=[0.,.7,1.],I=[2.,2.,3.]))
    cols=list(SETS[spec])
    a,b,p=forecast.transform(d,d*100,cols)
    if not cols:assert a is b is None
    else:
        x=d[cols]
        assert np.allclose(a,((x-x.min())/(x.max()-x.min())).mean(axis=1))
        assert np.max(b)<=1 and np.allclose(forecast.transform(d,d,cols)[0],a)
        with pytest.raises(ValueError):forecast.transform(d,d*np.nan,cols)
def test_metric():
    m=review.metrics([1,0,1,0,1],[1,1,0,0,1])
    assert m['specificity']==.5 and m['precision']==m['recall']==m['f1']==2/3
    assert np.isnan(review.metrics([],[])['agreement'])
def test_individual_evidence():
    frame=pd.DataFrame(dict(blind_id=['example'],narrative_clean=['Synthetic fixture']))
    x=pd.DataFrame([dict(case='example',check=k,rating='1',excerpt='Synthetic',note='',reader_code='R') for k in review.CHECKS])
    assert review.validate(x,frame).iloc[0].C1==4
    x.loc[2,'excerpt']=''
    with pytest.raises(ValueError):review.validate(x,frame)

