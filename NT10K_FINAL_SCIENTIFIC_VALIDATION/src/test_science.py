from .compare import *
from scipy.stats import rankdata
from functools import lru_cache
import pytest
@lru_cache(None)
def data():return panel()
def test_population_and_outcomes():
    g=data()
    assert g[KEY].is_unique and set(base().FORM_FKEY.str.strip().str.upper())=={'NT 10-K'}
    assert g.extension_miss.isna().all() and set(g.class_6)=={'C','D','E'}
    assert np.array_equal(g.late,(g.provided_actual_date>g.conditional_end).astype(int))
def test_history_coverage():
    g=data()
    assert g.loc[g.prior_n==0,['T2','T3','T4','T5','TS_PRIMARY']].isna().all().all()
    assert (g.prior_n+g.prior_missing==g.prior_periods).all()
    assert g[['T6','T7','T8']].isna().all().all()
def test_clock():
    h=tab('Historical_Timeliness_Evidence',0)
    assert (h.prior_notice<h.origin).all()
    assert (h[h.used].mature_on<h[h.used].origin).all()
def test_outcome_invariance():
    a,b=split(data(),2020,2025,'CTI')
    first=score(a,b,'M1','A')[1]
    tampered=b.assign(late=1-b.late,provided_actual_date='2099-01-01',M1=0)
    assert np.array_equal(score(a,tampered,'M1','A')[1],first)
def test_dev_only():
    a,b=split(data(),2020,2025,'CTI')
    x,z,r=score(a,b,'M1','A')
    c=b.copy();c.iloc[0,c.columns.get_loc('C')]=100
    v,w,h=score(a,c,'M1','A')
    assert np.allclose(x,v) and np.allclose(z[1:],w[1:]) and r['hi']==h['hi'] and h['component_clipped']>0
def test_prior_not_multiplying_origins():
    a,b=split(data(),2020,2025,'CTI')
    assert np.allclose(prior(a),tab('folds',10).iloc[-1][['alpha','beta']].astype(float))
    assert a.provided_actual_date.max()<'2019-12-25'
def test_scales():
    g=data().query('complete')
    x=g[['C','T','I']];s=((x-x.min())/(x.max()-x.min())).mean(axis=1)
    assert np.allclose((s-s.min())/(s.max()-s.min()),g.TS_PRIMARY)
    assert (g.TS_B!=g.TS_PRIMARY).any()
@pytest.mark.parametrize('scope',['T1','T2','T3','T_V2','V2full','current_common'])
def test_factorials(scope):
    d=tab('pairs',12);x=d[(d.scope==scope)&(d.algorithm=='Ridge')&(d.metric=='log_loss')&d.component.isin(list('CTI'))]
    assert len(x)==24 and (x.valid>=2000).all() and x.groupby(['family','component']).size().eq(4).all()
def test_group_holdout():
    d=predictions();d=d[d.model=='group.Ridge.A.M1']
    assert all(int(sha(s+str(SEED))[:8],16)%4==0 for s in d.gvkey)
def test_paired_identity():
    d=tab('models',10).set_index('model');p=tab('pairs',12)
    for k in ['test_hash','train_hash']:assert (d.loc[p.model,k].values==d.loc[p.reference,k].values).all()
def test_rank_ties():
    y=np.array([1,0,1,0]);p=np.full(4,.3)
    assert bootstrap_scores(y,p,np.ones((1,4))).roc_auc.iloc[0]==.5
    assert budget(y,p,.1)==(.5,.1)
def test_review_roles():
    a,b,c=[read(V/'review'/f/'coordinator.csv') for f in ['pilot','probability','rare']]
    assert len(a)==60 and pd.concat([a,b,c]).group.is_unique and b.probability.astype(float).between(0,1).all()
def test_reproducible_proof():
    z=tab('point_checks',17)
    assert z.max_error.max()<1e-10 and len(z)==len(tab('models',10))
def test_solver_refit_matches_original():
    d=tab('primary',12).query("reference=='T2.Ridge.A.M0'").set_index('metric')
    for r in tab('refit',12).itertuples():assert abs(d.at[r.metric,'delta']-r.point)<1e-8
def test_gates():
    assert tab('issues',17).issue_id.is_unique
    assert not tab('finances',2).authorized_for_prediction.any()
    assert tab('evidence',3).documents.sum()==len(read(S/'private/document_inspection.csv'))
def test_no_type_leak():
    from professor.models import BASE,HIST
    assert set(BASE+HIST).isdisjoint({'gvkey','cik','late','old','year','provided_actual_date','T0','TIMELINESS_ARCHIVE','M1','duration'})
def test_classification_rule():
    p=predictions('fold_predictions');v=p[(p.model=='T2.Ridge.A.M1')&(p.fold<3)]
    assert np.isclose(threshold(v.y,v.p),tab('models',10).set_index('model').at['T2.Ridge.A.M1','development_selected_threshold'])

