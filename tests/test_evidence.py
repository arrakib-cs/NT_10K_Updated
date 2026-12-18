"""Synthetic end-to-end annual evidence, excluding any real filings or coding."""
from datetime import date
import hashlib
import json
from types import SimpleNamespace
import pandas as pd
import pytest

from src.data.linkage import reconcile, dated_proof
from src.data.evidence import bundle, SCHEMAS
from src.data.calendar_review import holidays, conditional
from src.data.timing import verified_link, annual_deadlines, verified_resolution
from src.data.validated import overlay, attach_history
from src.econometrics.survival import risk_cohort
from scripts.package_project import build, ROOT_FILES

NT='9999999999-19-000001'
AN='9999999999-19-000002'
C='0000000123'
H='a'*64
K='source_record_id'


def records():
    evt=pd.DataFrame([dict(source_record_id='1',gvkey='77',NAME='Synthetic Issuer',notice_date='2019-04-02',
        report_period='2018-12-31',FORM_FKEY='NT 10-K',AC_FORM_FKEY='10-K',provided_actual_date='2019-05-20',
        event_id='candidate-1',repeat_filer='0')])
    identity=pd.DataFrame([dict(gvkey='77',cik=C,valid_from='2018-01-01',valid_to='2020-12-31',
        source_name='Synthetic Issuer',sec_name='Former Issuer',proof_kind='issuer_document_chain',reviewer='R')])
    name=pd.DataFrame([dict(cik=C,name='Former Issuer',from_date='2018-02-01',to_date='2019-06-30')])
    fs=pd.DataFrame([dict(cik=C,accession=a,period='2018-12-31',filed=dt,form=f,history_complete='True',
        accepted_raw=dt+'T17:00:00Z',document_status='matched',document_sha256=H,
        document_accepted_raw=dt.replace('-','')+'130000') for a,f,dt in
        [(NT,'NT 10-K','2019-04-02'),(AN,'10-K','2019-04-16')]])
    ix=fs.iloc[:1].assign(name='Former Issuer')
    review=pd.DataFrame([dict(source_record_id='1',decision='original',notice_accession=NT,annual_accession=AN,
        notice_sha256=H,annual_sha256=H,reviewer='R')])
    return [evt,identity,fs,name,ix,review]


def contract(tmp_path):
    tables=bundle(tmp_path/'absent')
    tables['deadlines']=pd.DataFrame([dict(source_record_id='1',notice_accession=NT,filer='regular',
        eligible='1',period_end='2018-12-31',relief_due='',statutory_due='2019-04-01',effective_due='2019-04-01',
        extended_due='2019-04-16')])
    tables['observation']=pd.DataFrame([dict(source_record_id='1',notice_accession=NT,complete_since_notice='1',
        observed_through='2019-06-01',competing_type='none',competing_date='')])
    return tables


def reviewed(tmp_path):
    args=records()
    return [args[0],reconcile(*args),pd.DataFrame({K:['1'],'pit_status':['missing']}),
            pd.DataFrame(columns=[K,'commitment_date','blind_id']),contract(tmp_path)]


def test_reviewed_correction_and_risk_set(tmp_path):
    a=reviewed(tmp_path)
    p=overlay(*a)
    assert p.original_match[0]=='disagrees' and p.actual_filing_date[0]=='2019-04-16'
    assert p.statutory_delay[0]==15 and p.regulatory_breach[0]==0
    assert p.eligible_strict_prediction[0]==0 and p.commitment_date[0]==''
    assert risk_cohort(p.astype(str)).iloc[0].day==14
    assert a[0].provided_actual_date[0]=='2019-05-20'


@pytest.mark.parametrize('problem',['duplicated','missing_history','wrong_form','before_nt','no_zone',
    'reversed_clock','wrong_cik','wrong_name_date','bad_document','overlap','transition','identity_end','name_only'])
def test_unsafe_promotion_fails(problem):
    x=records()
    if problem=='duplicated': x[2]=pd.concat([x[2],x[2].iloc[:1]])
    if problem=='missing_history': x[2]['history_complete']='False'
    if problem=='wrong_form': x[2].loc[0,'form']='NT 10-Q'
    if problem=='before_nt': x[2].loc[1,'filed']='2019-03-01'
    if problem=='no_zone': x[2].loc[1,'accepted_raw']='2019-04-16T17:00:00'
    if problem=='reversed_clock':
        x[2].loc[1,['filed','accepted_raw']]=['2019-04-02','2019-04-02T16:00:00Z']
    if problem=='wrong_cik': x[4]['cik']='0000000124'
    if problem=='wrong_name_date': x[3]['to_date']='2019-01-01'
    if problem=='bad_document': x[2].loc[0,'document_accepted_raw']='20190402130500'
    if problem=='overlap': x[1]=pd.concat([x[1],x[1].assign(gvkey='77')])
    if problem=='transition': x[2].loc[1,'form']='10-KT'
    if problem=='identity_end': x[1]['valid_to']='2019-04-04'
    if problem=='name_only': x[1]['proof_kind']='name'
    with pytest.raises(ValueError):
        reconcile(*x)


