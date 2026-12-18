"""Pure synthetic fixtures only."""
import pytest
from sklearn.metrics import cohen_kappa_score
from TRUST_SCORE_V2.language import extract,claims
from TRUST_SCORE_V2.history import snapshot,smooth,learn_prior,verified_fulfillment
from TRUST_SCORE_V2.review import agreement,validate,ALL,estimates,kit
from TRUST_SCORE_V2.models import transform,proof
from TRUST_SCORE_V2.additional import transformer_gate,supervised
from TRUST_SCORE_V2.common import *
def case(s):return extract(s,'2022-01-01')
def test_empty():
    q,_,_=case('')
    assert np.isnan(q['I']) and np.isnan(q['C'])
def test_unassessable():
    q,_,_=case('Additional time.')
    assert np.isnan(q['C4']) and q['I']==0
def test_work():
    assert case('More time.')[0]['I4']==0
    assert case('Inventory review remains outstanding.')[0]['I4']>0
def test_conditional():
    s='If auditors complete testing, we expect to file our annual report by May 2, 2022.'
    q,z,r=case(s)
    assert r[0]['conditional'] and r[0]['candidate_date']=='2022-05-02'
    assert all(s[i:j]==v for _,i,j,v in z)
def test_negated():
    assert case('We do not expect to file by January 3, 2022.')[2][0]['kind']=='negation'
def test_revision():
    assert case('We no longer expect to file by January 3, 2022.')[2][0]['withdrawal']
def test_multiple():
    q,_,r=case('We expect to file by March 1, 2022. We expect to file by April 1, 2022.')
    assert len(r)==2 and np.isnan(q['C4'])
def test_alternatives():
    r=case('We expect to file by March 1, 2022 or March 2, 2022.')[2][0]
    assert r['ambiguous'] and not r['candidate_date']
def test_regulatory():
    r=case('We undertake to file within fifteen days after the due date.')[2][0]
    assert r['kind']=='rule_language' and r['relative']
def test_early():
    assert not case('We expect to file by March 1, 2021.')[2][0]['candidate_date']
def test_annual_only():
    assert not case('We expect to file a quarterly report.')[2]
    with pytest.raises(ValueError):check_frame(pd.DataFrame({KEY:['1'],'FORM_FKEY':['NT 10-Q']}))
def test_actor():
    a=case('The controller has completed inventory testing.')[0]
    assert a['owner_act'] and a['I2']==1
def test_severity_has_no_signed_penalty():
    assert case('The controller reconciles inventory. Fraud allegations.')[0]['I']==case('The controller reconciles inventory.')[0]['I']
def row(k='T1',dt='2021-04-20T10:00:00Z'):
    return dict(issuer='A',dimension=k,period='2020-12-31',available=dt,matured=dt,outcome=1,
                signed=True,complete_observation=True,extension_eligible=True,voluntary_unique=True)
def hist(r):return snapshot(r,'A','2022-04-01T10:00:00Z','2021-12-31',True)[3]
def test_no_history():
    assert np.isnan(hist([])['T']) and np.isnan(smooth(0,0,[1,1]))
@pytest.mark.parametrize('change',[dict(issuer='B'),dict(signed=False),dict(period='2021-12-31'),dict(complete_observation=False),
             dict(available='2022-04-01T10:00:00Z'),dict(available='2022-04-02T10:00:00Z')])
def test_timing(change):
    assert hist([dict(row(),**change)])['T1_n']==0
def test_disjoint():
    h=hist([row(),dict(row('T2'),extension_eligible=False),dict(row('T3'),voluntary_unique=False)])
    assert h['T1']==1 and np.isnan(h['T']) and h['shared_periods']==0
def test_shared():
    h=hist([row(),row('T2'),dict(row('T3'),outcome=0)])
    assert h['shared_periods']==1 and h['T']==pytest.approx(2/3)
def test_duplicate():
    with pytest.raises(ValueError):hist([row(),row()])
def test_eb():
    q=[dict(row(),issuer=str(j),period=f'{2015+i}-12-31',outcome=int(i<j)) for j in range(5) for i in range(4)]
    def prior(d):return learn_prior(d,list('01234'),'2022-04-01T10:00:00Z','2021-12-31','T1')
    assert np.allclose(prior(q),prior(q+[row()]))
    assert smooth(2,3,[1,1])==.6
def test_unknown_outcome():
    assert verified_fulfillment('2020-01-02','',True)==(None,None)
    assert verified_fulfillment('2020-01-02','2020-01-03',True)==(0,1)
def test_scaling():
    a=pd.DataFrame({'c':[0,1],'i':[0,2]})
    b=pd.DataFrame({'c':[3,-1],'i':[0,4]})
    u,w,z=transform(a,b,['c','i'])
    assert list(w)==[.5,.5] and list(u)==[0,1] and z['clipped_rows']==2
def test_constant():
    with pytest.raises(ValueError):transform(pd.DataFrame({'v':[1,1]}),pd.DataFrame({'v':[2]}),['v'])
def test_kappa():
    a=[0,0,1,3,4];b=[1,0,1,2,4]
    x=agreement(a,b)
    assert x['kappa']==pytest.approx(cohen_kappa_score(a,b))
    assert x['linear_kappa']==pytest.approx(cohen_kappa_score(a,b,weights='linear'))
    assert x['agreement']==.6
def test_alpha():
    assert agreement([0,1],[0,1],2)['ordinal_alpha']==1
    assert agreement([1,1],[0,0],2)['ordinal_alpha']==pytest.approx(-.5)
    assert np.isnan(agreement([1,1],[1,1],2)['ordinal_alpha'])
def test_fixed_bootstrap():
    assert estimates([1,0,1],[1,1,1],False,40)['agreement_high']==1
def test_rating():
    df=pd.DataFrame(dict(case='id',item=ALL,rating='1',reader_code='a',evidence='Hello',notes=''))
    f=pd.DataFrame(dict(blind_id=['id'],narrative_clean=['Hello']))
    validate(df,f)
    with pytest.raises(ValueError):validate(df.iloc[:-1],f)
    with pytest.raises(ValueError):validate(df.assign(evidence='no'),f)
def test_kit(tmp_path):
    import zipfile
    p=tmp_path/'packet.zip'
    f=pd.DataFrame(dict(blind_id=['id'],narrative_clean=['<script>'],notice_date=['2020-01-01'],outcome=['SECRET']))
    kit(f,'A',p)
    with zipfile.ZipFile(p) as z:
        s=b''.join(z.read(k) for k in z.namelist())
        assert b'SECRET' not in s and b'<script>' not in s
def test_gate():
    assert not transformer_gate({},'2000-01-01')
    with pytest.raises(ValueError):supervised(None,None,[],None)
def test_groups():
    p=np.full(57,.2);y=np.arange(57)%2
    assert len(list(proof(y,p,'x')))==1

