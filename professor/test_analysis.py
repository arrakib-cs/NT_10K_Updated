import pytest
from types import SimpleNamespace
from .panel import *
from .models import EDGES
from .uncertainty import calibration_draws
def mock(i,**kw):
    d={KEY:str(i),'gvkey':'X','report_period':f'{2009+i}-12-31','notice_date':f'{2010+i}-03-31','provided_actual_date':f'{2010+i}-04-04','accession':str(i),'main':True,'late':i%2,'days_ordinary':4,'original_supplied':True,'schedule_supported':True,'relief_window':False,'SEC_disagree':False}
    d.update(kw);return d
def last(*rows):return reconstruct(pd.DataFrame(list(rows))).iloc[-1]
def test_first():assert np.isnan(last(mock(0)).TIMELINESS_NEW)
def test_current():
    assert last(mock(0),mock(1,late=0)).TIMELINESS_NEW==last(mock(0),mock(1)).TIMELINESS_NEW==1
def test_lag():
    r=last(mock(0),mock(1),mock(2))
    assert r.prior_n==2 and r.prior_failure==r.prior_success==1 and r.TIMELINESS_NEW==.5 and r.T_1==0
    assert r.T_decay<.5 and r.overlap_n==2
def test_maturity():
    assert last(mock(0,provided_actual_date='2011-03-31'),mock(1)).prior_n==0
def test_earlier_period():
    assert last(mock(0,report_period='2010-12-31'),mock(1)).prior_n==0
def test_duplicate_notice():
    assert last(mock(0),mock(1,accession='0'),mock(2)).prior_n==0
def test_duplicate_period():
    assert last(mock(0),mock(1,report_period='2009-12-31'),mock(2)).prior_n==0
def test_duplicate_annual():
    assert last(mock(0,provided_actual_date='2011-04-04'),mock(1),mock(2)).prior_n==0
def test_not_yet_eligible():
    r=last(mock(0,main=False),mock(1))
    assert r.ordinary_n==1 and r.prior_n==0 and np.isnan(r.T_VERIFIED)
def test_edges():
    assert len(set(EDGES))==12
    for i,j,k in EDGES:assert set(SETS[j])-set(SETS[i])=={k}
@pytest.mark.parametrize('spec',list(SETS)[1:])
def test_equal(spec):
    d=pd.DataFrame(dict(C=[1.,2.,3.],T=[0.,.2,1.],I=[10.,19.,20.]))
    cols=list(SETS[spec])
    a,b,q,s,p=norm(d,d*1000,cols)
    assert np.allclose(q,((d[cols]-d[cols].min())/(d[cols].max()-d[cols].min())).mean(axis=1))
    assert np.allclose(q,norm(d,d*0,cols)[2]) and max(s)<=1 and min(s)>=0
    assert p['component_clipped']>0
def test_constant():
    with pytest.raises(ValueError):norm(pd.DataFrame({'C':[1,1]}),pd.DataFrame({'C':[0,1]}),'C')
def test_calibration():
    y=np.array([1.,0.,1.,0.,0.,1.]);p=np.array([.2,.2,.3,.3,.8,.8])
    assert np.max(abs(calibration_draws(y,p,np.ones((1,6)))))<1e-6
def test_future_does_not_edit_history():
    a=[mock(0),mock(1)]
    b=a+[mock(2,accession='0')]
    pd.testing.assert_frame_equal(reconstruct(pd.DataFrame(a)),reconstruct(pd.DataFrame(b)).iloc[:2])
def test_late_cutoff():
    g=pd.DataFrame([mock(0,provided_actual_date='2019-12-26'),mock(1),mock(10)])
    g['year']=g.notice_date.str[:4].astype(int)
    a,b=split(g,2020,2025)
    assert a[KEY].tolist()==['1'] and b[KEY].tolist()==['10']