def test_open_notice_competing_exit_and_immaturity(tmp_path):
    x=records()
    x[2]=x[2].iloc[:1]
    x[5]=x[5].assign(decision='open',annual_accession='',annual_sha256='')
    tables=contract(tmp_path)
    args=[x[0],reconcile(*x),x[0][[K]],pd.DataFrame(columns=[K,'commitment_date']),tables]
    a=overlay(*args)
    assert a.right_censored[0]==1 and a.regulatory_breach[0]==1 and a.legal_available_date[0]=='2019-04-17'
    tables['observation']['observed_through']='2019-04-10'
    assert overlay(*args).regulatory_breach[0]==''
    tables['observation']=tables['observation'].assign(competing_type='merger',competing_date='2019-04-07')
    competing=overlay(*args)
    assert competing.right_censored[0]=='' and competing.eligible_survival[0]==0 and competing.duration_days[0]==5
    tables['observation']=tables['observation'].iloc[:0]
    unknown=overlay(*args)
    assert unknown.observation_end[0]=='' and unknown.eligible_survival[0]==0


def test_promise_not_promoted_without_independent_evidence(tmp_path):
    a=reviewed(tmp_path)
    a[-1]['commitments']=pd.DataFrame([dict(source_record_id='1',notice_accession=NT,blind_id='blind',
        commitment_date='2019-04-10',disclosed_at='2019-04-02T17:00:00Z',revision_status='original_no_revision')])
    with pytest.raises(ValueError):
        overlay(*a)


def test_legacy_match_rejects_blank_reused_or_ambiguous_time():
    d,j,fs,*_=records()
    row=next(d.itertuples())
    ids=j.rename(columns={'valid_from':'start','valid_to':'end'}).assign(verified=True)
    row=row._replace(provided_actual_date='2019-04-16')
    for bad in [fs.assign(accession=' '),fs.assign(accession=NT),fs.assign(accepted_raw='bad')]:
        assert verified_link(row,ids,bad)[1] is None
    assert verified_link(row,ids.assign(cik='0'),fs)[1] is None


def test_holidays_transitions_and_eligibility(tmp_path):
    assert date(2021,6,18) in holidays() and date(2020,6,19) not in holidays()
    assert date(2021,12,31) in holidays() and date(2018,12,5) in holidays()
    assert annual_deadlines(date(2006,12,14),'large',set(),eligible=True)[0]==date(2007,2,27)
    assert annual_deadlines(date(2006,12,15),'large',set(),eligible=True)[0]==date(2007,2,13)
    c=contract(tmp_path)['deadlines'].iloc[0]
    r=SimpleNamespace(notice_accession=NT,notice_date='2019-04-03',report_period='2018-12-31')
    with pytest.raises(ValueError,match='Late'):
        conditional(c,r)
    with pytest.raises(ValueError):
        annual_deadlines(date(2022,12,31),'regular',set(),eligible=True,relief_due=date(2023,1,3))
    with pytest.raises(ValueError):
        verified_resolution(date(2020,4,2),None,date(2020,4,1),date(2020,3,31),date(2020,5,1))


def test_signed_records_and_tamper_detection(tmp_path):
    d=tmp_path/'records'
    (d/'evidence').mkdir(parents=True)
    proof=b'synthetic evidence'
    h=hashlib.sha256(proof).hexdigest()
    (d/'evidence'/h).write_bytes(proof)
    table=d/'identity.csv'
    frame=records()[1].assign(proof_sha256=h,name_proof_sha256=h)
    frame[SCHEMAS['identity'].split()].to_csv(table,index=False)
    meta=dict(version=1,reviewed=True,reviewed_at='2020-04-20T00:00:00Z',reviewer='R',
              files={'identity.csv':dict(source='test',sha256=hashlib.sha256(table.read_bytes()).hexdigest())})
    (d/'manifest.json').write_text(json.dumps(meta))
    assert bundle(d)['identity'].cik.tolist()==[C]
    (d/'evidence'/h).write_bytes(b'different')
    with pytest.raises(ValueError,match='fingerprint'):
        bundle(d)


def test_package_closed_list(tmp_path):
    import zipfile
    (tmp_path/'config').mkdir()
    for k in ROOT_FILES: (tmp_path/k).write_text('example')
    (tmp_path/'.env').write_text('not part of source')
    manifest=tmp_path/'config/package.json'
    manifest.write_text(json.dumps({'source_files':sorted(ROOT_FILES)}))
    z=build(tmp_path)
    first=z.read_bytes()
    assert first==build(tmp_path).read_bytes()
    with zipfile.ZipFile(z) as archive:
        assert set(archive.namelist())==ROOT_FILES|{'PACKAGE_SHA256.json'}
    for extra in ['.env','data/raw/a.csv','config/credentials.json','tests/../secret.py','output/tmp.py']:
        manifest.write_text(json.dumps({'source_files':[*ROOT_FILES,extra]}))
        with pytest.raises(ValueError):
            build(tmp_path)
