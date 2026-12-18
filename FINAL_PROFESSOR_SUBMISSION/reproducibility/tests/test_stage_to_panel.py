"""Pass synthetic SEC objects through staging, manifests, joins and outcome review."""
import json
import pandas as pd
import pytest
from test_sec_transport import (ACC, ACTUAL, HEADER, MASTER, SEG, ISSUER, block,
                                index, run, store)
from src.utils.core import strings, digest
from src.data.evidence import bundle, SCHEMAS
from src.data.linkage import annual_history, reconcile
from src.data.validated import overlay


def test_annual_document_to_panel(tmp_path):
    store(tmp_path,'master','2003Q2',MASTER)
    store(tmp_path,'issuer',ISSUER,index())
    store(tmp_path,'segment',SEG,block())
    docs=[]
    for acc,form,filed,filename,clock in [(ACC,'NT 10-K','20030401','late.htm','20030401135500'),
                                (ACTUAL,'10-K','20030411','report.htm','20030411145500')]:
        raw=HEADER.format(acc=acc,form=form,filename=filename,filed=filed).replace('20030401185500',clock)
        docs.append(store(tmp_path,'document',ISSUER+'/'+acc,raw.encode()))
    result=run(tmp_path)
    assert result['documents_matched']==2 and result['universe']==1
    out=tmp_path/'out'
    evidence=tmp_path/'records'
    (evidence/'evidence').mkdir(parents=True)
    memo=tmp_path/'mock'
    memo.write_bytes(b'Unit test only')
    h=digest(memo)
    (evidence/'evidence'/h).write_bytes(memo.read_bytes())
    tables={
        'identity':['77',ISSUER,'2000-01-02','2004-05-01','Example','Example','issuer_document_chain',h,h,'A'],
        'decisions':['3',ACC,ACTUAL,'original',*docs,h,'B'],
        'deadlines':['3',ACC,'regular','2002-12-31','1','','2003-03-31','2003-03-31','2003-04-15',h,h,h,h,'C'],
        'observation':['3',ACC,'2003-04-30','none','','1',h,'D']}
    manifest=dict(version=1,reviewed=True,reviewer='R',reviewed_at='2004-01-01T12:00:00Z',files={})
    for k,r in tables.items():
        path=evidence/(k+'.csv')
        pd.DataFrame([r],columns=SCHEMAS[k].split()).to_csv(path,index=False)
        manifest['files'][path.name]=dict(sha256=digest(path),source='synthetic')
    (evidence/'manifest.json').write_text(json.dumps(manifest))
    b=bundle(evidence)
    event=pd.DataFrame([dict(source_record_id='3',gvkey='77',NAME='Example',notice_date='2003-04-01',
        report_period='2002-12-31',FORM_FKEY='NT 10-K',AC_FORM_FKEY='10-K/A',provided_actual_date='2003-05-20',
        event_id='test',repeat_filer='0')])
    filings=annual_history(out/'filings.csv')
    args=[event,b['identity'],filings,strings(out/'names.csv'),strings(out/'universe.csv'),b['decisions']]
    links=reconcile(*args)
    assert links.loc[0,'exception']=='source_match_corrected'
    panel=overlay(event,links,event[['source_record_id']],pd.DataFrame(columns=['source_record_id','commitment_date']),b)
    row=panel.iloc[0]
    assert row.actual_filing_date=='2003-04-11' and row.duration_days==10
    assert row.regulatory_breach==0 and row.statutory_delay==11 and row.right_censored==0
    assert row.eligible_strict_prediction==0 and row.eligible_survival==1
    assert event.loc[0,'provided_actual_date']=='2003-05-20'
    # An accession duplicated on another form must remain suspect after chunked filtering.
    other=filings.iloc[[0]].assign(form='NT 10-Q')
    pd.concat([filings,other]).to_csv(out/'mixed.csv',index=False)
    args[2]=annual_history(out/'mixed.csv')
    with pytest.raises(ValueError,match='Unresolved'):
        reconcile(*args)


def test_optional_archive_resolution(tmp_path,monkeypatch):
    from src.utils.archives import locations
    monkeypatch.delenv('NT10K_ARCHIVE',raising=False)
    (tmp_path/'config').mkdir()
    (tmp_path/'config/archive.json').write_text(json.dumps(
        dict(canonical='optional',reference='reports',mirror='copies',alternate_scripts=[])))
    assert locations(tmp_path)['canonical']==str((tmp_path/'optional').resolve())
    folder=tmp_path/'data/reference'
    folder.mkdir(parents=True)
    (folder/'archive.local.json').write_text(json.dumps(dict(canonical='private')))
    assert locations(tmp_path)['canonical']==str((tmp_path/'private').resolve())
    monkeypatch.setenv('NT10K_ARCHIVE',str(tmp_path/'override'))
    assert locations(tmp_path)['canonical']==str((tmp_path/'override').resolve())
