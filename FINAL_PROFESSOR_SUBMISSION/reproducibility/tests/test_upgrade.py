"""Synthetic fixtures only. Check inputs, provenance, regression diagnostics and retrieval boundaries."""
import hashlib, importlib
import numpy as np
import pandas as pd
import pytest
from scripts.baseline_audit import pair_auc
from scripts.evidence_checkpoint import verified
from src.utils.archives import locations
from src.data.sec_stage import parse_document
from src.data.sec_transport import Target
import json

def test_baseline_rank_ties():
    assert pair_auc([0,1,0,1],[.1,.5,.5,.8])==.875
    with pytest.raises(ValueError):
        pair_auc([1,1],[.2,.3])

def test_no_outside_archive(tmp_path):
    p=tmp_path/'config'
    p.mkdir()
    (p/'archive.json').write_text(json.dumps(dict(canonical='old',mirror='mirror',reference='refs')))
    data=tmp_path/'data/reference'
    data.mkdir(parents=True)
    (data/'archive.local.json').write_text(json.dumps(dict(canonical='../escape',alternate_scripts=['../another'])))
    cfg=locations(tmp_path)
    assert cfg['canonical']==str(tmp_path/'old') and cfg['alternate_scripts']==[]

def test_hash_reuse_stale(tmp_path):
    file=tmp_path/'one'
    file.write_text('test')
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    item=dict(key='key',files={'one':sha(file)})
    assert verified(tmp_path,item,'one','key',sha)
    assert not verified(tmp_path,item,'one','stale',sha)
    file.write_text('updated')
    assert not verified(tmp_path,item,'one','key',sha)

def test_old_envelope_and_truncation():
    target=Target('document','0000000123/0000000123-01-000001')
    text=b"""-----BEGIN PRIVACY-ENHANCED MESSAGE-----
<SEC-DOCUMENT>
<SEC-HEADER>
ACCESSION NUMBER: 0000000123-01-000001
CENTRAL INDEX KEY: 123
CONFORMED SUBMISSION TYPE: NT 10-K
FILED AS OF DATE: 20010301
CONFORMED PERIOD OF REPORT: 20001231
</SEC-HEADER>
<DOCUMENT>
<TYPE>NT 10-K
<FILENAME>nt.htm
<TEXT>test</TEXT>
</DOCUMENT>
</SEC-DOCUMENT>
-----END PRIVACY-ENHANCED MESSAGE-----"""
    assert parse_document(target,text)['period']=='2000-12-31'
    with pytest.raises(ValueError):parse_document(target,text[:-1])
    no_name=text.replace(b'<FILENAME>nt.htm',b'<SEQUENCE>1')
    with pytest.raises(ValueError):parse_document(target,no_name)
    old=no_name.replace(b'20010301',b'20000301').replace(b'20001231',b'19991231')
    assert parse_document(target,old)['primary_document']==''
    with pytest.raises(ValueError):parse_document(target,old.replace(b'</TEXT>',b''))
    with pytest.raises(ValueError):parse_document(target,old.replace(b'<SEQUENCE>1',b'<SEQUENCE>2'))


def test_partial_fit():
    diag=importlib.import_module('scripts.18_diagnostics').diagnostic
    rng=np.random.default_rng(15)
    a=pd.DataFrame(dict(outcome=rng.normal(size=250),gvkey=np.arange(250)//2,notice_year=np.arange(250)%5,
                        ff12=np.arange(250)%3,filing_expectation=rng.binomial(1,.45,250),other=rng.normal(size=250)))
    r=diag(a,'outcome',['filing_expectation','other'],'test')
    assert r['vif_cue']>=1 and 0<=r['incremental_r2']<=r['partial_r2']<=1
    assert r['df']==124


def test_full_metric_guard_and_text_probe():
    module=importlib.import_module('scripts.19_certify')
    from types import SimpleNamespace
    from scripts.pilot_review import compare
    ref=SimpleNamespace(n=2,roc_auc=1.,log_loss=-np.log(.75),brier=.0625)
    y,p=np.array([0,1]),np.array([.25,.75])
    assert module.verify_predictions(y,p,ref)['auc_error']==0
    with pytest.raises(ValueError):module.verify_predictions(y,p[::-1],ref)
    assert compare('Statements remain pending','statements remain pending.')==1
    assert compare('','accounting work continues') is None
